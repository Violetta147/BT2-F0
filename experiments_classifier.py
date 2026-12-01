"""Supervised voicing classifier experiments, leave-one-file-out training only."""
import numpy as np
from scipy.optimize import minimize
from scipy.ndimage import median_filter, uniform_filter1d
import f0_project as core


def features(z, score_smooth=5):
    s=uniform_filter1d(z['s'],size=score_smooth,mode='nearest') if score_smooth>1 else z['s']
    q=np.quantile(z['e'],.95)
    e=np.log10(np.maximum(z['e'],1e-7)/max(q,1e-7))
    e=uniform_filter1d(e,size=3,mode='nearest')
    return np.column_stack([s,e])


def fit(records,omit,score_smooth,weight,reg):
    x=np.concatenate([features(z,score_smooth) for k,z in records.items() if k!=omit]);
    y=np.concatenate([(z['label']=='v').astype(float) for k,z in records.items() if k!=omit])
    mu=x.mean(axis=0); sd=x.std(axis=0); x=(x-mu)/sd
    w=np.ones(len(y));
    if weight=='balanced':w=np.where(y==1,.5/y.mean(),.5/(1-y.mean()))
    def fun(b):
        t=x@b[:-1]+b[-1]
        loss=np.mean(w*(np.logaddexp(0,t)-y*t))+.5*reg*np.sum(b[:-1]**2)
        grad=np.r_[x.T@(w*(1/(1+np.exp(-np.clip(t,-50,50)))-y))/len(y)+reg*b[:-1],np.mean(w*(1/(1+np.exp(-np.clip(t,-50,50)))-y))]
        return loss,grad
    b=minimize(fun,np.zeros(x.shape[1]+1),jac=True,method='BFGS').x
    scores=1/(1+np.exp(-np.clip(x@b[:-1]+b[-1],-50,50)))
    grid=np.linspace(.15,.85,141)
    preds=scores[:,None]>=grid[None,:]; tp=(preds*y[:,None]).sum(0); fp=(preds*(1-y[:,None])).sum(0); fn=y.sum()-tp
    f1=2*tp/np.maximum(2*tp+fp+fn,1)
    threshold=float(grid[np.argmax(f1)])
    return b,mu,sd,threshold


def octave_correct(f, width=7, ratio=1.65):
    old=f.copy(); result=f.copy()
    for i in range(len(f)):
        if not np.isfinite(old[i]):continue
        lo=max(0,i-width//2);hi=min(len(f),i+width//2+1)
        local=np.delete(old[lo:hi],i-lo)
        local=local[np.isfinite(local)]
        if len(local)<2:continue
        reference=float(np.median(local))
        if reference/old[i]>ratio:
            options=[old[i]*k for k in (2,3) if old[i]*k<=400]
            if options:result[i]=min(options,key=lambda v:abs(np.log(v/reference)))
        elif old[i]/reference>ratio and old[i]/2>=70:
            result[i]=old[i]/2
    return result


def global_octave_correct(f, ratio=1.8):
    good=f[np.isfinite(f)]
    if len(good)<10:return f
    reference=float(np.median(good))
    result=f.copy()
    for i,v in enumerate(f):
        if not np.isfinite(v):continue
        if v/reference>ratio and v/2>=70:result[i]=v/2
        elif reference/v>ratio:
            options=[v*k for k in (2,3) if v*k<=400]
            if options:result[i]=min(options,key=lambda q:abs(np.log(q/reference)))
    return result


def viterbi_octaves(f, emission_penalty=.04, transition_weight=1.0):
    valid=np.flatnonzero(np.isfinite(f))
    if len(valid)<2:return f
    factors=np.array([.5,1.,2.])
    raw=f[valid]
    cand=raw[:,None]*factors[None,:]
    available=(cand>=70)&(cand<=400)
    costs=np.full_like(cand,np.inf,dtype=float)
    back=np.zeros_like(cand,dtype=int)
    costs[0]=np.where(available[0],emission_penalty*np.abs(np.log2(factors)),np.inf)
    for j in range(1,len(valid)):
        gap=valid[j]-valid[j-1]
        transition=transition_weight*np.abs(np.log2(cand[j][None,:]/cand[j-1][:,None]))
        transition/=max(1,np.sqrt(gap))
        allcost=costs[j-1][:,None]+transition
        best=np.argmin(allcost,axis=0)
        back[j]=best
        costs[j]=allcost[best,np.arange(3)]+emission_penalty*np.abs(np.log2(factors))
        costs[j][~available[j]]=np.inf
    states=np.zeros(len(valid),dtype=int)
    states[-1]=np.argmin(costs[-1])
    for j in range(len(valid)-1,0,-1):states[j-1]=back[j,states[j]]
    out=f.copy();out[valid]=cand[np.arange(len(valid)),states]
    return out


def predict(z,params,score_smooth,mask_smooth,pitch_smooth,octave_width=0,octave_ratio=1.65,global_ratio=0,viterbi_emission=0,viterbi_transition=1):
    b,mu,sd,threshold=params
    x=(features(z,score_smooth)-mu)/sd
    scores=1/(1+np.exp(-np.clip(x@b[:-1]+b[-1],-50,50)))
    mask=scores>=threshold
    if mask_smooth>1:mask=median_filter(mask.astype(float),size=mask_smooth,mode='nearest')>0.5
    f=np.where(mask,z['f'],np.nan)
    if octave_width>0:f=octave_correct(f,octave_width,octave_ratio)
    if global_ratio>0:f=global_octave_correct(f,global_ratio)
    if viterbi_emission>0:f=viterbi_octaves(f,viterbi_emission,viterbi_transition)
    if pitch_smooth>1:
        old=f.copy()
        for i in range(len(f)):
            local=old[max(0,i-pitch_smooth//2):min(len(f),i+pitch_smooth//2+1)]
            if np.isfinite(f[i]) and np.isfinite(local).sum()>=2:f[i]=np.nanmedian(local)
    return f


def evaluate(records,score_smooth,weight,reg,mask_smooth,pitch_smooth,octave_width=0,octave_ratio=1.65,global_ratio=0,viterbi_emission=0,viterbi_transition=1):
    folds=[]
    for name,z in records.items():
        params=fit(records,name,score_smooth,weight,reg)
        folds.append(core.metrics(z,predict(z,params,score_smooth,mask_smooth,pitch_smooth,octave_width,octave_ratio,global_ratio,viterbi_emission,viterbi_transition)))
    f1=np.mean([x['f1'] for x in folds]); err=np.mean([abs(x['delta_mean'])+abs(x['delta_std']) for x in folds])
    return f1,err,folds


if __name__=='__main__':
    res=[]
    for method in ('acf','yin'):
        records=core.collect(method,25)
        for ss in (1,3,5,7):
            for weight in ('none','balanced'):
                for reg in (.001,.01,.1):
                    for ms in (1,3,5):
                        for ps in (1,3):
                            f1,err,_=evaluate(records,ss,weight,reg,ms,ps)
                            res.append((f1-.002*err,f1,err,method,ss,weight,reg,ms,ps))
    for row in sorted(res,reverse=True)[:25]:print(row)

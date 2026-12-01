"""Export reproducible intermediate numbers for the expanded slides. No fitting."""
from pathlib import Path
import itertools
import json
import sys
import warnings
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfreqz
from scipy.ndimage import median_filter
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import f0_project as core
import f0_methods as methods
import f0_compare as compare
import f0_amdf
import experiments_classifier as clf

OUT = ROOT/'results/trung_gian'
OUT.mkdir(parents=True, exist_ok=True)
E = dict(models={m:json.loads((ROOT/'results/comparison/models'/f'{m}.json').read_text(encoding='utf-8')) for m in methods.METHODS})
models = E['models']
warnings.simplefilter('ignore', wavfile.WavFileWarning)

def clean(x):
    if isinstance(x, dict): return {k:clean(v) for k,v in x.items()}
    if isinstance(x, (list,tuple)): return [clean(v) for v in x]
    if isinstance(x,np.ndarray): return clean(x.tolist())
    if isinstance(x,(float,np.floating)): return float(x) if np.isfinite(x) else None
    if isinstance(x,np.integer): return int(x)
    return x

def stages(z, state):
    cfg = state['config']
    b,mu,sd,t = f0_amdf.deserialize_fit(state['fit'])
    X = clf.features(z,cfg['score_smooth'])
    p = expit(np.clip((X-mu)/sd@b[:-1]+b[-1],-50,50))
    p[z['e']<=1e-12]=0
    mask = p>=t
    smooth = median_filter(mask.astype(float),size=cfg['mask_smooth'],mode='nearest')>.5
    raw = np.where(mask,z['f'],np.nan)
    filtered = np.where(smooth,z['f'],np.nan)
    local = clf.octave_correct(filtered,cfg['local_octave_width'],cfg['local_octave_ratio']) if cfg['local_octave_width'] else filtered.copy()
    viterbi = clf.viterbi_octaves(local,cfg['viterbi_emission'],cfg['viterbi_transition']) if cfg['viterbi_emission'] else local.copy()
    final,p2 = compare.predict(z,state['fit'],cfg)
    assert np.allclose(p,p2)
    return dict(candidate=z['f'],logistic=raw,mask=filtered,local=local,viterbi=viterbi,final=final), X, p

train = {m:[] for m in methods.METHODS}
ablation = {m:{split:{stage:[] for stage in ('logistic','mask','local','viterbi','final')} for split in ('train','test')} for m in methods.METHODS}
all_test = {}
for split,folder in (('train','TinHieuHuanLuyen'),('test','TinHieuKiemThu')):
    for wav in sorted((ROOT/'data/exam_input'/folder).glob('*.wav')):
        fs,x = core.read_wav(wav)
        ref = compare.read_reference(wav)
        if split=='train': spans,_ = core.read_lab(ROOT/'data/TinHieuHuanLuyen'/wav.with_suffix('.lab').name)
        record = dict(duration=len(x)/fs,fs=fs,methods={})
        # Min/max envelope retains transients better than simply skipping samples.
        bins=np.array_split(np.arange(len(x)),min(550,len(x)))
        record['wave_t']=[float(b.mean()/fs) for b in bins]
        record['wave_lo']=[float(x[b].min()) for b in bins]
        record['wave_hi']=[float(x[b].max()) for b in bins]
        for method in methods.METHODS:
            state=models[method]['modes']['selected']
            z=methods.extract(x,fs,method,settings=state['candidate_settings'])
            ss,X,p=stages(z,state)
            for stage in ablation[method][split]:
                ablation[method][split][stage].append(compare.compare_summary(compare.summary(ss[stage]),ref)['average_mape_percent'])
            if split=='train':
                label=np.array([core.label_at(t,spans) for t in z['t']])
                train[method].append(dict(X=X,p=p,label=label,strength=z['s'],t=z['t'],z=z,stages=ss))
            else:
                record['time']=z['t']
                record['methods'][method]=ss['final']
        if split=='test': all_test[wav.stem]=record

diagnostics={}
for method,records in train.items():
    X=np.concatenate([r['X'] for r in records]); p=np.concatenate([r['p'] for r in records]); labels=np.concatenate([r['label'] for r in records])
    state=models[method]['modes']['selected']; fit=state['fit']; th=fit['probability_threshold']
    hist={}; points={}; stats={}
    edges=np.linspace(0,1,26) if method!='cepstrum' else np.linspace(0,float(X[:,0].max())+.01,26)
    for tag in ('v','uv','sil'):
        selected=labels==tag
        hist[tag]=dict(strength=np.histogram(X[selected,0],edges,density=True)[0],probability=np.histogram(p[selected],np.linspace(0,1,26),density=True)[0])
        indices=np.flatnonzero(selected)[::max(1,int(selected.sum()/100))]
        points[tag]=X[indices]
        stats[tag]=dict(n=int(selected.sum()),mean=float(X[selected,0].mean()),std=float(X[selected,0].std()))
    u=labels!='v'
    stats['non_v']=dict(n=int(u.sum()),mean=float(X[u,0].mean()),std=float(X[u,0].std()))
    grid=np.linspace(.15,.85,141); truth=labels=='v'; sweep=[]
    for T in grid:
        mask=p>=T; tp=int(sum(mask&truth)); fp=int(sum(mask&~truth)); fn=int(sum(~mask&truth))
        sweep.append(dict(T=T,f1=2*tp/max(2*tp+fp+fn,1),tp=tp,fp=fp,fn=fn))
    assert abs(sweep[int(np.argmax([a['f1'] for a in sweep]))]['T']-th)<1e-10
    # Use the original saved model, never refit a new classifier for the figure.
    b,mu,sd,_=f0_amdf.deserialize_fit(fit)
    xline=np.linspace(max(0,X[:,0].min()),X[:,0].max(),60)
    yline=mu[1]+sd[1]*(np.log(th/(1-th))-b[-1]-b[0]*(xline-mu[0])/sd[0])/b[1]
    index=int(np.flatnonzero(truth)[len(np.flatnonzero(truth))//2])
    diagnostics[method]=dict(points=points,stats=stats,hist=hist,centers=(edges[:-1]+edges[1:])/2,prob_centers=(np.arange(25)+.5)/25,sweep=sweep,boundary=dict(x=xline,y=yline),example=dict(raw=X[index],standardized=(X[index]-mu)/sd,g=float((X[index]-mu)/sd@b[:-1]+b[-1]),p=float(p[index]),label=str(labels[index])),class_counts={k:int(sum(labels==k)) for k in ('v','uv','sil')})

fs,x=core.read_wav(ROOT/'data/exam_input/TinHieuHuanLuyen/studio_M1.wav')
n=round(.025*fs);hop=round(.01*fs); centers=np.arange(n//2,len(x)-(n-n//2)+1,hop); center=int(centers[np.argmin(abs(centers/fs-1.02))])
frame=x[center-n//2:center-n//2+n]; frame-=frame.mean()
r=methods.frame_curve(frame,fs,'amdf',models['amdf']['modes']['selected']['candidate_settings'])
k=r['index']; xp=np.array([k-1,k,k+1],dtype=float); yp=r['curve'][xp.astype(int)]
coef=np.polyfit(xp-k,yp,2); xs=np.linspace(k-1,k+1,101); ys=np.polyval(coef,xs-k)
# Independent visual period markers from nearby waveform local maxima.
from scipy.signal import find_peaks
peaks,_=find_peaks(frame,distance=round(fs/170),prominence=.15*np.ptp(frame))
pair=min(zip(peaks[:-1],peaks[1:]),key=lambda pair:abs((pair[1]-pair[0])/fs-1/r['f0']))
manual_period=round((pair[1]-pair[0])/fs*1000,1)
filt=butter(2,60,btype='highpass',fs=fs,output='sos')
freq=np.linspace(1,350,350);_,response=sosfreqz(filt,worN=freq,fs=fs)
windows={name:fn(n) for name,fn in [('Chữ nhật',np.ones),('Hann',np.hanning),('Hamming',np.hamming)]}
window_t=np.linspace(0,25,n)
from scipy.fft import rfft,rfftfreq,next_fast_len
nfft=next_fast_len(4*n); mag=abs(rfft(frame*np.hamming(n),nfft)); band=rfftfreq(nfft,1/fs)<=2000
spec=dict(f=rfftfreq(nfft,1/fs)[band],db=20*np.log10(np.maximum(mag[band]/mag.max(),1e-6)))
toy=np.array([120.,122.,244.,121.,119.]); factors=np.array([.5,1.,2.]); candidates=toy[:,None]*factors
selected=clf.viterbi_octaves(toy,.01,.2)
costs=[]
for states in itertools.product(range(3),repeat=len(toy)):
    values=candidates[np.arange(len(toy)),states]
    if np.any((values<70)|(values>400)):continue
    cost=.01*np.abs(np.log2(factors[list(states)])).sum()+.2*np.abs(np.diff(np.log2(values))).sum()
    costs.append((cost,values.tolist()))
assert np.allclose(min(costs,key=lambda a:a[0])[1],selected)
extra=dict(diagnostics=diagnostics,ablation={m:{sp:{stage:float(np.mean(vals)) for stage,vals in d.items()} for sp,d in sm.items()} for m,sm in ablation.items()},all_test=all_test,
    waveform=dict(t=np.arange(n)/fs*1000,y=frame,fs=fs,period_markers=np.array(pair)/fs*1000,period_ms=manual_period,f0_rounded=1000/manual_period),
    filter=dict(f=freq,db=40*np.log10(np.maximum(abs(response),1e-12))),windows=dict(t=window_t,y=windows),spectrum=spec,
    interpolation=dict(x=xp,y=yp,fit_x=xs,fit_y=ys,integer=k,refined=r['lag'],f0=r['f0'],integer_f0=fs/k),
    viterbi=dict(raw=toy,candidates=candidates,selected=selected,raw_cost=next(c for c,v in costs if v==toy.tolist()),selected_cost=min(c for c,v in costs)))
# One frame where ACF and AMDF agree but the cepstrum final path differs.
examfs,examx=core.read_wav(ROOT/'data/exam_input/TinHieuKiemThu/phone_M2.wav')
examrecords={}; examfinal={}; examp={}
for method in methods.METHODS:
    state=models[method]['modes']['selected']
    examrecords[method]=methods.extract(examx,examfs,method,settings=state['candidate_settings'])
    examfinal[method],examp[method]=compare.predict(examrecords[method],state['fit'],state['config'])
valid=np.isfinite(examfinal['acf'])&np.isfinite(examfinal['amdf'])&np.isfinite(examfinal['cepstrum'])
with np.errstate(invalid='ignore',divide='ignore'):
    agree=np.abs(np.log(examfinal['acf']/examfinal['amdf']))<np.log(1.1)
indices=np.flatnonzero(valid&agree)
index=int(indices[np.argmax(examfinal['cepstrum'][indices]/examfinal['amdf'][indices])])
extra['hard_frame']=dict(time_s=float(examrecords['acf']['t'][index]),
    methods={m:dict(candidate_Hz=float(examrecords[m]['f'][index]),
                   final_Hz=float(examfinal[m][index]),probability_voiced=float(examp[m][index])) for m in methods.METHODS},
    note='Observed disagreement, not frame-level ground truth. Models remain frozen.')
(OUT/'so_lieu_trung_gian.json').write_text(json.dumps(clean(extra),ensure_ascii=False,allow_nan=False),encoding='utf-8')
print('Da xuat so lieu trung gian, khong hoc lai:',OUT/'so_lieu_trung_gian.json')
print(json.dumps(extra['hard_frame'],ensure_ascii=False,indent=2))

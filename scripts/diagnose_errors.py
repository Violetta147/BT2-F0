"""Explain frozen pipeline errors using hash-matched historical timestamps.

Historical V/UV/sil diagnostics are separate from scoring with the new LAB.
No model or parameter is fitted or changed.
"""
from pathlib import Path
import hashlib
import json
import sys
import warnings
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import median_filter
from scipy.special import expit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import f0_project as core
import f0_methods as methods
import f0_compare as compare
import f0_amdf
import experiments_classifier as clf

OUT=ROOT/'results/phan_tich_sai_so'
OUT.mkdir(parents=True,exist_ok=True)
MODELS={m:json.loads((ROOT/'results/comparison/models'/f'{m}.json').read_text(encoding='utf-8')) for m in methods.METHODS}
warnings.simplefilter('ignore',wavfile.WavFileWarning)
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def clean(a):
    if isinstance(a,dict):return {k:clean(v) for k,v in a.items()}
    if isinstance(a,(list,tuple)):return [clean(v) for v in a]
    if isinstance(a,np.ndarray):return clean(a.tolist())
    if isinstance(a,(np.floating,float)):return float(a) if np.isfinite(a) else None
    if isinstance(a,np.integer):return int(a)
    return a
def stage_outputs(z,state):
    cfg=state['config']; b,mu,sd,T=f0_amdf.deserialize_fit(state['fit'])
    X=clf.features(z,cfg['score_smooth']); standardized=(X-mu)/sd
    p=expit(np.clip(standardized@b[:-1]+b[-1],-50,50));p[z['e']<=1e-12]=0
    raw=np.where(p>=T,z['f'],np.nan)
    mask=median_filter((p>=T).astype(float),size=cfg['mask_smooth'],mode='nearest')>.5
    masked=np.where(mask,z['f'],np.nan)
    local=clf.octave_correct(masked,cfg['local_octave_width'],cfg['local_octave_ratio']) if cfg['local_octave_width'] else masked.copy()
    tracked=clf.viterbi_octaves(local,cfg['viterbi_emission'],cfg['viterbi_transition']) if cfg['viterbi_emission'] else local.copy()
    final,_=compare.predict(z,state['fit'],cfg)
    return dict(logistic=raw,mask=masked,local=local,viterbi=tracked,final=final),X,standardized,p

result=dict(protocol='Frozen models. Official score uses new LAB only. Historical timestamp diagnostics require identical WAV SHA-256.',files={})
stored={}
historical_hashes=json.loads((ROOT/'data/nhan_test_cu/sha256.json').read_text(encoding='utf-8'))
for path in sorted((ROOT/'data/exam_input/TinHieuKiemThu').glob('*.wav')):
    old=ROOT/'data/nhan_test_cu'/path.name
    expected=historical_hashes[path.stem]
    assert digest(path)==expected['wav_sha256'],f'WAV changed: {path.name}'
    assert digest(old.with_suffix('.lab'))==expected['lab_sha256'],f'Historical LAB changed: {path.name}'
    spans,_=core.read_lab(old.with_suffix('.lab'))
    fs,x=core.read_wav(path);_,raw=wavfile.read(path)
    info=dict(fs=fs,duration=len(x)/fs,audio_sha256=digest(path),historical_lab_sha256=digest(old.with_suffix('.lab')),
              reference_new=compare.read_reference(path),methods={})
    z0=methods.extract(x,fs,'acf',settings=MODELS['acf']['modes']['selected']['candidate_settings'])
    label=np.array([core.label_at(t,spans) for t in z0['t']]);n=round(.025*fs)
    info['historical_label_counts']={tag:int(sum(label==tag)) for tag in ('v','uv','sil')}
    nbound=sum(any(t-.0125<a<t+.0125 for a,b,tag in spans[1:]) for t in z0['t'])
    info['frames_crossing_old_boundaries']=nbound
    info['signal']=dict(q95_rms=float(np.quantile(z0['e'],.95)),silence_rms_ratio=float(np.median(z0['e'][label=='sil'])/max(np.quantile(z0['e'],.95),1e-12)),uv_rms_ratio=float(np.median(z0['e'][label=='uv'])/np.quantile(z0['e'],.95)))
    stored[path.stem]=dict(fs=fs,x=x,label=label,records={},stages={},features={},zfeatures={},p={})
    for m in methods.METHODS:
        state=MODELS[m]['modes']['selected']; z=z0 if m=='acf' else methods.extract(x,fs,m,settings=state['candidate_settings'])
        stages,X,ZX,p=stage_outputs(z,state); f=stages['final']; pred=np.isfinite(f);truth=label=='v'
        tp=int(sum(pred&truth));fp=int(sum(pred&~truth));fn=int(sum(~pred&truth))
        d=dict(summary=compare.summary(f),tp=tp,fp=fp,fn=fn,f1_old=2*tp/max(2*tp+fp+fn,1),by_old_label={},stages={})
        for tag in ('v','uv','sil'):
            ix=label==tag
            d['by_old_label'][tag]=dict(n=int(sum(ix)),kept=int(sum(ix&pred)),strength_mean=float(X[ix,0].mean()),strength_median=float(np.median(X[ix,0])),energy_median=float(np.median(X[ix,1])),p_median=float(np.median(p[ix])),p_q90=float(np.quantile(p[ix],.9)),kept_summary=compare.summary(f[ix]))
        for stage,a in stages.items():
            keep=np.isfinite(a)
            d['stages'][stage]=dict(summary=compare.summary(a),fp_uv=int(sum(keep&(label=='uv'))),fp_sil=int(sum(keep&(label=='sil'))),fn=int(sum(~keep&truth)))
        info['methods'][m]=d
        for key,value in (('records',z),('stages',stages),('features',X),('zfeatures',ZX),('p',p)):stored[path.stem][key][m]=value
    result['files'][path.stem]=info

# Strong false-voicing example away from an old label boundary.
d=stored['phone_M2']; t=d['records']['acf']['t']; l=d['label']
in_uv=(l=='uv')&(t>2.32)&(t<2.41)
ix=np.flatnonzero(in_uv&np.isfinite(d['stages']['cepstrum']['final']))
j=int(ix[np.argmax(d['p']['cepstrum'][ix])])
examples={}
for key,index in (('uv_failure',j),('octave_change',int(np.argmin(abs(t-1.1525))))):
    center=round(t[index]*d['fs']);frame=d['x'][center-round(.025*d['fs'])//2:center-round(.025*d['fs'])//2+round(.025*d['fs'])].copy();frame-=frame.mean()
    one=dict(file='phone_M2',time_s=float(t[index]),label_old=str(l[index]),fs=d['fs'],waveform=dict(t_ms=(np.arange(len(frame))/d['fs']*1000).tolist(),y=frame.tolist()),methods={})
    for m in methods.METHODS:
        state=MODELS[m]['modes']['selected'];curve=methods.frame_curve(frame,d['fs'],m,state['candidate_settings'])
        lo,hi=curve['minlag'],curve['maxlag']
        one['methods'][m]=dict(candidate=float(d['records'][m]['f'][index]),strength=float(d['records'][m]['s'][index]),features=d['features'][m][index].tolist(),zfeatures=d['zfeatures'][m][index].tolist(),p=float(d['p'][m][index]),threshold=state['fit']['probability_threshold'],
            stages={k:float(a[index]) for k,a in d['stages'][m].items()},curve=dict(x=(np.arange(lo,hi+1)/d['fs']*1000).tolist(),y=curve['curve'][lo:hi+1].tolist()))
    examples[key]=one
result['examples']=examples
(OUT/'error_analysis.json').write_text(json.dumps(clean(result),ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
for f,a in result['files'].items():
    print(f, 'old_labels=',a['historical_label_counts'],'signal=',a['signal'])
    for m,b in a['methods'].items():print(m,'TP/FP/FN',b['tp'],b['fp'],b['fn'],'old UV kept',b['by_old_label']['uv']['kept'],'all std',b['summary']['F0std'],'oldV-only std',b['by_old_label']['v']['kept_summary']['F0std'])
print('Examples:',json.dumps({k:{'time':a['time_s'],'old_label':a['label_old'],'methods':{m:{q:v for q,v in b.items() if q!='curve'} for m,b in a['methods'].items()}} for k,a in examples.items()},default=lambda a:a.tolist(),ensure_ascii=False,indent=2))

"""BT2 alternative experiment: true AMDF tracker, 25 ms frame, 10 ms hop.

Run `python f0_amdf.py all` to fit on training data and export all four test
figures once.  No test label or .lab summary is used to fit the tracker.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import numpy as np

import f0_project as core
import experiments_classifier as clf

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "development"
CONFIG = dict(
    method="amdf", frame_ms=25, hop_ms=10, fmin=70, fmax=400,
    edge_penalty=0.0, amdf_cutoff=.35, score_smooth=5, class_weight="none",
    l2_regularization=.001, mask_smooth=5, pitch_smooth=3,
    local_octave_width=5, local_octave_ratio=1.6,
    global_octave_ratio=0.0,
    viterbi_emission=.01, viterbi_transition=.2,
)


def records():
    return core.collect("amdf", 25, 10, edge_penalty=CONFIG["edge_penalty"],
                        amdf_cutoff=CONFIG["amdf_cutoff"])


def serialize_fit(result):
    b, mu, sd, threshold = result
    return dict(coefficients=b.tolist(), feature_mean=mu.tolist(),
                feature_std=sd.tolist(), probability_threshold=float(threshold))


def deserialize_fit(model):
    return (np.array(model["coefficients"]), np.array(model["feature_mean"]),
            np.array(model["feature_std"]), model["probability_threshold"])


def estimate(z, model):
    config=model["config"]
    return clf.predict(
        z, deserialize_fit(model), config["score_smooth"],
        config["mask_smooth"], config["pitch_smooth"],
        config["local_octave_width"], config["local_octave_ratio"],
        config["global_octave_ratio"],
        config["viterbi_emission"], config["viterbi_transition"],
    )


def count_details(z, f):
    count=int(np.isfinite(f).sum())
    seconds=np.floor(z["t"]).astype(int)
    by_second=[int(np.sum(np.isfinite(f)[seconds==s])) for s in range(int(seconds.max())+1)]
    result=dict(n_F0=count,F0_count_each_second=by_second,
                minNumF0_per_second=min(by_second), maxNumF0_per_second=max(by_second))
    if "label" in z:
        ref=int((z["label"] == "v").sum())
        result.update(n_reference_voiced_frames=ref,delta_count=count-ref)
    return result


def check(test_dir=None):
    """Read-only readiness check before a classroom run."""
    model_path=OUT/"model.json"
    if not model_path.is_file():
        raise SystemExit(f"Thiếu mô hình đã huấn luyện: {model_path}")
    model=json.loads(model_path.read_text(encoding="utf-8"))
    if model.get("config",{}).get("method") != "amdf":
        raise SystemExit("Mô hình lưu không phải AMDF")
    folder=Path(test_dir) if test_dir else core.TEST
    if not folder.is_dir():
        raise SystemExit(f"Không tìm thấy thư mục test: {folder}")
    wavs=sorted(folder.glob("*.wav"))
    if not wavs:
        raise SystemExit(f"Không có file .wav trong: {folder}")
    print(f"Mô hình AMDF: {model_path.resolve()}")
    for path in wavs:
        fs,x=core.read_wav(path)
        if len(x) < round(model["config"]["frame_ms"]*fs/1000):
            raise SystemExit(f"File ngắn hơn một khung 25 ms: {path}")
        lab=path.with_suffix(".lab")
        if lab.exists():
            spans,summary=core.read_lab(lab)
            kind="đoạn v/uv/sil" if spans else "chỉ thống kê " + "/".join(summary)
        else:
            kind="không có .lab"
        print(f"{path.name}: {fs} Hz, {len(x)/fs:.2f} s, nhãn: {kind}")
    print(f"Sẵn sàng chạy {len(wavs)} file WAV trong: {folder.resolve()}")


def train():
    for wav in sorted(core.TRAIN.glob("*.wav")):
        spans, _ = core.read_lab(wav.with_suffix(".lab"))
        if not spans:
            raise SystemExit("Không thể học V/UV từ .lab chỉ có ba thống kê. "
                             "Cần nhãn v/uv/sil cũ; dùng run hoặc evaluate_final.py với mô hình đã lưu.")
    OUT.mkdir(parents=True,exist_ok=True)
    rec=records()
    cv=[]
    for name,z in rec.items():
        fitted=clf.fit(rec,name,CONFIG["score_smooth"],CONFIG["class_weight"],CONFIG["l2_regularization"])
        model=dict(config=CONFIG,**serialize_fit(fitted))
        f=estimate(z,model)
        cv.append(dict(file=name,**core.metrics(z,f),**count_details(z,f)))
    fitted=clf.fit(rec,None,CONFIG["score_smooth"],CONFIG["class_weight"],CONFIG["l2_regularization"])
    model=dict(config=CONFIG,**serialize_fit(fitted),
               training_cv=cv,
               macro_f1=float(np.mean([r["f1"] for r in cv])),
               macro_abs_summary_error_hz=float(np.mean([abs(r["delta_mean"])+abs(r["delta_std"]) for r in cv])))
    (OUT/"model.json").write_text(json.dumps(model,indent=2),encoding="utf-8")
    return model


def plot_amdf_examples(output_dir=OUT):
    """Diagnostic curves for one labelled voiced and one unvoiced frame."""
    import matplotlib.pyplot as plt
    fs,x=core.read_wav(core.TRAIN/"studio_M1.wav")
    n=round(.025*fs)
    minlag,maxlag=int(fs/400),int(fs/70)
    fig,axes=plt.subplots(2,2,figsize=(10,5.5))
    for row,(time,label) in enumerate(((1.02,"v"),(.89,"uv"))):
        center=round(time*fs)
        y=x[center-n//2:center-n//2+n].copy()
        y-=y.mean()
        curve=np.ones(maxlag+1)
        for lag in range(1,maxlag+1):
            a,b=y[:-lag],y[lag:]
            curve[lag]=np.mean(np.abs(a-b))/(.5*(np.mean(np.abs(a))+np.mean(np.abs(b)))+1e-12)
        axes[row,0].plot(np.arange(n)/fs*1000,y,color="#1d3557",lw=.8)
        axes[row,0].set(title=f"Waveform {label} tại {time:.2f} s",xlabel="Thời gian trong khung (ms)",ylabel="Biên độ")
        lags=np.arange(maxlag+1)
        axes[row,1].plot(lags/fs*1000,curve,color="#d1495b")
        axes[row,1].axvspan(1000/400,1000/70,color="#a8dadc",alpha=.25)
        axes[row,1].set(title=f"AMDF chuẩn hóa: {label}",xlabel="Độ trễ (ms)",ylabel="AMDF")
        axes[row,1].set_xlim(0,15)
    fig.tight_layout()
    fig.savefig(output_dir/"amdf_v_uv.png",dpi=180)
    plt.close(fig)


def run(model,test_dir=None,output_dir=OUT):
    output_dir=Path(output_dir)
    output_dir.mkdir(parents=True,exist_ok=True)
    plot_amdf_examples(output_dir)
    results={}
    test_dir=Path(test_dir) if test_dir else core.TEST
    if not test_dir.is_dir():
        raise SystemExit(f"Không tìm thấy thư mục test: {test_dir}")
    wavs=sorted(test_dir.glob("*.wav"))
    if not wavs:
        raise SystemExit(f"Không có file .wav trong: {test_dir}")
    for path in wavs:
        fs,x=core.read_wav(path)
        config=model["config"]
        z=core.frame_features(x,fs,config["frame_ms"],config["hop_ms"],config["method"],
                              edge_penalty=config["edge_penalty"],
                              amdf_cutoff=config["amdf_cutoff"])
        f=estimate(z,model)
        # Labels and summary are read only after pitch prediction, for scoring.
        lab=path.with_suffix(".lab")
        spans,summary=core.read_lab(lab) if lab.exists() else ([],{})
        if spans:
            z["label"]=np.array([core.label_at(t,spans) for t in z["t"]])
        if spans and "F0mean" in summary and "F0std" in summary:
            z["summary"]=summary
            results[path.stem]=dict(**core.metrics(z,f),**count_details(z,f))
        else:
            vals=f[np.isfinite(f)]
            results[path.stem]=dict(F0mean=float(vals.mean()) if len(vals) else None,
                                    F0std=float(vals.std()) if len(vals) else None,
                                    **count_details(z,f))
        row=results[path.stem]
        for key,field,delta in (("F0mean","reference_mean","delta_mean"),
                                ("F0std","reference_std","delta_std")):
            if key in summary:
                row[field]=summary[key]
                row[delta]=row[key]-summary[key] if row[key] is not None else None
        if "F0num" in summary:
            row["reference_num"]=int(summary["F0num"])
            row["delta_num"]=row["n_F0"]-row["reference_num"]
            row["reference_num_source"]="F0num in .lab"
        elif spans:
            row["reference_num"]=row["n_reference_voiced_frames"]
            row["delta_num"]=row["n_F0"]-row["reference_num"]
            row["reference_num_source"]="v spans in .lab"
        core.plot_contour(path,fs,x,z,f,spans,output_dir/f"{path.stem}_ket_qua.png")
        with (output_dir/f"{path.stem}_frames.csv").open("w",encoding="utf-8") as file:
            file.write("time_s,F0_Hz,periodicity,RMS,lab_label\n")
            labels=z.get("label",np.array(["unknown"]*len(f)))
            for t,f0,s,e,label in zip(z["t"],f,z["s"],z["e"],labels):
                file.write(f"{t:.6f},{f0:.4f}" if np.isfinite(f0) else f"{t:.6f},")
                file.write(f",{s:.5f},{e:.6f},{label}\n")
    summary=dict(config=CONFIG,training_cv=dict(macro_f1=model["macro_f1"],
                macro_abs_summary_error_hz=model["macro_abs_summary_error_hz"]),test=results,
                minNumF0_across_files=min(r["n_F0"] for r in results.values()),
                maxNumF0_across_files=max(r["n_F0"] for r in results.values()))
    (output_dir/"ket_qua.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
    for name,r in results.items():
        if "f1" in r:
            print(f"{name}: F1={r['f1']:.3f}, F0mean={r['F0mean']:.1f} (Δ{r['delta_mean']:+.1f}), "
                  f"F0std={r['F0std']:.1f} (Δ{r['delta_std']:+.1f}), "
                  f"nF0={r['n_F0']} (Δ{r['delta_num']:+d})")
        elif "reference_mean" in r and "reference_std" in r:
            count=f"{r['n_F0']} (chuẩn {r['reference_num']}, Δ{r['delta_num']:+d})" if "reference_num" in r else str(r["n_F0"])
            print(f"{name}: F0mean={r['F0mean']:.1f} (chuẩn {r['reference_mean']:.1f}, Δ{r['delta_mean']:+.1f}), "
                  f"F0std={r['F0std']:.1f} (chuẩn {r['reference_std']:.1f}, Δ{r['delta_std']:+.1f}), "
                  f"nF0={count}; F1 không xác định (thiếu mốc v/uv/sil)")
        else:
            print(f"{name}: F0mean={r['F0mean']:.1f}, F0std={r['F0std']:.1f}, "
                  f"nF0={r['n_F0']} (.lab không có chuẩn để tính sai số)")
    scored=[r["f1"] for r in results.values() if "f1" in r]
    if scored:print(f"macro F1={np.mean(scored):.3f}")
    print(f"Đã ghi {len(wavs)} figure và thống kê vào: {output_dir.resolve()}")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=("check","train","run","all"),nargs="?",default="run")
    parser.add_argument("--test-dir",type=Path,default=None,
                        help="folder WAV/LAB mới để chạy thử; mặc định data/TinHieuKiemThu")
    parser.add_argument("--output-dir",type=Path,default=None,
                        help="folder lưu kết quả; với test mới sẽ tự tạo một folder riêng")
    args=parser.parse_args()
    command=args.command
    if command=="check":
        check(args.test_dir)
        raise SystemExit(0)
    model=train() if command in ("train","all") else json.loads((OUT/"model.json").read_text(encoding="utf-8"))
    if command in ("run","all"):
        output_dir=args.output_dir
        if output_dir is None and args.test_dir is not None:
            output_dir=ROOT/"results"/"exam"/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        run(model,args.test_dir,output_dir or OUT)

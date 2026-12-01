"""BT2 F0: training-only calibration and one-command four-file demo.

Usage: python f0_project.py train | run | all
Requires numpy, scipy, matplotlib.  No test labels are read during training.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, find_peaks, sosfiltfilt

ROOT = Path(__file__).resolve().parent
TRAIN = ROOT / "data" / "TinHieuHuanLuyen"
TEST = ROOT / "data" / "TinHieuKiemThu"
OUT = ROOT / "outputs"
FMIN, FMAX = 70.0, 400.0


def read_lab(path):
    spans, summary = [], {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        row = line.split()
        if len(row) >= 3 and row[2] in {"v", "uv", "sil"}:
            spans.append((float(row[0]), float(row[1]), row[2]))
        elif len(row) == 2 and row[0] in {"F0mean", "F0std", "F0num"}:
            summary[row[0]] = float(row[1])
    return spans, summary


def read_wav(path):
    fs, raw = wavfile.read(path)
    x = raw
    x = x.astype(np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if np.issubdtype(raw.dtype, np.integer):
        x /= np.iinfo(raw.dtype).max
    x = sosfiltfilt(butter(2, 60, btype="highpass", fs=fs, output="sos"), x)
    return fs, x


def label_at(t, spans):
    for a, b, tag in spans:
        if a <= t < b:
            return tag
    return "sil"


def frame_features(x, fs, frame_ms, hop_ms, method, edge_penalty=0.0, amdf_cutoff=.35):
    n = round(frame_ms * fs / 1000)
    hop = round(hop_ms * fs / 1000)
    # A 25 ms frame contains less than two periods at 70 Hz.  The final
    # candidate still needs to be considered, despite its shorter overlap.
    minlag, maxlag = max(2, int(fs / FMAX)), min(n - 2, int(fs / FMIN))
    times, freqs, strengths, energies = [], [], [], []
    for center in range(n // 2, len(x) - (n - n // 2) + 1, hop):
        y = x[center - n // 2:center - n // 2 + n].copy()
        y -= y.mean()
        rms = np.sqrt(np.mean(y * y))
        raw = y.copy()
        y *= np.hanning(n)
        if method == "acf":
            corr = np.correlate(y, y, mode="full")[n - 1: n + maxlag]
            energy = np.r_[0, np.cumsum(y * y)]
            lags = np.arange(maxlag + 1)
            norm = np.sqrt((energy[n - lags] - energy[0]) * (energy[n] - energy[lags]))
            curve = corr[:maxlag + 1] / np.maximum(norm, 1e-12)
            adjusted = curve * np.exp(-edge_penalty * np.maximum(0, 2*lags/n-1))
            cand, _ = find_peaks(adjusted[minlag:maxlag + 1])
            cand += minlag
            if len(cand) == 0:
                cand = np.array([minlag + np.argmax(adjusted[minlag:maxlag + 1])])
            lag = int(cand[np.argmax(adjusted[cand])])
            strength = float(np.clip(adjusted[lag], 0, 1))
            vals = curve
        elif method in ("amdf", "amdf_hann"):
            signal = raw if method == "amdf" else y
            amdf = np.ones(maxlag+1)
            for tau in range(1,maxlag+1):
                left,right=signal[:-tau],signal[tau:]
                denominator=.5*(np.mean(np.abs(left))+np.mean(np.abs(right)))+1e-12
                amdf[tau]=np.mean(np.abs(left-right))/denominator
            lags=np.arange(maxlag+1)
            adjusted=amdf+edge_penalty*np.maximum(0,2*lags/n-1)
            cand,_=find_peaks(-adjusted[minlag:maxlag+1])
            cand+=minlag
            if len(cand)==0:cand=np.array([minlag+np.argmin(adjusted[minlag:maxlag+1])])
            qualified=cand[adjusted[cand]<amdf_cutoff]
            lag=int(qualified[0] if len(qualified) else cand[np.argmin(adjusted[cand])])
            strength=float(np.clip(1-adjusted[lag],0,1))
            vals=-amdf
        elif method == "yin":
            # YIN difference function and cumulative mean normalized difference.
            energy = np.r_[0, np.cumsum(y * y)]
            corr = np.correlate(y, y, mode="full")[n - 1:n + maxlag]
            lags = np.arange(maxlag + 1)
            d = (energy[n - lags] + energy[n] - energy[lags] - 2 * corr[:maxlag + 1]).clip(0)
            cmndf = np.ones(maxlag + 1)
            cmndf[1:] = d[1:] * lags[1:] / np.maximum(np.cumsum(d[1:]), 1e-12)
            adjusted = cmndf + edge_penalty*np.maximum(0, 2*lags/n-1)
            cand, _ = find_peaks(-adjusted[minlag:maxlag + 1])
            cand += minlag
            if len(cand) == 0:
                cand = np.array([minlag + np.argmin(adjusted[minlag:maxlag + 1])])
            # First convincing dip reduces octave errors; otherwise deepest dip.
            qualified = cand[adjusted[cand] < 0.18]
            lag = int(qualified[0] if len(qualified) else cand[np.argmin(adjusted[cand])])
            strength = float(np.clip(1 - adjusted[lag], 0, 1))
            vals = -cmndf
        else:
            raise ValueError(f"Unsupported pitch method: {method}")
        if minlag < lag < maxlag:
            denom = vals[lag - 1] - 2 * vals[lag] + vals[lag + 1]
            delta = 0.5 * (vals[lag - 1] - vals[lag + 1]) / denom if denom < -1e-12 else 0
            lag = lag + float(np.clip(delta, -0.5, 0.5))
        times.append(center / fs)
        freqs.append(fs / lag)
        strengths.append(strength)
        energies.append(rms)
    return dict(t=np.array(times), f=np.array(freqs), s=np.array(strengths), e=np.array(energies))


def collect(method, frame_ms, hop_ms=10, edge_penalty=0.0, amdf_cutoff=.35):
    records = {}
    for path in sorted(TRAIN.glob("*.wav")):
        fs, x = read_wav(path)
        spans, summary = read_lab(path.with_suffix(".lab"))
        if not spans:
            raise ValueError(f"Huấn luyện cần mốc v/uv/sil trong {path.with_suffix('.lab')}; "
                             "file .lab chỉ có F0mean/F0std/F0num chỉ dùng để đánh giá")
        z = frame_features(x, fs, frame_ms, hop_ms, method, edge_penalty, amdf_cutoff)
        z["label"] = np.array([label_at(t, spans) for t in z["t"]])
        z["summary"] = summary
        records[path.stem] = z
    return records


def fit_threshold(records, omit=None):
    chosen = [z for k, z in records.items() if k != omit]
    v = np.concatenate([z["s"][z["label"] == "v"] for z in chosen])
    u = np.concatenate([z["s"][z["label"] == "uv"] for z in chosen])
    # Gaussian separation: equal-prior intersection between class-conditional PDFs.
    mv, sv = float(v.mean()), float(v.std(ddof=1))
    mu, su = float(u.mean()), float(u.std(ddof=1))
    grid = np.linspace(0, 1, 10001)
    pdfv = np.exp(-0.5 * ((grid - mv) / max(sv, .001)) ** 2) / max(sv, .001)
    pdfu = np.exp(-0.5 * ((grid - mu) / max(su, .001)) ** 2) / max(su, .001)
    between = (grid > min(mu, mv)) & (grid < max(mu, mv))
    threshold = float(grid[between][np.argmin(abs(pdfv[between] - pdfu[between]))]) if between.any() else (mu + mv) / 2
    # Silence energy threshold: lower tail of training voiced frames.
    ve = np.concatenate([z["e"][z["label"] == "v"] for z in chosen])
    energy_threshold = float(np.quantile(ve, .01))
    return dict(threshold=threshold, energy_threshold=energy_threshold,
                meanV=mv, stdV=sv, meanU=mu, stdU=su,
                nV=len(v), nU=len(u))


def predict(z, params):
    voiced = (z["s"] >= params["threshold"]) & (z["e"] >= params["energy_threshold"])
    f = np.where(voiced, z["f"], np.nan)
    # Remove isolated F0 values, using only neighbouring predictions.
    for i in range(1, len(f) - 1):
        if np.isfinite(f[i]) and not np.isfinite(f[i - 1]) and not np.isfinite(f[i + 1]):
            f[i] = np.nan
    return f


def metrics(z, f):
    truth = z["label"] == "v"
    pred = np.isfinite(f)
    tp = int(np.sum(truth & pred))
    fp = int(np.sum(~truth & pred))
    fn = int(np.sum(truth & ~pred))
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    vals = f[pred]
    mean = float(vals.mean()) if len(vals) else None
    std = float(vals.std()) if len(vals) else None
    gold = z["summary"]
    return dict(n_frames=len(f), n_voiced=int(pred.sum()), tp=tp, fp=fp, fn=fn,
                precision=precision, recall=recall, f1=f1, F0mean=mean, F0std=std,
                reference_mean=gold["F0mean"], reference_std=gold["F0std"],
                delta_mean=mean-gold["F0mean"] if mean is not None else None,
                delta_std=std-gold["F0std"] if std is not None else None)


def train():
    OUT.mkdir(exist_ok=True)
    trials = []
    for method in ("acf", "yin"):
        for frame_ms in (30, 40, 50, 60):
            records = collect(method, frame_ms)
            fold_results = []
            for name, z in records.items():
                params = fit_threshold(records, omit=name)
                fold_results.append(metrics(z, predict(z, params)))
            macro_f1 = float(np.mean([m["f1"] for m in fold_results]))
            err = float(np.mean([abs(m["delta_mean"]) + abs(m["delta_std"]) for m in fold_results]))
            trials.append(dict(method=method, frame_ms=frame_ms, hop_ms=10, cv_f1=macro_f1,
                               cv_summary_error_hz=err))
    # Rank by detection first and F0 summary accuracy second.
    best = max(trials, key=lambda r: r["cv_f1"] - .002 * r["cv_summary_error_hz"])
    records = collect(best["method"], best["frame_ms"])
    params = fit_threshold(records)
    model = dict(**best, **params, trials=trials)
    (OUT / "model.json").write_text(json.dumps(model, indent=2), encoding="utf-8")
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.8))
    for method, color in (("acf", "#1d3557"), ("yin", "#d1495b")):
        rows = [r for r in trials if r["method"] == method]
        axs[0].plot([r["frame_ms"] for r in rows], [r["cv_f1"] for r in rows], "o-", label=method.upper(), color=color)
        axs[1].plot([r["frame_ms"] for r in rows], [r["cv_summary_error_hz"] for r in rows], "o-", label=method.upper(), color=color)
    axs[0].set(ylabel="F1 V/UV (CV)", xlabel="Độ dài khung (ms)", ylim=(.75, .95))
    axs[1].set(ylabel="|Δmean| + |Δstd| (Hz, CV)", xlabel="Độ dài khung (ms)")
    axs[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "khao_sat_tham_so.png", dpi=180)
    plt.close(fig)
    v = np.concatenate([z["s"][z["label"] == "v"] for z in records.values()])
    u = np.concatenate([z["s"][z["label"] == "uv"] for z in records.values()])
    fig, ax = plt.subplots(figsize=(7, 4))
    bins = np.linspace(0, 1, 31)
    ax.hist(v, bins=bins, density=True, alpha=.55, label=f"V: {len(v)} khung", color="#1d3557")
    ax.hist(u, bins=bins, density=True, alpha=.55, label=f"UV: {len(u)} khung", color="#d1495b")
    ax.axvline(params["threshold"], color="black", ls="--", label=f"T = {params['threshold']:.3f}")
    ax.set(xlabel="Độ mạnh tuần hoàn YIN = 1 − CMNDF cực tiểu", ylabel="Mật độ", title="Phân bố từ tập huấn luyện")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / "phan_bo_nguong.png", dpi=180)
    plt.close(fig)
    print(json.dumps(model, indent=2))
    return model


def plot_contour(path, fs, x, z, f, spans, target):
    fig, ax = plt.subplots(2, 1, figsize=(12, 6), sharex=True, height_ratios=[1, 1.1])
    t = np.arange(len(x)) / fs
    ax[0].plot(t, x, lw=.35, color="#1d3557")
    ax[0].set_ylabel("Biên độ")
    ax[0].set_title(path.stem)
    ax[1].plot(z["t"], f, ".-", ms=2.5, lw=.7, color="#d1495b")
    ax[1].set_ylim(60, 420)
    ax[1].set_ylabel("F0 (Hz)")
    ax[1].set_xlabel("Thời gian (s)")
    for a, b, label in spans:
        if label == "v":
            for axis in ax:
                axis.axvspan(a, b, color="#a8dadc", alpha=.20)
    fig.tight_layout()
    fig.savefig(target, dpi=180)
    plt.close(fig)


def plot_examples(model):
    path = TRAIN / "studio_M1.wav"
    fs, x = read_wav(path)
    spans, _ = read_lab(path.with_suffix(".lab"))
    n = round(model["frame_ms"] * fs / 1000)
    examples = [(1.02, "Hữu thanh"), (0.89, "Vô thanh")]
    fig, axs = plt.subplots(2, 2, figsize=(11, 5.7))
    for row, (time, tag) in enumerate(examples):
        center = round(time * fs)
        y = x[center-n//2:center-n//2+n].copy()
        y -= y.mean()
        yf = y * np.hanning(n)
        maxlag = min(n//2, int(fs/FMIN))
        minlag = int(fs/FMAX)
        corr = np.correlate(yf, yf, mode="full")[n-1:n+maxlag]
        en = np.r_[0, np.cumsum(yf*yf)]
        lag = np.arange(maxlag+1)
        d = (en[n-lag] + en[n] - en[lag] - 2*corr).clip(0)
        cm = np.ones(maxlag+1)
        cm[1:] = d[1:]*lag[1:]/np.maximum(np.cumsum(d[1:]), 1e-12)
        z = frame_features(x[center-n//2:center-n//2+n], fs, model["frame_ms"], 10, "yin")
        axs[row, 0].plot(np.arange(n)/fs*1000, y, color="#1d3557", lw=.8)
        axs[row, 0].set_title(f"{tag}: waveform tại {time:.2f} s")
        axs[row, 0].set_ylabel("Biên độ")
        axs[row, 1].plot(lag/fs*1000, cm, color="#d1495b")
        axs[row, 1].axvspan(1000/FMAX,1000/FMIN,color="#a8dadc",alpha=.25)
        axs[row, 1].set_title(f"YIN CMNDF: {tag.lower()}")
        axs[row, 1].set_ylabel("CMNDF")
        axs[row, 1].set_xlim(0, 16)
        axs[row, 0].set_xlabel("Thời gian trong khung (ms)")
        axs[row, 1].set_xlabel("Độ trễ (ms)")
    fig.tight_layout()
    fig.savefig(OUT / "vi_du_ham_yin.png", dpi=180)
    plt.close(fig)


def plot_manual_period():
    fs, x = read_wav(TRAIN / "studio_M1.wav")
    left, right = 1.016, 1.035
    t = np.arange(int(left*fs), int(right*fs))/fs
    y = x[int(left*fs):int(right*fs)]
    t1, t2 = 1.0216, 1.0299  # extrema read on waveform to 0.1 ms
    fig, ax = plt.subplots(figsize=(8, 3.5))
    ax.plot(t*1000, y, color="#1d3557", lw=.9)
    for tx in (t1, t2):
        ax.axvline(tx*1000, color="#d1495b", ls="--", lw=1)
    ax.annotate("T0 = 8,3 ms", xy=((t1+t2)*500, -.12), xytext=(1023.0, .105),
                arrowprops=dict(arrowstyle="->", color="#d1495b"), color="#d1495b")
    ax.set(xlabel="Thời gian (ms)", ylabel="Biên độ", title="Đo một chu kỳ trên waveform: studio_M1")
    fig.tight_layout()
    fig.savefig(OUT / "do_T0_thu_cong.png", dpi=180)
    plt.close(fig)


def run(model):
    OUT.mkdir(exist_ok=True)
    report = {"model": model, "test": {}}
    for path in sorted(TEST.glob("*.wav")):
        fs, x = read_wav(path)
        spans, summary = read_lab(path.with_suffix(".lab"))
        z = frame_features(x, fs, model["frame_ms"], model["hop_ms"], model["method"])
        z["label"] = np.array([label_at(t, spans) for t in z["t"]])
        z["summary"] = summary
        f = predict(z, model)
        report["test"][path.stem] = metrics(z, f)
        with (OUT / f"{path.stem}_frames.csv").open("w", encoding="utf-8") as csv:
            csv.write("time_s,F0_Hz,periodicity,RMS,lab_label\n")
            for t, f0, strength, energy, label in zip(z["t"], f, z["s"], z["e"], z["label"]):
                csv.write(f"{t:.6f},{f0:.4f}" if np.isfinite(f0) else f"{t:.6f},")
                csv.write(f",{strength:.5f},{energy:.6f},{label}\n")
        plot_contour(path, fs, x, z, f, spans, OUT / f"{path.stem}_ket_qua.png")
    plot_examples(model)
    plot_manual_period()
    (OUT / "ket_qua.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for name, m in report["test"].items():
        print(f"{name}: F1={m['f1']:.3f}, mean={m['F0mean']:.1f} (Δ{m['delta_mean']:+.1f}), std={m['F0std']:.1f} (Δ{m['delta_std']:+.1f})")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["train", "run", "all"], default="all", nargs="?")
    a = p.parse_args()
    model = train() if a.command in ("train", "all") else json.loads((OUT / "model.json").read_text(encoding="utf-8"))
    if a.command in ("run", "all"):
        run(model)

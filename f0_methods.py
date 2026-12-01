"""Frame-level ACF, AMDF and real-cepstrum pitch candidates.

The ACF/AMDF branches reuse the original project implementation. Cepstrum:
real(IFFT(log(max(abs(FFT(windowed_frame)), relative_floor)))).
Reference: https://www.mathworks.com/help/signal/ug/cepstrum-analysis.html
"""
from __future__ import annotations

import numpy as np
from scipy.fft import irfft, next_fast_len, rfft
from scipy.signal import find_peaks

import f0_project as core

METHODS = ("acf", "amdf", "cepstrum")


def candidate_grid(method):
    if method == 'acf':
        return [dict(window=w, peak_policy=p) for w in ('hann', 'rectangular')
                for p in ('highest', 'first_90_percent')]
    if method == 'amdf':
        return [dict(window=w, amdf_cutoff=c) for w in ('rectangular', 'hann') for c in (.35, .25)]
    if method == 'cepstrum':
        return [dict(window=w, fft_policy=p, relative_floor=1e-6)
                for w in ('hann', 'hamming') for p in ('padding_4x', 'next_power_of_two')]
    raise ValueError(method)


def frame_curve(frame, fs, method, settings=None):
    """Return the diagnostic curve, selected integer index and refined lag.

    Curve x-axis is lag (ACF/AMDF) or quefrency (cepstrum), in samples.
    For cepstrum the search ends before the circular negative-quefrency part.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    settings = settings or candidate_grid(method)[0]
    raw = np.asarray(frame, dtype=float).copy()
    raw -= raw.mean()
    n = len(raw)
    lo = max(2, int(fs / 400))
    hi = min(n - 2, int(fs / 70))
    if hi <= lo:
        raise ValueError("Frame/sample rate too short for the 70–400 Hz search.")
    windows = dict(hann=np.hanning, hamming=np.hamming, rectangular=np.ones)
    windowed = raw * windows[settings['window']](n)
    if method == "amdf":
        curve = np.ones(hi + 1)
        for tau in range(1, hi + 1):
            left, right = windowed[:-tau], windowed[tau:]
            denominator = .5 * (np.mean(abs(left)) + np.mean(abs(right))) + 1e-12
            curve[tau] = np.mean(abs(left - right)) / denominator
        peaks, _ = find_peaks(-curve[lo:hi + 1])
        peaks += lo
        if not len(peaks):
            peaks = np.array([lo + np.argmin(curve[lo:hi + 1])])
        qualified = peaks[curve[peaks] < settings['amdf_cutoff']]
        selected = int(qualified[0] if len(qualified) else peaks[np.argmin(curve[peaks])])
        maximized = -curve
        strength = float(np.clip(1 - curve[selected], 0, 1))
    elif method == "acf":
        y = windowed
        corr = np.correlate(y, y, mode="full")[n - 1:n + hi]
        energy = np.r_[0, np.cumsum(y * y)]
        lags = np.arange(hi + 1)
        norm = np.sqrt((energy[n - lags] - energy[0]) * (energy[n] - energy[lags]))
        curve = corr[:hi + 1] / np.maximum(norm, 1e-12)
        peaks, _ = find_peaks(curve[lo:hi + 1])
        peaks += lo
        if not len(peaks):
            peaks = np.array([lo + np.argmax(curve[lo:hi + 1])])
        maximum = float(np.max(curve[peaks]))
        selected = int(peaks[np.argmax(curve[peaks])])
        if settings['peak_policy'] == 'first_90_percent':
            qualified = peaks[curve[peaks] >= .9 * maximum]
            if len(qualified):
                selected = int(qualified[0])
        maximized = curve
        strength = float(np.clip(curve[selected], 0, 1))
    else:
        # Padding samples the log spectrum more densely; lag spacing is still 1/fs.
        nfft = next_fast_len(4 * n) if settings['fft_policy']=='padding_4x' else 1 << (n-1).bit_length()
        if nfft // 2 <= hi:
            nfft *= 2  # Keep the search inside positive quefrencies.
        magnitude = abs(rfft(windowed, n=nfft))
        floor = max(float(magnitude.max()) * settings['relative_floor'], 1e-12)
        cepstrum = irfft(np.log(np.maximum(magnitude, floor)), n=nfft)
        curve = cepstrum[:hi + 1]
        peaks, _ = find_peaks(curve[lo:hi + 1])
        peaks += lo
        if not len(peaks):
            peaks = np.array([lo + np.argmax(curve[lo:hi + 1])])
        selected = int(peaks[np.argmax(curve[peaks])])
        maximized = curve
        # Scale-free positive peak prominence relative to the search-band spread.
        # Its range differs from ACF/AMDF: each method gets its own fitted scaler.
        band = curve[lo:hi + 1]
        strength = float(max(0., curve[selected] - np.median(band)) /
                         max(float(np.std(band)), 1e-12))
    lag = float(selected)
    if lo < selected < hi:
        a, b, c = maximized[selected - 1:selected + 2]
        denominator = a - 2 * b + c
        delta = .5 * (a - c) / denominator if denominator < -1e-12 else 0.
        lag += float(np.clip(delta, -.5, .5))
    # Integer-lag rounding at 44.1 kHz can otherwise yield 400.91 Hz.
    lag = float(np.clip(lag, fs / 400., fs / 70.))
    silent = np.sqrt(np.mean(raw * raw)) <= 1e-12
    return dict(curve=curve, index=selected, lag=lag, f0=np.nan if silent else fs / lag,
                strength=0. if silent else strength, minlag=lo, maxlag=hi)


def extract(x, fs, method, frame_ms=25., hop_ms=10., settings=None):
    if method not in METHODS:
        raise ValueError(method)
    if not np.isfinite(x).all():
        raise ValueError("WAV contains non-finite samples.")
    n, hop = round(frame_ms * fs / 1000), round(hop_ms * fs / 1000)
    if n < 4 or hop < 1 or len(x) < n:
        raise ValueError("WAV is shorter than one valid frame.")
    settings = settings or candidate_grid(method)[0]
    if method == 'amdf' or (method == 'acf' and settings == candidate_grid('acf')[0]):
        branch = 'amdf_hann' if method == 'amdf' and settings['window']=='hann' else method
        z = core.frame_features(x, fs, frame_ms, hop_ms, branch,
                               edge_penalty=0., amdf_cutoff=settings.get('amdf_cutoff', .35))
        silent = z['e'] <= 1e-12
        z['f'][silent], z['s'][silent] = np.nan, 0.
        z['f'] = np.clip(z['f'], 70., 400.)
        return z
    t, f, s, e = [], [], [], []
    for center in range(n // 2, len(x) - (n - n // 2) + 1, hop):
        frame = x[center - n // 2:center - n // 2 + n].copy()
        frame -= frame.mean()
        result = frame_curve(frame, fs, method, settings)
        t.append(center / fs)
        f.append(result['f0'])
        s.append(result['strength'])
        e.append(float(np.sqrt(np.mean(frame * frame))))
    return dict(t=np.array(t), f=np.array(f), s=np.array(s), e=np.array(e))

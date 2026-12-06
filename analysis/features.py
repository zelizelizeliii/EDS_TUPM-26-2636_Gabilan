"""Acoustic feature extraction from a waveform (numpy / scipy only, no librosa needed)."""
import numpy as np
import pandas as pd
from scipy import signal
from scipy import stats as sps

from .config import BAND_EDGES

_EPS = 1e-12


def extract_features(y, fs):
    """Return a dict of clip-level acoustic features for waveform ``y`` sampled at ``fs`` Hz."""
    y = np.asarray(y, dtype=float)
    y = y - y.mean()
    rms = float(np.sqrt(np.mean(y ** 2)))
    peak = float(np.max(np.abs(y)))

    f, p = signal.welch(y, fs=fs, nperseg=min(2048, len(y)))
    pn = p / (p.sum() + _EPS)
    centroid = float(np.sum(f * pn))
    bandwidth = float(np.sqrt(np.sum(pn * (f - centroid) ** 2)))
    rolloff = float(f[min(np.searchsorted(np.cumsum(pn), 0.85), len(f) - 1)])
    flatness = float(np.exp(np.mean(np.log(p + _EPS))) / (np.mean(p) + _EPS))
    entropy = float(-np.sum(pn * np.log2(pn + _EPS)) / np.log2(len(pn)))

    lo, hi = BAND_EDGES
    _, _, z = signal.stft(y, fs=fs, nperseg=min(1024, len(y)))
    mag = np.abs(z)
    mag = mag / (mag.sum(axis=0, keepdims=True) + _EPS)
    flux = float(np.mean(np.sqrt(np.sum(np.diff(mag, axis=1) ** 2, axis=0)))) if mag.shape[1] > 1 else 0.0

    return {
        "rms": rms,
        "peak": peak,
        "crest_factor": peak / (rms + _EPS),
        "zero_crossing_rate": float(np.mean(np.signbit(y[:-1]) != np.signbit(y[1:]))),
        "kurtosis": float(sps.kurtosis(y)),
        "skewness": float(sps.skew(y)),
        "spectral_centroid": centroid,
        "spectral_bandwidth": bandwidth,
        "spectral_rolloff": rolloff,
        "spectral_flatness": flatness,
        "spectral_entropy": entropy,
        "dominant_freq": float(f[np.argmax(p)]),
        "spectral_flux": flux,
        "band_low_ratio": float(pn[f < lo].sum()),
        "band_mid_ratio": float(pn[(f >= lo) & (f < hi)].sum()),
        "band_high_ratio": float(pn[f >= hi].sum()),
    }


def window_features(y, fs, win_s=0.25, hop_s=0.05):
    """Features of short sliding windows over one clip (used by the animations and the dashboard)."""
    y = np.asarray(y, dtype=float)
    win, hop = int(win_s * fs), int(hop_s * fs)
    rows = []
    for start in range(0, len(y) - win + 1, hop):
        seg = y[start:start + win]
        seg = seg - seg.mean()
        f, p = signal.welch(seg, fs=fs, nperseg=min(1024, win))
        pn = p / (p.sum() + _EPS)
        rows.append({
            "time_s": (start + win / 2) / fs,
            "rms": float(np.sqrt(np.mean(seg ** 2))),
            "spectral_centroid": float(np.sum(f * pn)),
            "zero_crossing_rate": float(np.mean(np.signbit(seg[:-1]) != np.signbit(seg[1:]))),
        })
    return pd.DataFrame(rows)

"""Synthetic industrial machine sounds used ONLY as a runnable demo.

The sounds imitate the four MIMII machine types (fan, pump, slider, valve) with simple physical
models: tonal components, broadband noise, impulses and fault signatures. They are NOT real
recordings. Replace them with a real dataset (see README) for the final submission.
"""
import numpy as np
import pandas as pd
from scipy import signal
from scipy.io import wavfile

from .config import SAMPLE_CLIP_SECONDS, SAMPLES_DIR
from .features import extract_features

MACHINES = ("fan", "pump", "slider", "valve")
MACHINE_IDS = ("id_00", "id_02", "id_04")
FS = 16000
SNR_RANGE_DB = (6.0, 20.0)      # per-clip background-noise level


def _unit(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def _band_noise(rng, n, fs, lo, hi):
    sos = signal.butter(4, [lo, hi], btype="band", fs=fs, output="sos")
    return _unit(signal.sosfilt(sos, rng.standard_normal(n)))


def _impulses(n, fs, times, freq, decay, amp):
    """Damped sinusoids ('clicks') starting at each time in ``times`` (seconds)."""
    out = np.zeros(n)
    length = int(0.15 * fs)
    tt = np.arange(length) / fs
    burst = np.sin(2 * np.pi * freq * tt) * np.exp(-decay * tt)
    for t0, a in zip(times, np.atleast_1d(amp) * np.ones(len(times))):
        i = int(t0 * fs)
        if i < n:
            seg = burst[: n - i]
            out[i:i + len(seg)] += a * seg
    return out


def synth_clip(machine, condition, rng, fs=FS, dur=SAMPLE_CLIP_SECONDS, id_scale=1.0):
    """Create one waveform for ``machine`` in ``condition`` ('normal' / 'abnormal')."""
    n = int(fs * dur)
    t = np.arange(n) / fs
    abnormal = condition == "abnormal"
    sev = rng.uniform(0.08, 0.7) if abnormal else 0.0      # fault severity (many faults are subtle)

    if machine == "fan":
        f0 = rng.uniform(100, 125) * id_scale
        y = 0.9 * _band_noise(rng, n, fs, 80, 1800)
        for k, a in enumerate((0.6, 0.3, 0.15), start=1):
            y += a * np.sin(2 * np.pi * k * f0 * t + rng.uniform(0, 6.28))
        if abnormal:   # imbalance: strong low shaft tone, amplitude modulation, extra broadband noise
            y += sev * 0.7 * np.sin(2 * np.pi * (f0 / 7) * t)
            y *= 1 + 0.25 * sev * np.sin(2 * np.pi * (f0 / 7) * t)
            y += sev * 0.5 * _band_noise(rng, n, fs, 2500, 6000)
    elif machine == "pump":
        f0 = rng.uniform(190, 215) * id_scale
        y = 0.6 * _band_noise(rng, n, fs, 200, 3000)
        for k, a in enumerate((0.9, 0.5, 0.25), start=1):
            y += a * np.sin(2 * np.pi * k * f0 * t + rng.uniform(0, 6.28))
        if abnormal:   # cavitation: bursty high-frequency noise
            env = np.clip(np.sin(2 * np.pi * rng.uniform(8, 14) * t), 0, None) ** 2
            y += sev * 1.1 * env * _band_noise(rng, n, fs, 3000, 7500)
    elif machine == "slider":
        period = rng.uniform(0.45, 0.55)
        times = np.arange(rng.uniform(0, 0.2), dur, period)
        y = 0.35 * _band_noise(rng, n, fs, 100, 2500)
        y += _impulses(n, fs, times, rng.uniform(1100, 1300) * id_scale, 45, 1.6)
        if abnormal:   # worn rail: friction noise and extra irregular, ringing impacts
            y += sev * 0.6 * _band_noise(rng, n, fs, 1000, 4500)
            extra = rng.uniform(0, dur, size=int(2 + 4 * sev))
            y += _impulses(n, fs, extra, rng.uniform(2200, 3200), 25, 1.2 * sev)
    else:  # valve
        times = np.sort(rng.uniform(0.1, dur - 0.2, size=int(rng.integers(4, 7))))
        y = 0.25 * _band_noise(rng, n, fs, 60, 1200)
        y += _impulses(n, fs, times, rng.uniform(700, 900) * id_scale, 60, 1.5)
        if abnormal:   # sticking valve: longer ringing at higher frequency and a hissing leak
            y += _impulses(n, fs, times + 0.02, rng.uniform(2300, 2700), 18, 1.0 * sev)
            y += sev * 0.35 * _band_noise(rng, n, fs, 2000, 7000)
    return y, fs


def _add_noise(y, snr_db, rng):
    noise = rng.standard_normal(len(y))
    p_sig = np.mean(y ** 2)
    noise *= np.sqrt(p_sig / (10 ** (snr_db / 10)) / np.mean(noise ** 2))
    return y + noise


def generate_demo(seed=42, n_normal=40, n_abnormal=12, write_samples=True):
    """Return a raw feature DataFrame computed from synthetic waveforms (and write example WAVs)."""
    rng = np.random.default_rng(seed)
    rows, sample_done = [], set()
    cid = 0
    for machine in MACHINES:
        for mid in MACHINE_IDS:
            id_scale = 1 + 0.04 * MACHINE_IDS.index(mid)           # each machine unit sounds slightly different
            for condition, count in (("normal", n_normal), ("abnormal", n_abnormal)):
                for _ in range(count):
                    snr = round(float(rng.uniform(*SNR_RANGE_DB)), 1)
                    y, fs = synth_clip(machine, condition, rng, id_scale=id_scale)
                    y = _add_noise(y, snr, rng)
                    y = y / (np.max(np.abs(y)) * 1.1) * rng.uniform(0.6, 1.0)    # recording gain
                    feats = extract_features(y, fs)
                    rows.append({"clip_id": f"{machine}_{mid}_{condition}_{cid:05d}", "machine_type": machine,
                                 "machine_id": mid, "condition": condition, "sampling_rate": fs,
                                 "duration_s": len(y) / fs, "snr_db": snr, "data_source": "synthetic_demo", **feats})
                    cid += 1
                    if write_samples and (machine, condition) not in sample_done and mid == MACHINE_IDS[0]:
                        SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
                        wavfile.write(SAMPLES_DIR / f"{machine}_{condition}.wav", fs, (y * 32767).astype(np.int16))
                        sample_done.add((machine, condition))
    return inject_demo_noise(pd.DataFrame(rows), rng)


def inject_demo_noise(df, rng):
    """Deliberately dirty the raw demo table so the cleaning step has something real to do."""
    df = df.copy()
    feats = ["rms", "spectral_centroid", "kurtosis", "spectral_flux", "band_high_ratio"]
    for _ in range(12):                                            # missing measurements
        df.loc[rng.integers(0, len(df)), rng.choice(feats)] = np.nan
    idx = rng.choice(len(df), 3, replace=False)                    # inconsistent label spelling
    df.loc[idx[0], "condition"] = "Abnormal "
    df.loc[idx[1], "condition"] = "NORMAL"
    df.loc[idx[2], "machine_type"] = " Fan"
    df.loc[rng.integers(0, len(df)), "sampling_rate"] = -16000     # impossible value
    dup = df.sample(6, random_state=int(rng.integers(0, 1000)))    # accidental duplicate rows
    return pd.concat([df, dup], ignore_index=True)

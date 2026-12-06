"""Loading data: a feature CSV, or a folder of WAV files (MIMII-style layout) turned into features."""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import wavfile

from .config import SAMPLES_DIR, SAMPLE_CLIP_SECONDS
from .features import extract_features

_ID_RE = re.compile(r"^id[_-]?\d+$", re.I)


def load_features_csv(path):
    """Read a feature table. Required columns: clip_id, machine_type, machine_id, condition, sampling_rate."""
    df = pd.read_csv(path)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def read_wav(path):
    """Read a WAV file as a float mono waveform in [-1, 1]. Returns (y, fs)."""
    fs, y = wavfile.read(path)
    if np.issubdtype(y.dtype, np.integer):
        y = y.astype(np.float64) / np.iinfo(y.dtype).max
    else:
        y = y.astype(np.float64)
    if y.ndim > 1:
        y = y.mean(axis=1)
    return y, fs


def _parse_path(wav, root):
    """Infer machine_type, machine_id and condition from folders, e.g. .../fan/id_00/normal/0001.wav."""
    parts = [p for p in wav.relative_to(root).parts[:-1]]
    condition = next((p.lower() for p in reversed(parts) if p.lower() in ("normal", "abnormal")), None)
    idx = next((i for i, p in enumerate(parts) if _ID_RE.match(p)), None)
    machine_id = parts[idx] if idx is not None else "id_00"
    if idx:
        machine_type = parts[idx - 1]
    else:
        machine_type = parts[0] if parts else "machine"
    machine_type = re.sub(r"^-?\d+_?db_", "", machine_type, flags=re.I).lower()   # '6_dB_fan' -> 'fan'
    return machine_type, machine_id, condition


def build_features_from_wavs(root, data_source="wav_folder", max_per_group=None, save_samples=True):
    """Extract features from every ``.wav`` below ``root``. Layout: <machine_type>/<id_xx>/<normal|abnormal>/*.wav.

    ``max_per_group`` caps the number of files per (machine_type, machine_id, condition) for quick tests.
    One example clip per (machine_type, condition) is copied to data/samples for spectra and animations.
    """
    root = Path(root)
    wavs = sorted(root.rglob("*.wav"))
    if not wavs:
        raise FileNotFoundError(f"No .wav files found under {root}")
    rows, counts, saved = [], {}, set()
    for wav in wavs:
        machine, mid, cond = _parse_path(wav, root)
        if cond is None:
            continue
        key = (machine, mid, cond)
        counts[key] = counts.get(key, 0) + 1
        if max_per_group and counts[key] > max_per_group:
            continue
        y, fs = read_wav(wav)
        rows.append({"clip_id": f"{machine}_{mid}_{cond}_{wav.stem}", "machine_type": machine, "machine_id": mid,
                     "condition": cond, "sampling_rate": fs, "duration_s": len(y) / fs, "snr_db": np.nan,
                     "data_source": data_source, **extract_features(y, fs)})
        if save_samples and (machine, cond) not in saved:
            SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
            seg = y[: int(SAMPLE_CLIP_SECONDS * fs)]
            seg = seg / (np.max(np.abs(seg)) + 1e-12) * 0.9
            wavfile.write(SAMPLES_DIR / f"{machine}_{cond}.wav", fs, (seg * 32767).astype(np.int16))
            saved.add((machine, cond))
    if not rows:
        raise ValueError("WAV files were found but none sit in a 'normal' or 'abnormal' folder.")
    return pd.DataFrame(rows)


def load_sample_waveforms():
    """Return {(machine_type, condition): (y, fs)} for the example clips in data/samples."""
    out = {}
    for wav in sorted(SAMPLES_DIR.glob("*_*.wav")):
        machine, cond = wav.stem.rsplit("_", 1)
        if cond in ("normal", "abnormal"):
            out[(machine, cond)] = read_wav(wav)
    return out

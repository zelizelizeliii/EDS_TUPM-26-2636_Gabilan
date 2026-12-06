"""End-to-end pipeline: load -> clean -> statistics -> graphs -> animations -> saved tables."""
import argparse
import sys
from pathlib import Path

import pandas as pd

from . import cleaning, loading, stats, synthetic, visualization as viz
from .features import window_features
from .config import (ANIM_OUT, CLEAN_CSV, FEATURES, PROCESSED_DIR, RAW_CSV, RAW_DIR, STATIC_OUT, TABLE_OUT)


def _ensure_dirs():
    for d in (RAW_DIR, PROCESSED_DIR, STATIC_OUT, ANIM_OUT, TABLE_OUT):
        d.mkdir(parents=True, exist_ok=True)


def run(source="demo", path=None, max_per_group=None, seed=42, log=print):
    """Run the whole pipeline. ``source``: 'demo' (synthetic), 'csv' (feature table) or 'wav' (folder of WAVs)."""
    _ensure_dirs()

    # 1. load -----------------------------------------------------------------------
    if source == "demo":
        log("[1/5] Generating synthetic demo recordings and extracting features ...")
        raw = synthetic.generate_demo(seed=seed)
    elif source == "wav":
        log(f"[1/5] Extracting features from WAV files in {path} ...")
        raw = loading.build_features_from_wavs(path, max_per_group=max_per_group)
    elif source == "csv":
        log(f"[1/5] Loading feature table {path} ...")
        raw = loading.load_features_csv(path)
    else:
        raise ValueError(f"unknown source {source!r}")
    if source != "csv" or Path(path).resolve() != RAW_CSV.resolve():
        raw.to_csv(RAW_CSV, index=False)
    log(f"      raw table: {raw.shape[0]} rows x {raw.shape[1]} columns -> {RAW_CSV}")

    # 2. clean ----------------------------------------------------------------------
    log("[2/5] Cleaning ...")
    df, summary = cleaning.clean(raw)
    df.to_csv(CLEAN_CSV, index=False)
    summary.to_csv(TABLE_OUT / "cleaning_summary.csv", index=False)
    log(f"      clean table: {len(df)} rows -> {CLEAN_CSV}")

    # 3. statistics -----------------------------------------------------------------
    log("[3/5] Statistics and anomaly detection ...")
    feats = [f for f in FEATURES if f in df.columns]
    stats.dataset_overview(df).to_csv(TABLE_OUT / "dataset_overview.csv", index=False)
    stats.descriptive_by_condition(df, feats).to_csv(TABLE_OUT / "descriptive_stats_by_condition.csv", index=False)
    sep = stats.feature_separability(df, feats)
    sep.to_csv(TABLE_OUT / "feature_separability.csv", index=False)
    metrics, curves = stats.anomaly_detection(df, feats, seed=seed)
    metrics.to_csv(TABLE_OUT / "anomaly_detection_metrics.csv", index=False)

    # 4. static graphs --------------------------------------------------------------
    log("[4/5] Exporting static graphs ...")
    samples = loading.load_sample_waveforms()
    graphs = {
        "01_feature_distributions.png": lambda: viz.plot_feature_distributions(df, sep),
        "02_condition_comparison.png": lambda: viz.plot_condition_comparison(df, sep),
        "03_feature_separability_heatmap.png": lambda: viz.plot_separability_heatmap(sep),
        "04_feature_correlation.png": lambda: viz.plot_correlation(df),
        "05_pca_projection.png": lambda: viz.plot_pca(df),
        "06_roc_curves.png": lambda: viz.plot_roc(curves),
    }
    if samples:
        graphs["07_mean_spectra.png"] = lambda: viz.plot_mean_spectra(samples)
        graphs["08_spectrogram_comparison.png"] = lambda: viz.plot_spectrograms(samples)
    else:
        log("      (no example WAVs in data/samples: spectra and spectrograms skipped)")
    for name, make in graphs.items():
        viz.save_fig(make(), STATIC_OUT / name)
        log(f"      {name}")

    # 5. animations -----------------------------------------------------------------
    log("[5/5] Exporting animations ...")
    written = list(viz.animate_scatter_buildup(df, ANIM_OUT / "feature_scatter_buildup"))
    pairs = {m for m, c in samples if (m, "normal") in samples and (m, "abnormal") in samples}
    if pairs:
        machine = "pump" if "pump" in pairs else sorted(pairs)[0]
        written += viz.animate_sliding_window(samples, machine, ANIM_OUT / "sliding_window_spectrum")
        window_rows = []
        for (m, c), (y, fs) in sorted(samples.items()):
            w = window_features(y, fs)
            w.insert(0, "condition", c)
            w.insert(0, "machine_type", m)
            window_rows.append(w)
        pd.concat(window_rows).round(5).to_csv(TABLE_OUT / "window_features.csv", index=False)
        if len(pairs) >= 4:
            written += viz.animate_window_trajectories(samples, ANIM_OUT / "window_feature_trajectories")
    else:
        log("      (no waveform pairs: only the feature-based animation was produced)")
    for w in written:
        log(f"      {Path(w).name}")
    log("Done.")
    return df




def main(argv=None):
    ap = argparse.ArgumentParser(description="Acoustic anomaly detection pipeline")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--demo", action="store_true", help="use the synthetic demo data (default)")
    src.add_argument("--wav-dir", help="folder of WAV files laid out as <machine>/<id>/<normal|abnormal>/*.wav")
    src.add_argument("--features-csv", help="CSV with clip_id, machine_type, machine_id, condition, sampling_rate + features")
    ap.add_argument("--max-per-group", type=int, help="limit WAV files per machine/id/condition (quick test)")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)
    if a.wav_dir:
        run("wav", a.wav_dir, a.max_per_group, a.seed)
    elif a.features_csv:
        run("csv", a.features_csv, seed=a.seed)
    else:
        run("demo", seed=a.seed)


if __name__ == "__main__":
    sys.exit(main())

"""Central configuration: paths, feature lists and captions used by the pipeline and the web app."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SAMPLES_DIR = DATA_DIR / "samples"          # short example waveforms (.wav) used by spectra/animations

OUTPUT_DIR = BASE_DIR / "outputs"
STATIC_OUT = OUTPUT_DIR / "static"          # exported graphs (.png)
ANIM_OUT = OUTPUT_DIR / "animations"        # exported animations (.gif / .mp4)
TABLE_OUT = OUTPUT_DIR / "tables"           # numerical results (.csv)

RAW_CSV = RAW_DIR / "acoustic_features_raw.csv"
CLEAN_CSV = PROCESSED_DIR / "acoustic_features_clean.csv"

# --- dataset schema -------------------------------------------------------------
ID_COLUMNS = ["clip_id", "machine_type", "machine_id", "condition"]
META_COLUMNS = ["sampling_rate", "duration_s", "snr_db", "data_source"]
CONDITIONS = ("normal", "abnormal")

FEATURES = [
    "rms", "peak", "crest_factor", "zero_crossing_rate", "kurtosis", "skewness",
    "spectral_centroid", "spectral_bandwidth", "spectral_rolloff", "spectral_flatness",
    "spectral_entropy", "dominant_freq", "spectral_flux",
    "band_low_ratio", "band_mid_ratio", "band_high_ratio",
]

FEATURE_LABELS = {
    "rms": "RMS amplitude",
    "peak": "Peak amplitude",
    "crest_factor": "Crest factor (peak/RMS)",
    "zero_crossing_rate": "Zero-crossing rate",
    "kurtosis": "Kurtosis (impulsiveness)",
    "skewness": "Skewness",
    "spectral_centroid": "Spectral centroid (Hz)",
    "spectral_bandwidth": "Spectral bandwidth (Hz)",
    "spectral_rolloff": "Spectral roll-off 85% (Hz)",
    "spectral_flatness": "Spectral flatness",
    "spectral_entropy": "Spectral entropy (normalised)",
    "dominant_freq": "Dominant frequency (Hz)",
    "spectral_flux": "Spectral flux",
    "band_low_ratio": "Energy ratio 0-500 Hz",
    "band_mid_ratio": "Energy ratio 500-2000 Hz",
    "band_high_ratio": "Energy ratio > 2000 Hz",
}

# Band edges (Hz) used for the band energy ratios.
BAND_EDGES = (500.0, 2000.0)

SAMPLE_CLIP_SECONDS = 3.0

# --- captions for the protected research views -----------------------------------
FIGURE_INFO = {
    "01_feature_distributions.png": ("Feature distributions",
        "Histograms of the most separating features, normal vs abnormal, one column per machine type."),
    "02_condition_comparison.png": ("Condition comparison",
        "Box plots comparing normal and abnormal clips for four key features across machine types."),
    "03_feature_separability_heatmap.png": ("Feature separability",
        "Single-feature AUROC (direction ignored) for every feature and machine type. 0.5 = no separation."),
    "04_feature_correlation.png": ("Feature correlation",
        "Pearson correlation between acoustic features. Highly correlated features carry redundant information."),
    "05_pca_projection.png": ("PCA projection",
        "First two principal components of the standardised features per machine type."),
    "06_roc_curves.png": ("Anomaly detector ROC curves",
        "ROC curves of the detectors trained on normal clips only and tested on held-out normal + abnormal clips."),
    "07_mean_spectra.png": ("Mean power spectra",
        "Welch power spectral density of the example clip for each machine type and condition."),
    "08_spectrogram_comparison.png": ("Spectrogram comparison",
        "Short-time Fourier spectrograms of normal (left) and abnormal (right) example clips."),
}
ANIMATION_INFO = {
    "sliding_window_spectrum": ("Sliding window: waveform and spectrum",
        "A 0.25 s window slides over a normal and an abnormal clip while the window spectrum is redrawn."),
    "window_feature_trajectories": ("Window feature trajectories",
        "Spectral centroid computed per window over time for each machine type, normal vs abnormal."),
    "feature_scatter_buildup": ("Feature space build-up",
        "Clips appear one by one in the RMS / spectral-centroid plane, coloured by condition."),
}
TABLE_INFO = {
    "dataset_overview.csv": "Clip counts per machine type, machine ID and condition.",
    "cleaning_summary.csv": "Each cleaning step with the number of rows / values it affected.",
    "descriptive_stats_by_condition.csv": "Mean, standard deviation, median and quartiles of each feature per machine type and condition.",
    "feature_separability.csv": "Mann-Whitney U test, Benjamini-Hochberg q-value, Cohen's d and single-feature AUROC.",
    "anomaly_detection_metrics.csv": "Held-out AUROC / average precision / TPR / FPR of the anomaly detectors.",
    "window_features.csv": "Window-level RMS, centroid and zero-crossing rate of the example clips (drives the dashboard animation).",
}

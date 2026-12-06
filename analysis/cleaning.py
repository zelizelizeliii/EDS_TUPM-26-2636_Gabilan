"""Cleaning of the raw feature table. Every step is logged to a summary table."""
import numpy as np
import pandas as pd

from .config import CONDITIONS, FEATURES, ID_COLUMNS

_COND_ALIASES = {"normal": "normal", "ok": "normal", "healthy": "normal", "0": "normal",
                 "abnormal": "abnormal", "anomaly": "abnormal", "anomalous": "abnormal",
                 "faulty": "abnormal", "fault": "abnormal", "1": "abnormal"}


def clean(df, features=None):
    """Return ``(clean_df, summary_df)``.

    Steps: standardise labels -> drop rows without IDs/labels -> drop duplicate clips -> invalidate impossible
    values -> drop rows with too many missing features -> impute remaining gaps with the per-machine-type
    median -> flag (not remove) robust outliers. Outliers are kept on purpose: in anomaly detection the
    unusual clips ARE the signal. Imputation never uses the condition label, so it cannot leak it.
    """
    features = [f for f in (features or FEATURES) if f in df.columns]
    log = []

    def step(name, affected, detail=""):
        log.append({"step": name, "rows_after": len(out), "items_affected": int(affected), "detail": detail})

    out = df.copy()
    step("0. raw table loaded", len(out), f"{len(features)} feature columns")

    original = out[["machine_type", "machine_id", "condition"]].astype("string").copy()
    for col in ("machine_type", "machine_id", "condition"):
        out[col] = out[col].astype("string").str.strip().str.lower()
    out["condition"] = out["condition"].map(_COND_ALIASES)
    changed = int((original.fillna("") != out[["machine_type", "machine_id", "condition"]].astype("string").fillna("")).any(axis=1).sum())
    step("1. standardise text labels", changed, "trim/lower-case, map condition aliases to normal/abnormal")

    before = len(out)
    out = out.dropna(subset=ID_COLUMNS[1:]).copy()
    step("2. drop rows missing machine/label", before - len(out), "machine_type, machine_id or condition missing/unknown")

    before = len(out)
    out = out.drop_duplicates(subset=[c for c in out.columns if c != "clip_id"] or None)
    out = out.drop_duplicates(subset="clip_id", keep="first")
    step("3. drop duplicate clips", before - len(out), "identical rows or repeated clip_id")

    bad = 0
    if "sampling_rate" in out:
        mask = ~(pd.to_numeric(out["sampling_rate"], errors="coerce") > 0)
        bad += int(mask.sum())
        out.loc[mask, "sampling_rate"] = np.nan
        out["sampling_rate"] = pd.to_numeric(out["sampling_rate"], errors="coerce")
        out["sampling_rate"] = out.groupby("machine_type")["sampling_rate"].transform(lambda s: s.fillna(s.mode().iloc[0] if s.notna().any() else np.nan))
    for col in features:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out[features] = out[features].replace([np.inf, -np.inf], np.nan)
    for col in ("rms", "peak"):
        if col in out:
            neg = out[col] <= 0
            bad += int(neg.sum())
            out.loc[neg, col] = np.nan
    step("4. invalidate impossible values", bad, "sampling_rate <= 0, rms/peak <= 0, non-finite numbers")

    before = len(out)
    too_many = out[features].isna().mean(axis=1) > 0.3
    out = out[~too_many].copy()
    step("5. drop rows with >30% missing features", before - len(out))

    missing = int(out[features].isna().sum().sum())
    out[features] = out.groupby("machine_type")[features].transform(lambda s: s.fillna(s.median()))
    step("6. impute missing values (median per machine_type)", missing, "label-free imputation")

    flagged = pd.Series(False, index=out.index)
    for _, idx in out.groupby("machine_type").groups.items():
        sub = out.loc[idx, features]
        med = sub.median()
        mad = (sub - med).abs().median().replace(0, np.nan)
        z = 0.6745 * (sub - med) / mad
        flagged.loc[idx] = (z.abs() > 6).any(axis=1)
    out["outlier_flag"] = flagged
    step("7. flag robust outliers (kept)", int(flagged.sum()), "|modified z| > 6 in any feature; rows are retained")

    out = out[~out["condition"].isin([None, pd.NA]) & out["condition"].isin(CONDITIONS)].reset_index(drop=True)
    for col in ("machine_type", "machine_id", "condition"):
        out[col] = out[col].astype(str)
    return out, pd.DataFrame(log)

"""Helpers used by the Flask dashboard (kept free of Flask imports so they can be tested)."""
import pandas as pd

from .config import CLEAN_CSV, FEATURES, TABLE_OUT

_cache = {"mtime": None, "df": None}


def get_clean_data():
    """Load the cleaned dataset (re-read only when the file changes). Returns None if it does not exist yet."""
    if not CLEAN_CSV.exists():
        return None
    mtime = CLEAN_CSV.stat().st_mtime
    if _cache["mtime"] != mtime:
        _cache["df"], _cache["mtime"] = pd.read_csv(CLEAN_CSV), mtime
    return _cache["df"]


def read_table(name):
    path = TABLE_OUT / name
    return pd.read_csv(path) if path.exists() else None


def filter_data(df, machine_type="all", condition="all"):
    if machine_type != "all":
        df = df[df["machine_type"] == machine_type]
    if condition != "all":
        df = df[df["condition"] == condition]
    return df


def kpis(df):
    n_abn = int((df["condition"] == "abnormal").sum())
    return {"clips": len(df), "normal": len(df) - n_abn, "abnormal": n_abn,
            "abnormal_pct": round(100 * n_abn / len(df), 1) if len(df) else 0.0,
            "machines": df["machine_id"].nunique(), "types": df["machine_type"].nunique(),
            "sampling_rates": sorted(int(x) for x in df["sampling_rate"].dropna().unique()),
            "data_sources": sorted(df["data_source"].dropna().unique()) if "data_source" in df else []}


def feature_summary(df, feature):
    """Summary of one feature for normal vs abnormal (mean, std, median, count) per machine type."""
    if feature not in FEATURES or df.empty:
        return pd.DataFrame()
    t = df.groupby(["machine_type", "condition"])[feature].agg(["count", "mean", "std", "median"]).reset_index()
    return t.round(4)

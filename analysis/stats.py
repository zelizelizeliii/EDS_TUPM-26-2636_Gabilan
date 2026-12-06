"""Statistics and anomaly-detection baselines."""
import numpy as np
import pandas as pd
from scipy import stats as sps
from sklearn.covariance import LedoitWolf
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve
from sklearn.preprocessing import StandardScaler

from .config import FEATURES


def dataset_overview(df):
    t = (df.groupby(["machine_type", "machine_id", "condition"]).size().unstack("condition", fill_value=0)
           .reindex(columns=["normal", "abnormal"], fill_value=0).reset_index())
    t["total"] = t["normal"] + t["abnormal"]
    t["abnormal_pct"] = (100 * t["abnormal"] / t["total"]).round(1)
    sr = df.groupby(["machine_type", "machine_id"])["sampling_rate"].agg(lambda s: int(s.mode().iloc[0])).rename("sampling_rate_hz")
    return t.merge(sr.reset_index(), on=["machine_type", "machine_id"])


def descriptive_by_condition(df, features=FEATURES):
    rows = []
    for (m, c), g in df.groupby(["machine_type", "condition"]):
        for f in features:
            s = g[f]
            rows.append({"machine_type": m, "condition": c, "feature": f, "count": int(s.count()),
                         "mean": s.mean(), "std": s.std(), "min": s.min(), "q25": s.quantile(0.25),
                         "median": s.median(), "q75": s.quantile(0.75), "max": s.max()})
    return pd.DataFrame(rows).round(5)


def _benjamini_hochberg(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    q = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty_like(q)
    out[order] = np.clip(q, 0, 1)
    return out


def feature_separability(df, features=FEATURES):
    """Per machine type and feature: Mann-Whitney U, BH q-value, Cohen's d and single-feature AUROC."""
    rows = []
    for m, g in df.groupby("machine_type"):
        n, a = g[g.condition == "normal"], g[g.condition == "abnormal"]
        if len(n) < 3 or len(a) < 3:
            continue
        for f in features:
            x, y = n[f].to_numpy(), a[f].to_numpy()
            u, p = sps.mannwhitneyu(y, x, alternative="two-sided")
            auroc = u / (len(x) * len(y))
            pooled = np.sqrt(((len(x) - 1) * x.var(ddof=1) + (len(y) - 1) * y.var(ddof=1)) / (len(x) + len(y) - 2))
            rows.append({"machine_type": m, "feature": f, "n_normal": len(x), "n_abnormal": len(y),
                         "mean_normal": x.mean(), "mean_abnormal": y.mean(),
                         "cohens_d": (y.mean() - x.mean()) / pooled if pooled > 0 else np.nan,
                         "auroc": auroc, "auroc_sep": max(auroc, 1 - auroc), "p_value": p})
    t = pd.DataFrame(rows)
    t["q_value_bh"] = _benjamini_hochberg(t["p_value"])
    t["significant_q<0.05"] = t["q_value_bh"] < 0.05
    return t.sort_values(["machine_type", "auroc_sep"], ascending=[True, False]).round(5).reset_index(drop=True)


def anomaly_detection(df, features=FEATURES, seed=42, train_frac=0.7):
    """Train on NORMAL clips only (per machine type); test on held-out normal + all abnormal clips.

    Two detectors: Isolation Forest and a Mahalanobis-distance baseline (Ledoit-Wolf covariance).
    Returns (metrics_df, curves) where curves[(machine, model)] = (fpr, tpr, auroc).
    """
    rows, curves = [], {}
    for m, g in df.groupby("machine_type"):
        normal, abnormal = g[g.condition == "normal"], g[g.condition == "abnormal"]
        if len(normal) < 10 or len(abnormal) < 3:
            continue
        train = normal.sample(frac=train_frac, random_state=seed)
        test = pd.concat([normal.drop(train.index), abnormal])
        y = (test.condition == "abnormal").astype(int).to_numpy()
        sc = StandardScaler().fit(train[features])
        xtr, xte = sc.transform(train[features]), sc.transform(test[features])

        iso = IsolationForest(n_estimators=300, random_state=seed).fit(xtr)
        lw = LedoitWolf().fit(xtr)
        scorers = {
            "isolation_forest": (-iso.score_samples(xtr), -iso.score_samples(xte)),
            "mahalanobis": (lw.mahalanobis(xtr), lw.mahalanobis(xte)),
        }
        for name, (s_tr, s_te) in scorers.items():
            thr = np.percentile(s_tr, 95)                         # 5% false alarms allowed on training normals
            pred = s_te > thr
            fpr, tpr, _ = roc_curve(y, s_te)
            auroc = roc_auc_score(y, s_te)
            curves[(m, name)] = (fpr, tpr, auroc)
            rows.append({"machine_type": m, "model": name, "n_train_normal": len(train),
                         "n_test_normal": int((y == 0).sum()), "n_test_abnormal": int((y == 1).sum()),
                         "auroc": auroc, "average_precision": average_precision_score(y, s_te),
                         "tpr_at_threshold": pred[y == 1].mean(), "fpr_at_threshold": pred[y == 0].mean()})
    return pd.DataFrame(rows).round(4), curves

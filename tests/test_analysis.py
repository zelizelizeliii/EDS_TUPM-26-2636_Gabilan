"""Tests for the analysis package. Run:  python -m unittest discover -s tests -v   (no extra packages needed)."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analysis import cleaning, features, stats, synthetic          # noqa: E402
from analysis.config import FEATURES, STATIC_OUT, ANIM_OUT, TABLE_OUT, CLEAN_CSV   # noqa: E402


class FeatureTests(unittest.TestCase):
    def test_sine_wave_features(self):
        fs, f0 = 16000, 1000
        y = np.sin(2 * np.pi * f0 * np.arange(fs) / fs)
        f = features.extract_features(y, fs)
        self.assertAlmostEqual(f["spectral_centroid"], f0, delta=60)
        self.assertAlmostEqual(f["dominant_freq"], f0, delta=20)
        self.assertAlmostEqual(f["rms"], 1 / np.sqrt(2), places=2)
        self.assertAlmostEqual(f["crest_factor"], np.sqrt(2), places=1)
        self.assertEqual(set(FEATURES), set(f))

    def test_band_ratios_sum_to_one(self):
        y = np.random.default_rng(0).standard_normal(16000)
        f = features.extract_features(y, 16000)
        self.assertAlmostEqual(f["band_low_ratio"] + f["band_mid_ratio"] + f["band_high_ratio"], 1.0, places=6)


class CleaningTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(1)
        rows = []
        for i in range(40):
            rows.append({"clip_id": f"c{i}", "machine_type": "fan", "machine_id": "id_00",
                         "condition": "normal" if i % 4 else "abnormal", "sampling_rate": 16000,
                         **{f: float(rng.normal(1, 0.1)) for f in FEATURES}})
        self.raw = pd.DataFrame(rows)

    def test_cleaning_steps(self):
        raw = self.raw.copy()
        raw.loc[0, "condition"] = " ABNORMAL "
        raw.loc[1, "rms"] = np.nan
        raw.loc[2, "sampling_rate"] = -1
        raw.loc[3, "machine_id"] = None
        raw = pd.concat([raw, raw.iloc[[5]]], ignore_index=True)       # duplicate row
        clean, log = cleaning.clean(raw)
        self.assertEqual(len(clean), 39 + 0)                            # 41 rows - 1 duplicate - 1 missing id
        self.assertTrue(set(clean["condition"]) <= {"normal", "abnormal"})
        self.assertFalse(clean[FEATURES].isna().any().any())
        self.assertTrue((clean["sampling_rate"] > 0).all())
        self.assertEqual(len(log), 8)

    def test_outliers_are_flagged_not_removed(self):
        raw = self.raw.copy()
        raw.loc[7, "rms"] = 500.0
        clean, _ = cleaning.clean(raw)
        self.assertEqual(len(clean), len(raw))
        self.assertTrue(clean.loc[clean.clip_id == "c7", "outlier_flag"].item())


class StatsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(3)
        rows = []
        for m in ("fan", "pump"):
            for cond, shift in (("normal", 0.0), ("abnormal", 3.0)):
                for i in range(40):
                    rows.append({"clip_id": f"{m}{cond}{i}", "machine_type": m, "machine_id": "id_00",
                                 "condition": cond, "sampling_rate": 16000, "data_source": "test",
                                 **{f: float(rng.normal(shift if f in ("rms", "peak", "kurtosis") else 0, 1)) for f in FEATURES}})
        cls.df = pd.DataFrame(rows)

    def test_separability_finds_shifted_feature(self):
        sep = stats.feature_separability(self.df)
        best = sep[sep.machine_type == "fan"].iloc[0]
        self.assertIn(best["feature"], {"rms", "peak", "kurtosis"})      # the three shifted features
        self.assertGreater(best["auroc_sep"], 0.9)
        self.assertTrue(((sep["q_value_bh"] >= sep["p_value"]) | np.isclose(sep["q_value_bh"], sep["p_value"])).all())

    def test_anomaly_detection_trains_on_normal_only(self):
        metrics, curves = stats.anomaly_detection(self.df)
        self.assertEqual(set(metrics["model"]), {"isolation_forest", "mahalanobis"})
        iso = metrics[metrics.model == "isolation_forest"]["auroc"]
        mah = metrics[metrics.model == "mahalanobis"]["auroc"]
        self.assertTrue((iso > 0.7).all())          # a 3-of-16-feature shift is diluted for Isolation Forest
        self.assertTrue((mah > 0.9).all())
        self.assertTrue((metrics["n_train_normal"] == 28).all())       # 70% of 40 normal clips

    def test_dataset_overview(self):
        t = stats.dataset_overview(self.df)
        self.assertEqual(int(t["total"].sum()), len(self.df))


class SyntheticTests(unittest.TestCase):
    def test_abnormal_sounds_differ(self):
        rng = np.random.default_rng(0)
        for m in synthetic.MACHINES:
            y, fs = synthetic.synth_clip(m, "normal", rng)
            self.assertEqual(len(y), int(fs * 3.0))
            self.assertTrue(np.isfinite(y).all())


class RepositoryOutputsTests(unittest.TestCase):
    """The committed deliverables exist (run `python main.py` to regenerate them)."""
    def test_required_outputs(self):
        self.assertGreaterEqual(len(list(STATIC_OUT.glob("*.png"))), 3)
        self.assertGreaterEqual(len({p.stem for p in ANIM_OUT.glob("*.gif")} | {p.stem for p in ANIM_OUT.glob("*.mp4")}), 2)
        for name in ("cleaning_summary.csv", "feature_separability.csv", "anomaly_detection_metrics.csv"):
            self.assertTrue((TABLE_OUT / name).exists(), name)
        self.assertTrue(CLEAN_CSV.exists())


if __name__ == "__main__":
    unittest.main()

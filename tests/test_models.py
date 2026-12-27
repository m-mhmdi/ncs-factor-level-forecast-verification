import unittest

import numpy as np
import pandas as pd

from ncs_forecasts.data import factor_samples, match_records
from tests.fixtures import synthetic_records
from ncs_forecasts.models import Settings, evaluate, grouped_folds, summarize


class ModelTests(unittest.TestCase):
    def test_no_target_leakage(self):
        groups = np.repeat(np.arange(27), np.arange(27) % 3 + 1)
        seen = np.zeros(len(groups))
        for train, test in grouped_folds(groups, 5, seed=42):
            self.assertFalse(set(groups[train]) & set(groups[test]))
            seen[test] += 1
        np.testing.assert_array_equal(seen, 1)

    def test_pooled_loss_and_mean_correlation(self):
        repeats = pd.DataFrame({
            "factor": "GRV", "feature_set": "Forecast only", "model": "ridge", "n": 50,
            "train_sse": [1, 2], "train_reference": [2, 4],
            "test_sse": [2, 7], "test_reference": [2, 6],
            "baseline_rho": [0.4, 0.4], "rho": [0.3, 0.6], "delta_rho": [-0.1, 0.2],
        })
        row = summarize(repeats).iloc[0]
        self.assertAlmostEqual(row.test_r2_skill, -0.125)
        self.assertAlmostEqual(row.r2_overfit_gap, 0.625)
        self.assertAlmostEqual(row.pooled_model_spearman, 0.45)
        self.assertAlmostEqual(row.pooled_delta_spearman, 0.05)

    def test_both_tasks_and_three_model_families(self):
        pairs = match_records(synthetic_records(targets=140))
        samples = factor_samples(pairs)
        settings = Settings(folds=3, repeats=2, trees=6, iterations=8)
        table, details = evaluate(pairs, samples, settings)
        self.assertEqual(len(table), 18)
        self.assertEqual(len(details), 36)
        self.assertTrue(np.isfinite(table.test_r2_skill).all())
        self.assertTrue(table.repeats_with_rho.eq(2).all())
        for factor in table.factor.unique():
            subset = details[details.factor == factor]
            self.assertTrue(subset.groupby("repeat").test_reference.nunique().eq(1).all())


if __name__ == "__main__":
    unittest.main()

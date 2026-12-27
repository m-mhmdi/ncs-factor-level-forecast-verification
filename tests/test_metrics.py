import unittest

import numpy as np
import pandas as pd

from ncs_forecasts.data import GEOMETRY, PRINCIPAL, factor_samples, match_records
from tests.fixtures import synthetic_records
from ncs_forecasts.geology import associations, cramers_v, epsilon_squared, redundancy
from ncs_forecasts.metrics import coverage, geometry, pairwise, strength, summary, temporal


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.sample = pd.DataFrame({
            "forecast": [2, 2, 2, 3, 1], "result": [1, 2, 4, 1, 4],
            "low": [1, 1, 1, 2, np.nan], "high": [2, 2, 3, 4, np.nan],
            "target": [0, 0, 1, 2, 3], "year": [1994, 1995, 1996, 1997, 1999],
        }, index=[1, 4, 8, 12, 16])
        self.sample["ratio"] = self.sample.result / self.sample.forecast
        self.sample["error"] = np.log(self.sample.ratio)

    def test_signed_error_and_coverage(self):
        stats = summary(self.sample)
        self.assertEqual(stats["N"], 5)
        self.assertEqual(stats["targets"], 4)
        self.assertAlmostEqual(stats["bias"], 0.0)
        self.assertAlmostEqual(stats["typical_error"], np.log(2))
        self.assertEqual(stats["Nint"], 4)
        self.assertEqual(stats["Nint_targets"], 3)
        self.assertEqual([stats[key] for key in ("below", "within", "above")], [1, 2, 1])
        self.assertTrue(np.isnan(coverage(self.sample.iloc[4:])["within_pct"]))

    def test_nested_intersections_use_pair_ids(self):
        samples = {name: self.sample.copy() for name in GEOMETRY}
        samples["Area"] = samples["Area"].drop(index=8).iloc[::-1]
        samples["Thickness"].loc[4, "low"] = np.nan
        samples["Area"].loc[1, "low"] = 1.5
        result = geometry(samples)
        self.assertEqual(result.N.tolist(), [4] * 3)
        self.assertEqual(result.Nint.tolist(), [2] * 3)
        self.assertEqual(result.within_pct.tolist(), [50, 0, 50])
        self.assertEqual(samples["GRV"].low.count(), 4)

    def test_pairwise_and_time_samples(self):
        samples = {name: self.sample.copy() for name in PRINCIPAL}
        samples["GRV"] = self.sample.iloc[::-1]
        s1 = pairwise(samples)
        self.assertEqual(len(s1), 15)
        np.testing.assert_allclose(s1.rho_error, 1)
        self.assertEqual(temporal(samples).start.unique().tolist(), [1990, 1995])
        self.assertEqual(strength(-0.30), "moderate")
        self.assertEqual(strength(0.50), "strong")

    def test_bias_corrections(self):
        d = pd.DataFrame({"x": [1, 1, 2, 2], "y": [0, 1, 0, 1]})
        self.assertAlmostEqual(epsilon_squared(d), -0.5)
        self.assertAlmostEqual(cramers_v(d.x, d.y), 0)
        self.assertAlmostEqual(cramers_v(d.x, d.x), 1)

    def test_association_family_and_redundancy(self):
        pairs = match_records(synthetic_records())
        s2 = associations(pairs, factor_samples(pairs))
        self.assertEqual(len(s2), 54)
        self.assertTrue(s2.q.between(0, 1).all())
        self.assertTrue((s2.q >= s2.p - 1e-12).all())
        self.assertTrue(s2.sort_values("p").q.is_monotonic_increasing)
        matrix = redundancy(pairs)
        np.testing.assert_allclose(matrix, matrix.T)
        np.testing.assert_allclose(np.diag(matrix), 1)


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from ncs_forecasts.data import (
    FACTORS, FRACTILES, STATUS, factor_samples, match_records, read_records,
)
from tests.fixtures import synthetic_records


class DataTests(unittest.TestCase):
    def setUp(self):
        key = {"Well name": "A", "Prospect name": "Alpha"}
        self.pre = {**key, STATUS: "PROGNOSIS", FRACTILES[0]: 0.9, FRACTILES[1]: 0.1}
        self.post = {**key, STATUS: "RESULT", "Discovery?": "YES", "Completion date": "2008-02-20"}
        for field in FACTORS.values():
            self.pre[field + " Mean"] = 0.4
            self.pre[field + " Min"] = 0.2
            self.pre[field + " Max"] = 0.6
            self.post[field + " Mean"] = 0.5

    def samples(self):
        return factor_samples(match_records(pd.DataFrame([self.pre, self.post])))

    def test_decreasing_transforms_reverse_endpoints(self):
        samples = self.samples()
        hc = samples["S_HC"].iloc[0]
        self.assertTrue(hc.documented)
        np.testing.assert_allclose([hc.low, hc.forecast, hc.high, hc.result], [0.4, 0.6, 0.8, 0.5])
        gas = samples["1/Bg"].iloc[0]
        np.testing.assert_allclose(
            [gas.low, gas.forecast, gas.high, gas.result], [1 / 0.6, 2.5, 5, 2]
        )
        self.assertEqual(samples["1/Bo"].forecast.iloc[0], 0.4)

    def test_repeated_forecasts_share_one_target(self):
        other = {**self.pre, "Rock Vol Mean": 0.7}
        raw = pd.DataFrame([self.pre, self.post, other, {**other, "Prospect name": "Beta"}])
        pairs = match_records(raw)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(pairs.target.nunique(), 1)
        self.assertEqual(pairs.attrs["audit"]["unmatched_prognoses"], 1)
        self.assertEqual(factor_samples(pairs)["GRV"].forecast.tolist(), [0.4, 0.7])

    def test_ambiguous_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, "Multiple results"):
            match_records(pd.DataFrame([self.pre, self.post, self.post]))
        self.pre["Prospect name"] = ""
        with self.assertRaisesRegex(ValueError, "Missing well"):
            self.samples()

    def test_factor_specific_eligibility(self):
        self.post.update({"Rock Vol Mean": 0, "Bg Mean": -1, "Water Sat Mean": 1})
        self.pre["Porosity Min"] = np.nan
        samples = self.samples()
        for factor in ("GRV", "S_HC", "1/Bg"):
            self.assertTrue(samples[factor].empty)
        self.assertEqual(len(samples["phi"]), 1)
        self.assertTrue(samples["phi"].low.isna().all())

    def test_reversed_and_degenerate_reported_ranges(self):
        self.pre.update({"Area Min": 0.6, "Area Max": 0.2, "Porosity Max": 0.2})
        samples = self.samples()
        area = samples["Area"].iloc[0]
        self.assertEqual((area.low, area.high), (0.2, 0.6))
        self.assertFalse(area.documented)
        self.assertFalse(samples["phi"].documented.iloc[0])
        self.assertTrue(samples["phi"].high.isna().all())

    def test_workbook_and_csv(self):
        d = synthetic_records(targets=25)
        with tempfile.TemporaryDirectory() as path:
            folder = Path(path)
            d.to_csv(folder / "data.csv", index=False)
            d.to_excel(folder / "data.xlsx", sheet_name="Data", index=False)
            a = match_records(read_records(folder / "data.csv"))
            b = match_records(read_records(folder / "data.xlsx"))
            self.assertEqual(a.attrs["audit"], b.attrs["audit"])
            self.assertEqual(a.discovery.sum(), 23)
            d.to_excel(folder / "unresolved.xlsx", sheet_name="New Wells", index=False)
            with self.assertRaisesRegex(ValueError, "public NOD release"):
                read_records(folder / "unresolved.xlsx")


if __name__ == "__main__":
    unittest.main()

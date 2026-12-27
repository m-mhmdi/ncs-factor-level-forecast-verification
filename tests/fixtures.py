"""Synthetic prognosis and result records for a local test run."""

import numpy as np
import pandas as pd

from ncs_forecasts.data import FACTORS, FRACTILES, STATUS


def synthetic_records(seed=73, targets=240):
    rng = np.random.default_rng(seed)
    records = []
    for i in range(targets):
        setting = rng.integers(3)
        depth = rng.uniform(900, 4200)
        key = {"Well name": f"W{i:04d}", "Prospect name": f"Example {i}"}
        post = {
            **key, STATUS: "RESULT", "Discovery?": "NO" if i % 7 == 0 else "YES",
            "Completion date": f"{1995 + i % 25}-06-01",
        }
        pre = {
            **key, STATUS: "PROGNOSIS",
            "Trap Type": rng.choice(["Structural", "Stratigraphic"]),
            "NPD Play": f"Play {setting}",
            "Reservoir Lithos": f"Unit {rng.integers(4)}",
            "Reservoir Chron": f"Interval {setting}",
            "Stratigraphic age at TD": f"Age {rng.integers(3)}",
            "Structural element/ Province": f"Region {rng.integers(3)}",
            "Top Prospect Depth Mean": depth,
            "Temp Reservoir": 8 + depth * 0.03 + rng.normal(0, 8),
            "Pressure Reservoir": depth * rng.uniform(0.09, 0.15),
        }
        central = {
            "GRV": rng.lognormal(), "N/G": rng.uniform(0.3, 0.8),
            "phi": rng.uniform(0.1, 0.3), "S_HC": rng.uniform(0.15, 0.5),
            "1/Bo": rng.uniform(0.5, 0.8), "1/Bg": rng.uniform(0.002, 0.01),
            "Area": rng.lognormal(2, 0.7), "Thickness": rng.lognormal(3, 0.5),
        }
        for factor, field in FACTORS.items():
            scale = 0.45 if factor in ("GRV", "Area", "Thickness") else 0.12
            value = central[factor]
            shift = -0.12 * setting if factor == "GRV" else 0
            result = value * np.exp(rng.normal(shift, scale))
            if factor in ("N/G", "S_HC", "phi"):
                result = min(result, 0.98)
            post[field + " Mean"] = result
            pre[field + " Mean"] = value
            if rng.random() < 0.85:
                pre[field + " Min"] = value * np.exp(-scale)
                pre[field + " Max"] = value * np.exp(scale)
        if rng.random() < 0.7:
            pre[FRACTILES[0]], pre[FRACTILES[1]] = 0.9, 0.1
        records.extend([pre, post])
        if i % 11 == 0:
            revised = pre.copy()
            revised["Rock Vol Mean"] *= 0.95
            records.append(revised)
    return pd.DataFrame.from_records(records)

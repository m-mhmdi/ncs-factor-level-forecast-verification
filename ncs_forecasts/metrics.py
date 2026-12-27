"""Factor-level diagnostics and matched samples for the comparisons."""

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .data import FRACTILES, GEOMETRY, PRINCIPAL

MIN_COUNT = 15


def rank_correlation(x, y):
    if len(x) < 3 or x.nunique() < 2 or y.nunique() < 2:
        return np.nan
    return float(spearmanr(x, y).statistic)


def coverage(d):
    """Count ties at either bound as covered."""
    ranges = d.dropna(subset=["low", "high"])
    n = len(ranges)
    below = int((ranges.result < ranges.low).sum())
    above = int((ranges.result > ranges.high).sum())
    out = {"Nint": n, "Nint_targets": ranges.target.nunique()}
    for label, count in (("below", below), ("within", n - below - above), ("above", above)):
        out[label] = count
        out[label + "_pct"] = 100 * count / n if n else np.nan
    return out


def summary(d):
    return {
        "N": len(d), "targets": d.target.nunique(),
        "bias": d.error.median(), "typical_error": d.error.abs().median(),
        "median_ratio": d.ratio.median(), "rho": rank_correlation(d.forecast, d.result),
        "overestimated_pct": 100 * (d.result < d.forecast).mean(),
        **coverage(d),
    }


def factor_performance(samples):
    return pd.DataFrame([{"factor": f, **summary(d)} for f, d in samples.items()])


def interval_table(samples):
    rows = []
    for factor, sample in samples.items():
        for label, frame in [("all", sample), ("P10-P90", sample.loc[sample.documented])]:
            rows.append({"factor": factor, "intervals": label, **coverage(frame)})
    return pd.DataFrame(rows)


def geometry(samples):
    """Figure 3 uses nested intersections of pair IDs, never target-level counts."""
    central = samples["GRV"].index
    for name in GEOMETRY[1:]:
        central = central.intersection(samples[name].index)
    ranges = central
    for name in GEOMETRY:
        valid = samples[name].dropna(subset=["low", "high"])
        ranges = ranges.intersection(valid.index)
    rows = []
    for name in GEOMETRY:
        sample = samples[name]
        rows.append({
            "factor": name, **summary(sample.loc[central]),
            **coverage(sample.loc[ranges]),
        })
    return pd.DataFrame(rows)


def temporal(samples):
    rows = []
    for factor in PRINCIPAL:
        d = samples[factor]
        for start, group in d.groupby(d.year // 5 * 5):
            rows.append({"factor": factor, "start": start, "end": start + 4, **summary(group)})
    return pd.DataFrame(rows)


def strength(rho):
    if not np.isfinite(rho):
        return None
    index = np.searchsorted([0.1, 0.3, 0.5], abs(rho), side="right")
    return ("negligible", "weak", "moderate", "strong")[index]


def pairwise(samples):
    rows = []
    for left, right in combinations(PRINCIPAL, 2):
        x, y = samples[left].align(samples[right], join="inner", axis=0)
        row = {"factor_1": left, "factor_2": right, "N": len(x)}
        for key in ("result", "forecast", "error"):
            rho = rank_correlation(x[key], y[key]) if len(x) >= 5 else np.nan
            row["rho_" + key] = rho
            row["strength_" + key] = strength(rho)
        row["delta_rho"] = row["rho_forecast"] - row["rho_result"]
        rows.append(row)
    return pd.DataFrame(rows).sort_values("rho_result", key=abs, ascending=False)


def granularity(samples):
    rows = []
    for factor in PRINCIPAL:
        d = samples[factor]
        counts = d.forecast.value_counts()
        if counts.empty:
            continue
        mode = counts.index[0]
        results = d.loc[d.forecast == mode, "result"]
        rows.append({
            "factor": factor, "N": len(d), "distinct_forecasts": len(counts),
            "mode": mode, "mode_count": len(results), "mode_pct": 100 * len(results) / len(d),
            "top_three_pct": 100 * counts.iloc[:3].sum() / len(d),
            "top_five_pct": 100 * counts.iloc[:5].sum() / len(d),
            "result_min": results.min(), "result_q25": results.quantile(0.25),
            "result_q75": results.quantile(0.75), "result_max": results.max(),
        })
    return pd.DataFrame(rows)


def reporting_levels(pairs):
    """Summarize interval metadata before factor-specific exclusions."""
    d = pairs.loc[pairs.discovery & pairs.year.notna()]
    lo, hi = (pd.to_numeric(d[c], errors="coerce") for c in FRACTILES)
    labels = pd.Series("Unspecified", index=d.index)
    known = lo.notna() & hi.notna()
    valid = lo.between(0, 1) & hi.between(0, 1) & (lo > hi)
    labels.loc[known & ~valid] = "Invalid"
    labels.loc[valid] = [f"P{100*b:g}-P{100*a:g}" for a, b in zip(lo[valid], hi[valid])]
    counts = labels.value_counts().rename_axis("fractiles").reset_index(name="N")
    nominal = (100 * (lo - hi)).where(valid).groupby(labels).first()
    counts["nominal_pct"] = counts.fractiles.map(nominal)
    return counts.assign(pct=100 * counts.N / len(d))


def phase_transitions(pairs):
    d = pairs.loc[pairs.discovery & pairs.year.notna()]
    phases = d[["Main Phase", "Main Phase_result"]].apply(
        lambda x: x.astype("string").str.strip().str.lower()
    )
    phases.columns = ["forecast_phase", "result_phase"]
    return (
        phases.assign(target=d.target)
        .groupby(["forecast_phase", "result_phase"], dropna=False)
        .agg(N=("target", "size"), targets=("target", "nunique"))
        .reset_index()
    )

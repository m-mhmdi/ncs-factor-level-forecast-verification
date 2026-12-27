"""Associations of pre-drill descriptors with signed errors and with each other."""

from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, false_discovery_control, kruskal, spearmanr

from .data import CATEGORICAL, MODEL_FACTORS, NUMERIC, PRINCIPAL
from .metrics import MIN_COUNT, rank_correlation

DESCRIPTORS = (
    "lithology", "age", "chronostratigraphy", "play", "structure", "trap",
    "depth", "temperature", "pressure",
)
LABELS = {
    "lithology": "Reservoir lithology", "age": "Stratigraphic age at TD",
    "chronostratigraphy": "Chronostratigraphy", "play": "NOD play",
    "structure": "Structural element", "trap": "Trap type",
    "depth": "Depth to top of prospect", "temperature": "Reservoir temperature",
    "pressure": "Reservoir pressure",
}
NAMES = {
    "Revfallsforkkompleks": "Revfallet Fault Complex",
    "Hordaplattformen": "Horda Platform",
    "Haltenterrassen": "Halten Terrace",
}
# Table 3 is a fixed set of examples. Estimates are recalculated for each input.
SETTINGS = (
    ("GRV", "trap", "Stratigraphic trap"),
    ("GRV", "trap", "Structural trap"),
    ("GRV", "age", "Upper Cretaceous"),
    ("GRV", "lithology", "Heimdal Fm"),
    ("GRV", "lithology", "Tarbert Fm"),
    ("GRV", "structure", "Revfallet Fault Complex"),
    ("N/G", "chronostratigraphy", "Upper Cretaceous"),
    ("N/G", "lithology", "Heimdal Fm"),
    ("N/G", "lithology", "Ile Fm"),
    ("N/G", "play", "Nju-1"),
    ("N/G", "structure", "Horda Platform"),
    ("S_HC", "lithology", "Garn Fm"),
    ("S_HC", "structure", "Halten Terrace"),
    ("S_HC", "play", "Nju-1"),
    ("S_HC", "structure", "Horda Platform"),
    ("S_HC", "chronostratigraphy", "Upper Cretaceous"),
)


def _eligible(x, y, minimum):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    return d.loc[d.groupby("x").y.transform("size") >= minimum]


def epsilon_squared(d):
    """One-way adjusted eta squared. Negative estimates are retained."""
    n, k = len(d), d.x.nunique()
    total = ((d.y - d.y.mean()) ** 2).sum()
    if k < 2 or n <= k or total == 0:
        return np.nan
    groups = d.groupby("x").y
    between = (groups.size() * (groups.mean() - d.y.mean()) ** 2).sum()
    within = (total - between) / (n - k)
    return float((between - (k - 1) * within) / total)


def associations(pairs, samples):
    rows = []
    for factor in PRINCIPAL:
        errors = samples[factor].error
        for key in DESCRIPTORS:
            x = pairs.loc[errors.index, key]
            stat, eps, p, k = (np.nan,) * 4
            if key in CATEGORICAL:
                d = _eligible(x, errors, MIN_COUNT)
                k = d.x.nunique()
                eps = epsilon_squared(d)
                if k > 1 and d.y.nunique() > 1:
                    p = kruskal(*(g.y for _, g in d.groupby("x"))).pvalue
            else:
                d = pd.DataFrame({"x": x, "y": errors}).dropna()
                if len(d) >= 5 and d.x.nunique() > 1 and d.y.nunique() > 1:
                    stat, p = spearmanr(d.x, d.y)
            rows.append({
                "factor": factor, "descriptor": key, "label": LABELS[key],
                "N": len(d), "k": k, "epsilon_squared": eps, "rho": stat, "p": p,
            })
    result = pd.DataFrame(rows)
    result["k"] = result.k.astype("Int64")
    valid = result.p.notna()
    result["q"] = np.nan
    if valid.any():
        result.loc[valid, "q"] = false_discovery_control(result.loc[valid, "p"], method="bh")
    return result


def cramers_v(x, y):
    table = pd.crosstab(x, y)
    r, k = table.shape
    if min(r, k) < 2:
        return np.nan
    n = table.to_numpy().sum()
    chi2 = chi2_contingency(table, correction=False).statistic
    phi2 = max(0, chi2 / n - (r - 1) * (k - 1) / (n - 1))
    denom = min(j - 1 - (j - 1) ** 2 / (n - 1) for j in (r, k))
    return np.sqrt(phi2 / denom) if denom > 0 else np.nan


def _frequent(series, *, cap=15):
    # Figure 7 ranks levels before pairwise deletion, including the missing level.
    counts = series.fillna("<missing>").value_counts()
    names = sorted(counts[counts >= MIN_COUNT].index, key=lambda x: (-counts[x], x))
    return series.isin(names[:cap])


def redundancy(pairs):
    """Use all matched targets, including non-discoveries, for descriptor overlap."""
    mask = {c: _frequent(pairs[c]) for c in CATEGORICAL}
    values = pd.DataFrame(np.eye(len(DESCRIPTORS)), index=DESCRIPTORS, columns=DESCRIPTORS)
    for a, b in combinations(DESCRIPTORS, 2):
        if a in CATEGORICAL and b in CATEGORICAL:
            x = pairs.loc[mask[a] & mask[b], [a, b]].dropna()
            estimate = cramers_v(x[a], x[b])
        elif a in NUMERIC and b in NUMERIC:
            x = pairs[[a, b]].dropna()
            estimate = abs(rank_correlation(x[a], x[b]))
        else:
            cat, num = (a, b) if a in CATEGORICAL else (b, a)
            d = pairs.loc[mask[cat]]
            estimate = np.sqrt(max(epsilon_squared(_eligible(d[cat], d[num], MIN_COUNT)), 0))
        values.loc[a, b] = values.loc[b, a] = estimate
    return values.rename_axis("descriptor")


def by_setting(pairs, samples):
    rows = []
    for factor in MODEL_FACTORS:
        d = samples[factor]
        for key in DESCRIPTORS:
            x = pairs.loc[d.index, key].dropna()
            if x.empty:
                continue
            if key in NUMERIC:
                groups = pd.qcut(x, 10, duplicates="drop")
            else:
                counts = x.value_counts()
                groups = x[x.isin(counts[counts >= MIN_COUNT].head(15).index)]
            for name, group in d.loc[groups.index].groupby(groups, observed=True):
                if len(group) < MIN_COUNT:
                    continue
                rows.append({
                    "factor": factor, "descriptor": key, "category": NAMES.get(name, str(name)),
                    "N": len(group), "rho": rank_correlation(group.forecast, group.result),
                    "bias": group.error.median(), "typical_error": group.error.abs().median(),
                    "exploratory": len(group) < 30,
                })
    return pd.DataFrame(rows, columns=[
        "factor", "descriptor", "category", "N", "rho", "bias", "typical_error", "exploratory",
    ])


def selected_settings(groups):
    keys = ["factor", "descriptor", "category"]
    requested = pd.DataFrame(SETTINGS, columns=keys)
    table = requested.merge(groups, on=keys, how="left", validate="one_to_one")
    table["status"] = np.where(table.N.notna(), "Eligible", "No eligible group")
    table["N"] = table.N.astype("Int64")
    return table

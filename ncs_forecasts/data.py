"""Read NOD prognosis and result records and construct factor-specific samples."""

from pathlib import Path
import re
import unicodedata

import numpy as np
import pandas as pd

KEYS = ["Well name", "Prospect name"]
STATUS = "Prognosis - Result"
FRACTILES = ["Fractile Reservoir Min", "Fractile Reservoir Max"]
FACTORS = {
    "GRV": "Rock Vol",
    "N/G": "Net Gross",
    "S_HC": "Water Sat",
    "phi": "Porosity",
    "1/Bo": "Bo Inv",
    "1/Bg": "Bg",
    "Area": "Area",
    "Thickness": "Reservoir Thickness",
}
PRINCIPAL = tuple(FACTORS)[:6]
MODEL_FACTORS = ("GRV", "N/G", "S_HC")
GEOMETRY = ("GRV", "Area", "Thickness")
NUMERIC = {
    "depth": "Top Prospect Depth Mean",
    "pressure": "Pressure Reservoir",
    "temperature": "Temp Reservoir",
}
CATEGORICAL = {
    "play": "NPD Play",
    "trap": "Trap Type",
    "structure": "Structural element/ Province",
    "age": "Stratigraphic age at TD",
    "chronostratigraphy": "Reservoir Chron",
    "lithology": "Reservoir Lithos",
}


def read_records(path: str | Path) -> pd.DataFrame:
    """Read the public NOD Excel workbook or its comma-separated equivalent."""
    path = Path(path).expanduser()
    if path.suffix.lower() == ".csv":
        return pd.read_csv(path, low_memory=False)
    if path.suffix.lower() != ".xlsx":
        raise ValueError("Expected an .xlsx workbook or a .csv file.")
    with pd.ExcelFile(path, engine="openpyxl") as book:
        if "New Wells" in book.sheet_names or "Analysis" in book.sheet_names:
            raise ValueError(
                "Use the public NOD release. Prepared and multi-period files are unsupported."
            )
        if "Data" in book.sheet_names:
            return book.parse("Data")
        if len(book.sheet_names) == 1:
            return book.parse(0)
        raise ValueError("Expected a Data sheet in the NOD workbook.")


def _category(value, *, trap=False):
    if pd.isna(value):
        return np.nan
    text = unicodedata.normalize("NFKC", str(value)).lower().replace("&", " and ")
    text = re.sub(r"[_/\\;:()\[\]{}]+", " ", text).replace(",", ".")
    text = " ".join(text.split()).rstrip(".")
    if not text:
        return np.nan
    if trap:
        if re.match(r"^1([. ]|$)", text):
            return "Structural trap"
        if re.match(r"^2([. ]|$)", text):
            return "Stratigraphic trap"
        if re.search("structural|upthrown|downthrown|fault|anticlinal|drape", text):
            return "Structural trap"
        if re.search("stratigraphic|pinch|subcrop|diagenetic", text):
            return "Stratigraphic trap"
        return "Structural trap" if text in {"p-graben", "p graben"} else np.nan
    small = {"and", "of", "in", "with", "to"}
    return " ".join(w if i and w in small else w.capitalize() for i, w in enumerate(text.split()))


def _number(values):
    return pd.to_numeric(values, errors="coerce").replace([np.inf, -np.inf], np.nan)


def match_records(raw: pd.DataFrame) -> pd.DataFrame:
    """Match on the exact well–prospect key. Retain each distinct forecast row."""
    required = {
        *KEYS, STATUS, "Discovery?", "Completion date",
        *(f"{prefix} Mean" for prefix in FACTORS.values()),
    }
    missing = sorted(required.difference(raw.columns))
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    status = raw[STATUS].astype(str).str.strip().str.upper()
    data = raw.loc[status.isin(["PROGNOSIS", "RESULT"])].copy()
    if data[KEYS].isna().any().any() or data[KEYS].astype(str).apply(
        lambda x: x.str.strip().eq("")
    ).any().any():
        raise ValueError("Missing well or prospect name. Resolve the keys before matching.")
    data["_row"] = np.arange(len(data))
    pre = data.loc[status.eq("PROGNOSIS")].copy()
    post = data.loc[status.eq("RESULT")].copy()
    if post.duplicated(KEYS).any():
        raise ValueError("Multiple results for a target. Resolve duplicates before matching.")
    if pre.empty or post.empty:
        raise ValueError("Both PROGNOSIS and RESULT rows are required.")
    optional = [*FRACTILES, *NUMERIC.values(), *CATEGORICAL.values(), "Main Phase"]
    for name in FACTORS.values():
        optional.extend([name + " Min", name + " Max"])
    for name in optional:
        if name not in pre:
            pre[name] = np.nan
    post_fields = ["Completion date", "Discovery?", "Main Phase"]
    post_fields.extend(name + " Mean" for name in FACTORS.values())
    right = post.reindex(columns=KEYS + post_fields)
    right = right.rename(columns={c: c + "_result" for c in post_fields})
    pairs = pre.merge(right, on=KEYS, how="inner", validate="many_to_one")
    if pairs.empty:
        raise ValueError("No matching well–prospect targets.")
    pairs = pairs.sort_values(KEYS + ["_row"], kind="stable").reset_index(drop=True)
    pairs["target"] = pairs.groupby(KEYS, sort=False).ngroup()
    pairs["year"] = _number(pairs["Completion date_result"].astype(str).str[:4])
    status = pairs["Discovery?_result"].astype(str).str.strip().str.upper()
    pairs["discovery"] = status.isin(["YES", "OK", "1", "1.0", "TRUE"])
    for key, column in NUMERIC.items():
        text = pairs[column].astype(str).str.replace(",", ".", regex=False)
        pairs[key] = _number(text.str.extract(r"([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", expand=False))
    for key, column in CATEGORICAL.items():
        pairs[key] = pairs[column].map(lambda value: _category(value, trap=key == "trap"))
    pairs.attrs["audit"] = {
        "prognoses": len(pre), "results": len(post),
        "unmatched_prognoses": len(pre) - len(pairs),
        "unmatched_results": len(post) - pairs.target.nunique(),
        "matched_pairs": len(pairs), "matched_targets": pairs.target.nunique(),
        "discovery_pairs": int(pairs.discovery.sum()),
        "discovery_targets": pairs.loc[pairs.discovery, "target"].nunique(),
        "missing_optional_columns": sorted(set(optional).difference(raw.columns)),
    }
    return pairs


def _transform(values, factor):
    x = _number(values)
    if factor == "S_HC":
        return 1 - x
    if factor == "1/Bg":
        return 1 / x.where(x > 0)
    return x


def factor_samples(pairs: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Keep the source pair index for all pairwise and common-sample comparisons."""
    d = pairs.loc[pairs.discovery & pairs.year.notna()]
    if d.empty:
        raise ValueError("No reported discoveries with a completion year.")
    p_min, p_max = (_number(d[c]) for c in FRACTILES)
    documented = np.isclose(p_min, 0.9) & np.isclose(p_max, 0.1)
    samples = {}
    for factor, field in FACTORS.items():
        forecast = _transform(d[field + " Mean"], factor)
        result = _transform(d[field + " Mean_result"], factor)
        a, b = (_number(d[field + side]) for side in (" Min", " Max"))
        first, last = _transform(a, factor), _transform(b, factor)
        lower, upper = np.minimum(first, last), np.maximum(first, last)
        valid = (lower < upper) & np.isfinite(lower) & np.isfinite(upper)
        sample = pd.DataFrame({
            "target": d.target, "year": d.year.astype(int), "forecast": forecast,
            "result": result, "low": lower.where(valid), "high": upper.where(valid),
            "documented": valid & documented & (a < b),
        })
        ok = (forecast > 0) & (result > 0) & np.isfinite(forecast) & np.isfinite(result)
        sample = sample.loc[ok].copy()
        sample["ratio"] = sample.result / sample.forecast
        sample["error"] = np.log(sample.ratio)
        samples[factor] = sample
    return samples

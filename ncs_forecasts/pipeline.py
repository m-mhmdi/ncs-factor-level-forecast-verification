"""Run the analysis and write aggregate tables, figures and a run manifest."""

from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
import platform

import matplotlib.pyplot as plt
import pandas as pd

from . import figures, geology, metrics
from .data import CATEGORICAL, NUMERIC, factor_samples, match_records, read_records
from .release import FACTPAGES
from .models import PREDICTORS, Settings, evaluate

PACKAGES = (
    "joblib", "matplotlib", "numpy", "openpyxl", "pandas", "scikit-learn", "scipy",
    "threadpoolctl",
)


def descriptive(pairs, samples):
    performance = metrics.factor_performance(samples)
    groups = geology.by_setting(pairs, samples)
    return {
        "Table_1": performance[["factor", "N", "targets", "Nint", "Nint_targets"]],
        "Table_2": metrics.interval_table(samples),
        "Table_3": geology.selected_settings(groups),
        "Table_S1": metrics.pairwise(samples),
        "Table_S2": geology.associations(pairs, samples),
        "factor_performance": performance,
        "geometry_common": metrics.geometry(samples),
        "five_year_periods": metrics.temporal(samples),
        "descriptor_overlap": geology.redundancy(pairs).reset_index(),
        "setting_performance": groups,
        "forecast_granularity": metrics.granularity(samples),
        "reported_fractiles": metrics.reporting_levels(pairs),
        "phase_transitions": metrics.phase_transitions(pairs),
    }


def _plots(samples, tables):
    yield "1", figures.scatter(samples)
    yield "2", figures.performance(tables["factor_performance"])
    yield "3", figures.performance(tables["geometry_common"], geometry=True)
    yield "4", figures.temporal(tables["five_year_periods"])
    yield "5", figures.factor_correlations(tables["Table_S1"])
    yield "6", figures.effects(tables["Table_S2"])
    yield "7", figures.descriptor_overlap(tables["descriptor_overlap"].set_index("descriptor"))
    yield "8", figures.conditioned(tables["setting_performance"])
    if "Table_4" in tables:
        yield "9", figures.predictions(tables["Table_4"])


def run(input_path, *, models=False, sensitivity=False, jobs=1, output=None, plots=True):
    """Run the public analysis in a new directory without overwriting earlier results."""
    if jobs < 1:
        raise ValueError("jobs must be a positive integer.")
    now = datetime.now(timezone.utc)
    name = now.strftime("public-%Y%m%d-%H%M%S-%f")
    out = Path(output).expanduser() if output else Path("results") / name
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"Choose an empty output directory. {out} is already in use.")

    path = Path(input_path).expanduser()
    with path.open("rb") as handle:
        digest = file_digest(handle, "sha256").hexdigest()
    pairs = match_records(read_records(path))
    samples = factor_samples(pairs)
    manifest = {
        "created_utc": now.isoformat(), "python": platform.python_version(),
        "packages": {pkg: version(pkg) for pkg in PACKAGES},
        "source": FACTPAGES, "sha256": digest, "sample": pairs.attrs["audit"],
        "sensitivity": sensitivity, "figures": plots, "minimum_group_size": metrics.MIN_COUNT,
    }
    print(f"Matched {len(pairs):,} pairs for {pairs.target.nunique():,} targets.", flush=True)
    tables = descriptive(pairs, samples)
    if models or sensitivity:
        unavailable = [c for c in (*NUMERIC, *CATEGORICAL) if pairs[c].isna().all()]
        if unavailable:
            raise ValueError("Missing model descriptors: " + ", ".join(unavailable))
        settings = Settings()
        manifest["model_settings"] = asdict(settings)
        print(f"Fitting models with {settings.repeats} repeat(s) of {settings.folds} folds.",
              flush=True)
        scores, repeats = evaluate(pairs, samples, settings, jobs=jobs, sensitivity=sensitivity)
        main = scores.feature_set.isin(PREDICTORS)
        tables["Table_4"] = scores.loc[main]
        tables["model_repeats"] = repeats
        if sensitivity:
            tables["additional_models"] = scores.loc[~main]
    table_dir = out / "tables"
    table_dir.mkdir(exist_ok=False, parents=True)
    for label, table in tables.items():
        table.to_csv(table_dir / f"{label}.csv", index=False)
    if plots:
        figure_dir = out / "figures"
        figure_dir.mkdir()
        with plt.rc_context(figures.STYLE):
            for number, fig in _plots(samples, tables):
                try:
                    for ext in ("png", "pdf"):
                        fig.savefig(figure_dir / f"Figure_{number}.{ext}", dpi=300)
                finally:
                    plt.close(fig)
    (out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return out

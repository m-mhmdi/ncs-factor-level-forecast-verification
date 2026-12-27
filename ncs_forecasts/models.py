"""Grouped cross-validation for signed errors and post-drill factor estimates."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from joblib import Parallel, delayed, parallel_config
from scipy.stats import spearmanr
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from .data import CATEGORICAL, MODEL_FACTORS, NUMERIC


@dataclass(frozen=True)
class Settings:
    folds: int = 5
    repeats: int = 20
    seed: int = 42
    trees: int = 500
    iterations: int = 500

    def __post_init__(self):
        if self.folds < 2 or min(self.repeats, self.trees, self.iterations) < 1:
            raise ValueError("At least two folds and positive iteration counts are required.")


MODELS = ("ridge", "random_forest", "hist_gradient_boosting")
PREDICTORS = {"Forecast only": (), "Forecast + geology": (*NUMERIC, *CATEGORICAL)}


def grouped_folds(targets, folds, seed):
    """Assign whole targets, balancing row counts and randomizing equal-size ties."""
    groups, index, sizes = np.unique(targets, return_inverse=True, return_counts=True)
    if not 2 <= folds <= len(groups):
        raise ValueError("Need at least one distinct well–prospect target per fold.")
    # The original analysis uses the MT19937 random stream for this allocation.
    rng = np.random.RandomState(seed)
    order = np.lexsort((rng.random(len(groups)), -sizes))
    assigned = np.empty(len(groups), dtype=int)
    load = np.zeros(folds, dtype=int)
    for group in order:
        fold = rng.choice(np.flatnonzero(load == load.min()))
        assigned[group] = fold
        load[fold] += sizes[group]
    membership = assigned[index]
    for fold in range(folds):
        yield np.flatnonzero(membership != fold), np.flatnonzero(membership == fold)


def _estimator(name, seed, settings):
    if name == "ridge":
        return Ridge(alpha=1.0)
    if name == "random_forest":
        return RandomForestRegressor(
            n_estimators=settings.trees, min_samples_leaf=10,
            max_features="sqrt", random_state=seed, n_jobs=1,
        )
    if name == "hist_gradient_boosting":
        return HistGradientBoostingRegressor(
            max_iter=settings.iterations, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=10, l2_regularization=1.0, random_state=seed,
        )
    raise ValueError(f"Unknown model: {name}")


def _preprocessor(columns, *, scale):
    numeric = [c for c in columns if c not in CATEGORICAL]
    categorical = [c for c in columns if c in CATEGORICAL]
    steps = [SimpleImputer(strategy="median")]
    if scale:
        steps.append(StandardScaler())
    categories = make_pipeline(
        SimpleImputer(strategy="most_frequent"),
        OneHotEncoder(handle_unknown="ignore", sparse_output=False),
    )
    return ColumnTransformer([
        ("numeric", make_pipeline(*steps), numeric),
        ("categorical", categories, categorical),
    ])


def _sse(truth, prediction):
    return np.square(truth - prediction).sum()


def _evaluate_repeat(factor, frame, feature_set, descriptors, repeat, settings):
    """Use identical partitions for the two tasks, fitting separate regressors."""
    x = frame[["log_forecast", *descriptors]]
    errors = frame.error.to_numpy()
    results = np.log(frame.result.to_numpy())
    predictions = {m: np.full(len(x), np.nan) for m in MODELS}
    losses = {m: {"train_sse": 0.0, "test_sse": 0.0} for m in MODELS}
    train_reference = test_reference = 0.0
    splits = grouped_folds(frame.target, settings.folds, settings.seed + repeat)
    for fold, (train, test) in enumerate(splits):
        seed = settings.seed + repeat * settings.folds + fold
        avg = errors[train].mean()
        train_reference += _sse(errors[train], avg)
        test_reference += _sse(errors[test], avg)
        for scale, names in [(True, MODELS[:1]), (False, MODELS[1:])]:
            encoder = _preprocessor(x.columns, scale=scale)
            x_train = encoder.fit_transform(x.iloc[train])
            x_test = encoder.transform(x.iloc[test])
            for name in names:
                model = _estimator(name, seed, settings).fit(x_train, errors[train])
                losses[name]["train_sse"] += _sse(errors[train], model.predict(x_train))
                losses[name]["test_sse"] += _sse(errors[test], model.predict(x_test))
                ranking = _estimator(name, seed, settings).fit(x_train, results[train])
                predictions[name][test] = ranking.predict(x_test)

    baseline = spearmanr(frame.log_forecast, results).statistic
    rows = []
    for name, prediction in predictions.items():
        if not np.isfinite(prediction).all():
            raise ValueError(f"Incomplete out-of-fold predictions for {factor}, {name}.")
        rho = spearmanr(prediction, results).statistic if np.ptp(prediction) else np.nan
        rows.append({
            "factor": factor, "feature_set": feature_set, "model": name,
            "repeat": repeat + 1, "n": len(frame), **losses[name],
            "train_reference": train_reference, "test_reference": test_reference,
            "baseline_rho": baseline, "rho": rho, "delta_rho": rho - baseline,
        })
    return rows


def summarize(repeats):
    """Pool squared losses across folds. Average rank correlations across repeats."""
    rows = []
    for (factor, features, model), group in repeats.groupby(
        ["factor", "feature_set", "model"], sort=False
    ):
        skill = {}
        for split in ("train", "test"):
            reference = group[split + "_reference"].sum()
            loss = group[split + "_sse"].sum()
            skill[split] = 1 - loss / reference if reference else np.nan
        rows.append({
            "factor": factor, "feature_set": features, "model": model,
            "n": group.n.iloc[0], "repeats": len(group),
            "test_r2_skill": skill["test"], "train_r2_skill": skill["train"],
            "r2_overfit_gap": skill["train"] - skill["test"],
            "pooled_baseline_spearman": group.baseline_rho.mean(),
            "pooled_model_spearman": group.rho.mean(),
            "pooled_delta_spearman": group.delta_rho.mean(),
            "delta_sd": group.delta_rho.std(), "repeats_with_rho": group.rho.count(),
        })
    return pd.DataFrame(rows)


def evaluate(pairs, samples, settings=Settings(), *, jobs=1, sensitivity=False):
    """Return Table 4 and repeat-level scores. Parallelism is across repeats."""
    sets = PREDICTORS.copy()
    if sensitivity:
        sets.update({"Forecast + depth": ("depth",), "Forecast + temperature": ("temperature",)})
    tasks = []
    for factor in MODEL_FACTORS:
        frame = samples[factor].join(pairs[[*NUMERIC, *CATEGORICAL]])
        if len(frame) < 40 or frame.target.nunique() < settings.folds:
            raise ValueError(f"{factor} has too few eligible observations for modelling.")
        frame["log_forecast"] = np.log(frame.forecast)
        for label, descriptors in sets.items():
            for rep in range(settings.repeats):
                tasks.append(
                    delayed(_evaluate_repeat)(factor, frame, label, descriptors, rep, settings)
                )
    with threadpool_limits(limits=1), parallel_config(backend="loky", inner_max_num_threads=1):
        batches = Parallel(n_jobs=jobs, max_nbytes=None)(tasks)
    details = pd.DataFrame([row for batch in batches for row in batch])
    return summarize(details), details

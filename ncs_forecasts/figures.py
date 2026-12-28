"""Public-data figures using the panel numbering of the study."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from .data import CATEGORICAL, GEOMETRY, MODEL_FACTORS, NUMERIC, PRINCIPAL
from .geology import DESCRIPTORS, LABELS
from .metrics import MIN_COUNT
from .models import PREDICTORS

STYLE = {
    "font.family": "DejaVu Serif", "mathtext.fontset": "stix", "font.size": 10,
    "axes.titlesize": 12, "axes.axisbelow": True, "axes.spines.top": False,
    "axes.spines.right": False, "axes.labelcolor": "#222733", "axes.edgecolor": "#485260",
    "grid.color": "#dde1e6", "grid.linewidth": 0.65, "legend.frameon": False,
    "pdf.fonttype": 42, "ps.fonttype": 42,
}
NAMES = {
    "GRV": "GRV", "N/G": "N/G", "S_HC": r"$S_{HC}$", "phi": r"$\phi$",
    "1/Bo": r"$B_o^{-1}$", "1/Bg": r"$B_g^{-1}$",
    "Area": "Prospect area", "Thickness": "Reservoir thickness",
}
COLORS = {
    "GRV": "#bc474c", "N/G": "#436eab", "S_HC": "#388656", "phi": "#8066a6",
    "1/Bo": "#b19740", "1/Bg": "#369bb6", "Area": "#d67d3a", "Thickness": "#247c7d",
}
PANELS = (
    ("bias", "(A) Bias", "Median signed log error"),
    ("typical_error", "(B) Typical error magnitude", "Median absolute log error"),
    ("within_pct", "(C) Interval coverage", "Within reported range (%)"),
    ("rho", "(D) Discrimination", "Spearman ρ"),
)
TAILS = (
    ("below_pct", "Below lower bound", "#b83953"),
    ("within_pct", "Within range", "#9ec6a1"),
    ("above_pct", "Above upper bound", "#246f8d"),
)
INK = "#222733"


def _panels():
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7.5), layout="constrained")
    for ax, (_, title, unit) in zip(axes.flat, PANELS):
        ax.set_title(title, pad=10)
        ax.set_ylabel(unit)
        ax.grid(axis="y")
    return fig, axes.flat


def _reference(ax, key):
    if key == "within_pct":
        ax.set_ylim(0, 112)
    elif key == "rho":
        ax.set_ylim(min(0, ax.get_ylim()[0]), 1.12)
    elif key == "bias":
        ax.axhline(0, color=INK, ls="--", lw=1)


def _labels(ax, bars, key):
    for bar in bars:
        y = bar.get_height()
        if not np.isfinite(y):
            continue
        text = f"{y:.0f}%" if key == "within_pct" else f"{y:.2f}"
        ax.annotate(text, (bar.get_x() + bar.get_width() / 2, y),
                    xytext=(0, 4 if y >= 0 else -4), textcoords="offset points",
                    ha="center", va="bottom" if y >= 0 else "top", fontsize=9)


def scatter(samples):
    fig, axes = plt.subplots(2, 3, figsize=(11.7, 7.8), layout="constrained")
    for letter, factor, ax in zip("ABCDEF", PRINCIPAL, axes.flat):
        d = samples[factor]
        ax.set_title(f"({letter}) {NAMES[factor]}  (n = {len(d)})")
        if d.empty:
            continue
        if factor in ("GRV", "1/Bg"):
            ax.set(xscale="log", yscale="log")
        ax.scatter(d.forecast, d.result, s=13, linewidths=0, color=COLORS[factor], alpha=0.56)
        x0, x1 = ax.get_xlim()
        y0, y1 = ax.get_ylim()
        extent = min(x0, y0), max(x1, y1)
        ax.plot(extent, extent, color=INK, lw=1, ls="--")
        ax.set(xlim=extent, ylim=extent, aspect="equal")
        below = (d.forecast > d.result).mean()
        ax.text(0.04, 0.94, f"{below:.0%} below 1:1", transform=ax.transAxes, va="top",
                bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.5})
        ax.grid()
    fig.supxlabel("Pre-drill central estimate")
    fig.supylabel("Reported post-drill estimate")
    return fig


def _stacked(ax, d, x):
    bottom = np.zeros(len(x))
    for key, label, color in TAILS:
        bars = ax.bar(x, d[key], bottom=bottom, color=color, label=label,
                      width=0.76, edgecolor="white", linewidth=0.7)
        labels = [f"{v:.0f}%" if v >= 6 else "" for v in d[key]]
        ax.bar_label(bars, labels=labels, label_type="center", fontsize=9,
                     color=INK if key == "within_pct" else "white")
        bottom += d[key].to_numpy()
    ax.set_ylabel("Forecast–result pairs (%)")
    ax.set_ylim(0, 123)
    ax.set_yticks(np.arange(0, 101, 20))
    ax.legend(loc="upper center", fontsize=8.5, ncol=3, columnspacing=1.1, handlelength=1.2)


def performance(table, *, geometry=False):
    factors = GEOMETRY if geometry else PRINCIPAL
    d = table.set_index("factor").loc[list(factors)]
    x = np.arange(len(factors))
    fig, axes = _panels()
    for ax, (key, _, _) in zip(axes, PANELS):
        ax.set_xticks(x, [NAMES[f] for f in factors])
        if key == "within_pct" and not geometry:
            _stacked(ax, d, x)
            continue
        bars = ax.bar(x, d[key], color=[COLORS[f] for f in factors], width=0.75)
        _labels(ax, bars, key)
        ax.margins(y=0.18)
        _reference(ax, key)
    return fig


def temporal(table):
    fig, axes = _panels()
    years = np.arange(table.start.min(), table.start.max() + 1, 5)
    for i, (ax, (key, _, _)) in enumerate(zip(axes, PANELS)):
        count = "Nint" if key == "within_pct" else "N"
        for factor in PRINCIPAL:
            d = table.loc[(table.factor == factor) & (table[count] >= MIN_COUNT)]
            points = d.set_index("start")[key].reindex(years)
            valid = points.dropna()
            # Dashed segments bridge ineligible periods without inserting values.
            ax.plot(valid.index, valid, color=COLORS[factor], lw=1.5, ls="--", alpha=0.55)
            ax.plot(years, points, marker="o", ms=4.5, lw=1.8, color=COLORS[factor],
                    label=NAMES[factor])
        ax.set_xticks(years, [f"{y}–{y + 4}" for y in years], rotation=27, ha="right")
        ax.tick_params(axis="x", labelbottom=i >= 2, labelsize=9)
        _reference(ax, key)
        if key == "rho":
            ax.set_ylim(-1, 1)
        elif key == "within_pct":
            ax.set_ylim(0, 100)
    fig.legend(*fig.axes[0].get_legend_handles_labels(), ncol=6, loc="outside upper center")
    fig.supxlabel("Well completion period")
    return fig


def _heatmap(ax, matrix, names, title, *, low=-1, high=1, palette="RdBu_r"):
    im = ax.imshow(matrix, vmin=low, vmax=high, cmap=palette)
    ax.set_xticks(range(len(names)), names, rotation=35, ha="right")
    ax.set_yticks(range(len(names)), names)
    ax.tick_params(length=0, pad=6)
    ax.set_title(title, pad=10)
    for (r, c), v in np.ndenumerate(matrix):
        if not np.isfinite(v):
            continue
        red, green, blue, _ = im.cmap(im.norm(v))
        light = 0.299 * red + 0.587 * green + 0.114 * blue
        ax.text(c, r, f"{v:.2f}", ha="center", va="center", fontsize=9,
                color=INK if light > 0.57 else "white")
    ax.figure.colorbar(im, ax=ax, shrink=0.81, aspect=23, pad=0.03)


def factor_correlations(table):
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 9.4), layout="constrained")
    for ax, key, title in zip(
        axes.flat, ("rho_result", "rho_forecast", "delta_rho", "rho_error"),
        ("(A) Reported post-drill estimates", "(B) Forecasts",
         "(C) Forecast ρ − post-drill ρ", "(D) Signed log errors"),
    ):
        matrix = np.full((len(PRINCIPAL), len(PRINCIPAL)), np.nan)
        np.fill_diagonal(matrix, 0 if key == "delta_rho" else 1)
        for row in table.itertuples():
            i, j = PRINCIPAL.index(row.factor_1), PRINCIPAL.index(row.factor_2)
            matrix[i, j] = matrix[j, i] = getattr(row, key)
        limit = max(0.5, np.nanmax(np.abs(matrix)))
        _heatmap(ax, matrix, [NAMES[f] for f in PRINCIPAL], title, low=-limit, high=limit)
    return fig


def descriptor_overlap(table):
    fig, ax = plt.subplots(figsize=(9.7, 8.5), layout="constrained")
    names = [LABELS[c] for c in table.columns]
    _heatmap(ax, table.to_numpy(), names, "Associations among pre-drill descriptors",
             low=0, high=1, palette="Blues")
    return fig


def effects(table):
    fig, axes = plt.subplots(
        1, 2, figsize=(12.7, 6.8), gridspec_kw={"width_ratios": [1.25, 1]}, layout="constrained"
    )
    panels = [
        ("(A) Categorical descriptors", CATEGORICAL, "epsilon_squared", r"Adjusted $\epsilon^2$"),
        ("(B) Numeric descriptors", NUMERIC, "rho", r"Absolute Spearman $\left|\rho\right|$"),
    ]
    for ax, (title, keys, metric, label) in zip(axes, panels):
        order = [d for d in DESCRIPTORS if d in keys]
        y = np.arange(len(order))
        for i, factor in enumerate(MODEL_FACTORS):
            d = table[table.factor == factor].set_index("descriptor").loc[order]
            values = d[metric].abs() if metric == "rho" else d[metric]
            colors = [(COLORS[factor] if q < 0.10 else COLORS[factor] + "65") for q in d.q]
            bars = ax.barh(y + (i - 1) * 0.26, values, height=0.23, color=colors)
            labels = []
            for value, q in zip(values, d.q):
                estimate = f"{value:.3f}".replace("-0.000", "0.000")
                marker = "*" if q < 0.10 else ""
                labels.append(estimate + marker if np.isfinite(value) else "")
            ax.bar_label(bars, labels, padding=3, fontsize=8.5)
        ax.set_yticks(y, [LABELS[d] for d in order])
        ax.set_title(title, pad=12)
        ax.set_xlabel(label)
        ax.invert_yaxis()
        ax.margins(x=0.32, y=0.04)
        ax.grid(axis="x")
        ax.axvline(0, lw=0.8, color=INK)
    handles = [Patch(color=COLORS[f], label=NAMES[f]) for f in MODEL_FACTORS]
    handles.append(Patch(facecolor="none", label="*  q < 0.10"))
    fig.legend(handles=handles, loc="outside upper center", ncol=4)
    return fig


def _log_ratio(values):
    # Matplotlib evaluates the inverse transform at zero during axis layout.
    return np.log(np.maximum(values, np.finfo(float).tiny))


# Illustrative groups spanning the bias and discrimination ranges of each panel.
# Values give the label offset in points and its horizontal alignment.
_SETTING_LABELS = {
    "GRV": {
        ("trap", "Stratigraphic trap"): (-26, 26, "right"),
        ("trap", "Structural trap"): (65, -38, "left"),
        ("age", "Upper Cretaceous"): (-7, -53, "center"),
        ("depth", "1st decile"): (21, -29, "left"),
        ("structure", "Revfallet Fault Complex"): (0, 36, "center"),
        ("lithology", "Heimdal Fm"): (-21, -24, "right"),
        ("pressure", "8th decile"): (-10, 38, "right"),
    },
    "N/G": {
        ("age", "Upper Triassic"): (-69, 6, "right"),
        ("chronostratigraphy", "Upper Jurassic"): (-35, 7, "right"),
        ("play", "Nru.jm-1"): (-51, -23, "right"),
        ("play", "Njl.jm-1"): (14, -90, "center"),
        ("lithology", "Ile Fm"): (-77, -29, "right"),
        ("pressure", "5th decile"): (-32, 14, "right"),
        ("pressure", "8th decile"): (30, 39, "left"),
    },
    "S_HC": {
        ("lithology", "Garn Fm"): (28, 35, "center"),
        ("structure", "Halten Terrace"): (-30, 51, "right"),
        ("chronostratigraphy", "Upper Cretaceous"): (17, 26, "left"),
        ("play", "Nju-3"): (-26, 5, "right"),
        ("chronostratigraphy", "Upper Jurassic"): (-17, -65, "right"),
        ("play", "Nru.jm-1"): (28, -32, "left"),
        ("pressure", "3rd decile"): (-30, -36, "right"),
    },
}


def _label_settings(ax, factor, groups):
    from matplotlib.text import Text

    names = dict(LABELS, lithology="lithology", age="age at TD", trap="trap type",
                 structure="structural element", chronostratigraphy="chronostratigraphy")
    # A missing interval would shift the decile numbers.
    deciles = {}
    for key in NUMERIC:
        intervals = groups.loc[groups.descriptor.eq(key), "category"]
        if len(intervals) == 10:
            ordered = sorted(intervals, key=lambda s: float(s[1:].split(",")[0]))
            for i, interval in enumerate(ordered, 1):
                suffix = {1: "st", 2: "nd", 3: "rd"}.get(i, "th")
                deciles[key, interval] = f"{i}{suffix} decile"

    renderer = ax.figure.canvas.get_renderer()
    scale = renderer.points_to_pixels(1)
    centres = ax.transData.transform(groups[["bias", "rho"]].to_numpy())
    radii = np.where(groups.descriptor.isin(NUMERIC), 2.5, np.sqrt(22 + 0.9 * groups.N) / 2)
    placed = []
    for row, radius in zip(groups.itertuples(), radii):
        key = row.descriptor
        category = deciles.get((key, row.category), row.category)
        position = _SETTING_LABELS[factor].get((key, category))
        if position is None:
            continue
        if key in NUMERIC:
            text = f"{names[key]}\n({category})"
        else:
            text = f"{category}\n({names[key]})"
        note = ax.annotate(
            text, (row.bias, row.rho), xytext=(0, 0), textcoords="offset points",
            va="center", color=COLORS[factor], weight="bold", fontsize=9,
            bbox=dict(facecolor="white", alpha=0.93, edgecolor="none", pad=1),
            arrowprops=dict(arrowstyle="-", color="#717887", lw=0.8,
                            shrinkA=3, shrinkB=radius + 1.25),
            zorder=7,
        )
        note.set_in_layout(False)

        # Try alternative offsets when a new release moves the marker.
        candidates = [position]
        for gap in (20, 40, 65, 90):
            candidates.extend([(0, gap, "center"), (0, -gap, "center")])
            for dy in (0, gap / 2, -gap / 2):
                candidates.extend([(-gap, dy, "right"), (gap, dy, "left")])
        for dx, dy, align in candidates:
            note.set_position((dx, dy))
            note.set_ha(align)
            note.update_positions(renderer)
            box = Text.get_window_extent(note, renderer).padded(3 * scale)
            if box.count_overlaps(placed) or not all(ax.bbox.contains(*p) for p in box.get_points()):
                continue
            distances = np.maximum(box.min - centres, centres - box.max)
            if np.all(distances.max(axis=1) > radii * scale):
                placed.append(box)
                break
        else:
            note.remove()


def conditioned(groups):
    """Separate factors to keep overlapping geological settings legible."""
    fig, axes = plt.subplots(1, 3, figsize=(15.6, 6.8), sharey=True, layout="constrained")
    symbols = dict(zip(CATEGORICAL, ["*", "^", "P", "o", "h", "s"]))
    ratio_ticks = {
        "GRV": [0.15, 0.25, 0.5, 1, 2, 4],
        "N/G": [0.25, 0.4, 0.6, 0.8, 1, 1.25],
        "S_HC": [0.8, 0.85, 0.9, 0.95, 1, 1.05, 1.1],
    }
    panels = []
    for letter, factor, ax in zip("ABC", MODEL_FACTORS, axes):
        g = groups.loc[groups.factor.eq(factor)].dropna(subset=["rho", "bias"])
        ax.set_title(f"({letter}) {NAMES[factor]}", pad=10)
        ax.axvline(0, lw=0.9, ls="--", color=INK)
        ax.grid()
        ax.set_xlabel("Median signed log error")
        if g.empty:
            ax.text(0.5, 0.5, "No eligible groups", transform=ax.transAxes, ha="center")
            continue
        color = COLORS[factor]
        for descriptor, d in g.groupby("descriptor"):
            if descriptor in NUMERIC:
                ax.scatter(d.bias, d.rho, s=18, alpha=0.24, color=color, linewidth=0)
            else:
                ax.scatter(d.bias, d.rho, marker=symbols[descriptor], s=22 + 0.9 * d.N,
                           edgecolors=color, facecolors="none", linewidth=1.15)
        q1, med, q3 = g[["bias", "rho"]].quantile([0.25, 0.5, 0.75]).to_numpy()
        ax.errorbar(*med, xerr=[[med[0] - q1[0]], [q3[0] - med[0]]],
                    yerr=[[med[1] - q1[1]], [q3[1] - med[1]]], fmt="D", capsize=4,
                    color=color, markersize=8, markeredgecolor=INK, zorder=5)
        ax.margins(x=0.14, y=0.12)
        ratio = ax.secondary_xaxis("top", functions=(np.exp, _log_ratio))
        ratio.set_xlabel("Result-to-forecast ratio")
        ticks = ratio_ticks[factor]
        lo, hi = np.exp(ax.get_xlim())
        if lo <= ticks[0] and hi >= ticks[-1]:
            ratio.set_xticks(ticks, [f"{x:g}" for x in ticks])
        else:
            ratio.xaxis.set_major_locator(plt.MaxNLocator(4))
        panels.append((ax, factor, g))
    axes[0].set_ylabel("Discrimination (Spearman ρ)")
    handles = [Line2D([], [], ls="", marker=m, mfc="none", mec=INK, label=LABELS[k])
               for k, m in symbols.items()]
    handles.extend([
        Line2D([], [], ls="", marker=".", color="#9ba4b1", label="Numeric groups"),
        Line2D([], [], ls="", marker="D", color=INK, label="Median and IQR"),
    ])
    fig.legend(handles=handles, ncol=4, fontsize=9.5, loc="outside lower center")
    fig.canvas.draw()
    for ax, factor, g in panels:
        _label_settings(ax, factor, g)
    return fig


def predictions(table):
    fig, axes = plt.subplots(1, 2, figsize=(11.3, 4.6), layout="constrained")
    x = np.arange(len(MODEL_FACTORS))
    best = table.groupby(["feature_set", "factor"])[
        ["test_r2_skill", "pooled_model_spearman"]
    ].max()
    baseline = table.groupby("factor").pooled_baseline_spearman.first().reindex(MODEL_FACTORS)
    colors = [COLORS[f] for f in MODEL_FACTORS]
    for ax, key, title, unit in zip(
        axes, best.columns, ["(A) Signed log error", "(B) Discrimination"],
        ["Test R² skill", "Pooled out-of-sample Spearman ρ"],
    ):
        for i, name in enumerate(PREDICTORS):
            values = best.loc[name, key].reindex(MODEL_FACTORS)
            ax.bar(x + (i - 0.5) * 0.37, values, width=0.35, color=colors if i else "#bfc3ca",
                   edgecolor=INK if i else "none", linewidth=1)
        ax.set_xticks(x, [NAMES[f] for f in MODEL_FACTORS])
        ax.set_title(title, pad=10)
        ax.set_ylabel(unit)
        ax.grid(axis="y")
        ax.margins(y=0.16)
    axes[0].axhline(0, color=INK, ls="--", lw=1)
    axes[1].hlines(baseline, x - 0.42, x + 0.42, color=INK, linestyle="--", lw=1.6)
    handles = [
        Patch(facecolor="#bfc3ca", label="Forecast only"),
        Patch(facecolor="white", edgecolor=INK, label="Forecast + geology"),
        Line2D([], [], color=INK, ls="--", label="Original forecast ρ in (B)"),
    ]
    fig.legend(handles=handles, ncol=3, loc="outside upper center")
    return fig

"""Statistical and model-evaluation charts with explicit scientific cautions.

Every function draws on an existing Matplotlib ``Axes`` and returns the
statistics used for the drawing, so a caller can put them in the sidecar. The
``CHART_SPECS`` registry records the research question, input contract,
cautions, recommended preset and gradient policy for each chart.

These helpers deliberately do not create figures or choose a design preset;
``gsvi.presets`` and ``gsvi.plan`` own that decision. They also do not declare
a result significant: a p-value or AUC must still be interpreted with its
sample size, uncertainty and design.
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np

__all__ = [
    "CHART_SPECS",
    "chart_spec",
    "list_chart_specs",
    "ecdf",
    "ridgeline",
    "strip_plot",
    "roc_curve",
    "precision_recall_curve",
    "calibration_curve",
    "residual_plot",
    "bland_altman",
    "bootstrap_ci",
    "forest_plot",
    "kaplan_meier",
    "pca_biplot",
    "parallel_coordinates",
    "correlation_matrix",
    "radar_chart",
]

CHART_SPECS: dict[str, dict[str, str]] = {
    "ecdf": {
        "question": "How is a variable distributed, without binning?",
        "input": "one numeric sample",
        "cautions": "State the sample size; ECDFs are not density estimates.",
        "preset": "nature",
        "gradient": "none",
    },
    "ridgeline": {
        "question": "How do distributions shift across ordered groups?",
        "input": "list of numeric samples plus ordered labels",
        "cautions": "Shared bandwidth and shared x-range; do not compare heights as counts.",
        "preset": "nature",
        "gradient": "within-mark shading",
    },
    "strip": {
        "question": "Where are individual observations within groups?",
        "input": "list of numeric samples plus labels",
        "cautions": "Jitter is not data; use it only to reveal overlap.",
        "preset": "minimal",
        "gradient": "none",
    },
    "roc": {
        "question": "How well does a score separate two classes across thresholds?",
        "input": "binary truth and continuous score",
        "cautions": "Class imbalance changes the reading; report AUC with n and prevalence.",
        "preset": "nature",
        "gradient": "none",
    },
    "precision_recall": {
        "question": "What trade-off does a classifier make under class imbalance?",
        "input": "binary truth and scores/probabilities",
        "cautions": "PR curves are prevalence-sensitive; state the baseline prevalence.",
        "preset": "nature",
        "gradient": "none",
    },
    "calibration": {
        "question": "Do predicted probabilities match observed frequencies?",
        "input": "binary truth and probabilities",
        "cautions": "Bins need enough samples; show bin counts.",
        "preset": "nature",
        "gradient": "none",
    },
    "residual": {
        "question": "Is a fitted model systematically wrong?",
        "input": "fitted values and residuals",
        "cautions": "Residual patterns are not proof of causation; state the model.",
        "preset": "minimal",
        "gradient": "none",
    },
    "bland_altman": {
        "question": "How much do two measurement methods disagree?",
        "input": "paired measurements from two methods",
        "cautions": "Limits of agreement assume approximate normality of differences.",
        "preset": "nature",
        "gradient": "none",
    },
    "bootstrap_ci": {
        "question": "What is the uncertainty of a statistic without a closed form?",
        "input": "one numeric sample and a statistic function",
        "cautions": "Resampling assumes exchangeability; report the resampling scheme.",
        "preset": "minimal",
        "gradient": "sequential",
    },
    "forest": {
        "question": "What are the effect sizes and intervals across studies or groups?",
        "input": "effects, lower/upper intervals and labels",
        "cautions": "State whether the null is 0 or 1 and whether intervals are 95%.",
        "preset": "nature",
        "gradient": "none",
    },
    "kaplan_meier": {
        "question": "How does time-to-event probability evolve?",
        "input": "durations and event indicators",
        "cautions": "Censoring must be encoded correctly; report at-risk counts.",
        "preset": "nature",
        "gradient": "none",
    },
    "pca_biplot": {
        "question": "What structure do multivariate observations share?",
        "input": "numeric matrix (samples x features)",
        "cautions": "Scaling changes the result; explained variance must be reported.",
        "preset": "minimal",
        "gradient": "qualitative groups",
    },
    "parallel_coordinates": {
        "question": "How do multivariate profiles differ across classes?",
        "input": "table with numeric columns and a class column",
        "cautions": "Axis order changes perception; state the normalisation.",
        "preset": "minimal",
        "gradient": "qualitative classes",
    },
    "correlation_matrix": {
        "question": "Which variables co-vary, and how strongly?",
        "input": "numeric table",
        "cautions": "Correlation is not causation; state the coefficient and n.",
        "preset": "nature",
        "gradient": "diverging around 0",
    },
    "radar": {
        "question": "How do groups compare across a fixed set of indicators?",
        "input": "categories and one value per category per series",
        "cautions": "Area scales with the square of the radius; do not imply precision.",
        "preset": "minimal",
        "gradient": "qualitative groups",
    },
}


def chart_spec(name: str) -> dict[str, str]:
    if name not in CHART_SPECS:
        raise KeyError(f"unknown chart {name!r}; known: {', '.join(sorted(CHART_SPECS))}")
    return dict(CHART_SPECS[name])


def list_chart_specs() -> list[dict[str, str]]:
    return [{"id": key, **value} for key, value in CHART_SPECS.items()]


def ecdf(ax, values, *, color: str = "#1a1a1a", linewidth: float = 1.0,
         label: str | None = None, zorder: int = 3):
    values = np.sort(np.asarray(values, dtype=float))
    values = values[np.isfinite(values)]
    if values.size == 0:
        raise ValueError("ecdf needs at least one finite value")
    y = np.arange(1, values.size + 1) / values.size
    ax.step(values, y, where="post", color=color, linewidth=linewidth,
            label=label, zorder=zorder)
    ax.set_xlabel("Value")
    ax.set_ylabel("Cumulative probability")
    return {"values": values, "ecdf": y, "n": int(values.size)}


def ridgeline(ax, samples: Sequence, labels: Sequence[str] | None = None, *,
              overlap: float = 0.65, bw_method: str | float = "scott",
              n: int = 200, colors: Sequence[str] | None = None,
              fill_alpha: float = 0.85):
    from scipy.stats import gaussian_kde

    samples = [np.asarray(sample, dtype=float) for sample in samples]
    samples = [sample[np.isfinite(sample)] for sample in samples]
    if not samples or any(sample.size < 2 for sample in samples):
        raise ValueError("ridgeline needs at least two finite values per group")
    labels = list(labels or [f"Group {i + 1}" for i in range(len(samples))])
    palette = list(colors or ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b",
                              "#7b6aa8", "#c9a227"])
    low = min(float(sample.min()) for sample in samples)
    high = max(float(sample.max()) for sample in samples)
    grid = np.linspace(low, high, n)
    rows = []
    for index, sample in enumerate(samples):
        density = gaussian_kde(sample, bw_method=bw_method)(grid)
        density = density / density.max() * overlap
        offset = index
        color = palette[index % len(palette)]
        ax.fill_between(grid, offset, offset + density, color=color,
                        alpha=fill_alpha, linewidth=0)
        ax.plot(grid, offset + density, color="#333333", linewidth=0.5)
        rows.append({"label": labels[index], "offset": offset,
                     "density_max": float(density.max())})
    ax.set_yticks(range(len(samples)))
    ax.set_yticklabels(labels)
    ax.set_xlabel("Value")
    return {"grid": grid, "groups": rows}


def strip_plot(ax, samples: Sequence, labels: Sequence[str] | None = None, *,
               jitter: float = 0.12, size: float = 14, alpha: float = 0.7,
               color: str = "#3b6ea5", seed: int = 7):
    rng = np.random.default_rng(seed)
    labels = list(labels or [f"Group {i + 1}" for i in range(len(samples))])
    positions = []
    for index, sample in enumerate(samples):
        sample = np.asarray(sample, dtype=float)
        sample = sample[np.isfinite(sample)]
        x = index + rng.uniform(-jitter, jitter, sample.size)
        ax.scatter(x, sample, s=size, alpha=alpha, color=color, linewidth=0)
        positions.append(index)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Value")
    return {"positions": positions, "n": [int(np.isfinite(np.asarray(s)).sum())
                                          for s in samples]}


def _binary_scores(y_true, scores):
    y = np.asarray(y_true, dtype=int).ravel()
    scores = np.asarray(scores, dtype=float).ravel()
    if y.size != scores.size:
        raise ValueError("y_true and scores must have equal length")
    if not np.isin(y, (0, 1)).all():
        raise ValueError("y_true must be binary (0/1)")
    if y.min() == y.max():
        raise ValueError("y_true needs both classes")
    order = np.argsort(-scores, kind="mergesort")
    return y[order], scores[order]


def roc_curve(ax, y_true, scores, *, color: str = "#3b6ea5",
              label: str = "ROC", show_diagonal: bool = True):
    y, _ = _binary_scores(y_true, scores)
    tps = np.cumsum(y)
    fps = np.cumsum(1 - y)
    tpr = tps / tps[-1]
    fpr = fps / fps[-1]
    tpr = np.concatenate([[0.0], tpr])
    fpr = np.concatenate([[0.0], fpr])
    try:
        auc = float(np.trapezoid(tpr, fpr))
    except AttributeError:
        auc = float(np.trapz(tpr, fpr))
    ax.plot(fpr, tpr, color=color, linewidth=1.3, label=f"{label} (AUC={auc:.3f})")
    if show_diagonal:
        ax.plot([0, 1], [0, 1], color="#999999", linewidth=0.5, linestyle=":")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=7, loc="lower right")
    return {"fpr": fpr, "tpr": tpr, "auc": auc, "n": int(y.size)}


def precision_recall_curve(ax, y_true, scores, *, color: str = "#d98c4a",
                           label: str = "PR"):
    y, _ = _binary_scores(y_true, scores)
    tps = np.cumsum(y)
    fps = np.cumsum(1 - y)
    precision = tps / np.maximum(tps + fps, 1)
    recall = tps / tps[-1]
    precision = np.concatenate([[1.0], precision])
    recall = np.concatenate([[0.0], recall])
    ap = float(np.sum(np.diff(recall) * precision[1:]))
    prevalence = float(y.mean())
    ax.plot(recall, precision, color=color, linewidth=1.3,
            label=f"{label} (AP={ap:.3f})")
    ax.axhline(prevalence, color="#999999", linewidth=0.5, linestyle=":")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=7, loc="lower left")
    return {"precision": precision, "recall": recall,
            "average_precision": ap, "prevalence": prevalence}


def calibration_curve(ax, y_true, probabilities, *, n_bins: int = 10,
                      color: str = "#5f9e6e"):
    y = np.asarray(y_true, dtype=float).ravel()
    probabilities = np.asarray(probabilities, dtype=float).ravel()
    if y.size != probabilities.size:
        raise ValueError("y_true and probabilities must have equal length")
    bins = np.linspace(0, 1, n_bins + 1)
    index = np.clip(np.digitize(probabilities, bins) - 1, 0, n_bins - 1)
    rows = []
    for bin_index in range(n_bins):
        mask = index == bin_index
        if not mask.any():
            continue
        rows.append({
            "bin": int(bin_index),
            "mean_predicted": float(probabilities[mask].mean()),
            "fraction_positive": float(y[mask].mean()),
            "n": int(mask.sum()),
        })
    means = [row["mean_predicted"] for row in rows]
    observed = [row["fraction_positive"] for row in rows]
    ax.plot([0, 1], [0, 1], color="#999999", linewidth=0.5, linestyle=":")
    ax.plot(means, observed, marker="o", markersize=3.5, color=color,
            linewidth=1.0)
    ax.set_xlabel("Mean predicted probability")
    ax.set_ylabel("Observed frequency")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    return {"bins": rows}


def residual_plot(ax, fitted, residuals, *, color: str = "#7b6aa8", size: float = 14):
    fitted = np.asarray(fitted, dtype=float)
    residuals = np.asarray(residuals, dtype=float)
    mask = np.isfinite(fitted) & np.isfinite(residuals)
    ax.scatter(fitted[mask], residuals[mask], s=size, alpha=0.75,
               color=color, linewidth=0)
    ax.axhline(0, color="#666666", linewidth=0.6)
    ax.set_xlabel("Fitted value")
    ax.set_ylabel("Residual")
    return {"n": int(mask.sum()), "mean_residual": float(residuals[mask].mean()),
            "sd_residual": float(residuals[mask].std(ddof=1)) if mask.sum() > 1 else None}


def bland_altman(ax, method_a, method_b, *, color: str = "#3b6ea5",
                 size: float = 14):
    a = np.asarray(method_a, dtype=float)
    b = np.asarray(method_b, dtype=float)
    mask = np.isfinite(a) & np.isfinite(b)
    a, b = a[mask], b[mask]
    mean = (a + b) / 2
    difference = a - b
    md = float(difference.mean())
    sd = float(difference.std(ddof=1)) if difference.size > 1 else 0.0
    ax.scatter(mean, difference, s=size, alpha=0.75, color=color, linewidth=0)
    ax.axhline(md, color="#333333", linewidth=0.7)
    ax.axhline(md + 1.96 * sd, color="#b5483a", linewidth=0.6, linestyle="--")
    ax.axhline(md - 1.96 * sd, color="#b5483a", linewidth=0.6, linestyle="--")
    ax.set_xlabel("Mean of two methods")
    ax.set_ylabel("Difference (A − B)")
    return {"mean_difference": md, "sd_difference": sd,
            "lower_agreement": md - 1.96 * sd,
            "upper_agreement": md + 1.96 * sd, "n": int(difference.size)}


def bootstrap_ci(values, statistic=np.mean, *, n_boot: int = 2000,
                 ci: float = 0.95, seed: int | None = None):
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        raise ValueError("bootstrap needs at least two finite values")
    if not 0 < ci < 1:
        raise ValueError("ci must be in (0, 1)")
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, values.size, size=(n_boot, values.size))
    estimates = np.asarray([statistic(values[draw]) for draw in draws], dtype=float)
    alpha = (1 - ci) / 2
    return {
        "estimate": float(statistic(values)),
        "lower": float(np.quantile(estimates, alpha)),
        "upper": float(np.quantile(estimates, 1 - alpha)),
        "ci": ci,
        "n_boot": int(n_boot),
        "n": int(values.size),
        "samples": estimates,
    }


def forest_plot(ax, effects: Sequence[float], ci_low: Sequence[float],
                ci_high: Sequence[float], labels: Sequence[str] | None = None,
                *, null: float = 0.0, color: str = "#3b6ea5"):
    effects = np.asarray(effects, dtype=float)
    low = np.asarray(ci_low, dtype=float)
    high = np.asarray(ci_high, dtype=float)
    if not (effects.size == low.size == high.size):
        raise ValueError("effects, ci_low and ci_high must have equal length")
    if np.any(low > high):
        raise ValueError("each ci_low must be <= ci_high")
    labels = list(labels or [f"Study {i + 1}" for i in range(effects.size)])
    y = np.arange(effects.size)
    ax.errorbar(effects, y, xerr=[effects - low, high - effects], fmt="o",
                color=color, ecolor=color, elinewidth=0.8, capsize=2,
                markersize=3.5, linewidth=0)
    ax.axvline(null, color="#666666", linewidth=0.6, linestyle=":")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Effect (interval)")
    return {"effects": effects, "ci_low": low, "ci_high": high,
            "null": null, "labels": labels}


def kaplan_meier(ax, durations, events, *, label: str = "Survival",
                 color: str = "#3b6ea5", at_risk: bool = False):
    durations = np.asarray(durations, dtype=float)
    events = np.asarray(events, dtype=bool)
    if durations.size != events.size:
        raise ValueError("durations and events must have equal length")
    if durations.size == 0:
        raise ValueError("kaplan_meier needs at least one observation")
    order = np.argsort(durations)
    durations, events = durations[order], events[order]
    times = [0.0]
    survival = [1.0]
    current = 1.0
    for time in np.unique(durations):
        at_risk_count = int((durations >= time).sum())
        deaths = int(((durations == time) & events).sum())
        if deaths:
            current *= 1 - deaths / at_risk_count
            times.append(float(time))
            survival.append(float(current))
    ax.step(times, survival, where="post", color=color, linewidth=1.2,
            label=label)
    ax.set_xlabel("Time")
    ax.set_ylabel("Survival probability")
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=7)
    counts = {}
    if at_risk:
        counts = {float(time): int((durations >= time).sum())
                  for time in np.linspace(0, durations.max(), 6)}
    return {"times": times, "survival": survival, "at_risk": counts,
            "n": int(durations.size), "events": int(events.sum())}


def pca_biplot(ax, X, *, feature_names: Sequence[str] | None = None,
               groups: Sequence[Any] | None = None, scale: bool = True,
               arrow_scale: float = 1.0):
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] < 2:
        raise ValueError("X must be a 2D matrix with at least 2 samples and features")
    mask = np.isfinite(X).all(axis=1)
    X = X[mask]
    groups_array = None if groups is None else np.asarray(groups)[mask]
    centered = X - X.mean(axis=0)
    if scale:
        std = centered.std(axis=0, ddof=1)
        centered = centered / np.where(std == 0, 1, std)
    U, S, Vt = np.linalg.svd(centered, full_matrices=False)
    scores = U[:, :2] * S[:2]
    loadings = Vt[:2].T
    explained = (S**2) / np.sum(S**2)
    palette = ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b", "#7b6aa8"]
    if groups_array is None:
        ax.scatter(scores[:, 0], scores[:, 1], s=14, color=palette[0],
                   alpha=0.75, linewidth=0)
    else:
        for index, group in enumerate(dict.fromkeys(groups_array.tolist())):
            subset = scores[groups_array == group]
            ax.scatter(subset[:, 0], subset[:, 1], s=14, linewidth=0,
                       alpha=0.8, color=palette[index % len(palette)],
                       label=str(group))
        ax.legend(frameon=False, fontsize=7)
    names = list(feature_names or [f"V{i + 1}" for i in range(X.shape[1])])
    reach = np.abs(scores).max() if scores.size else 1.0
    for index, name in enumerate(names):
        dx, dy = loadings[index] * reach * arrow_scale
        ax.arrow(0, 0, dx, dy, color="#333333", width=0.001,
                 head_width=0.03, length_includes_head=True, linewidth=0.6)
        ax.text(dx * 1.08, dy * 1.08, name, fontsize=6.5, color="#333333")
    ax.axhline(0, color="#cccccc", linewidth=0.4)
    ax.axvline(0, color="#cccccc", linewidth=0.4)
    ax.set_xlabel(f"PC1 ({explained[0]:.1%})")
    ax.set_ylabel(f"PC2 ({explained[1]:.1%})")
    return {"scores": scores, "loadings": loadings,
            "explained_variance_ratio": explained[:2],
            "n": int(X.shape[0]), "features": names}


def parallel_coordinates(ax, frame, class_column: str,
                         columns: Sequence[str] | None = None, *,
                         scale: bool = True, alpha: float = 0.45,
                         colors: Sequence[str] | None = None):
    columns = list(columns or [c for c in frame.columns
                               if c != class_column
                               and np.issubdtype(frame[c].dtype, np.number)])
    if len(columns) < 2:
        raise ValueError("parallel_coordinates needs at least two numeric columns")
    data = frame[columns].to_numpy(dtype=float)
    if scale:
        low = data.min(axis=0)
        high = data.max(axis=0)
        data = (data - low) / np.where(high - low == 0, 1, high - low)
    palette = list(colors or ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b",
                              "#7b6aa8", "#c9a227"])
    classes = list(dict.fromkeys(frame[class_column].tolist()))
    x = np.arange(len(columns))
    for class_index, label in enumerate(classes):
        rows = data[(frame[class_column] == label).to_numpy()]
        color = palette[class_index % len(palette)]
        for row in rows:
            ax.plot(x, row, color=color, alpha=alpha, linewidth=0.7)
        ax.plot([], [], color=color, label=str(label), linewidth=1.2)
    ax.set_xticks(x)
    ax.set_xticklabels(columns, rotation=20, ha="right")
    ax.set_ylim(-0.05, 1.05)
    ax.legend(frameon=False, fontsize=7)
    return {"columns": columns, "classes": classes,
            "normalised": bool(scale), "rows": int(len(frame))}


def correlation_matrix(ax, frame, *, method: str = "pearson",
                       annotate: bool = True, cmap: str = "vik"):
    from .palettes import to_cmap

    correlation = frame.corr(method=method, numeric_only=True)
    values = correlation.to_numpy(dtype=float)
    image = ax.imshow(values, cmap=to_cmap(cmap) if isinstance(cmap, str) else cmap,
                      vmin=-1, vmax=1, interpolation="nearest")
    labels = list(correlation.columns)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=45, ha="right")
    ax.set_yticklabels(labels)
    if annotate:
        for row in range(values.shape[0]):
            for column in range(values.shape[1]):
                value = values[row, column]
                if np.isfinite(value):
                    ax.text(column, row, f"{value:.2f}", ha="center",
                            va="center", fontsize=5.8,
                            color="#ffffff" if abs(value) > 0.6 else "#1a1a1a")
    ax.figure.colorbar(image, ax=ax, shrink=0.85)
    return {"matrix": correlation, "method": method, "n": int(len(frame))}


def radar_chart(ax, categories: Sequence[str],
                series: Mapping[str, Sequence[float]], *,
                colors: Sequence[str] | None = None, fill_alpha: float = 0.18):
    if not hasattr(ax, "set_theta_zero_location"):
        raise TypeError("radar_chart requires a polar axes")
    categories = list(categories)
    count = len(categories)
    if count < 3:
        raise ValueError("radar_chart needs at least three categories")
    angles = np.linspace(0, 2 * np.pi, count, endpoint=False).tolist()
    angles += angles[:1]
    palette = list(colors or ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b",
                              "#7b6aa8", "#c9a227"])
    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=7)
    for index, (label, values) in enumerate(series.items()):
        values = list(values)
        if len(values) != count:
            raise ValueError(f"series {label!r} must match the category count")
        values += values[:1]
        color = palette[index % len(palette)]
        ax.plot(angles, values, color=color, linewidth=1.1, label=str(label))
        ax.fill(angles, values, color=color, alpha=fill_alpha)
    ax.legend(frameon=False, fontsize=7, loc="upper right",
              bbox_to_anchor=(1.25, 1.1))
    return {"categories": categories, "series": {k: list(v) for k, v in series.items()}}

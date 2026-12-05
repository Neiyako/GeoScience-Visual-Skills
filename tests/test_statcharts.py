"""Statistical chart catalogue: statistics, plots and metadata contracts."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from gsvi.statcharts import (
    CHART_SPECS,
    bland_altman,
    bootstrap_ci,
    calibration_curve,
    correlation_matrix,
    ecdf,
    forest_plot,
    kaplan_meier,
    list_chart_specs,
    parallel_coordinates,
    pca_biplot,
    precision_recall_curve,
    radar_chart,
    residual_plot,
    ridgeline,
    roc_curve,
    strip_plot,
)


def test_chart_registry_has_required_metadata():
    specs = list_chart_specs()
    assert len(specs) >= 15
    required = {"id", "question", "input", "cautions", "preset", "gradient"}
    assert set(CHART_SPECS) >= {"roc", "precision_recall", "calibration",
                                "forest", "kaplan_meier", "pca_biplot"}
    for spec in specs:
        assert required <= set(spec), spec["id"]


def test_roc_perfect_and_uninformative():
    truth = np.array([0] * 50 + [1] * 50)
    perfect = np.concatenate([np.linspace(0.0, 0.4, 50),
                              np.linspace(0.6, 1.0, 50)])
    fig, ax = plt.subplots()
    result = roc_curve(ax, truth, perfect)
    assert result["auc"] == pytest.approx(1.0)
    assert len(result["fpr"]) == len(result["tpr"])
    plt.close(fig)

    rng = np.random.default_rng(7)
    random_scores = rng.normal(size=100)
    fig, ax = plt.subplots()
    result = roc_curve(ax, truth, random_scores)
    assert 0.35 <= result["auc"] <= 0.65
    plt.close(fig)


def test_precision_recall_and_calibration():
    truth = np.array([0] * 70 + [1] * 30)
    scores = np.concatenate([np.linspace(0.0, 0.55, 70),
                             np.linspace(0.45, 1.0, 30)])
    fig, ax = plt.subplots()
    result = precision_recall_curve(ax, truth, scores)
    assert result["average_precision"] > 0.7
    assert result["prevalence"] == pytest.approx(0.3)
    plt.close(fig)

    rng = np.random.default_rng(11)
    probabilities = rng.uniform(0, 1, 400)
    truth_cal = rng.binomial(1, probabilities)
    fig, ax = plt.subplots()
    result = calibration_curve(ax, truth_cal, probabilities, n_bins=8)
    assert len(result["bins"]) >= 5
    plt.close(fig)


def test_residual_and_bland_altman_statistics():
    rng = np.random.default_rng(3)
    fitted = np.linspace(0, 10, 60)
    residuals = rng.normal(0, 0.5, 60)
    fig, ax = plt.subplots()
    result = residual_plot(ax, fitted, residuals)
    assert result["n"] == 60
    assert abs(result["mean_residual"]) < 0.3
    plt.close(fig)

    a = rng.normal(10, 2, 60)
    b = a + rng.normal(0.4, 0.8, 60)
    fig, ax = plt.subplots()
    result = bland_altman(ax, a, b)
    assert result["lower_agreement"] < result["mean_difference"] < result["upper_agreement"]
    assert result["n"] == 60
    plt.close(fig)


def test_bootstrap_is_reproducible_and_brackets_estimate():
    values = np.linspace(1, 9, 80)
    first = bootstrap_ci(values, n_boot=500, seed=5)
    second = bootstrap_ci(values, n_boot=500, seed=5)
    assert first["lower"] == second["lower"]
    assert first["lower"] <= first["estimate"] <= first["upper"]
    assert first["n"] == 80


def test_forest_plot_and_kaplan_meier():
    fig, ax = plt.subplots()
    result = forest_plot(ax, effects=[0.4, 0.9, -0.2],
                         ci_low=[0.1, 0.5, -0.5],
                         ci_high=[0.7, 1.3, 0.1],
                         labels=["A", "B", "C"])
    assert result["labels"] == ["A", "B", "C"]
    assert len(ax.lines) >= 4
    plt.close(fig)

    durations = np.array([1, 2, 2, 3, 4, 5, 5, 6, 8, 10], dtype=float)
    events = np.array([1, 1, 0, 1, 0, 1, 1, 0, 1, 0], dtype=bool)
    fig, ax = plt.subplots()
    result = kaplan_meier(ax, durations, events, at_risk=True)
    assert result["survival"][0] == 1.0
    assert all(b <= a for a, b in zip(result["survival"], result["survival"][1:]))
    assert result["n"] == 10
    assert result["events"] == 6
    assert result["at_risk"]
    plt.close(fig)


def test_pca_biplot_reports_variance_and_loadings():
    rng = np.random.default_rng(13)
    factors = rng.normal(size=(80, 2))
    data = factors @ rng.normal(size=(2, 5)) + rng.normal(0, 0.1, size=(80, 5))
    fig, ax = plt.subplots()
    result = pca_biplot(ax, data, feature_names=[f"F{i}" for i in range(5)])
    assert result["scores"].shape == (80, 2)
    assert result["loadings"].shape == (5, 2)
    assert 0.0 < float(np.sum(result["explained_variance_ratio"])) <= 1.0
    plt.close(fig)


def test_parallel_coordinates_and_correlation_matrix():
    frame = pd.DataFrame({
        "class": ["A", "B"] * 20,
        "x": np.linspace(0, 1, 40),
        "y": np.linspace(1, 0, 40),
        "z": np.arange(40, dtype=float),
    })
    fig, ax = plt.subplots()
    result = parallel_coordinates(ax, frame, "class")
    assert result["columns"] == ["x", "y", "z"]
    assert len(ax.lines) >= 40
    plt.close(fig)

    fig, ax = plt.subplots()
    result = correlation_matrix(ax, frame[["x", "y", "z"]])
    matrix = result["matrix"].to_numpy()
    assert matrix.shape == (3, 3)
    assert np.allclose(np.diag(matrix), 1.0)
    plt.close(fig)


def test_radar_chart_closes_series():
    fig = plt.figure()
    ax = fig.add_subplot(111, projection="polar")
    result = radar_chart(ax, ["A", "B", "C", "D"],
                         {"one": [1, 2, 3, 4], "two": [4, 3, 2, 1]})
    assert result["categories"] == ["A", "B", "C", "D"]
    assert len(ax.lines) == 2
    plt.close(fig)


def test_distribution_helpers():
    rng = np.random.default_rng(17)
    values = rng.normal(size=120)
    fig, ax = plt.subplots()
    result = ecdf(ax, values)
    assert result["n"] == 120
    assert result["ecdf"][-1] == 1.0
    plt.close(fig)

    fig, ax = plt.subplots()
    result = ridgeline(ax, [rng.normal(0, 0.5, 80), rng.normal(1, 0.5, 80)],
                       ["low", "high"])
    assert len(result["groups"]) == 2
    plt.close(fig)

    fig, ax = plt.subplots()
    result = strip_plot(ax, [rng.normal(size=30), rng.normal(size=30)],
                        ["one", "two"])
    assert result["n"] == [30, 30]
    plt.close(fig)

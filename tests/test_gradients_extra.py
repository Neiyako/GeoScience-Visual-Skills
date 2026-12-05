"""Extended gradient encoders: heatmap, hexbin, KDE and contour."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from gsvi.gradients import (
    gradient_contour,
    gradient_heatmap,
    gradient_hexbin,
    gradient_kde,
)


def test_gradient_heatmap_returns_image_and_colorbar():
    values = np.arange(100, dtype=float).reshape(10, 10)
    fig, ax = plt.subplots()
    image = gradient_heatmap(ax, values, cmap="batlow")
    assert image.get_array().shape == (10, 10)
    assert len(fig.axes) == 2  # main axes + colorbar
    plt.close(fig)


def test_gradient_hexbin_returns_collection():
    rng = np.random.default_rng(3)
    x = rng.normal(size=500)
    y = rng.normal(size=500)
    fig, ax = plt.subplots()
    collection = gradient_hexbin(ax, x, y, gridsize=12, cmap="batlow")
    assert collection.get_array().size > 0
    assert len(fig.axes) == 2
    plt.close(fig)


def test_gradient_kde_returns_grid_and_density():
    rng = np.random.default_rng(5)
    values = rng.normal(size=300)
    fig, ax = plt.subplots()
    result = gradient_kde(ax, values, cmap="batlow")
    assert result["grid"].shape == (256,)
    assert result["density"].shape == (256,)
    assert np.all(result["density"] >= 0)
    assert result["artists"]
    plt.close(fig)


def test_gradient_contour_returns_levels():
    x = np.linspace(0, 1, 30)
    y = np.linspace(0, 1, 25)
    xx, yy = np.meshgrid(x, y)
    z = np.sin(2 * np.pi * xx) * np.cos(2 * np.pi * yy)
    fig, ax = plt.subplots()
    artist = gradient_contour(ax, x, y, z, levels=8, cmap="vik")
    assert len(artist.levels) >= 8
    assert len(fig.axes) == 2
    plt.close(fig)


def test_gradient_kde_needs_two_values():
    fig, ax = plt.subplots()
    with pytest.raises(ValueError):
        gradient_kde(ax, [1.0])
    plt.close(fig)

"""Terrain extras: hypsometric curve."""
from __future__ import annotations

import numpy as np
import pytest

from gsvi.terrain import hypsometric_curve


def test_hypsometric_curve_is_monotonic_and_bounded():
    rng = np.random.default_rng(7)
    elevation = rng.uniform(0, 3000, size=(80, 80))
    elevation[0:5, 0:5] = np.nan
    result = hypsometric_curve(elevation, bins=20)
    assert result["valid_cells"] == 80 * 80 - 25
    assert result["min"] == pytest.approx(float(np.nanmin(elevation)))
    assert result["max"] == pytest.approx(float(np.nanmax(elevation)))
    assert result["area_fraction_above"].shape == (20,)
    assert np.all(np.diff(result["area_fraction_above"]) <= 1e-12)
    assert result["area_fraction_above"][0] == pytest.approx(1.0)
    assert 0.0 <= result["hypsometric_integral"] <= 1.0


def test_hypsometric_curve_respects_valid_mask():
    elevation = np.linspace(0, 100, 100).reshape(10, 10)
    mask = np.ones_like(elevation, dtype=bool)
    mask[:, :5] = False
    result = hypsometric_curve(elevation, bins=10, valid_mask=mask)
    assert result["valid_cells"] == 50
    assert result["min"] == pytest.approx(float(elevation[mask].min()))
    assert result["max"] == pytest.approx(float(elevation[mask].max()))


def test_hypsometric_curve_rejects_constant_or_empty():
    with pytest.raises(ValueError):
        hypsometric_curve(np.ones((10, 10)))
    with pytest.raises(ValueError):
        hypsometric_curve(np.full((10, 10), np.nan))

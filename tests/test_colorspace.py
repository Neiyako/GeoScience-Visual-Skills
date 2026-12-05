"""Colour science contracts: sRGB, CIELAB, WCAG and CVD simulation."""
from __future__ import annotations

import numpy as np
import pytest

from gsvi.colorspace import (
    best_text_color,
    contrast_ratio,
    cvd_simulate,
    delta_e76,
    hex_to_rgb,
    lab_to_rgb,
    relative_luminance,
    rgb_to_hex,
    rgb_to_lab,
    srgb_to_linear,
)


def test_hex_rgb_roundtrip():
    for value in ("#EC685D", "#82B6DF", "#000000", "#FFFFFF"):
        assert rgb_to_hex(hex_to_rgb(value)).lower() == value.lower()


def test_hex_requires_hash():
    with pytest.raises(ValueError):
        hex_to_rgb("EC685D")


def test_lab_reference_points():
    white = rgb_to_lab((1.0, 1.0, 1.0))
    black = rgb_to_lab((0.0, 0.0, 0.0))
    assert white[0] == pytest.approx(100.0, abs=0.1)
    assert black[0] == pytest.approx(0.0, abs=0.1)
    assert abs(white[1]) < 0.05 and abs(white[2]) < 0.05


def test_lab_roundtrip():
    rgb = np.array(hex_to_rgb("#4F7580"))
    restored = np.array(lab_to_rgb(rgb_to_lab(rgb)))
    assert np.allclose(rgb, restored, atol=2e-3)


def test_relative_luminance_and_contrast():
    assert relative_luminance((1, 1, 1)) == pytest.approx(1.0)
    assert relative_luminance((0, 0, 0)) == pytest.approx(0.0)
    assert contrast_ratio((0, 0, 0), (1, 1, 1)) == pytest.approx(21.0, rel=1e-3)
    assert contrast_ratio((0.4667, 0.4667, 0.4667), (0.4667, 0.4667, 0.4667)) == pytest.approx(1.0)


def test_best_text_color_switches():
    assert best_text_color((0.067, 0.067, 0.067)) == "#ffffff"
    assert best_text_color((0.969, 0.953, 0.933)) == "#111111"


def test_srgb_linear_endpoints():
    assert srgb_to_linear(0.0) == pytest.approx(0.0)
    assert srgb_to_linear(1.0) == pytest.approx(1.0)


def test_delta_e_identity_and_black_white():
    lab = rgb_to_lab((0.5, 0.5, 0.5))
    assert delta_e76(lab, lab) == pytest.approx(0.0)
    assert delta_e76(rgb_to_lab((0, 0, 0)), rgb_to_lab((1, 1, 1))) > 90


@pytest.mark.parametrize("kind", ["protanopia", "deuteranopia", "tritanopia"])
def test_cvd_simulation_shape_and_range(kind):
    rgb = np.array([[0.9, 0.4, 0.3], [0.2, 0.6, 0.8], [0.1, 0.1, 0.1]])
    out = cvd_simulate(rgb, kind)
    assert out.shape == rgb.shape
    assert np.all(out >= 0) and np.all(out <= 1)
    assert not np.allclose(out, rgb)


def test_cvd_rejects_unknown_kind():
    with pytest.raises(ValueError):
        cvd_simulate((0.5, 0.5, 0.5), "achromatopsia")

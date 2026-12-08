"""Centralized design tokens: resolution, overrides and membership."""
from __future__ import annotations

import copy

import pytest
import yaml

from gsvi.design import (
    DesignConfigError,
    DesignFontError,
    DesignTokens,
    load_tokens,
)
from gsvi.fonts import font_available
from gsvi.palettes import get_palette
from gsvi.presets import Preset, load_preset

FIXED_FONTS = font_available("Comic Sans MS") and font_available("Xiaolai")


@pytest.fixture(scope="module")
def nature_tokens():
    if not FIXED_FONTS:
        pytest.skip("fixed Comic Sans MS + Xiaolai faces are not installed here")
    return load_tokens("nature", level="strict")


def test_tokens_resolve_fixed_fonts_and_fingerprint(nature_tokens):
    tokens = nature_tokens
    assert isinstance(tokens, DesignTokens)
    assert tokens.fonts.primary_latin == "Comic Sans MS"
    assert tokens.fonts.primary_cjk == "Xiaolai"
    assert tokens.fonts.resolved_latin.path
    assert tokens.fonts.resolved_cjk.path
    assert tokens.fonts.resolved_cjk.glyphs_ok is True
    assert len(tokens.fingerprint) == 16
    assert tokens.background == "#ffffff"
    assert tokens.palette_ids["sequential"] == "batlow"


def test_unknown_local_preset_is_rejected_in_strict():
    # atlas.yaml exists in design-presets/ but is not in manifest.yaml.
    with pytest.raises(DesignConfigError):
        load_tokens("atlas", level="strict")


def test_custom_preset_path_requires_custom_level(tmp_path):
    raw = copy.deepcopy(load_preset("nature").raw)
    raw["id"] = "custom-test"
    raw["name"] = "Custom Test"
    path = tmp_path / "custom.yaml"
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    with pytest.raises(DesignConfigError):
        load_tokens(path, level="strict")
    tokens = load_tokens(path, level="custom")
    assert tokens.id == "custom-test"
    assert tokens.custom is True


def test_font_override_requires_user_request_and_non_strict():
    if not (font_available("Arial") and font_available("PingFang SC")):
        pytest.skip("Arial/PingFang SC unavailable")
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="strict",
                    font_override={"latin": ["Arial"]},
                    user_request="user asked")
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="standard",
                    font_override={"latin": ["Arial"]})
    tokens = load_tokens(
        "nature", level="standard",
        font_override={"latin": ["Arial"], "cjk": ["PingFang SC"]},
        user_request="User explicitly requested Arial for a venue template.",
    )
    assert tokens.fonts.primary_latin == "Arial"
    assert tokens.fonts.primary_cjk == "PingFang SC"
    assert tokens.user_request


def test_missing_fixed_face_is_a_hard_error_in_strict(monkeypatch):
    import gsvi.design.tokens as tokens_module

    def fake_resolve(chain):
        if "Comic Sans MS" in chain:
            return "Arial", ["Comic Sans MS"]
        return "Xiaolai", []

    monkeypatch.setattr(tokens_module, "resolve_chain", fake_resolve)
    with pytest.raises(DesignFontError):
        tokens_module.load_tokens("nature", level="strict")


def test_palette_override_requires_reason_and_non_strict(nature_tokens):
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="strict",
                    palette_overrides={"categorical": "gsvi-earth"},
                    override_reason="reason")
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="standard",
                    palette_overrides={"categorical": "gsvi-earth"})
    tokens = load_tokens("nature", level="standard",
                         palette_overrides={"categorical": "gsvi-earth"},
                         override_reason="The user's section theme uses earth tones.")
    assert tokens.palette_ids["categorical"] == "gsvi-earth"
    assert tokens.categorical_colors[0] == "#3b6ea5"


def test_categorical_subset_is_validated_and_member_colors_change():
    tokens = load_tokens("journal-reference", level="strict",
                         categorical_subset=[0, 1, 3, 8])
    assert len(tokens.categorical_colors) == 4
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="strict", categorical_subset=[0, 99])
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="strict",
                    categorical_subset=list(range(9)))


def test_preset_declared_categorical_subset_is_applied():
    tokens = load_tokens("journal-reference", level="strict")
    expected = [get_palette("journal-soft").colors[i] for i in (0, 1, 3, 8)]
    assert list(tokens.categorical_colors) == expected
    cycle = tokens.expected_rc()["axes.prop_cycle"].by_key()["color"]
    assert list(cycle) == expected


def test_forged_preset_object_is_rejected():
    canonical = load_preset("nature")
    raw = copy.deepcopy(canonical.raw)
    raw["ink"]["primary"] = "#000000"
    forged = Preset(
        id=canonical.id,
        name=canonical.name,
        description=canonical.description,
        raw=raw,
        path=canonical.path,
        extends=canonical.extends,
    )
    with pytest.raises(DesignConfigError):
        load_tokens(forged, level="strict")


def test_font_fallback_requires_a_written_reason():
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="standard", allow_font_fallback=True)


def test_serif_preset_keeps_its_declared_family():
    tokens = load_tokens("science", level="strict")
    assert "DejaVu Serif" in tokens.fonts.rc_family
    assert "DejaVu Sans" not in tokens.fonts.rc_family
    assert tokens.expected_rc()["font.family"] == list(tokens.fonts.rc_family)


def test_allowed_colour_membership(nature_tokens):
    tokens = nature_tokens
    ok, distance, nearest = tokens.is_allowed_color(tokens.categorical_colors[0])
    assert ok and distance == 0.0 and nearest == tokens.categorical_colors[0].lower()
    ok, distance, _ = tokens.is_allowed_color("#1f77b4")
    assert not ok and distance > tokens.artist_tolerance
    assert tokens.is_allowed_color("#ffffff")[0]


def test_fingerprint_changes_with_subset_and_palette_override():
    base = load_tokens("nature", level="strict")
    subset = load_tokens("nature", level="strict", categorical_subset=[0, 1, 2])
    override = load_tokens("nature", level="standard",
                           palette_overrides={"categorical": "gsvi-earth"},
                           override_reason="documented study theme")
    assert base.fingerprint != subset.fingerprint
    assert base.fingerprint != override.fingerprint


def test_sidecar_contains_background_fonts_and_override_reason(nature_tokens):
    data = nature_tokens.as_sidecar()
    assert data["background"] == "#ffffff"
    assert data["axes_facecolor"] == "#ffffff"
    assert data["fonts"]["resolved_latin"]["resolved"] == "Comic Sans MS"
    assert "figure_mm" in data
    assert "override_reason" in data

"""Design Constitution: structure, preset validation and mandatory rules."""
from __future__ import annotations

import copy

from gsvi.design import (
    load_constitution,
    load_tokens,
    validate_preset,
    verify_all_presets,
)
from gsvi.fonts import font_available
from gsvi.presets import load_preset


def test_constitution_is_mandatory_and_fixes_faces():
    constitution = load_constitution()
    assert constitution.raw["schema"] == "gsvi-design-constitution/1"
    assert constitution.raw["status"] == "mandatory"
    assert constitution.default_level == "strict"
    assert constitution.fixed_latin == "Comic Sans MS"
    assert constitution.fixed_cjk == "Xiaolai"
    assert "jet" in constitution.prohibited_palettes


def test_every_shipped_preset_passes_the_constitution():
    report = verify_all_presets()
    assert report["verdict"] == "PASS", [
        (row["preset"], row["issues"]) for row in report["presets"]
        if row["status"] != "PASS"
    ]


def test_preset_with_a_different_primary_font_fails():
    raw = copy.deepcopy(load_preset("nature").raw)
    raw["font"]["latin"] = ["Arial", "Comic Sans MS", "DejaVu Sans"]
    issues = validate_preset(raw)
    assert any(issue["code"] == "fonts.fixed_latin" for issue in issues)
    assert any(issue["severity"] == "fail" for issue in issues)


def test_preset_with_prohibited_palette_fails():
    raw = copy.deepcopy(load_preset("nature").raw)
    raw["palette"]["sequential"] = "jet"
    issues = validate_preset(raw)
    assert any(issue["code"] == "palettes.prohibited" for issue in issues)


def test_preset_below_minimum_font_fails():
    raw = copy.deepcopy(load_preset("nature").raw)
    raw["font"]["tick_size"] = 4
    issues = validate_preset(raw)
    assert any(issue["code"] == "fonts.below_min" for issue in issues)


def test_rc_prohibited_cmap_and_unapproved_family_fail():
    raw = copy.deepcopy(load_preset("nature").raw)
    rc = raw.setdefault("matplotlib", {}).setdefault("rc", {})
    rc["image.cmap"] = "jet"
    issues = validate_preset(raw)
    assert any(issue["code"] == "rc.prohibited_cmap" for issue in issues)
    raw = copy.deepcopy(load_preset("nature").raw)
    rc = raw.setdefault("matplotlib", {}).setdefault("rc", {})
    rc["font.family"] = ["Impact"]
    issues = validate_preset(raw)
    assert any(issue["code"] == "rc.font_family" for issue in issues)


def test_constitution_missing_nested_rule_is_rejected(tmp_path):
    import pytest
    import yaml

    raw = yaml.safe_load(
        load_constitution().path.read_text(encoding="utf-8"))
    del raw["palettes"]["role_kinds"]
    path = tmp_path / "constitution.yaml"
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    with pytest.raises(Exception):
        load_constitution(path)


def test_every_preset_has_required_tokens_and_gradient():
    constitution = load_constitution()
    for preset in __import__("gsvi.presets", fromlist=["list_presets"]).list_presets():
        for path in constitution.colors["required_tokens"]:
            node = preset.raw
            for part in path.split("."):
                assert isinstance(node, dict) and part in node, (preset.id, path)
                node = node[part]
        assert "gradient" in preset.raw, preset.id


def test_strict_tokens_require_the_fixed_faces():
    if not (font_available("Comic Sans MS") and font_available("Xiaolai")):
        import pytest
        pytest.skip("fixed Comic Sans MS + Xiaolai faces are not installed here")
    tokens = load_tokens("nature", level="strict")
    assert tokens.fonts.primary_latin == "Comic Sans MS"
    assert tokens.fonts.primary_cjk == "Xiaolai"

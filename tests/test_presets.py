"""Preset schema, inheritance and export adapters."""
from __future__ import annotations

import pytest

from gsvi.fonts import font_available
from gsvi.presets import (
    list_presets,
    load_preset,
    matplotlib_rc,
    preset_path,
    to_css,
    to_ggplot_theme,
    to_plotly_template,
    to_tokens,
    validate_preset,
)


def test_twelve_presets_are_loadable():
    presets = list_presets()
    assert len(presets) == 12
    ids = {p.id for p in presets}
    assert {"nature", "science", "agu", "minimal", "gradient", "cartography",
            "terrain", "3d", "comic", "chinese-academic", "editorial",
            "journal-reference"} == ids


def test_manifest_keeps_local_presets_out_of_the_public_contract(root):
    import yaml

    manifest = root / "design-presets" / "manifest.yaml"
    assert manifest.exists()
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    assert data["schema"] == "gsvi-preset-manifest/1"
    assert len(data["presets"]) == 12
    # An unlisted YAML may exist locally (e.g. research artefact) but must not
    # change list_presets(); the manifest is the single source of enumeration.
    assert {p.id for p in list_presets()} == set(data["presets"])


def test_inheritance_merges_parent_and_child():
    preset = load_preset("journal-reference")
    assert preset.extends == "nature"
    assert preset.raw["figure"]["width_mm"] == 160
    assert preset.raw["font"]["base_size"] == 8
    assert preset.raw["axes"]["spines"] == ["left", "bottom"]


def test_journal_preset_uses_measured_four_colour_subset():
    preset = load_preset("journal-reference")
    colors = preset.raw["palette"]
    assert colors["categorical"] == "journal-soft"
    assert list(colors["categorical_subset"]) == [0, 1, 3, 8]
    rc = matplotlib_rc(preset)
    cycle = [item["color"] for item in rc["axes.prop_cycle"]]
    assert cycle == ["#EC685D", "#82B6DF", "#73C5B7", "#C0C7CE"]


def test_matplotlib_rc_has_concrete_font_fallback_chain():
    preset = load_preset("nature")
    rc = matplotlib_rc(preset)
    family = rc["font.sans-serif"]
    assert "DejaVu Sans" in family
    assert all(font_available(name) for name in family)
    assert preset.raw["font"]["latin"][0] == "Comic Sans MS"
    assert "Xiaolai" in preset.raw["font"]["cjk"]
    assert rc["savefig.dpi"] == 300


def test_pdf_and_svg_font_embedding_settings():
    rc = matplotlib_rc("nature")
    assert rc["pdf.fonttype"] == 42
    assert rc["svg.fonttype"] == "none" or rc["svg.fonttype"] == "path"


def test_css_export_contains_tokens():
    css = to_css("journal-reference")
    assert "--gsvi-preset: journal-reference" in css
    assert "--gsvi-ink-primary: #1a1a1a" in css
    assert "--gsvi-cat-1: #EC685D" in css
    assert "font-size" in css


def test_plotly_and_ggplot_exports():
    plotly = to_plotly_template("journal-reference")
    colorway = plotly["template"]["layout"]["colorway"]
    assert colorway == ["#EC685D", "#82B6DF", "#73C5B7", "#C0C7CE"]
    ggplot = to_ggplot_theme("journal-reference")
    assert "gsvi_preset" in ggplot
    assert "journal-soft" in ggplot or "#EC685D" in ggplot


def test_tokens_are_json_serialisable():
    import json

    tokens = to_tokens("nature")
    json.dumps(tokens)
    assert tokens["id"] == "nature"
    assert "colors" in tokens and "fonts" in tokens


def test_validator_rejects_missing_required_block():
    preset = load_preset("nature")
    raw = dict(preset.raw)
    raw.pop("font")
    with pytest.raises(ValueError):
        validate_preset(raw)


def test_preset_path_rejects_traversal(tmp_path):
    with pytest.raises((ValueError, FileNotFoundError)):
        preset_path("../../etc/passwd")

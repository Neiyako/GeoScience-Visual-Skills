"""Font resolution, glyph coverage and CJK fallback."""
from __future__ import annotations

import pytest

from gsvi.fonts import (
    available_fonts,
    check_fonts,
    find_font_file,
    font_available,
    glyph_coverage,
    render_font_preview,
    theme_font_report,
)


def test_system_has_at_least_one_font():
    fonts = available_fonts()
    assert len(fonts) > 5
    assert any(name.lower().startswith("dejavu") for name in fonts)


def test_dejavu_serif_resolves():
    assert font_available("DejaVu Serif")
    path = find_font_file("DejaVu Serif")
    assert path and path.lower().endswith((".ttf", ".otf", ".ttc"))


def test_glyph_coverage_latin_and_missing():
    path = find_font_file("DejaVu Sans")
    assert path
    latin = glyph_coverage(path, "GeoScience ±×°′″–— μ °C")
    assert latin["ok"]
    unknown = glyph_coverage(path, "\U000F0000")
    assert unknown["missing"]


def test_check_fonts_reports_unavailable_without_crashing():
    rows = check_fonts(["DejaVu Sans", "Definitely Not A Font 12345"])
    assert rows[0]["available"] is True
    assert rows[1]["available"] is False
    assert rows[1]["path"] is None


def test_theme_report_has_fallback_evidence():
    report = theme_font_report("nature")
    assert report["resolved_latin"]
    assert report["resolved_cjk"]
    assert report["cjk_glyph_coverage"]["ok"]


def test_font_preview_renders(tmp_path):
    path = render_font_preview(tmp_path / "fonts.png", preset="nature")
    assert path.exists() and path.stat().st_size > 10_000


@pytest.mark.parametrize("preset", ["journal-reference", "chinese-academic"])
def test_font_stacks_resolve(preset):
    report = theme_font_report(preset)
    assert report["resolved_latin"]
    assert report["cjk_glyph_coverage"]["ok"]

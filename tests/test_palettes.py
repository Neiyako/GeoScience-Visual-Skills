"""Palette catalogue contracts and accessibility analysis."""
from __future__ import annotations

import matplotlib
import pytest
from matplotlib.colors import Colormap, ListedColormap

from gsvi.palettes import (
    PALETTE_KINDS,
    analyze,
    get_palette,
    list_palettes,
    load_catalog,
    register_colormaps,
    subset_palette,
    to_cmap,
)


def test_catalog_has_all_kinds_and_reference_palettes():
    catalog = load_catalog()
    assert len(catalog) >= 33
    for kind in PALETTE_KINDS:
        assert any(p.kind == kind for p in catalog.values()), kind
    for pid in ("journal-soft", "journal-muted", "journal-earth", "journal-pastel"):
        assert pid in catalog


def test_journal_style_2026_transcriptions():
    catalog = load_catalog()
    assert len(catalog) >= 52
    ids = (
        "journal-nature", "journal-science", "journal-lancet", "journal-nejm",
        "journal-cell", "journal-wong", "journal-medical", "journal-immunology",
        "journal-diverging", "journal-biomed-pastel", "gradient-2026-dusk",
        "gradient-2026-spring", "gradient-2026-magenta", "gradient-2026-pastel",
    )
    for pid in ids:
        assert pid in catalog, pid
        assert "rights status unknown" in catalog[pid].source["license"]
    assert get_palette("journal-nature").kind == "sequential"
    assert get_palette("journal-immunology").kind == "diverging"
    biomed = get_palette("journal-biomed-pastel")
    assert len(biomed.colors) == 6
    assert analyze(biomed)["verdict"] == "FAIL"
    subset = subset_palette("journal-biomed-pastel", [1, 0, 3, 2])
    assert analyze(subset)["verdict"] == "CONDITIONAL_PASS"


def test_journal_reference_transcription_is_complete():
    soft = get_palette("journal-soft")
    assert soft.kind == "qualitative"
    assert len(soft.colors) == 10
    assert soft.colors[0].lower() == "#ec685d"
    assert "rights status unknown" in soft.source["license"]


def test_journal_sheet_2026_12_08_transcription():
    catalog = load_catalog()
    assert len(catalog) >= 59
    ids = (
        "journal-spectrum", "journal-sky", "journal-cobalt", "journal-orchid",
        "journal-blush", "journal-ochre", "journal-rose",
    )
    for pid in ids:
        assert pid in catalog, pid
        assert "rights status unknown" in catalog[pid].source["license"]
    spectrum = get_palette("journal-spectrum")
    assert spectrum.kind == "qualitative"
    assert len(spectrum.colors) == 9
    assert spectrum.colors[0].lower() == "#6e8fb2"
    assert analyze(spectrum)["verdict"] == "CONDITIONAL_PASS"
    rose = get_palette("journal-rose")
    assert rose.kind == "sequential"
    assert rose.colors[-1].lower() == "#aa3249"


def test_subset_keeps_order_and_identity():
    subset = subset_palette("journal-soft", [0, 1, 3, 8])
    assert subset.colors == ("#EC685D", "#82B6DF", "#73C5B7", "#C0C7CE")
    assert subset.kind == "qualitative"
    assert "subset" in subset.id


def test_qualitative_cmap_is_listed_not_interpolated():
    cmap = to_cmap("journal-soft")
    assert isinstance(cmap, ListedColormap)
    assert cmap.N == 10
    assert cmap(0.0)[:3] != cmap(0.5)[:3]


@pytest.mark.parametrize("pid", ["viridis", "vik", "gsvi-hypsometric", "twilight"])
def test_continuous_cmaps_are_colormaps(pid):
    cmap = to_cmap(pid)
    assert isinstance(cmap, Colormap)
    assert len(cmap(0.25)) == 4


def test_analysis_verdict_vocabulary():
    result = analyze("journal-soft")
    assert result["verdict"] in ("PASS", "CONDITIONAL_PASS", "FAIL",
                                 "INSUFFICIENT_EVIDENCE")
    assert result["id"] == "journal-soft"
    assert isinstance(result["issues"], list)
    assert any(issue["code"] == "grayscale-categories" for issue in result["issues"])


def test_subset_is_more_separable_than_full_set():
    full = analyze("journal-soft")
    subset = analyze(subset_palette("journal-soft", [0, 1, 3, 8]))
    order = {"FAIL": 0, "CONDITIONAL_PASS": 1, "PASS": 2, "INSUFFICIENT_EVIDENCE": -1}
    assert order[subset["verdict"]] >= order[full["verdict"]]


def test_register_colormaps_is_idempotent():
    first = register_colormaps()
    second = register_colormaps()
    assert first == second
    assert "gsvi_journal-soft" in matplotlib.colormaps


def test_list_palettes_filters_kind():
    qualitative = list_palettes(kind="qualitative")
    assert qualitative and all(p.kind == "qualitative" for p in qualitative)

"""QA vocabulary and structural inspection."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi.qa import aggregate, inspect_figure, inspect_image, inspect_pdf
from gsvi.qa.report import Check, check, to_markdown


def test_aggregate_vocabulary_and_precedence():
    assert aggregate([])["verdict"] == "INSUFFICIENT_EVIDENCE"
    assert aggregate([check("a", "output", True, "ok")])["verdict"] == "PASS"
    assert aggregate([check("a", "output", True, "ok"),
                      check("b", "visual", False, "soft", warn=True)])["verdict"] == "CONDITIONAL_PASS"
    assert aggregate([check("a", "output", True, "ok"),
                      check("b", "output", False, "hard")])["verdict"] == "FAIL"
    assert aggregate([check("a", "scientific", None, "unknown")])["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_check_rejects_invalid_status_and_category():
    with pytest.raises(ValueError):
        Check("x", "visual", "maybe", "msg")


def test_inspect_image_rgb_fixture_is_not_fail(rgb_image):
    report = aggregate(inspect_image(rgb_image, expected_dpi=300))
    assert report["verdict"] in ("PASS", "CONDITIONAL_PASS")
    ids = {row["id"] for row in report["checks"]}
    assert {"output.dpi_metadata", "visual.blank_band", "visual.tonal_contrast"} <= ids


def test_inspect_image_missing_file_fails(tmp_path):
    report = aggregate(inspect_image(tmp_path / "nope.png"))
    assert report["verdict"] == "FAIL"


def test_blank_image_is_flagged(white_image):
    report = aggregate(inspect_image(white_image, expected_dpi=300))
    statuses = {row["id"]: row["status"] for row in report["checks"]}
    assert statuses["visual.blank_figure"] == "warn"
    assert report["verdict"] == "CONDITIONAL_PASS"


def test_figure_inspection_on_clean_plot():
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.plot([0, 1, 2], [0, 2, 1])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Signal (a.u.)")
    ax.set_title("A clean synthetic series")
    checks = inspect_figure(fig)
    statuses = {c.id: c.status for c in checks}
    assert statuses["visual.min_font_size"] == "pass"
    assert statuses["scientific.axis_labels"] == "pass"
    assert "fail" not in statuses.values()
    plt.close(fig)


def test_figure_inspection_flags_empty_axes():
    fig, ax = plt.subplots()
    ax.set_xticks([])
    ax.set_yticks([])
    checks = inspect_figure(fig)
    empty = next(c for c in checks if c.id == "visual.empty_axes")
    assert empty.status == "warn"
    plt.close(fig)


def test_pdf_inspection_reports_page_and_fonts(sample_pdf):
    report = aggregate(inspect_pdf(sample_pdf))
    assert report["verdict"] in ("PASS", "CONDITIONAL_PASS")
    ids = {row["id"] for row in report["checks"]}
    assert any("page" in i for i in ids)
    assert any("font" in i for i in ids)


def test_markdown_export_contains_verdict():
    report = aggregate([check("a", "output", True, "ok")], {"figure": "demo"})
    text = to_markdown(report, "Demo QA")
    assert "PASS" in text and "`a`" in text and "Demo QA" in text


def test_not_run_is_not_pass():
    report = aggregate([check("a", "scientific", None, "cannot inspect")])
    assert report["verdict"] != "PASS"
    assert report["verdict"] == "INSUFFICIENT_EVIDENCE"

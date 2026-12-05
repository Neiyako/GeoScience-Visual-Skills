"""Visual QA: hierarchy, contrast, CVD, layout and journal fit."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from gsvi.qa import (
    aggregate,
    inspect_figure_visual,
    inspect_image_visual,
    inspect_journal_conformance,
    inspect_visual,
)


def _status(checks, check_id):
    return next(c.status for c in checks if c.id == check_id)


def test_clean_single_panel_has_no_visual_failure():
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.plot([0, 1, 2], [0, 2, 1])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Signal (a.u.)")
    ax.set_title("Clean panel")
    checks = inspect_figure_visual(fig)
    ids = {c.id for c in checks}
    assert {"visual.font_size_variety", "visual.type_hierarchy",
            "visual.panel_spacing", "visual.canvas_ratio",
            "visual.whitespace_balance"} <= ids
    assert "fail" not in {c.status for c in checks}
    assert aggregate(checks)["verdict"] in ("PASS", "CONDITIONAL_PASS")
    plt.close(fig)


def test_many_font_sizes_warn_about_hierarchy():
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.plot([0, 1], [0, 1])
    for index, size in enumerate((6, 7, 8, 9, 10, 11, 12)):
        ax.text(0.1, 0.1 + index * 0.1, f"s{size}", fontsize=size,
                transform=ax.transAxes)
    checks = inspect_figure_visual(fig)
    assert _status(checks, "visual.font_size_variety") == "warn"
    plt.close(fig)


def test_tight_panel_gap_warns():
    fig = plt.figure(figsize=(4, 4))
    fig.add_axes([0.10, 0.55, 0.35, 0.35])
    fig.add_axes([0.452, 0.55, 0.35, 0.35])
    fig.add_axes([0.10, 0.10, 0.35, 0.35])
    fig.add_axes([0.452, 0.10, 0.35, 0.35])
    checks = inspect_figure_visual(fig)
    assert _status(checks, "visual.panel_spacing") == "warn"
    plt.close(fig)


def test_image_low_contrast_fails():
    array = np.zeros((300, 400, 3), dtype=np.uint8)
    array[:150] = (221, 221, 221)
    array[150:] = (215, 215, 215)
    path = _write(array, "lowcontrast.png")
    checks = inspect_image_visual(path)
    assert _status(checks, "visual.text_contrast") == "fail"
    assert _status(checks, "visual.grayscale_separation") == "warn"


def test_image_cvd_check_records_measurement():
    array = np.zeros((300, 400, 3), dtype=np.uint8)
    array[:100] = (213, 94, 94)
    array[100:200] = (94, 158, 94)
    array[200:] = (255, 255, 255)
    path = _write(array, "redgreen.png")
    checks = inspect_image_visual(path)
    cvd = next(c for c in checks if c.id == "visual.cvd_separation")
    assert cvd.status in ("pass", "warn")
    assert "min_delta_e76_deuteranopia" in cvd.evidence


def test_journal_conformance_width_and_format():
    wrong = inspect_journal_conformance(
        journal="nature", width_mm=160, dpi=300, formats=("png",))
    assert _status(wrong, "visual.journal_width") == "warn"
    assert _status(wrong, "visual.journal_format") == "warn"

    good = inspect_journal_conformance(
        journal="nature", width_mm=183, dpi=600, formats=("pdf",))
    assert _status(good, "visual.journal_width") == "pass"
    assert _status(good, "visual.journal_dpi") == "pass"
    assert _status(good, "visual.journal_format") == "pass"

    unknown = inspect_journal_conformance(journal="unknown-venue", width_mm=183)
    assert _status(unknown, "visual.journal_conformance") == "not_run"


def test_inspect_visual_combines_sources():
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    ax.plot([0, 1], [0, 1])
    array = np.full((300, 400, 3), 255, dtype=np.uint8)
    path = _write(array, "blank.png")
    checks = inspect_visual(fig=fig, image=path, journal="nature", formats=("png",))
    ids = {c.id for c in checks}
    assert {"visual.panel_spacing", "visual.canvas_ratio",
            "visual.journal_width", "visual.journal_format"} <= ids
    plt.close(fig)


def _write(array, name):
    import tempfile
    from pathlib import Path

    path = Path(tempfile.mkdtemp()) / name
    Image.fromarray(array).save(path, dpi=(300, 300))
    return path

"""Export helpers: sidecars, formats and metadata."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest

from gsvi.render import (
    _ink_margin,
    _text_size_checks,
    save_animation,
    save_figure,
    save_image,
)


def _figure():
    fig, ax = plt.subplots(figsize=(3.2, 2.2))
    ax.plot([0, 1, 2], [0, 2, 1])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Signal (a.u.)")
    ax.set_title("Export fixture")
    return fig


def test_save_figure_writes_png_pdf_svg_and_sidecars(tmp_path):
    result = save_figure(
        _figure(), tmp_path / "fig", preset="nature",
        formats=("png", "pdf", "svg"),
        meta={"title": "Export fixture", "script": __file__},
    )
    assert result["qa"]["verdict"] in ("PASS", "CONDITIONAL_PASS")
    for suffix in ("png", "pdf", "svg", "meta.json", "qa.json"):
        assert (tmp_path / f"fig.{suffix}").exists(), suffix
    sidecar = json.loads((tmp_path / "fig.meta.json").read_text())
    assert sidecar["preset"] == "nature"
    assert sidecar["qa"].endswith("fig.qa.json")


def test_strict_mode_rejects_failed_qa(tmp_path):
    fig, ax = plt.subplots(figsize=(1.0, 0.7))
    ax.plot([0, 1], [0, 1])
    ax.text(2.0, 2.0, "outside", fontsize=2)
    with pytest.raises(RuntimeError):
        save_figure(fig, tmp_path / "bad", formats=("png",), strict=True)
    plt.close(fig)


def test_save_image_accepts_array(tmp_path):
    array = np.linspace(0, 255, 600 * 900 * 3, dtype=np.uint8).reshape(600, 900, 3)
    result = save_image(array, tmp_path / "array.png", dpi=300,
                        meta={"title": "array"})
    assert result["qa"]["verdict"] in ("PASS", "CONDITIONAL_PASS")
    assert (tmp_path / "array.meta.json").exists()


def test_save_animation_gif(tmp_path):
    from matplotlib.animation import FuncAnimation

    fig, ax = plt.subplots(figsize=(3.0, 2.0))
    x = np.linspace(0, 2 * np.pi, 80)
    line, = ax.plot(x, np.sin(x))
    ax.set_xlabel("x (rad)")
    ax.set_ylabel("sin(x)")

    def update(frame):
        line.set_ydata(np.sin(x + frame / 4))
        return (line,)

    anim = FuncAnimation(fig, update, frames=8, interval=100)
    result = save_animation(anim, tmp_path / "wave.gif", fps=8, dpi=100)
    assert (tmp_path / "wave.gif").exists()
    assert result["qa"]["verdict"] in ("PASS", "CONDITIONAL_PASS")
    plt.close(fig)


def test_text_size_checks_fail_hard_and_warn_soft():
    checks = _text_size_checks(
        {"title": 30, "footnote": 14, "legend levels": [22, 20]},
        dpi=300, min_text_pt=6.0,
    )
    by_id = {c.id: c for c in checks}
    hard = by_id["visual.min_font_size"]
    assert hard.status == "fail"
    assert "footnote" in hard.message and "3.36 pt" in hard.message
    soft = by_id["visual.small_font_warning"]
    assert soft.status == "warn"
    assert "legend levels" in soft.message and "4.80 pt" in soft.message


def test_text_size_checks_pass_at_26px_300dpi():
    checks = _text_size_checks({"title": 28, "body": 26}, dpi=300)
    assert [c.status for c in checks] == ["pass", "pass"]
    assert checks[0].evidence["sizes_pt"] == {"title": 6.72, "body": 6.24}


def _ink_canvas(margin: int, block: int = 200, size: int = 800):
    array = np.full((size, size, 3), 255, dtype=np.uint8)
    array[margin:margin + block, margin:margin + block] = 0
    return array


def test_ink_margin_passes_with_wide_margins():
    result = _ink_margin(_ink_canvas(margin=300), dpi=300)
    assert result.id == "visual.ink_margin"
    assert result.status == "pass"
    assert "minimum ink margin" in result.message


def test_ink_margin_warns_when_close_to_edge():
    # 10 px at 300 dpi = 0.85 mm: above the 0.5 mm hard limit, below 1.5 mm.
    result = _ink_margin(_ink_canvas(margin=10), dpi=300)
    assert result.status == "warn"
    assert result.evidence["min_mm"] == 0.85


def test_ink_margin_fails_when_content_touches_edge():
    result = _ink_margin(_ink_canvas(margin=0), dpi=300)
    assert result.status == "fail"
    assert result.evidence["min_mm"] == 0.0


def test_save_figure_writes_split_scientific_and_visual_reports(tmp_path):
    from gsvi.qa import check

    result = save_figure(
        _figure(), tmp_path / "split", preset="nature",
        formats=("png",), meta={"title": "Split QA"},
        scientific_checks=[check("scientific.fixture", "scientific", True, "ok")],
        scientific_context={"data": {"source": "fixture"}},
    )
    for suffix in ("qa.json", "scientific-qa.json", "visual-qa.json"):
        assert (tmp_path / f"split.{suffix}").exists(), suffix
    assert result["scientific_qa"]["verdict"] == "PASS"
    assert result["visual_qa"]["verdict"] in ("PASS", "CONDITIONAL_PASS")
    assert result["qa"]["verdict"] in ("PASS", "CONDITIONAL_PASS")
    sidecar = json.loads((tmp_path / "split.meta.json").read_text())
    assert sidecar["scientific_qa"].endswith("split.scientific-qa.json")
    assert sidecar["visual_qa"].endswith("split.visual-qa.json")
    assert sidecar["environment"]["python"]
    assert "matplotlib" in sidecar["environment"]["dependencies"]


def test_save_figure_without_scientific_checks_does_not_claim_science(tmp_path):
    result = save_figure(_figure(), tmp_path / "plain", formats=("png",))
    assert result["scientific_qa"] is None
    assert not (tmp_path / "plain.scientific-qa.json").exists()
    assert (tmp_path / "plain.visual-qa.json").exists()

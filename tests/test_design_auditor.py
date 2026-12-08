"""Design Compliance Auditor: live figure, artifacts and cross-figure checks."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi.design import (
    DesignPolicy,
    DesignSession,
    audit_artifact,
    audit_artifacts,
    audit_batch,
    audit_figure,
    design_report,
    load_tokens,
)
from gsvi.fonts import font_available
from gsvi.palettes import to_cmap

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


def _base(session):
    fig, ax = session.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], color=session.tokens.categorical_colors[0])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Value (a.u.)")
    ax.set_title("Auditor fixture")
    return fig, ax


def _ids(checks):
    return {c.id for c in checks}


def test_compliant_live_figure_passes():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        report = design_report(checks)
        assert report["verdict"] == "PASS"
        assert not [c for c in checks if c.status == "fail"]
        plt.close(fig)


def test_unauthorized_font_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.text(0.2, 0.8, "agent font", fontfamily="Impact")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        ids = {c.id for c in checks if c.status == "fail"}
        assert "design.font_family_declared" in ids
        assert "design.font_family_known" in ids
        assert "design.font_actual_file" in ids
        plt.close(fig)


def test_declared_fallback_font_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.text(0.2, 0.7, "fallback", fontfamily=["DejaVu Sans"])
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        ids = {c.id for c in checks if c.status == "fail"}
        assert "design.font_family_declared" in ids
        assert "design.font_actual_file" in ids
        plt.close(fig)


def test_default_matplotlib_colour_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.lines[0].set_color("#1f77b4")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        ids = {c.id for c in checks if c.status == "fail"}
        assert "design.colors_approved" in ids
        plt.close(fig)


def test_wrong_background_and_size_are_detected():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        fig.patch.set_facecolor("#eeeeee")
        ax.xaxis.label.set_fontsize(20)
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        ids = {c.id for c in checks if c.status == "fail"}
        assert "design.background" in ids
        assert "design.font_role_sizes" in ids
        plt.close(fig)


def test_unapproved_colormap_and_qualitative_interpolation_are_detected():
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.imshow([[0, 1], [1, 0]], cmap=to_cmap("okabe-ito", listed=False),
                  extent=[0, 1, 0, 1])
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        ids = {c.id for c in checks if c.status == "fail"}
        assert "design.gradient_approved" in ids
        assert "design.gradient_interpolation" in ids
        plt.close(fig)


def test_required_gradient_omission_is_detected():
    with DesignSession("nature", require_gradient=True) as session:
        fig, ax = _base(session)
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.gradient_required" in failed
        plt.close(fig)


def test_compliant_artifacts_pass_across_png_pdf_svg(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        result = session.save(fig, tmp_path / "good", formats=("png", "pdf", "svg"))
        checks = audit_artifacts(result["files"], session.tokens,
                                 policy=session.policy, live_font_audited=True)
        assert not [c for c in checks if c.status == "fail"]
        assert design_report(checks)["verdict"] == "PASS"
        plt.close(fig)


def test_png_default_palette_is_detected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.lines[0].set_color("#1f77b4")
        path = tmp_path / "default.png"
        fig.savefig(path, format="png", dpi=300)
        checks = audit_artifact(path, session.tokens, live_font_audited=True)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.png_default_palette" in failed
        plt.close(fig)


def test_png_arbitrary_unapproved_colour_is_detected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.lines[0].set_linewidth(6)
        ax.lines[0].set_color("#123456")
        path = tmp_path / "arbitrary.png"
        fig.savefig(path, format="png", dpi=300)
        checks = audit_artifact(path, session.tokens, live_font_audited=True,
                                policy=session.policy)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.png_palette" in failed
        plt.close(fig)


def test_pdf_colours_and_required_gradient_are_inspected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.lines[0].set_color("#123456")
        ax.imshow([[0, 1], [1, 0]], cmap="viridis", extent=[0, 1, 0, 1])
        path = tmp_path / "bad.pdf"
        fig.savefig(path, format="pdf")
        checks = audit_artifact(path, session.tokens, live_font_audited=True,
                                policy=session.policy)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.pdf_colors" in failed
        plt.close(fig)
    with DesignSession("nature", require_gradient=True) as session:
        fig, ax = _base(session)
        path = tmp_path / "no-gradient.pdf"
        fig.savefig(path, format="pdf")
        checks = audit_artifact(path, session.tokens, live_font_audited=True,
                                policy=session.policy)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.pdf_gradients" in failed
        plt.close(fig)


def test_png_wrong_background_is_detected(tmp_path):
    with DesignSession("comic") as session:
        fig, ax = _base(session)
        fig.patch.set_facecolor("#ffffff")
        path = tmp_path / "white.png"
        fig.savefig(path, format="png", dpi=200, facecolor="#ffffff")
        checks = audit_artifact(path, session.tokens, live_font_audited=True)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.png_background" in failed
        plt.close(fig)


def test_svg_unauthorized_text_colour_is_detected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.lines[0].set_color("#1f77b4")
        path = tmp_path / "bad.svg"
        fig.savefig(path, format="svg")
        checks = audit_artifact(path, session.tokens, live_font_audited=True)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.svg_colors" in failed
        plt.close(fig)


def test_pdf_fallback_font_is_detected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _base(session)
        ax.set_title("fallback title", fontfamily="Impact")
        path = tmp_path / "fallback.pdf"
        fig.savefig(path, format="pdf")
        checks = audit_artifact(path, session.tokens, live_font_audited=True)
        failed = {c.id for c in checks if c.status == "fail"}
        assert "design.pdf_fonts" in failed
        plt.close(fig)


def test_batch_same_preset_passes_and_mixed_preset_fails(tmp_path):
    def make(preset, stem):
        with DesignSession(preset) as session:
            fig, ax = _base(session)
            session.save(fig, tmp_path / stem, formats=("png", "pdf", "svg"))
            plt.close(fig)

    make("nature", "a")
    make("nature", "b")
    make("comic", "c")
    same = audit_batch([tmp_path / "a.png", tmp_path / "b.png"])
    assert design_report(same)["verdict"] == "PASS"
    mixed = audit_batch([tmp_path / "a.png", tmp_path / "c.png"])
    failed = {c.id for c in mixed if c.status == "fail"}
    assert {"design.batch_preset", "design.batch_fonts",
            "design.batch_palettes", "design.batch_typography",
            "design.batch_background", "design.batch_fingerprint"} <= failed


def test_batch_without_design_evidence_is_not_run(tmp_path):
    sidecar = {
        "preset": "nature",
        "palettes": {"categorical": "okabe-ito"},
        "figure": "legacy",
    }
    path = tmp_path / "legacy.meta.json"
    path.write_text(json.dumps(sidecar), encoding="utf-8")
    checks = audit_batch([path])
    by_id = {c.id: c for c in checks}
    assert by_id["design.batch_evidence"].status == "fail"
    assert by_id["design.batch_size"].status == "not_run"

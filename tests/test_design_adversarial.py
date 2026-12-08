"""Adversarial tests for lazy or non-compliant agent rendering.

Each test violates one Constitution rule on purpose and asserts that the
auditor or the enforcement gate catches it. A test that only checks source
text would not satisfy this suite; the fixtures render real figures.
"""
from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi.design import (
    DesignComplianceError,
    DesignConfigError,
    DesignFontError,
    DesignPolicy,
    DesignSession,
    audit_batch,
    audit_figure,
    audit_artifact,
    design_report,
    enforce_design,
    load_tokens,
)
from gsvi.design import auditor as auditor_module
from gsvi.fonts import find_font_file, font_available
from gsvi.palettes import to_cmap
from gsvi.qa.report import Check

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


def _figure(session, title="adversarial"):
    fig, ax = session.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], color=session.tokens.categorical_colors[0])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Value (a.u.)")
    ax.set_title(title)
    return fig, ax


def _failed(checks):
    return {c.id for c in checks if c.status == "fail"}


def test_unauthorized_font_is_detected_and_rejected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.text(0.2, 0.8, "agent font", fontfamily="Impact")
        assert "design.font_actual_file" in _failed(
            audit_figure(fig, session.tokens, policy=session.policy))
        plt.close(fig)
    # With correction disabled, STRICT must refuse to deliver anything.
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature", auto_correct=False) as session:
            fig, ax = _figure(session)
            ax.text(0.2, 0.8, "agent font", fontfamily="Impact")
            session.save(fig, tmp_path / "font")
            plt.close(fig)
    assert list(tmp_path.iterdir()) == []
    # With the default safe correction, the face is restored and recorded.
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.text(0.2, 0.8, "agent font", fontfamily="Impact")
        result = session.save(fig, tmp_path / "font-fixed", formats=("png", "svg"))
        assert any("family" in fix for fix in result["design_fixes"])
        assert result["design_qa"]["verdict"] == "PASS"
        plt.close(fig)


def test_default_palette_replacement_is_detected_and_rejected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.lines[0].set_color("#1f77b4")
        assert "design.colors_approved" in _failed(
            audit_figure(fig, session.tokens, policy=session.policy))
        path = tmp_path / "probe.png"
        fig.savefig(path, format="png", dpi=300)
        assert "design.png_default_palette" in _failed(
            audit_artifact(path, session.tokens, live_font_audited=True))
        plt.close(fig)
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature") as session:
            fig, ax = _figure(session)
            ax.lines[0].set_color("#1f77b4")
            session.save(fig, tmp_path / "bad")
            plt.close(fig)
    assert not (tmp_path / "bad.png").exists()


def test_omitted_required_gradient_is_detected(tmp_path):
    with DesignSession("nature", require_gradient=True) as session:
        fig, ax = _figure(session)
        assert "design.gradient_required" in _failed(
            audit_figure(fig, session.tokens, policy=session.policy))
        plt.close(fig)
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature", require_gradient=True) as session:
            fig, ax = _figure(session)
            session.save(fig, tmp_path / "nograd")
            plt.close(fig)


def test_mixed_incompatible_palettes_are_detected(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.imshow([[0, 1], [1, 0]], cmap="viridis", extent=[0, 1, 0, 1])
        ax.lines[0].set_color("#EC685D")  # journal-soft, not nature
        failed = _failed(audit_figure(fig, session.tokens, policy=session.policy))
        assert "design.gradient_approved" in failed
        assert "design.colors_approved" in failed
        plt.close(fig)
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature") as session:
            fig, ax = _figure(session)
            ax.imshow([[0, 1], [1, 0]], cmap="viridis", extent=[0, 1, 0, 1])
            session.save(fig, tmp_path / "mixed")
            plt.close(fig)


def test_theme_initialization_bypass_is_detected(tmp_path):
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_title("plain")
    checks = audit_figure(fig, load_tokens("nature"), require_theme=True)
    assert "design.theme_initialized" in _failed(checks)
    plt.close(fig)
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature") as session:
            fig, ax = plt.subplots()
            ax.plot([0, 1], [0, 1])
            session.save(fig, tmp_path / "bypass")
            plt.close(fig)
    assert list(tmp_path.iterdir()) == []


def test_declared_approved_font_rendering_fallback_is_detected(monkeypatch):
    # 1) A missing fixed face must abort before rendering, not fall back silently.
    import gsvi.design.tokens as tokens_module

    monkeypatch.setattr(
        tokens_module, "resolve_chain",
        lambda chain: ("DejaVu Sans", ["Comic Sans MS"])
        if "Comic Sans MS" in chain else ("Xiaolai", []),
    )
    with pytest.raises(DesignFontError):
        tokens_module.load_tokens("nature", level="strict")

    # 2) Declared Comic Sans MS but the actual resolved file is DejaVu Sans.
    monkeypatch.undo()
    dejavu = str(find_font_file("DejaVu Sans"))
    monkeypatch.setattr(auditor_module, "_font_file", lambda text: dejavu)
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.set_xlabel("declared primary, rendered fallback")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.font_actual_file" in _failed(checks)
        plt.close(fig)


def test_inconsistent_themes_across_figures_are_detected(tmp_path):
    def make(preset, stem):
        with DesignSession(preset) as session:
            fig, ax = _figure(session, stem)
            session.save(fig, tmp_path / stem, formats=("png", "svg"))
            plt.close(fig)

    make("nature", "one")
    make("comic", "two")
    checks = audit_batch([tmp_path / "one.png", tmp_path / "two.png"])
    report = design_report(checks)
    assert report["verdict"] == "FAIL"
    result = enforce_design(checks, DesignPolicy(level="strict"))
    assert result.accepted is False


def test_hardcoded_annotation_colour_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.text(0.2, 0.6, "red", color="#ff0000")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.colors_approved" in _failed(checks)
        plt.close(fig)


def test_background_substitution_is_detected():
    with DesignSession("comic") as session:
        fig, ax = _figure(session)
        fig.patch.set_facecolor("#ffffff")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.background" in _failed(checks)
        plt.close(fig)


def test_type_below_the_floor_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.text(0.2, 0.5, "tiny", fontsize=3,
                fontfamily=list(session.tokens.fonts.rc_family))
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.font_sizes" in _failed(checks)
        plt.close(fig)


def test_panel_letter_with_wrong_style_is_detected():
    with DesignSession("nature") as session:
        fig, axes = session.subplots(1, 2)
        for index, ax in enumerate(axes):
            ax.plot([0, 1], [0, 1], color=session.tokens.categorical_colors[index])
            ax.set_xlabel("x")
            ax.set_ylabel("y")
        session.panel_labels(fig, axes)
        axes[0].texts[-1].set_fontsize(6)
        axes[1].texts[-1].set_fontweight("normal")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.panel_labels" in _failed(checks)
        plt.close(fig)


def test_qualitative_palette_interpolation_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        ax.imshow([[0, 1], [1, 0]], cmap=to_cmap("okabe-ito", listed=False),
                  extent=[0, 1, 0, 1])
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.gradient_interpolation" in _failed(checks)
        plt.close(fig)


def test_invented_preset_or_palette_override_is_rejected():
    with pytest.raises(DesignConfigError):
        load_tokens("atlas", level="strict")  # exists locally, not shipped
    with pytest.raises(Exception):
        load_tokens("my-cool-agent-preset", level="strict")
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="strict",
                    palette_overrides={"categorical": "gsvi-earth"},
                    override_reason="agent preference")
    with pytest.raises(DesignConfigError):
        load_tokens("nature", level="standard",
                    palette_overrides={"categorical": "gsvi-earth"})


def test_rc_theme_swap_after_initialization_is_detected():
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        matplotlib.rcParams["font.family"] = ["Arial"]
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        assert "design.rc_matches_tokens" in _failed(checks)
        plt.close(fig)

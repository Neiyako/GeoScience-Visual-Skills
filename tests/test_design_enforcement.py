"""Enforcement levels, safe auto-correction and the STRICT delivery gate."""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi.design import (
    DesignComplianceError,
    DesignException,
    DesignPolicy,
    DesignSession,
    audit_figure,
    auto_correct_figure,
    enforce_design,
    quarantine_outputs,
)
from gsvi.fonts import font_available
from gsvi.qa.report import Check

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


def _fail(check_id="design.colors_approved"):
    return Check(check_id, "design", "fail", "synthetic violation")


def test_strict_refuses_exceptions():
    with pytest.raises(ValueError):
        DesignPolicy(level="strict",
                     exceptions=[DesignException("design.*", "reason", "user")])


def test_enforcement_rejects_without_exception():
    result = enforce_design([_fail()], DesignPolicy(level="strict"))
    assert result.accepted is False
    assert result.rejected[0]["id"] == "design.colors_approved"


def test_standard_exception_accepts_and_records():
    policy = DesignPolicy(
        level="standard",
        exceptions=[DesignException("design.colors_approved",
                                    "User approved this comparison colour.",
                                    "qiu-yuyi")],
    )
    result = enforce_design([_fail()], policy)
    assert result.accepted is True
    assert result.applied_exceptions[0]["approved_by"] == "qiu-yuyi"


def test_wildcard_exception_matches_family():
    policy = DesignPolicy(
        level="standard",
        exceptions=[DesignException("design.font.*", "User-supplied face.", "qiu-yuyi")],
    )
    result = enforce_design([_fail("design.font_actual_file")], policy)
    assert result.accepted is True


def test_auto_correction_fixes_safe_deviations():
    with DesignSession("nature") as session:
        fig, ax = session.subplots()
        ax.plot([0, 1], [0, 1], color=session.tokens.categorical_colors[0])
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_title("auto-correct")
        fig.patch.set_facecolor("#dddddd")
        ax.xaxis.label.set_fontsize(20)
        ax.spines["top"].set_visible(True)
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        fixes, unfixable = auto_correct_figure(fig, session.tokens, checks)
        assert fixes
        rechecks = audit_figure(fig, session.tokens, policy=session.policy)
        failed = {c.id for c in rechecks if c.status == "fail"}
        assert "design.background" not in failed
        assert "design.font_role_sizes" not in failed
        assert "design.axes_frame" not in failed
        plt.close(fig)


def test_auto_correction_never_changes_data_colours():
    with DesignSession("nature") as session:
        fig, ax = session.subplots()
        ax.plot([0, 1], [0, 1], color="#1f77b4")
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_title("bad colour")
        checks = audit_figure(fig, session.tokens, policy=session.policy)
        fixes, unfixable = auto_correct_figure(fig, session.tokens, checks)
        assert "design.colors_approved" in unfixable
        assert ax.lines[0].get_color() == "#1f77b4"
        plt.close(fig)


def test_quarantine_moves_every_output(tmp_path):
    stem = tmp_path / "fig"
    png = tmp_path / "fig.png"
    png.write_bytes(b"png")
    (tmp_path / "fig.meta.json").write_text("{}", encoding="utf-8")
    (tmp_path / "fig.qa.json").write_text("{}", encoding="utf-8")
    rejected = quarantine_outputs(stem, [png])
    assert not png.exists()
    assert (tmp_path / "fig.meta.json").exists() is False
    assert (rejected / "fig.png").exists()
    assert (rejected / "fig.meta.json").exists()


def test_strict_delivery_rejects_and_leaves_no_files(tmp_path):
    with pytest.raises(DesignComplianceError):
        with DesignSession("nature") as session:
            fig, ax = session.subplots()
            ax.plot([0, 1], [0, 1], color="#1f77b4")
            ax.set_xlabel("x")
            ax.set_ylabel("y")
            ax.set_title("bad")
            session.save(fig, tmp_path / "bad")
    assert list(tmp_path.iterdir()) == []


def test_standard_delivery_accepts_with_documented_exception(tmp_path):
    policy_exception = DesignException(
        "design.*",
        "User explicitly requested the default-blue comparison colour.",
        "qiu-yuyi",
    )
    with DesignSession("nature", level="standard",
                       exceptions=[policy_exception]) as session:
        fig, ax = session.subplots()
        ax.plot([0, 1], [0, 1], color="#1f77b4")
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_title("standard")
        result = session.save(fig, tmp_path / "std", formats=("png", "svg"))
        assert result["design_enforcement"]["accepted"] is True
        assert (tmp_path / "std.design-qa.json").exists()
        sidecar = json.loads((tmp_path / "std.meta.json").read_text())
        assert sidecar["design"]["enforcement"]["accepted"] is True
        assert sidecar["design"]["enforcement"]["applied_exceptions"]
        plt.close(fig)

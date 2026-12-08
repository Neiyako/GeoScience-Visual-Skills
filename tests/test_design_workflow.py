"""The mandatory DesignSession workflow and its delivery evidence."""
from __future__ import annotations

import copy
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest
import yaml

from gsvi.design import (
    DesignComplianceError,
    DesignSession,
    load_tokens,
)
from gsvi.fonts import font_available
from gsvi.presets import load_preset

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


def _figure(session, title="session"):
    fig, ax = session.subplots()
    ax.plot([0, 1, 2], [0, 1, 4], color=session.tokens.categorical_colors[0])
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Value (a.u.)")
    ax.set_title(title)
    return fig, ax


def test_session_defaults_to_strict():
    with DesignSession("nature") as session:
        assert session.policy.level.value == "strict"
        assert session.tokens.level.value == "strict"


def test_session_writes_design_report_and_sidecar(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        result = session.save(fig, tmp_path / "fig", formats=("png", "pdf", "svg"))
        assert result["design_qa"]["verdict"] == "PASS"
        assert result["design_enforcement"]["accepted"] is True
        assert (tmp_path / "fig.design-qa.json").exists()
        sidecar = json.loads((tmp_path / "fig.meta.json").read_text())
        assert sidecar["design"]["verdict"] == "PASS"
        assert sidecar["design"]["fingerprint"] == session.tokens.fingerprint
        assert sidecar["design_qa"].endswith("fig.design-qa.json")
        plt.close(fig)


def test_session_rejects_an_unbound_figure(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        with pytest.raises(DesignComplianceError):
            session.save(fig, tmp_path / "unbound")
        plt.close(fig)


def test_session_auto_corrects_and_saves(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session)
        fig.patch.set_facecolor("#dddddd")
        ax.xaxis.label.set_fontsize(20)
        ax.spines["top"].set_visible(True)
        result = session.save(fig, tmp_path / "fixed", formats=("png", "svg"))
        assert result["design_fixes"]
        assert result["design_qa"]["verdict"] == "PASS"
        plt.close(fig)


def test_session_custom_tokens(tmp_path):
    raw = copy.deepcopy(load_preset("nature").raw)
    raw["id"] = "custom-session"
    raw["name"] = "Custom Session"
    raw["font"]["latin"] = ["Times New Roman", "DejaVu Serif"]
    raw["font"]["cjk"] = ["PingFang SC", "Xiaolai"]
    path = tmp_path / "custom.yaml"
    path.write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
    with DesignSession(path, level="custom") as session:
        fig, ax = _figure(session, "custom")
        result = session.save(fig, tmp_path / "custom", formats=("png", "svg"))
        assert result["design_qa"]["verdict"] == "PASS"
        assert session.tokens.custom is True
        plt.close(fig)


def test_session_figure_size_is_a_token_override(tmp_path):
    with DesignSession("nature", width_mm=183, height_mm=150) as session:
        assert session.tokens.figure["width_mm"] == 183
        fig, ax = _figure(session, "wide")
        result = session.save(fig, tmp_path / "wide", formats=("png", "pdf"))
        assert result["design_qa"]["verdict"] == "PASS"
        sidecar = json.loads((tmp_path / "wide.meta.json").read_text())
        assert sidecar["design"]["figure_mm"]["width"] == 183
        plt.close(fig)


def test_session_run_qa_false_still_writes_design_evidence(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session, "no-qa")
        result = session.save(fig, tmp_path / "noqa", formats=("png", "svg"),
                              run_qa=False)
        assert result["design_qa"] is not None
        assert (tmp_path / "noqa.design-qa.json").exists()
        sidecar = json.loads((tmp_path / "noqa.meta.json").read_text())
        assert sidecar["design"]["verdict"] == "PASS"
        plt.close(fig)


def test_session_audit_paths_and_batch(tmp_path):
    with DesignSession("nature") as session:
        fig, ax = _figure(session, "audit-path")
        result = session.save(fig, tmp_path / "a", formats=("png", "svg", "pdf"))
        report = session.audit_paths(result["files"])
        assert report["verdict"] == "PASS"
        assert report["enforcement"]["accepted"] is True
        plt.close(fig)
    with DesignSession("nature") as session:
        fig, ax = _figure(session, "audit-batch")
        session.save(fig, tmp_path / "b", formats=("png", "svg", "pdf"))
        plt.close(fig)
    with DesignSession("nature") as session:
        batch = session.audit_batch([tmp_path / "a.png", tmp_path / "b.png"])
        assert batch["verdict"] == "PASS"


def test_session_panel_labels_follow_tokens(tmp_path):
    with DesignSession("nature") as session:
        fig, axes = session.subplots(1, 2)
        for index, ax in enumerate(axes):
            ax.plot([0, 1], [0, 1], color=session.tokens.categorical_colors[index])
            ax.set_xlabel("x")
            ax.set_ylabel("y")
        session.panel_labels(fig, axes)
        result = session.save(fig, tmp_path / "panels", formats=("png", "svg"))
        assert result["design_qa"]["verdict"] == "PASS"
        plt.close(fig)

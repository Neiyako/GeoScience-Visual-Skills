"""CLI contracts for the mandatory design gate."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi import cli
from gsvi.design import DesignSession
from gsvi.fonts import font_available

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


def test_design_constitution_emits_json(capsys):
    code = cli.main(["design", "constitution", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["schema"] == "gsvi-design-constitution/1"
    assert data["default_enforcement"] == "strict"
    assert data["fixed_fonts"] == {"latin": "Comic Sans MS", "cjk": "Xiaolai"}


def test_design_verify_presets_passes(capsys):
    code = cli.main(["design", "verify-presets", "--json"])
    assert code == 0
    data = json.loads(capsys.readouterr().out)
    assert data["verdict"] == "PASS"


def test_design_tokens_and_theme(capsys):
    code = cli.main(["design", "tokens", "--preset", "nature"])
    assert code == 0
    tokens = json.loads(capsys.readouterr().out)
    assert tokens["fingerprint"]
    assert tokens["fonts"]["resolved_latin"]["resolved"] == "Comic Sans MS"

    code = cli.main(["design", "theme", "--preset", "nature", "--adapter", "threejs"])
    assert code == 0
    javascript = capsys.readouterr().out
    assert "GSVI_THEME" in javascript


def test_design_audit_passes_compliant_artifacts(tmp_path, capsys):
    with DesignSession("nature") as session:
        fig, ax = session.subplots()
        ax.plot([0, 1, 2], [0, 1, 4],
                color=session.tokens.categorical_colors[0])
        ax.set_xlabel("Time (s)")
        ax.set_ylabel("Value (a.u.)")
        ax.set_title("CLI audit")
        saved = session.save(fig, tmp_path / "good",
                             formats=("png", "pdf", "svg"))
        plt.close(fig)
    code = cli.main(["design", "audit", *saved["files"], "--preset", "nature",
                     "--json"])
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["verdict"] == "PASS"
    assert report["enforcement"]["accepted"] is True


def test_design_audit_rejects_default_palette(tmp_path, capsys):
    with DesignSession("nature") as session:
        fig, ax = session.subplots()
        ax.plot([0, 1], [0, 1], color="#1f77b4")
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        path = tmp_path / "bad.png"
        fig.savefig(path, format="png", dpi=300)
        plt.close(fig)
    code = cli.main(["design", "audit", str(path), "--preset", "nature",
                     "--json"])
    assert code == 1
    report = json.loads(capsys.readouterr().out)
    assert report["verdict"] == "FAIL"
    assert any(
        row["id"] == "design.png_default_palette"
        for row in report["checks"] if row["status"] == "fail"
    )

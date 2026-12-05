"""Starter templates ship runnable scripts and passing QA sidecars."""
from __future__ import annotations

import json
import py_compile

import pytest

TEMPLATES = ["statistical", "geographic", "terrain", "2.5d", "3d"]
BAD_VERDICTS = {"FAIL", "INSUFFICIENT_EVIDENCE", "NOT_RUN"}


def test_five_templates_exist(root):
    scripts = sorted((root / "templates").glob("*/start.py"))
    assert len(scripts) == 5
    assert {path.parent.name for path in scripts} == set(TEMPLATES)


@pytest.mark.parametrize("name", TEMPLATES)
def test_template_script_contract(root, name):
    path = root / "templates" / name / "start.py"
    assert path.exists()
    py_compile.compile(str(path), doraise=True)
    text = path.read_text(encoding="utf-8")
    assert text.lstrip().startswith('"""'), f"{name}/start.py lacks a module docstring"
    assert "save_figure" in text or "save_pyvista" in text


@pytest.mark.parametrize("name", TEMPLATES)
def test_template_output_has_passing_qa(root, name):
    output = root / "templates" / name / "output"
    assert output.is_dir(), f"{name} has no output directory"
    reports = sorted(output.glob("*.qa.json"))
    assert reports, f"{name} has no QA sidecar in {output}"
    for report in reports:
        data = json.loads(report.read_text(encoding="utf-8"))
        verdict = data.get("verdict")
        assert verdict not in BAD_VERDICTS, f"{report}: {verdict}"
        assert verdict in {"PASS", "CONDITIONAL_PASS"}, f"{report}: {verdict}"

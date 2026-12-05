"""Skill package contracts: frontmatter, naming, references and separation."""
from __future__ import annotations

import re

import pytest
import yaml

EXPECTED = {
    "visual-director",
    "color-intelligence",
    "typography",
    "statistical-charts",
    "scientific-cartography",
    "terrain-relief",
    "multidimensional-visualization",
    "scientific-layout",
    "rendering-qa",
}


def _frontmatter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    assert match, f"{path} has no YAML frontmatter"
    return yaml.safe_load(match.group(1)), text


def test_all_nine_skills_exist(root):
    found = {p.parent.name for p in (root / "skills").glob("*/SKILL.md")}
    assert found == EXPECTED


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_frontmatter_name_matches_directory(root, name):
    meta, _ = _frontmatter(root / "skills" / name / "SKILL.md")
    assert meta["name"] == name
    assert isinstance(meta["description"], str)
    assert 40 <= len(meta["description"]) <= 1024
    assert " " in meta["description"]


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_skill_body_is_substantive(root, name):
    _, text = _frontmatter(root / "skills" / name / "SKILL.md")
    assert len(text.splitlines()) >= 60
    assert "TODO" not in text


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_references_are_one_level_deep(root, name):
    refs = root / "skills" / name / "references"
    if not refs.exists():
        return
    nested = [p for p in refs.rglob("*") if p.is_dir()]
    assert not nested, f"nested reference directories in {name}: {nested}"
    assert any(p.is_file() for p in refs.iterdir())


def test_statistical_charts_is_discipline_neutral(root):
    meta, text = _frontmatter(root / "skills" / "statistical-charts" / "SKILL.md")
    lowered = text.lower()
    for term in ("cross-disciplinary", "cartograph", "synthetic", "domain-neutral"):
        assert term in lowered, term
    assert "biology" in lowered and "engineering" in lowered
    assert "domain-neutral" in lowered


def test_cartography_is_separate_from_statistical_charts(root):
    _, carto = _frontmatter(root / "skills" / "scientific-cartography" / "SKILL.md")
    lowered = carto.lower()
    assert "projection" in lowered and "crs" in lowered
    assert "scale bar" in lowered or "scalebar" in lowered
    assert "statistical chart" in lowered or "statistical-charts" in lowered


def test_visual_director_routes_to_specialists(root):
    _, text = _frontmatter(root / "skills" / "visual-director" / "SKILL.md")
    for name in EXPECTED - {"visual-director"}:
        assert name in text, name


def test_no_skill_ships_a_download_helper(root):
    for name in EXPECTED:
        _, text = _frontmatter(root / "skills" / name / "SKILL.md")
        lowered = text.lower()
        assert "download natural earth" not in lowered
        assert "def download" not in lowered
        assert "requests.get" not in lowered

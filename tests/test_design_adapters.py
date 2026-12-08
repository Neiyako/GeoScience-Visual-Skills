"""Rendering adapters consume only DesignTokens and keep the theme in sync."""
from __future__ import annotations

import importlib.util

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from gsvi.design import (
    AdapterUnavailable,
    DesignSession,
    get_adapter,
    load_tokens,
)
from gsvi.fonts import font_available

pytestmark = pytest.mark.skipif(
    not (font_available("Comic Sans MS") and font_available("Xiaolai")),
    reason="fixed Comic Sans MS + Xiaolai faces are not installed here",
)


@pytest.fixture(scope="module")
def tokens():
    return load_tokens("nature", level="strict")


def test_matplotlib_adapter_rc_matches_tokens(tokens):
    adapter = get_adapter("matplotlib", tokens)
    rc = adapter.rc()
    assert rc["font.family"][0] == "Comic Sans MS"
    assert rc["font.size"] == tokens.fonts.base_size
    assert rc["axes.facecolor"] == tokens.axes_facecolor
    assert rc["image.cmap"] == "gsvi_batlow"
    colors = rc["axes.prop_cycle"].by_key()["color"]
    assert colors == list(tokens.categorical_colors)


def test_matplotlib_adapter_tags_figures(tokens):
    adapter = get_adapter("matplotlib", tokens)
    with adapter.context():
        fig, ax = adapter.subplots()
        assert fig._gsvi_design == tokens.fingerprint
        assert fig._gsvi_adapter == "matplotlib"
        assert adapter.verify(fig)
        plt.close(fig)


def test_seaborn_adapter_applies_and_restores_theme(tokens):
    pytest.importorskip("seaborn")
    adapter = get_adapter("seaborn", tokens)
    before = list(matplotlib.rcParams["font.family"])
    with adapter.context():
        assert matplotlib.rcParams["font.family"][0] == "Comic Sans MS"
        assert matplotlib.rcParams["axes.facecolor"] == tokens.axes_facecolor
    assert list(matplotlib.rcParams["font.family"]) == before


def test_plotly_template_and_apply(tokens):
    pytest.importorskip("plotly")
    import plotly.graph_objects as go

    adapter = get_adapter("plotly", tokens)
    template = adapter.template()
    layout = template["template"]["layout"]
    assert layout["colorway"] == list(tokens.categorical_colors)
    assert layout["paper_bgcolor"] == tokens.background
    assert "colorbar" not in layout
    fig = go.Figure(go.Scatter(x=[0, 1], y=[0, 1]))
    adapter.apply(fig)
    assert tuple(fig.layout.colorway) == tuple(tokens.categorical_colors)
    assert fig.layout.font.family == "Comic Sans MS"


def test_altair_config_is_token_driven(tokens):
    adapter = get_adapter("altair", tokens)
    config = adapter.config()["config"]
    assert config["font"] == "Comic Sans MS"
    assert config["range"]["category"] == list(tokens.categorical_colors)
    assert config["background"] == tokens.background
    if importlib.util.find_spec("altair") is None:
        with pytest.raises(AdapterUnavailable):
            adapter.enable()
    else:
        assert adapter.enable().startswith("gsvi_")


def test_svg_adapter_css_and_save(tokens, tmp_path):
    adapter = get_adapter("svg", tokens)
    css = adapter.css()
    assert "--gsvi-font-family" in css
    assert tokens.background in css
    assert tokens.categorical_colors[0] in css

    with matplotlib.rc_context(tokens.expected_rc()):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1], color=tokens.categorical_colors[0])
        ax.set_xlabel("x")
        out = adapter.save(fig, tmp_path / "adapter.svg")
        plt.close(fig)
    text = out.read_text(encoding="utf-8")
    assert "<text" in text
    assert "Comic Sans MS" in text


def test_threejs_theme_matches_tokens(tokens):
    adapter = get_adapter("threejs", tokens)
    theme = adapter.theme()
    assert theme["background"] == tokens.background
    assert theme["font"]["latin"] == "Comic Sans MS"
    assert theme["font"]["cjk"] == "Xiaolai"
    assert theme["palette"]["categorical"] == list(tokens.categorical_colors)
    script = adapter.javascript()
    assert "export const GSVI_THEME" in script
    assert tokens.fingerprint in script


def test_unknown_adapter_is_rejected(tokens):
    with pytest.raises(AdapterUnavailable):
        get_adapter("gnuplot", tokens)


def test_design_session_uses_seaborn_adapter():
    pytest.importorskip("seaborn")
    with DesignSession("nature", adapter="seaborn") as session:
        fig, ax = session.subplots()
        ax.plot([0, 1], [0, 1], color=session.tokens.categorical_colors[0])
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_title("seaborn session")
        assert session.adapter.name == "seaborn"
        plt.close(fig)

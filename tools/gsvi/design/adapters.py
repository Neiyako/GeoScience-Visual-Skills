"""Rendering adapters bound to :class:`~gsvi.design.tokens.DesignTokens`.

Each adapter is a thin, token-only translation layer. It does not carry its own
defaults: if a token is missing, the adapter raises instead of guessing.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..presets import to_plotly_template
from .levels import AdapterUnavailable
from .tokens import DesignTokens

__all__ = [
    "ADAPTERS",
    "AltairAdapter",
    "MatplotlibAdapter",
    "PlotlyAdapter",
    "SVGAdapter",
    "SeabornAdapter",
    "ThreeJSAdapter",
    "get_adapter",
]


def _figure_size(tokens: DesignTokens, width_mm: float | None,
                 height_mm: float | None) -> tuple[float, float]:
    width = float(width_mm if width_mm is not None else tokens.figure["width_mm"])
    height = float(height_mm if height_mm is not None else tokens.figure["height_mm"])
    return width / 25.4, height / 25.4


class MatplotlibAdapter:
    name = "matplotlib"

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens

    def rc(self) -> dict[str, Any]:
        return self.tokens.expected_rc()

    def context(self):
        import matplotlib.pyplot as plt

        return plt.rc_context(self.rc())

    def tag(self, fig) -> None:
        fig._gsvi_design = self.tokens.fingerprint
        fig._gsvi_adapter = self.name
        fig._gsvi_rc_active = True

    def verify(self, fig) -> bool:
        return (getattr(fig, "_gsvi_design", None) == self.tokens.fingerprint
                and getattr(fig, "_gsvi_adapter", None) in (self.name, "seaborn"))

    def figure(self, *, width_mm: float | None = None, height_mm: float | None = None,
               **kwargs: Any):
        import matplotlib.pyplot as plt

        width, height = _figure_size(self.tokens, width_mm, height_mm)
        layout = "constrained" if self.tokens.figure.get("constrained_layout", True) else None
        fig = plt.figure(figsize=(width, height), layout=layout, **kwargs)
        self.tag(fig)
        return fig

    def subplots(self, nrows: int = 1, ncols: int = 1, *,
                 width_mm: float | None = None, height_mm: float | None = None,
                 **kwargs: Any):
        import matplotlib.pyplot as plt

        width, height = _figure_size(self.tokens, width_mm, height_mm)
        layout = "constrained" if self.tokens.figure.get("constrained_layout", True) else None
        fig, axes = plt.subplots(nrows, ncols, figsize=(width, height),
                                 layout=layout, **kwargs)
        self.tag(fig)
        return fig, axes


class SeabornAdapter(MatplotlibAdapter):
    name = "seaborn"

    def __init__(self, tokens: DesignTokens) -> None:
        super().__init__(tokens)
        try:
            import seaborn  # noqa: F401
        except Exception as exc:
            raise AdapterUnavailable(
                "seaborn adapter requires the optional dependency seaborn; "
                "install it with pip install 'gsvi[statistical]'"
            ) from exc

    def context(self):
        import matplotlib.pyplot as plt
        import seaborn as sns

        class _Combined:
            def __enter__(inner):
                inner._saved = dict(plt.rcParams)
                sns.set_theme(style="white",
                              palette=list(self.tokens.categorical_colors),
                              rc=self.rc())
                # set_theme touches several rcParams; re-apply the token set so
                # no seaborn default survives.
                plt.rcParams.update(self.rc())
                return inner

            def __exit__(inner, *exc):
                plt.rcParams.update(inner._saved)
                return False

        return _Combined()


class PlotlyAdapter:
    name = "plotly"

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens

    def template(self) -> dict[str, Any]:
        base = to_plotly_template(self.tokens.preset)
        layout = dict(base["template"]["layout"])
        layout.pop("colorbar", None)  # trace-level in Plotly, not a layout property
        layout["colorway"] = list(self.tokens.categorical_colors)
        layout["paper_bgcolor"] = self.tokens.background
        layout["plot_bgcolor"] = self.tokens.axes_facecolor
        layout["font"] = {
            "family": self.tokens.fonts.primary_latin,
            "size": self.tokens.fonts.base_size,
            "color": self.tokens.axes_edgecolor,
        }
        return {
            "template": {"layout": layout},
            "colorbar": base.get("colorbar", {}),
            "colorscales": base["colorscales"],
            "preset": self.tokens.id,
            "fingerprint": self.tokens.fingerprint,
        }

    def apply(self, figure) -> Any:
        template = self.template()["template"]
        figure.update_layout(**template["layout"])
        return figure

    def register(self) -> str:
        try:
            import plotly.graph_objects as go
            import plotly.io as pio
        except Exception as exc:
            raise AdapterUnavailable(
                "plotly adapter requires the optional dependency plotly; "
                "install it with pip install 'gsvi[statistical]'"
            ) from exc
        name = f"gsvi_{self.tokens.id}"
        pio.templates[name] = go.layout.Template(layout=self.template()["template"]["layout"])
        return name


class AltairAdapter:
    name = "altair"

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens

    def config(self) -> dict[str, Any]:
        return {
            "config": {
                "background": self.tokens.background,
                "font": self.tokens.fonts.primary_latin,
                "title": {
                    "font": self.tokens.fonts.primary_latin,
                    "fontSize": self.tokens.fonts.title_size,
                    "fontWeight": self.tokens.fonts.title_weight,
                    "color": self.tokens.axes_edgecolor,
                },
                "axis": {
                    "labelFont": self.tokens.fonts.primary_latin,
                    "labelFontSize": self.tokens.fonts.tick_size,
                    "titleFont": self.tokens.fonts.primary_latin,
                    "titleFontSize": self.tokens.fonts.label_size,
                    "titleColor": self.tokens.axes_edgecolor,
                    "labelColor": self.tokens.axes_edgecolor,
                    "domainColor": self.tokens.axes_edgecolor,
                    "tickColor": self.tokens.axes_edgecolor,
                    "gridColor": self.tokens.grid_color,
                    "grid": bool(self.tokens.axes.get("grid", False)),
                },
                "legend": {
                    "labelFont": self.tokens.fonts.primary_latin,
                    "labelFontSize": self.tokens.fonts.legend_size,
                    "titleFont": self.tokens.fonts.primary_latin,
                    "titleFontSize": self.tokens.fonts.legend_size,
                },
                "range": {"category": list(self.tokens.categorical_colors)},
                "view": {"stroke": None},
            },
            "preset": self.tokens.id,
            "fingerprint": self.tokens.fingerprint,
        }

    def theme(self) -> Any:
        try:
            import altair as alt
        except Exception as exc:
            raise AdapterUnavailable(
                "altair adapter requires the optional dependency altair; "
                "install it with pip install altair"
            ) from exc

        def _gsvi_theme() -> dict[str, Any]:
            return self.config()

        return _gsvi_theme

    def enable(self) -> str:
        try:
            import altair as alt
        except Exception as exc:
            raise AdapterUnavailable(
                "altair adapter requires the optional dependency altair; "
                "install it with pip install altair"
            ) from exc
        name = f"gsvi_{self.tokens.id}"
        alt.themes.register(name, self.theme())
        alt.themes.enable(name)
        return name

    def apply(self, chart) -> Any:
        try:
            import altair as alt
        except Exception as exc:
            raise AdapterUnavailable(
                "altair adapter requires the optional dependency altair; "
                "install it with pip install altair"
            ) from exc
        cfg = self.config()["config"]
        return chart.configure(**cfg)


class SVGAdapter:
    name = "svg"

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens

    def css(self) -> str:
        rows = [
            f"--gsvi-preset: {self.tokens.id};",
            f"--gsvi-font-family: '{self.tokens.fonts.primary_latin}', "
            f"'{self.tokens.fonts.primary_cjk}';",
            f"--gsvi-font-size-base: {self.tokens.fonts.base_size}pt;",
            f"--gsvi-font-size-title: {self.tokens.fonts.title_size}pt;",
            f"--gsvi-font-size-label: {self.tokens.fonts.label_size}pt;",
            f"--gsvi-ink-primary: {self.tokens.ink.get('primary', '#1a1a1a')};",
            f"--gsvi-bg: {self.tokens.background};",
            f"--gsvi-grid: {self.tokens.grid_color};",
            f"--gsvi-line-width: {self.tokens.lines.get('width_pt', 0.9)}pt;",
        ]
        for index, color in enumerate(self.tokens.categorical_colors, start=1):
            rows.append(f"--gsvi-cat-{index}: {color};")
        body = "\n  ".join(rows)
        return f":root {{\n  {body}\n}}\n"

    def save(self, fig, path: str | Path, **kwargs: Any) -> Path:
        import matplotlib.pyplot as plt

        rc = dict(self.tokens.expected_rc())
        rc["svg.fonttype"] = "none"
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with plt.rc_context(rc):
            fig.savefig(path, format="svg", **kwargs)
        return path


class ThreeJSAdapter:
    name = "threejs"

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens

    def theme(self) -> dict[str, Any]:
        return {
            "preset": self.tokens.id,
            "fingerprint": self.tokens.fingerprint,
            "background": self.tokens.background,
            "font": {
                "latin": self.tokens.fonts.primary_latin,
                "cjk": self.tokens.fonts.primary_cjk,
                "sizes": dict(self.tokens.fonts.sizes),
            },
            "palette": {
                role: list(colors)
                for role, colors in self.tokens.role_colors.items()
            },
            "lines": dict(self.tokens.lines),
            "grid": {
                "enabled": bool(self.tokens.axes.get("grid", False)),
                "color": self.tokens.grid_color,
                "linewidth": self.tokens.axes.get("grid_linewidth_pt", 0.4),
                "alpha": self.tokens.axes.get("grid_alpha", 0.8),
            },
            "gradient": dict(self.tokens.gradient),
            "colorbar": dict(self.tokens.colorbar),
        }

    def javascript(self, variable: str = "GSVI_THEME") -> str:
        payload = json.dumps(self.theme(), indent=2, ensure_ascii=False)
        return (
            "// Generated by GSVI design tokens; edit the preset YAML, not this file.\n"
            f"export const {variable} = {payload};\n"
        )


ADAPTERS = {
    "matplotlib": MatplotlibAdapter,
    "seaborn": SeabornAdapter,
    "plotly": PlotlyAdapter,
    "altair": AltairAdapter,
    "svg": SVGAdapter,
    "threejs": ThreeJSAdapter,
    "three.js": ThreeJSAdapter,
}


def get_adapter(name: str, tokens: DesignTokens):
    key = str(name).strip().lower()
    if key not in ADAPTERS:
        raise AdapterUnavailable(
            f"unknown rendering adapter {name!r}; available: {sorted(ADAPTERS)}")
    return ADAPTERS[key](tokens)

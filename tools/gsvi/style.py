"""Matplotlib style helpers that sit on top of a GSVI preset."""
from __future__ import annotations

from typing import Any, Iterable, Sequence

from .presets import Preset, load_preset


def _preset(preset: Preset | str) -> Preset:
    return preset if isinstance(preset, Preset) else load_preset(preset)


def figure(preset: Preset | str = "nature", width_mm: float | None = None, height_mm: float | None = None):
    """Create a figure with the preset's physical size and layout engine."""
    import matplotlib.pyplot as plt

    p = _preset(preset)
    fig_cfg = p.raw["figure"]
    w = (width_mm or fig_cfg["width_mm"]) / 25.4
    h = (height_mm or fig_cfg["height_mm"]) / 25.4
    fig = plt.figure(figsize=(w, h), layout="constrained" if fig_cfg.get("constrained_layout", True) else None)
    return fig


def subplots(
    preset: Preset | str = "nature",
    nrows: int = 1,
    ncols: int = 1,
    width_mm: float | None = None,
    height_mm: float | None = None,
    **kwargs: Any,
):
    import matplotlib.pyplot as plt

    p = _preset(preset)
    fig_cfg = p.raw["figure"]
    w = (width_mm or fig_cfg["width_mm"]) / 25.4
    h = (height_mm or fig_cfg["height_mm"]) / 25.4
    layout = "constrained" if fig_cfg.get("constrained_layout", True) else None
    return plt.subplots(
        nrows,
        ncols,
        figsize=(w, h),
        layout=layout,
        **kwargs,
    )


def panel_labels(
    fig,
    axes: Iterable,
    preset: Preset | str = "nature",
    labels: Sequence[str] | None = None,
    x: float | None = None,
    y: float | None = None,
):
    """Add a/b/c panel letters using the preset's typography."""
    p = _preset(preset)
    cfg = p.raw.get("panels", {})
    if labels is None:
        labels = cfg.get("labels", list("abcdefgh"))
    flat = [ax for ax in axes if getattr(ax, "get_visible", lambda: True)()]
    px, py = cfg.get("label_position", [-0.10, 1.02])
    for ax, label in zip(flat, labels):
        ax.text(
            px if x is None else x,
            py if y is None else y,
            str(label),
            transform=ax.transAxes,
            ha="right",
            va="bottom",
            fontsize=cfg.get("label_size", 10),
            fontweight=cfg.get("label_weight", "bold"),
            color=p.raw.get("ink", {}).get("primary", "#1a1a1a"),
            clip_on=False,
        )
    return fig


def add_colorbar(
    fig,
    mappable,
    ax,
    preset: Preset | str = "nature",
    label: str | None = None,
    **kwargs: Any,
):
    """Add a colorbar whose frame, ticks and label follow the preset."""
    p = _preset(preset)
    cfg = p.raw.get("colorbar", {})
    kw = {
        "fraction": cfg.get("fraction", 0.05),
        "pad": cfg.get("pad", 0.02),
        "shrink": cfg.get("shrink", 0.9),
        "aspect": cfg.get("aspect", 18),
    }
    kw.update(kwargs)
    cb = fig.colorbar(mappable, ax=ax, **kw)
    cb.outline.set_visible(bool(cfg.get("outline", False)))
    cb.ax.tick_params(labelsize=cfg.get("tick_labelsize", p.raw["font"]["tick_size"]))
    if label:
        cb.set_label(label, fontsize=cfg.get("label_size", p.raw["font"]["label_size"]),
                     color=p.raw.get("ink", {}).get("primary", "#1a1a1a"))
    return cb


def style_geoaxes(ax, preset: Preset | str = "nature", labels: bool = True, **gridline_kwargs):
    """Apply map face, frame and graticule styling to a Cartopy GeoAxes."""
    p = _preset(preset)
    map_cfg = p.raw.get("map", {})
    ax.set_facecolor(map_cfg.get("water", "#dce8ee"))
    for spine in ax.spines.values():
        spine.set_color(p.raw.get("axes", {}).get("edgecolor", "#1a1a1a"))
        spine.set_linewidth(p.raw.get("axes", {}).get("linewidth_pt", 0.6))
    gl_kw = {
        "draw_labels": labels,
        "linewidth": 0.3,
        "color": map_cfg.get("graticule", "#bdbdbd"),
        "alpha": 0.8,
        "linestyle": ":",
        "x_inline": False,
        "y_inline": False,
    }
    gl_kw.update(gridline_kwargs)
    gl = ax.gridlines(**gl_kw)
    if labels:
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {
            "size": p.raw["font"]["tick_size"],
            "color": p.raw.get("ink", {}).get("secondary", "#4d4d4d"),
        }
        gl.ylabel_style = {
            "size": p.raw["font"]["tick_size"],
            "color": p.raw.get("ink", {}).get("secondary", "#4d4d4d"),
        }
    return gl


def significance_bracket(
    ax,
    x1: float,
    x2: float,
    y: float,
    text: str = "*",
    h: float = 0.02,
    color: str | None = None,
    fontsize: float | None = None,
    preset: Preset | str = "nature",
):
    """Draw a compact significance bracket in data coordinates."""
    p = _preset(preset)
    color = color or p.raw.get("ink", {}).get("primary", "#1a1a1a")
    fs = fontsize or p.raw["font"]["base_size"]
    ymin, ymax = ax.get_ylim()
    span = ymax - ymin
    dy = h * span
    ax.plot([x1, x1, x2, x2], [y, y + dy, y + dy, y], color=color, linewidth=0.6, clip_on=False)
    ax.text(
        (x1 + x2) / 2,
        y + dy,
        text,
        ha="center",
        va="bottom",
        fontsize=fs,
        color=color,
    )
    return ax


def despine(ax, preset: Preset | str = "nature", keep: Sequence[str] = ("left", "bottom")):
    p = _preset(preset)
    for name, spine in ax.spines.items():
        spine.set_visible(name in keep)
    ax.tick_params(
        direction=p.raw.get("axes", {}).get("tick_direction", "out"),
        length=p.raw.get("axes", {}).get("tick_length_pt", 3.0),
        width=p.raw.get("axes", {}).get("tick_width_pt", 0.6),
    )
    return ax

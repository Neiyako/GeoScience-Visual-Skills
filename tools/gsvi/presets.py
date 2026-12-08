"""Design preset loading, validation and engine adapters.

Presets are executable configuration, not prose: a single YAML file drives
Matplotlib rcParams, Plotly templates, ggplot2 theme code and CSS tokens.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Mapping

import yaml

from .palettes import get_palette, list_palettes, register_colormaps

SCHEMA = "gsvi-preset/1"
_REQUIRED_FONT = ("family", "base_size", "title_size", "label_size", "tick_size", "legend_size", "panel_size")
_REQUIRED_PALETTE = ("categorical", "sequential", "diverging")


@dataclass(frozen=True)
class Preset:
    id: str
    name: str
    description: str
    raw: Mapping[str, Any]
    path: Path
    extends: str | None = None

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.raw
        for part in dotted.split("."):
            if not isinstance(node, Mapping) or part not in node:
                return default
            node = node[part]
        return node


def _read_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at document root")
    return data


def _deep_merge(base: Mapping[str, Any], override: Mapping[str, Any]) -> dict:
    out = dict(base)
    for key, value in override.items():
        if key in out and isinstance(out[key], Mapping) and isinstance(value, Mapping):
            out[key] = _deep_merge(out[key], value)
        else:
            out[key] = value
    return out


@lru_cache(maxsize=32)
def _resolve_preset_cached(path_str: str, stack: tuple[str, ...] = ()) -> dict:
    path = Path(path_str)
    if str(path) in stack:
        raise ValueError(f"preset extends cycle: {' -> '.join(stack + (str(path),))}")
    raw = _read_yaml(path)
    extends = raw.get("extends")
    if extends:
        base_path = path.parent / f"{extends}.yaml"
        if not base_path.exists():
            raise FileNotFoundError(f"{path.name}: extends unknown preset {extends!r}")
        base = _resolve_preset_cached(str(base_path.resolve()), stack + (str(path),))
        raw = _deep_merge(base, raw)
    return raw


def preset_path(name_or_path: str | Path) -> Path:
    candidate = Path(name_or_path)
    if candidate.suffix in (".yaml", ".yml") or candidate.is_absolute():
        if not candidate.exists():
            raise FileNotFoundError(f"preset not found: {candidate}")
        return candidate.resolve()
    from .paths import PRESETS_DIR

    candidate = PRESETS_DIR / f"{name_or_path}.yaml"
    if not candidate.exists():
        available = ", ".join(sorted(p.stem for p in PRESETS_DIR.glob("*.yaml")))
        raise FileNotFoundError(f"unknown preset {name_or_path!r}; available: {available}")
    return candidate.resolve()


def load_preset(name_or_path: str | Path = "nature") -> Preset:
    path = preset_path(name_or_path)
    raw = dict(_resolve_preset_cached(str(path)))
    validate_preset(raw, path=path)
    return Preset(
        id=str(raw.get("id", path.stem)),
        name=str(raw.get("name", path.stem)),
        description=str(raw.get("description", "")).strip(),
        raw=raw,
        path=path,
        extends=raw.get("extends"),
    )


def list_presets() -> list[Preset]:
    """Return the shipped presets listed in ``design-presets/manifest.yaml``.

    Directory scanning would let an untracked local YAML silently change the
    public contract; the manifest keeps enumeration deterministic while local
    research presets may still live in the same directory.
    """
    from .paths import PRESETS_DIR

    manifest = PRESETS_DIR / "manifest.yaml"
    if manifest.exists():
        data = _read_yaml(manifest)
        names = data.get("presets")
        if isinstance(names, list) and names:
            return [load_preset(str(name)) for name in names]
    return [load_preset(p) for p in sorted(PRESETS_DIR.glob("*.yaml"))
            if p.name != "manifest.yaml"]


def validate_preset(raw: Mapping[str, Any], path: Path | None = None) -> list[str]:
    """Raise on structural errors; return non-fatal warnings."""
    where = f"{path}: " if path else ""
    if raw.get("schema") != SCHEMA:
        raise ValueError(f"{where}schema must be {SCHEMA!r}")
    for key in ("id", "name", "font", "palette", "figure"):
        if key not in raw:
            raise ValueError(f"{where}missing required key {key!r}")
    font = raw["font"]
    if not isinstance(font, Mapping):
        raise ValueError(f"{where}font must be a mapping")
    missing = [k for k in _REQUIRED_FONT if k not in font]
    if missing:
        raise ValueError(f"{where}font missing keys: {', '.join(missing)}")
    if str(font.get("family")) not in ("serif", "sans-serif", "monospace", "cursive", "fantasy"):
        # A concrete family name is allowed; it must be a non-empty string.
        if not str(font.get("family", "")).strip():
            raise ValueError(f"{where}font.family is empty")
    for key in ("base_size", "title_size", "label_size", "tick_size", "legend_size", "panel_size"):
        value = font[key]
        if not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"{where}font.{key} must be a positive number")

    fig = raw["figure"]
    for key in ("width_mm", "height_mm", "dpi"):
        value = fig.get(key)
        if not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"{where}figure.{key} must be a positive number")

    palette = raw["palette"]
    if not isinstance(palette, Mapping):
        raise ValueError(f"{where}palette must be a mapping")
    missing_palette = [k for k in _REQUIRED_PALETTE if k not in palette]
    if missing_palette:
        raise ValueError(f"{where}palette missing keys: {', '.join(missing_palette)}")

    warnings: list[str] = []
    known = {p.id for p in list_palettes()}
    for role, pid in palette.items():
        if not isinstance(pid, str):
            continue
        if pid not in known:
            warnings.append(f"unknown palette id {pid!r} for role {role!r}")
    return warnings


def _font_lists(font: Mapping[str, Any], available_only: bool = True) -> tuple[list[str], list[str], list[str]]:
    latin = [str(x) for x in font.get("latin", [])]
    cjk = [str(x) for x in font.get("cjk", [])]
    if available_only:
        from .fonts import font_available

        latin_rc = [name for name in latin if font_available(name)]
        cjk_rc = [name for name in cjk if font_available(name)]
    else:
        latin_rc, cjk_rc = latin, cjk
    sans = list(dict.fromkeys(latin_rc + cjk_rc + ["DejaVu Sans"]))
    serif = list(dict.fromkeys(latin_rc + cjk_rc + ["DejaVu Serif"]))
    family = str(font.get("family", "sans-serif"))
    if family == "serif":
        # A concrete family list enables Matplotlib's per-glyph fallback:
        # Latin first, a default Latin face, then CJK faces for missing glyphs.
        rc_family = list(dict.fromkeys(latin_rc + ["DejaVu Serif"] + cjk_rc))
    elif family == "monospace":
        rc_family = list(dict.fromkeys(["DejaVu Sans Mono"] + latin_rc + cjk_rc))
    elif family == "sans-serif":
        rc_family = list(dict.fromkeys(latin_rc + ["DejaVu Sans"] + cjk_rc))
    elif family in ("cursive", "fantasy"):
        rc_family = [family, *latin_rc, "DejaVu Sans", *cjk_rc]
    else:
        requested = [family] if not available_only or _is_available(family) else []
        rc_family = list(dict.fromkeys(requested + latin_rc + ["DejaVu Sans"] + cjk_rc))
    if not rc_family:
        rc_family = ["DejaVu Sans"]
    return rc_family, sans, serif


def _is_available(name: str) -> bool:
    from .fonts import font_available

    return font_available(name)


def _categorical_colors(palette_cfg: Mapping[str, Any]) -> list[str]:
    from .palettes import get_palette, subset_palette

    pid = str(palette_cfg["categorical"])
    subset = palette_cfg.get("categorical_subset")
    if subset:
        return list(subset_palette(pid, [int(i) for i in subset]).colors)
    return list(get_palette(pid).colors)


def matplotlib_rc(preset: Preset | str = "nature", register: bool = True) -> dict[str, Any]:
    """Return a complete rcParams dict for ``plt.rc_context``."""
    from cycler import cycler

    p = preset if isinstance(preset, Preset) else load_preset(preset)
    raw = p.raw
    font = raw["font"]
    fig = raw["figure"]
    axes = raw.get("axes", {})
    lines = raw.get("lines", {})
    legend = raw.get("legend", {})
    ink = raw.get("ink", {})

    if register:
        register_colormaps()

    primary = ink.get("primary", "#1a1a1a")
    face = fig.get("facecolor", "#ffffff")
    axes_face = axes.get("facecolor", face)
    rc_family, sans, serif = _font_lists(font)
    spines = set(axes.get("spines", ["left", "bottom"]))
    grid = bool(axes.get("grid", False))

    rc: dict[str, Any] = {
        # Typography -----------------------------------------------------
        "font.family": rc_family,
        "font.sans-serif": sans,
        "font.serif": serif,
        "font.monospace": ["DejaVu Sans Mono"],
        "font.size": font["base_size"],
        "mathtext.fontset": font.get("math", "stix"),
        "axes.titlesize": font["title_size"],
        "axes.labelsize": font["label_size"],
        "xtick.labelsize": font["tick_size"],
        "ytick.labelsize": font["tick_size"],
        "legend.fontsize": legend.get("fontsize", font["legend_size"]),
        "figure.titlesize": font["title_size"],
        "axes.titleweight": font.get("title_weight", "bold"),
        "axes.labelweight": font.get("label_weight", "normal"),
        "axes.titlepad": axes.get("titlepad_pt", 3.0),
        "axes.labelpad": axes.get("labelpad_pt", 2.0),
        "text.color": primary,
        "axes.labelcolor": primary,
        "xtick.color": primary,
        "ytick.color": primary,
        "axes.unicode_minus": bool(font.get("unicode_minus", True)),
        "axes.formatter.use_mathtext": True,
        # Figure ---------------------------------------------------------
        "figure.figsize": (float(fig["width_mm"]) / 25.4, float(fig["height_mm"]) / 25.4),
        "figure.facecolor": face,
        "figure.dpi": 100,
        "savefig.dpi": float(fig.get("dpi", 300)),
        "savefig.facecolor": face,
        "savefig.bbox": "standard",
        "savefig.pad_inches": float(fig.get("pad_inches", 0.02)),
        "savefig.transparent": False,
        "figure.constrained_layout.use": bool(fig.get("constrained_layout", True)),
        "figure.constrained_layout.w_pad": 0.02,
        "figure.constrained_layout.h_pad": 0.02,
        # Axes -----------------------------------------------------------
        "axes.facecolor": axes_face,
        "axes.edgecolor": axes.get("edgecolor", primary),
        "axes.linewidth": axes.get("linewidth_pt", 0.6),
        "axes.spines.left": "left" in spines,
        "axes.spines.right": "right" in spines,
        "axes.spines.top": "top" in spines,
        "axes.spines.bottom": "bottom" in spines,
        "axes.grid": grid,
        "grid.color": axes.get("grid_color", "#e6e6e6"),
        "grid.linewidth": axes.get("grid_linewidth_pt", 0.4),
        "grid.alpha": axes.get("grid_alpha", 0.8),
        "grid.linestyle": axes.get("grid_linestyle", "-"),
        "axes.xmargin": axes.get("xmargin", 0.03),
        "axes.ymargin": axes.get("ymargin", 0.03),
        "axes.prop_cycle": cycler(color=_categorical_colors(raw["palette"])),
        # Ticks ----------------------------------------------------------
        "xtick.direction": axes.get("tick_direction", "out"),
        "ytick.direction": axes.get("tick_direction", "out"),
        "xtick.major.size": axes.get("tick_length_pt", 3.0),
        "ytick.major.size": axes.get("tick_length_pt", 3.0),
        "xtick.major.width": axes.get("tick_width_pt", 0.6),
        "ytick.major.width": axes.get("tick_width_pt", 0.6),
        "xtick.minor.size": axes.get("tick_length_pt", 3.0) * 0.5,
        "ytick.minor.size": axes.get("tick_length_pt", 3.0) * 0.5,
        "xtick.minor.width": axes.get("tick_width_pt", 0.6) * 0.8,
        "ytick.minor.width": axes.get("tick_width_pt", 0.6) * 0.8,
        "xtick.major.pad": 2.0,
        "ytick.major.pad": 2.0,
        # Lines / marks ---------------------------------------------------
        "lines.linewidth": lines.get("width_pt", 0.9),
        "lines.markersize": lines.get("markersize_pt", 3.0),
        "lines.markeredgewidth": lines.get("markeredgewidth_pt", 0.6),
        "lines.antialiased": True,
        "patch.linewidth": axes.get("linewidth_pt", 0.6),
        "patch.antialiased": True,
        "errorbar.capsize": 2.0,
        # Legend / colorbar ----------------------------------------------
        "legend.frameon": bool(legend.get("frame", False)),
        "legend.edgecolor": legend.get("edgecolor", "#cccccc"),
        "legend.fancybox": False,
        "legend.handlelength": legend.get("handlelength", 1.4),
        "legend.handletextpad": legend.get("handletextpad", 0.6),
        "legend.borderpad": legend.get("borderpad", 0.3),
        "legend.labelspacing": legend.get("labelspacing", 0.35),
        "legend.columnspacing": legend.get("columnspacing", 0.8),
        "legend.borderaxespad": 0.4,
        # Images / contours ----------------------------------------------
        "image.cmap": f"gsvi_{raw['palette']['sequential']}",
        "image.interpolation": "antialiased",
        "image.aspect": "auto",
        "contour.negative_linestyle": "dashed",
        "contour.linewidth": lines.get("width_pt", 0.9) * 0.8,
        # Vector export and reproducibility ------------------------------
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "svg.hashsalt": "gsvi",
        "path.simplify": True,
    }
    rc.update(raw.get("matplotlib", {}).get("rc", {}))
    return rc


def rc_context(preset: Preset | str = "nature"):
    """Matplotlib rc context manager for a preset."""
    import matplotlib.pyplot as plt

    return plt.rc_context(matplotlib_rc(preset))


def _hex_scale(pid: str, n: int = 11) -> list[str]:
    from matplotlib.colors import to_hex

    from .palettes import get_palette, to_cmap

    palette = get_palette(pid)
    if palette.kind == "qualitative":
        return list(palette.colors)
    cmap = to_cmap(pid)
    return [to_hex(cmap(x)) for x in __import__("numpy").linspace(0, 1, n)]


def to_plotly_template(preset: Preset | str = "nature") -> dict[str, Any]:
    """Return a Plotly template dict plus palette colour scales."""
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    raw = p.raw
    font = raw["font"]
    ink = raw.get("ink", {})
    axes = raw.get("axes", {})
    figure = raw["figure"]
    legend = raw.get("legend", {})
    primary = ink.get("primary", "#1a1a1a")
    grid = axes.get("grid_color", "#e6e6e6") if axes.get("grid", False) else "rgba(0,0,0,0)"
    latin = font.get("latin", [])
    cjk = font.get("cjk", [])
    family = latin[0] if latin else (cjk[0] if cjk else "DejaVu Sans")
    layout = {
        "colorway": _categorical_colors(raw["palette"]),
        "font": {"family": family, "size": font["base_size"], "color": primary},
        "title": {"font": {"size": font["title_size"], "color": primary}},
        "paper_bgcolor": figure.get("facecolor", "#ffffff"),
        "plot_bgcolor": axes.get("facecolor", figure.get("facecolor", "#ffffff")),
        "xaxis": {
            "gridcolor": grid,
            "linecolor": axes.get("edgecolor", primary),
            "tickfont": {"size": font["tick_size"], "color": primary},
            "title": {"font": {"size": font["label_size"], "color": primary}},
            "showline": "bottom" in axes.get("spines", ["left", "bottom"]),
            "mirror": "top" in axes.get("spines", []),
        },
        "yaxis": {
            "gridcolor": grid,
            "linecolor": axes.get("edgecolor", primary),
            "tickfont": {"size": font["tick_size"], "color": primary},
            "title": {"font": {"size": font["label_size"], "color": primary}},
            "showline": "left" in axes.get("spines", ["left", "bottom"]),
            "mirror": "right" in axes.get("spines", []),
        },
        "legend": {
            "font": {"size": legend.get("fontsize", font["legend_size"])},
            "bgcolor": "rgba(0,0,0,0)",
            "borderwidth": 0,
        },
        "margin": {"l": 60, "r": 20, "t": 45, "b": 50},
    }
    colorbar_cfg = {
        "tickfont": {"size": font["tick_size"]},
        "title": {"font": {"size": font["label_size"]}},
        "outlinewidth": 1 if raw.get("colorbar", {}).get("outline", False) else 0,
    }
    scales = {}
    for role, pid in raw["palette"].items():
        if not isinstance(pid, str):
            continue
        colors = _categorical_colors(raw["palette"]) if role == "categorical" else _hex_scale(pid, 11)
        scales[role] = [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]
    return {"template": {"layout": layout}, "colorbar": colorbar_cfg,
            "colorscales": scales, "preset": p.id}


def to_ggplot_theme(preset: Preset | str = "nature") -> str:
    """Return standalone R code defining a ggplot2 theme and palette vectors."""
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    raw = p.raw
    font = raw["font"]
    axes = raw.get("axes", {})
    ink = raw.get("ink", {})
    primary = ink.get("primary", "#1a1a1a")
    face = raw["figure"].get("facecolor", "#ffffff")
    grid = "ggplot2::element_line(colour = %r, linewidth = %s)" % (
        axes.get("grid_color", "#e6e6e6"),
        axes.get("grid_linewidth_pt", 0.4) * 0.75,
    ) if axes.get("grid", False) else "ggplot2::element_blank()"
    latin = font.get("latin", [])
    cjk = font.get("cjk", [])
    family = latin[0] if latin else (cjk[0] if cjk else "DejaVu Sans")
    lines = []
    lines.append("# Generated by GSVI; edit the YAML preset, not this file.")
    lines.append(f"gsvi_preset <- {p.id!r}".replace("'", '"'))
    for role in ("categorical", "sequential", "diverging"):
        pid = raw["palette"].get(role)
        if not pid:
            continue
        colors = _categorical_colors(raw["palette"]) if role == "categorical" else _hex_scale(pid, 9)
        lines.append(f"gsvi_palette_{role} <- c({', '.join(repr(c) for c in colors)})")
    lines.append("")
    lines.append(
        f"theme_gsvi_{p.id} <- function(base_size = {font['base_size']}, "
        f"base_family = {family!r}) {{".replace("'", '"')
    )
    lines.append("  ggplot2::theme_minimal(base_size = base_size, base_family = base_family) +")
    lines.append("  ggplot2::theme(")
    lines.append(f"    panel.grid.major = {grid},")
    lines.append("    panel.grid.minor = ggplot2::element_blank(),")
    lines.append(
        f"    axis.line = ggplot2::element_line(colour = {primary!r}, linewidth = 0.3),".replace("'", '"')
    )
    lines.append(
        f"    axis.ticks = ggplot2::element_line(colour = {primary!r}, linewidth = 0.3),".replace("'", '"')
    )
    lines.append(
        f"    plot.title = ggplot2::element_text(size = {font['title_size']}, face = 'bold', colour = {primary!r}),".replace("'", '"')
    )
    lines.append(
        f"    axis.title = ggplot2::element_text(size = {font['label_size']}, colour = {primary!r}),".replace("'", '"')
    )
    lines.append(
        f"    axis.text = ggplot2::element_text(size = {font['tick_size']}, colour = {primary!r}),".replace("'", '"')
    )
    lines.append(
        f"    legend.text = ggplot2::element_text(size = {font['legend_size']}),"
    )
    lines.append("    legend.title = ggplot2::element_blank(),")
    lines.append(
        f"    plot.background = ggplot2::element_rect(fill = {face!r}, colour = NA),".replace("'", '"')
    )
    lines.append(
        f"    panel.background = ggplot2::element_rect(fill = {face!r}, colour = NA)".replace("'", '"')
    )
    lines.append("  )")
    lines.append("}")
    return "\n".join(lines) + "\n"


def to_css(preset: Preset | str = "nature") -> str:
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    raw = p.raw
    font = raw["font"]
    axes = raw.get("axes", {})
    ink = raw.get("ink", {})
    latin = font.get("latin", [])
    cjk = font.get("cjk", [])
    family = latin[0] if latin else (cjk[0] if cjk else "DejaVu Sans")
    cat = list(get_palette(raw["palette"]["categorical"]).colors)
    rows = [
        f"--gsvi-preset: {p.id};",
        f"--gsvi-font-family: {family};",
        f"--gsvi-font-size-base: {font['base_size']}pt;",
        f"--gsvi-font-size-title: {font['title_size']}pt;",
        f"--gsvi-font-size-label: {font['label_size']}pt;",
        f"--gsvi-ink-primary: {ink.get('primary', '#1a1a1a')};",
        f"--gsvi-ink-secondary: {ink.get('secondary', '#4d4d4d')};",
        f"--gsvi-bg: {raw['figure'].get('facecolor', '#ffffff')};",
        f"--gsvi-grid: {axes.get('grid_color', '#e6e6e6')};",
        f"--gsvi-line-width: {raw.get('lines', {}).get('width_pt', 0.9)}pt;",
    ]
    for i, color in enumerate(cat):
        rows.append(f"--gsvi-cat-{i + 1}: {color};")
    body = "\n  ".join(rows)
    return f":root {{\n  {body}\n}}\n"


def to_tokens(preset: Preset | str = "nature") -> dict[str, Any]:
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    raw = p.raw
    return {
        "id": p.id,
        "name": p.name,
        "description": p.description,
        "fonts": dict(raw["font"]),
        "palette": dict(raw["palette"]),
        "colors": {
            role: (_categorical_colors(raw["palette"]) if role == "categorical" else _hex_scale(pid, 11))
            for role, pid in raw["palette"].items()
            if isinstance(pid, str)
        },
        "figure": dict(raw["figure"]),
        "axes": dict(raw.get("axes", {})),
        "lines": dict(raw.get("lines", {})),
        "legend": dict(raw.get("legend", {})),
        "colorbar": dict(raw.get("colorbar", {})),
        "panels": dict(raw.get("panels", {})),
        "ink": dict(raw.get("ink", {})),
        "map": dict(raw.get("map", {})),
        "gradient": dict(raw.get("gradient", {})),
        "notes": dict(raw.get("notes", {})),
    }

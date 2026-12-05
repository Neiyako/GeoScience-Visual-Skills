"""Font discovery, fallback resolution and CJK glyph coverage checks."""
from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Sequence

from .presets import Preset, load_preset

_LOG = logging.getLogger(__name__)


_REGISTERED_LOCAL: set[str] = set()


def _register_local_fonts() -> None:
    """Register user-installed fonts that predate Matplotlib's cache.

    Xiaolai (小赖字体) is a user font on macOS; without this it is invisible
    until the font cache is rebuilt. Registration is idempotent.
    """
    from matplotlib import font_manager

    candidates = []
    for base in (Path.home() / "Library/Fonts", Path.home() / ".fonts",
                 Path.home() / ".local/share/fonts"):
        for name in ("Xiaolai-Regular.ttf", "Xiaolai.ttf",
                     "LXGWMarkerGothic-Regular.ttf"):
            candidates.append(base / name)
    for path in candidates:
        key = str(path)
        if key in _REGISTERED_LOCAL or not path.exists():
            continue
        try:
            font_manager.fontManager.addfont(str(path))
            _REGISTERED_LOCAL.add(key)
        except Exception:
            continue


def _fm():
    from matplotlib import font_manager

    _register_local_fonts()
    return font_manager


@lru_cache(maxsize=1)
def available_fonts() -> frozenset[str]:
    """All family names known to Matplotlib's font manager."""
    fm = _fm()
    return frozenset(entry.name for entry in fm.fontManager.ttflist)


@lru_cache(maxsize=512)
def find_font_file(name: str) -> str | None:
    """Resolve a concrete family name to a font file, or None."""
    if not name:
        return None
    import warnings

    fm = _fm()
    logger = logging.getLogger("matplotlib.font_manager")
    previous = logger.level
    logger.setLevel(logging.ERROR)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return fm.findfont(fm.FontProperties(family=name), fallback_to_default=False)
    except Exception:
        return None
    finally:
        logger.setLevel(previous)


def font_available(name: str) -> bool:
    return find_font_file(name) is not None


def resolve_chain(names: Iterable[str]) -> tuple[str | None, list[str]]:
    """Return the first available font and the names that were missing."""
    missing: list[str] = []
    for name in names:
        if font_available(name):
            return name, missing
        missing.append(name)
    return None, missing


def glyph_coverage(font_path: str | Path, text: str) -> dict[str, Any]:
    """Check whether a font file contains glyphs for every character in text."""
    from matplotlib.ft2font import FT2Font

    path = str(font_path)
    try:
        face = FT2Font(path)
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}", "missing": list(text)}
    missing = [ch for ch in dict.fromkeys(text) if face.get_char_index(ord(ch)) == 0]
    return {
        "ok": not missing,
        "path": path,
        "family": face.family_name,
        "style": face.style_name,
        "missing": missing,
    }


def check_fonts(
    names: Sequence[str],
    cjk_text: str = "地理科学可视化气象水文遥感地形",
    latin_text: str = "GeoScience ±×°′″–— μ °C",
) -> list[dict[str, Any]]:
    """Resolve each requested font and report coverage evidence."""
    rows = []
    for name in names:
        path = find_font_file(name)
        row: dict[str, Any] = {
            "requested": name,
            "available": path is not None,
            "path": path,
        }
        if path:
            row["latin"] = glyph_coverage(path, latin_text)
            row["cjk"] = glyph_coverage(path, cjk_text)
        rows.append(row)
    return rows


def theme_font_report(preset: Preset | str = "nature") -> dict[str, Any]:
    """Audit the font stack of one preset: requested, resolved, missing, CJK."""
    p = preset if isinstance(preset, Preset) else load_preset(preset)
    font = p.raw["font"]
    latin = [str(x) for x in font.get("latin", [])]
    cjk = [str(x) for x in font.get("cjk", [])]
    status = {
        "preset": p.id,
        "math_fontset": font.get("math", "stix"),
        "latin": check_fonts(latin),
        "cjk": check_fonts(cjk),
    }
    latin_resolved, latin_missing = resolve_chain(latin)
    cjk_resolved, cjk_missing = resolve_chain(cjk)
    status["resolved_latin"] = latin_resolved
    status["missing_latin"] = latin_missing
    status["resolved_cjk"] = cjk_resolved
    status["missing_cjk"] = cjk_missing
    if cjk_resolved:
        cov = glyph_coverage(find_font_file(cjk_resolved), "地理科学可视化")
        status["cjk_glyph_coverage"] = cov
    else:
        status["cjk_glyph_coverage"] = {"ok": False, "missing": ["no CJK font resolved"]}
    return status


def render_font_preview(path: str | Path, preset: Preset | str = "nature") -> Path:
    """Render a one-page specimen of the preset's font stack."""
    import matplotlib.pyplot as plt

    from .presets import matplotlib_rc

    p = preset if isinstance(preset, Preset) else load_preset(preset)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    font = p.raw["font"]
    rc = matplotlib_rc(p)
    rc["figure.constrained_layout.use"] = False
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(160 / 25.4, 110 / 25.4))
        fig.set_layout_engine("none")
        ax = fig.add_axes([0.06, 0.05, 0.9, 0.9])
        ax.set_axis_off()
        y = 0.97
        ax.text(0, y, f"{p.name} — font specimen", fontsize=font["title_size"] + 2,
                fontweight="bold", va="top", transform=ax.transAxes)
        y -= 0.09
        rows = [
            ("Latin", "The quick brown fox jumps over the lazy dog 0123456789"),
            ("Units", "25.3 °C · 120 mm · 8.5 m s⁻¹ · 100°E–110°E · 35°N"),
            ("Math", r"$T_{\mathrm{2m}} = \overline{T} + A\sin(2\pi t/P)$"),
            ("CJK", "地理科学可视化：气象、水文、遥感与地形分析"),
            ("Mixed", "青藏高原 QTP 平均气温 4.2 °C（1980–2020）"),
            ("Caption", "Fig. 1 | Spatial pattern of annual precipitation anomaly."),
        ]
        for label, sample in rows:
            ax.text(0, y, label, fontsize=font["tick_size"], color="#8c8c8c", va="top",
                    transform=ax.transAxes)
            ax.text(0.12, y, sample, fontsize=font["base_size"] + 1, va="top",
                    transform=ax.transAxes)
            y -= 0.12
        status = theme_font_report(p)
        lines = [
            f"Latin: {status['resolved_latin']}  (missing: {', '.join(status['missing_latin']) or 'none'})",
            f"CJK:   {status['resolved_cjk']}  (missing: {', '.join(status['missing_cjk']) or 'none'})",
            f"CJK glyph coverage: {'OK' if status['cjk_glyph_coverage'].get('ok') else 'INCOMPLETE'}",
        ]
        ax.text(0, 0.06, "\n".join(lines), fontsize=font["tick_size"],
                color="#4d4d4d", va="bottom", transform=ax.transAxes, linespacing=1.5)
        fig.savefig(path, dpi=p.raw["figure"]["dpi"], bbox_inches=None)
        plt.close(fig)
    return path

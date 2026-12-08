"""Centralized design tokens.

`DesignTokens` is the single object every renderer consumes. It combines one
preset, the Design Constitution and an enforcement level, validates the preset,
resolves actual font files, expands approved palettes into an allowed-colour
set and produces a fingerprint recorded in every sidecar.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

from ..colorspace import delta_e76, rgb_to_lab, rgb_to_hex
from ..fonts import find_font_file, font_available, glyph_coverage, resolve_chain
from ..palettes import get_palette, subset_palette, to_cmap
from ..presets import Preset, list_presets, load_preset, matplotlib_rc, preset_path
from .constitution import Constitution, load_constitution, validate_preset
from .levels import DesignConfigError, DesignFontError, EnforcementLevel

_CJK_SAMPLE = "地理科学可视化气象水文遥感地形"
_COLOR_ROLES = ("categorical", "sequential", "diverging", "cyclic", "terrain", "density")
_FALLBACK_CODES = {
    "fonts.latin_unapproved",
    "fonts.cjk_unapproved",
    "fonts.math_unapproved",
    "fonts.fixed_latin",
    "fonts.fixed_cjk",
}


def normalize_family(name: str) -> str:
    """Normalize a family or embedded BaseFont name for comparison."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def _normalize_hex(value: Any) -> str | None:
    """Return ``#rrggbb`` for a colour, or None for none/transparent/invalid."""
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() in ("none", "transparent"):
            return None
    try:
        from matplotlib.colors import to_hex, to_rgba

        rgba = to_rgba(value)
        if rgba[3] == 0:
            return None
        return to_hex(rgba, keep_alpha=False)
    except Exception:
        return None


@dataclass(frozen=True)
class ResolvedFont:
    role: str
    requested: tuple[str, ...]
    family: str | None
    path: str | None
    missing: tuple[str, ...]
    fallback_used: bool
    glyphs_ok: bool | None = None
    glyph_missing: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "requested": list(self.requested),
            "resolved": self.family,
            "path": self.path,
            "missing": list(self.missing),
            "fallback_used": self.fallback_used,
            "glyphs_ok": self.glyphs_ok,
            "glyph_missing": list(self.glyph_missing),
        }


@dataclass(frozen=True)
class FontTokens:
    latin: tuple[str, ...]
    cjk: tuple[str, ...]
    math: str
    sizes: Mapping[str, float]
    title_weight: str
    label_weight: str
    panel_weight: str
    resolved_latin: ResolvedFont
    resolved_cjk: ResolvedFont
    rc_family: tuple[str, ...]
    sans: tuple[str, ...]
    serif: tuple[str, ...]
    allowed_families: frozenset[str]
    allowed_files: frozenset[str]
    allowed_math_families: frozenset[str]
    fallback_used: bool = False
    fallback_reason: str = ""

    @property
    def primary_latin(self) -> str:
        return self.resolved_latin.family or self.latin[0]

    @property
    def primary_cjk(self) -> str:
        return self.resolved_cjk.family or self.cjk[0]

    @property
    def base_size(self) -> float:
        return float(self.sizes["base_size"])

    @property
    def title_size(self) -> float:
        return float(self.sizes["title_size"])

    @property
    def label_size(self) -> float:
        return float(self.sizes["label_size"])

    @property
    def tick_size(self) -> float:
        return float(self.sizes["tick_size"])

    @property
    def legend_size(self) -> float:
        return float(self.sizes["legend_size"])

    @property
    def panel_size(self) -> float:
        return float(self.sizes["panel_size"])

    def first_family_allowed(self, family: str, text: str = "") -> bool:
        """Whether a text object's first declared family is the approved primary."""
        normalized = normalize_family(family)
        primary_latin = normalize_family(self.primary_latin)
        primary_cjk = normalize_family(self.primary_cjk)
        if normalized == primary_latin:
            return True
        if normalized == primary_cjk and contains_cjk(text):
            return True
        return False

    def family_known(self, family: str) -> bool:
        return normalize_family(family) in {normalize_family(x) for x in self.allowed_families}

    def as_dict(self) -> dict[str, Any]:
        return {
            "latin": list(self.latin),
            "cjk": list(self.cjk),
            "math": self.math,
            "sizes": dict(self.sizes),
            "resolved_latin": self.resolved_latin.as_dict(),
            "resolved_cjk": self.resolved_cjk.as_dict(),
            "fallback_used": self.fallback_used,
            "fallback_reason": self.fallback_reason,
            "allowed_files": sorted(self.allowed_files),
        }


def contains_cjk(text: str) -> bool:
    return any("㐀" <= ch <= "鿿" or "豈" <= ch <= "﫿" for ch in str(text))


def _resolve_font(role: str, chain: Sequence[str], *, cjk: bool = False,
                  allow_fallback: bool = False) -> ResolvedFont:
    family, missing = resolve_chain(chain)
    path = find_font_file(family) if family else None
    path = str(path) if path else None
    fallback_used = bool(missing) and family is not None
    glyphs_ok = None
    glyph_missing: tuple[str, ...] = ()
    if cjk and path:
        coverage = glyph_coverage(path, _CJK_SAMPLE)
        glyphs_ok = bool(coverage.get("ok"))
        glyph_missing = tuple(coverage.get("missing", ()))
    return ResolvedFont(
        role=role,
        requested=tuple(chain),
        family=family,
        path=path,
        missing=tuple(missing),
        fallback_used=fallback_used,
        glyphs_ok=glyphs_ok,
        glyph_missing=glyph_missing,
    )


def _math_families(math_fontset: str) -> tuple[str, ...]:
    if str(math_fontset).lower() == "stix":
        return ("STIXGeneral", "STIXNonUnicode", "STIXSizeOneSym", "STIXSizeTwoSym",
                "STIXSizeThreeSym", "STIXSizeFourSym")
    if str(math_fontset).lower() in ("dejavusans", "dejavu"):
        return ("DejaVu Sans",)
    if str(math_fontset).lower() in ("dejavuserif",):
        return ("DejaVu Serif",)
    return ()


def _math_files(math_fontset: str) -> set[str]:
    files: set[str] = set()
    for family in _math_families(math_fontset):
        path = find_font_file(family)
        if path:
            files.add(str(path))
    return files


def _apply_font_override(preset: Preset, override: Mapping[str, Any]) -> Preset:
    raw = dict(preset.raw)
    font = dict(raw.get("font", {}))
    for role in ("latin", "cjk"):
        value = override.get(role)
        if value is not None:
            font[role] = [str(x) for x in value]
    if override.get("math") is not None:
        font["math"] = str(override["math"])
    raw["font"] = font
    return Preset(
        id=preset.id,
        name=preset.name,
        description=preset.description,
        raw=raw,
        path=preset.path,
        extends=preset.extends,
    )


def _palette_kind(pid: str) -> str:
    return get_palette(pid).kind


def _validate_palette_override(role: str, pid: str, constitution: Constitution) -> None:
    allowed = [str(x) for x in constitution.role_kinds.get(role, ())]
    if not allowed:
        raise DesignConfigError(f"unknown palette role {role!r}")
    try:
        kind = _palette_kind(pid)
    except Exception as exc:
        raise DesignConfigError(f"palette {pid!r} cannot be loaded: {exc}") from exc
    if kind not in allowed:
        raise DesignConfigError(
            f"palette {pid!r} has kind {kind!r}; role {role!r} requires {allowed}"
        )


@dataclass(frozen=True)
class DesignTokens:
    preset: Preset
    constitution: Constitution
    level: EnforcementLevel
    fonts: FontTokens
    palette_ids: Mapping[str, str]
    palette_overrides: Mapping[str, str]
    categorical_subset: tuple[int, ...]
    role_colors: Mapping[str, tuple[str, ...]]
    allowed_cmap_names: frozenset[str]
    allowed_color_hexes: tuple[str, ...]
    fingerprint: str
    custom: bool = False
    issues: tuple[dict[str, str], ...] = ()
    user_font_override: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    user_request: str = ""
    override_reason: str = ""

    @property
    def id(self) -> str:
        return self.preset.id

    @property
    def name(self) -> str:
        return self.preset.name

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.preset.raw
        for part in dotted.split("."):
            if not isinstance(node, Mapping) or part not in node:
                return default
            node = node[part]
        return node

    @property
    def figure(self) -> Mapping[str, Any]:
        return self.preset.raw["figure"]

    @property
    def axes(self) -> Mapping[str, Any]:
        return self.preset.raw.get("axes", {})

    @property
    def lines(self) -> Mapping[str, Any]:
        return self.preset.raw.get("lines", {})

    @property
    def legend(self) -> Mapping[str, Any]:
        return self.preset.raw.get("legend", {})

    @property
    def colorbar(self) -> Mapping[str, Any]:
        return self.preset.raw.get("colorbar", {})

    @property
    def panels(self) -> Mapping[str, Any]:
        return self.preset.raw.get("panels", {})

    @property
    def ink(self) -> Mapping[str, Any]:
        return self.preset.raw.get("ink", {})

    @property
    def map(self) -> Mapping[str, Any]:
        return self.preset.raw.get("map", {})

    @property
    def gradient(self) -> Mapping[str, Any]:
        return self.preset.raw.get("gradient", {})

    @property
    def categorical_colors(self) -> tuple[str, ...]:
        return tuple(self.role_colors.get("categorical", ()))

    @property
    def background(self) -> str:
        return str(self.figure.get("facecolor", "#ffffff"))

    @property
    def axes_facecolor(self) -> str:
        return str(self.axes.get("facecolor", self.background))

    @property
    def axes_edgecolor(self) -> str:
        return str(self.axes.get("edgecolor", self.ink.get("primary", "#1a1a1a")))

    @property
    def grid_color(self) -> str:
        return str(self.axes.get("grid_color", "#e6e6e6"))

    @property
    def artist_tolerance(self) -> float:
        return float(self.constitution.colors.get("artist_tolerance_delta_e", 1.5))

    @property
    def raster_tolerance(self) -> float:
        return float(self.constitution.colors.get("raster_tolerance_delta_e", 10.0))

    @property
    def svg_tolerance(self) -> float:
        return float(self.constitution.colors.get("svg_tolerance_delta_e", 1.5))

    def cmap_name(self, role: str) -> str:
        pid = self.palette_ids.get(role)
        if not pid:
            raise DesignConfigError(f"preset {self.id!r} has no palette role {role!r}")
        return f"gsvi_{pid}"

    def role_cmap(self, role: str):
        pid = self.palette_ids.get(role)
        if not pid:
            raise DesignConfigError(f"preset {self.id!r} has no palette role {role!r}")
        return to_cmap(pid)

    def expected_rc(self) -> dict[str, Any]:
        """The rcParams this token set requires at draw time."""
        from cycler import cycler

        rc = matplotlib_rc(self.preset)
        rc.update(self.preset.raw.get("matplotlib", {}).get("rc", {}))
        rc["font.family"] = list(self.fonts.rc_family)
        rc["font.sans-serif"] = list(self.fonts.sans)
        rc["font.serif"] = list(self.fonts.serif)
        rc["axes.prop_cycle"] = cycler(color=list(self.categorical_colors))
        if "sequential" in self.palette_ids:
            rc["image.cmap"] = self.cmap_name("sequential")
        return rc

    @cached_property
    def allowed_lab(self) -> np.ndarray:
        from matplotlib.colors import to_rgb

        return rgb_to_lab(np.asarray([to_rgb(c) for c in self.allowed_color_hexes], dtype=float))

    def color_distance(self, color: Any) -> tuple[float, str | None]:
        """Return (minimum Delta-E76, nearest approved hex)."""
        from matplotlib.colors import to_rgb

        normalized = _normalize_hex(color)
        if normalized is None:
            return 0.0, None
        lab = rgb_to_lab(np.asarray(to_rgb(normalized), dtype=float))
        distances = delta_e76(self.allowed_lab, lab)
        index = int(np.argmin(distances))
        return float(distances[index]), self.allowed_color_hexes[index]

    def is_allowed_color(self, color: Any, *, tolerance: float | None = None) -> tuple[bool, float, str | None]:
        normalized = _normalize_hex(color)
        if normalized is None:
            return True, 0.0, None
        limit = self.artist_tolerance if tolerance is None else float(tolerance)
        distance, nearest = self.color_distance(normalized)
        return distance <= limit, distance, nearest

    def nearest_color(self, color: Any) -> str:
        _, nearest = self.color_distance(color)
        return nearest or self.axes_edgecolor

    def font_family_list(self) -> list[str]:
        return list(self.fonts.rc_family)

    def as_sidecar(self) -> dict[str, Any]:
        return {
            "constitution_version": self.constitution.version,
            "preset": self.id,
            "preset_file": str(self.preset.path),
            "fingerprint": self.fingerprint,
            "level": self.level.value,
            "custom": self.custom,
            "palette_ids": dict(self.palette_ids),
            "palette_overrides": dict(self.palette_overrides),
            "categorical_subset": list(self.categorical_subset),
            "background": self.background,
            "axes_facecolor": self.axes_facecolor,
            "axes_edgecolor": self.axes_edgecolor,
            "figure_mm": {
                "width": float(self.figure.get("width_mm", 0)),
                "height": float(self.figure.get("height_mm", 0)),
                "dpi": float(self.figure.get("dpi", 300)),
            },
            "fonts": self.fonts.as_dict(),
            "user_font_override": {k: list(v) for k, v in self.user_font_override.items()},
            "user_request": self.user_request,
            "override_reason": self.override_reason,
            "issues": [dict(x) for x in self.issues],
        }

    def as_dict(self) -> dict[str, Any]:
        data = self.as_sidecar()
        data.update({
            "name": self.name,
            "figure": dict(self.figure),
            "axes": dict(self.axes),
            "lines": dict(self.lines),
            "legend": dict(self.legend),
            "colorbar": dict(self.colorbar),
            "panels": dict(self.panels),
            "ink": dict(self.ink),
            "map": dict(self.map),
            "gradient": dict(self.gradient),
            "role_colors": {k: list(v) for k, v in self.role_colors.items()},
            "allowed_cmap_names": sorted(self.allowed_cmap_names),
            "allowed_color_hexes": list(self.allowed_color_hexes),
        })
        return data


def _build_allowed_colors(
    role_colors: Mapping[str, tuple[str, ...]],
    raw: Mapping[str, Any],
    constitution: Constitution,
) -> tuple[str, ...]:
    colors: list[str] = []
    for values in role_colors.values():
        colors.extend(values)
    for section, keys in (
        ("ink", ("primary", "secondary", "muted", "highlight", "band")),
        ("map", ("land", "water", "boundary", "graticule", "highlight")),
    ):
        block = raw.get(section, {})
        if isinstance(block, Mapping):
            for key in keys:
                if key in block:
                    colors.append(str(block[key]))
    figure = raw.get("figure", {})
    axes = raw.get("axes", {})
    legend = raw.get("legend", {})
    if isinstance(figure, Mapping) and figure.get("facecolor"):
        colors.append(str(figure["facecolor"]))
    if isinstance(axes, Mapping):
        for key in ("facecolor", "edgecolor", "grid_color"):
            if axes.get(key):
                colors.append(str(axes[key]))
    if isinstance(legend, Mapping) and legend.get("edgecolor"):
        colors.append(str(legend["edgecolor"]))
    if constitution.colors.get("allow_pure_white", True):
        colors.append("#ffffff")
    seen: list[str] = []
    for color in colors:
        normalized = _normalize_hex(color)
        if normalized and normalized not in seen:
            seen.append(normalized)
    return tuple(seen)


def _role_colors(palette_ids: Mapping[str, str], subset: Sequence[int]) -> dict[str, tuple[str, ...]]:
    out: dict[str, tuple[str, ...]] = {}
    for role in _COLOR_ROLES:
        pid = palette_ids.get(role)
        if not pid:
            continue
        palette = get_palette(pid)
        if role == "categorical":
            if subset:
                palette = subset_palette(pid, [int(i) for i in subset])
            out[role] = tuple(palette.colors)
            continue
        if palette.kind == "qualitative":
            out[role] = tuple(palette.colors)
            continue
        cmap = to_cmap(palette)
        samples = cmap(np.linspace(0, 1, 65))
        out[role] = tuple(rgb_to_hex(row[:3]) for row in samples)
    return out


def _fingerprint(preset: Preset, constitution: Constitution,
                 palette_overrides: Mapping[str, str],
                 subset: Sequence[int],
                 font_override: Mapping[str, Sequence[str]]) -> str:
    payload = {
        "constitution": constitution.version,
        "preset": preset.id,
        "raw": preset.raw,
        "palette_overrides": dict(palette_overrides),
        "categorical_subset": list(subset),
        "font_override": {k: list(v) for k, v in font_override.items()},
    }
    blob = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _load_preset_object(preset: Any, *, custom: bool, level: EnforcementLevel) -> tuple[Preset, bool]:
    if isinstance(preset, Preset):
        obj = preset
    elif isinstance(preset, Mapping):
        if level is not EnforcementLevel.CUSTOM and not custom:
            raise DesignConfigError(
                "inline token mappings require CUSTOM enforcement; shipped presets "
                "are the only STRICT/STANDARD source"
            )
        raw = dict(preset)
        obj = Preset(
            id=str(raw.get("id", "custom")),
            name=str(raw.get("name", "Custom")),
            description=str(raw.get("description", "")),
            raw=raw,
            path=Path("<inline>"),
            extends=raw.get("extends"),
        )
        custom = True
    else:
        candidate = Path(str(preset))
        is_path = candidate.suffix in (".yaml", ".yml") or candidate.is_absolute()
        if is_path:
            if level is not EnforcementLevel.CUSTOM and not custom:
                raise DesignConfigError(
                    "custom token files require CUSTOM enforcement; STRICT/STANDARD "
                    "must use a preset listed in design-presets/manifest.yaml"
                )
            obj = load_preset(preset_path(candidate))
            custom = True
        else:
            obj = load_preset(str(preset))

    if not custom:
        shipped = {p.id for p in list_presets()}
        if obj.id not in shipped:
            raise DesignConfigError(
                f"preset {obj.id!r} is not in design-presets/manifest.yaml; "
                "an agent may not invent a preset"
            )
        if isinstance(preset, Preset):
            canonical = load_preset(obj.id)
            if obj.raw != canonical.raw:
                raise DesignConfigError(
                    f"preset object {obj.id!r} does not match the shipped YAML; "
                    "STRICT/STANDARD must consume the manifest preset, not an "
                    "invented token mapping"
                )
    return obj, custom


def load_tokens(
    preset: Any = "nature",
    *,
    level: "str | EnforcementLevel" = EnforcementLevel.STRICT,
    constitution: Constitution | None = None,
    custom: bool = False,
    palette_overrides: Mapping[str, str] | None = None,
    categorical_subset: Sequence[int] | None = None,
    font_override: Mapping[str, Sequence[str]] | None = None,
    user_request: str = "",
    override_reason: str = "",
    allow_font_fallback: bool = False,
    fallback_reason: str = "",
) -> DesignTokens:
    """Load, validate and resolve one design token set."""
    level = EnforcementLevel.parse(level)
    c = constitution or load_constitution()
    if allow_font_fallback and not str(fallback_reason).strip():
        raise DesignConfigError(
            "font fallback requires a written fallback_reason so the deviation "
            "is recorded")
    obj, custom = _load_preset_object(preset, custom=custom, level=level)
    issues: list[dict[str, str]] = []
    font_override = {k: tuple(str(x) for x in v) for k, v in (font_override or {}).items()}
    if font_override:
        if level is EnforcementLevel.STRICT:
            raise DesignConfigError(
                "STRICT fixes the faces to Comic Sans MS + Xiaolai; a user-requested "
                "font override requires STANDARD with a written request or CUSTOM"
            )
        if not str(user_request).strip():
            raise DesignConfigError(
                "a font override requires the user's explicit request in user_request"
            )
        obj = _apply_font_override(obj, font_override)

    validation = validate_preset(
        obj, c,
        require_fixed_primary=not (custom or bool(font_override) or bool(user_request)),
    )
    relaxed = custom or bool(font_override) or bool(user_request)
    for issue in validation:
        if relaxed and issue["code"] in _FALLBACK_CODES:
            issues.append({**issue, "severity": "warn",
                           "message": issue["message"] + " (custom/user-requested token set)"})
        else:
            issues.append(issue)
    failures = [x for x in issues if x["severity"] == "fail"]
    if failures:
        detail = "; ".join(x["message"] for x in failures)
        raise DesignConfigError(f"preset {obj.id!r} violates the Design Constitution: {detail}")

    font = obj.raw["font"]
    latin = tuple(str(x) for x in font.get("latin", ()))
    cjk = tuple(str(x) for x in font.get("cjk", ()))
    math = str(font.get("math", "stix"))
    fixed_latin = c.fixed_latin if not (custom or font_override or user_request) else latin[0]
    fixed_cjk = c.fixed_cjk if not (custom or font_override or user_request) else cjk[0]

    resolved_latin = _resolve_font("latin", latin, allow_fallback=allow_font_fallback)
    resolved_cjk = _resolve_font("cjk", cjk, cjk=True, allow_fallback=allow_font_fallback)
    if resolved_latin.family is None:
        raise DesignFontError(f"no usable Latin font in preset {obj.id!r}: {latin}")
    if resolved_cjk.family is None:
        raise DesignFontError(f"no usable CJK font in preset {obj.id!r}: {cjk}")

    fallback_used = False
    if normalize_family(resolved_latin.family) != normalize_family(fixed_latin):
        if level is EnforcementLevel.STRICT or not allow_font_fallback:
            raise DesignFontError(
                f"fixed Latin face {fixed_latin!r} is unavailable (resolved "
                f"{resolved_latin.family!r}); STRICT forbids silent fallback. "
                "Install the font, use STANDARD with a written fallback reason, "
                "or CUSTOM with user-supplied tokens."
            )
        fallback_used = True
        issues.append({"severity": "warn", "code": "fonts.fallback_latin",
                       "message": f"Latin fallback {resolved_latin.family!r}: {fallback_reason}"})
    if normalize_family(resolved_cjk.family) != normalize_family(fixed_cjk):
        if level is EnforcementLevel.STRICT or not allow_font_fallback:
            raise DesignFontError(
                f"fixed CJK face {fixed_cjk!r} is unavailable (resolved "
                f"{resolved_cjk.family!r}); STRICT forbids silent fallback. "
                "Install the font, use STANDARD with a written fallback reason, "
                "or CUSTOM with user-supplied tokens."
            )
        fallback_used = True
        issues.append({"severity": "warn", "code": "fonts.fallback_cjk",
                       "message": f"CJK fallback {resolved_cjk.family!r}: {fallback_reason}"})
    if resolved_cjk.glyphs_ok is False:
        message = f"CJK font {resolved_cjk.family!r} lacks glyphs: {list(resolved_cjk.glyph_missing)}"
        if level is EnforcementLevel.STRICT:
            raise DesignFontError(message)
        issues.append({"severity": "warn", "code": "fonts.cjk_glyphs", "message": message})

    latin_available = [x for x in latin if font_available(x)]
    cjk_available = [x for x in cjk if font_available(x)]
    family_kind = str(font.get("family", "sans")).lower()
    fallback_face = "DejaVu Serif" if family_kind == "serif" else "DejaVu Sans"
    rc_family = tuple(dict.fromkeys(latin_available + [fallback_face] + cjk_available))
    if not rc_family:
        raise DesignFontError(f"preset {obj.id!r} resolves no usable font family")
    sans = tuple(dict.fromkeys(latin_available + cjk_available + ["DejaVu Sans"]))
    serif = tuple(dict.fromkeys(latin_available + cjk_available + ["DejaVu Serif"]))
    allowed_families = frozenset(
        latin + cjk + (resolved_latin.family or "",) + (resolved_cjk.family or "",)
        + ("DejaVu Sans", "DejaVu Serif")  # platform glyph fallbacks added by rc
    )
    allowed_files: set[str] = set()
    for item in (resolved_latin, resolved_cjk):
        if item.path:
            allowed_files.add(item.path)
    allowed_files |= _math_files(math)
    allowed_math = frozenset(_math_families(math) + (math,))

    palette_ids = {str(k): str(v) for k, v in obj.raw.get("palette", {}).items()
                   if isinstance(v, str)}
    overrides = {str(k): str(v) for k, v in (palette_overrides or {}).items()}
    if overrides:
        if level is EnforcementLevel.STRICT:
            raise DesignConfigError(
                "STRICT does not permit palette substitution outside the preset; "
                "use STANDARD with a written override_reason or CUSTOM"
            )
        if not str(override_reason).strip():
            raise DesignConfigError(
                "palette overrides require override_reason (why the preset palette "
                "is insufficient) so the deviation is documented"
            )
        for role, pid in overrides.items():
            _validate_palette_override(role, pid, c)
            palette_ids[role] = pid

    raw_subset = categorical_subset
    if raw_subset is None:
        palette_cfg = obj.raw.get("palette", {})
        if isinstance(palette_cfg, Mapping):
            raw_subset = palette_cfg.get("categorical_subset")
    subset = tuple(int(x) for x in (raw_subset or ()))
    if subset:
        pid = palette_ids.get("categorical")
        if not pid:
            raise DesignConfigError("categorical_subset requires a categorical palette")
        palette = get_palette(pid)
        if getattr(palette, "load_error", None):
            raise DesignConfigError(f"categorical palette {pid!r} cannot be loaded")
        invalid = [i for i in subset if i < 0 or i >= len(palette.colors)]
        if invalid:
            raise DesignConfigError(
                f"categorical_subset indices {invalid} are outside palette {pid!r} "
                f"with {len(palette.colors)} colours"
            )
        max_categories = int(c.palettes.get("max_qualitative_categories", 8))
        if len(subset) > max_categories:
            raise DesignConfigError(
                f"categorical_subset has {len(subset)} colours, above the "
                f"Constitution maximum of {max_categories}"
            )

    role_colors = _role_colors(palette_ids, subset)
    if "categorical" not in role_colors:
        raise DesignConfigError(f"preset {obj.id!r} has no categorical colours")
    allowed_colors = _build_allowed_colors(role_colors, obj.raw, c)
    cmap_names: set[str] = set()
    for role, pid in palette_ids.items():
        if role == "categorical":
            continue
        cmap_names.add(pid)
        cmap_names.add(f"gsvi_{pid}")
        try:
            cmap_names.add(to_cmap(pid).name)
        except Exception:
            pass

    sizes = {key: float(font[key]) for key in
             ("base_size", "title_size", "label_size", "tick_size", "legend_size", "panel_size")}
    fonts = FontTokens(
        latin=latin,
        cjk=cjk,
        math=math,
        sizes=sizes,
        title_weight=str(font.get("title_weight", "bold")),
        label_weight=str(font.get("label_weight", "normal")),
        panel_weight=str(font.get("panel_weight", "bold")),
        resolved_latin=resolved_latin,
        resolved_cjk=resolved_cjk,
        rc_family=rc_family,
        sans=sans,
        serif=serif,
        allowed_families=allowed_families,
        allowed_files=frozenset(allowed_files),
        allowed_math_families=allowed_math,
        fallback_used=fallback_used,
        fallback_reason=fallback_reason if fallback_used else "",
    )

    return DesignTokens(
        preset=obj,
        constitution=c,
        level=level,
        fonts=fonts,
        palette_ids=palette_ids,
        palette_overrides=overrides,
        categorical_subset=subset,
        role_colors=role_colors,
        allowed_cmap_names=frozenset(cmap_names),
        allowed_color_hexes=allowed_colors,
        fingerprint=_fingerprint(obj, c, overrides, subset, font_override),
        custom=custom,
        issues=tuple(issues),
        user_font_override=font_override,
        user_request=user_request,
        override_reason=override_reason,
    )


@lru_cache(maxsize=64)
def tokens_for(preset: str = "nature", level: str = "strict") -> DesignTokens:
    """Cached convenience loader for a shipped preset at a level."""
    return load_tokens(preset, level=level)

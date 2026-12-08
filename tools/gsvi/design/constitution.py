"""The machine-readable Design Constitution.

`design-presets/constitution.yaml` is the normative rule set. Presets are
validated against it at load time; a preset that violates the Constitution is
not usable, even if its YAML is syntactically valid.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping, Sequence

import yaml

from ..palettes import get_palette
from ..paths import PRESETS_DIR

CONSTITUTION_SCHEMA = "gsvi-design-constitution/1"
CONSTITUTION_PATH = PRESETS_DIR / "constitution.yaml"

_SPINE_NAMES = {"left", "right", "top", "bottom"}


class ConstitutionError(ValueError):
    """The Constitution file is missing, unreadable or structurally invalid."""


@dataclass(frozen=True)
class Constitution:
    raw: Mapping[str, Any]
    path: Path

    def get(self, dotted: str, default: Any = None) -> Any:
        node: Any = self.raw
        for part in dotted.split("."):
            if not isinstance(node, Mapping) or part not in node:
                return default
            node = node[part]
        return node

    @property
    def version(self) -> str:
        return str(self.raw.get("version", "0"))

    @property
    def default_level(self) -> str:
        return str(self.raw.get("default_enforcement", "strict"))

    @property
    def fonts(self) -> Mapping[str, Any]:
        return self.raw["fonts"]

    @property
    def palettes(self) -> Mapping[str, Any]:
        return self.raw["palettes"]

    @property
    def colors(self) -> Mapping[str, Any]:
        return self.raw["colors"]

    @property
    def gradients(self) -> Mapping[str, Any]:
        return self.raw["gradients"]

    @property
    def layout(self) -> Mapping[str, Any]:
        return self.raw["layout"]

    @property
    def consistency(self) -> Mapping[str, Any]:
        return self.raw["consistency"]

    @property
    def enforcement(self) -> Mapping[str, Any]:
        return self.raw["enforcement"]

    @property
    def fixed_latin(self) -> str:
        return str(self.fonts.get("fixed", {}).get("latin", "Comic Sans MS"))

    @property
    def fixed_cjk(self) -> str:
        return str(self.fonts.get("fixed", {}).get("cjk", "Xiaolai"))

    @property
    def approved_latin(self) -> tuple[str, ...]:
        return tuple(str(x) for x in self.fonts.get("approved_latin", ()))

    @property
    def approved_cjk(self) -> tuple[str, ...]:
        return tuple(str(x) for x in self.fonts.get("approved_cjk", ()))

    @property
    def approved_math(self) -> tuple[str, ...]:
        return tuple(str(x) for x in self.fonts.get("approved_math", ()))

    @property
    def role_kinds(self) -> Mapping[str, Sequence[str]]:
        return self.palettes.get("role_kinds", {})

    @property
    def prohibited_palettes(self) -> tuple[str, ...]:
        return tuple(str(x) for x in self.palettes.get("prohibited_ids", ()))

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": self.raw.get("schema"),
            "version": self.version,
            "status": self.raw.get("status"),
            "default_enforcement": self.default_level,
            "path": str(self.path),
            "fixed_fonts": {"latin": self.fixed_latin, "cjk": self.fixed_cjk},
            "approved_math": list(self.approved_math),
            "prohibited_palettes": list(self.prohibited_palettes),
            "min_font_pt": self.fonts.get("min_size_pt"),
            "max_distinct_sizes": self.fonts.get("max_distinct_sizes"),
        }


def _read(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConstitutionError(
            f"Design Constitution not found at {path}; a mandatory design system "
            "cannot load without it"
        )
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ConstitutionError(f"{path}: cannot parse YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ConstitutionError(f"{path}: expected a mapping at document root")
    if data.get("schema") != CONSTITUTION_SCHEMA:
        raise ConstitutionError(
            f"{path}: schema must be {CONSTITUTION_SCHEMA!r}, got {data.get('schema')!r}"
        )
    for key in ("version", "fonts", "palettes", "colors", "gradients", "layout",
                "consistency", "enforcement"):
        if key not in data:
            raise ConstitutionError(f"{path}: missing required section {key!r}")
    for key in ("latin", "cjk"):
        if not str(data["fonts"].get("fixed", {}).get(key, "")).strip():
            raise ConstitutionError(f"{path}: fonts.fixed.{key} must be non-empty")
    for key in ("approved_latin", "approved_cjk", "approved_math"):
        values = data["fonts"].get(key)
        if not isinstance(values, list) or not values:
            raise ConstitutionError(f"{path}: fonts.{key} must be a non-empty list")
    for key in ("min_size_pt", "max_distinct_sizes", "max_family_groups",
                "hierarchy_ratio_min"):
        if key not in data["fonts"]:
            raise ConstitutionError(f"{path}: fonts.{key} is required")
    role_kinds = data["palettes"].get("role_kinds")
    if not isinstance(role_kinds, dict) or not role_kinds:
        raise ConstitutionError(f"{path}: palettes.role_kinds must be a non-empty mapping")
    for role in ("categorical", "sequential", "diverging"):
        if role not in role_kinds:
            raise ConstitutionError(f"{path}: palettes.role_kinds.{role} is required")
    if not isinstance(data["palettes"].get("required_roles"), list):
        raise ConstitutionError(f"{path}: palettes.required_roles must be a list")
    for key in ("artist_tolerance_delta_e", "raster_tolerance_delta_e",
                "max_unapproved_artist_colors"):
        if key not in data["colors"]:
            raise ConstitutionError(f"{path}: colors.{key} is required")
    if not isinstance(data["colors"].get("required_tokens"), list):
        raise ConstitutionError(f"{path}: colors.required_tokens must be a list")
    if not isinstance(data["gradients"].get("taxonomy"), list):
        raise ConstitutionError(f"{path}: gradients.taxonomy must be a list")
    for key in ("min_ink_margin_mm", "axes_area_fraction"):
        if key not in data["layout"]:
            raise ConstitutionError(f"{path}: layout.{key} is required")
    if not isinstance(data["layout"].get("panel_label"), dict):
        raise ConstitutionError(f"{path}: layout.panel_label must be a mapping")
    for key in ("require_same_preset", "require_same_fonts",
                "require_same_palette_roles", "require_same_typography",
                "require_same_background"):
        if not isinstance(data["consistency"].get(key), bool):
            raise ConstitutionError(f"{path}: consistency.{key} must be a boolean")
    for level in ("strict", "standard", "custom"):
        if level not in data["enforcement"]:
            raise ConstitutionError(f"{path}: enforcement.{level} is missing")
    if str(data.get("default_enforcement", "")).lower() not in (
            "strict", "standard", "custom"):
        raise ConstitutionError(
            f"{path}: default_enforcement must be strict, standard or custom")
    return data


@lru_cache(maxsize=4)
def _load_cached(path_str: str) -> Constitution:
    path = Path(path_str)
    return Constitution(raw=_read(path), path=path)


def load_constitution(path: str | Path | None = None) -> Constitution:
    """Load and structurally validate the Design Constitution."""
    target = Path(path) if path is not None else CONSTITUTION_PATH
    return _load_cached(str(target.resolve()))


def _issue(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def validate_preset(
    preset: Any,
    constitution: Constitution | None = None,
    *,
    require_fixed_primary: bool = True,
) -> list[dict[str, str]]:
    """Validate one preset against the Constitution.

    Returns issues with ``severity`` of ``fail`` or ``warn``. A caller that
    treats the Constitution as mandatory must raise on any ``fail``.
    """
    c = constitution or load_constitution()
    raw = getattr(preset, "raw", preset)
    preset_id = str(raw.get("id", getattr(preset, "id", "?")))
    issues: list[dict[str, str]] = []

    # ---------------------------------------------------------------- fonts
    font = raw.get("font")
    if not isinstance(font, Mapping):
        return [_issue("fail", "fonts.missing", f"{preset_id}: font section is missing")]
    latin = [str(x) for x in font.get("latin", ())]
    cjk = [str(x) for x in font.get("cjk", ())]
    if not latin:
        issues.append(_issue("fail", "fonts.latin_empty", f"{preset_id}: font.latin is empty"))
    if not cjk:
        issues.append(_issue("fail", "fonts.cjk_empty", f"{preset_id}: font.cjk is empty"))
    unknown_latin = sorted(set(latin) - set(c.approved_latin))
    unknown_cjk = sorted(set(cjk) - set(c.approved_cjk))
    if unknown_latin:
        issues.append(_issue(
            "fail", "fonts.latin_unapproved",
            f"{preset_id}: unapproved Latin families {unknown_latin}"))
    if unknown_cjk:
        issues.append(_issue(
            "fail", "fonts.cjk_unapproved",
            f"{preset_id}: unapproved CJK families {unknown_cjk}"))
    if require_fixed_primary:
        if latin and latin[0] != c.fixed_latin:
            issues.append(_issue(
                "fail", "fonts.fixed_latin",
                f"{preset_id}: primary Latin face is {latin[0]!r}, the Constitution "
                f"fixes it to {c.fixed_latin!r} unless the user explicitly requests another"))
        if cjk and cjk[0] != c.fixed_cjk:
            issues.append(_issue(
                "fail", "fonts.fixed_cjk",
                f"{preset_id}: primary CJK face is {cjk[0]!r}, the Constitution "
                f"fixes it to {c.fixed_cjk!r} unless the user explicitly requests another"))
    math = str(font.get("math", ""))
    if math and math not in c.approved_math:
        issues.append(_issue(
            "fail", "fonts.math_unapproved",
            f"{preset_id}: math fontset {math!r} is not in {list(c.approved_math)}"))

    size_keys = ("base_size", "title_size", "label_size", "tick_size",
                 "legend_size", "panel_size")
    sizes: list[float] = []
    for key in size_keys:
        value = font.get(key)
        if not isinstance(value, (int, float)) or float(value) <= 0:
            issues.append(_issue(
                "fail", "fonts.size_invalid",
                f"{preset_id}: font.{key} must be a positive number"))
            continue
        sizes.append(float(value))
        if float(value) < float(c.fonts.get("min_size_pt", 6.0)):
            issues.append(_issue(
                "fail", "fonts.below_min",
                f"{preset_id}: font.{key}={value} pt is below the "
                f"{c.fonts.get('min_size_pt')} pt minimum"))
    if sizes and len(set(sizes)) > int(c.fonts.get("max_distinct_sizes", 6)):
        issues.append(_issue(
            "fail", "fonts.too_many_sizes",
            f"{preset_id}: {len(set(sizes))} distinct sizes exceeds "
            f"{c.fonts.get('max_distinct_sizes')}"))
    if sizes and min(sizes) > 0:
        ratio = max(sizes) / min(sizes)
        if ratio < float(c.fonts.get("hierarchy_ratio_min", 1.25)):
            issues.append(_issue(
                "fail", "fonts.hierarchy",
                f"{preset_id}: largest/smallest type ratio {ratio:.2f} is below "
                f"{c.fonts.get('hierarchy_ratio_min')}"))
    panel_size = font.get("panel_size")
    panel_cfg = c.layout.get("panel_label", {})
    if isinstance(panel_size, (int, float)):
        if not (float(panel_cfg.get("min_pt", 9.0)) <= float(panel_size)
                <= float(panel_cfg.get("max_pt", 14.0))):
            issues.append(_issue(
                "fail", "fonts.panel_size",
                f"{preset_id}: panel_size={panel_size} pt outside "
                f"{panel_cfg.get('min_pt')}-{panel_cfg.get('max_pt')} pt"))
    allowed_weights = set(str(x) for x in c.fonts.get("weights", ("normal", "bold")))
    for key in ("title_weight", "label_weight", "panel_weight"):
        value = font.get(key)
        if value is not None and str(value) not in allowed_weights:
            issues.append(_issue(
                "fail", "fonts.weight_unapproved",
                f"{preset_id}: font.{key}={value!r} is not in {sorted(allowed_weights)}"))

    # ------------------------------------------------------------- palettes
    palette = raw.get("palette")
    if not isinstance(palette, Mapping):
        issues.append(_issue("fail", "palettes.missing", f"{preset_id}: palette section is missing"))
    else:
        for role in c.palettes.get("required_roles", ()):
            if not isinstance(palette.get(role), str):
                issues.append(_issue(
                    "fail", "palettes.required_role",
                    f"{preset_id}: required palette role {role!r} is missing"))
        for role, pid in palette.items():
            if not isinstance(pid, str):
                continue
            if pid in c.prohibited_palettes:
                issues.append(_issue(
                    "fail", "palettes.prohibited",
                    f"{preset_id}: palette {pid!r} is prohibited for continuous fields"))
            if role not in c.role_kinds:
                issues.append(_issue(
                    "warn", "palettes.unknown_role",
                    f"{preset_id}: palette role {role!r} is not in the Constitution"))
                continue
            try:
                kind = get_palette(pid).kind
            except Exception as exc:
                issues.append(_issue(
                    "fail", "palettes.unresolvable",
                    f"{preset_id}: palette {pid!r} cannot be loaded: {exc}"))
                continue
            allowed = [str(x) for x in c.role_kinds.get(role, ())]
            if allowed and kind not in allowed:
                issues.append(_issue(
                    "fail", "palettes.role_kind",
                    f"{preset_id}: palette {pid!r} has kind {kind!r}, role "
                    f"{role!r} requires {allowed}"))

    # -------------------------------------------------------------- figure
    figure = raw.get("figure")
    if not isinstance(figure, Mapping):
        issues.append(_issue("fail", "figure.missing", f"{preset_id}: figure section is missing"))
    else:
        for key in ("width_mm", "height_mm", "dpi"):
            value = figure.get(key)
            if not isinstance(value, (int, float)) or float(value) <= 0:
                issues.append(_issue(
                    "fail", "figure.invalid",
                    f"{preset_id}: figure.{key} must be a positive number"))
        if not str(figure.get("facecolor", "")).strip():
            issues.append(_issue(
                "fail", "figure.facecolor",
                f"{preset_id}: figure.facecolor must be explicit"))

    # ---------------------------------------------------------------- axes
    axes = raw.get("axes", {})
    if isinstance(axes, Mapping):
        spines = axes.get("spines", [])
        if spines:
            unknown = sorted(set(str(s) for s in spines) - _SPINE_NAMES)
            if unknown:
                issues.append(_issue(
                    "fail", "axes.spine_unknown",
                    f"{preset_id}: unknown spines {unknown}"))
    else:
        issues.append(_issue("fail", "axes.invalid", f"{preset_id}: axes must be a mapping"))

    # ------------------------------------------------------------- gradient
    gradient = raw.get("gradient", {})
    if isinstance(gradient, Mapping):
        strategy = gradient.get("strategy")
        taxonomy = [str(x) for x in c.gradients.get("taxonomy", ())]
        if strategy is not None and taxonomy and str(strategy) not in taxonomy:
            issues.append(_issue(
                "fail", "gradient.strategy",
                f"{preset_id}: gradient.strategy {strategy!r} is not in {taxonomy}"))
        lighten = gradient.get("lighten")
        if lighten is not None and not (isinstance(lighten, (int, float)) and 0 <= float(lighten) <= 1):
            issues.append(_issue(
                "fail", "gradient.lighten",
                f"{preset_id}: gradient.lighten must be in [0, 1]"))
        alpha = gradient.get("alpha_range")
        if alpha is not None:
            if (not isinstance(alpha, (list, tuple)) or len(alpha) != 2
                    or not all(isinstance(x, (int, float)) for x in alpha)
                    or not (0 <= float(alpha[0]) <= float(alpha[1]) <= 1)):
                issues.append(_issue(
                    "fail", "gradient.alpha_range",
                    f"{preset_id}: gradient.alpha_range must be two ascending values in [0, 1]"))
    else:
        issues.append(_issue("fail", "gradient.invalid", f"{preset_id}: gradient must be a mapping"))

    # --------------------------------------------------------------- colors
    for path in c.colors.get("required_tokens", ()):
        node: Any = raw
        ok = True
        for part in str(path).split("."):
            if not isinstance(node, Mapping) or part not in node:
                ok = False
                break
            node = node[part]
        if not ok:
            issues.append(_issue(
                "fail", "colors.token_missing",
                f"{preset_id}: required token {path!r} is missing"))

    # --------------------------------------------------------------- panels
    panels = raw.get("panels", {})
    if isinstance(panels, Mapping):
        position = panels.get("label_position")
        if position is not None and (not isinstance(position, (list, tuple)) or len(position) != 2):
            issues.append(_issue(
                "fail", "panels.position",
                f"{preset_id}: panels.label_position must be [x, y]"))

    # ----------------------------------------------------------- matplotlib rc
    matplotlib_block = raw.get("matplotlib", {})
    if not isinstance(matplotlib_block, Mapping):
        issues.append(_issue("fail", "rc.invalid",
                             f"{preset_id}: matplotlib must be a mapping"))
    else:
        rc = matplotlib_block.get("rc", {})
        if not isinstance(rc, Mapping):
            issues.append(_issue("fail", "rc.invalid",
                                 f"{preset_id}: matplotlib.rc must be a mapping"))
        else:
            if require_fixed_primary:
                approved_families = (set(c.approved_latin) | set(c.approved_cjk)
                                     | set(c.approved_math)
                                     | {"DejaVu Sans", "DejaVu Serif"})
                for key in ("font.family", "font.sans-serif", "font.serif"):
                    value = rc.get(key)
                    if value is None:
                        continue
                    families = [value] if isinstance(value, str) else list(value)
                    bad = [str(x) for x in families if str(x) not in approved_families]
                    if bad:
                        issues.append(_issue(
                            "fail", "rc.font_family",
                            f"{preset_id}: matplotlib.rc {key} contains "
                            f"unapproved families {bad}"))
            cmap = rc.get("image.cmap")
            if cmap is not None and str(cmap) in c.prohibited_palettes:
                issues.append(_issue(
                    "fail", "rc.prohibited_cmap",
                    f"{preset_id}: matplotlib.rc image.cmap={cmap!r} is prohibited"))
            if rc.get("savefig.transparent") is True:
                issues.append(_issue(
                    "fail", "rc.transparent",
                    f"{preset_id}: matplotlib.rc must not enable transparent output"))
            figure = raw.get("figure", {})
            axes = raw.get("axes", {})
            expected_colors = {}
            if isinstance(figure, Mapping) and figure.get("facecolor"):
                expected_colors["figure.facecolor"] = figure["facecolor"]
                expected_colors.setdefault("savefig.facecolor", figure["facecolor"])
            if isinstance(axes, Mapping):
                expected_colors["axes.facecolor"] = axes.get(
                    "facecolor", figure.get("facecolor") if isinstance(figure, Mapping) else None)
            for key, expected in expected_colors.items():
                if key in rc and expected is not None and str(rc[key]) != str(expected):
                    issues.append(_issue(
                        "fail", "rc.background",
                        f"{preset_id}: matplotlib.rc {key}={rc[key]!r} disagrees "
                        f"with the preset facecolor {expected!r}"))
    return issues


def verify_all_presets(constitution: Constitution | None = None) -> dict[str, Any]:
    """Validate every shipped preset and return a structured report."""
    from ..presets import list_presets

    c = constitution or load_constitution()
    rows = []
    for preset in list_presets():
        issues = validate_preset(preset, c)
        failures = [row for row in issues if row["severity"] == "fail"]
        rows.append({
            "preset": preset.id,
            "status": "FAIL" if failures else ("CONDITIONAL_PASS" if issues else "PASS"),
            "issues": issues,
        })
    verdict = "FAIL" if any(row["status"] == "FAIL" for row in rows) else (
        "CONDITIONAL_PASS" if any(row["status"] == "CONDITIONAL_PASS" for row in rows)
        else "PASS")
    return {
        "constitution": c.as_dict(),
        "verdict": verdict,
        "presets": rows,
    }

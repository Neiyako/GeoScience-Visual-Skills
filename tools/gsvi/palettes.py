"""Palette catalog loading, colormap construction and accessibility analysis.

Design rules implemented here (see skills/color-intelligence/references):
* never interpolate categorical colours into a gradient;
* sequential/density palettes must be readable in lightness order;
* diverging palettes need a meaningful midpoint and monotonic arms;
* cyclic palettes must close seamlessly;
* terrain palettes are exempt from sequential lightness rules by design.

The analyser reports evidence, not a decorative score. Verdicts use the
project-wide vocabulary: PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
import yaml

from .colorspace import (
    contrast_ratio,
    cvd_simulate,
    delta_e76,
    hex_to_rgb,
    is_hex_color,
    rgb_to_hex,
    rgb_to_lab,
)
from .paths import PALETTE_CATALOG

PALETTE_KINDS = ("sequential", "diverging", "qualitative", "cyclic", "terrain", "density")
_PROVIDER_LIBS = ("matplotlib", "cmcrameri", "cmocean", "colorcet")
_REGISTRY: dict[str, str] | None = None


@dataclass(frozen=True)
class Palette:
    id: str
    name: str
    kind: str
    colors: tuple[str, ...]
    source: Mapping[str, Any] = field(default_factory=dict)
    provider: Mapping[str, str] | None = None
    tags: tuple[str, ...] = ()
    background: str = "light"
    notes: str = ""
    load_error: str = ""

    @property
    def n(self) -> int:
        return len(self.colors)

    @property
    def is_provider(self) -> bool:
        return self.provider is not None


def _provider_cmap(provider: Mapping[str, str]):
    lib = provider.get("library", "")
    name = provider.get("name", "")
    if not lib or not name:
        raise ValueError("provider requires 'library' and 'name'")
    if lib == "matplotlib":
        import matplotlib

        return matplotlib.colormaps[name]
    if lib == "cmcrameri":
        from cmcrameri import cm as _cm

        return getattr(_cm, name)
    if lib == "cmocean":
        from cmocean import cm as _cm

        return getattr(_cm, name)
    if lib == "colorcet":
        import colorcet

        return colorcet.cm[name]
    raise ValueError(f"unsupported provider library: {lib!r}")


def _sample_provider(provider: Mapping[str, str], kind: str) -> tuple[str, ...]:
    cmap = _provider_cmap(provider)
    if kind == "qualitative":
        n = int(getattr(cmap, "N", 8))
    else:
        n = 33
    xs = np.linspace(0.0, 1.0, n)
    return tuple(rgb_to_hex(cmap(float(x))[:3]) for x in xs)


def _read_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at document root")
    return data


@lru_cache(maxsize=8)
def _load_catalog_cached(path_str: str) -> dict[str, Palette]:
    path = Path(path_str)
    data = _read_yaml(path)
    entries = data.get("palettes")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{path}: 'palettes' must be a non-empty list")

    catalog: dict[str, Palette] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError(f"{path}: palette entry must be a mapping")
        pid = str(entry.get("id", "")).strip()
        if not pid:
            raise ValueError(f"{path}: palette without id")
        if pid in catalog:
            raise ValueError(f"{path}: duplicate palette id {pid!r}")
        kind = str(entry.get("kind", "")).strip()
        if kind not in PALETTE_KINDS:
            raise ValueError(f"{pid}: kind must be one of {PALETTE_KINDS}")

        provider = entry.get("provider")
        colors: tuple[str, ...] = tuple(entry.get("colors") or ())
        load_error = ""
        if provider:
            try:
                colors = _sample_provider(provider, kind)
            except Exception as exc:  # missing optional dependency is data, not a crash
                colors = ()
                load_error = f"{type(exc).__name__}: {exc}"
        elif not colors:
            raise ValueError(f"{pid}: needs either colors or provider")
        else:
            for color in colors:
                if not is_hex_color(str(color)):
                    raise ValueError(f"{pid}: invalid hex colour {color!r}")

        if not load_error and len(colors) < 2:
            raise ValueError(f"{pid}: needs at least two colours")

        catalog[pid] = Palette(
            id=pid,
            name=str(entry.get("name", pid)),
            kind=kind,
            colors=colors,
            source=entry.get("source") or {},
            provider=provider,
            tags=tuple(entry.get("tags") or ()),
            background=str(entry.get("background", "light")),
            notes=str(entry.get("notes", "")),
            load_error=load_error,
        )
    return catalog


def load_catalog(path: str | Path | None = None, force: bool = False) -> dict[str, Palette]:
    """Load and validate the palette catalog (cached)."""
    if force:
        _load_catalog_cached.cache_clear()
    resolved = Path(path or PALETTE_CATALOG).resolve()
    return dict(_load_catalog_cached(str(resolved)))


def list_palettes(
    kind: str | None = None, tag: str | None = None, available_only: bool = False
) -> list[Palette]:
    palettes = list(load_catalog().values())
    if kind:
        palettes = [p for p in palettes if p.kind == kind]
    if tag:
        palettes = [p for p in palettes if tag in p.tags]
    if available_only:
        palettes = [p for p in palettes if not p.load_error]
    return palettes


def get_palette(id_or_palette: str | Palette) -> Palette:
    if isinstance(id_or_palette, Palette):
        return id_or_palette
    catalog = load_catalog()
    try:
        return catalog[id_or_palette]
    except KeyError as exc:
        raise KeyError(
            f"unknown palette {id_or_palette!r}; available: {', '.join(sorted(catalog))}"
        ) from exc


def subset_palette(id_or_palette: str | Palette, indices: Iterable[int], name: str | None = None) -> Palette:
    """Return an explicit subset of a qualitative palette.

    Useful for 4-6 group figures drawn from a 10-12 colour reference set.
    Indices are zero-based; order is preserved.
    """
    pal = get_palette(id_or_palette)
    if pal.kind != "qualitative":
        raise ValueError(f"{pal.id!r} is {pal.kind}; subset_palette is for qualitative sets")
    picked = []
    for index in indices:
        if not 0 <= int(index) < pal.n:
            raise IndexError(f"{pal.id}: index {index} outside 0..{pal.n - 1}")
        picked.append(pal.colors[int(index)])
    return Palette(
        id=name or f"{pal.id}-subset",
        name=name or f"{pal.name} (subset)",
        kind="qualitative",
        colors=tuple(picked),
        source=pal.source,
        tags=pal.tags + ("subset",),
        background=pal.background,
        notes=f"Subset {list(indices)} of {pal.id}.",
    )


def to_cmap(id_or_palette: str | Palette, name: str | None = None, listed: bool | None = None):
    """Build a Matplotlib colormap.

    Qualitative palettes become a ListedColormap by default: interpolating
    categories would invent colours that encode nothing.
    """
    from matplotlib.colors import LinearSegmentedColormap, ListedColormap

    pal = get_palette(id_or_palette)
    cmap_name = name or pal.id
    if pal.provider:
        try:
            cmap = _provider_cmap(pal.provider).copy()
        except Exception as exc:
            raise RuntimeError(
                f"palette {pal.id!r} needs optional provider "
                f"{pal.provider.get('library')!r}: {exc}"
            ) from exc
        cmap.name = cmap_name
        return cmap
    if not pal.colors:
        raise RuntimeError(f"palette {pal.id!r} has no usable colours: {pal.load_error}")

    want_listed = (pal.kind == "qualitative") if listed is None else listed
    if want_listed:
        return ListedColormap(list(pal.colors), name=cmap_name, N=len(pal.colors))
    colors = list(pal.colors)
    if pal.kind == "cyclic" and colors[0].lower() != colors[-1].lower():
        colors.append(colors[0])
    return LinearSegmentedColormap.from_list(cmap_name, colors, N=256)


def register_colormaps(prefix: str = "gsvi_", force: bool = True) -> dict[str, str]:
    """Register every catalog palette in Matplotlib under ``<prefix><id>``.

    Registration is cached per prefix: repeated preset loads must not spray
    "Overwriting the cmap" warnings or re-register on every figure.
    """
    import matplotlib

    global _REGISTRY
    if prefix == "gsvi_" and _REGISTRY is not None:
        return dict(_REGISTRY)

    registry: dict[str, str] = {}
    for pal in load_catalog().values():
        if pal.load_error:
            continue
        try:
            cmap = to_cmap(pal, name=f"{prefix}{pal.id}")
            matplotlib.colormaps.register(cmap, force=force)
            registry[pal.id] = cmap.name
        except Exception:
            continue
    if prefix == "gsvi_":
        _REGISTRY = dict(registry)
    return registry


def _sample_colors(pal: Palette, n: int = 16) -> np.ndarray:
    """Evenly spaced RGB samples, closing the loop for cyclic palettes."""
    cmap = to_cmap(pal)
    if pal.kind == "qualitative":
        rgb = np.array([hex_to_rgb(c) for c in pal.colors])
        return rgb
    if pal.kind == "cyclic":
        xs = np.linspace(0.0, 1.0, n, endpoint=False)
    else:
        xs = np.linspace(0.0, 1.0, n)
    rgb = np.asarray([cmap(float(x))[:3] for x in xs], dtype=float)
    if pal.kind == "cyclic":
        rgb = np.vstack([rgb, rgb[0]])
    return rgb


def _step_metrics(lab: np.ndarray) -> dict[str, float]:
    steps = delta_e76(lab[:-1], lab[1:])
    if steps.size == 0:
        return {"min": 0.0, "median": 0.0, "max": 0.0, "cv": 0.0}
    median = float(np.median(steps))
    cv = float(np.std(steps) / median) if median > 1e-9 else float("inf")
    return {
        "min": float(np.min(steps)),
        "median": median,
        "max": float(np.max(steps)),
        "cv": cv,
    }


def _monotonic_fraction(values: np.ndarray) -> float:
    diffs = np.diff(values)
    if diffs.size == 0:
        return 1.0
    direction = float(np.sign(np.sum(diffs)))
    if direction == 0:
        return 0.0
    return float(np.mean(np.sign(diffs) == direction))


def _issue(severity: str, code: str, message: str) -> dict[str, str]:
    return {"severity": severity, "code": code, "message": message}


def analyze(id_or_palette: str | Palette, n_steps: int = 16) -> dict[str, Any]:
    """Compute accessibility and integrity metrics for one palette.

    Returns a dict with metrics, issues and a project-vocabulary verdict.
    Thresholds are documented in skills/color-intelligence/references/accessibility.md.
    """
    pal = get_palette(id_or_palette)
    if pal.load_error:
        return {
            "id": pal.id,
            "name": pal.name,
            "kind": pal.kind,
            "verdict": "INSUFFICIENT_EVIDENCE",
            "issues": [
                _issue("fail", "provider-unavailable", f"palette provider failed: {pal.load_error}")
            ],
            "metrics": {},
        }

    rgb = _sample_colors(pal, n=n_steps)
    lab = rgb_to_lab(rgb)
    L = lab[:, 0]
    steps = _step_metrics(lab)
    dL = np.diff(L)

    cvd_rgb = cvd_simulate(rgb, "deuteranopia")
    cvd_lab = rgb_to_lab(cvd_rgb)
    cvd_steps = _step_metrics(cvd_lab)
    prot_lab = rgb_to_lab(cvd_simulate(rgb, "protanopia"))
    prot_steps = _step_metrics(prot_lab)

    white = np.array([1.0, 1.0, 1.0])
    black = np.array([0.0, 0.0, 0.0])
    metrics: dict[str, Any] = {
        "colors": pal.n,
        "sampled_steps": int(max(len(rgb) - 1, 0)),
        "lightness_range": float(L.max() - L.min()),
        "lightness_start": float(L[0]),
        "lightness_end": float(L[-1]),
        "step_de76": steps,
        "step_de76_cvd": cvd_steps,
        "step_de76_protan": prot_steps,
        "min_grayscale_dl": float(np.min(np.abs(dL))) if dL.size else 0.0,
        "contrast_white_start": float(contrast_ratio(rgb[0], white)),
        "contrast_white_end": float(contrast_ratio(rgb[-1], white)),
        "contrast_black_start": float(contrast_ratio(rgb[0], black)),
        "contrast_black_end": float(contrast_ratio(rgb[-1], black)),
    }
    issues: list[dict[str, str]] = []

    if pal.kind in ("sequential", "density"):
        mono = _monotonic_fraction(L)
        metrics["lightness_monotonic_fraction"] = mono
        if mono < 0.65:
            issues.append(_issue("fail", "lightness-order", f"lightness order breaks ({mono:.0%} monotonic)"))
        elif mono < 0.85:
            issues.append(_issue("warn", "lightness-order", f"lightness order is uneven ({mono:.0%} monotonic)"))
        if metrics["lightness_range"] < 10:
            issues.append(_issue("fail", "lightness-range", f"lightness range is only {metrics['lightness_range']:.1f} L*"))
        elif metrics["lightness_range"] < 25:
            issues.append(_issue("warn", "lightness-range", f"weak lightness range ({metrics['lightness_range']:.1f} L*)"))
        if steps["min"] < 0.5:
            issues.append(_issue("fail", "flat-steps", "one or more adjacent steps collapse (dE76 < 0.5)"))
        elif steps["min"] < 1.5:
            issues.append(_issue("warn", "flat-steps", f"minimum adjacent step is small (dE76={steps['min']:.2f})"))
        if cvd_steps["min"] < 0.8:
            issues.append(_issue("fail", "cvd-steps", "deuteranopia collapses adjacent steps"))
        elif cvd_steps["min"] < 2.0:
            issues.append(_issue("warn", "cvd-steps", f"small CVD step (dE76={cvd_steps['min']:.2f})"))
        if metrics["min_grayscale_dl"] < 1.0:
            issues.append(_issue("warn", "grayscale", "adjacent colours nearly equal in L*"))

    elif pal.kind == "diverging":
        mid = len(L) // 2
        left = float(np.mean(np.sign(dL[:mid]) == np.sign(dL[0]))) if mid > 1 else 1.0
        right = float(np.mean(np.sign(dL[mid:]) == np.sign(dL[mid]))) if mid < len(dL) else 1.0
        arm = min(left, right)
        metrics["arm_monotonic_fraction"] = arm
        metrics["midpoint_lightness"] = float(L[mid])
        metrics["midpoint_chroma"] = float(np.hypot(lab[mid, 1], lab[mid, 2]))
        metrics["midpoint_lighter_than_ends"] = bool(L[mid] > max(L[0], L[-1]) + 3)
        if arm < 0.5:
            issues.append(_issue("fail", "diverging-arms", f"diverging arms are not monotonic ({arm:.0%})"))
        elif arm < 0.8:
            issues.append(_issue("warn", "diverging-arms", f"diverging arms are uneven ({arm:.0%})"))
        if not metrics["midpoint_lighter_than_ends"]:
            issues.append(_issue("warn", "diverging-midpoint", "midpoint is not lighter than both ends"))
        if metrics["midpoint_chroma"] > 25:
            issues.append(_issue("warn", "diverging-chroma", "midpoint is strongly chromatic; zero may not read as neutral"))
        if cvd_steps["min"] < 0.8:
            issues.append(_issue("fail", "cvd-steps", "deuteranopia collapses adjacent steps"))
        elif cvd_steps["min"] < 1.5:
            issues.append(_issue("warn", "cvd-steps", f"small CVD step (dE76={cvd_steps['min']:.2f})"))

    elif pal.kind == "qualitative":
        colors = rgb
        pairs = list(combinations(range(len(colors)), 2))
        if len(colors) > 10:
            issues.append(_issue("warn", "too-many-categories", f"{len(colors)} categories is too many to distinguish reliably"))
        if pairs:
            pair_de = np.array([delta_e76(lab[i], lab[j]) for i, j in pairs])
            pair_cvd = np.array([delta_e76(cvd_lab[i], cvd_lab[j]) for i, j in pairs])
            pair_gray = np.array([abs(L[i] - L[j]) for i, j in pairs])
            i_min = int(np.argmin(pair_de))
            metrics.update(
                {
                    "pairwise_de76_min": float(pair_de.min()),
                    "pairwise_de76_median": float(np.median(pair_de)),
                    "pairwise_cvd_min": float(pair_cvd.min()),
                    "pairwise_grayscale_dl_min": float(pair_gray.min()),
                    "closest_pair": [pal.colors[pairs[i_min][0]], pal.colors[pairs[i_min][1]]],
                }
            )
            if pair_de.min() < 5:
                issues.append(_issue("fail", "category-contrast", "two categories are nearly the same colour"))
            elif pair_de.min() < 10:
                issues.append(_issue("warn", "category-contrast", f"lowest categorical contrast is dE76={pair_de.min():.1f}"))
            if pair_cvd.min() < 3:
                issues.append(_issue("fail", "cvd-categories", "two categories collapse under deuteranopia"))
            elif pair_cvd.min() < 6:
                issues.append(_issue("warn", "cvd-categories", f"lowest CVD contrast is dE76={pair_cvd.min():.1f}"))
            if pair_gray.min() < 0.5:
                issues.append(_issue("fail", "grayscale-categories", "two categories have identical lightness"))
            elif pair_gray.min() < 3:
                issues.append(_issue("warn", "grayscale-categories",
                                     f"low grayscale separation (L*={pair_gray.min():.1f}); label categories or add texture"))

    elif pal.kind == "cyclic":
        seam = float(delta_e76(lab[-1], lab[0]))
        metrics["seam_de76"] = seam
        metrics["step_cv"] = steps["cv"]
        if seam > 4:
            issues.append(_issue("warn", "cyclic-seam", f"seam jump is dE76={seam:.1f}"))
        if steps["cv"] > 0.6:
            issues.append(_issue("warn", "cyclic-speed", f"perceptual speed is uneven (CV={steps['cv']:.2f})"))
        if metrics["lightness_range"] > 40:
            issues.append(_issue("warn", "cyclic-lightness", "large lightness range may imply an ordering that does not exist"))

    elif pal.kind == "terrain":
        metrics["sequential_rules"] = "exempt"
        if metrics["lightness_range"] < 20:
            issues.append(_issue("warn", "terrain-range", "terrain palette has little relief contrast"))
        if steps["min"] < 0.5:
            issues.append(_issue("warn", "terrain-flat", "some terrain steps are nearly identical"))

    fails = sum(i["severity"] == "fail" for i in issues)
    warns = sum(i["severity"] == "warn" for i in issues)
    verdict = "FAIL" if fails else ("CONDITIONAL_PASS" if warns else "PASS")
    return {
        "id": pal.id,
        "name": pal.name,
        "kind": pal.kind,
        "verdict": verdict,
        "issues": issues,
        "metrics": metrics,
    }


def analyze_all(kind: str | None = None) -> list[dict[str, Any]]:
    return [analyze(p) for p in list_palettes(kind=kind)]


def summary_table(palettes: Iterable[Palette] | None = None) -> list[dict[str, Any]]:
    rows = []
    for pal in palettes or list_palettes():
        result = analyze(pal)
        rows.append(
            {
                "id": pal.id,
                "name": pal.name,
                "kind": pal.kind,
                "verdict": result["verdict"],
                "issues": len(result["issues"]),
                "source": (pal.source or {}).get("type", ""),
            }
        )
    return rows

"""Palette preview sheets: original, deuteranopia and greyscale strips."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

import numpy as np


def _strip_rgb(palette, n: int = 256) -> np.ndarray:
    from .colorspace import hex_to_rgb
    from .palettes import to_cmap

    if palette.load_error:
        return np.ones((1, 8, 3)) * 0.9
    if palette.kind == "qualitative":
        rgb = np.array([hex_to_rgb(c) for c in palette.colors])
        return np.repeat(rgb[:, None, :], 8, axis=1)
    cmap = to_cmap(palette)
    xs = np.linspace(0, 1, n)
    return np.array([cmap(float(x))[:3] for x in xs]).reshape(1, n, 3)


def render_palette_preview(
    path: str | Path,
    palettes: Sequence[str] | None = None,
    kind: str | None = None,
    preset: str = "nature",
) -> list[dict]:
    """Render a three-strip accessibility sheet and return analysis dicts."""
    import matplotlib.pyplot as plt

    from .colorspace import cvd_simulate
    from .palettes import analyze, get_palette, list_palettes
    from .presets import matplotlib_rc

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if palettes:
        selected = [get_palette(pid) for pid in palettes]
    else:
        selected = list_palettes(kind=kind)
    if not selected:
        raise ValueError("no palettes selected")

    analyses = [analyze(p) for p in selected]
    row_mm = 9.5
    height_mm = max(70.0, 14.0 + row_mm * len(selected))
    width_mm = 180
    rc = matplotlib_rc(preset)
    rc["figure.constrained_layout.use"] = False
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(width_mm / 25.4, height_mm / 25.4))
        fig.set_layout_engine("none")
        top = (height_mm - 16.0) / height_mm
        bottom = 5.0 / height_mm
        row_h = (top - bottom) / len(selected)
        fig.text(0.01, (height_mm - 2.5) / height_mm,
                 "GSVI palette preview — original / deuteranopia / greyscale",
                 fontsize=8.5, fontweight="bold", va="top")
        fig.text(0.01, (height_mm - 6.5) / height_mm,
                 "Verdicts are measured, not decorative. Light members are fills, not lines.",
                 fontsize=5.5, color="#666666", va="top")
        for label, x in (("original", 0.30), ("deuteranopia", 0.575), ("greyscale", 0.795)):
            fig.text(x, (height_mm - 12.5) / height_mm, label, fontsize=5.5,
                     color="#444444", va="bottom")

        for i, (pal, result) in enumerate(zip(selected, analyses)):
            y = top - (i + 1) * row_h
            rgb = _strip_rgb(pal)
            cvd = cvd_simulate(rgb.reshape(-1, 3), "deuteranopia").reshape(rgb.shape)
            from .colorspace import rgb_to_lab

            gray = rgb_to_lab(rgb)[..., 0] / 100.0
            gray = np.repeat(gray[..., None], 3, axis=-1)
            rgb = np.clip(rgb, 0.0, 1.0)
            cvd = np.clip(cvd, 0.0, 1.0)
            gray = np.clip(gray, 0.0, 1.0)

            label_ax = fig.add_axes([0.01, y, 0.27, row_h * 0.86])
            label_ax.set_axis_off()
            verdict_color = {"PASS": "#2e7d32", "CONDITIONAL_PASS": "#b26a00",
                             "FAIL": "#b3261e", "INSUFFICIENT_EVIDENCE": "#666666"}.get(
                result["verdict"], "#444444")
            label_ax.text(0, 0.62, pal.id, fontsize=7, fontweight="bold", va="center")
            label_ax.text(0, 0.28, f"{pal.kind} · {result['verdict']}",
                          fontsize=6, color=verdict_color, va="center")
            if pal.load_error:
                label_ax.text(0, 0.05, "provider unavailable", fontsize=5.5, color="#b3261e",
                              va="center")

            for x0, data in ((0.30, rgb), (0.575, cvd), (0.795, gray)):
                ax = fig.add_axes([x0, y, 0.245, row_h * 0.72])
                ax.imshow(data, aspect="auto", interpolation="nearest")
                ax.set_xticks([])
                ax.set_yticks([])
                for spine in ax.spines.values():
                    spine.set_visible(True)
                    spine.set_linewidth(0.3)
                    spine.set_color("#cccccc")
        fig.savefig(path, dpi=300, bbox_inches=None)
        plt.close(fig)
    return analyses


def render_catalog_overview(out_dir: str | Path, preset: str = "nature") -> dict[str, Path]:
    """Render one preview per palette kind, plus a combined sheet."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    from .palettes import PALETTE_KINDS

    paths = {}
    for kind in PALETTE_KINDS:
        target = out_dir / f"palette-preview-{kind}.png"
        render_palette_preview(target, kind=kind, preset=preset)
        paths[kind] = target
    all_path = out_dir / "palette-preview-all.png"
    render_palette_preview(all_path, preset=preset)
    paths["all"] = all_path
    return paths

"""Horizontal gradient bar chart: treatment response across three arms.

Chart     : sorted horizontal bars with a within-mark gradient, 95% CI error
            bars, deterministic jittered observations and a control-mean rule.
Data      : synthetic, ``gsvi.data.experiment_groups(n_per=60)`` (seed 101).
Preset    : journal-reference (journal-soft subset [0, 1, 3], discrete hues).
Outputs   : examples/statistical/output/01_gradient_bar.png / .pdf (+ QA and
            metadata sidecars).
Run       : ``.venv/bin/python examples/statistical/01_gradient_bar.py``
            from the project root.

Colour is intentionally categorical: each arm keeps one journal-soft hue and
the light-to-solid ramp inside a bar is only within-mark shading of that bar's
own value. The qualitative subset is never interpolated into a continuous
rainbow, so no colourbar is needed; the y tick labels direct-label the arms.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb

from gsvi.data import experiment_groups
from gsvi.gradients import gradient_barh
from gsvi.palettes import subset_palette, to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

PRESET = "journal-reference"
OUT = ROOT / "examples/statistical/output"
STEM = OUT / "01_gradient_bar"


def _summarise(df):
    """Per-arm mean and 95% CI (1.96 * SEM), keyed by arm name."""
    stats, order = {}, []
    for name, sub in df.groupby("group", sort=False):
        values = sub["response"].to_numpy(dtype=float)
        mean = float(values.mean())
        ci = float(1.96 * values.std(ddof=1) / np.sqrt(values.size))
        order.append(name)
        stats[name] = {"values": values, "mean": mean, "ci": ci}
    return stats, order


def main() -> dict:
    df = experiment_groups(n_per=60)
    stats, arm_order = _summarise(df)
    control_mean = stats["Control"]["mean"]
    shown = sorted(arm_order, key=lambda name: stats[name]["mean"])
    means = np.array([stats[name]["mean"] for name in shown])
    cis = np.array([stats[name]["ci"] for name in shown])

    # Discrete journal-soft subset -> ListedColormap (no interpolation into a
    # rainbow). The three distinct, ordered means fall in three separate bins,
    # so each arm keeps exactly one hue and colour marks category, not a ramp.
    arm_cmap = to_cmap(subset_palette("journal-soft", [0, 1, 3]))

    with plt.rc_context(matplotlib_rc(PRESET)):
        # 160 x 100 mm is airy for three bars; use a compact explicit canvas.
        fig, ax = plt.subplots(figsize=(130 / 25.4, 78 / 25.4))
        ypos = np.arange(len(shown), dtype=float)
        rng = np.random.default_rng(2024)

        gradient_barh(
            ax, ypos, means, height=0.72, left=0.0, cmap=arm_cmap,
            lighten=0.38, alpha=0.95, edgecolor="none", linewidth=0.0,
            zorder=2,
        )

        # Raw observations with deterministic vertical jitter inside each bar.
        # The dot hue matches its bar (sorted means map to bins 0..2).
        for i, (y, name) in enumerate(zip(ypos, shown)):
            s = stats[name]
            jitter = rng.uniform(-0.29, 0.29, size=s["values"].size)
            dot = np.clip(np.asarray(to_rgb(arm_cmap.colors[i])) * 0.55, 0.0, 1.0)
            ax.scatter(s["values"], y + jitter, s=5.5, color=dot, alpha=0.50,
                       linewidths=0, zorder=4)

        # 95% CI error bars at each bar end.
        ax.errorbar(means, ypos, xerr=cis, fmt="none", ecolor="#2b2b2b",
                    elinewidth=0.8, capsize=2.0, capthick=0.8, zorder=5)

        # Subtle reference at the control mean.
        ax.axvline(control_mean, color="#8c8c8c", linewidth=0.7,
                   linestyle=(0, (1, 2)), zorder=1)
        ax.text(control_mean, 0.985, "  control mean",
                transform=ax.get_xaxis_transform(), ha="left", va="top",
                fontsize=7, color="#8c8c8c", zorder=6)

        # Direct mean labels just above each bar end.
        for y, name in zip(ypos, shown):
            s = stats[name]
            ax.text(s["mean"] + 0.25, y + 0.42, f'{s["mean"]:.1f}',
                    ha="left", va="bottom", fontsize=7, color="#1a1a1a",
                    zorder=6)

        ax.set_yticks(ypos)
        ax.set_yticklabels(shown)
        ax.set_ylim(-0.62, 2.72)
        ax.set_xlim(0.0, float(np.max(means + cis)) * 1.22)
        ax.set_xlabel("Response (a.u.)")
        ax.set_ylabel("Group")
        ax.set_title("Treatment response across groups")
        ax.spines["right"].set_visible(False)
        ax.spines["top"].set_visible(False)

        meta = {
            "title": "Treatment response across groups",
            "subject": "Gradient bars, 95% CI and raw observations",
            "keywords": "gradient bar, experiment, confidence interval, journal-soft",
            "data": {
                "synthetic": True,
                "generator": "experiment_groups",
                "n_per": 60,
                "seed": 101,
                "jitter_seed": 2024,
                "palette": {"id": "journal-soft", "subset": [0, 1, 3]},
            },
            "script": str(Path(__file__)),
        }
        result = save_figure(fig, STEM, preset=PRESET,
                             formats=("png", "pdf"), meta=meta)
        plt.close(fig)
    return result


if __name__ == "__main__":
    out = main()
    print("wrote:", ", ".join(out["files"]))
    print("QA:", out["qa"]["verdict"], out["qa"]["counts"])

"""Raincloud-style distribution comparison with gradient violins.

Chart: gradient violin + slim white boxplot + deterministic jittered points.
Data:  gsvi.data.experiment_groups(n_per=60, seed=101) — synthetic, three arms.
Preset: journal-reference (journal-soft subset [0, 1, 3], 130 x 80 mm).
Outputs: examples/statistical/output/04_gradient_violin.{png,pdf}
         plus .qa.json and .meta.json sidecars.
Run:   .venv/bin/python examples/statistical/04_gradient_violin.py
"""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from gsvi.data import experiment_groups
from gsvi.gradients import gradient_violin
from gsvi.palettes import subset_palette
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
STEM = OUT / "04_gradient_violin"
PRESET = "journal-reference"
SEED = 20261204
INK = "#333333"


def main() -> dict:
    df = experiment_groups(n_per=60)
    arms = ["Control", "Treatment A", "Treatment B"]
    datasets = [df.loc[df["group"] == arm, "response"].to_numpy() for arm in arms]
    colors = list(subset_palette("journal-soft", [0, 1, 3]).colors)

    positions = np.arange(1, len(arms) + 1)
    violin_x = positions - 0.18
    box_x = positions + 0.15
    point_x = positions + 0.35

    rng = np.random.default_rng(SEED)
    jitter = rng.uniform(-0.085, 0.085, size=sum(len(d) for d in datasets))

    fig, ax = plt.subplots(figsize=(130 / 25.4, 80 / 25.4))

    gradient_violin(
        ax,
        datasets,
        positions=violin_x,
        width=0.50,
        colors=colors,
        outline=INK,
        outline_width=0.5,
        alpha=0.95,
        zorder=2,
    )

    ax.boxplot(
        datasets,
        positions=box_x,
        widths=0.10,
        patch_artist=True,
        showfliers=False,
        whis=1.5,
        manage_ticks=False,
        medianprops={"linewidth": 0},
        boxprops={"facecolor": "white", "edgecolor": INK, "linewidth": 0.5},
        whiskerprops={"color": INK, "linewidth": 0.5},
        capprops={"color": INK, "linewidth": 0.5},
        zorder=4,
    )

    for i, values in enumerate(datasets):
        offset = sum(len(d) for d in datasets[:i])
        ax.scatter(
            point_x[i] + jitter[offset : offset + len(values)],
            values,
            s=6,
            color=colors[i],
            alpha=0.85,
            linewidths=0,
            zorder=5,
        )
        ax.plot(
            box_x[i],
            float(np.median(values)),
            marker="o",
            markersize=3.6,
            color=colors[i],
            markeredgecolor=INK,
            markeredgewidth=0.5,
            linestyle="none",
            zorder=6,
        )

    lo = min(float(np.min(d)) for d in datasets)
    hi = max(float(np.max(d)) for d in datasets)
    pad = 0.07 * (hi - lo)
    ax.set_xlim(0.46, 3.54)
    ax.set_ylim(lo - pad, hi + pad)

    ax.set_xticks(positions, arms)
    for x, values in zip(positions, datasets):
        ax.text(
            x,
            -0.10,
            f"n = {len(values)}",
            transform=ax.get_xaxis_transform(),
            ha="center",
            va="top",
            fontsize=7.0,
            color="#4d4d4d",
        )

    ax.set_xlabel("Treatment arm", labelpad=18)
    ax.set_ylabel("Response (a.u.)")
    ax.set_title("Distribution shift across treatment groups")

    return save_figure(
        fig,
        STEM,
        preset=PRESET,
        formats=("png", "pdf"),
        meta={
            "title": "Distribution shift across treatment groups",
            "subject": "raincloud comparison: gradient violins, 1.5-IQR box, "
                       "median marker and deterministic jittered observations",
            "keywords": "raincloud, violin, gradient, median, synthetic",
            "script": str(Path(__file__).resolve()),
            # The sidecar's top-level figure_mm copies the preset (160 x 100);
            # this records the size actually rendered (QA and PDF agree).
            "figure_mm_actual": {"width": 130, "height": 80},
            "palette_subset_used": [0, 1, 3],
            "data": {
                "synthetic": True,
                "generator": "experiment_groups",
                "n_per": 60,
                "seed": 101,
                "jitter_seed": SEED,
            },
        },
    )


if __name__ == "__main__":
    with plt.rc_context(matplotlib_rc(PRESET)):
        result = main()
    report = result["qa"]
    print(report["verdict"], report["counts"])
    for row in report["checks"]:
        if row["status"] != "pass":
            print(row["status"].upper(), row["id"], "-", row["message"])

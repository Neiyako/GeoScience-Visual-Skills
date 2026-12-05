"""Four user-supplied journal reference palettes demonstrated in a 2 x 2 panel.

Chart: (a) three-arm boxplots, journal-soft [0,1,3];
       (b) three-arm gradient violins, journal-muted [3,4,5];
       (c) PCA score scatter with 95% data-coverage ellipses, journal-earth [0,2];
       (d) horizontal gradient bars of group means, journal-pastel [0,1,3].
Data:  gsvi.data.experiment_groups (seed 101) and
       gsvi.data.multivariate_sample (seed 107) — synthetic only.
Preset: journal-reference, 183 x 140 mm.
Outputs: examples/statistical/output/09_journal_palette_panel.{png,pdf}
         plus .qa.json and .meta.json sidecars.
Run:   .venv/bin/python examples/statistical/09_journal_palette_panel.py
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
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Ellipse
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from gsvi.data import experiment_groups, multivariate_sample
from gsvi.gradients import gradient_barh, gradient_violin
from gsvi.palettes import subset_palette
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
STEM = OUT / "09_journal_palette_panel"
PRESET = "journal-reference"
INK = "#1a1a1a"
MUTED = "#4d4d4d"
CHI2_95_2DOF = 2.4477  # sqrt(chi2.ppf(0.95, df=2))


def panel_letter(ax, letter):
    ax.text(-0.10, 1.02, letter, transform=ax.transAxes, ha="left", va="bottom",
            fontsize=10, fontweight="bold", color=INK)


def coverage_ellipse(ax, x, y, color):
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    angle = np.degrees(np.arctan2(vecs[1, 0], vecs[0, 0]))
    width, height = 2 * CHI2_95_2DOF * np.sqrt(np.maximum(vals, 0))
    ax.add_patch(Ellipse((x.mean(), y.mean()), width, height, angle=angle,
                         facecolor=(*to_rgb(color), 0.10), edgecolor=color,
                         linewidth=1.0, zorder=3))


def main() -> dict:
    df = experiment_groups(n_per=60, seed=101)
    arms = ["Control", "Treatment A", "Treatment B"]
    datasets = [df.loc[df["group"] == arm, "response"].to_numpy() for arm in arms]
    means = [float(np.mean(d)) for d in datasets]

    soft = list(subset_palette("journal-soft", [0, 1, 3]).colors)
    muted = list(subset_palette("journal-muted", [3, 4, 5]).colors)
    earth = list(subset_palette("journal-earth", [0, 2, 3, 6, 8]).colors)
    pastel = list(subset_palette("journal-pastel", [0, 1, 3]).colors)

    fig, axes = plt.subplots(2, 2, figsize=(183 / 25.4, 140 / 25.4))
    # Reserve a band below the axes for the provenance footer and above for
    # the shared title, so constrained layout does not let labels collide.
    # The right inset keeps loc="right" panel titles off the canvas edge.
    fig.get_layout_engine().set(rect=(0.0, 0.055, 0.985, 0.925))
    ax_a, ax_b, ax_c, ax_d = axes.ravel()

    # (a) boxplots -----------------------------------------------------------
    bp = ax_a.boxplot(datasets, widths=0.58, patch_artist=True, showfliers=False,
                      medianprops={"color": INK, "linewidth": 1.0},
                      whiskerprops={"color": INK, "linewidth": 0.6},
                      capprops={"color": INK, "linewidth": 0.6})
    for patch, color in zip(bp["boxes"], soft):
        patch.set_facecolor(color)
        patch.set_edgecolor(INK)
        patch.set_linewidth(0.6)
    ax_a.set_xticks([1, 2, 3], arms)
    ax_a.set_xlabel("Treatment arm")
    ax_a.set_ylabel("Response (a.u.)")
    ax_a.set_title("journal-soft", loc="right", fontsize=7, color=MUTED, pad=2)
    panel_letter(ax_a, "a")

    # (b) gradient violins ---------------------------------------------------
    gradient_violin(ax_b, datasets, positions=[1, 2, 3],
                    width=0.70, colors=muted, outline=INK, outline_width=0.6)
    ax_b.set_xticks([1, 2, 3], arms)
    ax_b.set_xlabel("Treatment arm")
    ax_b.set_ylabel("Response (a.u.)")
    ax_b.set_title("journal-muted", loc="right", fontsize=7, color=MUTED, pad=2)
    panel_letter(ax_b, "b")

    # (c) PCA scores with 95% ellipses --------------------------------------
    mv = multivariate_sample(n=240, seed=107)
    features = [f"Feature {i}" for i in range(1, 7)]
    pca = PCA(n_components=2)
    scores = pca.fit_transform(StandardScaler().fit_transform(mv[features].to_numpy()))
    evr = pca.explained_variance_ratio_
    groups = ["Group A", "Group B"]
    for group, color in zip(groups, earth[: len(groups)]):
        mask = (mv["group"] == group).to_numpy()
        x, y = scores[mask, 0], scores[mask, 1]
        ax_c.scatter(x, y, s=15, facecolor=color, edgecolor=INK, linewidth=0.25,
                     alpha=0.9, label=group, zorder=4)
        coverage_ellipse(ax_c, x, y, color)
    ax_c.set_xlabel(f"PC1 score (a.u.; {evr[0] * 100:.0f}% variance)")
    ax_c.set_ylabel(f"PC2 score (a.u.; {evr[1] * 100:.0f}% variance)")
    ax_c.legend(loc="upper right", handletextpad=0.4)
    ax_c.set_title("journal-earth", loc="right", fontsize=7, color=MUTED, pad=2)
    panel_letter(ax_c, "c")

    # (d) horizontal gradient bars ------------------------------------------
    y = np.arange(len(arms))[::-1]
    for yi, mean, color in zip(y, means, pastel):
        flat = LinearSegmentedColormap.from_list("flat", [color, color])
        gradient_barh(ax_d, [yi], [mean], height=0.60, cmap=flat, lighten=0.45)
        ax_d.text(mean + max(means) * 0.02, yi, f"{mean:.1f}", va="center",
                  ha="left", fontsize=8, color=INK)
    ax_d.set_yticks(y, arms)
    ax_d.set_ylim(-0.6, len(arms) - 0.4)
    ax_d.set_xlim(0, max(means) * 1.16)
    ax_d.set_xlabel("Group mean response (a.u.)")
    ax_d.set_ylabel("Treatment arm")
    ax_d.set_title("journal-pastel", loc="right", fontsize=7, color=MUTED, pad=2)
    panel_letter(ax_d, "d")

    fig.suptitle("Four journal reference palettes in practice", fontsize=10,
                 fontweight="bold", color=INK)
    fig.text(0.5, 0.012,
             "Synthetic data. Palettes transcribed from a user-supplied reference; "
             "not official journal colours.",
             ha="center", va="bottom", fontsize=6.5, color=MUTED)

    return save_figure(
        fig,
        STEM,
        preset=PRESET,
        formats=("png", "pdf"),
        meta={
            "title": "Four journal reference palettes in practice",
            "subject": "2x2 palette demonstration: boxplots, gradient violins, "
                       "PCA scores with 95% ellipses, gradient mean bars",
            "keywords": "journal palettes, categorical, PCA, violin, synthetic",
            "script": str(Path(__file__).resolve()),
            "figure_mm_actual": {"width": 183, "height": 140},
            "palette_subset_used": {
                "journal-soft": [0, 1, 3],
                "journal-muted": [3, 4, 5],
                "journal-earth": [0, 2],
                "journal-pastel": [0, 1, 3],
            },
            "data": {
                "synthetic": True,
                "generators": ["experiment_groups(seed=101)",
                               "multivariate_sample(seed=107)"],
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

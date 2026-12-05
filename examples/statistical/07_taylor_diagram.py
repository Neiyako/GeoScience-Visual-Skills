"""Model-observation agreement on a Taylor diagram.

Chart   : Taylor diagram (polar axes) comparing four synthetic models with the
          observation reference; radial axis is the normalized standard
          deviation, angular axis the correlation. Dotted arcs mark normalized
          RMS = 0.5 and 1.0. A compact statistics table below carries the exact
          values and doubles as the colour legend.
Data    : gsvi.data.model_ensemble(n=140, seed=109) -- synthetic observations
          and Model 1..4 columns.
Preset  : nature, 120 x 105 mm, journal-soft subset [0, 1, 3, 8]
          (user-supplied reference colours, not an official journal set).
Outputs : examples/statistical/output/07_taylor_diagram.{png,pdf}
          plus .qa.json and .meta.json sidecars.
Run     : .venv/bin/python examples/statistical/07_taylor_diagram.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

from gsvi.advanced import taylor_diagram
from gsvi.data import model_ensemble
from gsvi.palettes import subset_palette
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
N = 140
SEED = 109
MODELS = ["Model 1", "Model 2", "Model 3", "Model 4"]
# Direct-label offsets (points) chosen so the four markers stay legible.
LABEL_OFFSETS = {
    "Model 1": (6, -2, "left"),
    "Model 2": (6, 1, "left"),
    "Model 3": (5, -7, "left"),
    "Model 4": (-5, 4, "right"),
}


def draw_stats_table(ax, stats, scale, colors):
    """Compact four-column table; colour dots double as the model legend."""
    ax.set_axis_off()
    ax.set_xticks([])
    ax.set_yticks([])
    ink, muted = "#1a1a1a", "#4d4d4d"
    ax.text(
        0.0, 0.99,
        "n = 140  ·  radial: σ/σ$_{obs}$ (–)  ·  angular: correlation r  ·  "
        "dotted arcs: RMS/σ$_{obs}$",
        transform=ax.transAxes, ha="left", va="top", fontsize=6.3, color=muted,
    )
    cols = [(0.015, "left"), (0.47, "center"), (0.69, "center"), (0.90, "center")]
    headers = ["Model", "r (–)", "σ/σ$_{obs}$ (–)", "RMS/σ$_{obs}$ (–)"]
    for (x, ha), head in zip(cols, headers):
        ax.text(x, 0.79, head, transform=ax.transAxes, ha=ha, va="center",
                fontsize=7, color=ink)
    ax.plot([0.0, 1.0], [0.69, 0.69], transform=ax.transAxes,
            color=ink, linewidth=0.5, clip_on=False)
    ax.plot([0.0, 1.0], [0.03, 0.03], transform=ax.transAxes,
            color=muted, linewidth=0.4, clip_on=False)

    rows = [0.56, 0.41, 0.26, 0.11]
    for name, colour, y in zip(MODELS, colors, rows):
        st = stats[name]
        ax.plot([0.015], [y], transform=ax.transAxes, linestyle="",
                marker="o", markersize=3.4, color=colour,
                markeredgecolor="#4d4d4d", markeredgewidth=0.4, clip_on=False)
        values = [
            (0.045, name, "left"),
            (0.47, f"{st['corr']:.2f}", "center"),
            (0.69, f"{st['std'] / scale:.2f}", "center"),
            (0.90, f"{st['rms'] / scale:.2f}", "center"),
        ]
        for x, text, ha in values:
            ax.text(x, y, text, transform=ax.transAxes, ha=ha, va="center",
                    fontsize=7, color=ink)


def main() -> None:
    df = model_ensemble(n=N, seed=SEED)
    obs = df["observation"].to_numpy()
    colours = list(subset_palette("journal-soft", [0, 1, 3, 8]).colors)

    with plt.rc_context(matplotlib_rc("nature")):
        fig = plt.figure(figsize=(120 / 25.4, 105 / 25.4))
        grid = fig.add_gridspec(2, 1, height_ratios=(3.0, 1.15), hspace=0.08)
        ax = fig.add_subplot(grid[0], projection="polar")
        table_ax = fig.add_subplot(grid[1])

        result = taylor_diagram(
            ax, obs, {name: df[name] for name in MODELS},
            colors=colours, normalize=True, show_rms=True,
            rms_levels=(0.5, 1.0), title="Model-observation agreement",
        )
        stats = result["stats"]
        scale = result["scale"]

        # The table is the legend; drop the helper's default legend and its RMS
        # arc numbers (placed at arc ends, where they collide with the
        # correlation ticks). The two numbers are re-placed below.
        if ax.get_legend() is not None:
            ax.get_legend().remove()
        for text in list(ax.texts):
            if text.get_color() == "#888888" and text.get_fontsize() <= 6.5:
                text.remove()

        # A dark hairline edge keeps the pale fourth colour readable on white.
        for collection in ax.collections[1:]:
            if float(collection.get_sizes()[0]) < 60:
                collection.set_edgecolor("#4d4d4d")
                collection.set_linewidth(0.35)
        # The reference star sits on the wedge boundary; without this its
        # lower half is clipped by the polar patch.
        ax.collections[0].set_clip_on(False)
        # Radial labels sit on the horizontal axis in this sector polar axes;
        # hide the 1.0 numeral that the reference star would cover.
        ax.yaxis.set_major_formatter(
            FuncFormatter(lambda value, _: "" if np.isclose(value, 1.0) else f"{value:.1f}")
        )
        for line in ax.lines:
            if line.get_linestyle() == ":":
                line.set_color("#8c8c8c")
                line.set_linewidth(0.5)
        # Re-place the two RMS arc numbers on clear parts of the arcs instead
        # of at the arc ends, where they collided with the correlation ticks.
        for level, angle_deg, side in ((0.5, 18.0, "near"), (1.0, 68.0, "far")):
            theta = np.deg2rad(angle_deg)
            root = float(np.sqrt(max(level**2 - np.sin(theta) ** 2, 0.0)))
            radius = float(np.cos(theta) + (-root if side == "near" else root))
            ax.text(theta, radius, f"{level:.1f}", fontsize=6.2, color="#6b6b6b",
                    ha="center", va="center", zorder=3,
                    bbox={"boxstyle": "square,pad=0.12", "facecolor": "white",
                          "edgecolor": "none"})

        for name in MODELS:
            st = stats[name]
            theta = float(np.arccos(np.clip(st["corr"], 0.0, 1.0)))
            dx, dy, ha = LABEL_OFFSETS[name]
            ax.annotate(name.split()[-1], (theta, st["std"] / scale),
                        xytext=(dx, dy), textcoords="offset points",
                        fontsize=6.5, color="#333333", ha=ha)
        ax.annotate("Reference", (0.0, 1.0), xytext=(-8, 7),
                    textcoords="offset points", fontsize=6.5, color="#1a1a1a",
                    ha="right", va="bottom")

        draw_stats_table(table_ax, stats, scale, colours)

        save_figure(
            fig, OUT / "07_taylor_diagram", preset="nature",
            formats=("png", "pdf"),
            meta={
                "title": "Model-observation agreement",
                "subject": "Taylor diagram comparing four models with observations",
                "keywords": "Taylor diagram, model evaluation, correlation, "
                            "standard deviation, RMS, synthetic",
                "script": __file__,
                "data": {"generator": "model_ensemble", "n": N, "seed": SEED,
                         "synthetic": True},
            },
        )


if __name__ == "__main__":
    main()

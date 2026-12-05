"""Feature correlation matrix with hierarchical ordering.

Chart   : lower-triangle Pearson correlation heatmap; features reordered by
          average-linkage hierarchical clustering on correlation distance.
          Diverging vik colour is centred at r = 0 with a labelled colorbar.
Data    : gsvi.data.multivariate_sample(n=240, seed=107), six Feature columns.
Preset  : nature, 110 x 95 mm.
Outputs : examples/statistical/output/05_gradient_correlation.{png,pdf}
          plus .qa.json and .meta.json sidecars.
Run     : .venv/bin/python examples/statistical/05_gradient_correlation.py
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.cluster.hierarchy import leaves_list, linkage
from scipy.spatial.distance import squareform

from matplotlib.patches import Rectangle

from gsvi.colorspace import best_text_color
from gsvi.data import multivariate_sample
from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

OUT = ROOT / "examples/statistical/output"
N = 240
SEED = 107


def clustered_order(r: np.ndarray) -> np.ndarray:
    """Leaf order from average-linkage clustering on correlation distance."""
    distance = 1.0 - r
    np.fill_diagonal(distance, 0.0)
    return leaves_list(linkage(squareform(distance, checks=False), method="average"))


def text_colour(rgb: tuple[float, float, float]) -> str:
    """Pick the text colour with the higher WCAG contrast against the cell."""
    return best_text_color(rgb)


def main() -> None:
    df = multivariate_sample(n=N)
    features = [c for c in df.columns if c.startswith("Feature")]
    r = df[features].corr(method="pearson").to_numpy()

    order = clustered_order(r)
    labels = [features[i] for i in order]
    r = r[np.ix_(order, order)]

    # Symmetric, zero-centred limits set from the off-diagonal correlations:
    # use the full diverging arms for the observed range instead of washing
    # the matrix out over a fixed [-1, 1]. The r = 1 diagonal is drawn in
    # neutral grey because it is outside that scale and would otherwise take
    # the false endpoint colour.
    off_diagonal = r[~np.eye(r.shape[0], dtype=bool)]
    limit = np.ceil(np.abs(off_diagonal).max() * 10.0) / 10.0
    cmap = to_cmap("vik")
    norm = matplotlib.colors.Normalize(vmin=-limit, vmax=limit)

    lower = np.tril(np.ones_like(r, dtype=bool))
    diagonal = np.eye(r.shape[0], dtype=bool)
    values = np.ma.masked_where(~lower | diagonal, r)
    positions = np.arange(6) + 0.5

    with plt.rc_context(matplotlib_rc("nature")):
        fig, ax = plt.subplots(figsize=(110 / 25.4, 95 / 25.4))
        mesh = ax.pcolormesh(
            np.arange(7), np.arange(7), values, cmap=cmap, norm=norm,
            edgecolors="#ffffff", linewidth=0.6,
        )
        ax.set_aspect("equal")
        ax.set_xlim(0, 6)
        ax.set_ylim(6, 0)
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, rotation=45, ha="right", rotation_mode="anchor")
        ax.set_yticks(positions)
        ax.set_yticklabels(labels)
        ax.tick_params(length=0)
        ax.set_xlabel("Feature")
        ax.set_ylabel("Feature")

        for i in range(6):
            ax.add_patch(Rectangle((i, i), 1, 1, facecolor="#e6e6e6",
                                   edgecolor="#ffffff", linewidth=0.6, zorder=2))
            ax.text(i + 0.5, i + 0.5, "1.00", ha="center", va="center",
                    fontsize=7, color="#4d4d4d", zorder=3)
            for j in range(i):
                value = r[i, j]
                text = f"{value:.2f}"
                if text == "-0.00":
                    text = "0.00"
                ax.text(
                    j + 0.5, i + 0.5, text, ha="center", va="center",
                    fontsize=7, color=text_colour(cmap(norm(value))[:3]),
                )

        cbar = fig.colorbar(mesh, ax=ax, fraction=0.046, pad=0.03, shrink=0.9)
        cbar.set_label("Pearson r")
        cbar.set_ticks(np.linspace(-limit, limit, 5))
        cbar.ax.tick_params(length=2.5)
        cbar.outline.set_visible(False)

        fig.suptitle("Feature correlation structure", fontsize=9, fontweight="bold")
        ax.set_title(
            "n = 240; synthetic sample; grey diagonal = 1.00 (outside scale)",
            fontsize=7, color="#4d4d4d",
            fontweight="normal", loc="left", pad=4,
        )

        result = save_figure(
            fig, OUT / "05_gradient_correlation", preset="nature",
            formats=("png", "pdf"),
            meta={
                "title": "Feature correlation structure",
                "subject": "Pearson correlation matrix, hierarchically ordered",
                "keywords": "correlation matrix, hierarchical clustering, Pearson r, vik",
                "script": __file__,
                "data": {"generator": "multivariate_sample", "n": N, "seed": SEED,
                         "synthetic": True},
            },
        )

    print(result["qa"]["verdict"], result["files"])


if __name__ == "__main__":
    main()

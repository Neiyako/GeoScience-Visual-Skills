"""Gradient-fill primitives for scientific charts.

Every helper keeps the gradient tied to a real variable or to the mark's own
value. Purely decorative gradients belong on backgrounds and headers, never on
unordered categories.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np


def _cmap(cmap):
    from .palettes import to_cmap

    return to_cmap(cmap) if isinstance(cmap, str) else cmap


def _restore_limits(ax, xlim, ylim):
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)


def _clip_image(ax, image, vertices, *, edgecolor="none", linewidth=0.0, zorder=3.1):
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    patch = PathPatch(Path(vertices), facecolor="none", edgecolor=edgecolor,
                      linewidth=linewidth, zorder=zorder)
    ax.add_patch(patch)
    image.set_clip_path(patch)
    return patch


def gradient_fill_between(
    ax,
    x,
    y1,
    y2=0.0,
    cmap="viridis",
    *,
    alpha=0.95,
    n=256,
    zorder=1,
    edgecolor="none",
    linewidth=0.0,
):
    """Fill between two curves with a smooth vertical gradient.

    The gradient is decorative in the vertical direction; the filled region
    still encodes the data range exactly.
    """
    x = np.asarray(x, dtype=float)
    y1 = np.broadcast_to(np.asarray(y1, dtype=float), x.shape)
    y2 = np.broadcast_to(np.asarray(y2, dtype=float), x.shape)
    verts = np.concatenate([np.column_stack([x, y1]), np.column_stack([x[::-1], y2[::-1]])])
    xmin, xmax = float(np.nanmin(x)), float(np.nanmax(x))
    ymin = float(np.nanmin([np.nanmin(y1), np.nanmin(y2)]))
    ymax = float(np.nanmax([np.nanmax(y1), np.nanmax(y2)]))
    if ymax <= ymin:
        ymax = ymin + 1.0
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    grad = np.linspace(0, 1, n).reshape(-1, 1)
    image = ax.imshow(
        grad,
        extent=[xmin, xmax, ymin, ymax],
        origin="lower",
        aspect="auto",
        cmap=_cmap(cmap),
        alpha=alpha,
        interpolation="bicubic",
        zorder=zorder,
    )
    patch = _clip_image(ax, image, verts, edgecolor=edgecolor, linewidth=linewidth, zorder=zorder + 0.2)
    _restore_limits(ax, xlim, ylim)
    return image, patch


def gradient_bar(
    ax,
    x,
    height,
    width=0.8,
    bottom=0.0,
    cmap="viridis",
    *,
    lighten=0.45,
    alpha=1.0,
    edgecolor="none",
    linewidth=0.0,
    zorder=2,
):
    """Vertical bars with a light-to-value gradient inside each bar."""
    from matplotlib.colors import Normalize, to_rgb
    from matplotlib.patches import Rectangle

    x = np.asarray(x, dtype=float)
    height = np.asarray(height, dtype=float)
    width = np.broadcast_to(np.asarray(width, dtype=float), x.shape)
    bottom = np.broadcast_to(np.asarray(bottom, dtype=float), x.shape)
    cm = _cmap(cmap)
    values = np.abs(height)
    norm = Normalize(vmin=float(np.nanmin(values)), vmax=float(np.nanmax(values)) or 1.0)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    artists = []
    for xi, hi, wi, bi in zip(x, height, width, bottom):
        color = np.asarray(to_rgb(cm(norm(abs(hi)) if values.max() > 0 else 0.6)))
        start = 1.0 - lighten * (1.0 - color)
        grad = np.linspace(start, color, 256)
        left, right = xi - wi / 2, xi + wi / 2
        low, high = min(bi, bi + hi), max(bi, bi + hi)
        extent = [left, right, low, high]
        image = ax.imshow(
            grad.reshape(-1, 1, 3),
            extent=extent,
            origin="lower",
            aspect="auto",
            interpolation="bicubic",
            alpha=alpha,
            zorder=zorder,
        )
        rect = Rectangle(
            (left, low),
            right - left,
            high - low,
            facecolor="none",
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder + 0.2,
        )
        ax.add_patch(rect)
        image.set_clip_path(rect)
        artists.append((image, rect))
    _restore_limits(ax, xlim, ylim)
    return artists


def gradient_barh(
    ax,
    y,
    width,
    height=0.8,
    left=0.0,
    cmap="viridis",
    *,
    lighten=0.45,
    alpha=1.0,
    edgecolor="none",
    linewidth=0.0,
    zorder=2,
):
    """Horizontal bars with a left-to-value gradient inside each bar."""
    from matplotlib.colors import Normalize, to_rgb
    from matplotlib.patches import Rectangle

    y = np.asarray(y, dtype=float)
    width = np.asarray(width, dtype=float)
    height = np.broadcast_to(np.asarray(height, dtype=float), y.shape)
    left = np.broadcast_to(np.asarray(left, dtype=float), y.shape)
    cm = _cmap(cmap)
    values = np.abs(width)
    norm = Normalize(vmin=float(np.nanmin(values)), vmax=float(np.nanmax(values)) or 1.0)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    artists = []
    for yi, wi, hi, li in zip(y, width, height, left):
        color = np.asarray(to_rgb(cm(norm(abs(wi)) if values.max() > 0 else 0.6)))
        start = 1.0 - lighten * (1.0 - color)
        grad = np.linspace(start, color, 256).reshape(1, -1, 3)
        low, high = min(li, li + wi), max(li, li + wi)
        extent = [low, high, yi - hi / 2, yi + hi / 2]
        image = ax.imshow(
            grad,
            extent=extent,
            origin="lower",
            aspect="auto",
            interpolation="bicubic",
            alpha=alpha,
            zorder=zorder,
        )
        rect = Rectangle(
            (low, yi - hi / 2),
            high - low,
            hi,
            facecolor="none",
            edgecolor=edgecolor,
            linewidth=linewidth,
            zorder=zorder + 0.2,
        )
        ax.add_patch(rect)
        image.set_clip_path(rect)
        artists.append((image, rect))
    _restore_limits(ax, xlim, ylim)
    return artists


def gradient_histogram(
    ax,
    values,
    bins=30,
    cmap="viridis",
    *,
    range=None,
    density=False,
    alpha=1.0,
    edgecolor="none",
    zorder=2,
):
    counts, edges = np.histogram(values, bins=bins, range=range, density=density)
    centers = (edges[:-1] + edges[1:]) / 2
    artists = gradient_bar(
        ax,
        centers,
        counts,
        width=np.diff(edges),
        bottom=0,
        cmap=cmap,
        alpha=alpha,
        edgecolor=edgecolor,
        zorder=zorder,
    )
    return counts, edges, artists


def gradient_line(
    ax,
    x,
    y,
    c=None,
    cmap="viridis",
    *,
    linewidth=1.4,
    norm=None,
    alpha=1.0,
    zorder=3,
    capstyle="round",
):
    """Line coloured segment-by-segment by ``c`` (defaults to y)."""
    from matplotlib.collections import LineCollection
    from matplotlib.colors import Normalize

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    values = np.asarray(y if c is None else c, dtype=float)
    points = np.column_stack([x, y]).reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    cm = _cmap(cmap)
    norm = norm or Normalize(vmin=float(np.nanmin(values)), vmax=float(np.nanmax(values)) or 1.0)
    lc = LineCollection(segments, cmap=cm, norm=norm, linewidth=linewidth,
                        alpha=alpha, zorder=zorder, capstyle=capstyle)
    lc.set_array((values[:-1] + values[1:]) / 2)
    ax.add_collection(lc)
    ax.update_datalim(np.column_stack([x, y]))
    ax.autoscale_view()
    return lc


def gradient_polygon(
    ax,
    vertices,
    cmap="viridis",
    *,
    alpha=0.95,
    n=256,
    zorder=2,
    edgecolor="none",
    linewidth=0.0,
    direction="vertical",
):
    """Fill an arbitrary polygon with a linear gradient."""
    verts = np.asarray(vertices, dtype=float)
    xmin, xmax = float(verts[:, 0].min()), float(verts[:, 0].max())
    ymin, ymax = float(verts[:, 1].min()), float(verts[:, 1].max())
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    grad = np.linspace(0, 1, n).reshape(-1, 1)
    if direction == "horizontal":
        grad = grad.reshape(1, -1)
    image = ax.imshow(
        grad,
        extent=[xmin, xmax, ymin, ymax],
        origin="lower",
        aspect="auto",
        cmap=_cmap(cmap),
        alpha=alpha,
        interpolation="bicubic",
        zorder=zorder,
    )
    patch = _clip_image(ax, image, verts, edgecolor=edgecolor, linewidth=linewidth, zorder=zorder + 0.2)
    _restore_limits(ax, xlim, ylim)
    return image, patch


def gradient_violin(
    ax,
    datasets: Sequence,
    positions: Sequence[float] | None = None,
    cmap="viridis",
    *,
    width=0.8,
    alpha=0.95,
    zorder=2,
    showextrema=False,
    colors: Sequence[str] | None = None,
    outline: str = "#333333",
    outline_width: float = 0.6,
):
    """Violins whose fill is a vertical gradient, optionally per-group colour."""
    from matplotlib.colors import to_rgb
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path

    if positions is None:
        positions = np.arange(1, len(datasets) + 1)
    parts = ax.violinplot(datasets, positions=positions, widths=width,
                          showextrema=showextrema, showmeans=False, showmedians=False)
    xlim, ylim = ax.get_xlim(), ax.get_ylim()
    cm = _cmap(cmap)
    artists = []
    for i, (body, pos) in enumerate(zip(parts["bodies"], positions)):
        verts = body.get_paths()[0].vertices
        body.set_visible(False)
        ymin, ymax = float(verts[:, 1].min()), float(verts[:, 1].max())
        if colors is not None:
            color = np.asarray(to_rgb(colors[i % len(colors)]))
            start = 1.0 - 0.55 * (1.0 - color)
            grad = np.linspace(start, color, 256).reshape(-1, 1, 3)
        else:
            grad = np.linspace(0, 1, 256).reshape(-1, 1)
        image = ax.imshow(
            grad,
            extent=[pos - width / 2, pos + width / 2, ymin, ymax],
            origin="lower",
            aspect="auto",
            cmap=cm if colors is None else None,
            alpha=alpha,
            interpolation="bicubic",
            zorder=zorder,
        )
        patch = PathPatch(Path(verts), facecolor="none", edgecolor="none", zorder=zorder)
        ax.add_patch(patch)
        image.set_clip_path(patch)
        outline_patch = PathPatch(Path(verts), facecolor="none", edgecolor=outline,
                                  linewidth=outline_width, zorder=zorder + 0.5)
        ax.add_patch(outline_patch)
        artists.append((image, outline_patch))
    _restore_limits(ax, xlim, ylim)
    return artists


def gradient_scatter(ax, x, y, c, cmap="viridis", *, s=20, alpha=0.9, norm=None, **kwargs):
    from matplotlib.colors import Normalize

    c = np.asarray(c, dtype=float)
    norm = norm or Normalize(vmin=float(np.nanmin(c)), vmax=float(np.nanmax(c)) or 1.0)
    return ax.scatter(x, y, c=c, cmap=_cmap(cmap), norm=norm, s=s, alpha=alpha, **kwargs)


def gradient_heatmap(ax, values, cmap="viridis", *, extent=None, origin="lower",
                     norm=None, interpolation="nearest", aspect="auto",
                     colorbar=True, zorder=2, **kwargs):
    """Draw a 2D field and optionally attach a labelled colourbar.

    The colour axis is the field value; do not use a heatmap for unordered
    categories or for a decorative background.
    """
    from matplotlib.colors import Normalize

    values = np.asarray(values, dtype=float)
    norm = norm or Normalize(vmin=float(np.nanmin(values)),
                             vmax=float(np.nanmax(values)) or 1.0)
    image = ax.imshow(values, cmap=_cmap(cmap), norm=norm, extent=extent,
                      origin=origin, interpolation=interpolation,
                      aspect=aspect, zorder=zorder, **kwargs)
    if colorbar:
        ax.figure.colorbar(image, ax=ax)
    return image


def gradient_hexbin(ax, x, y, cmap="viridis", *, gridsize=30, mincnt=1,
                    norm=None, reduce_C_function=np.mean, colorbar=True,
                    zorder=2, **kwargs):
    """Hexbin density/aggregation whose colour encodes the bin statistic."""
    from matplotlib.colors import Normalize

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    collection = ax.hexbin(x, y, cmap=_cmap(cmap), gridsize=gridsize,
                           mincnt=mincnt, norm=norm,
                           reduce_C_function=reduce_C_function,
                           zorder=zorder, **kwargs)
    if colorbar:
        ax.figure.colorbar(collection, ax=ax)
    return collection


def gradient_kde(ax, values, cmap="viridis", *, bw_method="scott",
                 n=256, alpha=0.9, fill=True, line=True, zorder=2,
                 colorbar=False):
    """Kernel density estimate with a gradient tied to the density value."""
    from scipy.stats import gaussian_kde

    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if values.size < 2:
        raise ValueError("gradient_kde needs at least two finite values")
    density = gaussian_kde(values, bw_method=bw_method)
    grid = np.linspace(values.min(), values.max(), n)
    estimate = density(grid)
    artists = []
    if fill:
        from matplotlib.collections import PolyCollection

        vertices = []
        for index in range(n - 1):
            vertices.append([
                (grid[index], 0.0), (grid[index], estimate[index]),
                (grid[index + 1], estimate[index + 1]), (grid[index + 1], 0.0)])
        collection = PolyCollection(vertices, cmap=_cmap(cmap), alpha=alpha,
                                    zorder=zorder, edgecolor="none")
        collection.set_array(estimate[:-1])
        ax.add_collection(collection)
        artists.append(collection)
    if line:
        line_artist = gradient_line(ax, grid, estimate, cmap=cmap,
                                    linewidth=1.4, zorder=zorder + 1)
        artists.append(line_artist)
    ax.update_datalim(np.column_stack([grid, estimate]))
    ax.autoscale_view()
    return {"grid": grid, "density": estimate, "artists": artists}


def gradient_contour(ax, x, y, z, cmap="viridis", *, levels=12,
                     filled=True, norm=None, colorbar=True, extend="neither",
                     zorder=1, **kwargs):
    """Contour/contourf whose colour encodes the field value."""
    from matplotlib.colors import Normalize

    x = np.asarray(x)
    y = np.asarray(y)
    z = np.asarray(z, dtype=float)
    norm = norm or Normalize(vmin=float(np.nanmin(z)), vmax=float(np.nanmax(z)) or 1.0)
    if filled:
        artist = ax.contourf(x, y, z, levels=levels, cmap=_cmap(cmap),
                             norm=norm, extend=extend, zorder=zorder, **kwargs)
    else:
        artist = ax.contour(x, y, z, levels=levels, cmap=_cmap(cmap),
                            norm=norm, zorder=zorder, **kwargs)
    if colorbar:
        ax.figure.colorbar(artist, ax=ax)
    return artist

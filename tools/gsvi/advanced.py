"""Advanced statistical diagrams: Taylor, target and Hovmoller."""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np


def taylor_stats(obs, model) -> dict[str, float]:
    obs = np.asarray(obs, dtype=float)
    model = np.asarray(model, dtype=float)
    mask = np.isfinite(obs) & np.isfinite(model)
    obs, model = obs[mask], model[mask]
    if obs.size < 2:
        raise ValueError("need at least two finite pairs")
    std = float(np.std(model, ddof=1))
    obs_std = float(np.std(obs, ddof=1))
    corr = float(np.corrcoef(obs, model)[0, 1])
    rms = float(np.sqrt(np.mean((model - obs) ** 2)))
    bias = float(np.mean(model - obs))
    centered = float(np.sqrt(max(rms**2 - bias**2, 0.0)))
    return {"std": std, "obs_std": obs_std, "corr": corr, "rms": rms,
            "bias": bias, "centered_rms": centered, "n": int(obs.size)}


def taylor_diagram(
    ax,
    obs,
    models: Mapping[str, Sequence[float]] | Sequence[Sequence[float]],
    *,
    labels: Sequence[str] | None = None,
    colors: Sequence[str] | None = None,
    normalize: bool = True,
    title: str = "",
    show_rms: bool = True,
    rms_levels: Sequence[float] | None = None,
    reference_label: str = "Reference",
):
    """Draw a Taylor diagram on a polar axes.

    Correlation is the angular coordinate (1 at the right, 0 at 90 degrees);
    the radial coordinate is the standard deviation. Negative correlations are
    clipped to 0 and reported in the returned stats.
    """
    if isinstance(models, Mapping):
        names = list(models)
        arrays = [np.asarray(models[n], dtype=float) for n in names]
    else:
        arrays = [np.asarray(m, dtype=float) for m in models]
        names = list(labels or [f"Model {i + 1}" for i in range(len(arrays))])
    if not hasattr(ax, "set_theta_zero_location"):
        raise TypeError("taylor_diagram requires a polar axes: fig.add_subplot(..., projection='polar')")
    obs = np.asarray(obs, dtype=float)
    obs_std = float(np.std(obs, ddof=1))
    scale = obs_std if normalize and obs_std > 0 else 1.0
    stats = {name: taylor_stats(obs, arr) for name, arr in zip(names, arrays)}
    ref_std = 1.0 if normalize else obs_std
    max_std = max([ref_std] + [s["std"] / scale for s in stats.values()]) * 1.12 or 1.0

    ax.set_theta_zero_location("E")
    ax.set_theta_direction(1)
    ax.set_thetamin(0)
    ax.set_thetamax(90)
    ax.set_rlim(0, max_std)
    ax.set_rlabel_position(22)
    ax.grid(True, color="#d9d9d9", linewidth=0.4)
    ax.spines["polar"].set_linewidth(0.6)

    corr_ticks = [1.0, 0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0]
    ax.set_xticks([np.arccos(c) for c in corr_ticks])
    ax.set_xticklabels([f"{c:g}" for c in corr_ticks], fontsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.tick_params(axis="x", pad=1)

    theta_ref = 0.0
    ax.scatter([theta_ref], [ref_std], marker="*", s=90, color="#1a1a1a", zorder=5,
               label=reference_label)

    palette = list(colors or ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b", "#7b6aa8", "#c9a227"])
    for i, (name, arr) in enumerate(zip(names, arrays)):
        st = stats[name]
        corr = float(np.clip(st["corr"], 0.0, 1.0))
        theta = float(np.arccos(corr))
        radius = st["std"] / scale
        ax.scatter([theta], [radius], s=34, color=palette[i % len(palette)],
                   edgecolor="#ffffff", linewidth=0.5, zorder=6, label=name)

    if show_rms:
        levels = rms_levels
        if levels is None:
            levels = [ref_std * x for x in (0.25, 0.5, 0.75, 1.0, 1.25)]
        phi = np.linspace(0, np.pi, 240)
        for level in levels:
            x = ref_std + level * np.cos(phi)
            y = level * np.sin(phi)
            r = np.hypot(x, y)
            theta = np.arctan2(y, x)
            mask = (r <= max_std) & (y >= 0)
            ax.plot(theta[mask], r[mask], color="#b0b0b0", linewidth=0.35, linestyle=":", zorder=2)
            if mask.any():
                idx = int(np.argmax(theta[mask]))
                ax.text(theta[mask][idx], r[mask][idx], f"{level:g}", fontsize=6.5,
                        color="#888888", ha="left", va="bottom")

    if title:
        ax.set_title(title, fontsize=9, pad=8)
    ax.legend(loc="upper right", frameon=False, fontsize=6.5)
    return {"stats": stats, "normalized": normalize, "scale": scale,
            "negative_corr_clipped": [n for n, s in stats.items() if s["corr"] < 0]}


def target_diagram(
    ax,
    obs,
    models: Mapping[str, Sequence[float]],
    *,
    normalize: bool = True,
    colors: Sequence[str] | None = None,
    title: str = "",
    show_rms: bool = True,
):
    """Target diagram: bias on x, centered RMS on y, total RMS as circles."""
    obs = np.asarray(obs, dtype=float)
    scale = float(np.std(obs, ddof=1)) if normalize else 1.0
    names = list(models)
    palette = list(colors or ["#3b6ea5", "#d98c4a", "#5f9e6e", "#b45f6b", "#7b6aa8", "#c9a227"])
    rows = {}
    for i, name in enumerate(names):
        st = taylor_stats(obs, models[name])
        x = st["bias"] / scale
        y = st["centered_rms"] / scale
        rows[name] = {**st, "x": x, "y": y}
        ax.scatter([x], [y], s=36, color=palette[i % len(palette)],
                   edgecolor="#ffffff", linewidth=0.5, zorder=4, label=name)
        ax.annotate(name, (x, y), xytext=(4, 3), textcoords="offset points",
                    fontsize=6, color="#333333")
    ax.axhline(0, color="#999999", linewidth=0.4)
    ax.axvline(0, color="#999999", linewidth=0.4)
    ax.set_xlabel("Bias / σ$_{obs}$" if normalize else "Bias")
    ax.set_ylabel("Centred RMS / σ$_{obs}$" if normalize else "Centred RMS")
    if show_rms:
        limit = max([max(abs(r["x"]), r["y"]) for r in rows.values()] + [0.5]) * 1.2
        for level in np.linspace(limit / 4, limit, 4):
            circle = __import__("matplotlib.patches", fromlist=["Circle"]).Circle(
                (0, 0), level, fill=False, edgecolor="#b0b0b0", linewidth=0.35,
                linestyle=":", zorder=1)
            ax.add_patch(circle)
        ax.set_xlim(-limit, limit)
        ax.set_ylim(-0.05, limit)
    ax.grid(True, color="#e6e6e6", linewidth=0.4)
    if title:
        ax.set_title(title, fontsize=9)
    ax.legend(frameon=False, fontsize=6, loc="upper right")
    return rows


def hovmoller(
    ax,
    time,
    space,
    values,
    *,
    cmap="vik",
    norm=None,
    levels: int | None = None,
    shading: str = "auto",
    **kwargs: Any,
):
    """Hovmoller diagram: time on x, space on y, values shape (time, space)."""
    values = np.asarray(values, dtype=float)
    if values.shape != (len(time), len(space)):
        raise ValueError("values must have shape (len(time), len(space))")
    from .palettes import to_cmap

    mesh = ax.pcolormesh(time, space, values.T, cmap=to_cmap(cmap) if isinstance(cmap, str) else cmap,
                         norm=norm, shading=shading, **kwargs)
    if levels:
        ax.contour(time, space, values.T, levels=levels, colors="#333333",
                   linewidths=0.35, alpha=0.6)
    ax.set_xlabel("Time")
    ax.set_ylabel("Space")
    return mesh

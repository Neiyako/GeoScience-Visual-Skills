"""4D animation of a synthetic propagating wave field.

Chart   : animated 2D plan view of a deterministic wave packet,
          values(x, y, t) = sin(kx*x + ky*y - omega*t) * Gaussian(x, y),
          drawn as 48 frames at 8 fps (6 s loop). A diverging ``vik`` colour
          norm is fixed at +/-1.0 and centred on zero for every frame; the
          colourbar is labelled "Amplitude (a.u.)". The title carries a frame
          counter and the physical time. Frame 13 is also written as a static
          keyframe, the fallback for print and for a fixed quantitative read.
Data    : synthetic analytic field on a 100 x 80 grid over 100 km x 80 km.
          kx = 2*pi/36 km^-1, ky = 2*pi/52 km^-1, omega = 2*pi/16 h^-1;
          t = 0 .. 23.5 h in 48 steps of 0.5 h (1.5 wave periods). No
          randomness, no network, no real data.
Units   : x, y in km; time in h; amplitude in arbitrary units (a.u.).
Vertical exaggeration: none - 2D plan view with equal aspect and no vertical
          axis, so the km grid is true in both directions.
Preset  : 3d (white studio; diverging palette vik).
Frames  : 48 frames at 8 fps; GIF written at dpi 120; keyframe = frame 13.
Output  : examples/multidimensional/output/05_animation.{png,pdf,gif}
          plus .meta.json, .qa.json and 05_animation_anim.qa.json sidecars.
Run     : .venv/bin/python examples/multidimensional/05_animation.py
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.colors import TwoSlopeNorm

from gsvi.palettes import to_cmap
from gsvi.presets import matplotlib_rc
from gsvi.render import save_animation, save_figure

OUT = ROOT / "examples/multidimensional/output"

NX, NY = 100, 80                      # cells along x and y
X0_KM, X1_KM = 0.0, 100.0             # domain, km
Y0_KM, Y1_KM = 0.0, 80.0
N_FRAMES, FPS = 48, 8                 # 6 s loop
DT_H = 0.5                            # hours per frame
KEY_FRAME = 12                        # 0-based -> "frame 13/48"
LAM_X_KM, LAM_Y_KM = 36.0, 52.0       # wavelengths, km
PERIOD_H = 16.0                       # wave period, h
ALIM = 1.0                            # fixed symmetric colour limit, a.u.


def wave_field(x, y, t_h: float) -> np.ndarray:
    """Analytic wave packet: travelling sinusoid inside a Gaussian window."""
    envelope = np.exp(
        -((x - 50.0) ** 2) / (2.0 * 20.0 ** 2)
        - ((y - 40.0) ** 2) / (2.0 * 16.0 ** 2)
    )
    kx = 2.0 * np.pi / LAM_X_KM
    ky = 2.0 * np.pi / LAM_Y_KM
    omega = 2.0 * np.pi / PERIOD_H
    return np.sin(kx * x + ky * y - omega * t_h) * envelope


def main() -> None:
    x = np.linspace(X0_KM, X1_KM, NX)
    y = np.linspace(Y0_KM, Y1_KM, NY)
    grid_x, grid_y = np.meshgrid(x, y)
    t_h = np.arange(N_FRAMES) * DT_H

    frames = np.stack([wave_field(grid_x, grid_y, t) for t in t_h])
    amax = float(np.abs(frames).max())
    if amax > ALIM:                   # explicit clip, stated in the docstring
        frames = np.clip(frames, -ALIM, ALIM)

    cmap = to_cmap("vik")
    norm = TwoSlopeNorm(vmin=-ALIM, vcenter=0.0, vmax=ALIM)

    meta = {
        "title": "Propagating wave field (4D animation)",
        "subject": "Time-varying synthetic wave: 48 frames at 8 fps, "
                   "fixed diverging scale, centred on zero",
        "keywords": "4D, animation, wave, vik, diverging, fixed colour scale",
        "script": __file__,
        "data": {
            "synthetic": True,
            "generator": "sin(kx*x + ky*y - omega*t) * Gaussian envelope",
            "grid": [NX, NY],
            "domain_km": [X0_KM, X1_KM, Y0_KM, Y1_KM],
            "wavelengths_km": [LAM_X_KM, LAM_Y_KM],
            "period_h": PERIOD_H,
            "frames": N_FRAMES,
            "fps": FPS,
            "keyframe": KEY_FRAME + 1,
            "units": {"x": "km", "y": "km", "time": "h", "amplitude": "a.u."},
            "colour_limit": [-ALIM, ALIM],
            "vertical_exaggeration": "none (2D plan view)",
        },
    }

    with plt.rc_context(matplotlib_rc("3d")):
        fig, ax = plt.subplots()

        image = ax.imshow(
            frames[0], origin="lower",
            extent=(X0_KM, X1_KM, Y0_KM, Y1_KM),
            cmap=cmap, norm=norm, interpolation="bilinear", aspect="equal",
        )
        ax.grid(False)
        ax.set_xlabel("x (km)")
        ax.set_ylabel("y (km)")

        cbar = fig.colorbar(
            image, ax=ax, fraction=0.05, pad=0.02, shrink=0.95, aspect=24
        )
        cbar.set_ticks([-ALIM, -ALIM / 2, 0.0, ALIM / 2, ALIM])
        cbar.set_label("Amplitude (a.u.)")

        def update(k: int):
            image.set_data(frames[k])
            ax.set_title(
                f"Propagating wave field - frame {k + 1}/{N_FRAMES}, "
                f"t = {t_h[k]:.1f} h"
            )
            return (image,)

        anim = FuncAnimation(
            fig, update, frames=N_FRAMES, interval=1000.0 / FPS, blit=False
        )

        anim_result = save_animation(
            anim, OUT / "05_animation.gif", fps=FPS, dpi=120, meta=meta
        )
        # save_animation and save_figure share the same .qa.json name for a
        # shared stem, so keep the animation verdict under its own name.
        (OUT / "05_animation_anim.qa.json").write_text(
            json.dumps(anim_result["qa"], indent=2) + "\n", encoding="utf-8"
        )

        # Static fallback / keyframe at a representative phase.
        update(KEY_FRAME)
        fig_result = save_figure(
            fig, OUT / "05_animation", preset="3d",
            formats=("png", "pdf"), meta=meta,
        )
        plt.close(fig)

    print("animation :", anim_result["qa"]["verdict"])
    print("keyframe  :", fig_result["qa"]["verdict"], fig_result["files"])


if __name__ == "__main__":
    main()

# Animation and the Fourth Dimension

Companion to `SKILL.md`. This file fixes the animation specification, the
static fallback, the caption and the QA checks. Animation is a delivery
format, not a scientific result: if the sequence is not the claim, use small
multiples. All examples use deterministic synthetic data from `gsvi.data`.

## 1. Animation gate

Use animation only when at least two of these are true:

- the claim is about motion, propagation, growth, collapse or a cycle;
- the sequence cannot be understood from three or four static keyframes;
- the medium is a talk, a web page or a video supplement, not a printed page;
- a static fallback will be supplied with the same colour scale and caption.

Do not animate when the reader needs side-by-side comparison, when the time
steps are few, or when the only reason is that the file can move.

| Criterion | Small multiples | Animation |
|---|---|---|
| Compare values at specific times | Strong | Weak |
| Perceive propagation or process | Weak | Strong |
| Print and PDF | Strong | Not printable |
| Accessibility | Strong | Needs fallback and reduced motion |
| Review and citation | Strong | Harder to cite a frame |
| Cost | One figure | Frames, encoding and file size |

## 2. Specification

| Parameter | Scientific GIF | Conference talk | Video supplement |
|---|---|---|---|
| Frame rate | 8–12 fps | 12–15 fps | 24–30 fps |
| Frame count | 40–120 | 60–200 | 150–600 |
| Duration | 3–10 s | 5–15 s | 10–30 s |
| Width | 600–1200 px | 1280–1920 px | 1920 px |
| Colour | 256-colour GIF ceiling | GIF or MP4 | MP4 |
| Max file | 10 MB web, 50 MB talk | 50–100 MB | Follow the venue |

Rules:

- Compute duration as `frames / fps`; state both in the caption.
- Set the Matplotlib frame interval to `1000 / fps` ms so the rendered timing
  matches the saved frame rate. A mismatch makes the animation run too fast or
  too slow.
- Hold the first and last frame for 0.5 s when the sequence is not cyclic.
- Loop seamlessly only when the phenomenon is cyclic; otherwise a loop implies
  a cycle that does not exist.
- Keep the camera, lighting, transfer function and colour limits fixed for
  every frame. Only the data changes.
- For volumes, keep the transfer-function control points fixed; if the opacity
  ramp changes, the reader cannot compare frames.
- GIF supports 256 colours per frame. Continuous fields band; use MP4 or APNG
  for smooth gradients, or add contours to make the banding less visible.

## 3. Fixed colour scale

The most common animation defect is a per-frame autoscale: the colour meaning
drifts while the reader watches. Compute the limits once over the whole
series.

```python
import numpy as np

vmin = float(np.nanmin(values))      # whole series, not one frame
vmax = float(np.nanmax(values))
```

Then assert that every rendered frame uses the same normalisation:

```python
def assert_fixed_scale(image, vmin, vmax):
    assert np.isclose(image.norm.vmin, vmin)
    assert np.isclose(image.norm.vmax, vmax)

# call once per rendered frame, before saving it
# assert_fixed_scale(image, vmin, vmax)
```

Record `vmin`, `vmax`, the palette id and the clipping rule in the sidecar.
For signed fields, use a symmetric range around 0 or a stated reference, and
use a diverging palette.

## 4. Keyframes and the static fallback

Every animation ships with a static fallback that carries the same scale.
Choose three to four keyframes:

1. the first frame, or the initial state;
2. the extremum: maximum, minimum, peak rate or peak extent;
3. the last frame, or the final state;
4. optionally a fourth frame at a structural transition.

Compose them as a 1×3 or 2×2 panel figure with one shared colourbar, identical
`vmin`/`vmax`, time labels and the same camera. The fallback is a real figure,
not a screenshot of one frame.

```python
import matplotlib.pyplot as plt
from gsvi.data import volume_field
from gsvi.palettes import to_cmap
from gsvi.presets import rc_context
from gsvi.render import save_figure

x, y, z, values, meta = volume_field(shape=(32, 32, 40))
keyframes = [0, 10, 20, 31]
vmin, vmax = float(values.min()), float(values.max())

with rc_context("nature"):
    fig, axes = plt.subplots(1, len(keyframes), sharex=True, sharey=True)
    for ax, k in zip(axes, keyframes):
        image = ax.imshow(values[k], origin="lower", cmap=to_cmap("inferno"),
                          vmin=vmin, vmax=vmax)
        ax.set_title(f"z = {z[k]:.2f}")
        ax.set_xticks([]); ax.set_yticks([])
    fig.colorbar(image, ax=axes, shrink=0.8, label="Density (a.u.)")
    save_figure(fig, "out/volume_keyframes.png", preset="nature",
                formats=("png", "pdf"),
                meta={"title": "Synthetic volume keyframes",
                      "data": {"synthetic": True, "generator": meta["generator"],
                               "seed": meta["seed"], "vmin": vmin, "vmax": vmax}})
```

## 5. Matplotlib recipe

This recipe animates z-slices; replace the frame axis with time for a 4D field.

`gsvi.render.save_animation(anim, path, *, fps=8, dpi=150, run_qa=True, meta=None)`
saves a deterministic GIF with the Pillow writer, so ffmpeg is not required.
It writes a `.qa.json` sidecar and embeds `meta` in the QA report context; it
does not write a `.meta.json`. Record animation provenance in the caption or a
companion JSON.

```python
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from gsvi.data import volume_field
from gsvi.palettes import to_cmap
from gsvi.presets import rc_context
from gsvi.render import save_animation

x, y, z, values, meta = volume_field(shape=(32, 32, 40))
frames = values[::4]
vmin, vmax = float(values.min()), float(values.max())

with rc_context("nature"):
    fig, ax = plt.subplots()
    image = ax.imshow(frames[0], origin="lower", cmap=to_cmap("inferno"),
                      vmin=vmin, vmax=vmax)
    fig.colorbar(image, ax=ax, label="Density (a.u.)")
    ax.set_xlabel("x (a.u.)")
    ax.set_ylabel("y (a.u.)")

    def update(k):
        image.set_data(frames[k])
        ax.set_title(f"z = {z[::4][k]:.2f}")
        return image

    anim = FuncAnimation(fig, update, frames=len(frames),
                         interval=1000 / 8, blit=False)
    result = save_animation(anim, "out/volume_slices.gif", fps=8, dpi=150,
                            meta={"title": "Synthetic volume slices",
                                  "data": meta, "vmin": vmin, "vmax": vmax})
    plt.close(fig)

print(result["qa"]["verdict"])       # PASS or CONDITIONAL_PASS with a reason
```

`save_animation` QA is structural and raster-based: it checks that the file
exists, is large enough, has usable DPI metadata, a minimum width and basic
ink/blank-band evidence. A `CONDITIONAL_PASS` is common for GIFs and needs a
written reason; it is not a licence to skip the visual checks below.

The Matplotlib and PyVista examples use 8–16 frames so repository runs stay
short; a delivered animation follows the frame-count table above.

## 6. PyVista frame sequence

PyVista does not produce a GIF directly. Render one PNG per timestep with a
fixed camera, then assemble the frames with Pillow. Keep the camera tuple and
the transfer function constant across the loop.

```python
from pathlib import Path
import numpy as np
import pyvista as pv
from PIL import Image
from gsvi.data import volume_field
from gsvi.palettes import to_cmap

x, y, z, values, meta = volume_field(shape=(32, 32, 40))
nz, ny, nx = values.shape

times = np.linspace(0.0, 1.0, 16)
sequence = [values * (1.0 - 0.5 * t) for t in times]   # synthetic amplitude decay
vmin = min(float(frame.min()) for frame in sequence)
vmax = max(float(frame.max()) for frame in sequence)
camera = ((2.2, 2.2, 1.8), (0.0, 0.0, 0.8), (0.0, 0.0, 1.0))
out = Path("out/frames"); out.mkdir(parents=True, exist_ok=True)

pv.OFF_SCREEN = True
for k, frame_values in enumerate(sequence):
    assert frame_values.shape == (nz, ny, nx)
    grid = pv.ImageData(dimensions=(nx, ny, nz))
    grid.origin = (x[0], y[0], z[0])
    grid.spacing = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
    grid["density"] = frame_values.ravel()

    plotter = pv.Plotter(off_screen=True, window_size=(1200, 900))
    plotter.add_volume(grid, scalars="density", cmap=to_cmap("inferno"),
                       clim=(vmin, vmax), opacity=[0.0, 0.0, 0.1, 0.5, 0.9],
                       scalar_bar_args={"title": "Density (a.u.)"})
    plotter.camera_position = camera
    plotter.enable_parallel_projection()
    plotter.screenshot(out / f"frame_{k:03d}.png")
    plotter.close()

frames = [Image.open(p) for p in sorted(out.glob("frame_*.png"))]
frames[0].save("out/volume.gif", save_all=True, append_images=frames[1:],
               duration=125, loop=1)    # 125 ms = 8 fps; loop=1 plays twice
```

The `sequence` list above is a synthetic amplitude decay; replace it with the
real time slices while keeping the global `vmin`/`vmax` and the fixed camera.
`duration` is milliseconds per frame, so `duration=125` matches 8 fps. Use
`loop=0` only for a genuinely cyclic phenomenon; otherwise a finite loop avoids
implying a cycle that does not exist. For a 4D volume, every frame is a full 3D
grid, so the transfer function, camera and lighting must be identical; only the
scalar array changes.

## 7. Plotly, Three.js and Cesium

Plotly frames are declarative and suitable for an interactive HTML supplement:

```python
import numpy as np
import plotly.graph_objects as go
from gsvi.data import volume_field
from gsvi.palettes import get_palette

x, y, z, values, meta = volume_field(shape=(24, 24, 24))
zz, yy, xx = np.meshgrid(z, y, x, indexing="ij")   # matches values shape
colours = get_palette("inferno").colors
colorscale = [[i / (len(colours) - 1), c] for i, c in enumerate(colours)]

frames = []
for t, factor in enumerate(np.linspace(1.0, 0.5, 8)):   # synthetic amplitude sequence
    frames.append(go.Frame(
        data=[go.Volume(
            x=xx.ravel(), y=yy.ravel(), z=zz.ravel(),
            value=(values * factor).ravel(),
            isomin=0.15, isomax=float(values.max()),
            opacity=0.15, surface_count=10,
            colorscale=colorscale, name=f"t={t}",
        )],
        name=f"t={t}",
    ))

fig = go.Figure(data=frames[0].data, frames=frames)
fig.update_layout(updatemenus=[dict(
    type="buttons",
    buttons=[dict(label="Play", method="animate", args=[None])],
)])
fig.write_html("out/volume.html")
```

Plotly static PNG export needs Kaleido, which is missing on this machine; do
not promise a PNG from Plotly here. Ship the HTML plus a PyVista or Matplotlib
static fallback.

Three.js and Cesium are runtime-only web engines. Rules:

- use a fixed timestep or a normalised clock, not wall-clock-dependent motion;
- precompute or cache frames when the field is expensive;
- respect `prefers-reduced-motion` and show the static fallback by default;
- keep the colour map and limits identical to the static figure;
- the web viewer is not a print deliverable; the print figure must stand alone.

## 8. Caption template

> Animation of [variable] ([units]) over [time range], with [dt] per frame at
> [fps] fps ([n] frames). Colour limits are fixed at [vmin, vmax] for all
> frames; [palette id] is used. Keyframes at [t0, t_ext, t_end] are shown in
> [figure/panel]; the full animation is [supplementary file]. Data are
> synthetic ([generator], seed [seed]) and the geography is fictional.

Mandatory caption fields: variable, unit, time range, time step, fps, frame
count, colour limits, static fallback, data provenance. If the animation is a
supplement, the main text must still make sense without it.

## 9. QA checklist

- [ ] Animation passes the gate: motion or sequence is the claim.
- [ ] `vmin`/`vmax` computed over the whole series and asserted per frame.
- [ ] Palette id recorded; no per-frame palette change.
- [ ] Camera, lighting and transfer function fixed across frames.
- [ ] fps and frame count recorded; duration = frames / fps.
- [ ] First and last frames held when the sequence is not cyclic.
- [ ] Static fallback exists with the same scale and camera.
- [ ] Caption contains every mandatory field above.
- [ ] First frame is readable as a still image.
- [ ] Loop seam checked; no unintended jump.
- [ ] GIF banding checked on a continuous field; MP4 or contours if severe.
- [ ] File size within the medium limit; otherwise reduce frames or dpi.
- [ ] `save_animation` `.qa.json` verdict PASS, or CONDITIONAL_PASS with a
      written reason.
- [ ] Synthetic provenance and fictional-geography note included.

```bash
.venv/bin/python -m gsvi qa out/volume_slices.gif --json
.venv/bin/python -m gsvi palette-analyze --id inferno --json
```

# Multidimensional visualization

2.5D, 3D and 4D views of synthetic fields. Use these only when depth or time
carries information that a well-designed 2D chart cannot.

| Script | View | Engine | Data |
|---|---|---|---|
| `01_2p5d_terrain.py` | Oblique 2.5D DEM with draped shading | Matplotlib 3D | `synth_dem(seed=7)` |
| `02_3d_dem.py` | True 3D terrain block in local km coordinates | PyVista (offscreen) | `synth_dem(seed=7)` |
| `03_isosurface.py` | Two nested isosurfaces of a scalar field | PyVista | `volume_field(seed=23)` |
| `04_volume_rendering.py` | Emission/opacity volume rendering | PyVista | `volume_field(seed=23)` |
| `05_animation.py` | 48-frame propagating wave (4D) | Matplotlib + Pillow | analytic synthetic field |

## Rules

- Never mix degrees and kilometres in one 3D coordinate system. Reproject to a
  local metric grid first (this suite uses kilometres east/north).
- State vertical exaggeration; keep the z-axis label explicit (`z (km, ×3)`).
- A scalar bar names its quantity and units; one bar per quantity.
- Camera azimuth/elevation are recorded in `.meta.json` so the view is
  reproducible.
- PyVista renders offscreen; outputs are static PNG or GIF, not interactive
  scenes. The 3D suite needs the `three-d` extra.

## Run

```bash
.venv/bin/python examples/multidimensional/01_2p5d_terrain.py
.venv/bin/python examples/multidimensional/05_animation.py
```

`05_animation.py` writes PNG, PDF, GIF and two QA sidecars (`.qa.json` for the
keyframe, `.anim.qa.json` for the animation).

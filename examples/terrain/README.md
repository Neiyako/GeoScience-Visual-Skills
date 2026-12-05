# Terrain and relief

Terrain-specific products built on a synthetic DEM
(`gsvi.data.synth_dem(shape=..., seed=7)`). For general thematic maps see
`../cartography/`; for 3D surfaces and volumes see `../multidimensional/`.

| Script | Product | Key parameter |
|---|---|---|
| `01_relief_map.py` | Hypsometric tint + multidirectional hillshade + profile | Elevation ramp in metres; hillshade z-factor stated separately |
| `02_slope_aspect.py` | Slope (degrees) and aspect (compass) | Metric spacing; aspect uses a cyclic colour scale |
| `03_profiles.py` | Two terrain profiles with vertical exaggeration | Horizontal distance in km; VE stated on the figure |

## Rules

- Compute slope and aspect with metric cell spacing, not degrees.
- Hypsometric tint, hillshade and slope are three different quantities; never
  merge their legends.
- Vertical exaggeration changes shape, not elevation values. State it.
- A profile must share the map's horizontal datum and show a scale.
- Hillshade is illumination only: do not read elevation from brightness.

## Run

```bash
.venv/bin/python examples/terrain/01_relief_map.py
bash tests/run_all.sh
```

Outputs: PNG + PDF, `.meta.json`, `.qa.json` in `output/`.

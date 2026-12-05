# Examples

Every example is runnable, deterministic and synthetic-only: no network access,
no Natural Earth downloads and no real observations. Each script writes its
figure to `output/` together with a `.meta.json` provenance sidecar and a
`.qa.json` structural report. `tests/run_all.sh` runs all of them and fails on
any `FAIL`, `INSUFFICIENT_EVIDENCE` or `NOT_RUN` verdict.

## Run one example

```bash
.venv/bin/python examples/statistical/01_gradient_bar.py
.venv/bin/python examples/cartography/05_precipitation.py
.venv/bin/python examples/multidimensional/05_animation.py
```

## Run everything

```bash
bash tests/run_all.sh
```

## Suites

| Suite | Count | What it demonstrates | Data |
|---|---:|---|---|
| [`statistical/`](statistical/README.md) | 9 | Cross-disciplinary chart grammar: gradient bars/lines, residuals, violins, correlation matrices, forecast fans, Taylor diagrams, Hovmöller diagrams, journal palettes | `gsvi.data` generators, seeds 19–113 |
| [`cartography/`](cartography/README.md) | 8 | CRS-aware thematic maps: administration, hydrography, DEM, hillshade/slope, precipitation, temperature anomaly, multi-region layout, locator inset | fictional island from `synthetic_geography(seed=31)` |
| [`terrain/`](terrain/README.md) | 3 | Hypsometric relief with profiles, slope/aspect, dual profiles and vertical exaggeration | `synth_dem(seed=7)` |
| [`multidimensional/`](multidimensional/README.md) | 5 | 2.5D surface, PyVista 3D DEM, isosurfaces, volume rendering, time animation | `synth_dem`, `volume_field`, `time_space_field` |
| [`excellent/`](excellent/README.md) | 2 | Journal-grade 2×2 and 2×3 multi-panel compositions combining maps, terrain and statistics | synthetic island + DEM + station series |
| `bad-practices/` | 1 | Deliberate chart/map faults next to corrected versions | synthetic rainfall and station data |
| `../templates/` | 5 | Minimal starting points for statistical, geographic, terrain, 2.5D and 3D work | synthetic |

## Conventions

- **Physical size**: each script declares its figure size in millimetres through
  its preset. Output PNG/PDF dimensions are recorded in `.meta.json` under
  `files_mm`; the QA gate checks that the delivered file matches the declared
  canvas.
- **Palettes**: qualitative palettes are never interpolated; diverging palettes
  are centred on a meaningful zero; jet/rainbow is not used for data.
- **Type**: the house preset prefers Comic Sans MS for Latin and Xiaolai for CJK,
  with Arial/Times/Source Han/Songti as glyph fallbacks. See
  `DESIGN_SYSTEM.md`.
- **Provenance**: `.meta.json` names the generator, seed, sample size and
  transformations; `.qa.json` records every structural check. Neither proves a
  scientific conclusion — inspect the figure at final print size.

## Adding an example

1. Use a generator from `gsvi.data` or document a new deterministic generator.
2. Save through `gsvi.render.save_figure` so metadata and QA stay mandatory.
3. Keep the source free of absolute paths, network calls and random seeds that
   are not fixed.
4. Run `bash tests/run_all.sh`; add the script to `tests/test_examples.py` if it
   is a new suite member.

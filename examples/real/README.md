# Real-data examples

Nine figures built from **real, publicly available data**. They read only the
local cache under `data/real/`; the plotting scripts themselves never touch
the network.

| Figure | Script | Data |
|---|---|---|
| East China 2024 annual mean temperature | `01_east_china_temperature_map.py` | Natural Earth 1:10m boundaries; ERA5 via Open-Meteo |
| East China 2024 climate panel | `02_east_china_climate_panel.py` | Same city series + boundaries |
| Global temperature anomalies | `03_gistemp_anomaly.py` | NASA GISTEMP v4 |
| Mauna Loa CO₂ | `04_mauna_loa_co2.py` | NOAA GML Mauna Loa monthly |
| East China 2.5D terrain | `05_east_china_terrain_2p5d.py` | Terrarium DEM ~1 km, Matplotlib 3D |
| East China hillshade & slope | `06_east_china_hillshade_slope.py` | Terrarium DEM ~1 km, 2×2 terrain derivatives |
| East China 3D terrain | `07_east_china_terrain_3d.py` | Terrarium DEM ~1 km, PyVista surface |
| East China gradient statistics | `08_east_china_gradient_stats.py` | ERA5 city series, value-bound gradients |
| Global gradient statistics | `09_global_gradient_stats.py` | GISTEMP + NOAA CO₂, gradient encodings |

## Fetch the cache (network, once)

```bash
.venv/bin/python scripts/fetch_real_data.py
```

This writes ~1 MB under `data/real/` and `data/real/SOURCES.json`, which
records source URL, licence and retrieval date for every dataset. The DEM is
assembled from Terrarium elevation tiles (Mapzen terrain, AWS Open Data),
zoom 7, ~1 km per cell, cropped to lon 113–123.6°E / lat 22.9–39.6°N and
stored as `data/real/east-china/dem/east_china_dem.npz` with extent metadata
in the sibling `.json`. Negative values are sea floor; there is no vertical
datum correction, so it is for visualisation only.

## Render

```bash
.venv/bin/python examples/real/01_east_china_temperature_map.py
.venv/bin/python examples/real/02_east_china_climate_panel.py
.venv/bin/python examples/real/03_gistemp_anomaly.py
.venv/bin/python examples/real/04_mauna_loa_co2.py
.venv/bin/python examples/real/05_east_china_terrain_2p5d.py
.venv/bin/python examples/real/06_east_china_hillshade_slope.py
.venv/bin/python examples/real/07_east_china_terrain_3d.py
.venv/bin/python examples/real/08_east_china_gradient_stats.py
.venv/bin/python examples/real/09_global_gradient_stats.py
```

Outputs land in `examples/real/output/` as PNG + PDF with `.meta.json`
(provenance) and `.qa.json` (structural QA) sidecars.

## Why these are outside the default gate

`tests/run_all.sh` excludes `examples/real/` because it needs the local cache
and the ERA5 query is fixed to 2024. The rest of the suite stays deterministic
and offline; the gate therefore remains reproducible on a clean CI runner.

## Honest limits

- **Boundaries**: Natural Earth 1:10m is schematic and is **not an official
  map of China**. The figures say so on the canvas; do not use them as an
  administrative-boundary reference.
- **City climate**: Open-Meteo returns ERA5 reanalysis on a ~9 km grid at the
  city query coordinate — not a station observation.
- **GISTEMP / CO₂**: anomalies use the 1951–1980 base period; the CO₂ series is
  the Mauna Loa station record, not a global mean.
- **Terrain**: Terrarium is a visualisation-grade DEM with no vertical-datum
  correction; it is not a survey product. Hillshade and slope are computed on
  the decimated grid and inherit its resolution.
- **Coverage**: 2026 values are partial (through the latest month in the
  downloaded file); annual statements use complete years only.

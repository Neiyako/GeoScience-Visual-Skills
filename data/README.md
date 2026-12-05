# Data policy

**The synthetic examples use deterministic data and perform no network
downloads. The nine real-data examples under `examples/real/` read only the
local cache described below; a single maintenance script,
`scripts/fetch_real_data.py`, performs the downloads.**

## What the demos contain

| Family | Generator | Used by |
|---|---|---|
| Experiment groups (control + two treatments) | `gsvi.data.experiment_groups` | statistical charts |
| Sensor series with 95% intervals | `gsvi.data.sensor_series` | uncertainty / time series |
| Correlated multivariate sample | `gsvi.data.multivariate_sample` | correlation, PCA, pair plots |
| Model ensemble vs observations | `gsvi.data.model_ensemble` | Taylor / target diagrams |
| Propagating space–time pattern | `gsvi.data.time_space_field` | Hovmöller diagrams |
| Fictional island, provinces, rivers, lakes, stations | `gsvi.data.synthetic_geography` | cartography |
| Synthetic DEM and gridded fields | `gsvi.data.synth_dem`, `synth_precip_field`, `synth_temperature_anomaly`, `wind_field` | terrain, thematic maps |
| Synthetic 3D scalar field | `gsvi.data.volume_field` | 2.5D/3D |

The fictional island is **not a real place** and its provinces are not
administrative boundaries. Every map generated from it must carry the
"synthetic geography" note in its caption.

## Real projects

Put authoritative files under `data/real/` and load them with
`gsvi.realdata` (`read_vector`, `read_raster`, `read_netcdf`, `read_hgt`).
The toolkit deliberately ships no download helpers: use the official source
for the jurisdiction and variable (national mapping agency, Natural Earth for
global context, SRTM/Copernicus/ETOPO for terrain, the data provider for
climate fields), record the version and licence, and keep the provenance in the
figure's `.meta.json`.

Ethical and legal notes for real maps:

- administrative boundaries must come from the authoritative mapping agency;
- disputed boundaries need an explicit policy and a source note;
- terrain vertical exaggeration must be stated;
- modelled or interpolated fields must be labelled as such;
- do not use a global Mercator map for area comparisons.

## Cached real data used by `examples/real`

The nine real-data examples read a local cache (about 4.5 MB) produced once by
`scripts/fetch_real_data.py`; the plotting scripts never touch the network.

| Dataset | Path | Source | Licence |
|---|---|---|---|
| East China provinces + China context | `real/east-china/boundaries/*.geojson` | Natural Earth 1:10m | Public domain |
| Rivers and lakes (East China clip) | `real/east-china/boundaries/{rivers,lakes}.geojson` | Natural Earth 1:10m | Public domain |
| Eight city daily series, 2024 | `real/east-china/cities/*.json` | ERA5 via Open-Meteo | Copernicus / CC BY 4.0 |
| Global temperature anomalies | `real/global/gistemp/GLB.Ts+dSST.csv` | NASA GISTEMP v4 | Public data, attribution |
| Mauna Loa CO₂ | `real/global/co2/co2_mm_mlo.csv` | NOAA GML | Public domain |
| East China DEM (~1 km) | `real/east-china/dem/east_china_dem.npz` | Terrarium tiles (Mapzen, AWS Open Data) | Open Data; visualization only |

`real/SOURCES.json` records the exact URLs, licences and retrieval date.
The Natural Earth boundaries are schematic and are **not an official map of
China**; figures using them state that on the canvas.

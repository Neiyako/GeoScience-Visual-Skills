# Excellent compositions

Two journal-grade multi-panel plates that combine the statistical, cartographic
and terrain skills under one layout. Both use synthetic data only.

| Script | Canvas | Panels |
|---|---|---|
| `01_panel_2x2.py` | 183 × 150 mm | (a) provinces, (b) precipitation, (c) sensor series with 95% band, (d) Hovmöller diagram |
| `02_panel_2x3.py` | 183 × 120 mm | (a) study area, (b) DEM + hillshade, (c) precipitation, (d) temperature anomaly, (e) Hovmöller, (f) Taylor diagram |

## What makes them “excellent”

- One shared projection and extent for all maps in a row.
- Panel letters at a consistent position; one shared title and one provenance
  footer rather than per-panel clutter.
- A single colorbar per quantity, with units; no duplicated keys.
- Type floor 6.5 pt; panel letters 10 pt; titles 9 pt.
- Diverging fields centred on zero; qualitative fills never interpolated.
- Delivered PNG/PDF dimensions match the declared canvas (see `files_mm` in
  `.meta.json`).

`GALLERY.md` maps each design lesson to a runnable script and names the source
that inspired it; it does not reproduce third-party figures.

## Run

```bash
.venv/bin/python examples/excellent/01_panel_2x2.py
.venv/bin/python examples/excellent/02_panel_2x3.py
bash tests/run_all.sh
```

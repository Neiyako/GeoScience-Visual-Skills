# Templates

Five runnable starting points. Copy the folder, change the data generator and
the labels, keep the save call so provenance and QA sidecars are written.

| Template | Run | Output |
|---|---|---|
| `statistical/start.py` | `.venv/bin/python templates/statistical/start.py` | `templates/statistical/output/start.png` |
| `geographic/start.py` | `.venv/bin/python templates/geographic/start.py` | projected map, no downloads |
| `terrain/start.py` | `.venv/bin/python templates/terrain/start.py` | hillshade + hypsometric tint |
| `2.5d/start.py` | `.venv/bin/python templates/2.5d/start.py` | Matplotlib 3D surface |
| `3d/start.py` | `.venv/bin/python templates/3d/start.py` | PyVista offscreen DEM |

All use synthetic data. The geographic template uses only the fictional island
geometry, never Natural Earth. The 3D template works in local kilometres, not
degrees, and states its vertical exaggeration.

# Layers and hierarchy

Map legibility is layer discipline. A reader should see the thematic signal
first, the geographic context second, and the furniture last. This reference
fixes the canonical stack, the visual weights, the registration checks and the
multi-region plate rules. Colours come from `design-presets/cartography.yaml`;
palette ids come from `palettes/catalog.yaml`.

## 1. Canonical layer stack

The table is the explicit paint-order rule: lower zorder paints first and
higher zorder paints last. It uses the layer vocabulary and colours fixed by
DESIGN_SYSTEM §4.6; the weights keep the thematic layer dominant. Where that
section's prose lists labels before the graticule, the zorder values here
govern, so labels paint last.

| # | Layer | zorder | Fill / stroke | Weight |
|---|---|---|---|---|
| 1 | Ocean / axes background | 0.0 | `#dce8ee`, flat | no texture, no gradient |
| 2 | Land | 1.0 | `#f2efe9`, no shadow | flat; relief belongs to `terrain-relief` |
| 3 | Coastline | 1.2 | `#8c8c8c` | 0.5–0.7 pt |
| 4 | Rivers / lakes | 2.0–2.5 | river line `gsvi-glacier` mid tone; lake fill water colour | 0.4–0.6 pt lines |
| 5 | Administrative boundaries | 2.0–3.0 | `#8c8c8c` | 0.3–0.5 pt; dashed when subordinate |
| 6 | Thematic raster | 3.0 | semantic palette | alpha 0.65–0.80 over basemap; 1.0 without basemap |
| 7 | Graticule | 4.0–5.0 | `#bdbdbd` | 0.3–0.4 pt, alpha ≤ 0.6 |
| 8 | Labels | 5.0–6.0 | ink `#1a1a1a`; halo 0.8–1.2 pt in land/water colour | 7–9 pt |
| 9 | Furniture | 10+ | ink / highlight | scale bar, north arrow, legend, inset |

Legal inversions, each recorded in the sidecar:

- **Graticule below the thematic raster** when labels are dense or the raster is
  dark. Draw at zorder 2.2 with alpha ≤ 0.35.
- **Boundaries above the thematic raster** when the raster is opaque and
  boundaries are the analytical subject. Keep them 0.3–0.4 pt and never darker
  than the raster's darkest class.
- **Labels above furniture** never; move the furniture instead.

## 2. Visual hierarchy rules

1. **One subject per map.** If two variables compete, use two panels or a
   bivariate design with a stated legend; do not stack two full-strength ramps.
2. **Desaturate the basemap.** Land and water fills are near-neutral by design;
   do not tint them with the thematic palette.
3. **Boundaries are context.** If a boundary is darker than the data, lighten the
   boundary. Administrative lines are not the finding unless the map is about
   administration.
4. **One accent.** `#b5483a` marks the study area, the selected station or the
   current class; do not use it for a second meaning.
5. **Line hierarchy.** Coast 0.5–0.7 pt > river 0.4–0.6 pt > boundary 0.3–0.5 pt
   > graticule 0.3–0.4 pt. The narrowest line must survive print at 0.25 pt.
6. **Label density.** Label only features wider than 8 mm at final print size;
   drop the rest or use leader lines. Never label every polygon in a dense
   choropleth.
7. **Texture as a second channel.** When classes collide in greyscale, add
   hatching or direct labels rather than a ninth colour.

## 3. Vector and raster registration

Registration means the layers describe the same place, not merely that they
share a canvas. Check in a common projected CRS before drawing.

| Check | Pass condition | Tool |
|---|---|---|
| Shared CRS | both layers reprojected to one analysis/display CRS | `to_crs`, `rio.reproject` |
| Raster grid stack | same transform within 0.01 cell, same shape | `rio.transform()`, `rio.shape` |
| Vector-on-raster | vertices fall inside the raster footprint, not in nodata | sample or bounds check |
| Coincident linework | Hausdorff distance ≤ 0.5 cell or ≤ 0.1 mm at print size | `GeoSeries.hausdorff_distance` |
| Nodata | masked before plotting, not rendered as zero | `rio.masked`, `where` |
| Resampling | nearest for categorical, bilinear for continuous | `rasterio.enums.Resampling` |
| Simplification | tolerance ≤ 0.15 mm at final print size | `simplify(tolerance)` |

```python
from rasterio.enums import Resampling

from gsvi.realdata import read_raster, read_vector

raster = read_raster("data/real/field.tif")
units = read_vector("data/real/units.gpkg").to_crs(raster.rio.crs)

xres, yres = (abs(v) for v in raster.rio.resolution())
tolerance = 0.5 * max(xres, yres)

rb = raster.rio.bounds()
vb = units.total_bounds
overlap = not (
    vb[2] < rb[0] or vb[0] > rb[2] or vb[3] < rb[1] or vb[1] > rb[3]
)
assert overlap, "vector and raster do not overlap after reprojection"

# Continuous field: bilinear. Categorical field: Resampling.nearest.
aligned = raster.rio.reproject(
    units.estimate_utm_crs(), resolution=1000, resampling=Resampling.bilinear
)
```

Coincident-line check:

```python
metric = units.estimate_utm_crs()
separation_m = (
    units.to_crs(metric).geometry.reset_index(drop=True).hausdorff_distance(
        official.to_crs(metric).geometry.reset_index(drop=True)
    ).max()
)
print(f"max line separation: {separation_m:.2f} m")
```

If the separation exceeds one cartographic pixel, the layers are not registered;
fix the source or the transformation, never nudge one layer to match the other.

## 4. Formats and how to read them

`gsvi.realdata` wraps local readers. It deliberately performs no downloads.

| Format | Best for | CRS rules | Pitfalls |
|---|---|---|---|
| SHP | legacy vector exchange | `.prj` sidecar is mandatory; often missing | 10-character field names, DBF encoding, 2 GB limit, no mixed geometry |
| GeoJSON | small web-oriented vector | RFC 7946 assumes WGS 84 (CRS84); lon, lat order | no topology; file size grows quickly; precision loss |
| GPKG | preferred vector container | CRS stored per layer; supports multiple layers | specify the layer name when reading |
| GeoTIFF | preferred raster | CRS and transform in tags; nodata tag | missing nodata renders as valid 0; check origin and pixel size |
| NetCDF | gridded fields and time series | CF conventions; `units`, `_FillValue`, `scale_factor` | longitude convention (0–360 vs −180–180), descending latitudes |

```python
from gsvi.realdata import read_netcdf, read_raster, read_vector

boundaries = read_vector("data/real/admin.gpkg")          # GPKG default layer
dem = read_raster("data/real/dem.tif")                    # GeoTIFF
tas = read_netcdf("data/real/tas_2020.nc", variable="tas")  # NetCDF → DataArray
```

For a multi-layer GPKG, read the named layer directly:

```python
import geopandas as gpd

roads = gpd.read_file("data/real/admin.gpkg", layer="roads")
```

For NetCDF, inspect before plotting:

```python
print(tas.dims, tas.attrs.get("units"), tas.attrs.get("_FillValue"))
if float(tas.lon.max()) > 180:
    tas = tas.assign_coords(lon=(((tas.lon + 180) % 360) - 180)).sortby("lon")
```

Normalize longitude only when the file's convention is known; record the change.
Do not assign a CRS to a NetCDF field without the provider's grid specification.

## 5. Multi-region plates and shared legends

A multi-region plate fails when each panel quietly invents its own scale. Enforce:

1. **Same projection parameters** across panels unless the plate's argument is
   the projection difference; state it if so.
2. **Same class breaks.** Compute breaks once from the pooled distribution or
   from a fixed reference; reuse the `BoundaryNorm`/`Normalize` object.
3. **One shared legend or colorbar** when classes are identical. Put it in figure
   coordinates, not inside one panel.
4. **Same palette ids** from `palettes/catalog.yaml`; no per-panel recolouring.
5. **Scale bars on every panel** when extents differ; a shared bar only when the
   scale is identical.
6. **Panel letters and titles** follow `scientific-layout`; the map skill supplies
   the letter position only through the preset.

```python
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm

from gsvi.palettes import to_cmap

breaks = [0, 250, 500, 750, 1000, 1500, 2000]
cmap = to_cmap("gsvi-monsoon")
norm = BoundaryNorm(breaks, ncolors=cmap.N)

# ... draw each panel with cmap=cmap, norm=norm ...
sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
sm.set_array([])
fig.colorbar(sm, ax=axes, orientation="horizontal", fraction=0.06,
             pad=0.08, label=r"Annual precipitation (mm yr$^{-1}$)")
```

If ranges genuinely differ between regions, do not share the legend. Use one
colorbar per row, or direct labels plus a stated range in each panel title.

## 6. Layer checklist

- [ ] Layer inventory exists: format, CRS, units, licence, resolution, nodata.
- [ ] Every layer is in one analysis CRS before measurement and one display CRS
      before drawing.
- [ ] Ocean, land, coast, hydrography, boundaries, thematic, graticule, labels,
      furniture painted in the canonical order or a recorded inversion.
- [ ] Thematic layer is the visual subject; basemap and boundaries are subordinate.
- [ ] Raster nodata masked; categorical raster resampled with nearest.
- [ ] Registration check printed and within tolerance.
- [ ] Multi-region plates reuse one norm, one palette, one shared legend.
- [ ] Label density and line widths survive final print size.

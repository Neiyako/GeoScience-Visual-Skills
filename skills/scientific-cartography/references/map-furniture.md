# Map furniture

Furniture is evidence: it tells the reader how big, how oriented and how located
the map is. It is not decoration. Every element below has a validity condition;
when the condition fails, omit the element rather than draw a misleading one.
Helpers live in `gsvi.cartography`; preset tokens come from
`design-presets/cartography.yaml`.

## 1. Scale bar on true ground width

`gsvi.cartography.scale_bar` measures the map's ground width at the central
latitude with a WGS 84 geodesic, rounds the bar to a cartographic number and
draws it in axes coordinates so layout changes do not move it.

```python
from gsvi.cartography import scale_bar

info = scale_bar(ax, location=(0.06, 0.05), segments=4, preset="cartography")
# info -> {"length_km": <rounded 22% of ground width>, "fraction": ..., "x0": 0.06, "y0": 0.05}
```

| Rule | Value / condition |
|---|---|
| Bar length | 15–30% of the map's ground width (target 20–25% before rounding) |
| Preferred numbers | 1, 2, 2.5, 5 × 10ⁿ (`nice_number`) |
| Segments | 2–5, alternating ink and white, 0.5 pt outline |
| Units | metres below 1 km, kilometres above; one unit only |
| Reference latitude | the map's central latitude; state it if scale varies |
| Placement | lower left or lower right, over empty water or land, never over labels |
| Global maps | omit, or state "nominal scale at 45°N"; do not imply one scale |
| Polar / antimeridian | verify manually; the helper's extent measurement can fail there |

The bar is only honest when the map scale is approximately constant across the
sheet. Conic and azimuthal projections change scale away from the standard
parallels; a single bar then represents the centre, not the corners. For a
continent-scale Albers map, a bar at the central latitude is acceptable if the
caption says so.

The helper measures the back-projected axes frame. On conic or azimuthal maps the
rectangular frame can widen the longitude span at the central latitude, so check
the bar against the centreline before publication:

```python
from pyproj import Geod

lon0, lon1, lat_min, lat_max = [0, 10, 40, 50]  # the extent passed to set_extent
lat_mid = (lat_min + lat_max) / 2
geod = Geod(ellps="WGS84")
_, _, centreline_m = geod.inv(lon0, lat_mid, lon1, lat_mid)
centreline_fraction = info["length_km"] * 1000 / centreline_m
```

If the centreline fraction differs materially from the 20–25% target, adjust
`length_km` and record the chosen ground width in the caption.

Check the arithmetic independently:

```python
from gsvi.cartography import nice_number

assert nice_number(37.2) == 50.0
assert nice_number(0.42) == 0.5
```

`nice_number` returns a value from {1, 2, 2.5, 5} × 10ⁿ. A bar labelled 37 km is
a sign the number was not rounded; a bar labelled 0.03 km on a regional map is a
unit error.

## 2. North arrow

`gsvi.cartography.north_arrow(ax, location=(0.93, 0.88), rotation_deg=0.0)` draws
a compact arrow in axes coordinates. It is only meaningful when north is up.

| Situation | Action |
|---|---|
| North-up cylindrical or plate carrée | arrow at upper right, label `N` |
| Conic with vertical central meridian | arrow acceptable only near the central meridian; graticule convergence across the map must be ≤ 5° |
| Oblique or rotated projection | omit, or rotate with `rotation_deg` and state the reference meridian |
| Polar stereographic | the pole is the map centre; a conventional upward `N` is wrong. Label the prime meridian or point inward along the central meridian and say "grid north" |
| Globe / orthographic | omit; the graticule carries orientation |

Meridian convergence on a conic is approximately Δλ × sin(φ). At 45°N, a 20°
longitude span gives about 14° of convergence; a single vertical arrow is then
misleading. Omit the arrow or add a north reference line.

Never use the arrow to assert a north-up orientation that the projection does
not have. A wrong arrow is worse than no arrow.

```python
from gsvi.cartography import north_arrow

north_arrow(ax, location=(0.93, 0.88))  # valid only when north is up
```

## 3. Graticule

| Map scale | Longitude interval | Latitude interval |
|---|---|---|
| Global | 30° or 60° | 30° |
| Continental | 10° | 10° |
| Regional | 5° or 2° | 5° or 2° |
| Local | 1° or 30′ | 1° or 30′ |

```python
gl = ax.gridlines(draw_labels=True, xlocs=range(0, 11, 2),
                  ylocs=range(40, 51, 2), linewidth=0.3,
                  color="#bdbdbd", linestyle="--")
gl.top_labels = False
gl.right_labels = False
```

Rules:

- Label one bottom/left pair only; duplicate labels on all four sides add clutter.
- Format with `fmt_lon` / `fmt_lat`: `100°E`, `35°N`, `0°`; no leading zeros, no
  trailing `.0`. `fmt_lonlat(lon, lat)` gives `(100°E, 35°N)`.
- Use a true minus sign (U+2212) for numeric negative values in annotations;
  hemisphere letters avoid the issue entirely.
- Choose intervals that divide the extent; a 7° interval on a 10° extent
  produces an unlabeled edge.
- Graticule lines are 0.3–0.4 pt, `#bdbdbd`, alpha ≤ 0.6. They must never compete
  with the thematic raster.
- On a dense label plate, draw the graticule below the thematic layer (see
  `layers-and-hierarchy.md`) or reduce alpha to 0.25.

## 4. Locator inset

Purpose: show where the study area sits within a larger context. The inset is
not a second data map; it carries context only.

| Rule | Value |
|---|---|
| Size | 20–30% of the parent axes width and height; never more than 30% |
| Context extent | at least 3× the study-area span in each direction |
| Study-area box | `#b5483a`, 0.9 pt, no fill (`study_area_box`) |
| Labels / graticule | none inside the inset |
| Placement | over empty water, or outside the map frame; never over thematic data |
| Border | 0.5–0.8 pt ink; same preset as the parent |

`gsvi.cartography.add_locator_inset(fig, parent_ax, study_extent=[...],
loc="upper left", width=0.26, height=0.26, projection=..., extent=...,
scale="110m", preset="cartography")` exists for real-data maps. It builds the
inset with Natural Earth land, borders and coastlines and a study-area box.

**Do not call it in bundled synthetic examples.** The first call reads Natural
Earth data from the network (or a pre-populated cartopy cache), which violates
the repository's no-download policy. For synthetic maps, with
`geo = synthetic_geography()` and the parent `fig`/`ax` already built, construct
the inset from the same fictional geometry:

```python
import cartopy.crs as ccrs
from gsvi.cartography import study_area_box

pos = ax.get_position()
iax = fig.add_axes(
    [pos.x0 + 0.01 * pos.width, pos.y1 - 0.27 * pos.height,
     0.26 * pos.width, 0.26 * pos.height],
    projection=ccrs.PlateCarree(),
)
iax.set_facecolor("#dce8ee")
iax.set_extent([-2, 12, 38, 52], crs=ccrs.PlateCarree())
iax.add_geometries([geo["land"]], ccrs.PlateCarree(),
                   facecolor="#f2efe9", edgecolor="#8c8c8c", linewidth=0.4)
study_area_box(iax, [0, 10, 40, 50])
iax.set_xticks([])
iax.set_yticks([])
```

The manual recipe uses only `synthetic_geography()` geometries and performs no
I/O. Record in the sidecar which locator path was used.

## 5. Legends and colorbars

| Case | Furniture |
|---|---|
| One map, continuous field | vertical colorbar, variable + units, outline off |
| One map, classes | discrete legend or stepped colorbar, breaks stated |
| Multi-region plate, identical classes | one shared legend/colorbar for the whole plate |
| Multi-region plate, different ranges | one colorbar per row, or direct labels with ranges in titles |
| Qualitative land cover | legend with ≤ 8 entries; direct labels when > 6 |
| Diverging anomaly | symmetric legend centred on 0, not on the sample mean |

Rules:

- One legend per plate when classes are identical; repeating the same legend in
  every panel is noise.
- Put shared furniture in figure coordinates (`fig.colorbar(..., ax=axes)`), not
  inside one panel's data area.
- Units in the label: `Annual precipitation (mm yr$^{-1}$)`, not `Precipitation`.
- Keep the class breaks visible; a smooth colorbar without breaks hides the
  classification.
- Legend font 7–8 pt; frame off; no legend over data.

## 6. Title, caption and source line

A map is not finished until it says what it shows and where the boundaries came
from.

| Element | Minimum content |
|---|---|
| Title | variable + area + period, e.g. "Annual precipitation, synthetic island, 2020" |
| Caption | projection + datum + resolution + boundary source/date + synthetic note |
| Source line | provider, dataset version, licence |
| Synthetic maps | "Synthetic geography for method demonstration; not a real place." |

Example caption:

> Annual precipitation on the fictional synthetic island. Albers Equal Area
> (central meridian 5°E, standard parallels 41.7°N/48.3°N, WGS 84). Boundaries
> are synthetic Voronoi sectors, not administrative units. Synthetic geography
> for method demonstration; not a real place.

The caption must agree with `.meta.json`: same projection, same palette ids, same
data provenance. If they disagree, the figure is not reproducible.

## 7. Placement and collision checks

1. Reserve a furniture zone before placing data; do not discover collisions after
   rendering.
2. Scale bar lower left/right; north arrow upper right; locator inset upper left
   over water; legend outside the map frame.
3. Keep 2 mm clearance between furniture and labels at final print size.
4. Text over raster gets a 0.8–1.2 pt halo or a white box with 0.85 alpha.
5. Run the structural checks; they catch overflow and overlap but not meaning.

```bash
.venv/bin/python -m gsvi qa out/island_precip.png --json-out out/island_precip.cli-qa.json
```

Relevant check ids: `figure.text_inside_canvas`, `visual.text_overlap`,
`visual.legend_inside_canvas`, `scientific.colorbar_label`,
`visual.min_font_size`.

## 8. Furniture checklist

- [ ] Scale bar length 15–30% of ground width (target 20–25%), rounded to a cartographic number,
      units stated, reference latitude stated if scale varies.
- [ ] North arrow only on a north-up map; absent or corrected on conic, oblique
      and polar maps.
- [ ] Graticule interval fits the scale; labels on one side pair only; 0.3–0.4 pt.
- [ ] Locator inset ≤ 30% of the parent, 3× context extent, study box in `#b5483a`.
- [ ] No-download rule respected: synthetic inset built from `synthetic_geography`,
      or a documented Natural Earth cache for real-data projects.
- [ ] One shared legend per plate; units and breaks stated.
- [ ] Caption, source line and sidecar agree on projection, provenance and
      synthetic status.
- [ ] Furniture does not cover data or collide with labels at final print size.

# Routing Rules

Companion to `SKILL.md`. This file decides the lead skill, keeps the two
visualization lines separate, and defines how their panels combine. Routing is
driven by the question and the data, never by which library is convenient.

## 1. Directives

1. One lead skill per figure; support skills may add rules but never take over the grammar.
2. The statistical line is domain-neutral: biology, medicine, engineering, social science and geoscience use the same chart grammar.
3. The cartographic line owns coordinates, CRS, projections, map layers and map furniture. These never leak into statistical panels.
4. Composite figures combine panels, not grammars. A map panel stays a map; a chart panel stays a chart.
5. Synthetic data first. Demo and teaching figures use `gsvi.data`; no download, no network call, no real-data acquisition step.
6. If the route cannot be decided from the question and data, ask one question. Never guess silently.

## 2. Separation contract

| Concern | Domain-neutral statistical line (`statistical-charts`) | Spatial line (`scientific-cartography`, `terrain-relief`) |
|---|---|---|
| Coordinate meaning | Generic x/y in data units (seconds, doses, expression, years) | Longitude/latitude or projected x/y with a stated CRS |
| Projection | Forbidden | Required; stated in the caption |
| Map furniture | Forbidden: no scale bar, north arrow, graticule or locator inset | Owned: scale bar, north arrow, graticule, inset, neatline |
| Boundaries | Not applicable | Authoritative boundaries or the fictional-island fixture, labelled |
| Elevation | Not applicable | Hypsometric tints, hillshade, slope, aspect, relief profile |
| Vocabulary | Distribution, relationship, comparison, trend, uncertainty, effect size | Extent, datum, projection, graticule, legend, scale |
| Data container | Tidy table, matrix, space–time array | GeoDataFrame, shapely geometry, GeoTIFF, DEM, NetCDF with CRS |
| Default frame | Chart axes with units | Map frame with geographic ticks and furniture |
| Discipline scope | Any field, interchangeable examples | Earth, environmental and geographic sciences |

Terrain sub-contract: `terrain-relief` owns the DEM, hillshade, slope/aspect
metrics and vertical-exaggeration honesty; `scientific-cartography` owns the base
map, projection and furniture; `multidimensional-visualization` owns the 2.5D/3D
expression. A relief figure may invoke all three, in that order.

## 3. Lead-skill predicate

Use this precedence when a planner script must pick one lead. A DEM is both
spatial and relief, so terrain must be tested before cartography; an explicit
3D/4D expression outranks both because the expression is the message.

```python
def lead_skill(request: dict, data: dict) -> str:
    if request.get("expression") in ("2.5d", "3d", "4d"):
        return "multidimensional-visualization"
    if request.get("terrain") or data.get("dem"):
        return "terrain-relief"
    if data.get("crs") or request.get("map_furniture"):
        return "scientific-cartography"
    return "statistical-charts"
```

`request["expression"]` is one of `2d`, `2.5d`, `3d`, `4d`; `data["dem"]` is true
for an elevation raster; `data["crs"]` is an EPSG code or geographic string;
`request["map_furniture"]` is true when a scale bar, north arrow, inset, graticule
or boundary layer is explicitly required.

## 4. Request-to-skill table

| Request | Lead | Support | Reason |
|---|---|---|---|
| "Which chart shows this distribution?" | `statistical-charts` | `color-intelligence` | Domain-neutral chart grammar. |
| "Raincloud / violin / gradient bar" | `statistical-charts` | `color-intelligence` | Chart form first, gradient second. |
| "Show the 95% CI / significance" | `statistical-charts` | `typography` | Uncertainty vocabulary. |
| "Taylor diagram for four models" | `statistical-charts` | `color-intelligence` | Model-evaluation chart, no CRS. |
| "Correlation matrix / PCA biplot" | `statistical-charts` | `color-intelligence` | Matrix or biplot axes are not geographic. |
| "Hovmöller diagram of this field" | `statistical-charts` | `scientific-layout` | Space–time chart; geography optional, not required. |
| "Bar chart by province" | `statistical-charts` | `typography` | Province names are categories unless geometry is present. |
| "Map this raster / station field" | `scientific-cartography` | `color-intelligence` | CRS, projection and layers. |
| "Add a scale bar / north arrow / inset" | `scientific-cartography` | `typography` | Map furniture. |
| "Land-cover or soil-class map" | `scientific-cartography` | `color-intelligence` | Qualitative palette on a spatial layer. |
| "Hillshade / slope / aspect / DEM" | `terrain-relief` | `scientific-cartography` | Relief metrics and vertical exaggeration. |
| "3D terrain block" | `multidimensional-visualization` | `terrain-relief`, `scientific-layout` | 3D expression plus relief rules. |
| "3D surface / volume / isosurface / point cloud" | `multidimensional-visualization` | `scientific-layout` | Third dimension is the message. |
| "Animate a field through time" | `multidimensional-visualization` | `scientific-layout` | Animation plus a required static fallback. |
| "Map plus a time series beside it" | `scientific-cartography` + `statistical-charts` | `scientific-layout` | Composite: map panels and chart panels. |
| "Map with an inset chart" | `scientific-cartography` | `statistical-charts`, `scientific-layout` | Inset belongs to cartography; chart grammar stays statistical. |
| "Multi-region maps with one shared legend" | `scientific-cartography` | `scientific-layout` | Shared extent, projection and legend. |
| "Journal figure for Nature" | Route by content | `typography`, `scientific-layout` | Venue changes sizes and typography, not the line. |
| "Why does this figure look wrong?" | `rendering-qa` | the original lead skill | Diagnosis, not planning. |
| "Pick a palette for anomalies" | `color-intelligence` | — | Palette role only. |

## 5. Data-signal tests

| Signal | Route | Test |
|---|---|---|
| EPSG code, `.crs`, geographic lon/lat columns used as position | `scientific-cartography` | CRS is declared and coordinates are the position, not a generic axis. |
| Shapely geometry or GeoDataFrame | `scientific-cartography` | Geometry column present; CRS known. |
| Raster with a geotransform and thematic values | `scientific-cartography` | Raster maps to an extent; no relief message. |
| Raster whose values are elevation | `terrain-relief` | Units are metres; relief is the message. |
| Array with shape `(z, y, x)` or a scalar volume | `multidimensional-visualization` | Three measured dimensions or a volume field. |
| Long-format table with a time index | `statistical-charts` | Time is an ordered axis, not a coordinate pair. |
| Space–time matrix `(time, space)` | `statistical-charts` | Hovmöller grammar; no projection needed. |
| Province names as a categorical column | `statistical-charts` | No geometry; categories only. |
| Coordinates in a PCA or ordination plot | `statistical-charts` | Axes are components, not geographic positions. |
| Map requested but no CRS exists | Stop and ask | A schematic without CRS is not a geographic map and must not carry a scale bar. |

Rule: coordinates without a declared CRS are not a map. A map without a CRS must
be labelled schematic, must not show geographic ticks or a scale bar, and must not
claim a location.

## 6. Composite patterns

| Pattern | Layout | Rules |
|---|---|---|
| A. Map + one chart | Two panels, map 60–65% of width; 183 mm wide | One font theme, one registry; map keeps projection, chart keeps Cartesian axes. |
| B. Map + row of charts | 2×3 or 2×2; map spans one row or one column | Shared time axis across charts; map legend separate from chart legend. |
| C. Chart + locator inset | Inset 20–30% of parent axes, corner placement | Inset is cartographic furniture; it must not become a second data panel. |
| D. Multi-map + shared bar | Small multiples with identical extent and projection | One colorbar only if variable, units and range match. |
| E. 2D map + 3D terrain inset | 3D inset 25–35% of map panel | 3D follows the justification rule; vertical exaggeration stated. |

Combination procedure:

1. The map panel fixes extent, CRS and layer order first. Record them in the handoff.
2. Chart panels are built independently on Cartesian axes with their own units and uncertainty.
3. `scientific-layout` composes with one preset, one font theme and one panel-letter convention.
4. The registry is shared before rendering: same variable → same palette id; same units and range → one labelled colorbar; otherwise separate bars.
5. The caption separates claims: map caption names CRS, source and synthetic status; chart caption names n and uncertainty.
6. QA runs on the composed figure, not on individual panels alone.

## 7. Handoff contracts between skills

| Lead or support | Needs from the director | Delivers |
|---|---|---|
| `statistical-charts` | Tidy data, question, classification, registry, output spec | Chart panels, axis and uncertainty treatment |
| `scientific-cartography` | Geometry/raster, CRS, extent, layer order, palette ids | Map panel with projection and furniture |
| `terrain-relief` | DEM, vertical exaggeration, lighting direction, palette ids | Relief panel with stated VE |
| `multidimensional-visualization` | Array shape, variable roles, view, lighting, fallback plan | 2.5D/3D/4D panel or animation plus static fallback |
| `color-intelligence` | Variable roles and data ranges | Palette ids and analysis evidence |
| `typography` | Venue, language mix, output format | Font theme, sizes, embedding checks |
| `scientific-layout` | Panel list, widths, shared scales, label convention | Composed figure |
| `rendering-qa` | Rendered files and handoff | Five-state verdict and check evidence |

## 8. Ambiguity resolution

Resolve in this order:

1. An explicitly named chart or map wins if it is compatible with the data.
2. A declared CRS or geometry sends the figure to the spatial line.
3. A DEM or relief metric sends it to `terrain-relief`.
4. An explicit 3D/4D request sends it to `multidimensional-visualization`, subject to the justification test.
5. A mix of map and chart components becomes a composite route, not a single lead.
6. Uncertainty, inference or model evaluation pulls the chart panel to `statistical-charts`.
7. If two readings remain, ask: "What decision does the figure support, and is a location the message?" One answer settles the route.

Do not silently down-convert spatial data into a statistical chart. If a user
supplies coordinates but wants a scatter, keep generic x/y labels, remove map
furniture, and record the choice in `notes`.

## 9. Stop and rejection rules

- No question or no decision → stop at intake; a rendering request is incomplete.
- Spatial request with no CRS → stop and ask, or mark the output schematic with no geographic claims.
- Request to download real data for a demo → refuse; use a `gsvi.data` fixture or user-supplied files under `data/real/`.
- 2.5D/3D/4D without a justification sentence → downgrade to 2D.
- Animation without a static fallback → require both before rendering.
- Palette id not present in `palettes/catalog.yaml` → stop; run the catalog instead of inventing hex values.
- Preset id not present in `design-presets/` → stop; do not hand-roll a theme.

## 10. Anti-patterns

| Anti-pattern | Why it fails | Correct route |
|---|---|---|
| Putting a graticule on a scatter plot | Implies a geographic position that does not exist | `statistical-charts` with generic axes |
| Calling a province bar chart a map | Province names are categories | `statistical-charts` unless geometry is supplied |
| Using a map frame for a time series | Mismatches the grammar and wastes space | `statistical-charts` |
| Rendering 3D to look modern | Perspective hides differences and adds occlusion | 2D unless a measured z exists |
| Sharing one colorbar across different variables | Suggests an equivalence that is false | Separate labelled bars |
| Adding a north arrow to a schematic | Claims orientation without a CRS | No furniture on schematics |
| Treating a DEM as a generic raster | Ignores relief semantics and vertical exaggeration | `terrain-relief` |
| Routing by installed library | The task, not the environment, picks the grammar | Follow the predicate in section 3 |
| Combining panels by copying one axes style | Blends map and chart grammars | Compose panels with `scientific-layout` |
| Downloading boundary data "for realism" | Slow, licensing risk, and unnecessary for method demos | Fictional island from `gsvi.data` |

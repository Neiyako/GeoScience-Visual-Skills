# Data integrity

A map can be technically well rendered and still be false. This reference fixes
the boundary hierarchy, the disputed-boundary policy, the synthetic-data rule and
the provenance record that every cartographic figure must carry.

## 1. Authority hierarchy for boundaries

Use the highest available source. Lower levels are context, not authority.

| Rank | Source | Allowed use | Not allowed |
|---|---|---|---|
| 1 | National mapping agency / official boundary commission of the jurisdiction | legal and administrative boundaries | — |
| 2 | Official regional or statistical agency with a boundary mandate | administrative and statistical units | legal claims outside its mandate |
| 3 | International authoritative source (UN, official bilateral treaties) | international boundaries | subnational detail |
| 4 | Natural Earth | small-scale global context, coastlines, locator insets | legal or administrative claims |
| 5 | OpenStreetMap or other crowd-sourced data | context with attribution and date | authority for a disputed or legal boundary |
| 6 | Hand-digitized, traced or screenshot-derived lines | never | any boundary depiction |

Rules:

- **No hand-drawn administrative lines.** If an authoritative file does not
  exist, omit the boundary layer and say so in the caption. A traced line is an
  invented claim, not a simplification.
- **Study-area boundaries are not administrative boundaries.** If you draw a
  custom clip or basin outline, label it "study area" and source it; do not style
  it like an official border.
- **Analytical constructs are not boundaries.** Voronoi cells, buffers, Thiessen
  polygons and clustering regions must be labelled as analytical constructs.
- **Record the source date.** Boundaries change; a 2015 file cannot support a
  2024 claim without a note.
- **Match the scale to the source.** A 1:10,000,000 global boundary file cannot
  support a 1:50,000 local map. Coarser geometry is a generalization, and the
  caption should say so.

## 2. Disputed-boundary policy

There is no neutral default. Choose one policy, state it in the caption, and
apply it consistently across the plate.

| Policy | Depiction | Caption requirement |
|---|---|---|
| Authoritative-source depiction | the official source's line and name | name the source, version and date; state that the depiction follows it |
| De facto / de jure dual | two line styles with a legend | name both sources; do not merge them into one line |
| Omit disputed lines | coastlines and undisputed boundaries only | "Disputed boundaries are not shown" plus the reason |
| Neutral dashed status | dashed line labelled "status unresolved" | state the authority for the status and avoid a de facto claim |

Never:

- draw a "compromise" line that no source publishes;
- colour a disputed area as if sovereignty were settled;
- use one party's name for a disputed feature without attribution;
- hide the dispute in a footnote that the figure does not reference;
- switch policy between panels of the same plate.

Institutional policy wins. If a journal, agency or government client has a
boundary policy, follow it and record it; do not substitute your own.

## 3. Synthetic-island policy (bundled examples)

The repository's cartography examples use `gsvi.data.synthetic_geography()`: a
Fourier-perturbed island, Voronoi "Sector A…" provinces, synthetic rivers, lakes
and stations. It is **fictional**, even though its default extent falls inside a
real geographic frame.

| Rule | Implementation |
|---|---|
| Every synthetic map carries the note | caption and `.meta.json`: "Synthetic geography for method demonstration; not a real place." |
| No real names | provinces are "Sector A", "Sector B", …; never a real country, province or city |
| No real boundaries | the island has no administrative status; do not overlay real borders |
| No mixed truth | do not combine synthetic coastlines with real coastlines in one map and imply consistency |
| Provenance fields | `synthetic: true`, `generator`, `seed`, `note` |
| Reproducibility | the same seed must reproduce the same island and overlays |

The note string is canonical: use it verbatim in the figure, the caption and
`.meta.json`; do not paraphrase it per figure.

```python
from gsvi.data import synthetic_geography

geo = synthetic_geography(extent=(0, 10, 40, 50), seed=31)
assert geo["meta"]["synthetic"] is True
assert geo["meta"]["generator"] == "synthetic_geography"
```

The seed is part of the figure's identity. Changing it changes the island; record
it in the sidecar so the figure can be reproduced.

## 4. Real data: local files only

The toolkit ships no download helpers. Real projects place authoritative files
under `data/real/` and load them with `gsvi.realdata`:

```python
from gsvi.realdata import read_netcdf, read_raster, read_vector

boundaries = read_vector("data/real/admin_units.gpkg")
elevation = read_raster("data/real/dem.tif")
temperature = read_netcdf("data/real/tas_2020.nc", variable="tas")
```

For each real layer record:

- provider and dataset name;
- version or acquisition date;
- licence and redistribution constraints;
- source CRS and datum;
- resolution or scale;
- nodata convention;
- the transformation used to reach the analysis CRS.

"Do not download inside the figure script" is a reproducibility rule, not only a
time-saving rule: a figure that fetches a live layer cannot be rebuilt from the
repository alone.

## 5. Transformation integrity

| Operation | Rule |
|---|---|
| Reprojection | record source and target CRS; do not silently reproject during plotting |
| Resampling | nearest for categorical, bilinear for continuous; record the method |
| Smoothing | never smooth categorical classes; label any continuous smoothing |
| Aggregation | state mean/sum/max, denominator and missing-data handling |
| Generalization | simplify at print scale; keep the unsimplified source for measurement |
| Classification | fix breaks before rendering; reuse them across panels |
| Nodata | mask before plotting; never render nodata as zero |
| Truncation | a clipped colour range needs a note and a stated range |
| Outliers | never hide them; use a stated robust range or an inset |

A map of a derived quantity must state the derivation. "Density" without a
denominator, "anomaly" without a reference period, and "change" without two dates
are incomplete claims.

## 6. Provenance record and sidecar

`gsvi.render.save_figure` writes `.meta.json` and `.qa.json`. The `meta` argument
carries the scientific record; use these keys consistently.

```python
from gsvi.render import save_figure

save_figure(
    fig, "out/island_precip.png", preset="cartography",
    formats=("png", "pdf"),
    meta={
        "title": "Annual precipitation, synthetic island, 2020",
        "data": {
            "synthetic": True,
            "generator": "synth_precip_field",
            "seed": 11,
            "note": "Synthetic geography for method demonstration; not a real place.",
        },
        "crs": {
            "source": "EPSG:4326",
            "analysis": "EPSG:8857",
            "display": "Albers Equal Area; lon0=5; lat0=45; parallels=(41.7, 48.3)",
        },
        "boundaries": {
            "source": "synthetic Voronoi sectors",
            "policy": "no real administrative boundaries",
        },
    },
)
```

Equivalent record for a real project:

```yaml
data:
  layer: admin_units
  path: data/real/admin_units.gpkg
  source: "National Mapping Agency, Administrative Boundaries, 2024-01"
  version: "2024.1"
  licence: "CC-BY-4.0"
  source_crs: "EPSG:4490"
  analysis_crs: "EPSG:8857"
  display_crs: "Albers Equal Area; lon0=105; lat0=36; parallels=(25, 47)"
  resolution: "1:1,000,000"
boundaries:
  policy: "authoritative-source depiction"
  disputed: "not shown; see caption"
```

The `retrieved` field, if used, refers to a user-supplied file; the toolkit itself
never fetches it.

## 7. Integrity checks and red flags

| Check | PASS evidence |
|---|---|
| Boundary source named | provider, dataset, version/date, licence in sidecar |
| Disputed policy stated | caption sentence names the policy |
| No hand-drawn lines | every boundary layer resolves to a file or is labelled analytical |
| CRS provenance complete | source, analysis and display recorded; datum named |
| Units and period stated | title/legend/colorbar carry them |
| Class breaks stable | same breaks in every panel; recorded |
| Nodata masked | no zero-valued holes |
| Synthetic note present | caption and sidecar |
| Reproducible | seed, generator, script path and preset recorded |
| QA verdict | PASS, or CONDITIONAL_PASS with a written reason |

Red flags that should stop a map:

- an administrative boundary with no source file;
- coastlines and borders that do not meet at the same vertex set;
- a scale bar whose length was chosen to look round rather than measured;
- an equal-area claim contradicted by a Mercator graticule;
- a synthetic layer presented as observation;
- different class breaks between panels without a note;
- a diverging ramp centred on the sample mean instead of zero;
- a "density" map without a denominator;
- a disputed boundary drawn as a single undisputed line.

## 8. Integrity checklist

- [ ] Boundary layer has an authoritative source, version and date.
- [ ] Disputed-boundary policy chosen, applied consistently and stated in the caption.
- [ ] No hand-digitized administrative line anywhere in the figure.
- [ ] Study-area and analytical boundaries are labelled as such.
- [ ] Synthetic maps carry the fictional note in the caption and sidecar.
- [ ] Source, analysis and display CRS plus datum recorded.
- [ ] Resampling, smoothing, aggregation, generalization and classification recorded.
- [ ] Nodata masked; units and time period stated.
- [ ] `.meta.json` and `.qa.json` written; caption and sidecar agree.
- [ ] `gsvi qa` verdict is PASS or a justified CONDITIONAL_PASS; FAIL blocks release.

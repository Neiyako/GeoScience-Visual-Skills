---
name: rendering-qa
description: "Evidence-based rendering QA for scientific figures in any field. Runs the checks this repository actually implements — Matplotlib figure structure, raster metadata and ink, PDF page geometry and font embedding, and perceptual image regression — and separates them from the scientific, visual and output checks a human must perform: data completeness, units, CRS/projection, numerical mapping, boundary accuracy, ranges, provenance, uncertainty, contrast, font size, line weights, occlusion, legend, text overlap, hierarchy, whitespace, DPI, pixel size, physical size, PNG/PDF/SVG/TIFF validity and font embedding. Returns exactly one of PASS, CONDITIONAL_PASS, FAIL, INSUFFICIENT_EVIDENCE or NOT_RUN with evidence, never a single score. Use before submission or release, after a preset/template change, when a figure looks wrong, or when compiling a QA report. Triggers: figure QA, rendering QA, preflight, publication-ready, visual check, regression, QA report. 触发词：出图质检、渲染检查、图表检查、投稿前检查、视觉检查、图像回归。"
---

# Rendering QA (Evidence-First)

Rendering QA is the last gate before a figure is called publication-ready. It is
cross-cutting: it serves domain-neutral statistical charts and geographic maps
alike, and it owns evidence collection, verdicts and the iteration loop — not
chart selection, palette design or layout.

The automated suite in `tools/gsvi/qa` is deliberately conservative. It can
prove a structural defect (text outside the canvas, a 4 pt label, missing DPI
metadata, an unembedded PDF font); it cannot prove scientific correctness or
visual quality. Treat an automated pass as "no structural defect found", never
as "publication-ready".

**Mandatory design gate.** Agent-generated figures must go through
`gsvi.design.DesignSession` and the rules in `DESIGN_CONSTITUTION.md`. The
session loads the Constitution and DesignTokens, initializes the rendering
adapter, audits the live figure, auto-corrects only safe deviations, saves,
audits the actual PNG/PDF/SVG artifacts, and quarantines a failed STRICT
delivery. `save_figure` alone is a legacy structural writer: it does not by
itself prove design compliance. A design verdict is a third, independent QA
line (`.design-qa.json`), never merged into scientific or visual QA.

Every report names exactly one of five verdicts — `PASS`, `CONDITIONAL_PASS`,
`FAIL`, `INSUFFICIENT_EVIDENCE`, `NOT_RUN` — and cites the evidence. There is
no numeric score and no averaging away a failure. A palette-level or
font-level pass is not a figure-level pass. A check-level `not_run` is never a
pass.

## When to use

Use this skill when:

- a figure is about to be submitted, published, presented or handed to a
  collaborator as final;
- a preset, palette, font, layout, engine or data fixture changed and the
  rendered output must be re-approved;
- a figure "looks wrong", differs from a previous version, or a regression
  comparison is requested;
- a QA report with evidence is required for review, a release checklist or a
  reproducibility record;
- the request is about checking a rendered figure rather than designing one.

Do not use it to choose a chart, palette or layout, to validate the underlying
science, or to hide missing data. Route design questions to
`statistical-charts`, `scientific-cartography`, `terrain-relief`,
`multidimensional-visualization`, `color-intelligence`, `typography` or
`scientific-layout`. For a statistical chart, do not introduce latitude,
longitude or CRS assumptions into QA; for a map, do not skip the CRS and
boundary gates.

## Workflow

1. **Freeze the claim.** State what the figure must show, the target venue, the
   final physical width in mm, required formats, DPI and colour policy.
2. **Record provenance at save time.** Put the synthetic generator and seed, or
   the real source, version, licence and CRS, into the `meta` argument so it
   reaches `.meta.json` and the QA context.
3. **Render inside a DesignSession.** Use
   `with DesignSession(preset, level="strict") as session:` for the figure.
   The session applies the token rc, audits the live figure, auto-corrects safe
   style deviations, writes the artifacts, audits them, and refuses to deliver
   if STRICT design compliance fails. Use `save_figure` only for legacy code
   that cannot adopt a session; it is not evidence of design compliance.
4. **Run the CLI on the final artifacts.** This covers outputs from engines
   without a live Matplotlib figure and files touched after saving.
5. **Read the automated report.** Resolve every `fail`; account for every
   `not_run`; read every `warn` and its evidence before accepting it.
6. **Run the manual scientific gate** (completeness, units, CRS/projection,
   numerical mapping, boundaries, ranges, provenance, uncertainty).
7. **Run the manual visual gate** at final print size, in greyscale and under a
   deuteranopia simulation (contrast, font size, line weights, occlusion,
   legend, text overlap, hierarchy, whitespace).
8. **Run the manual output gate** (format, physical size, font embedding,
   colour mode, compression, file validity).
9. **Compare against a baseline** with `gsvi regression` when this is a
   template, preset or regeneration change.
10. **Iterate at most three rounds.** Each round: fix, re-render, re-run the
    same checks, log what changed. Stop early if two consecutive rounds produce
    no new evidence.
11. **Write the report** from the template in `references/verdict-policy.md`
    and issue one verdict with residual defects listed.

```python
from gsvi.data import sensor_series
from gsvi.design import DesignSession

df = sensor_series()
sub = df[df["sensor"] == "Sensor 1"]

with DesignSession("nature", level="strict") as session:
    fig, ax = session.subplots()
    ax.plot(sub["time"], sub["value"], linewidth=0.9,
            color=session.tokens.categorical_colors[0])
    ax.set_xlabel("Date")
    ax.set_ylabel("Value (a.u.)")
    result = session.save(
        fig, "out/series", formats=("png", "pdf"),
        meta={"title": "Synthetic sensor series",
              "data": {"synthetic": True, "generator": "sensor_series", "seed": 103}},
    )
print(result["design_qa"]["verdict"], result["qa"]["verdict"])
```

## Decision rules

### Verdicts and precedence

| Verdict | Meaning in this project | Required action |
|---|---|---|
| `PASS` | Every required automated check passes and every manual gate is recorded as pass | Release with the evidence retained |
| `CONDITIONAL_PASS` | Warnings only; each has a written reason, remediation and residual risk | Release only with signed acceptance |
| `FAIL` | Any hard automated check fails, or any manual scientific/visual/output gate fails | Block; fix or change the claim |
| `INSUFFICIENT_EVIDENCE` | A required check was not run, an inspector or provider is unavailable, a baseline is missing, or a manual gate is unrecorded | Do not claim a pass; obtain the evidence or state the limitation |
| `NOT_RUN` | No QA was executed at all | Draft only; never a release verdict and never a pass |

The automated aggregate (`gsvi.qa.report.aggregate`) applies this precedence:
any `fail` → `FAIL`; otherwise any required `not_run` →
`INSUFFICIENT_EVIDENCE`; otherwise any `warn` → `CONDITIONAL_PASS`; otherwise
`PASS`. An empty check list is `INSUFFICIENT_EVIDENCE`. The aggregate emits four
verdicts; `NOT_RUN` is the process-level verdict when no QA ran, and `not_run`
is also the per-check status. A check-level `not_run` is never a pass.

### Automated versus manual

| Domain | Implemented by the tools | Requires a human |
|---|---|---|
| Scientific | DataFrame shape/types/missing/duplicates/units/time; array finite/range; vector CRS/geometry/lon-lat/boundary provenance; raster CRS/nodata/orientation/resolution/grid; vector–raster alignment; sample size, p-value, CI order, causal wording, multiple comparisons, interpolation, log scale, colour range | Domain theory, model assumptions, sampling representativeness, whether the chosen statistical test fits the design |
| Visual | Font-size/family variety, type hierarchy, legend occlusion, panel spacing, whitespace balance, canvas ratio, dominant colours, greyscale ΔL, deuteranopia ΔE76, text contrast, ink balance | Perceived contrast in print, occlusion of marks, legend meaning, hierarchy judgment at final size |
| Output | Raster dimensions/DPI/metadata, PDF page size and font embedding, file decodability, perceptual regression, journal width/DPI/format | Physical-size confirmation against the target, SVG embedding, print-specific TIFF/compression checks, colour management |

### Split QA reports (0.2.0)

`save_figure()` always writes `<stem>.visual-qa.json` (visual + output) and
writes `<stem>.scientific-qa.json` only when `scientific_checks=` is supplied.
Both are also merged into the historical `<stem>.qa.json`.

```python
from gsvi.qa.scientific import inspect_dataframe, inspect_geo, audit_statistics
from gsvi.render import save_figure

checks = inspect_dataframe(frame, units={"T": "degC"}, time_column="time")
checks += inspect_geo(boundary, official=False, require_provenance=True)
checks += audit_statistics(n=len(frame), ci=(0.1, 0.5), design="observational",
                           claim="warming causes the shift")

save_figure(fig, "out/fig1", formats=("png", "pdf"),
            scientific_checks=checks,
            scientific_context={"source": "ERA5", "period": "1991-2020"},
            journal="nature")
```

If no scientific checks are supplied, the scientific verdict is `null` /
`NOT_RUN`; do not report it as `PASS`. See [SCIENTIFIC_QA.md](../../SCIENTIFIC_QA.md)
and [VISUAL_QA.md](../../VISUAL_QA.md).

### Design QA (third, independent line)

Design compliance is its own report, `<stem>.design-qa.json`, and its own
`design` block in `.meta.json`. It is never merged into the scientific or
visual verdict. The auditor reads the actual artifact, not source text:

- live figure: resolved font files via `font_manager`, artist colours against
  token membership, cmap identity, background, spines/ticks/grid, legend,
  colorbar, panel-letter style, figure size and axes area;
- SVG: `font-family`, `fill`/`stroke`/`stop-color`, gradient stops, type sizes,
  background;
- PDF: embedded BaseFont resources and usage, painted content-stream colours,
  shading/image XObjects, page size;
- PNG/TIFF: opaque background corners, dominant colour clusters, exact
  Matplotlib default-palette detection;
- batch: preset, resolved fonts, palette roles, typography, background and
  token fingerprint across delivered figures.

The enforcement levels are:

| Level | Behaviour |
|---|---|
| `strict` (default) | No exceptions. A failed live or artifact audit raises; failed outputs are moved to `.gsvi-rejected/<stem>/` and the delivery path is left empty. |
| `standard` | A documented `DesignException(check_id, reason, approved_by)` may cover a named check; the exception is written into the report and sidecar. |
| `custom` | User-supplied tokens or a custom preset are allowed, but internal consistency and every structural rule still apply. |

Commands:

```bash
.venv/bin/python -m gsvi design verify-presets
.venv/bin/python -m gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
.venv/bin/python -m gsvi design batch out/a.png out/b.png
```

A missing inspector, an unsupported artifact format or a `not_run` design
check is `INSUFFICIENT_EVIDENCE`, not `PASS`. A design PASS says the artifact
follows the Constitution; it says nothing about scientific validity.

### Severity rules

- Hard fails in the current suite are narrow: missing or unreadable raster,
  unparseable or zero-page PDF, text below 4.5 pt, image text contrast below
  3:1, and regression below the `FAIL` thresholds. Most image and PDF checks
  are warn-level and therefore produce `CONDITIONAL_PASS`, not `FAIL`.
- `CONDITIONAL_PASS` is not "almost pass". Each warning needs a reason and a
  remediation or a signed exception.
- `INSUFFICIENT_EVIDENCE` cannot be relabelled `PASS` because the figure looks
  fine by eye.
- `FAIL` blocks release. Fix the figure or change the claim; do not average,
  downgrade or hide it.
- The iteration cap is three rounds. After round three, report the remaining
  defects with the verdict they imply.

### Map-specific rules

For maps and map-plus-chart composites, the scientific gate additionally
requires: a named CRS or projection; declared projected units; a study extent
that matches the data; authoritative boundaries for real places (the bundled
island is fictional and must say so); a scale bar whose ground length is valid
at the central latitude; and a north arrow only when the map is north-up.
`inspect_geo`, `inspect_raster` and `inspect_alignment` automate CRS, geometry,
lon/lat range, resolution and alignment checks when the layer is available;
boundary provenance is checked only if the caller passes `official`,
`publisher`, `license` and `scale`. Scale-bar ground length, projection
suitability and boundary authority remain manual judgments.

## Engine and tooling

| Module | Responsibility |
|---|---|
| `gsvi.qa.inspect_figure` | Live Matplotlib structural checks: size, text inside canvas, font-size floors, text overlap, axis/colorbar labels, legend bbox, empty axes |
| `gsvi.qa.inspect_image` | Raster checks: existence, size, decodability, format, dimensions, DPI metadata/expected/minimum, colour mode, ink coverage, blank figure/band, edge clipping, tonal contrast, colour count, alpha |
| `gsvi.qa.inspect_pdf` | PDF checks: page count and size, physical width when supplied, font resources, embedding, file size |
| `gsvi.qa.report` | `Check`, `check`, `aggregate`, `merge`, `write_report`, `to_markdown`; the five-verdict vocabulary lives here |
| `gsvi.render.save_figure` | Multi-format export plus QA and `.qa.json` / `.meta.json` sidecars |
| `gsvi.render.save_image` / `save_animation` / `save_pyvista` | Raster, GIF and offscreen 3D save paths with QA sidecars |
| `gsvi.regression` | `dhash` + SSIM comparison, directory comparison, baseline capture with a manifest |
| `gsvi.cli` | `gsvi qa`, `gsvi regression check/capture/compare` |

```bash
.venv/bin/python -m gsvi qa out/series.png --dpi 300 \
  --json-out out/series.qa.json --markdown-out out/series.qa.md
.venv/bin/python -m gsvi qa out/series.pdf --json-out out/series-pdf.qa.json
.venv/bin/python -m gsvi regression capture \
  --source examples/statistical/output --baseline out/baseline
.venv/bin/python -m gsvi regression check --baseline out/baseline \
  --current examples/statistical/output --json-out out/regression.json
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
```

The code does **not** implement the following, so never claim them as
automated: rendered text/background contrast in the PNG; line-width,
occlusion, legend-completeness or hierarchy measurement; data completeness,
units, CRS, numerical mapping, boundary accuracy, ranges, provenance or
uncertainty validation; SVG content or font-embedding inspection (`gsvi qa`
returns `output.unsupported` for SVG); physical-width comparison by the normal
save path or CLI (`expected_mm` is only checked when passed directly to the
inspector); EPS inspection; CJK glyph rendering in the final PDF (font files,
not rendered glyphs, are checked by `font-check`); PDF rasterisation and pixel
review; colour management. `palette-analyze` evidence is palette-level only.

## Quality gates

| Gate | Automated evidence (implemented) | Manual confirmation (required) |
|---|---|---|
| Scientific integrity | Axis and colorbar labels present only | Data completeness; units; CRS/projection on maps; numerical mapping; boundary accuracy; ranges; provenance; uncertainty |
| Data completeness | None | Every promised series/category/region present; missing values shown or stated |
| Units | Label presence, not content | Axis/colorbar units match the data dictionary; spacing and symbols correct |
| CRS / projection | None | CRS named; projected units declared; extent and scale bar valid (maps only) |
| Numerical mapping | None | Colour, position, length and area encode the stated variable; diverging midpoint at zero/reference |
| Boundary accuracy | None | Authoritative boundaries for real places; fictional geography labelled (maps only) |
| Ranges | `visual.blank_figure`, `visual.blank_band` only | Limits match data or stated clipping; outliers visible or exclusion stated; colorbar ticks within range |
| Provenance | `.meta.json` and QA context written | Generator/seed or source/version/licence/CRS recorded and correct |
| Uncertainty | None | Interval/spread defined and labelled; n shown; no false precision |
| Contrast | `visual.tonal_contrast` (image luminance std); `gsvi palette-analyze` is separate palette-level evidence | Text and marks legible on white, black and greyscale at print size |
| Font size | `visual.min_font_size` (< 4.5 pt fails), `visual.small_font_warning` (< 6 pt warns) | Final print size ≥ 6 pt after scaling; CJK/Latin consistent |
| Line weights | None | Strokes survive print; no hairlines; weights follow the preset |
| Occlusion | `visual.text_overlap` only (text–text) | Labels, legends and insets do not hide data or map features |
| Legend | `visual.legend_inside_canvas` only | Complete, correctly ordered, matches marks; direct labels beyond 8 categories |
| Text overlap | `visual.text_overlap` warn at ≥ 25% of the smaller bbox | Tick/label collisions over marks or map features |
| Hierarchy | None | Title > panel letters > axis labels > ticks, one panel-letter convention |
| Whitespace | `visual.blank_band` warn above 60% | Margins and dead space intentional; no cropped or floating panels |
| DPI | `output.dpi_metadata`, `output.dpi_expected` (±3%), `output.dpi_minimum` (300) | Raster meets the venue requirement; absent metadata is not proof of low resolution |
| Pixel size | `output.dimensions` warns below 600 px width | Expected px = mm / 25.4 × DPI |
| Formats / validity | PNG/JPEG/TIFF/WEBP/GIF decode; PDF parse; SVG only `output.svg_present` via `save_figure` | PNG/JPEG artifacts; TIFF compression and bit depth; SVG rendering and text behaviour |
| Font embedding | `output.pdf_fonts_present`, `output.pdf_fonts_embedded` | SVG font behaviour in the target viewer; print RIP check |
| Physical size | PDF page size; image physical width only with direct `expected_mm` | Measure the final artifact against the target width in mm |
| Colour mode | `output.color_mode` (CMYK/YCbCr warns), `output.alpha` warns on transparency | CMYK intent, overprint and transparency flattening |

```bash
.venv/bin/python -m gsvi qa out/series.png --dpi 300 --json-out out/series.qa.json
.venv/bin/python -m gsvi qa out/series.pdf --json-out out/series-pdf.qa.json
.venv/bin/python -m gsvi regression capture --source examples/statistical/output --baseline out/baseline
.venv/bin/python -m gsvi regression check --baseline out/baseline --current examples
.venv/bin/python -m gsvi palette-analyze --id vik --json
.venv/bin/python -m gsvi font-check --preset nature --preview out/fonts.png
```

**Iteration loop (maximum three rounds).** Round 1 fixes hard fails and
obvious warnings. Round 2 fixes the manual scientific/visual gates and runs
regression. Round 3 confirms only; do not introduce new design changes. If a
defect survives round 3, stop, keep the failing evidence and report the verdict
it implies. Never update a baseline to make a regression pass without a visual
review and a recorded reason.

### Report template

```markdown
# Rendering QA report
Figure: <artifact path>   Preset: <id>   Target: <venue, mm, DPI, formats>
Round: <1-3 of 3>
Verdict: PASS | CONDITIONAL_PASS | FAIL | INSUFFICIENT_EVIDENCE | NOT_RUN
Automated evidence: <qa.json path>   Command: <exact command>
Counts: pass=<n> warn=<n> fail=<n> not_run=<n>
Automated findings: <check id | status | measured evidence | action>
Manual scientific: <check | result | evidence>
Manual visual: <check | result | view setting | evidence>
Manual output: <check | result | measurement | evidence>
Warnings accepted: <id | reason | remediation | residual risk | owner>
Regression: <baseline, current, SSIM, dHash, verdict>
Residual defects: none | <list with severity>
Sign-off: <name, date> | not signed
```

A `PASS` requires every manual row recorded as pass. Missing rows make the
honest verdict `INSUFFICIENT_EVIDENCE`, not `PASS`.

### Failure diagnosis

| Symptom | Likely cause | Check id | Remedy |
|---|---|---|---|
| `FAIL` on a saved figure | Path/suffix mismatch or format missing from `formats` | `output.file_exists` | Fix the stem or formats tuple; re-save |
| `INSUFFICIENT_EVIDENCE` on an SVG | No SVG inspector exists | `output.unsupported` | QA the PNG/PDF; verify SVG manually |
| DPI warning | DPI metadata stripped or not written | `output.dpi_metadata` | Re-save through `save_figure`; confirm px/mm |
| DPI below target | Raster saved below 300 dpi | `output.dpi_minimum` | Raise `savefig`/`dpi` and re-render |
| Text below 4.5 pt | Preset sizes or canvas too small | `visual.min_font_size` | Raise sizes or enlarge the canvas |
| Text at 4.5–6 pt | Preset minimum violated | `visual.small_font_warning` | Raise to ≥ 6 pt at final size |
| Label collisions | Dense ticks or annotations | `visual.text_overlap` | Shorten, rotate, repel, direct-label |
| Missing axis label | Numeric axis without a label/unit | `scientific.axis_labels` | Add quantity and unit |
| Unlabelled colorbar | Colour encodes a variable without a label | `scientific.colorbar_label` | Add quantity and unit |
| Blank or empty panel | No data, clipped limits, stale axes | `visual.blank_figure`, `visual.empty_axes` | Set limits after gradient helpers; remove empty axes |
| Content at canvas edge | Tight bbox, missing margins | `visual.edge_clipping` | Use constrained layout/margins; re-save |
| PDF font not embedded | Export settings or Type 3 fonts | `output.pdf_fonts_embedded` | Keep `pdf.fonttype: 42`; re-export |
| Regression `FAIL` | Unintended visual change or new render | SSIM/dHash thresholds | Open both images; fix or deliberately update baseline |
| Regression `INSUFFICIENT_EVIDENCE` | Missing baseline/current directory | baseline check | Capture a baseline or restore files |
| Raster-only PDF warning | Text outlined or PDF is an image | `output.pdf_fonts_present` | Accept only if vector text is not required; otherwise re-export |

## References

- `DESIGN_CONSTITUTION.md` — the mandatory design rules and the seven-step
  agent workflow; `design-presets/constitution.yaml` is the machine-readable
  mirror.
- `references/qa-checks.md` — complete inventory of implemented check ids,
  thresholds, evidence fields, sidecar behaviour, regression semantics, CLI
  exit codes, and the manual scientific/visual/output protocols.
- `references/verdict-policy.md` — the five verdict definitions, aggregation
  precedence, evidence standard, `CONDITIONAL_PASS` acceptance, iteration and
  report policy, illustrative reports and retention rules.

Repository gallery instead of local examples: open
`examples/statistical/output/01_gradient_bar.png` and its `.qa.json` /
`.meta.json` sidecars (the `SKILL_INDEX.md` smoke path), plus the other outputs
under `examples/statistical/output/`. All gallery data are synthetic
(`gsvi.data`); the cartography island is fictional. Do not copy rendered
figures into this skill.

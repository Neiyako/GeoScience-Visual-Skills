# Rendering QA: Implemented Checks and Manual Protocols

This file is the detailed companion to `SKILL.md`. It records exactly what
`tools/gsvi/qa` and `tools/gsvi/regression.py` implement, what each check
proves, and the manual protocols that the code cannot automate. It does not
invent APIs or thresholds: every id, field and number below was read from the
implementation. Verdicts use the five-value vocabulary: `PASS`,
`CONDITIONAL_PASS`, `FAIL`, `INSUFFICIENT_EVIDENCE`, `NOT_RUN`.

## 1. Evidence model

A QA report is a list of `Check` objects aggregated by
`gsvi.qa.report.aggregate`.

| Field | Values | Meaning |
|---|---|---|
| `id` | e.g. `visual.text_overlap` | Stable check identifier |
| `category` | `scientific`, `visual`, `output` | Only these three are accepted |
| `status` | `pass`, `warn`, `fail`, `not_run` | Per-check outcome |
| `message` | short text | Human-readable result |
| `evidence` | object | Measured values, paths, names, counts |
| `required` | boolean, default `true` | A required `not_run` forces `INSUFFICIENT_EVIDENCE` |

Aggregation precedence, exactly as implemented:

```text
if there are no checks:                         INSUFFICIENT_EVIDENCE
elif any check.status == "fail":                FAIL
elif any required check.status == "not_run":    INSUFFICIENT_EVIDENCE
elif any check.status == "warn":                CONDITIONAL_PASS
else:                                           PASS
```

`merge(*reports)` concatenates the check lists and shallow-merges the context
dictionaries in order; the same precedence then applies. `write_report`
serialises JSON with `ensure_ascii=False`; `to_markdown` emits the verdict,
counts and a check table.

Two consequences matter:

1. One hard failure blocks regardless of how many passes surround it. There is
   no score to average and no weighting.
2. `not_run` is not a pass. If a required inspector could not run, the honest
   result is `INSUFFICIENT_EVIDENCE`. The aggregate never emits the verdict
   `NOT_RUN`; that value is reserved for the process case where no QA was
   executed at all.

## 2. Figure checks (`gsvi.qa.inspect_figure`)

Run on a live Matplotlib `Figure` before or during saving. The figure is drawn
first; if drawing raises, the function returns one `figure.renderable` check
with status `not_run` and the error in `evidence`.

| id | Category | Failing status | Trigger / threshold | Evidence keys |
|---|---|---|---|---|
| `figure.renderable` | output | `not_run` | `fig.canvas.draw()` raised | `error` |
| `figure.size` | output | `warn` | width or height ≤ 0 | `width_mm`, `height_mm` |
| `figure.text_inside_canvas` | visual | `warn` | any visible non-empty text bbox outside the canvas, excluding tick labels whose tick is outside the current view limits | `examples` (first 8 texts) |
| `visual.min_font_size` | visual | `fail` | any text font size < 4.5 pt | `below_hard_min` |
| `visual.small_font_warning` | visual | `warn` | any text font size < 6.0 pt | `small` |
| `visual.text_overlap` | visual | `warn` | intersection area / smaller text bbox area ≥ 0.25 | `pairs` (texts and overlap fraction, first 10) |
| `scientific.axis_labels` | visual | `warn` | a numeric x/y axis has tick labels but an empty `xlabel`/`ylabel`; GeoAxes, 3D, polar and colorbar axes are skipped | `missing` (axis and title) |
| `scientific.colorbar_label` | visual | `warn` | a visible colorbar has empty ylabel, xlabel and title | `unlabeled` (orientation) |
| `visual.legend_inside_canvas` | visual | `warn` | a visible legend bbox lies outside the canvas | `axes` |
| `visual.empty_axes` | visual | `warn` | a visible axes has no data artists, title, text or colorbar | `axes_indices` |

Defaults are `min_font_pt=6.0`, `hard_min_pt=4.5`, `overlap_fraction=0.25`; the
caller can override them, but the built-in call sites use the defaults.

What these checks prove and do not prove:

- `visual.min_font_size` reads the font size declared on the text object in
  figure points. It does not measure rasterised glyph height after scaling, so
  final print size still needs a human check.
- `scientific.axis_labels` and `scientific.colorbar_label` prove presence, not
  correctness. A wrong unit or a wrong quantity still passes.
- `visual.text_overlap` compares text objects only. Text over a data mark,
  marker over marker, or an inset over map features is not detected.
- `figure.size` reports the Matplotlib figure dimensions in millimetres;
  `files_mm` in the sidecar records the actual PNG/PDF page. The house export
  uses `savefig.bbox: "standard"`, so the two agree within 1 mm; an explicit
  tight crop can still make them differ, which is why physical size is also a
  manual output gate.
- No check measures line width, perceived contrast, legend completeness,
  hierarchy or whitespace quality.

## 3. Raster checks (`gsvi.qa.inspect_image`)

Accepted inputs: PNG, JPEG, TIFF, WEBP, GIF. Defaults: `min_dpi=300`,
`min_width_px=600`; `expected_dpi` and `expected_mm` are optional. The image is
decoded with Pillow, verified, then downsampled to at most 900 × 900 for the
ink and contrast heuristics.

| id | Category | Failing status | Trigger / threshold | Evidence keys |
|---|---|---|---|---|
| `output.file_exists` | output | `fail` | path does not exist | `path` |
| `output.file_size` | output | `warn` | ≤ 5,000 bytes | `bytes` |
| `output.file_valid` | output | `fail` | Pillow cannot open or verify | `error` |
| `output.format` | output | `warn` | format not in PNG, JPEG, TIFF, WEBP, GIF | `format` |
| `output.dimensions` | output | `warn` | width < 600 px (default) | `width_px`, `height_px`, `min_width_px` |
| `output.dpi_metadata` | output | `warn` | no usable DPI metadata | `source` |
| `output.dpi_expected` | output | `warn` | actual DPI more than 3% from `expected_dpi` | `actual`, `expected` |
| `output.dpi_minimum` | output | `warn` | DPI + 0.5 < `min_dpi` | `actual`, `minimum` |
| `output.physical_width` | output | `warn` | width more than 8% from `expected_mm[0] / 25.4 × dpi`; only emitted when `expected_mm` is passed directly | `actual_px`, `expected_px` |
| `output.color_mode` | output | `warn` | mode is CMYK or YCbCr | `mode` |
| `visual.ink_coverage` | visual | `warn` | pixels with luminance < 0.97 cover < 0.5% | `ink_fraction` |
| `visual.blank_figure` | visual | `warn` | ink coverage < 2%; emitted only in that case | `ink_fraction` |
| `visual.edge_clipping` | visual | `warn` | a 2%-width border strip is > 85% ink and has luminance std ≥ 0.03 | border fractions |
| `visual.blank_band` | visual | `warn` | longest run of rows or columns with < 0.2% ink exceeds 60% of the dimension | `row`, `column` |
| `visual.tonal_contrast` | visual | `warn` | luminance standard deviation < 0.03 | `std_luminance` |
| `visual.colour_count` | visual | `warn` | fewer than 8 unique RGB colours in the downsampled image | `unique_colours` |
| `output.alpha` | output | `warn` | RGBA image with any alpha < 255; not emitted for RGB or fully opaque RGBA | `alpha_min`, `alpha_max` |

Notes:

- DPI metadata is read from Pillow's `info["dpi"]` or, for TIFF, tag 282. An
  image can be rendered at 300 dpi and carry no metadata; that is a warning,
  not proof of low resolution.
- `output.physical_width` is not emitted by `save_figure` or `gsvi qa`, because
  neither passes `expected_mm`. Use the formula in §9 to check physical size.
- `visual.tonal_contrast` is a global luminance standard deviation. It is not
  WCAG text/background contrast and does not locate the low-contrast element.
- `visual.edge_clipping` deliberately ignores a uniform background reaching the
  edge (full bleed); only non-uniform ink at the edge is suspicious.
- `visual.blank_band` and `visual.blank_figure` are heuristics for empty axes,
  bad limits or a nearly empty canvas. They do not judge intentional
  whitespace.
- A CMYK warning can be intentional for print. Confirm the output intent
  instead of treating the warning as a defect.

## 4. PDF checks (`gsvi.qa.inspect_pdf`)

Uses `pypdf`. If the package is missing, the report contains
`output.pdf_readable` with status `not_run`; the aggregate then becomes
`INSUFFICIENT_EVIDENCE` unless a hard failure already exists.

| id | Category | Failing status | Trigger / threshold | Evidence keys |
|---|---|---|---|---|
| `output.pdf_exists` | output | `fail` | path does not exist | `path` |
| `output.pdf_readable` | output | `not_run` / `fail` | pypdf unavailable (`not_run`) or parse raised (`fail`) | `error` |
| `output.pdf_pages` | output | `fail` | zero pages | `pages` |
| `output.pdf_page_size` | output | `warn` | first page width or height ≤ 40 mm | `pages_mm` |
| `output.pdf_physical_width` | output | `warn` | page width more than 8% from `expected_mm[0]`; only emitted when `expected_mm` is passed directly | `actual_mm`, `expected_mm` |
| `output.pdf_fonts_present` | output | `warn` | no font resources found (raster-only or vector-outlined PDF) | `fonts` |
| `output.pdf_fonts_embedded` | output | `warn` | any discovered font lacks `FontFile`, `FontFile2` or `FontFile3` | `non_embedded` |
| `output.pdf_size` | output | `warn` | ≤ 5,000 bytes | `bytes` |

Notes:

- Page size is computed from the first page's media box in PostScript points
  and converted to millimetres.
- Fonts are collected from page resources and aggregated by
  `(BaseFont, Subtype)`. Type 3 fonts are treated as embedded through their
  `CharProcs`.
- A raster-only PDF is not invalid; it simply cannot satisfy a vector-text or
  searchable-text requirement. Decide against the venue's rules.
- The inspector does not rasterise the page, inspect pixels, check colour
  management, or verify that every glyph appears correctly. That is manual.

## 5. Save paths and sidecars (`gsvi.render`)

### `save_figure(fig, path, preset="nature", formats=("png",), dpi=None, run_qa=True, meta=None, strict=False)`

1. Resolves the preset, the output stem and the DPI (preset DPI by default).
2. Saves every requested format; PNG and PDF receive embedded metadata
   (`Title`, `Author`, `Subject`, `Keywords`, `Creator`, `Producer`); SVG
   receives only the Dublin Core subset Matplotlib accepts (`Title`,
   `Keywords`, `Creator`).
3. When `run_qa=True`:
   - runs `inspect_figure(fig)`;
   - runs `inspect_image(path, expected_dpi=dpi)` for PNG/JPEG/TIFF/GIF/WEBP;
   - runs `inspect_pdf(path)` for PDF (no `expected_mm`);
   - adds `output.svg_present` for SVG (warn if ≤ 1,000 bytes).
4. Writes `<stem>.qa.json` with context `script`, `figure`, `title`, `preset`,
   `palettes`, `dpi`, `formats`, `data`.
5. Writes `<stem>.meta.json` with `title`, `preset`, `preset_file`, `palettes`,
   `figure_mm`, `dpi`, `files`, `qa` path, `meta` and `generated_at`.
6. Returns `{"files": [...], "qa": report, "meta": sidecar}`.
7. `strict=True` raises `RuntimeError` for a `FAIL` or `INSUFFICIENT_EVIDENCE`
   verdict; `CONDITIONAL_PASS` does not raise.

### Other save helpers

| Helper | QA checks | Sidecars |
|---|---|---|
| `save_image(image, path, dpi=300, run_qa=True, meta=None)` | `inspect_image(expected_dpi=dpi)` | `.qa.json` and `.meta.json` |
| `save_animation(anim, path, fps=8, dpi=150, run_qa=True, meta=None)` | `output.animation_present` (warn if missing or ≤ 10,000 bytes) plus `inspect_image(min_dpi=dpi, min_width_px=400)`; no `expected_dpi`, so no `output.dpi_expected` | `.qa.json` only |
| `save_pyvista(plotter, path, width=2400, height=1600, dpi=300, run_qa=True, meta=None)` | Screenshot, then the `save_image` checks | `.qa.json` and `.meta.json` |

An SVG saved by `save_figure` gets only the size check. It gets no font
embedding, text, layout or validity inspection. `gsvi qa` on an SVG path
returns `output.unsupported` with status `not_run`, so the aggregate verdict is
`INSUFFICIENT_EVIDENCE` (verified against the CLI). QA the PNG or PDF instead
and verify the SVG manually in the target viewer.

## 6. Regression checks (`gsvi.regression`)

`compare_images(a, b)` converts both images to 8-bit greyscale, downsamples to
at most 1,200 px on the long side, resizes `b` to `a`'s shape if needed, and
computes RMSE, PSNR, SSIM (scikit-image when available, otherwise the
`1 - RMSE` surrogate) and an 8 × 8 dHash with Hamming distance.

| Result | Condition (both must hold) |
|---|---|
| `PASS` | SSIM ≥ 0.995 and dHash distance ≤ 2 |
| `CONDITIONAL_PASS` | SSIM ≥ 0.98 and dHash distance ≤ 6 |
| `FAIL` | anything below the conditional threshold, or a missing file |

`compare_dirs(baseline, current)` compares every image in the baseline tree by
relative path:

- missing baseline, missing current or an empty baseline →
  `INSUFFICIENT_EVIDENCE`;
- a baseline image missing from current → that row is `FAIL`;
- any row `FAIL` → overall `FAIL`; otherwise any `CONDITIONAL_PASS` → overall
  `CONDITIONAL_PASS`; otherwise `PASS`;
- extra images in current are listed in `extra_current_images` and do not
  change the verdict.

`capture_baseline(source, baseline, overwrite=False)` copies every image
(`png`, `jpg`, `jpeg`, `tif`, `tiff`, `webp`, `gif`) into the baseline tree,
skips existing targets unless `overwrite=True`, and writes `manifest.json`
with each image's dHash, SHA-256 and byte size.

```bash
.venv/bin/python -m gsvi regression capture \
  --source examples/statistical/output --baseline out/baseline
.venv/bin/python -m gsvi regression check \
  --baseline out/baseline --current examples/statistical/output \
  --json-out out/regression.json
.venv/bin/python -m gsvi regression compare \
  --a out/figure.png --b out/baseline/figure.png --json-out out/pair.json
```

Regression is a guard against accidental visual change, not a quality proof.
A `PASS` means the pixels barely changed, not that the figure is correct. A
`FAIL` means inspect both images and the diff before changing anything. Never
overwrite a baseline to silence a regression without a visual review and a
recorded reason.

Exit codes: `regression check` and `regression compare` return 0 for
`PASS`/`CONDITIONAL_PASS` and 1 for `FAIL` and (for directory checks)
`INSUFFICIENT_EVIDENCE`; `capture` returns 0.

## 7. CLI commands

| Command | Purpose | Exit code |
|---|---|---|
| `gsvi qa PATH... [--dpi N] [--json] [--json-out FILE] [--markdown-out FILE]` | Inspect rasters and PDFs; print verdict/counts and non-pass rows | 0 for `PASS`/`CONDITIONAL_PASS`; 1 otherwise |
| `gsvi regression check --baseline DIR --current DIR [--json-out FILE]` | Directory-level perceptual comparison | 0 for `PASS`/`CONDITIONAL_PASS`; 1 otherwise |
| `gsvi regression compare --a IMG --b IMG [--json-out FILE]` | Single-image comparison | 0 for `PASS`/`CONDITIONAL_PASS`; 1 otherwise |
| `gsvi regression capture --source DIR --baseline DIR [--overwrite]` | Copy images and write a manifest | 0 |

`gsvi qa` expands a directory recursively, but only for `.png`, `.jpg`,
`.jpeg`, `.tif`, `.tiff`, `.pdf` and `.svg`. It inspects raster suffixes
including `.webp` and `.gif` when named explicitly. Multiple paths are
aggregated into one report: a missing or failing file fails the whole report.
`gsvi qa` accepts `--json` to print the report to stdout, `--json-out FILE` to
write it, and `--markdown-out FILE` to write Markdown.

When `--dpi` is supplied, the raster checks compare metadata against that value
with the 3% tolerance; the 300 dpi minimum still applies. The CLI does not pass
`expected_mm`, so `output.physical_width` and `output.pdf_physical_width` are
not available from the CLI.

## 8. Manual scientific protocol

These checks are not implemented by `gsvi.qa`. Record each one in the report
with the observation and the evidence source. A missing row is
`INSUFFICIENT_EVIDENCE`.

| Check | Applies to | Procedure | Pass evidence | Fail example |
|---|---|---|---|---|
| Data completeness | All figures | Compare promised series, categories, regions or panels against the data manifest or generator; check missing values and exclusions | `meta.data` generator/seed or source manifest; explicit missingness statement | A legend category with no data; silently dropped stations |
| Units | All figures | Verify every axis, colorbar, legend and annotation unit against the data dictionary and caption | Unit strings and conversion note | Colourbar says °C but data are K; missing `mm yr⁻¹` |
| CRS / projection | Maps only | Confirm the CRS is named; geographic vs projected units; extent; graticule spacing; scale-bar validity at central latitude; north arrow only when north-up | CRS and extent in the sidecar; scale-bar calculation; projection note | Web Mercator areas compared as equal-area; scale bar from a different latitude |
| Numerical mapping | All figures | Confirm colour, position, length and area encode the stated variable; check normalisation, log scale, diverging centre and category treatment | Colorbar/legend labels match the encoding; norm and midpoint stated | Diverging palette centred on the mean; qualitative palette interpolated |
| Boundary accuracy | Maps only | Real maps require an authoritative boundary source; the bundled island is fictional and must be labelled as such | Source, version and licence in provenance; fictional-geography note | Hand-drawn border presented as official; missing fictional note |
| Ranges | All figures | Check axis and colorbar limits against the data or stated clipping; outliers shown or exclusion rule stated; no accidental autoscale after gradient helpers | Limits, clipping note, outlier rule | Gradient helper expanded the canvas; colorbar ticks outside the data range |
| Provenance | All figures | Confirm script, preset, palette ids, DPI, formats, generator/seed or real source/version/licence/CRS | `.meta.json` and `.qa.json` context; `meta.data` | No script recorded; real data with no licence |
| Uncertainty | Figures with estimates | Check interval/spread definition, level and method; n visible; no false precision | Caption text; interval definition; n | Error bars with no SD/SE/CI statement |

The map-only checks do not apply to a domain-neutral statistical chart. Do not
add latitude/longitude or CRS requirements to `statistical-charts` outputs.

## 9. Manual visual protocol

Open the actual artifact, not only the code. Use 100% zoom at the intended
print width (for example, view an 89 mm-wide figure at 89 mm on screen). Check
white, black and a greyscale conversion. For colour-vision deficiency, inspect
a deuteranopia simulation and remember that `palette-analyze` covers palette
pairs, not the whole figure.

| Check | Procedure | Pass criterion | Automated part |
|---|---|---|---|
| Contrast | Text and marks against their actual background; white, black and greyscale | Body text ≥ 4.5:1; large text/lines ≥ 3:1; marks remain distinguishable | `visual.tonal_contrast` is only a global std; `palette-analyze` is palette-level |
| Font size | Measure the final print size; check ticks, legends, annotations | ≥ 6 pt anywhere; hierarchy follows the preset | `visual.min_font_size` (< 4.5 pt fails); `visual.small_font_warning` (< 6 pt warns) |
| Line weights | Inspect axes, data lines, boundaries and rules at 100% | Strokes survive print; no hairlines; weights follow the preset | None |
| Occlusion | Look for labels, legends, insets and annotations covering data or map features | No mark or feature is hidden by furniture | `visual.text_overlap` covers text–text only |
| Legend | Check presence, order, symbols, labels and category count | Complete and ordered; ≤ 8 qualitative categories; direct labels beyond that | `visual.legend_inside_canvas` only |
| Text overlap | Inspect ticks, labels, annotations and direct labels | No collision; no overlap with marks or features | `visual.text_overlap` warns at ≥ 25% of the smaller text bbox |
| Hierarchy | Compare title, panel letters, axis labels, ticks and annotations | One convention (`a/b` or `A/B`); title/labels dominate; panel letters 10–12 pt bold | None |
| Whitespace | Inspect margins, gutters, panel spacing and dead zones | Margins intentional; no cropped or floating panels; no large accidental gaps | `visual.blank_band` warns above 60% |

For multi-panel figures, also confirm shared scales, one colorbar per row or
column where appropriate, panel letters inside the canvas, and consistent
sizing conventions from `DESIGN_SYSTEM.md` §5.

## 10. Manual output protocol

| Check | Procedure | Pass criterion | Automated part |
|---|---|---|---|
| DPI | Read the PNG/TIFF metadata and verify against the venue; compute px/mm if metadata is absent | Meets the venue; typically 300–600 dpi | `output.dpi_metadata`, `output.dpi_expected` (±3%), `output.dpi_minimum` (300) |
| Pixel size | Compute expected pixels: `mm / 25.4 × dpi`; compare with the image dimensions | Matches the intended physical width and DPI | `output.dimensions` warns below 600 px width |
| Formats and validity | Open PNG/PDF/TIFF in the target workflow; confirm the venue accepts the format | Valid, readable, correct colour mode | Pillow verify/reopen; pypdf parse; SVG only `output.svg_present` |
| Font embedding | Inspect the PDF font list; open the PDF on a machine without the fonts | Required fonts embedded | `output.pdf_fonts_embedded` (warn if not); `output.pdf_fonts_present` |
| Physical size | Measure the PDF page or the PNG at its DPI; compare with the target width | Within the target tolerance (the code uses 8% only when `expected_mm` is supplied) | `output.pdf_page_size`; `output.physical_width` only with direct `expected_mm` |
| Colour mode / alpha | Confirm CMYK vs RGB intent; check transparency and overprint | Matches print or screen intent | `output.color_mode` warns on CMYK/YCbCr; `output.alpha` warns on transparency |
| Compression / artifacts | Zoom to 100%; inspect JPEG blocking, TIFF compression and bit depth, PNG banding | No visible artifact; bit depth and compression acceptable | Pillow decodes the file; no artifact metric exists |
| SVG behaviour | Open the SVG in the target viewer or editor; check text, fonts and clipping | Text renders correctly or is outlined when required | None; `gsvi qa` returns `output.unsupported` |

`save_figure` does not pass `expected_mm`; the normal save path and CLI
therefore do not compare physical width. Measure it manually or call
`inspect_image(..., expected_mm=(w, h))` / `inspect_pdf(..., expected_mm=(w, h))`
directly in a project script.

## 11. Expanded failure diagnosis

| Symptom | Cause | Evidence to inspect | Remedy |
|---|---|---|---|
| `FAIL` with `output.file_exists` | Wrong path, suffix or missing format | `evidence.path`, `formats` | Correct the stem and formats; re-save |
| `FAIL` with `output.file_valid` | Corrupt or truncated image | `evidence.error` | Re-export; check disk and writer |
| `FAIL` with `output.pdf_readable` | Corrupt PDF or pypdf parse failure | `evidence.error` | Re-export; validate the PDF |
| `FAIL` with `output.pdf_pages` | Zero-page PDF | `evidence.pages` | Re-export; check the writer |
| `FAIL` with `visual.min_font_size` | Text below 4.5 pt | `below_hard_min` | Raise preset sizes or enlarge the canvas |
| `INSUFFICIENT_EVIDENCE` with `output.unsupported` | SVG/EPS or another uninspected suffix | `evidence.path` | QA PNG/PDF; verify the vector file manually |
| `INSUFFICIENT_EVIDENCE` with `output.pdf_readable` `not_run` | pypdf unavailable | `evidence.error` | Install pypdf or state the limitation; do not call it a pass |
| `CONDITIONAL_PASS` with `output.dpi_metadata` | No usable DPI metadata | `source` | Re-save through `save_figure`; compute px/mm |
| `CONDITIONAL_PASS` with `output.dpi_expected` | DPI differs from request by > 3% | `actual`, `expected` | Align the save DPI with the request |
| `CONDITIONAL_PASS` with `output.dpi_minimum` | Raster below 300 dpi | `actual`, `minimum` | Raise DPI and re-render |
| `CONDITIONAL_PASS` with `output.dimensions` | Width below 600 px | `width_px` | Increase figure width or DPI |
| `CONDITIONAL_PASS` with `visual.small_font_warning` | Text between 4.5 and 6 pt | `small` | Raise to ≥ 6 pt at final size |
| `CONDITIONAL_PASS` with `visual.text_overlap` | Labels collide | `pairs` | Shorten, rotate, repel or direct-label |
| `CONDITIONAL_PASS` with `scientific.axis_labels` | Numeric axis without a label | `missing` | Add quantity and unit |
| `CONDITIONAL_PASS` with `scientific.colorbar_label` | Colorbar without a label | `unlabeled` | Add quantity and unit |
| `CONDITIONAL_PASS` with `visual.legend_inside_canvas` | Legend outside the canvas | `axes` | Move or expand the canvas |
| `CONDITIONAL_PASS` with `visual.empty_axes` | Empty panel or stale axes | `axes_indices` | Remove or populate the axes |
| `CONDITIONAL_PASS` with `visual.blank_figure` / `visual.blank_band` | Nearly empty canvas or a huge blank band | `ink_fraction`, `row`, `column` | Set limits after gradient helpers; remove dead space |
| `CONDITIONAL_PASS` with `visual.edge_clipping` | Non-uniform content at the edge | border fractions | Add margins or constrained layout |
| `CONDITIONAL_PASS` with `output.pdf_fonts_present` | Raster-only or outlined PDF | `fonts` | Accept only if vector/searchable text is not required |
| `CONDITIONAL_PASS` with `output.pdf_fonts_embedded` | Font not embedded | `non_embedded` | Keep `pdf.fonttype: 42`; avoid Type 3 |
| `CONDITIONAL_PASS` with `output.color_mode` | CMYK/YCbCr output | `mode` | Confirm print intent; no change if intended |
| `CONDITIONAL_PASS` with `output.alpha` | Transparent pixels | `alpha_min` | Flatten to opaque if the venue requires it |
| Regression `FAIL` | Visual change beyond SSIM 0.98 / dHash 6 | SSIM, dHash, both images | Inspect the diff; fix the cause or deliberately update the baseline |
| Regression `INSUFFICIENT_EVIDENCE` | Missing baseline/current or empty baseline | `error` | Capture a baseline or restore files |

## 12. Limits and honesty rules

The automated suite does not implement and must never be described as
implementing:

- data completeness, unit correctness, CRS/projection validation, numerical
  mapping, boundary accuracy, range correctness, provenance validation or
  uncertainty validation;
- rendered text/background contrast, line-width measurement, occlusion of
  marks or map layers, legend completeness or hierarchy/whitespace judgment;
- SVG content, font embedding or validity; EPS inspection; PDF page
  rasterisation or pixel review; colour management;
- physical-width comparison in the normal save path or CLI;
- CJK glyph rendering in the final PDF (`font-check` checks font files and
  glyph coverage, not the rendered artifact);
- any statement about scientific truth. A structurally clean figure can still
  be scientifically wrong.

`palette-analyze` evidence is palette-level. A `PASS` there does not make a
figure `PASS`, and a palette `FAIL` does not by itself fail a figure that no
longer uses the failing subset. `font-check` evidence is font-resolution and
glyph-coverage evidence, not PDF embedding evidence.

The suite is deterministic and offline. All gallery examples use synthetic data
from `gsvi.data`; the cartography island is fictional. Keep the `.qa.json`,
`.meta.json`, regression manifest and the signed report with the release, and
re-run QA after any change to the figure, preset, palette, font, engine or data.

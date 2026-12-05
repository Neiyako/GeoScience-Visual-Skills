# Exporting typographic figures

> Export is where typography silently changes. A font that resolved on screen
> can be substituted at save time, a PDF can carry unembedded faces, an SVG can
> lose its text to the viewer's font list, and a raster can be placed at half
> its intended width. This reference fixes the export contract.

## 1. Physical size comes first

Point sizes are absolute only when the figure is saved at its final physical
size. The preset's `figure.width_mm` and `figure.height_mm` are converted to
inches for `figure.figsize`; a 7 pt label is then 7 pt at that width.

```text
width_px = width_mm / 25.4 × dpi
height_px = height_mm / 25.4 × dpi
```

| Preset width (mm) | 300 dpi (px) | 600 dpi (px) |
|---|---|---|
| 89 | 1051 | 2102 |
| 120 | 1417 | 2835 |
| 140 | 1654 | 3307 |
| 160 | 1890 | 3780 |
| 170 | 2008 | 4016 |
| 183 | 2161 | 4323 |
| 190 | 2244 | 4488 |

Rules:

- DPI changes sampling density, not point size. Raising 300 to 600 dpi doubles
  the pixel count and leaves the text physically identical.
- Scaling a saved raster down in a layout tool shrinks the effective type. A
  7 pt label in a 183 mm PNG placed at 91 mm renders as 3.5 pt. Export at the
  final width or re-render.
- The house presets save with `savefig.bbox: "standard"`, so the delivered
  PNG/PDF matches the nominal preset width. If a project opts into
  `bbox_inches="tight"`, the page can be narrower; record the measured width
  (`files_mm` in the sidecar) and check tolerance against the declared size.
- Journals commonly ask for 300 dpi for photographs and 600–1200 dpi for line
  art; always confirm the target's current guidelines. The preset default is
  300 dpi.

## 2. Format matrix

| Format | Text representation | Best for | Typographic risk |
|---|---|---|---|
| PNG | raster pixels | review, slides, web, raster-only submission | effective size drops when rescaled; DPI metadata can be stripped by re-saving |
| PDF | vector text, embedded fonts | journal submission, print, archival | Type 3 outlines or unembedded fonts |
| SVG | live `<text>` or outlined paths | editing, web, Illustrator/Inkscape handoff | missing fonts substitute on the viewer's machine |
| EPS | PostScript text | legacy journal workflows | font embedding and Type rules vary; prefer PDF |
| TIFF | raster pixels | journals that demand TIFF | large files, DPI tag must survive conversion |
| GIF | raster frames | animation previews | low resolution and limited palette; re-check small text |

`save_figure` attaches metadata to PNG and PDF outputs and writes `.meta.json`
plus `.qa.json` sidecars. SVG is saved separately with `fig.savefig` (§4)
because Matplotlib's SVG writer accepts only a narrow metadata set; the direct
save still inherits the preset's `svg.fonttype`. EPS and TIFF exports render,
but they do not receive the metadata dictionary; record their provenance in the
sidecar meta if they are the deliverable.

## 3. PDF Type 42 embedding

Every preset sets:

```text
pdf.fonttype: 42
ps.fonttype: 42
```

Type 42 embeds TrueType/OpenType outlines while keeping text as text:
selectable, searchable and acceptable to journal preflight. Type 3 (the
fallback when the preset rc is not applied) writes glyph procedures that some
journals reject and that are poor to edit.

- Embedding happens at save time. A face that is missing when `savefig` runs is
  substituted or dropped; resolve fonts before rendering, not after.
- `gsvi.qa.inspect_pdf` reports `output.pdf_fonts_present` and
  `output.pdf_fonts_embedded`. Both are warn-level checks, so a
  `CONDITIONAL_PASS` can still hide a submission-blocking defect. Treat any
  non-embedded font as blocking for journal work.
- A CJK face normally appears as `subtype: Type0` with a `/FontFile2` resource;
  that is an embedded CID TrueType font, not a defect. The defect signature is
  `subtype: Type3` with `/CharProcs`, or a font entry with no `font_files`.
- CJK faces increase PDF size. Keep one CJK family per figure; mixing Songti,
  Source Han and Noto in one PDF multiplies embedded subsets without improving
  the figure.
- A PDF with outlined text (SVG-path-like output placed in a PDF) can pass a
  visual check and fail a text-extraction or accessibility check. Keep text as
  text unless the venue explicitly requires outlines.

## 4. SVG text handling

The preset sets `svg.fonttype: "none"` and `svg.hashsalt: "gsvi"`.

| `svg.fonttype` | Result | Use when |
|---|---|---|
| `none` | `<text>` elements with `font-family` references; editable and searchable | authoring, review, handoff to a machine that has the fonts |
| `path` | glyphs converted to paths; appearance fixed | final delivery to a viewer without the fonts, or a journal that requires outlines |

```python
with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    ...
    fig.savefig("out/figure1.svg")  # keeps <text> because svg.fonttype is "none"
```

- Save SVG with `fig.savefig`, not `save_figure`. `save_figure` passes a
  PNG/PDF metadata dictionary (`Author`, `Subject`, `Producer`) that
  Matplotlib's SVG writer rejects with
  `ValueError: Unknown metadata key(s) passed to SVG writer`. The direct save
  keeps the preset rc and avoids that failure.
- With `none`, the SVG does not embed fonts. Illustrator, Inkscape and browsers
  substitute when a family is missing, so the SVG can look different on the
  recipient's machine even though it looked correct on yours.
- `hashsalt: "gsvi"` makes element ids deterministic across saves, which keeps
  diffs and regression comparisons stable.
- Editing workflow: keep `none` while text may change, then outline (`path`)
  only at final handoff. Once outlined, the text is no longer editable or
  searchable.
- SVG is not a print-submission format. For print, export PDF with embedded
  fonts; use SVG for editing and web delivery.

## 5. `save_figure` recipe

One `save_figure` call writes the raster and PDF outputs from the same figure,
runs QA and keeps the preset, DPI and data provenance attached; the SVG is a
direct save in the same rc context.

```python
import matplotlib.pyplot as plt
import numpy as np

from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

rng = np.random.default_rng(11)
x = np.linspace(0, 10, 120)
y = 2.5 * np.sin(x) + 0.15 * rng.normal(size=x.size)

with plt.rc_context(matplotlib_rc("nature")):
    fig, ax = plt.subplots()
    ax.plot(x, y, linewidth=0.9)
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Response (mV)")
    result = save_figure(
        fig, "out/figure1.png", preset="nature",
        formats=("png", "pdf"), dpi=600,
        meta={"title": "Synthetic response", "data": {"synthetic": True, "seed": 11}},
    )
    fig.savefig("out/figure1.svg")  # live text; inherits the preset's svg.fonttype

print(result["qa"]["verdict"])
print(result["files"])
```

The call writes `figure1.png`, `figure1.pdf`, `figure1.qa.json` and
`figure1.meta.json`. The direct `fig.savefig` adds `figure1.svg` without a
sidecar entry; open it and confirm its text elements during preflight. The
sidecar records the preset id, preset file, palette ids, figure size in mm, DPI,
output files, the QA report path, the caller's meta block and a UTC timestamp.
That is the evidence a reviewer needs to reproduce the typography; do not
delete it.

## 6. QA checks that matter for export

Two reports are involved:

- **Save-time figure report** — `save_figure(..., run_qa=True)` writes
  `<stem>.qa.json`. It inspects the live Matplotlib figure, so it is the only
  report that can see font sizes and text overlap, and it also inspects every
  saved file.
- **Saved-file report** — `gsvi qa <files> --json-out <path>` inspects files
  that already exist. It can see PDF font embedding, page geometry and DPI
  metadata, but it cannot see the live text objects.

```bash
.venv/bin/python -m gsvi qa out/figure1.pdf out/figure1.png --json-out out/figure-file.qa.json
```

| Check id | Report | Meaning | Threshold |
|---|---|---|---|
| `output.pdf_fonts_present` | file | font resources discovered in the PDF | warn if none (rasterised or outlined text) |
| `output.pdf_fonts_embedded` | file | every discovered font has an embedded file | warn if any font is not embedded |
| `output.pdf_page_size` | file | first page is larger than 40 × 40 mm | warn |
| `output.pdf_physical_width` | file¹ | page width against the preset width | warn beyond 8% |
| `output.physical_width` | file¹ | raster width against the preset width | warn beyond 8% |
| `output.dpi_metadata` | file | PNG/TIFF carries a DPI tag | warn if absent |
| `output.dpi_expected` | file² | DPI tag against the requested DPI | warn beyond 3% |
| `output.dpi_minimum` | file | DPI against the 300 dpi floor | warn below 300 |
| `visual.min_font_size` | save | text below the hard floor | fail below 4.5 pt |
| `visual.small_font_warning` | save | text below the publication floor | warn below 6 pt |
| `visual.text_overlap` | save | two text boxes overlap by ≥ 25% of the smaller box | warn |
| `figure.text_inside_canvas` | save | visible text extends past the canvas | warn |

¹ Emitted only when the inspector receives `expected_mm`. Call
`gsvi.qa.inspect_pdf(path, expected_mm=(width_mm, height_mm))` or
`gsvi.qa.inspect_image(path, expected_dpi=dpi, expected_mm=(width_mm, height_mm))`
with the preset's `figure_mm` when measured width evidence is required.
² The save-time report passes the requested dpi and therefore emits this check;
a bare file inspection emits it only when a dpi is supplied.

Verdict aggregation: any fail → `FAIL`; a required check not run →
`INSUFFICIENT_EVIDENCE`; any warning → `CONDITIONAL_PASS`; otherwise `PASS`.
Because embedding and DPI checks are warning-level, a `CONDITIONAL_PASS` is not
enough for submission by itself — read the individual rows. If a width check is
absent, compare `figure_mm` in `.meta.json` with the reported page size or
pixel dimensions and record the check as `NOT_RUN`, not as a pass.

## 7. Preflight checklist

1. `font-check` ran on the rendering host; resolved Latin and CJK faces are
   recorded (preferred Comic Sans MS + Xiaolai, or the preset's documented
   fallback) and the preview was opened.
2. The figure is at its final physical width; every text element is ≥ 6 pt and
   title/base ratios match the hierarchy table.
3. Units, coordinates, true minus, en-dash ranges and superscripts match the
   notation tables; no hyphen stands in for a minus.
4. PDF has Type 42 fonts and `output.pdf_fonts_embedded` is pass; non-embedded
   fonts are treated as blocking even when the verdict is conditional.
5. The SVG text mode is a deliberate choice: `none` for editing, `path` for
   final delivery without fonts.
6. Physical width is within 8% of the preset width; DPI metadata matches the
   requested dpi.
7. The PNG, PDF and SVG were opened at 100% of final size; no tofu, fake bold,
   oversized CJK, clipped text or overlapping labels.

## 8. Export failure modes

| Symptom | Cause | Detection | Fix |
|---|---|---|---|
| PDF text is unselectable or a journal rejects it | preset rc not applied, so `pdf.fonttype` stayed at Type 3 | inspect `fonts[].subtype` in `output.pdf_fonts_present` evidence; Type3 with `/CharProcs` means the rc was bypassed | wrap the render in `plt.rc_context(matplotlib_rc(...))` or pass the preset to `save_figure`; re-export |
| PDF reports non-embedded fonts | requested face missing at save time, or a family that cannot be embedded | `output.pdf_fonts_embedded` lists the non-embedded fonts | install the face, choose a resolvable preset, or switch to STIX/DejaVu; never submit the warning state |
| SVG looks wrong for the recipient | `svg.fonttype: "none"` plus missing fonts on their machine | the local preview is fine, the recipient's is not; Illustrator shows a substitution dialog | outline at final handoff (`path`), or deliver PDF instead |
| SVG save raises `ValueError: Unknown metadata key(s)` | `save_figure` passes its PNG/PDF metadata dictionary to Matplotlib's SVG writer | the exception names the unsupported keys | save SVG with `fig.savefig` in the same rc context; keep `save_figure` for PNG/PDF |
| Raster text looks blurred or too small | final placement scales a larger raster down, or dpi is below the journal minimum | effective dpi = image width px / placed width in inches; QA `output.dpi_minimum` | export at final width with 300–600 dpi; never upscale a low-dpi raster |
| Saved width differs from the preset | manually overridden figure size, or an explicit `bbox_inches="tight"` | `files_mm` differs from `figure_mm` | use the preset size; the house export uses `savefig.bbox: "standard"` |
| PDF becomes very large | several CJK families or weights embedded in one file | file size versus a single-family control export | one CJK family per figure; subset where the backend allows; avoid embedding unused weights |
| DPI metadata disappears | an intermediate tool re-saved the PNG/TIFF | `output.dpi_metadata` warns | export from Matplotlib directly; if a converter is required, re-apply DPI metadata and re-run QA |
| Glyphs that rendered on screen become tofu in the export | the export host or PDF consumer lacks the fallback face | coverage probe on the rendering host; compare screen and PDF text | resolve fonts on the host that saves the file; embed before delivery |

DPI cannot repair typography. A 600 dpi export of a 4 pt label is a sharper
4 pt label, not a legible one; fix the point size and the physical width first,
then choose the resolution that samples them faithfully.

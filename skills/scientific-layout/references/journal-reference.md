# Journal and venue reference

> **Disclaimer.** The journal names in this file and in `design-presets/*.yaml`
> are **visual references**, not official submission specifications. Widths,
> fonts, point sizes, panel-letter case, colour policy, dpi, file format and
> caption style change between journals and between years. Always check the
> target journal's current author guidelines before submission. A preset that
> looks like a journal is not a claim of compliance.

This reference records the project's four width classes (89, 120, 183 and
190 mm), the preset values that implement them, and the layout decisions that
must be re-checked when the venue changes. All values are design tokens from
`design-presets/*.yaml`; none is copied from a journal's rulebook.

## 1. Width classes

| Class | Width | Preset examples | Typical use | Grid capacity |
|---|---|---|---|---|
| Single column | 89 mm | `nature` (89×60), `science` (89×65) | One panel, or two very compact panels | 1 column preferred; 2 compact columns give 40.5 mm cells |
| Medium / slide | 120 mm | `minimal` (120×75) | Reports, slides, editorial layouts | 1–2 columns; 3 only for compact small multiples |
| Double column | 183 mm | `nature`, `cartography`, `terrain` | Journal plates, atlas figures, composites | 1–3 columns |
| Wide double | 190 mm | `agu` (190×120) | Earth-science process figures | 1–3 columns |

Other presets (`chinese-academic` 140 mm, `3d` and `comic` 160 mm, `editorial`
170 mm, `terrain` 183×110 mm) are valid layout references but are outside the
four-class sizing conversation. Use them when their typographic or thematic
role fits; do not force them into a journal width class.

### Documented plate sizes

| Plate | 183 mm class | 190 mm class | Cell size at 183 mm | Cell size at 190 mm |
|---|---|---|---|---|
| 1×2 | 183×70 | 190×70 | 86 × 62 mm | 89.3 × 62 mm |
| 2×2 | 183×160 | 190×150 | 86 × 74.5 mm | 89.3 × 69.3 mm |
| 2×3 | 183×120 | 190×115 | 56.3 × 54.5 mm | 58.3 × 51.8 mm |
| 3×3 | 183×180 | 190×185 | 56.3 × 55.3 mm | 58.3 × 56.7 mm |

These are starting points, not universal truths. A plate with a long colorbar or
a map that needs furniture may need a taller canvas; a plate of compact
sparklines may need less. The required output is that the rendered PNG at final
width carries every label at or above 6 pt and no text is clipped.

## 2. Preset values at a glance

| Preset | Size (mm) | Latin face | Base / panel (pt) | Frame | Grid | Colorbar outline | Default labels |
|---|---|---|---|---|---|---|---|
| `nature` | 89×60 | Comic Sans MS (Arial fallback) | 7 / 10 | Left + bottom, 0.6 pt | Off | Off | `a, b, c` |
| `science` | 89×65 | Comic Sans MS (Times fallback) | 8 / 10 | Boxed, 0.7 pt | Off | Off | `a, b, c` |
| `agu` | 190×120 | Comic Sans MS (Arial fallback) | 8 / 11 | Boxed | Light, 0.4 pt | On | `a, b, c` |
| `minimal` | 120×75 | Comic Sans MS (Arial fallback) | 8 / 10 | Partial, 0.5 pt | Off | Off | `a, b, c` |
| `cartography` | 183×120 | Comic Sans MS (Times fallback) | 8 / 10 | Boxed, 0.8 pt | Off (graticule is separate) | Off | `a, b, c` |
| `terrain` | 183×110 | Comic Sans MS (Times fallback) | 8 / 10 | Boxed, 0.8 pt | Off | Off | `a, b, c` |
| `chinese-academic` | 140×90 | Comic Sans MS (Times fallback); Xiaolai (Source Han Serif / Songti fallback) | 10 / 10 | Left + bottom | Off | Off | `a, b, c` |
| `editorial` | 170×100 | Comic Sans MS (Helvetica Neue / Arial fallback) | 8.5 / 10 | Partial, 0.5 pt | Off | Off | `a, b, c` |
| `comic` | 160×100 | Comic Sans MS (DejaVu Sans fallback) | 11 / 10 | Boxed, 1.2 pt | Dotted | Off | `a, b, c` |

Every preset puts **Comic Sans MS** first in its Latin stack and **Xiaolai
(小赖字体)** first in its CJK stack (user preference, 2026-12-05). The faces in
parentheses are fallbacks used when the preferred face is absent or a venue
explicitly forbids informal faces; they are not alternative defaults. Switching
back is a preset change recorded in the sidecar, not a per-figure font override.

The second value is `panels.label_size`, resolved through preset inheritance:
only `agu` overrides it (11 pt); every other preset inherits `nature`'s 10 pt.
The first value is `font.base_size`, set explicitly by each preset. Both are
read directly from `load_preset(<id>)`, not inferred from the visual style.

The preset `panels.labels` list is `[a, b, c, d, e, f, g, h]` for every preset.
Uppercase letters are a deliberate label choice implemented with
`panel_labels(fig, axes, preset, labels=list("ABCD"))`, not a different preset.

## 3. Panel-letter conventions

| Convention | Visual family | Use when | Implementation |
|---|---|---|---|
| Lowercase `a, b, c` | Nature-like and general journal plates | Default for most multi-panel figures | `panel_labels(fig, axes, preset)` |
| Uppercase `A, B, C` | Traditional print layouts, some earth-science plates | The venue's recent figures use uppercase | `panel_labels(fig, axes, preset, labels=list("ABCD"))` |
| Parenthesised `(a), (b)` | Some legacy layouts | Only when the caption and every panel use it | `labels=[f"({c})" for c in "abcd"]` |
| No letters | Single-panel figure | One panel, no cross-reference | Omit the helper |

Rules:

- One convention per figure. Never mix `a` with `B`, or bare letters with
  parentheses.
- Letter every data panel, including a spanning map. Do not letter colorbars,
  insets, legends or decorative strips.
- Keep the caption order identical to the letter order.
- Bold, 10–12 pt at final print size; the preset sets the exact size and the
  default position `(-0.10, 1.02)`.

## 4. Typography and physical size

| Element | Journal range | Preset anchor | Hard floor |
|---|---|---|---|
| Panel letter | 10–12 pt bold | `panels.label_size` | 8 pt |
| Figure title | 9–12 pt bold | `font.title_size` | 8 pt |
| Axis title / colorbar label | 8–9 pt normal | `font.label_size` | 7 pt |
| Tick labels | 7–8 pt normal | `font.tick_size` | 6 pt |
| Legend | 7–8 pt normal | `font.legend_size` | 6 pt |
| Annotation | 7–8 pt normal | `font.base_size` | 6 pt |

- **Every preset:** Comic Sans MS Latin + Xiaolai (小赖字体) CJK. Arial, Times
  New Roman, Source Han and Songti are glyph/platform fallbacks, not alternative
  defaults. Do not mix families inside one figure. A venue that explicitly
  forbids informal faces requires an explicit user request for another primary
  face, recorded as a STANDARD exception or CUSTOM tokens; a preset switch alone
  does not change the fixed primary faces.
- **Mixed Chinese–English:** keep Latin in Comic Sans MS (Times or Arial
  fallback) and CJK in Xiaolai (Source Han Sans, Source Han Serif, Noto Sans
  CJK, Noto Serif CJK, Songti, STHeiti or PingFang fallback). Never fake bold;
  Xiaolai ships Regular only, so bold Chinese is synthesised.
- **Math:** STIX for serif-fallback presets, DejaVu Sans for `comic`. Set it through
  the preset, not per panel.
- **Width drives point size.** Never design at 183 mm and shrink to 89 mm; the
  labels become unreadable and the line weights become inconsistent. Choose the
  final width first, then the preset, then the point sizes.

At final width, 7 pt is 7 pt on any plate. If a 190 mm plate were later reduced
to 89 mm, the same label would render at about 3.3 pt; that is why the preset is
chosen at the final width and the plate is never rescaled after export.

## 5. Margins, gutters and output arithmetic

| Width | Margins (planning) | Gutter (inside group) | Group gap | Panel-letter reserve | Colorbar reserve |
|---|---|---|---|---|---|
| 89 mm | 3 mm | 2 mm | 3–4 mm | 3 mm left/top | 8 mm right |
| 120 mm | 4 mm | 2.5 mm | 4–5 mm | 3 mm | 10 mm |
| 183 mm | 4 mm | 3 mm | 5–6 mm | 4 mm | 11 mm |
| 190 mm | 4 mm | 3.5 mm | 5–6 mm | 4 mm | 12 mm |

The preset's constrained layout uses `w_pad` and `h_pad` of 0.02 figure units.
Exports use `savefig.bbox: "standard"` so the page keeps the declared width;
panel labels sit outside the axes at `(-0.10, 1.02)`, so reserve the left/top
space or they clip at the canvas edge.

Raster and vector output:

| Width | 300 dpi pixels | 600 dpi pixels | Vector |
|---|---|---|---|
| 89 mm | 1051 | 2102 | PDF or SVG, text as text |
| 120 mm | 1417 | 2835 | PDF or SVG |
| 183 mm | 2161 | 4323 | PDF, fonts embedded |
| 190 mm | 2244 | 4488 | PDF, fonts embedded |

Use PNG for review and PDF for submission unless the venue asks for TIFF or EPS.
`save_figure` sets `pdf.fonttype: 42`, so PDF text remains editable and fonts are
embedded. Verify with `.venv/bin/python -m gsvi qa <figure>.pdf`; a warning on
`output.pdf_fonts_embedded` is blocking for submission.

## 6. Venue-style comparison (visual reference only)

| Family | Column habits | Type | Frame and grid | Colourbar | Caption lead |
|---|---|---|---|---|---|
| Nature-like | 89 mm single, 183 mm double | Comic Sans MS 7 pt (Arial fallback), bold lowercase letters | Partial frame, no grid | Thin, no outline | Bold declarative title sentence |
| Science-like | 89 mm, occasionally wider | Comic Sans MS 8 pt (Times fallback), boxed axes, ticks in | Boxed, no grid | Thin, no outline | Declarative title sentence, compact methods |
| AGU/AMS-like | 190 mm double | Comic Sans MS 8 pt (Arial fallback), boxed axes | Boxed, light grid, colorbar outline on | Outline on, prominent | "Figure 1." plus descriptive title |
| General report / slide | 120–170 mm | Comic Sans MS 8–9 pt (Arial fallback) | Partial frame, generous whitespace | Minimal | Short title sentence, fewer methods |
| Atlas / cartography | 183 mm | Comic Sans MS 8–11 pt (Times fallback) | Boxed map frame, no chart spines | Outline off, units explicit | Declarative title sentence, CRS and scale stated |

Do not infer a journal's current rules from this table. It records the visual
family each preset imitates so that a plate is internally consistent; it does
not certify compliance. The type entries show the preferred Comic Sans MS stack
with its fallback in parentheses; the preferred face is the same in every
preset, so the table describes the visual family, not a journal font rule.

## 7. Preflight checklist before submission

| Gate | Check | Evidence |
|---|---|---|
| Width | Plate width matches the venue's current single/double column | Official guidelines plus `figure.size` in QA |
| Font | One preferred stack (Comic Sans MS + Xiaolai); every fallback resolves; CJK coverage complete | `gsvi font-check --preset <id> --preview out/fonts.png` |
| Size floor | No text below 6 pt at final print | `visual.min_font_size`, `visual.small_font_warning` |
| Panel labels | One case convention; every panel lettered; caption matches | Figure versus caption |
| Shared scales | Same variable/unit/range share; different variables do not | Axis limits and colorbar labels |
| Colorbar | One per variable per row/column; units on every bar | `scientific.colorbar_label` |
| Margins | No text or legend clipped; labels inside canvas | `figure.text_inside_canvas`, `visual.legend_inside_canvas` |
| DPI | 300 dpi minimum; 600 dpi where the venue asks | `output.dpi_metadata`, `output.dpi_expected` |
| PDF fonts | All fonts embedded | `output.pdf_fonts_embedded` |
| Colour | Palette role matches semantics; CVD and greyscale checked | `gsvi palette-analyze --id <id> --json` plus visual review |
| Caption | Seven required fields present; synthetic note explicit | Caption versus `references/captions.md` |
| Provenance | Generator/seed or source/version/licence/CRS in the sidecar | `.meta.json` |

If the venue's guidelines conflict with a preset, change the preset selection or
the layout, and record the deviation in the `.meta.json` sidecar. Never change a
QA threshold to make a non-compliant figure pass.

## 8. What this reference does not claim

- It does not reproduce any journal's official figure specifications.
- It does not certify that a preset's colour palette is journal-approved; the
  journal-inspired palettes are user-supplied transcriptions, not official sets.
- It does not replace the target journal's current author guidelines, colour
  policy, ethics requirements or caption style.
- It does not claim that 89, 120, 183 or 190 mm are universal; they are the
  project's four layout classes and must be mapped to the venue's current values.

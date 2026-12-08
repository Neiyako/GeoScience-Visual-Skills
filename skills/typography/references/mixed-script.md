# Mixed Latin–CJK typography and notation

> Chinese–English figures fail in predictable places: a glyph is missing, a
> bold face is simulated, a minus sign is a hyphen, or the CJK face does not
> optically match the Latin face. This reference gives the pairing rules,
> notation tables and diagnostic probes that prevent those failures.

## 1. The fallback model

Matplotlib (the repository requires ≥ 3.7) resolves text glyph by glyph across
the family list. A preset therefore does not name one font; it names an ordered
chain, and the renderer walks that chain until a face supplies the glyph. Two
consequences follow:

- A resolved Latin face does **not** guarantee CJK coverage. `DejaVu Sans`
  resolves cleanly and has no Chinese glyphs.
- The rc builder removes unavailable faces from the runtime family list while
  preserving preset order, so the effective chain is a subset of the one below.
- A face can be missing while the figure still renders, because the next chain
  entry silently takes over. That substitution is the defect to catch.

## 2. Fallback chains

| Role | Resolution order (first available wins) |
|---|---|
| Latin preferred (every preset) | Comic Sans MS → Comic Sans → DejaVu Sans |
| Latin serif fallback (A/D) | Times New Roman → STIX Two Text → DejaVu Serif |
| Latin sans fallback (C) | Arial → Helvetica → DejaVu Sans |
| Latin editorial fallback (E) | Helvetica Neue → Helvetica → Arial → DejaVu Sans |
| CJK preferred (every preset) | Xiaolai → Source Han (Sans or Serif) → Noto CJK → PingFang / Songti → STHeiti |
| CJK serif fallback (A/D) | Source Han Serif SC → Noto Serif CJK SC → Songti SC → STSong → STHeiti |
| CJK sans fallback (B/C/E) | Source Han Sans SC → Noto Sans CJK SC → PingFang SC → STHeiti → Songti SC |
| Math | STIX (`stix`) for Themes A/C/D/E; DejaVu Sans (`dejavusans`) for Theme B |

The first Latin and CJK rows are requested by every preset (user preference,
2026-12-05); the theme rows are fallback tails, so a host without Comic Sans MS
or Xiaolai resolves to the venue's fallback family rather than to a random
substitute.

`STHeiti` appears in both CJK chains as a last resort. It is a sans face, so a
serif preset that resolves to STHeiti has a visible stroke mismatch. Record it
and prefer installing Source Han Serif or Noto Serif CJK on that machine.

## 3. Pairing rules

| Latin | Pair with | Avoid | Reason |
|---|---|---|---|
| Comic Sans MS (every preset) | Xiaolai → Source Han Sans / Source Han Serif / Noto / Songti | a Latin-only CJK face | Xiaolai is the preferred CJK face and supplies the CJK and superscript glyphs Comic Sans lacks |
| Times New Roman / STIX (A/D fallback) | Source Han Serif / Noto Serif CJK / Songti | PingFang / STHeiti | serif Latin needs a serif CJK companion |
| Arial / Helvetica (C/E fallback) | Source Han Sans / Noto Sans CJK / PingFang | Songti / STSong | sans Latin with serif CJK looks like two documents |
| Math STIX | Themes A/C/D/E | DejaVu math in those themes | the preset's math face must stay consistent within a figure |
| Math DejaVu | comic theme B | STIX in a comic figure | STIX is too formal beside Comic Sans |

Additional rules:

- One Latin family and one CJK family per figure. Two CJK families in one
  figure (for example Songti for one label and Source Han Serif for another)
  reads as an accident, not a hierarchy.
- The preferred pair is Comic Sans MS + Xiaolai in every preset; do not demote
  either face to a fallback because a figure looks informal. A venue that
  explicitly forbids informal faces requires an explicit user request for another
  primary face, recorded as a STANDARD exception or CUSTOM tokens; a preset/theme
  change alone does not change the fixed primary face.
- Use the preset's pairing; do not mix a serif Latin face with a sans CJK face
  to "make the Chinese clearer".
- If a journal mandates one face, change the preset through the contribution
  process, not a single text object.

## 4. Mixed specimen

Render the specimen before annotating a real figure. Six rows expose the
common failures: Latin, units, math, CJK, mixed text and a caption.

```python
import matplotlib.pyplot as plt

from gsvi.presets import matplotlib_rc
from gsvi.render import save_figure

with plt.rc_context(matplotlib_rc("chinese-academic")):
    fig, ax = plt.subplots()
    ax.set_axis_off()
    ax.text(0.02, 0.94, "The quick brown fox jumps over the lazy dog 0123456789",
            fontsize=10, transform=ax.transAxes)
    ax.text(0.02, 0.80, "青藏高原 QTP 平均气温 4.2 °C（1980–2020）", fontsize=10,
            transform=ax.transAxes)
    ax.text(0.02, 0.64, r"$T_{\mathrm{2m}} = \overline{T} + A\sin(2\pi t/P)$", fontsize=10,
            transform=ax.transAxes)
    ax.text(0.02, 0.48, "35°N, 100°E–110°E; 8.5 m s⁻¹; −5.2 °C", fontsize=10,
            transform=ax.transAxes)
    ax.text(0.02, 0.32, "地理科学可视化：气象、水文、遥感与地形", fontsize=10,
            transform=ax.transAxes)
    ax.text(0.02, 0.14, "Fig. 1 | Annual precipitation anomaly over the synthetic island.",
            fontsize=10, transform=ax.transAxes)
    save_figure(fig, "out/mixed_specimen.png", preset="chinese-academic",
                formats=("png", "pdf"))
```

Inspect the rendered specimen at 100%: the CJK and Latin runs should share a
baseline, the CJK should not look bolder or taller than the Latin at the same
point size, the minus in `−5.2` should be a full horizontal bar, and the
superscript `⁻¹` should be legible. The repository's `render_font_preview`
produces a comparable six-row specimen for any preset:

```bash
.venv/bin/python -m gsvi font-check --preset chinese-academic --preview out/fonts.png
```

## 5. Size and leading

| Rule | Value | Reason |
|---|---|---|
| Same point size for Latin and CJK in one run | preset base size | per-script shrinking creates a visible weight step and can drop below 6 pt |
| Default leading | 1.2 | preset `line_spacing` |
| Chinese academic leading | 1.35 | CJK density needs more air between lines |
| Oversized-CJK threshold | CJK cap height > 10% above Latin cap height | beyond this the mix reads as two scales |
| Absolute minimum | 6 pt | QA hard-fails below 4.5 pt, warns below 6 pt |

If the CJK appears oversized, change the pairing (Source Han faces are designed
to sit with Latin sans and serif families) or adjust leading; do not assign a
smaller font size to the Chinese run. Matplotlib has no automatic per-script
size, so a mixed `fontsize` is a manual decision that must be applied to the
whole text object, not one substring.

## 6. Spacing and punctuation

Chinese and Latin have different spacing conventions. Matplotlib does not add
CJK–Latin spacing automatically, so insert a thin space (U+2009) when the runs
would otherwise touch.

| Boundary | Spacing | Example |
|---|---|---|
| CJK ↔ Latin word | thin space | `青藏高原 QTP 平均气温` |
| CJK ↔ number | thin space | `平均气温 4.2 °C` |
| number ↔ unit | thin space, or normal space as fallback | `120 mm` |
| number ↔ °C | space | `25.3 °C` |
| number ↔ degree in coordinates | none | `35°N` |
| number ↔ percent | none | `45%` |
| CJK punctuation | full width | `（1980–2020）` |

Punctuation rules:

- Chinese sentences use full-width punctuation: `（ ） 《 》 、 ， 。 ： ； ！ ？`.
- English captions and axis titles use ASCII punctuation: `( ) [ ] , . : ; ?`.
- Do not open a Chinese parenthesis and close it with an ASCII one, or vice
  versa.
- Use curly quotes `“ ”` in prose; ASCII `"` is a code delimiter, not a
  typographic quote. Verify quote glyphs in the coverage probe.
- Break mixed lines manually at punctuation or between CJK characters; keep a
  value and its unit on the same line. Automatic wrapping in Matplotlib is
  space-based and does not handle CJK line-breaking rules.

## 7. Units and coordinates

The canonical unit line used by the font specimen is:

`25.3 °C · 120 mm · 8.5 m s⁻¹ · 100°E–110°E · 35°N`

| Item | Write | Avoid | Why |
|---|---|---|---|
| Temperature | `25.3 °C` | `25.3°C`, `25.3 C` | `°C` is a unit and takes a space |
| Precipitation | `120 mm` | `120mm` | separate number and unit |
| Wind speed | `8.5 m s⁻¹` | `8.5 m/s`, `8.5 ms-1` | compound SI unit with superscript |
| Latitude | `35°N` | `35° N`, `35N` | hemisphere suffix closes the degree |
| Longitude | `100°E` | `100 E` | same convention |
| Longitude range | `100°E–110°E` | `100°E-110°E` | en dash for a range |
| Percentage | `45%` | `45 %` | no space before `%` |
| Negative anomaly | `−5.2 °C` | `-5.2 °C` | U+2212 true minus |
| Year range | `1980–2020` | `1980-2020` | en dash, no spaces |
| Multiplication | `2 × 3` | `2x3` | multiplication sign, not the letter x |
| Plus–minus | `±0.4 °C` | `+/-0.4` | single ± glyph |

Generate hemisphere suffixes with the cartography helpers instead of string
concatenation:

```python
from gsvi.cartography import fmt_lat, fmt_lon, fmt_lonlat

fmt_lat(35.0)             # '35°N'
fmt_lon(100.0)            # '100°E'
fmt_lonlat(100.0, 35.0)   # '(100°E, 35°N)'
f"{fmt_lon(100.0)}–{fmt_lon(110.0)}"  # '100°E–110°E'
```

The helpers strip trailing zeros and drop the hemisphere at zero, which keeps
axis labels consistent with `fmt_lonlat` in map furniture.

## 8. True minus and dashes

One character per job. Copying a hyphen where a minus belongs is the most
common numeric typographic defect, and it is invisible until a reader copies
the value or a journal's preflight checks the text layer.

| Use | Character | Code point | Example |
|---|---|---|---|
| Negative number | − | U+2212 | `−5.2 °C` |
| Range | – | U+2013 | `1980–2020`, `100°E–110°E` |
| Parenthetical break | — | U+2014 | use sparingly in captions |
| Hyphen in a compound | - | U+002D | `2-D`, `mixed-effects model` |

- Presets set `axes.unicode_minus: True`, so Matplotlib tick labels use U+2212.
  Do not override it to `False`.
- Text literals (`ax.set_xlabel("Anomaly (−5.2 °C)")`) need the U+2212
  character typed directly or inserted with `chr(0x2212)` in Python; a
  hyphen-minus is a defect.
- Mathtext (`$-5.2$`) produces a proper minus automatically. Do not write a
  Unicode minus inside mathtext.
- In plain text, an en dash takes no surrounding spaces in ranges; in a
  parenthetical em dash, use spaces or not, but consistently within a figure.

## 9. Superscripts and math

| Need | Plain text | Mathtext | Note |
|---|---|---|---|
| Speed unit | `m s⁻¹` | `$\mathrm{m\,s^{-1}}$` | Unicode only after coverage passes |
| Area, volume | `m²`, `m³` | `$\mathrm{m^2}$`, `$\mathrm{m^3}$` | U+00B2/U+00B3 |
| General power | — | `$e^{-x^2}$` | mathtext required |
| Isotope | — | `$^{14}\mathrm{C}$` | superscript before upright symbol |
| Unit subscript | — | `$T_{\mathrm{2m}}$` | subscript upright, variable italic |
| Mean | — | `$\overline{T}$` | overline, not a combining accent typed in text |

Rules:

- Unicode superscripts (`⁻`, `¹`, `²`, `³`) depend on the font; run the
  coverage probe before using them. `⁻` is U+207B, easy to miss.
- Mathtext variables are italic; units, labels and operators are upright via
  `\mathrm{...}`. A math label that is entirely italic for a unit is wrong.
- Use the preset's math fontset (`stix` or `dejavusans`); do not set a second
  math fontset for one label.
- Never fake a superscript with a smaller font size and a manual offset. It
  breaks copying, alignment and accessibility.

U+207B (superscript minus) is not universal. On this repository's reference
macOS, Times New Roman, Arial, Songti SC, STHeiti, PingFang SC and Comic Sans
MS lack it; Xiaolai, STIX Two Text, Helvetica and DejaVu provide it. Comic Sans
MS is now the first Latin face in every preset, so a plain `m s⁻¹` always draws
the `⁻` from a later face (Xiaolai or the math fallback), which can look
slightly heavier than the rest of the unit. For journal figures, prefer the
mathtext form `$\mathrm{m\,s^{-1}}$` so the whole unit comes from one math face;
reserve plain-text `m s⁻¹` for drafts and for strings the coverage probe proves.

## 10. Glyph-coverage probes

The font audit uses two default probes and the CJK preview text:

| Probe | Content | Catches |
|---|---|---|
| Latin/symbol | `GeoScience ±×°′″–— μ °C` | ±, ×, degrees, primes, dashes, micro, °C |
| Extended numeric | `− ⁻¹ ⁰ ¹ ² ³` | true minus, superscript minus and digits |
| CJK | `地理科学可视化气象水文遥感地形` | common scientific Chinese characters |

```python
from gsvi.fonts import check_fonts, find_font_file, glyph_coverage

for row in check_fonts(["Comic Sans MS", "Xiaolai"]):
    print(row["requested"], row["available"],
          row.get("latin", {}).get("missing"),
          row.get("cjk", {}).get("missing"))

path = find_font_file("Xiaolai")
if path:
    result = glyph_coverage(path, "GeoScience ±×°′″–— μ °C ⁻¹ − ² 地理科学可视化")
    print(result["family"], result["style"], result["ok"], result["missing"])
```

Interpretation thresholds:

- Any probe glyph missing from **every** face in the chain is fatal: the
  renderer has no fallback left and will draw tofu or drop the character.
- A glyph missing from the first face but present later is not fatal; confirm
  the rendered specimen still shows it at the expected weight.
- Missing `μ` breaks unit labels; missing `±` breaks uncertainty; missing `′`
  or `″` breaks minute/second coordinates; missing `−` breaks negative values.
- A missing U+207B in the primary face is not fatal when the chain contains
  STIX Two Text or DejaVu, but the glyph comes from a different face. Treat the
  resulting weight mix as a visual warning and use mathtext when it shows.
- A non-empty `missing` list on the resolved CJK face for the CJK probe is
  fatal for Chinese text; change the face, not the string.

## 11. Failure modes

| Symptom | Cause | Detection | Fix |
|---|---|---|---|
| Tofu boxes (□) or blank gaps where Chinese should be | CJK run resolved to a Latin-only face; no chain member carries the glyph | `glyph_coverage` returns missing CJK characters; preview shows boxes | install Xiaolai or Source Han/Noto CJK, or choose a preset whose chain resolves; re-run `font-check` |
| Fake bold | requested weight has no real bold face; renderer or downstream editor thickens glyphs artificially | title stroke width equals body, or strokes look uneven and counters fill in; preview title is not visibly bolder | use a family with a true bold face (Comic Sans MS Bold, Times New Roman Bold, Source Han/Noto Bold); Xiaolai ships Regular only, so bold Chinese is synthesised — drop bold and use size or case for hierarchy |
| Missing minus | `axes.unicode_minus` disabled, or a hyphen typed into a text literal, or the face lacks U+2212 | tick values and annotations show `-5` instead of `−5`; copy text from the PDF and inspect the code point | keep `axes.unicode_minus: True`; type U+2212 or use mathtext; verify the glyph in the coverage probe |
| Substituted fonts | requested face absent; the next chain entry renders instead | `missing_latin` / `missing_cjk` non-empty; text width, weight or terminals differ from the reference preview; labels that fit before now overlap | install the requested face; if impossible, accept the substitute in writing and re-check size and overlaps |
| Oversized CJK | CJK face has a larger optical size or different vertical metrics than the Latin face | at the same point size, a Chinese character is visibly more than 10% taller than a Latin capital; mixed lines look stepped | pair by design (Comic Sans MS + Xiaolai, Times + Source Han Serif, Arial + Source Han Sans); change the CJK face or leading, not the per-script point size; never drop below 6 pt |
| Punctuation collision | ASCII and full-width punctuation mixed, or missing CJK–Latin spacing | brackets and commas sit unevenly; a Latin word touches a Chinese character | one punctuation system per language run; insert U+2009 at CJK–Latin boundaries |

These failures are visual before they are numerical. A passing `font-check` is
necessary but not sufficient: open the preview and the rendered figure at 100%
of final size before signing off.


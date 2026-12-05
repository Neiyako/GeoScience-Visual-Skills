# Scientific Figure Gallery

A reference gallery for scientific figure design. Each entry pairs a canonical
source with one transferable design lesson and a runnable GSVI counterpart.
The sources are cited, not reproduced: no third-party figures are copied into
this repository. Every local example uses synthetic `gsvi.data` fixtures and is
rendered with the presets in `design-presets/`.

Entries are grouped by figure type, not by discipline. A source is included only
when its design argument is specific enough to change a decision in the script.
No URLs are listed: the citation is enough to locate each work, and unverified
links were deliberately omitted.

## Distribution

### 1. Four datasets, same statistics — F. J. Anscombe

**Source.** F. J. Anscombe, "Graphs in Statistical Analysis," *The American
Statistician* 27(1), 1973, pp. 17–21.

**Lesson.** Mean, variance, correlation and a fitted line can be identical while
the data-generating pattern is completely different. A summary without the raw
observations hides curvature, outliers and leverage. Show the observations
behind every estimate; let the summary sit on top of the evidence, not replace
it.

**GSVI counterpart.** `examples/statistical/01_gradient_bar.py` — jittered raw
points sit inside each bar, with the 95% CI and the control-mean rule.

### 2. Raincloud plots — Allen, Poggiali, Whitaker, Marshall & Kievit

**Source.** M. Allen, D. Poggiali, K. Whitaker, T. R. Marshall & R. A. Kievit,
"Raincloud plots: a multi-platform tool for robust data visualization,"
*Wellcome Open Research* 4, 2019, article 63.

**Lesson.** A distribution claim needs three aligned layers: raw observations,
a density or violin, and a compact summary. The half-violin shows shape, the
jittered dots show n and tails, and the summary shows the estimate. Bars of
means alone are the wrong grammar for skewed or multimodal data.

**GSVI counterpart.** `examples/statistical/04_gradient_violin.py` — aligned
gradient violins, raw points and per-group summaries on one shared axis.

## Relationship

### 3. Graphical perception — Cleveland & McGill

**Source.** W. S. Cleveland & R. McGill, "Graphical Perception: Theory,
Experimentation, and Application to the Development of Graphical Methods,"
*Journal of the American Statistical Association* 79(387), 1984, pp. 531–554.

**Lesson.** Accuracy of judgment falls in a known order: position on a common
scale, then position on non-aligned scales, then length, angle/slope, area, and
colour. Give the primary comparison a position encoding; reserve colour for a
secondary variable such as a residual, and always attach a scale to it.

**GSVI counterpart.** `examples/statistical/03_gradient_scatter.py` — dose and
response use x/y position; colour encodes the residual, with a labelled scale.

### 4. Same stats, different graphs — Matejka & Fitzmaurice

**Source.** J. Matejka & G. Fitzmaurice, "Same Stats, Different Graphs:
Generating Datasets with Varied Appearance and Identical Statistics through
Simulated Annealing," *Proceedings of CHI 2017*, ACM.

**Lesson.** Datasets can share mean, standard deviation and Pearson correlation
yet have entirely different structure. A correlation coefficient is not a
relationship plot. Inspect the joint distribution and reorder or group variables
so that block structure and clusters become visible.

**GSVI counterpart.** `examples/statistical/05_gradient_correlation.py` — a
hierarchically ordered lower-triangle correlation matrix, diverging scale
centred at r = 0.

## Time series

### 5. Data-ink and small multiples — Edward Tufte

**Source.** E. R. Tufte, *The Visual Display of Quantitative Information*,
Graphics Press, 1983 (2nd ed. 2001).

**Lesson.** Maximize data-ink: remove frames, gridlines and fills that do not
encode a variable. When series are compared, use small multiples on shared
scales and one visual style. Context belongs in a pale band or a thin reference
line, never in a competing series of equal weight.

**GSVI counterpart.** `examples/statistical/02_gradient_line.py` — a pale 95%
interval band and a thin rolling-median baseline support the anomaly-coloured
line.

### 6. The space–time diagram — Ernest Hovmöller

**Source.** E. Hovmöller, "The Trough-and-Ridge Diagram," *Tellus* 1(2), 1949,
pp. 62–66.

**Lesson.** A Hovmöller diagram collapses a moving field onto one page: time on
one axis, distance on the other, value as colour or contour. The diagonal
pattern is the propagation. Label the direction explicitly, centre a diverging
scale on the physical zero, and keep contour levels stated.

**GSVI counterpart.** `examples/statistical/08_hovmoller.py` — a synthetic wave
packet with a zero-centred diverging scale, ±0.5 contours and a phase arrow.

### 7. Model comparison in one frame — Karl E. Taylor

**Source.** K. E. Taylor, "Summarizing multiple aspects of model performance in
a single diagram," *Journal of Geophysical Research: Atmospheres* 106(D7),
2001, pp. 7183–7192.

**Lesson.** Correlation (angle), amplitude ratio (radius) and normalized RMS
(arcs) can share one polar frame, but only when the geometry is explained and a
reference observation is plotted. Add a table of exact values so the figure is
auditable rather than merely persuasive.

**GSVI counterpart.** `examples/statistical/07_taylor_diagram.py` — four models
against an observation reference, with RMS arcs and a statistics table that
doubles as the legend.

## Map

### 8. How maps persuade — Mark Monmonier

**Source.** M. Monmonier, *How to Lie with Maps*, University of Chicago Press,
1991 (2nd ed. 1996; 3rd ed. 2018).

**Lesson.** Every map is an argument. Projection, class breaks, symbol scaling
and omission all change the message, and decoration can imply boundaries or
precision the data do not support. State the projection, classification and
data vintage; disclose synthetic or fictional geography.

**GSVI counterpart.** `examples/cartography/06_temperature_anomaly.py` — a
signed anomaly on a stated Lambert conformal conic projection, with a
zero-centred two-slope scale and an explicit fictional-island note.

### 9. Colour schemes matched to measurement — Cynthia A. Brewer

**Source.** C. A. Brewer, *Designing Better Maps: A Guide for GIS Users*, Esri
Press, 2005 (2nd ed. 2015).

**Lesson.** Match the scheme to the measurement: sequential for magnitude,
diverging with a meaningful midpoint for signed anomaly, qualitative for
nominal classes. Limit the number of classes, order hues by lightness, and test
the result in greyscale and under colour-vision deficiency.

**GSVI counterpart.** `examples/cartography/05_precipitation.py` — a sequential
`gsvi-monsoon` raster with 500–2000 mm isohyets and a units-labelled colorbar.

### 10. Visual variables and figure-ground — Jacques Bertin

**Source.** J. Bertin, *Semiology of Graphics: Diagrams, Networks, Maps*,
trans. W. J. Berg, University of Wisconsin Press, 1983 (French original 1967).

**Lesson.** Position, size, value, texture, colour, orientation and shape have
different perceptual jobs: some are selective, some ordered, some only
associative. Use one variable per distinction, and build figure-ground so the
study area reads before the furniture. Direct labels beat a legend that forces
eye travel.

**GSVI counterpart.** `examples/cartography/08_inset_locator.py` — direct
province labels, a red study-area box and a locator inset establish hierarchy
without a separate legend.

## Terrain

### 11. Relief depiction — Eduard Imhof

**Source.** E. Imhof, *Cartographic Relief Presentation*, ed. H. J. Steward,
Walter de Gruyter, 1982 (German original 1965).

**Lesson.** Hillshade is a subdued multiplier under hypsometric tint, not a
separate competing layer. Light from the northwest, keep shadows consistent,
and let contours carry the measurable values. Any vertical exaggeration used
for illumination must be stated; elevations themselves stay true.

**GSVI counterpart.** `examples/terrain/01_relief_map.py` — hypsometric tint
blended with multidirectional hillshade, computed contours, and a stated
2× illumination z-factor.

### 12. Profiles and vertical exaggeration — Robinson et al.

**Source.** A. H. Robinson, J. L. Morrison, P. C. Muehrcke, A. J. Kimerling &
S. C. Guptill, *Elements of Cartography*, 6th ed., Wiley, 1995.

**Lesson.** A profile is a controlled distortion. State both the horizontal and
vertical scales, label the vertical exaggeration rather than hiding it, and
choose a contour interval that follows the data range and remains legible. The
profile must be traceable back to the map line it samples.

**GSVI counterpart.** `examples/terrain/03_profiles.py` — terrain profiles with
an explicit vertical-exaggeration statement and a matching map transect.

## Multi-panel

### 13. Ten simple rules for better figures — Rougier, Droettboom & Bourne

**Source.** N. P. Rougier, M. Droettboom & P. E. Bourne, "Ten Simple Rules for
Better Figures," *PLOS Computational Biology* 10(9), 2014, e1003833.

**Lesson.** Design for the reader's question, not the software default: one
message per figure, consistent typography, direct labels, no unexplained
colour, and a caption that can stand alone. A 2×2 panel needs one shared title,
one lettering convention and scales that are comparable across panels.

**GSVI counterpart.** `examples/statistical/09_journal_palette_panel.py` — a
2×2 panel with one title, one lettering convention and a measured palette
subset in every panel.

### 14. Physical constraints of journal figures — Nature Portfolio

**Source.** Nature Portfolio, "Figure guidelines," author guidelines,
Springer Nature, current edition (accessed 2026).

**Lesson.** Journal multi-panel figures are engineered to a physical width:
89 mm single column and 183 mm double column, sans-serif labels near 5–7 pt at
final size, bold lowercase panel letters, and one shared colorbar per row when
the variable is shared. Everything must remain inside the final canvas; a
figure that only works on screen is not submission-ready.

**GSVI counterpart.** `examples/cartography/07_multi_region.py` — regional
panels with shared colour limits and one labelled colorbar for the common
variable.

## How to use this gallery

- Start from the figure type and the scientific question, then read the lesson.
  The source is an argument, not a template to trace.
- Open the local script, run it, and inspect the PNG at 100% (never a thumbnail).
  Check whether the stated lesson is actually visible in the output.
- Copy the decision, not the colours. Re-measure palettes and re-check the
  target journal's current figure guidelines before submission.
- In a caption or review response, cite the principle and the local
  implementation, not the source figure. "Cleveland–McGill ordering" and a
  path to the script are stronger than "looks like Nature."
- Treat the Nature, Science, AGU and AMS presets as visual references, not
  official submission specifications.

## Copyright note

No third-party figures are reproduced in this document or in the GSVI
repository. Author names, titles and citations are factual references. All GSVI
example figures are original outputs generated from synthetic fixtures. Citing
a work does not grant permission to reuse its figures: obtain permission from
the copyright holder (usually the publisher or author) and follow the journal's
reprint policy before adapting or re-rendering a published graphic.

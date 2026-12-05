# Bad practice vs corrected choice

A 2 x 2 teaching figure: each row shows the same synthetic data twice, first
with a common misleading choice and then with its correction.

![Bad practice vs corrected choice](output/01_bad_vs_good.png)

- **Script:** `01_bad_vs_good.py`
- **Output:** `output/01_bad_vs_good.{png,pdf}`, plus `.qa.json` and `.meta.json`
- **Preset / size:** `nature`, 183 x 140 mm, 300 dpi
- **Data:** synthetic only — five fixed response indices and a deterministic
  Gaussian-bump precipitation field over the fictional `gsvi.data.synth_land`
  island (0–20°E, 58–70°N). Not observations.
- **Run:** `.venv/bin/python examples/bad-practices/01_bad_vs_good.py`
- **QA:** PASS (26 checks, 0 warnings, 0 failures).

The bad panels are deliberately wrong but still legible. Red ✗ marks the
violation; green ✓ marks the corrected panel. Each panel carries a one-line
caption naming its main fault or fix.

| Panel | Violation | Why it misleads | Corrected rule |
|---|---|---|---|
| a | Y-axis truncated at 50 (zero hidden) | A 58→72 index range looks like a threefold difference; readers overestimate the effect | Bar charts start at zero. If clipping is unavoidable, break the axis visibly and say where it starts |
| a | Rainbow colours for unordered sites | Hue implies an ordering and spends the strongest channel on nominal categories | One semantic qualitative palette for all categories; label categories directly |
| a | Decorative gradient plus offset shadow ("3D") | Implies depth or a second variable; the shadow hides where each bar ends | Flat fills. Gradient or shadow only when it encodes a real variable or hierarchy |
| a | Generic `y` axis title, no units | Nobody can tell what was measured or on what scale | Name the variable and units, e.g. `Response (index points)` |
| b | *(corrected)* zero baseline, one Okabe–Ito palette, direct value labels, units | — | Honest baseline; one qualitative palette; labels instead of a rainbow; axis title includes units |
| c | Mercator at 58–70°N, with the panel aspect stretched to fill the cell | Mercator area inflation grows roughly as sec²(latitude); high-latitude features look too large and shapes stretch. The extra aspect stretch compounds it | Use an equal-area projection (Albers, Lambert Azimuthal Equal Area, Equal Earth) and keep equal aspect in projected coordinates |
| c | Rainbow (`jet`) continuous field | Non-monotonic lightness invents apparent boundaries and fails CVD and greyscale checks | Perceptually uniform sequential palette (`gsvi-monsoon`, `batlow`, `viridis`, `cividis`) |
| c | No scale bar, no graticule labels, no map-level source note | Distance and provenance cannot be judged from the map itself | Add a km scale bar, labelled graticule and a source/credit note |
| d | *(corrected)* Albers Equal Area, sequential `gsvi-monsoon`, scale bar, graticule labels, labelled colorbar with units | — | Equal-area projection; one sequential palette; labelled scale and colorbar; shared 0–2500 mm yr⁻¹ limits with panel c |

## Composition rules applied

- One shared title, one provenance line, and a/b/c/d panel letters in one style.
- Both map panels use the same 0–2500 mm yr⁻¹ colour limits even though the
  bad panel uses a rainbow palette.
- Every colorbar that remains in the figure is labelled; every numeric axis in
  the corrected panels carries a variable name and units.
- The figure-level provenance line is a layout requirement. The bad map still
  omits its own map-level source note, which is the point being taught.

The figure is a teaching aid, not a journal plate: the bad panels intentionally
break rules so that each correction can be named.

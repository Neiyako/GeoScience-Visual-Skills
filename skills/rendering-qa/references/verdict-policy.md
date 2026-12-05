# Verdict Policy: Five Values, Evidence, and Release

This file defines how a rendering QA result becomes a verdict. The verdict is
the only summary of a figure's QA state; the pass/warn/fail/not-run counts are
evidence, not a score. Never convert them into a percentage, a star rating or a
weighted average. A figure with 99 passes and one hard failure is `FAIL`.

## 1. The five verdicts

| Verdict | Definition | Allowed when | Forbidden when | Release action |
|---|---|---|---|---|
| `PASS` | Every required automated check passed and every manual gate was executed and passed | No `fail`, no required `not_run`, no unresolved `warn`; all manual rows recorded as pass | Any warning, missing row, missing artifact or failed check | Release; retain evidence |
| `CONDITIONAL_PASS` | The figure has warnings or accepted limitations but no hard failure and no missing required evidence | Zero `fail`; zero required `not_run`; every `warn` has a written reason, remediation and residual risk | A hard failure; an unrecorded manual gate; an untested requirement | Release only with a signed acceptance record |
| `FAIL` | At least one hard automated check failed, or at least one manual scientific/visual/output gate failed | `fail` count > 0, or a manual gate records a defect | Never used for a warning or an untested check | Block; fix the figure or change the claim |
| `INSUFFICIENT_EVIDENCE` | The evidence needed to decide was not produced | A required check is `not_run`; an inspector or provider is unavailable; a baseline is missing; a manual gate is unrecorded | A complete run with passes | Do not release; obtain evidence or state a limitation |
| `NOT_RUN` | QA was not executed at all | The report is a draft, or the artifact was never inspected | Any figure presented as final or publication-ready | Treat as a draft; run QA |

The verdict must name exactly one of these five strings. There is no
"mostly pass", no numeric confidence and no silent downgrade of a failure.

## 2. Aggregation precedence

`gsvi.qa.report.aggregate` implements the following order. Earlier conditions
win.

```text
1. no checks at all                    -> INSUFFICIENT_EVIDENCE
2. any check.status == "fail"          -> FAIL
3. any required check.status == "not_run" -> INSUFFICIENT_EVIDENCE
4. any check.status == "warn"          -> CONDITIONAL_PASS
5. otherwise                           -> PASS
```

Consequences:

- A single hard failure dominates an arbitrary number of passes.
- A missing required check is not "probably fine"; it is insufficient
  evidence.
- Warnings are never ignored by the aggregate; they produce
  `CONDITIONAL_PASS`, which requires an acceptance record.
- The aggregate emits four verdicts. `NOT_RUN` is the process-level verdict
  when no QA was executed; it is also the per-check status `not_run`. A
  check-level `not_run` must never be reported as `PASS`.

## 3. Check statuses and required flags

| Check status | Meaning | Effect on aggregate |
|---|---|---|
| `pass` | The check ran and found no defect | Counts toward `PASS` |
| `warn` | The check ran and found a condition that needs a decision | Forces `CONDITIONAL_PASS` if nothing worse exists |
| `fail` | The check ran and found a hard defect | Forces `FAIL` |
| `not_run` | The check could not run | Forces `INSUFFICIENT_EVIDENCE` if the check is required |

Every built-in check created by `gsvi.qa.check` defaults to `required=True`;
the built-in inspectors do not create optional checks. `Check(required=False)`
is available to project code for genuinely optional evidence, and an optional
`not_run` does not force `INSUFFICIENT_EVIDENCE`. Do not use `required=False` to
hide a mandatory gate.

## 4. Evidence standard

A verdict is only as good as its evidence. Each automated finding needs a
report path and the command that produced it. Each manual row needs an
observer, a date, the artifact path, the viewing condition and the result.

| Evidence type | Minimum record | Not sufficient |
|---|---|---|
| Automated | `<stem>.qa.json` path; exact `gsvi qa` or `save_figure` run; check id; measured `evidence` fields | "The tool passed it" |
| Manual scientific | Check row, artifact and sidecar inspected, observation, pass/fail | "Looks scientifically correct" |
| Manual visual | 100% view at the intended mm width; white/black/greyscale; CVD simulation where relevant; observation | A thumbnail preview |
| Manual output | Measured physical size, format, font list, colour mode, file validity | Opening the file and closing it |
| Regression | Baseline and current paths; SSIM, dHash, verdict; visual review of both images | The verdict alone |
| Palette | `gsvi palette-analyze --id <id> --json` output | A palette tag or a verbal claim |
| Font | `gsvi font-check --preset <id> --json` or `--preview` output | "The font looks installed" |

Rules:

- No code-only inspection may be reported as a visual pass. The PNG or PDF
  must be opened.
- A palette-level `PASS` is evidence for the palette, not for the figure.
- A font-level resolution check is not evidence that the PDF embedded the
  font; use the PDF inspector for embedding.
- A missing row makes the honest verdict `INSUFFICIENT_EVIDENCE`, not `PASS`.
- The counts `pass`/`warn`/`fail`/`not_run` are evidence counts, not a score.
  Do not rank figures by them or average them.

## 5. `CONDITIONAL_PASS` acceptance policy

`CONDITIONAL_PASS` is a release decision with a debt record, not a softer
`PASS`. Every warning needs all of the following before the figure is released:

| Field | Content |
|---|---|
| Check id | The exact id, for example `output.dpi_metadata` |
| Measured value | The evidence value that triggered the warning |
| Why acceptable | The concrete reason this use case tolerates it |
| Remediation | What will remove it, or why it cannot be removed |
| Residual risk | What could still go wrong in print or review |
| Owner and date | Who accepts the risk and when |
| Scope | Figure version or release identifier |

Example of an acceptable warning: `output.dpi_metadata` is absent, but the PNG
is 3543 px wide, the intended width is 300 mm and the measured effective DPI is
300; the venue checks pixels, not metadata. The acceptance record states this,
the owner and the date. Example of an unacceptable warning: a 4.5 pt tick label
accepted as "small but readable"; the correct action is to raise it to at
least 6 pt.

Rules:

- Never convert a `FAIL` into `CONDITIONAL_PASS`. Hard failures are not
  negotiable.
- Never accept a warning whose evidence you did not read.
- Warnings that represent a real defect must be fixed, not accepted.
- An acceptance record does not travel to a new figure version; re-evaluate
  it after any change.

## 6. `FAIL` policy

`FAIL` blocks submission, release and "publication-ready" claims. The hard
fails in the implemented suite are narrow and unambiguous:

- missing file (`output.file_exists`);
- unreadable raster (`output.file_valid`);
- unparseable PDF (`output.pdf_readable`);
- zero-page PDF (`output.pdf_pages`);
- text below 4.5 pt (`visual.min_font_size`);
- regression below the `FAIL` thresholds in `compare_images`.

A manual scientific, visual or output gate can also fail. When it does:

1. Record the failing check and the evidence.
2. Fix the figure or change the claim; do not remove the check.
3. Re-render and re-run the full suite, not only the failed check.
4. Do not update a baseline to make a regression pass unless a human has
   visually reviewed the change and recorded why the new rendering is correct.

## 7. `INSUFFICIENT_EVIDENCE` policy

Use `INSUFFICIENT_EVIDENCE` when the evidence does not exist, including:

- a required check has status `not_run`;
- `pypdf` is unavailable and the PDF cannot be inspected;
- a palette provider package is missing, so `palette-analyze` cannot measure;
- a regression baseline or current directory is missing or empty;
- a manual scientific, visual or output row has not been performed;
- the artifact was modified after the QA report was generated.

The action is to obtain the evidence, install the optional dependency, restore
the baseline, run the missing manual protocol, or explicitly scope the claim
down. Do not fill the gap with an assumption. Do not report `PASS` because the
figure "looks fine". A limitation may be disclosed in the report, but the
verdict stays `INSUFFICIENT_EVIDENCE` until the required evidence exists.

## 8. `NOT_RUN` policy

`NOT_RUN` means no QA was executed. It is appropriate for:

- a draft figure shared for design feedback, explicitly not for release;
- a first render before any QA command or manual inspection;
- a batch that was skipped.

It is never appropriate for a submission, a release checklist, a caption that
says "publication-ready", or a hand-off to a collaborator as final. To leave
`NOT_RUN`, run `save_figure` with `run_qa=True` (or `gsvi qa` on the saved
artifact), perform the manual gates, and issue a real verdict. `NOT_RUN` is not
a pass and must not be counted as one.

## 9. Iteration loop (maximum three rounds)

A round is one complete pass through: fix, re-render, re-run the automated
suite, repeat the manual gates affected by the fix, and log the result. The
check set must stay the same across rounds; do not remove checks to reach a
pass.

| Round | Purpose | Allowed changes | Exit condition |
|---|---|---|---|
| 1 | Remove hard fails and obvious warnings | Data, limits, labels, fonts, layout, export settings | No `fail`; warnings understood |
| 2 | Close manual scientific/visual/output gaps and run regression | Annotations, legends, colors, physical size, embedding | All manual rows recorded; regression understood |
| 3 | Confirmation only | No new design changes; only defect fixes already identified | Verdict is supportable; residual defects recorded |

Stop rules:

- Hard cap: three rounds. After round 3, stop and report the remaining defects
  with the verdict they imply.
- Stop early if two consecutive rounds produce no new evidence; repeating the
  same fix without a new hypothesis is not progress.
- If a fix changes the figure materially, the previous acceptance records are
  void; re-run the full suite.
- Never update a regression baseline to turn a `FAIL` into `PASS` without a
  recorded visual review.
- If the remaining defect is a scope or data problem, report it instead of
  iterating the rendering.

Round log entry:

```text
Round: <n>
Change: <what changed and why>
Artifacts: <paths and versions>
Before: <failing check ids and manual rows>
After: <same ids and rows>
New evidence: <report path, measurements, visual observation>
Residual: <defects and implied verdict>
```

## 10. Report template

Copy this template and replace every angle-bracket field. Delete no sections;
write "none" where a section does not apply.

```markdown
# Rendering QA report

## Scope
- Figure: <artifact path(s)>
- Version or commit: <identifier>
- Preset: <preset id>   Engine: <engine and version>
- Target: <venue, final width mm, DPI, formats, colour policy>
- Round: <1-3 of 3>

## Verdict
**<PASS | CONDITIONAL_PASS | FAIL | INSUFFICIENT_EVIDENCE | NOT_RUN>**

## Automated evidence
- Report: <qa.json path>
- Command: <exact command>
- Counts: pass=<n> warn=<n> fail=<n> not_run=<n>
- Findings:
  | Check id | Status | Measured evidence | Action |
  |---|---|---|---|

## Manual scientific gate
| Check | Result | Evidence |
|---|---|---|
| Data completeness | pass/fail/not run | <observation and source> |
| Units | pass/fail/not run | <observation> |
| CRS / projection (maps only) | pass/fail/not run/n.a. | <observation> |
| Numerical mapping | pass/fail/not run | <observation> |
| Boundary accuracy (maps only) | pass/fail/not run/n.a. | <observation> |
| Ranges | pass/fail/not run | <observation> |
| Provenance | pass/fail/not run | <sidecar fields> |
| Uncertainty | pass/fail/not run/n.a. | <definition and n> |

## Manual visual gate
| Check | Result | View setting | Evidence |
|---|---|---|---|
| Contrast | pass/fail/not run | 100%, <mm> width, white/black/greyscale | <observation> |
| Font size | pass/fail/not run | final print size | <smallest text and size> |
| Line weights | pass/fail/not run | 100% | <observation> |
| Occlusion | pass/fail/not run | full figure | <observation> |
| Legend | pass/fail/not run | full figure | <observation> |
| Text overlap | pass/fail/not run | full figure | <automated pairs plus observation> |
| Hierarchy | pass/fail/not run | full figure | <observation> |
| Whitespace | pass/fail/not run | full figure | <observation> |

## Manual output gate
| Check | Result | Measurement | Evidence |
|---|---|---|---|
| DPI | pass/fail/not run | <dpi> | <metadata or px/mm> |
| Pixel size | pass/fail/not run | <px> vs <expected px> | <calculation> |
| Formats and validity | pass/fail/not run | <formats> | <open/parse result> |
| Font embedding | pass/fail/not run | <embedded fonts> | <PDF font list> |
| Physical size | pass/fail/not run | <mm> vs <target mm> | <PDF page box or px/dpi> |
| Colour mode / alpha | pass/fail/not run | <mode> | <observation> |
| Compression / artifacts | pass/fail/not run | <setting> | <100% view> |
| SVG behaviour | pass/fail/not run/n.a. | <viewer> | <observation> |

## Warnings accepted
| Check id | Measured value | Why acceptable | Remediation | Residual risk | Owner and date |
|---|---|---|---|---|---|

## Regression
- Baseline: <path>   Current: <path>
- SSIM: <value>   dHash distance: <value>   Verdict: <verdict>
- Visual review: <files opened and conclusion>

## Residual defects
<none, or a list with check id, severity and implied verdict>

## Sign-off
- Reviewer: <name>
- Date: <ISO date>
- Statement: <"Evidence reviewed; verdict issued" or "not signed">
```

A signed `PASS` requires every manual row to read pass (or n.a. where the
check legitimately does not apply) and every automated required check to pass.
Anything else is `CONDITIONAL_PASS`, `FAIL`, `INSUFFICIENT_EVIDENCE` or
`NOT_RUN` as defined above.

## 11. Illustrative reports

The following examples are hypothetical templates, not measured evidence.
Use the real report files for real figures.

### Example A — `CONDITIONAL_PASS`

```text
Verdict: CONDITIONAL_PASS
Counts: pass=24 warn=1 fail=0 not_run=0
Warning: output.dpi_metadata — no usable DPI metadata.
Acceptance: PNG is 3543 px wide, intended width 300 mm, effective 300 dpi;
the venue accepts pixel dimensions. Owner: <name>, <date>.
Manual scientific: all applicable rows pass.
Manual visual: all rows pass at 300 mm, white/greyscale/deuteranopia.
Manual output: physical size 300.0 mm; PDF fonts embedded; PNG valid.
Regression: not applicable (new figure).
Residual: metadata debt only; re-save through save_figure if the venue asks.
```

The warning is real and recorded; the figure is not described as an
unqualified pass.

### Example B — `FAIL`

```text
Verdict: FAIL
Counts: pass=18 warn=2 fail=1 not_run=0
Finding: visual.min_font_size — 3 text objects below 4.5 pt (tick labels 2.8 pt).
Manual visual: font size fails; ticks unreadable at final width.
Residual: raise preset tick size and re-render; re-run all checks next round.
```

A single hard fail blocks release; the two warnings do not soften it.

### Example C — `INSUFFICIENT_EVIDENCE`

```text
Verdict: INSUFFICIENT_EVIDENCE
Counts: pass=0 warn=0 fail=0 not_run=1
Finding: output.unsupported — no inspector for .svg.
Action: QA the PNG and PDF; open the SVG in the target viewer and record the
manual SVG row. Until that row exists, the figure is not released.
```

`gsvi qa` returns this for SVG input by design. Do not convert it to `PASS`
because the PNG passed.

### Example D — `NOT_RUN`

```text
Verdict: NOT_RUN
Reason: first draft for design review; no QA command or manual gate executed.
Action: run save_figure with run_qa=True, perform the manual gates, then issue
a real verdict before calling the figure final.
```

## 12. Baselines and retention

- Keep `.qa.json`, `.meta.json`, the regression manifest and the signed report
  with the released figure.
- Baseline updates are deliberate acts: inspect both images, record the reason,
  then `gsvi regression capture --source <dir> --baseline <dir> --overwrite`.
- Re-run QA after any change to the figure, preset, palette, font, engine or
  data. An old report does not cover a new artifact.
- Reports are reproducible evidence: the command, artifact path, counts and
  check evidence must remain readable after the session ends.
- Do not commit figures copied from journals or galleries; link to the
  repository examples instead.

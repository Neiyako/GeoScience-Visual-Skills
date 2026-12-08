# Design enforcement examples

These two runnable scripts show the mandatory design gate in both directions.

| Script | What it proves | Expected output |
|---|---|---|
| `01_compliant.py` | A figure drawn with `session.tokens` palette roles, fixed Comic Sans MS + Xiaolai faces and the preset size passes the live and artifact audits. | `output/01_compliant.{png,pdf,svg}` plus `.meta.json`, `.qa.json`, `.design-qa.json`; design verdict `PASS` |
| `02_noncompliant_rejected.py` | A data line recoloured to Matplotlib's default `#1f77b4` is detected, auto-correction refuses to change data colours, and STRICT raises before writing. | No delivered `02_noncompliant.*` files; `DesignComplianceError` is caught and reported |

Run from the repository root:

```bash
.venv/bin/python examples/design-enforcement/01_compliant.py
.venv/bin/python examples/design-enforcement/02_noncompliant_rejected.py
```

The first script writes real artifacts; the second writes nothing on purpose.
Both use the deterministic `gsvi.data.sensor_series()` fixture and no network.
A design `PASS` is separate from scientific and visual QA; the scientific
verdict for these examples remains `NOT_RUN` because no scientific checks were
supplied.

The gate applies to figures rendered through `DesignSession`. Older examples
that still call `gsvi.render.save_figure` — including cartography and excellent
plates that pin Times or Arial for an explicit journal brief — are legacy
structural writers and are not design-compliance evidence.

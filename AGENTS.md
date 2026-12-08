# AGENTS.md

Guidance for coding agents working in this repository. Humans: see [README.md](README.md) or [README.en.md](README.en.md); a machine-readable index is in [llms.txt](llms.txt).

## What this repo is

GSVI = Claude Code skills (`skills/`) + a Python package (`tools/gsvi/`) that renders scientific figures and runs QA. Figures are produced only by runnable scripts; design tokens live in `design-presets/` and `palettes/`. The mandatory design rules are in [`DESIGN_CONSTITUTION.md`](DESIGN_CONSTITUTION.md) with the machine-readable mirror `design-presets/constitution.yaml`; `tools/gsvi/design/` implements the tokens, adapters, auditor, enforcement levels and the `DesignSession` workflow.

## Commands

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,statistical,geographic,three-d]"
.venv/bin/python -m pytest -q          # 327 passed, 1 skipped (85 design tests)
.venv/bin/python -m gsvi.cli env
.venv/bin/python -m gsvi design verify-presets
.venv/bin/python -m gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
bash tests/run_all.sh                   # full gate; pixel regression needs local fonts
```

## Rules

- Agent-generated figures go through `gsvi.design.DesignSession`; a bare `save_figure` call is a legacy structural writer, not design-compliance evidence.
- The fixed primary faces are **Comic Sans MS** (Latin) and **Xiaolai** (CJK) unless the user explicitly requests another face. STRICT treats a missing fixed face as a hard error; never substitute silently.
- STRICT is the default enforcement level. STANDARD exceptions require `DesignException(check_id, reason, approved_by)`; CUSTOM tokens still require internal consistency.
- Never report `NOT_RUN` as `PASS`. Verdicts are PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN.
- Scientific QA, Visual QA and Design QA are separate outputs; do not merge them into one verdict. A design PASS is not a scientific or visual PASS.
- The design auditor must inspect actual artifacts and resolved fonts, not source declarations. Failed STRICT deliveries are quarantined under `.gsvi-rejected/`.
- Do not add network access to examples or tests. Data is read from `data/real/` caches.
- Presets are a public contract: only presets listed in `design-presets/manifest.yaml` are shipped; add new research presets without touching that list. Agents may not invent a preset id or palette override.
- Synthetic examples must not be presented as real observations.
- When a user-facing docs claim changes (counts, verdicts), update README.md, README.en.md and llms.txt together.

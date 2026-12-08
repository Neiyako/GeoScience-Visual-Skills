# AGENTS.md

Guidance for coding agents working in this repository. Humans: see [README.md](README.md) or [README.en.md](README.en.md); a machine-readable index is in [llms.txt](llms.txt).

## What this repo is

GSVI = Claude Code skills (`skills/`) + a Python package (`tools/gsvi/`) that renders scientific figures and runs QA. Figures are produced only by runnable scripts; design tokens live in `design-presets/` and `palettes/`.

## Commands

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,statistical,geographic,three-d]"
.venv/bin/python -m pytest -q          # 242 passed, 1 skipped
.venv/bin/python -m gsvi.cli env
bash tests/run_all.sh                   # full gate; pixel regression needs local fonts
```

## Rules

- Never report `NOT_RUN` as `PASS`. Verdicts are PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN.
- Scientific QA and Visual QA are separate outputs; do not merge them into one verdict.
- Do not add network access to examples or tests. Data is read from `data/real/` caches.
- Presets are a public contract: only presets listed in `design-presets/manifest.yaml` are shipped; add new research presets without touching that list.
- Synthetic examples must not be presented as real observations.
- When a user-facing docs claim changes (counts, verdicts), update README.md, README.en.md and llms.txt together.

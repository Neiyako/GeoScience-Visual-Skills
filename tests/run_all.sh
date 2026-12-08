#!/usr/bin/env bash
# Full local gate: unit tests, every example and template, QA sidecars, export
# sizes and perceptual regression against baselines/.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PY="$ROOT/.venv/bin/python"
[[ -x "$PY" ]] || PY="python3"

echo "== pytest =="
"$PY" -m pytest -q

echo "== examples =="
# examples/real reads a local data cache and is not part of the default gate.
while IFS= read -r -d '' script; do
  echo "-- $script"
  "$PY" "$script"
done < <(find examples -name '*.py' -not -path '*/output/*' \
  -not -path 'examples/real/*' -print0 | sort -z)

echo "== templates =="
while IFS= read -r -d '' script; do
  echo "-- $script"
  "$PY" "$script"
done < <(find templates -name 'start.py' -not -path '*/output/*' -print0 | sort -z)

echo "== QA sidecars =="
"$PY" - <<'PY'
import json
from pathlib import Path

roots = [Path("examples"), Path("templates")]
# examples/real needs a local data cache and is not part of the default gate.
skip = Path("examples") / "real"
# Quarantined STRICT failures are evidence, not delivered figures.
skip_parts = {".gsvi-rejected"}
reports = sorted(path for root in roots for path in root.rglob("*.qa.json")
                 if skip not in path.parents and not (skip_parts & set(path.parts)))
if not reports:
    raise SystemExit("no QA sidecars found")
bad = []
counts = {}
for path in reports:
    data = json.loads(path.read_text(encoding="utf-8"))
    verdict = data.get("verdict", "INSUFFICIENT_EVIDENCE")
    counts[verdict] = counts.get(verdict, 0) + 1
    if verdict in ("FAIL", "INSUFFICIENT_EVIDENCE", "NOT_RUN"):
        bad.append((str(path), verdict))
print("QA verdicts:", ", ".join(f"{k}={v}" for k, v in sorted(counts.items())))
if bad:
    for path, verdict in bad:
        print(f"FAILED {path}: {verdict}")
    raise SystemExit(1)
print(f"OK: {len(reports)} figures passed structural QA")

# Every Matplotlib export must match its declared canvas within 1 mm.
meta_paths = sorted(path for root in roots for path in root.rglob("*.meta.json")
                    if skip not in path.parents and not (skip_parts & set(path.parts)))
size_bad = []
size_checked = 0
for path in meta_paths:
    data = json.loads(path.read_text(encoding="utf-8"))
    figure = data.get("figure_mm") or {}
    files = data.get("files_mm") or {}
    if "width" not in figure or "height" not in figure or not files:
        continue
    for name, measured in files.items():
        if not name.lower().endswith((".png", ".pdf")):
            continue
        size_checked += 1
        if (abs(measured["width"] - figure["width"]) > 1.0
                or abs(measured["height"] - figure["height"]) > 1.0):
            size_bad.append((str(path), name, measured, figure))
if size_bad:
    for path, name, measured, figure in size_bad:
        print(f"SIZE MISMATCH {path} {name}: {measured} vs {figure}")
    raise SystemExit(1)
print(f"OK: {size_checked} exported files match their declared canvas")
PY

echo "== regression =="
if [[ -d baselines/examples ]]; then
  echo "-- examples vs baselines/examples"
  PYTHONPATH="$ROOT/tools" "$PY" -m gsvi.cli regression check \
    --baseline baselines/examples --current examples --exclude real
else
  echo "skip: baselines/examples not found"
fi
if [[ -d baselines/templates ]]; then
  echo "-- templates vs baselines/templates"
  PYTHONPATH="$ROOT/tools" "$PY" -m gsvi.cli regression check \
    --baseline baselines/templates --current templates
else
  echo "skip: baselines/templates not found"
fi

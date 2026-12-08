"""Rendering QA: structured checks and project-vocabulary verdicts."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

VERDICTS = ("PASS", "CONDITIONAL_PASS", "FAIL", "INSUFFICIENT_EVIDENCE", "NOT_RUN")
CATEGORIES = ("scientific", "visual", "output", "design")


@dataclass
class Check:
    id: str
    category: str
    status: str  # pass | warn | fail | not_run
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)
    required: bool = True

    def __post_init__(self) -> None:
        if self.status not in ("pass", "warn", "fail", "not_run"):
            raise ValueError(f"invalid check status: {self.status!r}")
        if self.category not in CATEGORIES:
            raise ValueError(f"invalid category: {self.category!r}")

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def check(
    id: str,
    category: str,
    ok: bool | None,
    message: str,
    *,
    warn: bool = False,
    evidence: dict[str, Any] | None = None,
    required: bool = True,
) -> Check:
    """Small helper: ok=True→pass, ok=False→fail (or warn), None→not_run."""
    if ok is None:
        status = "not_run"
    elif ok:
        status = "pass"
    else:
        status = "warn" if warn else "fail"
    return Check(id=id, category=category, status=status, message=message,
                 evidence=evidence or {}, required=required)


def aggregate(checks: Sequence[Check], context: dict[str, Any] | None = None) -> dict[str, Any]:
    """Aggregate checks into PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE."""
    checks = list(checks)
    counts = {
        "pass": sum(c.status == "pass" for c in checks),
        "warn": sum(c.status == "warn" for c in checks),
        "fail": sum(c.status == "fail" for c in checks),
        "not_run": sum(c.status == "not_run" for c in checks),
    }
    if not checks:
        verdict = "INSUFFICIENT_EVIDENCE"
    elif counts["fail"]:
        verdict = "FAIL"
    elif counts["not_run"] and any(c.required and c.status == "not_run" for c in checks):
        verdict = "INSUFFICIENT_EVIDENCE"
    elif counts["warn"]:
        verdict = "CONDITIONAL_PASS"
    else:
        verdict = "PASS"
    return {
        "verdict": verdict,
        "counts": counts,
        "context": context or {},
        "checks": [c.as_dict() for c in checks],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def merge(*reports: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any]:
    checks: list[Check] = []
    for report in reports:
        for row in report.get("checks", []):
            checks.append(Check(**row))
    merged_context: dict[str, Any] = {}
    for report in reports:
        merged_context.update(report.get("context", {}))
    if context:
        merged_context.update(context)
    return aggregate(checks, merged_context)


def filter_category(checks: Sequence[Check], *categories: str) -> list[Check]:
    """Return the checks whose category is in ``categories``."""
    allowed = set(categories)
    return [c for c in checks if c.category in allowed]


def aggregate_split(
    checks: Sequence[Check],
    context: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any] | None]:
    """Aggregate the same checks into scientific, visual and combined reports.

    Scientific QA and Visual QA are independent systems with independent
    verdicts. ``visual`` intentionally includes ``output`` checks (export
    dimensions, DPI, font embedding) because they describe the rendered
    artefact. ``combined`` keeps the historical single-report contract; its
    verdict is the worst of the input checks.
    """
    checks = list(checks)
    scientific = filter_category(checks, "scientific")
    visual = filter_category(checks, "visual", "output")
    design = filter_category(checks, "design")
    return {
        "combined": aggregate(checks, context),
        "scientific": aggregate(scientific, context) if scientific else None,
        "visual": aggregate(visual, context) if visual else None,
        "design": aggregate(design, context) if design else None,
        "scientific_checks": scientific,
        "visual_checks": visual,
        "design_checks": design,
    }


def write_report(report: dict[str, Any], path: str | Path) -> Path:
    import json

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + "\n",
                    encoding="utf-8")
    return path


def to_markdown(report: dict[str, Any], title: str = "Rendering QA") -> str:
    lines = [
        f"# {title}",
        "",
        f"**Verdict: {report['verdict']}**",
        "",
        f"- pass: {report['counts']['pass']}",
        f"- warn: {report['counts']['warn']}",
        f"- fail: {report['counts']['fail']}",
        f"- not run: {report['counts']['not_run']}",
        "",
        "| Check | Category | Status | Message |",
        "|---|---|---|---|",
    ]
    for row in report.get("checks", []):
        msg = str(row["message"]).replace("|", "\\|")
        lines.append(f"| `{row['id']}` | {row['category']} | **{row['status']}** | {msg} |")
    lines.append("")
    return "\n".join(lines)

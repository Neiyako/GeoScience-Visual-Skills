"""Enforcement vocabulary for the GSVI design system.

The levels are deliberately small: STRICT is the default for agent-generated
figures and permits no exceptions; STANDARD accepts only a written, attributed
exception; CUSTOM validates a user-supplied token set and still requires
internal consistency. A level is not a suggestion an agent may lower on its
own.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Iterable, Sequence


class EnforcementLevel(str, Enum):
    STRICT = "strict"
    STANDARD = "standard"
    CUSTOM = "custom"

    @classmethod
    def parse(cls, value: "str | EnforcementLevel | None") -> "EnforcementLevel":
        if value is None:
            return cls.STRICT
        if isinstance(value, cls):
            return value
        try:
            return cls(str(value).strip().lower())
        except ValueError as exc:
            allowed = ", ".join(level.value for level in cls)
            raise ValueError(f"unknown enforcement level {value!r}; allowed: {allowed}") from exc


@dataclass(frozen=True)
class DesignException:
    """A written, attributed deviation from one design check.

    ``check_id`` is an exact id (``design.font_actual_file``) or a prefix ending
    in ``*`` (``design.font.*``). ``reason`` and ``approved_by`` must be
    non-empty: an anonymous or unexplained exception is not an exception.
    """

    check_id: str
    reason: str
    approved_by: str
    scope: str = "figure"

    def __post_init__(self) -> None:
        if not str(self.check_id).strip():
            raise ValueError("DesignException.check_id must be non-empty")
        if not str(self.reason).strip():
            raise ValueError("DesignException.reason must be non-empty")
        if not str(self.approved_by).strip():
            raise ValueError("DesignException.approved_by must be non-empty")
        if self.scope not in ("figure", "batch"):
            raise ValueError("DesignException.scope must be 'figure' or 'batch'")

    def matches(self, check_id: str) -> bool:
        pattern = str(self.check_id).strip()
        if pattern.endswith("*"):
            prefix = pattern[:-1]
            if str(check_id).startswith(prefix):
                return True
            # Check ids use underscores after a dotted namespace
            # (design.font_actual_file), so `design.font.*` must match them too.
            return prefix.endswith(".") and str(check_id).startswith(prefix[:-1])
        return str(check_id) == pattern

    def as_dict(self) -> dict[str, str]:
        return {
            "check_id": self.check_id,
            "reason": self.reason,
            "approved_by": self.approved_by,
            "scope": self.scope,
        }


@dataclass(frozen=True)
class DesignPolicy:
    level: EnforcementLevel = EnforcementLevel.STRICT
    exceptions: tuple[DesignException, ...] = ()
    require_gradient: bool = False
    auto_correct: bool = True
    allow_font_fallback: bool = False
    fallback_reason: str = ""

    def __post_init__(self) -> None:
        level = EnforcementLevel.parse(self.level)
        object.__setattr__(self, "level", level)
        if level is EnforcementLevel.STRICT and self.exceptions:
            raise ValueError(
                "STRICT does not permit design exceptions; use STANDARD with a "
                "written reason or CUSTOM with user-supplied tokens"
            )
        if self.allow_font_fallback and not str(self.fallback_reason).strip():
            raise ValueError("font fallback requires a written fallback_reason")

    def exception_for(self, check_id: str) -> DesignException | None:
        for item in self.exceptions:
            if item.matches(check_id):
                return item
        return None

    def as_dict(self) -> dict[str, Any]:
        return {
            "level": self.level.value,
            "exceptions": [item.as_dict() for item in self.exceptions],
            "require_gradient": self.require_gradient,
            "auto_correct": self.auto_correct,
            "allow_font_fallback": self.allow_font_fallback,
            "fallback_reason": self.fallback_reason,
        }


class DesignError(RuntimeError):
    """Base class for design-system failures."""


class DesignConfigError(DesignError):
    """A preset, token set or policy is structurally invalid."""


class DesignFontError(DesignConfigError):
    """An approved or fixed font cannot be resolved."""


class AdapterUnavailable(DesignConfigError):
    """An optional rendering engine is not installed."""


class DeliveryRejected(DesignError):
    """A STRICT delivery gate moved a non-compliant output set aside."""

    def __init__(self, message: str, *, rejected_dir: str | None = None,
                 files: Sequence[str] = ()) -> None:
        super().__init__(message)
        self.rejected_dir = rejected_dir
        self.files = list(files)


class DesignComplianceError(DesignError):
    """The design auditor rejected an output at the current enforcement level."""

    def __init__(self, message: str, *, report: dict[str, Any] | None = None,
                 violations: Sequence[dict[str, Any]] = (),
                 level: EnforcementLevel | str | None = None) -> None:
        super().__init__(message)
        self.report = report or {}
        self.violations = list(violations)
        self.level = EnforcementLevel.parse(level).value if level is not None else None

    @property
    def check_ids(self) -> list[str]:
        return [str(item.get("id", "")) for item in self.violations]


@dataclass
class EnforcementResult:
    """Outcome of applying a policy to a design report."""

    level: EnforcementLevel
    verdict: str
    accepted: bool
    violations: list[dict[str, Any]] = field(default_factory=list)
    applied_exceptions: list[dict[str, str]] = field(default_factory=list)
    rejected: list[dict[str, Any]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "level": self.level.value,
            "verdict": self.verdict,
            "accepted": self.accepted,
            "violations": self.violations,
            "applied_exceptions": self.applied_exceptions,
            "rejected": self.rejected,
            "notes": self.notes,
        }

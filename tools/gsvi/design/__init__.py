"""Mandatory GSVI design system: constitution, tokens and enforcement.

Public entry points:

- :func:`gsvi.design.load_constitution` — the normative rule set.
- :func:`gsvi.design.load_tokens` — the single source of truth for renderers.
- :class:`gsvi.design.DesignSession` — the mandatory agent rendering workflow.
- :func:`gsvi.design.audit_artifact` — artifact-level compliance inspection.
"""
from __future__ import annotations

from .constitution import (
    CONSTITUTION_PATH,
    Constitution,
    ConstitutionError,
    load_constitution,
    validate_preset,
    verify_all_presets,
)
from .adapters import (
    ADAPTERS,
    AltairAdapter,
    MatplotlibAdapter,
    PlotlyAdapter,
    SVGAdapter,
    SeabornAdapter,
    ThreeJSAdapter,
    get_adapter,
)
from .auditor import (
    audit_artifact,
    audit_artifacts,
    audit_batch,
    audit_figure,
    design_report,
)
from .enforcement import (
    auto_correct_figure,
    enforce_design,
    quarantine_outputs,
    raise_for_result,
)
from .levels import (
    AdapterUnavailable,
    DeliveryRejected,
    DesignComplianceError,
    DesignConfigError,
    DesignError,
    DesignException,
    DesignFontError,
    DesignPolicy,
    EnforcementLevel,
    EnforcementResult,
)
from .tokens import (
    DesignTokens,
    FontTokens,
    ResolvedFont,
    contains_cjk,
    load_tokens,
    normalize_family,
    tokens_for,
)
from .workflow import DesignSession

__all__ = [
    "ADAPTERS",
    "CONSTITUTION_PATH",
    "AdapterUnavailable",
    "AltairAdapter",
    "Constitution",
    "ConstitutionError",
    "DeliveryRejected",
    "DesignComplianceError",
    "DesignConfigError",
    "DesignError",
    "DesignException",
    "DesignFontError",
    "DesignPolicy",
    "DesignSession",
    "DesignTokens",
    "EnforcementLevel",
    "EnforcementResult",
    "FontTokens",
    "MatplotlibAdapter",
    "PlotlyAdapter",
    "ResolvedFont",
    "SVGAdapter",
    "SeabornAdapter",
    "ThreeJSAdapter",
    "audit_artifact",
    "audit_artifacts",
    "audit_batch",
    "audit_figure",
    "auto_correct_figure",
    "contains_cjk",
    "design_report",
    "enforce_design",
    "get_adapter",
    "load_constitution",
    "load_tokens",
    "normalize_family",
    "quarantine_outputs",
    "raise_for_result",
    "tokens_for",
    "validate_preset",
    "verify_all_presets",
]

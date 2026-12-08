"""The mandatory agent-facing rendering workflow.

A :class:`DesignSession` makes the Constitution's seven steps executable:
it loads the Constitution and tokens, initializes an adapter and its rc
context, tags every figure with the token fingerprint, audits the live figure
before saving, auto-corrects safe deviations, audits every artifact after
saving and quarantines a failed STRICT delivery.

The legacy :func:`gsvi.render.save_figure` remains available for backward
compatibility, but agent-generated scientific figures are expected to go
through this session.
"""
from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from typing import Any, Mapping, Sequence

from ..presets import Preset
from ..qa.report import Check, aggregate, write_report
from ..render import save_figure
from .adapters import get_adapter
from .auditor import audit_artifacts, audit_batch, audit_figure, design_report
from .enforcement import auto_correct_figure, enforce_design, quarantine_outputs, raise_for_result
from .levels import (
    DeliveryRejected,
    DesignComplianceError,
    DesignException,
    DesignPolicy,
    EnforcementLevel,
    EnforcementResult,
)
from .tokens import DesignTokens, _fingerprint, load_tokens

__all__ = ["DesignSession"]


def _with_figure_size(tokens: DesignTokens, width_mm: float | None,
                      height_mm: float | None) -> DesignTokens:
    if width_mm is None and height_mm is None:
        return tokens
    raw = dict(tokens.preset.raw)
    figure = dict(raw.get("figure", {}))
    if width_mm is not None:
        figure["width_mm"] = float(width_mm)
    if height_mm is not None:
        figure["height_mm"] = float(height_mm)
    raw["figure"] = figure
    preset = Preset(
        id=tokens.preset.id,
        name=tokens.preset.name,
        description=tokens.preset.description,
        raw=raw,
        path=tokens.preset.path,
        extends=tokens.preset.extends,
    )
    fingerprint = _fingerprint(preset, tokens.constitution,
                               tokens.palette_overrides,
                               tokens.categorical_subset,
                               tokens.user_font_override)
    return replace(tokens, preset=preset, fingerprint=fingerprint)


class DesignSession:
    """One mandatory design-enforced rendering session.

    Parameters mirror the Constitution: ``level`` defaults to STRICT;
    ``exceptions`` are only legal at STANDARD/CUSTOM; ``palette_overrides`` and
    ``font_override`` require a written reason and an explicit user request.
    """

    def __init__(
        self,
        preset: Any = "nature",
        *,
        level: "str | EnforcementLevel" = EnforcementLevel.STRICT,
        exceptions: Sequence[DesignException] = (),
        require_gradient: bool = False,
        auto_correct: bool | None = None,
        adapter: str = "matplotlib",
        custom: bool = False,
        palette_overrides: Mapping[str, str] | None = None,
        categorical_subset: Sequence[int] | None = None,
        font_override: Mapping[str, Sequence[str]] | None = None,
        user_request: str = "",
        override_reason: str = "",
        allow_font_fallback: bool = False,
        fallback_reason: str = "",
        width_mm: float | None = None,
        height_mm: float | None = None,
    ) -> None:
        self.policy = DesignPolicy(
            level=EnforcementLevel.parse(level),
            exceptions=tuple(exceptions),
            require_gradient=require_gradient,
            **({} if auto_correct is None else {"auto_correct": auto_correct}),
            allow_font_fallback=allow_font_fallback,
            fallback_reason=fallback_reason,
        )
        self.tokens: DesignTokens = load_tokens(
            preset,
            level=self.policy.level,
            custom=custom,
            palette_overrides=palette_overrides,
            categorical_subset=categorical_subset,
            font_override=font_override,
            user_request=user_request,
            override_reason=override_reason,
            allow_font_fallback=allow_font_fallback,
            fallback_reason=fallback_reason,
        )
        self.tokens = _with_figure_size(self.tokens, width_mm, height_mm)
        self.adapter = get_adapter(adapter, self.tokens)
        self._stack = ExitStack()
        self._stack.enter_context(self.adapter.context())
        self._figures: list[Any] = []
        self.fixes: list[str] = []
        self.history: list[dict[str, Any]] = []

    # ------------------------------------------------------------ lifecycle
    def __enter__(self) -> "DesignSession":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        for fig in self._figures:
            try:
                fig._gsvi_rc_active = False
            except Exception:
                pass
        self._stack.close()

    def __repr__(self) -> str:
        return (f"DesignSession(preset={self.tokens.id!r}, "
                f"level={self.policy.level.value!r}, "
                f"adapter={self.adapter.name!r})")

    # ------------------------------------------------------------- figures
    def subplots(self, nrows: int = 1, ncols: int = 1, **kwargs: Any):
        fig, axes = self.adapter.subplots(nrows, ncols, **kwargs)
        self._track(fig)
        return fig, axes

    def figure(self, **kwargs: Any):
        fig = self.adapter.figure(**kwargs)
        self._track(fig)
        return fig

    def adopt(self, fig):
        """Tag an externally created figure after the adapter rc is active.

        The figure still has to pass the same audits; ``adopt`` does not excuse
        a figure that was drawn with another theme.
        """
        self.adapter.tag(fig)
        self._track(fig)
        return fig

    def _track(self, fig) -> None:
        self._figures.append(fig)

    def _assert_session_figure(self, fig) -> None:
        if not self.adapter.verify(fig):
            check = Check(
                "design.theme_initialized",
                "design",
                "fail",
                "figure was not created (or adopted) by this DesignSession",
                {"expected_fingerprint": self.tokens.fingerprint,
                 "actual_fingerprint": getattr(fig, "_gsvi_design", None),
                 "adapter": getattr(fig, "_gsvi_adapter", None)},
            )
            report = aggregate([check], {"level": self.policy.level.value})
            raise DesignComplianceError(
                "design.theme_initialized failed: the figure is not bound to "
                "this token set. Create it with session.subplots()/figure() or "
                "call session.adopt() after applying the adapter theme.",
                report=report,
                violations=[check.as_dict()],
                level=self.policy.level,
            )

    # ----------------------------------------------------------- inspection
    def audit(self, fig) -> dict[str, Any]:
        self._assert_session_figure(fig)
        checks = audit_figure(fig, self.tokens, policy=self.policy,
                              require_theme=True)
        return design_report(checks, {"preset": self.tokens.id,
                                      "fingerprint": self.tokens.fingerprint,
                                      "level": self.policy.level.value})

    def audit_paths(self, paths: Sequence[str | Path]) -> dict[str, Any]:
        checks = audit_artifacts(paths, self.tokens, policy=self.policy,
                                 live_font_audited=False)
        result = enforce_design(checks, self.policy)
        report = design_report(checks, {"preset": self.tokens.id,
                                        "level": self.policy.level.value})
        report["enforcement"] = result.as_dict()
        return report

    def audit_batch(self, items: Sequence[Mapping[str, Any] | str | Path]) -> dict[str, Any]:
        checks = audit_batch(items, policy=self.policy)
        result = enforce_design(checks, self.policy)
        report = design_report(checks, {"preset": self.tokens.id,
                                        "level": self.policy.level.value})
        report["enforcement"] = result.as_dict()
        return report

    # ---------------------------------------------------------------- save
    def save(
        self,
        fig,
        path: str | Path,
        *,
        formats: Sequence[str] = ("png", "pdf", "svg"),
        dpi: int | None = None,
        meta: Mapping[str, Any] | None = None,
        run_qa: bool = True,
    ) -> dict[str, Any]:
        """Audit, correct, save, audit the artifacts and deliver only on PASS."""
        self._assert_session_figure(fig)
        checks = audit_figure(fig, self.tokens, policy=self.policy,
                              require_theme=True)
        result = enforce_design(checks, self.policy)
        if not result.accepted and self.policy.auto_correct:
            fixes, unfixable = auto_correct_figure(fig, self.tokens, checks)
            self.fixes.extend(fixes)
            if fixes:
                checks = audit_figure(fig, self.tokens, policy=self.policy,
                                      require_theme=True)
                result = enforce_design(checks, self.policy)
                result.notes.append(f"{len(fixes)} safe auto-correction(s) applied")
                if unfixable:
                    result.notes.append(
                        "unfixable checks remain: " + ", ".join(unfixable))
        if not result.accepted:
            self.history.append({"stage": "live", "result": result.as_dict()})
            raise_for_result(result, checks, self.policy)

        context = {
            **self.tokens.as_sidecar(),
            "policy": self.policy.as_dict(),
            "fixes": list(self.fixes),
            "live_verdict": result.verdict,
            "live_checks": [item.as_dict() for item in checks],
        }

        def _audit_files(files: Sequence[Path]) -> list[Check]:
            return audit_artifacts(files, self.tokens, policy=self.policy,
                                   live_font_audited=True)

        stem = Path(path).with_suffix("")
        saved = save_figure(
            fig,
            path,
            preset=self.tokens.preset,
            formats=formats,
            dpi=dpi,
            run_qa=run_qa,
            meta=meta,
            design_checks=checks,
            design_auditor=_audit_files,
            design_context=context,
        )

        design_qa = saved.get("design_qa")
        if design_qa is None:
            artifact_checks = _audit_files([Path(f) for f in saved["files"]])
            design_qa = aggregate(checks + artifact_checks, {
                "preset": self.tokens.id,
                "fingerprint": self.tokens.fingerprint,
                "level": self.policy.level.value,
            })
            write_report(design_qa, stem.with_suffix(".design-qa.json"))
            saved["design_qa"] = design_qa
        design_checks = [Check(**row) for row in design_qa.get("checks", [])]
        artifact_result = enforce_design(design_checks, self.policy)
        if not artifact_result.accepted:
            rejected_dir = quarantine_outputs(stem, saved.get("files", []))
            raise DeliveryRejected(
                "artifact-level design compliance failed at "
                f"{self.policy.level.value}: "
                + ", ".join(row["id"] for row in artifact_result.rejected[:8]),
                rejected_dir=str(rejected_dir),
                files=[str(p) for p in rejected_dir.glob("*")],
            )
        saved["design_enforcement"] = artifact_result.as_dict()
        saved["design_fixes"] = list(self.fixes)
        design_qa["enforcement"] = artifact_result.as_dict()
        write_report(design_qa, stem.with_suffix(".design-qa.json"))
        sidecar_path = stem.with_suffix(".meta.json")
        if sidecar_path.exists():
            import json

            try:
                sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
                if not isinstance(sidecar.get("design"), dict):
                    sidecar["design"] = {
                        **context,
                        "verdict": design_qa.get("verdict", "NOT_RUN"),
                        "counts": design_qa.get("counts", {}),
                        "check_ids": [row["id"] for row in design_qa.get("checks", [])],
                    }
                sidecar["design"]["enforcement"] = artifact_result.as_dict()
                sidecar_path.write_text(
                    json.dumps(sidecar, indent=2, ensure_ascii=False,
                               default=str) + "\n",
                    encoding="utf-8")
            except Exception:
                pass
        self.history.append({"stage": "artifact",
                             "result": artifact_result.as_dict(),
                             "design_verdict": design_qa.get("verdict")})
        return saved

    # -------------------------------------------------------------- helpers
    def panel_labels(self, fig, axes=None, labels: Sequence[str] | None = None):
        from ..style import panel_labels

        target = list(fig.axes if axes is None else axes)
        return panel_labels(fig, target, preset=self.tokens.preset, labels=labels)

    def colorbar(self, fig, mappable, ax, label: str | None = None, **kwargs: Any):
        from ..style import add_colorbar

        return add_colorbar(fig, mappable, ax, preset=self.tokens.preset,
                            label=label, **kwargs)

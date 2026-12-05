"""Rendering QA package."""
from .figure import inspect_figure
from .image import inspect_image
from .pdf import inspect_pdf
from .report import Check, aggregate, check, merge, to_markdown, write_report

__all__ = [
    "Check",
    "aggregate",
    "check",
    "inspect_figure",
    "inspect_image",
    "inspect_pdf",
    "merge",
    "to_markdown",
    "write_report",
]

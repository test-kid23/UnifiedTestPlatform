"""Execution event dataclasses — emitted by the engine during test plan execution.

Separated from engine.py to break the circular dependency with step_runner.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal


@dataclass
class ExecutionEvent:
    """Base event for execution stream."""

    execution_id: int
    case_id: int = 0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))  # noqa: UP017


@dataclass
class CaseStarted(ExecutionEvent):
    """Emitted when a test case begins execution."""

    case_id: int = 0
    name: str = ""
    total_steps: int = 0


@dataclass
class StepStarted(ExecutionEvent):
    """Emitted when a step begins execution."""

    case_id: int = 0
    step_order: int = 0
    step_type: Literal["api", "ui"] = "api"
    description: str = ""
    request_preview: dict | None = None  # {method, url, headers, params?, json?, data?}


@dataclass
class StepCompleted(ExecutionEvent):
    """Emitted when a step completes (pass, fail, broken, or skipped)."""

    case_id: int = 0
    step_order: int = 0
    step_type: Literal["api", "ui"] = "api"
    status: Literal["passed", "failed", "broken", "skipped"] = "passed"
    duration_ms: float = 0.0
    message: str = ""
    screenshot_path: str | None = None
    # Rich detail fields for execution detail page (populated for API steps)
    request: dict | None = None       # {method, url, headers, params?, json?, data?}
    response: dict | None = None      # {status_code, headers, body, elapsed_ms}
    validations: list[dict] | None = None  # [{type, expected, actual, passed, message}]
    extractions: dict | None = None   # {var_name: extracted_value}


@dataclass
class CaseCompleted(ExecutionEvent):
    """Emitted when a test case finishes execution."""

    case_id: int = 0
    status: Literal["passed", "failed", "broken"] = "passed"
    duration_ms: float = 0.0
    summary: dict[str, int] = field(default_factory=dict)
    extracted_vars: dict[str, object] = field(default_factory=dict)

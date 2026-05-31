"""Shared utility for converting CaseDef to executable step dictionaries.

Extracted from case_service.py and plan_service.py to eliminate the
duplicated ~25-line flat-to-steps conversion.
"""

from __future__ import annotations

from app.executor.common.loader import CaseDef


def case_def_to_steps(case_def: CaseDef) -> list[dict[str, object]]:
    """Convert a parsed CaseDef to an executable list of step dicts.

    Handles two formats:
    - New: case_def.steps is not None → ensure each step has a 'type',
      defaulting to case_def.type for non-mixed cases
    - Legacy flat: case_def.request is not None → build a single api step
    - Empty: neither → return empty list

    Validators and extractors from the CaseDef are copied into the step
    for the legacy flat format.

    Step type auto-fill: 如果 case 级别 type 是 "ui" 或 "api" 且 step 未显式写明
    type，则自动补充为 case 级别的 type。这样录制器生成的 step 无需手动添加 type 字段。
    "mixed" 类型的 case 仍需每个 step 显式写 type。
    """
    if case_def.steps is not None:
        steps = list(case_def.steps)
        # auto-fill step type from case-level type when step omits it
        _default = case_def.type if case_def.type in ("ui", "api") else None
        if _default is not None:
            for step in steps:
                if isinstance(step, dict) and "type" not in step:
                    step["type"] = _default
        return steps

    if case_def.request is None:
        return []

    step: dict[str, object] = {
        "type": "api",
        "request": {
            "method": case_def.request.method,
            "url": case_def.request.url,
            "headers": dict(case_def.request.headers),
        },
    }
    if case_def.request.params:
        step["request"]["params"] = dict(case_def.request.params)
    if case_def.request.json:
        step["request"]["json"] = case_def.request.json
    if case_def.request.data:
        step["request"]["data"] = case_def.request.data
    if case_def.validators:
        step["validators"] = [v.rule for v in case_def.validators]
    if case_def.extract:
        step["extract"] = list(case_def.extract)

    return [step]

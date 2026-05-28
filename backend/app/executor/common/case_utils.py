"""Shared utility for converting CaseDef to executable step dictionaries.

Extracted from case_service.py and plan_service.py to eliminate the
duplicated ~25-line flat-to-steps conversion.
"""

from __future__ import annotations

from app.executor.common.loader import CaseDef


def case_def_to_steps(case_def: CaseDef) -> list[dict[str, object]]:
    """Convert a parsed CaseDef to an executable list of step dicts.

    Handles two formats:
    - New: case_def.steps is not None → return it directly
    - Legacy flat: case_def.request is not None → build a single api step
    - Empty: neither → return empty list

    Validators and extractors from the CaseDef are copied into the step
    for the legacy flat format.
    """
    if case_def.steps is not None:
        return list(case_def.steps)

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

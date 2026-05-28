from __future__ import annotations

from dataclasses import dataclass, field

import yaml  # type: ignore[import-untyped]


@dataclass
class RequestDef:
    method: str = ""
    url: str = ""
    headers: dict[str, str] = field(default_factory=dict)
    json: dict[str, object] | None = None
    params: dict[str, str] | None = None
    data: dict[str, object] | None = None


@dataclass
class ValidatorDef:
    rule: dict[str, object]

    @property
    def type(self) -> str:
        """Extract the validator type (the key of the rule dict)."""
        return str(next(iter(self.rule.keys())))

    @property
    def args(self) -> list[object]:
        """Extract the validator args (the value of the rule dict), always as a list."""
        v = next(iter(self.rule.values()))
        if isinstance(v, list):
            return v
        return [v]


@dataclass
class CaseDef:
    name: str
    type: str
    variables: dict[str, object] = field(default_factory=dict)
    request: RequestDef | None = None
    validators: list[ValidatorDef] = field(default_factory=list)
    extract: list[dict[str, object]] = field(default_factory=list)
    steps: list[dict[str, object]] | None = None
    tags: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.type not in ("api", "ui", "mixed"):
            raise ValueError(f"Invalid type: {self.type}")


def _sanitize_case(raw: dict) -> dict:
    """将解析后的 YAML 字典标准化——强制关键字段转为字符串。

    处理 YAML 自动类型转换的边界情况：
    - name: 123 → int 123, 应转为 "123"
    - step: 步骤-1 → 可能被解析为非字符串
    """
    if "name" in raw and not isinstance(raw["name"], str):
        raw["name"] = str(raw["name"])
    if "description" in raw and not isinstance(raw["description"], str):
        raw["description"] = str(raw["description"])
    for step in raw.get("steps") or []:
        if isinstance(step, dict):
            if "step" in step and not isinstance(step["step"], str):
                step["step"] = str(step["step"])
            if "description" in step and not isinstance(step["description"], str):
                step["description"] = str(step["description"])
    return raw


def load_case(yaml_text: str) -> CaseDef:
    """Parse a YAML test case into a CaseDef object."""
    try:
        raw = yaml.safe_load(yaml_text)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML: {e}") from e

    if raw is None:
        raise ValueError("Invalid YAML: empty content")

    raw = _sanitize_case(raw)

    name = raw.get("name")
    if not name:
        raise ValueError("Missing required field: name")

    case_type = raw.get("type", "")
    if not case_type or case_type not in ("api", "ui", "mixed"):
        raise ValueError(f"Invalid or missing type: {case_type!r}")

    request = None
    request_raw = raw.get("request")
    if request_raw and isinstance(request_raw, dict):
        request = RequestDef(
            method=(request_raw.get("method") or "").upper(),
            url=request_raw.get("url") or "",
            headers=request_raw.get("headers") or {},
            json=request_raw.get("json"),
            params=request_raw.get("params"),
            data=request_raw.get("data"),
        )

    validators: list[ValidatorDef] = [
        ValidatorDef(rule=v) for v in raw.get("validators") or [] if isinstance(v, dict)
    ]

    extract: list[dict[str, object]] = [
        dict(entry) for entry in raw.get("extract") or [] if isinstance(entry, dict)
    ]

    steps: list[dict[str, object]] | None = None
    steps_raw = raw.get("steps")
    if steps_raw is not None:
        steps = list(steps_raw) if isinstance(steps_raw, list) else None

    variables: dict[str, object] = dict(raw.get("variables") or {})

    tags: list[str] = []
    tags_raw = raw.get("tags")
    if tags_raw:
        tags = [str(t) for t in tags_raw]

    return CaseDef(
        name=name,
        type=case_type,
        variables=variables,
        request=request,
        validators=validators,
        extract=extract,
        steps=steps,
        tags=tags,
    )

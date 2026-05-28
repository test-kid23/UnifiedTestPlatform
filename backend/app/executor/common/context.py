from __future__ import annotations

import re
from dataclasses import dataclass, field

_VAR_PATTERN = re.compile(r"\$\{(\w+(?:\.\w+)*)\}")


@dataclass
class ExecutionContext:
    """变量作用域栈：env → plan → case → step (后层覆盖前层同名变量)"""

    env_vars: dict[str, str] = field(default_factory=dict)
    plan_vars: dict[str, object] = field(default_factory=dict)
    case_vars: dict[str, object] = field(default_factory=dict)
    step_vars: dict[str, object] = field(default_factory=dict)

    def _replacer(self, match: re.Match[str]) -> str:
        key = match.group(1)
        value = self._lookup(key)
        if value is None:
            return str(match.group(0))
        return str(value)

    def resolve(self, template: str) -> str:
        """替换字符串中的 ${var} 占位符。支持链式引用（最多5轮递归）。
        查找顺序：step → case → plan → env
        示例：${base_url} -> ${env.BASE_URL} -> https://api.example.com
        """
        result = template
        for _ in range(5):
            if not _VAR_PATTERN.search(result):
                break
            result = _VAR_PATTERN.sub(self._replacer, result)
        return result

    def resolve_all(self, obj: object) -> object:
        """递归解析字典/列表/字符串中所有的 ${var}"""
        if isinstance(obj, str):
            return self.resolve(obj)
        if isinstance(obj, dict):
            return {k: self.resolve_all(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.resolve_all(item) for item in obj]
        return obj

    def set_step(self, name: str, value: object) -> None:
        self.step_vars[name] = value

    def set_case(self, name: str, value: object) -> None:
        self.case_vars[name] = value

    def _lookup(self, key: str) -> object | None:
        if key.startswith("env."):
            return self.env_vars.get(key[4:])
        if key.startswith("data."):
            data_obj = self.case_vars.get("data")
            if isinstance(data_obj, dict):
                return data_obj.get(key[5:])
            return None
        for scope in (self.step_vars, self.case_vars, self.plan_vars, self.env_vars):
            if key in scope:
                return scope[key]
        return None

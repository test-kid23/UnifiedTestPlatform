from __future__ import annotations

from app.executor.common.context import ExecutionContext


class TestExecutionContext:
    def test_resolve_env_var(self) -> None:
        ctx = ExecutionContext(env_vars={"BASE_URL": "https://api.example.com"})
        result = ctx.resolve("${env.BASE_URL}/users")
        assert result == "https://api.example.com/users"

    def test_resolve_nested_data(self) -> None:
        ctx = ExecutionContext(case_vars={"data": {"keyword": "Shanghai"}})
        result = ctx.resolve("Search: ${data.keyword}")
        assert result == "Search: Shanghai"

    def test_resolve_step_priority(self) -> None:
        ctx = ExecutionContext(
            plan_vars={"host": "plan.example.com"},
            step_vars={"host": "step.example.com"},
        )
        result = ctx.resolve("Host: ${host}")
        assert result == "Host: step.example.com"

    def test_resolve_missing_var_keeps_placeholder(self) -> None:
        ctx = ExecutionContext()
        result = ctx.resolve("Start ${missing.var} End")
        assert result == "Start ${missing.var} End"

    def test_resolve_all_dict(self) -> None:
        ctx = ExecutionContext(env_vars={"BASE_URL": "https://api.example.com"})
        obj = {
            "url": "${env.BASE_URL}/users",
            "headers": {"Authorization": "Bearer ${env.BASE_URL}"},
            "tags": ["${env.BASE_URL}", "static"],
        }
        result = ctx.resolve_all(obj)
        assert result == {
            "url": "https://api.example.com/users",
            "headers": {"Authorization": "Bearer https://api.example.com"},
            "tags": ["https://api.example.com", "static"],
        }

    def test_set_and_lookup(self) -> None:
        ctx = ExecutionContext()
        ctx.set_step("token", "abc123")
        result = ctx.resolve("Bearer ${token}")
        assert result == "Bearer abc123"

from __future__ import annotations

import time
from collections.abc import AsyncIterator
from typing import Any

from app.executor.api.extractors import ResponseExtractor
from app.executor.api.request_builder import RequestBuilder
from app.executor.common.context import ExecutionContext
from app.executor.common.events import ExecutionEvent, StepCompleted, StepStarted
from app.executor.common.loader import RequestDef
from app.executor.ui.ui_executor import UiExecutor

# Response keys that can be referenced in validator arguments
_RESPONSE_REF_KEYS = frozenset({
    "status_code", "body", "headers", "elapsed_ms",
    "request_method", "request_url",
})


def _resolve_validator_arg(arg: object, response: dict[str, Any]) -> object:
    """Resolve a validator argument against response context.

    String arguments matching response keys (status_code, body, etc.)
    are replaced with their actual value from the response dict.
    """
    if isinstance(arg, str) and arg in _RESPONSE_REF_KEYS:
        return response[arg]
    return arg


def _format_exception_chain(exc: Exception) -> str:
    """Build a detailed error message including traceback and cause chain.

    Includes the full traceback and walks the __cause__ chain to surface
    root causes like SSL errors, connection refused, DNS failures, etc.
    Duplicate (type, message) pairs are skipped since httpx/httpcore often
    wrap the same error multiple times.
    """
    import traceback

    parts: list[str] = []

    # 添加完整 traceback
    tb_lines = traceback.format_exception(type(exc), exc, exc.__traceback__)
    parts.append("".join(tb_lines).strip())

    # 遍历 __cause__ 链
    seen: set[tuple[str, str]] = set()
    current: BaseException | None = exc
    while current is not None:
        cls_name = type(current).__name__
        msg = str(current)
        key = (cls_name, msg)
        if key not in seen:
            seen.add(key)
            if msg:
                parts.append(f"{cls_name}: {msg}")
            else:
                parts.append(cls_name)
        current = current.__cause__
    return "\n".join(parts) if parts else str(exc)


def _build_ui_error_message(
    error: str, debug_info: dict[str, str | None], action_name: str
) -> str:
    """Build an enhanced error message for a UI step failure.

    Includes the page URL (if available) for immediate context, helping
    developers understand which page was active when the error occurred.
    """
    parts: list[str] = [f"[{action_name}] {error}"]
    if debug_info.get("url"):
        parts.append(f"(URL: {debug_info['url']})")
    return " ".join(parts)


def _run_validators(
    response: dict[str, Any], rules: list[dict[str, object]]
) -> None:
    """Execute validator rules against an HTTP response.

    Each rule is a dict like {"eq": ["status_code", 200]}.
    String args matching response keys are resolved automatically.
    Raises AssertionError with all failure messages if any validator fails.
    """
    from app.executor.common.validators import run_validator

    failures: list[str] = []
    for rule_dict in rules:
        rule_type = str(next(iter(rule_dict.keys())))
        raw_args = rule_dict[rule_type]
        if not isinstance(raw_args, list):
            raw_args = [raw_args]

        # For jsonpath_eq, the first arg (data to query) is implicitly the response body
        if rule_type == "jsonpath_eq":
            resolved_args: list[object] = [response.get("body")]
            resolved_args.extend(
                _resolve_validator_arg(a, response) for a in raw_args
            )
        else:
            resolved_args = [
                _resolve_validator_arg(a, response) for a in raw_args
            ]

        result = run_validator(rule_type, *resolved_args)
        if not result.passed:
            failures.append(result.message)

    if failures:
        raise AssertionError("Validation failed: " + "; ".join(failures))


def _collect_validations(
    response: dict[str, Any], rules: list[dict[str, object]]
) -> list[dict]:
    """Collect individual validation results for detailed reporting.

    Returns a list of dicts with type, expected, actual, passed, message.
    Unlike _run_validators, this never raises — all results are collected.
    """
    from app.executor.common.validators import run_validator

    results: list[dict] = []
    for rule_dict in rules:
        rule_type = str(next(iter(rule_dict.keys())))
        raw_args = rule_dict[rule_type]
        if not isinstance(raw_args, list):
            raw_args = [raw_args]

        if rule_type == "jsonpath_eq":
            resolved_args: list[object] = [response.get("body")]
            resolved_args.extend(
                _resolve_validator_arg(a, response) for a in raw_args
            )
        else:
            resolved_args = [
                _resolve_validator_arg(a, response) for a in raw_args
            ]

        try:
            result = run_validator(rule_type, *resolved_args)
            results.append({
                "type": rule_type,
                "expected": raw_args[-1] if raw_args else None,
                "actual": _format_actual(rule_type, resolved_args),
                "passed": result.passed,
                "message": result.message,
            })
        except Exception as exc:
            results.append({
                "type": rule_type,
                "expected": raw_args[-1] if raw_args else None,
                "actual": None,
                "passed": False,
                "message": str(exc),
            })

    return results


def _format_actual(rule_type: str, resolved_args: list[object]) -> object:
    """Extract the 'actual' value from resolved validator args for display."""
    if rule_type == "jsonpath_eq":
        return resolved_args[0] if resolved_args else None
    if len(resolved_args) >= 1:
        return resolved_args[0]
    return None


class StepRunner:
    """Execute mixed scenario steps (api + ui) sequentially, sharing ExecutionContext.

    API steps use HttpExecutor; UI steps use UiExecutor backed by BrowserPool.
    Variables extracted from API responses are available to subsequent steps.
    """

    def __init__(
        self, http_executor: Any, browser_pool: Any
    ) -> None:
        self.http = http_executor
        self.browser = browser_pool
        self.context = ExecutionContext()
        self._ui_executor: UiExecutor | None = None

    async def finish_case(self) -> None:
        """Close any active UI executor's BrowserContext between cases."""
        if self._ui_executor is not None:
            await self._ui_executor.finish_case()
            self._ui_executor = None

    async def run_steps(self, steps: list[dict[str, Any]]) -> AsyncIterator[ExecutionEvent]:
        """Execute steps sequentially, yielding StepStarted/StepCompleted events.

        Raises ValueError for invalid step definitions (missing type/action/request).

        Uses a dispatch table rather than if/elif so new step types can be registered
        without modifying this method — consistent with action_registry and validators.
        """
        _dispatch = {
            "api": self._run_api_step,
            "ui": self._run_ui_step,
            "db": self._run_db_step,
        }

        for i, step in enumerate(steps):
            step_order = i + 1
            step_type = step.get("type", "")

            if not step_type:
                raise ValueError(
                    f"Step {step_order} missing required 'type' field. "
                    f"Available keys: {list(step.keys())}. "
                    f"Expected 'type' to be one of: {list(_dispatch.keys())}"
                )

            executor = _dispatch.get(step_type)
            if executor is None:
                raise ValueError(f"Unknown step type: {step_type!r}")

            async for event in executor(step, step_order, StepStarted, StepCompleted):
                yield event

    async def _run_api_step(
        self,
        step: dict[str, Any],
        step_order: int,
        step_started_cls: type,
        step_completed_cls: type,
    ) -> AsyncIterator[Any]:
        """Execute a single API step."""
        request_raw = step.get("request")
        if not request_raw:
            raise ValueError("API step missing required 'request' field")

        request_def = RequestDef(
            method=str(request_raw.get("method", "GET")).upper(),
            url=str(request_raw.get("url", "")),
            headers=dict(request_raw.get("headers", {})),
            json=request_raw.get("json"),
            params=request_raw.get("params"),
            data=request_raw.get("data"),
        )

        description = f"{request_def.method} {request_def.url}"

        # Build request detail with resolved variables BEFORE StepStarted
        # so the preview shows the real URL (not template placeholders)
        resolved_kwargs = RequestBuilder.build(request_def, self.context)
        request_detail: dict = {
            "method": str(resolved_kwargs.get("method", request_def.method)),
            "url": str(resolved_kwargs.get("url", request_def.url)),
            "headers": dict(resolved_kwargs.get("headers", request_def.headers)),
        }
        if resolved_kwargs.get("params"):
            request_detail["params"] = resolved_kwargs["params"]
        if resolved_kwargs.get("json"):
            request_detail["json"] = resolved_kwargs["json"]
        if resolved_kwargs.get("data"):
            request_detail["data"] = resolved_kwargs["data"]

        yield step_started_cls(
            execution_id=0,
            case_id=0,
            step_order=step_order,
            step_type="api",
            description=description,
            request_preview=request_detail,
        )

        response_detail = None
        validations_detail = None
        extractions_detail = None

        start = time.perf_counter()
        try:
            response = await self.http.execute(
                request_def, self.context, resolved_kwargs=resolved_kwargs
            )
            elapsed = (time.perf_counter() - start) * 1000.0

            # Build response detail
            response_detail = {
                "status_code": response["status_code"],
                "headers": response["headers"],
                "body": response["body"],
                "elapsed_ms": response["elapsed_ms"],
            }

            # Run extractors and set variables in context
            extract_rules = step.get("extract", [])
            extractions_detail: dict = {}
            if extract_rules:
                extracted = ResponseExtractor.extract(response, extract_rules)
                for name, value in extracted.items():
                    self.context.set_step(name, value)
                    extractions_detail[name] = value

            # Collect validation results (detailed, without raising)
            validator_rules = step.get("validators", [])
            validations_detail = (
                _collect_validations(response, validator_rules)
                if validator_rules
                else None
            )

            # Run validators for pass/fail decision
            if validator_rules:
                _run_validators(response, validator_rules)

            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="api",
                status="passed",
                duration_ms=elapsed,
                message=f"{response['status_code']} OK",
                request=request_detail,
                response=response_detail,
                validations=validations_detail,
                extractions=extractions_detail if extractions_detail else None,
            )
        except AssertionError as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="api",
                status="failed",
                duration_ms=elapsed,
                message=str(exc),
                request=request_detail,
                response=response_detail,
                validations=validations_detail,
                extractions=extractions_detail if extractions_detail else None,
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            error_msg = _format_exception_chain(exc)
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="api",
                status="broken",
                duration_ms=elapsed,
                message=error_msg,
                request=request_detail,
                response=response_detail,
            )

    async def _run_ui_step(
        self,
        step: dict[str, Any],
        step_order: int,
        step_started_cls: type,
        step_completed_cls: type,
    ) -> AsyncIterator[Any]:
        """Execute a single UI step.

        整个方法包裹在一个统一的 try/except 中，确保 start_case() 失败、
        action 缺失等异常都能生成 StepCompleted(broken) 事件并附带完整错误信息，
        而不是让异常穿透到 case_service.py 顶层，导致前端只看到 "broken" 而无详情。
        """
        import structlog

        logger = structlog.get_logger(__name__)

        action = step.get("action", "")
        description = str(action) if action else "(no action)"

        # 先尝试 yield StepStarted，如果这一步都失败也记录
        try:
            yield step_started_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="ui",
                description=description,
            )
        except Exception as exc:
            # StepStarted 本身失败（极罕见），无法继续，记录并放弃此步骤
            logger.error(
                "Failed to yield StepStarted for UI step",
                step_order=step_order,
                action=action,
                exc_info=True,
            )
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="ui",
                status="broken",
                duration_ms=0.0,
                message=f"[{action}] StepStarted failed: {_format_exception_chain(exc)}",
            )
            return

        start = time.perf_counter()
        try:
            # 校验 action 并初始化 UI 执行器（首次调用时创建浏览器上下文）
            if not action:
                raise ValueError("UI step missing required 'action' field")

            if self._ui_executor is None:
                if self.browser is None:
                    raise RuntimeError(
                        "UI step requires a browser pool, but none was configured. "
                        "Ensure the test case type includes 'ui' steps."
                    )
                self._ui_executor = UiExecutor(self.browser)
                await self._ui_executor.start_case()

            result = await self._ui_executor.execute_step(step, self.context)
            elapsed = (time.perf_counter() - start) * 1000.0
            msg = str(result.get("message", "OK"))
            raw_status = str(result.get("status", "passed"))

            valid_statuses = frozenset({"passed", "failed", "broken", "skipped"})
            status = raw_status if raw_status in valid_statuses else "passed"

            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="ui",
                status=status,
                duration_ms=elapsed,
                message=msg,
            )
        except AssertionError as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            debug_info = await self._capture_ui_debug_safe(action)
            msg = _build_ui_error_message(str(exc), debug_info, action)
            logger.warning(
                "UI step assertion failed",
                step_order=step_order,
                action=action,
                error=str(exc),
            )
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="ui",
                status="failed",
                duration_ms=elapsed,
                message=msg,
                screenshot_path=debug_info.get("screenshot_path"),
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            debug_info = await self._capture_ui_debug_safe(action)
            error_msg = _format_exception_chain(exc)
            msg = _build_ui_error_message(error_msg, debug_info, action)
            # 记录完整 traceback 到日志，方便后台排查
            logger.error(
                "UI step execution error",
                step_order=step_order,
                action=action,
                error=error_msg,
                exc_info=True,
            )
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="ui",
                status="broken",
                duration_ms=elapsed,
                message=msg,
                screenshot_path=debug_info.get("screenshot_path"),
            )

    async def _capture_ui_debug_safe(self, action: str = "") -> dict[str, str | None]:
        """安全获取 UI 调试信息，即使 _ui_executor 未初始化也不会报错。

        如果 _ui_executor 为 None（如 start_case 失败），返回包含 action 信息的兜底数据。
        """
        if self._ui_executor is None:
            return {
                "url": None,
                "screenshot_path": None,
                "error": f"UiExecutor not initialized for action '{action}'",
            }
        return await self._ui_executor.capture_debug_info()

    async def _run_db_step(
        self,
        step: dict[str, Any],
        step_order: int,
        step_started_cls: type,
        step_completed_cls: type,
    ) -> AsyncIterator[Any]:
        """Execute a database query step."""
        from app.executor.api.extractors import ResponseExtractor
        from app.executor.db.db_executor import DbExecutor, DbError, ForbiddenError

        connection_raw = str(step.get("connection", ""))
        query = str(step.get("query", ""))
        params = step.get("params", {}) or {}

        if not connection_raw:
            raise ValueError("DB step missing required 'connection' field")
        if not query:
            raise ValueError("DB step missing required 'query' field")

        connection = self.context.resolve(connection_raw)
        description = f"DB: {query[:80]}{'...' if len(query) > 80 else ''}"

        yield step_started_cls(
            execution_id=0,
            case_id=0,
            step_order=step_order,
            step_type="db",
            description=description,
            request_preview={"query": query, "params": params},
        )

        start = time.perf_counter()
        db_executor = None
        try:
            db_executor = DbExecutor(connection)
            resolved_params = {
                k: self.context.resolve(str(v)) if isinstance(v, str) else v
                for k, v in (params or {}).items()
            }
            result = await db_executor.execute(query, resolved_params)
            elapsed = (time.perf_counter() - start) * 1000.0

            self.context.set_step("RESULT", result)

            extract_rules = step.get("extract", [])
            extractions_detail: dict = {}
            if extract_rules:
                extracted = ResponseExtractor.extract_from(result, extract_rules)
                for name, value in extracted.items():
                    self.context.set_step(name, value)
                    extractions_detail[name] = value

            validator_rules = step.get("validators", [])
            validations_detail = (
                _collect_validations(result, validator_rules)
                if validator_rules
                else None
            )
            if validator_rules:
                _run_validators(result, validator_rules)

            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="db",
                status="passed",
                duration_ms=elapsed,
                message=f"{result['rowcount']} row(s) returned",
                request={"query": query, "params": params},
                response=result,
                validations=validations_detail,
                extractions=extractions_detail if extractions_detail else None,
            )
        except ForbiddenError as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="db",
                status="broken",
                duration_ms=elapsed,
                message=str(exc),
                request={"query": query, "params": params},
            )
        except (DbError, ValueError) as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="db",
                status="broken",
                duration_ms=elapsed,
                message=str(exc),
                request={"query": query, "params": params},
            )
        except Exception as exc:
            elapsed = (time.perf_counter() - start) * 1000.0
            yield step_completed_cls(
                execution_id=0,
                case_id=0,
                step_order=step_order,
                step_type="db",
                status="broken",
                duration_ms=elapsed,
                message=str(exc),
                request={"query": query, "params": params},
            )
        finally:
            if db_executor:
                await db_executor.close()

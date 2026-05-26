"""Backend error message i18n — Chinese and English translations."""

MESSAGES: dict[str, dict[str, str]] = {
    "zh-CN": {
        "not_found": "资源不存在",
        "test_case_not_found": "测试用例不存在",
        "test_plan_not_found": "测试计划不存在",
        "execution_not_found": "执行记录不存在",
        "project_not_found": "项目不存在",
        "user_not_found": "用户不存在",
        "version_not_found": "版本不存在",
        "conflict": "资源已存在",
        "user_exists": "用户名已存在",
        "email_exists": "邮箱已注册",
        "not_authenticated": "请先登录",
        "invalid_credentials": "用户名或密码错误",
        "token_expired": "登录已过期, 请重新登录",
        "forbidden": "无权限执行此操作",
        "internal_error": "服务器内部错误",
    },
    "en-US": {
        "not_found": "Resource not found",
        "test_case_not_found": "Test case not found",
        "test_plan_not_found": "Test plan not found",
        "execution_not_found": "Execution record not found",
        "project_not_found": "Project not found",
        "user_not_found": "User not found",
        "version_not_found": "Version not found",
        "conflict": "Resource already exists",
        "user_exists": "Username already exists",
        "email_exists": "Email already registered",
        "not_authenticated": "Authentication required",
        "invalid_credentials": "Invalid username or password",
        "token_expired": "Session expired, please login again",
        "forbidden": "Permission denied",
        "internal_error": "Internal server error",
    },
}


def get_message(key: str, locale: str = "zh-CN") -> str:
    """Get a translated message by key."""
    msgs = MESSAGES.get(locale, MESSAGES["zh-CN"])
    return msgs.get(key, key)


def detect_locale(accept_language: str | None) -> str:
    """Detect locale from Accept-Language header."""
    if not accept_language:
        return "zh-CN"
    if "zh" in accept_language:
        return "zh-CN"
    if "en" in accept_language:
        return "en-US"
    return "zh-CN"

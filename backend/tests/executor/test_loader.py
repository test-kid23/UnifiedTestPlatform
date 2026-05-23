from __future__ import annotations

import pytest

from app.executor.common.loader import CaseDef, RequestDef, ValidatorDef, load_case

API_YAML = """\
name: 获取用户列表
type: api
variables:
  base_url: ${env.TAOBAO_URL}
request:
  method: GET
  url: ${base_url}/api/users
  headers:
    Authorization: Bearer ${token}
extract:
  - name: first_user_id
    jsonpath: $.data[0].id
validators:
  - eq: [status_code, 200]
  - contains: [body, "users"]
"""

MIXED_YAML = """\
name: 混合编排测试
type: mixed
steps:
  - name: step1_api
    type: api
    request:
      method: POST
      url: /api/login
      json:
        username: admin
        password: "123456"
    validators:
      - eq: [status_code, 200]
  - name: step2_ui
    type: ui
    actions:
      - action: click
        selector: "#submit"
"""

INVALID_TYPE_YAML = """\
name: bad
type: grpc
request:
  method: GET
  url: /
"""

INVALID_YAML_TEXT = """\
name: bad
  type: api
"""


class TestLoadCase:
    def test_parse_api_case(self) -> None:
        case = load_case(API_YAML)
        assert isinstance(case, CaseDef)
        assert case.name == "获取用户列表"
        assert case.type == "api"
        assert case.variables == {"base_url": "${env.TAOBAO_URL}"}
        assert case.request is not None
        assert isinstance(case.request, RequestDef)
        assert case.request.method == "GET"
        assert case.request.url == "${base_url}/api/users"
        assert case.request.headers == {"Authorization": "Bearer ${token}"}
        assert case.extract == [{"name": "first_user_id", "jsonpath": "$.data[0].id"}]
        assert len(case.validators) == 2
        assert isinstance(case.validators[0], ValidatorDef)
        assert case.validators[0].rule == {"eq": ["status_code", 200]}
        assert case.validators[1].rule == {"contains": ["body", "users"]}

    def test_parse_mixed_case(self) -> None:
        case = load_case(MIXED_YAML)
        assert case.name == "混合编排测试"
        assert case.type == "mixed"
        assert case.steps is not None
        assert len(case.steps) == 2
        assert case.steps[0]["name"] == "step1_api"
        assert case.steps[0]["type"] == "api"
        assert case.steps[1]["name"] == "step2_ui"
        assert case.steps[1]["type"] == "ui"

    def test_missing_name_raises(self) -> None:
        with pytest.raises(ValueError, match="name"):
            load_case("type: api\nrequest:\n  method: GET\n  url: /")

    def test_invalid_type_raises(self) -> None:
        with pytest.raises(ValueError, match="type"):
            load_case(INVALID_TYPE_YAML)

    def test_invalid_yaml_raises(self) -> None:
        with pytest.raises(ValueError, match="YAML"):
            load_case(INVALID_YAML_TEXT)

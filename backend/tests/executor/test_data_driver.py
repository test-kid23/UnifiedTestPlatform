from __future__ import annotations

from app.executor.common.data_driver import (
    load_csv_data,
    load_yaml_data,
    parameterize,
)

CSV_TEXT = """\
keyword,city
Shanghai,上海
Beijing,北京
"""

YAML_LIST = """\
- keyword: Shanghai
  city: 上海
- keyword: Beijing
  city: 北京
"""


class TestDataDriver:
    def test_load_csv(self) -> None:
        rows = load_csv_data(CSV_TEXT)
        assert len(rows) == 2
        assert rows[0] == {"keyword": "Shanghai", "city": "上海"}
        assert rows[1] == {"keyword": "Beijing", "city": "北京"}

    def test_load_yaml(self) -> None:
        rows = load_yaml_data(YAML_LIST)
        assert len(rows) == 2
        assert rows[0] == {"keyword": "Shanghai", "city": "上海"}
        assert rows[1] == {"keyword": "Beijing", "city": "北京"}

    def test_parameterize(self) -> None:
        rows: list[dict[str, object]] = [
            {"keyword": "Shanghai", "city": "上海"},
            {"keyword": "Beijing", "city": "北京"},
        ]
        mapping = {"$data.keyword": "keyword"}
        results = list(parameterize("搜索测试", rows, mapping))

        assert len(results) == 2
        assert results[0]["iteration"] == 1
        assert results[0]["total"] == 2
        assert results[0]["case_name"] == "搜索测试-iteration-1"
        assert results[0]["case_vars"]["keyword"] == "Shanghai"  # type: ignore[index]
        assert results[0]["data_row"] == {"keyword": "Shanghai", "city": "上海"}

        assert results[1]["iteration"] == 2
        assert results[1]["total"] == 2
        assert results[1]["case_name"] == "搜索测试-iteration-2"
        assert results[1]["case_vars"]["keyword"] == "Beijing"  # type: ignore[index]
        assert results[1]["data_row"] == {"keyword": "Beijing", "city": "北京"}

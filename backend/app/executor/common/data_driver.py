from __future__ import annotations

import csv
import io
from collections.abc import Iterator

import yaml  # type: ignore[import-untyped]


def load_csv_data(content: str) -> list[dict[str, str]]:
    """Parse CSV content into a list of dicts using csv.DictReader."""
    reader = csv.DictReader(io.StringIO(content))
    return [dict(row) for row in reader]


def load_yaml_data(content: str) -> list[dict[str, object]]:
    """Parse YAML content into a list of dicts."""
    raw = yaml.safe_load(content)
    if raw is None:
        return []
    if isinstance(raw, list):
        return [dict(item) for item in raw]
    if isinstance(raw, dict):
        return [dict(raw)]
    return []


def load_data_file(content: str, file_type: str) -> list[dict[str, object]]:
    """Dispatch to the appropriate loader based on file_type."""
    file_type_lower = file_type.lower()
    if file_type_lower == "csv":
        return [{k: str(v) for k, v in row.items()} for row in load_csv_data(content)]
    if file_type_lower in ("yaml", "yml"):
        return load_yaml_data(content)
    raise ValueError(f"Unsupported data file type: {file_type}")


def parameterize(
    case_name: str,
    rows: list[dict[str, object]],
    param_mapping: dict[str, str],
) -> Iterator[dict[str, object]]:
    """Yield parameterized test cases with iteration metadata.

    param_mapping maps $data.<column> to a case_vars key.
    e.g. {"$data.keyword": "keyword"} maps data row's "keyword" to case_vars["keyword"].
    """
    total = len(rows)
    for idx, row in enumerate(rows, start=1):
        case_vars: dict[str, object] = {}
        for source_key, target_key in param_mapping.items():
            if source_key.startswith("$data."):
                column = source_key[len("$data."):]
                case_vars[target_key] = row.get(column)

        yield {
            "iteration": idx,
            "total": total,
            "case_name": f"{case_name}-iteration-{idx}",
            "case_vars": case_vars,
            "data_row": row,
        }

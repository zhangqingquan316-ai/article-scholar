from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator


def validate_report(report: dict, schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(report)

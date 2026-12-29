#!/usr/bin/env python3
"""Run one job of a `puzzle prove` spec on a throwaway runner and write a small result.

    run_one.py --spec jobs.json --index N --out result.json

Everything in the spec, and everything a tested package prints, is hostile input:

- Every field is checked against prover/schema.json before anything runs.
- Commands are argv lists built from the fixed templates below. No shell, no command from the spec.
- Nothing from the spec or from tested code is printed. GitHub Actions obeys log lines that start
  with `::`, so the log gets a job number and words from our own lists, nothing else.

Standard library only. See README.md for the threat model and the result format.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = json.loads((HERE / "schema.json").read_text(encoding="utf-8"))
MAX_SPEC_BYTES = 2_000_000


class Refused(Exception):
    """The input isn't acceptable. The message is ours and never quotes the input."""


# --- validation -------------------------------------------------------------------------------------

_TYPES = {"object": dict, "array": list, "string": str, "null": type(None)}
_NOTES = {"$schema", "$id", "$defs", "title", "description"}


def _is_type(value: object, name: str) -> bool:
    if name in ("integer", "number"):  # bool is an int in Python, not in JSON
        return isinstance(value, int if name == "integer" else (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[name])


def _same(a: object, b: object) -> bool:
    return type(a) is type(b) and a == b


def _matches(value: object, schema: dict, where: str) -> bool:
    try:
        check(value, schema, where)
    except Refused:
        return False
    return True


def check(value: object, schema: dict, where: str) -> None:
    """Validate against the part of JSON Schema that schema.json uses. An unknown keyword is refused, not skipped."""
    types = schema.get("type")
    if types and not any(_is_type(value, t) for t in ([types] if isinstance(types, str) else types)):
        raise Refused(f"{where}: wrong type")
    for word, rule in schema.items():
        if word in _NOTES or word in ("type", "then"):
            continue
        ok = True
        if word == "$ref":
            check(value, SCHEMA["$defs"][rule.removeprefix("#/$defs/")], where)
        elif word == "allOf":
            for part in rule:
                check(value, part, where)
        elif word == "if":
            if _matches(value, rule, where):
                check(value, schema["then"], where)
        elif word == "const":
            ok = _same(value, rule)
        elif word == "enum":
            ok = any(_same(value, r) for r in rule)
        elif word == "pattern":
            ok = not isinstance(value, str) or re.fullmatch(rule, value) is not None
        elif word in ("minLength", "maxLength"):
            ok = not isinstance(value, str) or (len(value) >= rule if word == "minLength" else len(value) <= rule)
        elif word in ("minItems", "maxItems"):
            ok = not isinstance(value, list) or (len(value) >= rule if word == "minItems" else len(value) <= rule)
        elif word in ("minimum", "maximum"):
            ok = not _is_type(value, "number") or (value >= rule if word == "minimum" else value <= rule)
        elif word == "items":
            for i, item in enumerate(value if isinstance(value, list) else []):
                check(item, rule, f"{where}[{i}]")
        elif word == "required":
            ok = not isinstance(value, dict) or set(rule) <= set(value)
        elif word == "additionalProperties":
            ok = not isinstance(value, dict) or set(value) <= set(schema["properties"])
        elif word == "properties":
            for name, sub in rule.items():
                if isinstance(value, dict) and name in value:
                    check(value[name], sub, f"{where}.{name}")
        else:
            raise Refused(f"schema.json uses {word}, which this validator doesn't know")
        if not ok:
            raise Refused(f"{where}: breaks the {word} rule")


def validate_spec(spec: object) -> None:
    if isinstance(spec, dict) and isinstance(spec.get("jobs"), list):  # name the job in the message
        for i, job in enumerate(spec["jobs"]):
            check(job, SCHEMA["$defs"]["job"], f"job {i}")
    check(spec, SCHEMA["$defs"]["spec"], "spec")
    seen = set()
    for i, job in enumerate(spec["jobs"]):
        if job["template"] == "swiftpm" and job["name"] != job["pick"]:
            raise Refused(f"job {i}: name must equal pick for swiftpm")
        if len(job["cases"]) == 2 and job["cases"][0]["expected"] == job["cases"][1]["expected"]:
            raise Refused(f"job {i}: the two cases expect the same value")
        if job["piece_id"] in seen:
            raise Refused(f"job {i}: piece_id is used twice")
        seen.add(job["piece_id"])

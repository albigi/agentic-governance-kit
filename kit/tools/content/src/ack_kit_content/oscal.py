"""Validate OSCAL documents against the vendored NIST OSCAL 1.1.3 JSON schemas."""

import json
from functools import cache
from pathlib import Path

import regex
from jsonschema import Draft7Validator, FormatChecker, validators
from jsonschema.exceptions import ValidationError

from ack_kit_content.paths import OSCAL_SCHEMAS

OSCAL_VERSION = "1.1.3"

SCHEMA_FILES = {
    "catalog": "oscal_catalog_schema.json",
    "profile": "oscal_profile_schema.json",
    "component-definition": "oscal_component_schema.json",
}


def _unicode_pattern(validator, pattern, instance, schema):
    # NIST patterns use \p{L} and \p{N}; the regex module understands them, re does not.
    if validator.is_type(instance, "string") and not regex.search(pattern, instance):
        yield ValidationError(f"{instance!r} does not match {pattern!r}")


OscalValidator = validators.extend(Draft7Validator, {"pattern": _unicode_pattern})


@cache
def schema(model: str) -> dict:
    return json.loads((OSCAL_SCHEMAS / SCHEMA_FILES[model]).read_text(encoding="utf-8"))


def model_of(document: dict) -> str:
    models = [key for key in document if key in SCHEMA_FILES]
    if len(models) != 1:
        raise ValueError(f"expected exactly one OSCAL root of {sorted(SCHEMA_FILES)}, got {models}")
    return models[0]


def errors(document: dict) -> list[str]:
    """Schema errors as 'path: message' strings; empty when the document is valid."""
    validator = OscalValidator(schema(model_of(document)), format_checker=FormatChecker())
    found = sorted(validator.iter_errors(document), key=lambda e: list(e.absolute_path))
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message[:300]}" for e in found]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def dump(document: dict) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def walk_controls(container: dict):
    """Yield every control in a catalog or group, depth first."""
    for group in container.get("groups", []):
        yield from walk_controls(group)
    for control in container.get("controls", []):
        yield control
        yield from walk_controls(control)

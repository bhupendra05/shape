"""Schema conversion utilities — dict / Pydantic → JSON Schema."""
from __future__ import annotations

from typing import Any, get_args, get_origin
import types

try:
    from pydantic import BaseModel
    _PYDANTIC = True
except ImportError:
    _PYDANTIC = False

_PRIMITIVES: dict[Any, dict] = {
    str:   {"type": "string"},
    int:   {"type": "integer"},
    float: {"type": "number"},
    bool:  {"type": "boolean"},
}


def _type_to_schema(t: Any) -> dict:
    """Convert a Python type annotation to a JSON Schema fragment."""
    if t in _PRIMITIVES:
        return _PRIMITIVES[t]

    origin = get_origin(t)
    args   = get_args(t)

    # list[X]
    if origin is list:
        item_schema = _type_to_schema(args[0]) if args else {}
        return {"type": "array", "items": item_schema}

    # Optional[X]  →  X | None
    if origin is types.UnionType or str(origin) in ("<class 'typing.Union'>", "typing.Union"):
        non_none = [a for a in args if a is not type(None)]
        if len(non_none) == 1:
            return _type_to_schema(non_none[0])

    # Nested Pydantic
    if _PYDANTIC and isinstance(t, type) and issubclass(t, BaseModel):
        return pydantic_to_json_schema(t)

    return {}  # unknown — let the LLM figure it out


def dict_to_json_schema(d: dict[str, Any]) -> dict:
    """
    Convert a plain-Python dict schema to JSON Schema.

    Supported value forms:
      - Python type:       str, int, float, bool
      - Generic alias:     list[str], list[int]
      - Nested dict:       {"city": str, "zip": str}
      - Raw JSON Schema:   {"type": "string", "enum": ["A", "B"]}
    """
    properties: dict[str, dict] = {}
    required: list[str] = []

    for key, val in d.items():
        if isinstance(val, type) or get_origin(val) is not None:
            properties[key] = _type_to_schema(val)
        elif isinstance(val, dict):
            # could be nested plain schema or already JSON Schema
            if any(k in val for k in ("type", "properties", "enum", "$ref")):
                properties[key] = val  # already JSON Schema
            else:
                properties[key] = dict_to_json_schema(val)  # recurse
        else:
            properties[key] = {}
        required.append(key)

    return {"type": "object", "properties": properties, "required": required}


def pydantic_to_json_schema(model: type) -> dict:
    """Return the JSON Schema for a Pydantic model (v2)."""
    schema = model.model_json_schema()
    # Strip $defs and title noise for cleanliness
    schema.pop("title", None)
    return schema


def to_json_schema(schema: Any) -> tuple[dict, bool]:
    """
    Normalise any schema input into (json_schema, is_pydantic).

    Returns (json_schema_dict, True) if the caller passed a Pydantic model
    class so the result can be coerced back.
    """
    if _PYDANTIC and isinstance(schema, type) and issubclass(schema, BaseModel):
        return pydantic_to_json_schema(schema), True

    if isinstance(schema, dict):
        return dict_to_json_schema(schema), False

    raise TypeError(
        f"schema must be a dict or a Pydantic BaseModel subclass, got {type(schema)}"
    )

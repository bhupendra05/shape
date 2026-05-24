"""Tests for schema conversion — no API key needed."""
import pytest
from shapellm.schema import dict_to_json_schema, to_json_schema


def test_primitive_types():
    schema = dict_to_json_schema({"name": str, "age": int, "score": float, "active": bool})
    assert schema["properties"]["name"] == {"type": "string"}
    assert schema["properties"]["age"]  == {"type": "integer"}
    assert schema["properties"]["score"] == {"type": "number"}
    assert schema["properties"]["active"] == {"type": "boolean"}
    assert set(schema["required"]) == {"name", "age", "score", "active"}


def test_list_of_strings():
    schema = dict_to_json_schema({"tags": list[str]})
    assert schema["properties"]["tags"] == {
        "type": "array", "items": {"type": "string"}
    }


def test_nested_dict():
    schema = dict_to_json_schema({
        "address": {"city": str, "zip": str}
    })
    inner = schema["properties"]["address"]
    assert inner["type"] == "object"
    assert inner["properties"]["city"] == {"type": "string"}


def test_passthrough_json_schema():
    """Raw JSON Schema fragments should pass through unchanged."""
    raw = {"type": "string", "enum": ["A", "B", "C"]}
    schema = dict_to_json_schema({"grade": raw})
    assert schema["properties"]["grade"] == raw


def test_pydantic_model():
    from pydantic import BaseModel

    class Person(BaseModel):
        name: str
        age: int

    json_schema, is_pydantic = to_json_schema(Person)
    assert is_pydantic is True
    assert json_schema["type"] == "object"
    assert "name" in json_schema["properties"]
    assert "age" in json_schema["properties"]


def test_plain_dict_not_pydantic():
    json_schema, is_pydantic = to_json_schema({"x": int})
    assert is_pydantic is False
    assert json_schema["properties"]["x"] == {"type": "integer"}


def test_invalid_schema_raises():
    with pytest.raises(TypeError):
        to_json_schema("not a schema")

"""Unit tests for provider adapters using mocks — no API key needed."""
import json
import pytest
from unittest.mock import MagicMock, patch


# ── Anthropic provider ──────────────────────────────────────────────────────

def _make_ant_response(data: dict):
    """Build a fake Anthropic messages.create response."""
    block = MagicMock()
    block.type = "tool_use"
    block.name = "extract_data"
    block.input = data
    resp = MagicMock()
    resp.content = [block]
    return resp


def test_anthropic_extract_basic():
    from shapellm.providers.anthropic import extract

    client = MagicMock()
    client.messages.create.return_value = _make_ant_response({"name": "Alice", "age": 30})

    schema = {"type": "object", "properties": {"name": {"type": "string"}, "age": {"type": "integer"}}, "required": ["name", "age"]}
    result = extract("Alice is 30", schema, client=client, model="claude-test")

    assert result == {"name": "Alice", "age": 30}
    client.messages.create.assert_called_once()


def test_anthropic_no_tool_use_raises():
    from shapellm.providers.anthropic import extract

    client = MagicMock()
    bad_block = MagicMock()
    bad_block.type = "text"
    client.messages.create.return_value = MagicMock(content=[bad_block])

    with pytest.raises(RuntimeError, match="tool_use"):
        extract("text", {"type": "object"}, client=client, model="claude-test")


# ── OpenAI provider ─────────────────────────────────────────────────────────

def _make_oai_response(data: dict):
    """Build a fake OpenAI chat.completions.create response."""
    fn_call = MagicMock()
    fn_call.name = "extract_data"
    fn_call.arguments = json.dumps(data)
    msg = MagicMock()
    msg.function_call = fn_call
    choice = MagicMock()
    choice.message = msg
    resp = MagicMock()
    resp.choices = [choice]
    return resp


def test_openai_extract_basic():
    from shapellm.providers.openai import extract

    client = MagicMock()
    client.chat.completions.create.return_value = _make_oai_response({"city": "Paris", "pop": 2161000})

    schema = {"type": "object", "properties": {"city": {"type": "string"}, "pop": {"type": "integer"}}}
    result = extract("Paris has 2.1M people", schema, client=client, model="gpt-test")

    assert result == {"city": "Paris", "pop": 2161000}

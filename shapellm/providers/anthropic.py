"""Anthropic provider — uses tool_use to force structured output."""
from __future__ import annotations

from typing import Any


_TOOL_NAME = "extract_data"


def extract(
    text: str,
    json_schema: dict,
    *,
    client: Any,
    model: str = "claude-opus-4-5",
    system: str | None = None,
) -> dict:
    """Call Claude with tool_use to guarantee structured extraction."""
    sys_prompt = system or (
        "You are a precise data extraction engine. "
        "Extract information from the user's text and call the tool with the result. "
        "If a field cannot be determined from the text, use null."
    )

    # Strip top-level "title" from schema if present (Claude handles it but cleaner without)
    schema = dict(json_schema)
    schema.pop("title", None)

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        system=sys_prompt,
        tools=[
            {
                "name": _TOOL_NAME,
                "description": "Store the extracted structured data",
                "input_schema": schema,
            }
        ],
        tool_choice={"type": "tool", "name": _TOOL_NAME},
        messages=[{"role": "user", "content": text}],
    )

    for block in response.content:
        if block.type == "tool_use" and block.name == _TOOL_NAME:
            return block.input  # type: ignore[return-value]

    raise RuntimeError("Model did not return a tool_use block — unexpected response.")

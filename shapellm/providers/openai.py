"""OpenAI provider — uses function calling to force structured output."""
from __future__ import annotations

import json
from typing import Any


_FUNC_NAME = "extract_data"


def extract(
    text: str,
    json_schema: dict,
    *,
    client: Any,
    model: str = "gpt-4o",
    system: str | None = None,
) -> dict:
    """Call OpenAI with function calling to guarantee structured extraction."""
    sys_prompt = system or (
        "You are a precise data extraction engine. "
        "Extract information from the user's text and call the function with the result. "
        "If a field cannot be determined from the text, use null."
    )

    schema = dict(json_schema)
    schema.pop("title", None)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": text},
        ],
        functions=[
            {
                "name": _FUNC_NAME,
                "description": "Store the extracted structured data",
                "parameters": schema,
            }
        ],
        function_call={"name": _FUNC_NAME},
    )

    call = response.choices[0].message.function_call
    if call and call.name == _FUNC_NAME:
        return json.loads(call.arguments)

    raise RuntimeError("Model did not return a function_call — unexpected response.")

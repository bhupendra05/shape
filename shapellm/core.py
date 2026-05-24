"""Core extract() function — the single public API surface."""
from __future__ import annotations

from typing import Any, TypeVar, overload

from .schema import to_json_schema

try:
    from pydantic import BaseModel
    _PYDANTIC = True
except ImportError:
    _PYDANTIC = False

T = TypeVar("T")

# Default models per provider
_DEFAULTS = {
    "anthropic": "claude-opus-4-5",
    "openai":    "gpt-4o",
}


def _detect_provider(client: Any) -> str:
    """Guess provider from client class name."""
    cls = type(client).__module__
    if "anthropic" in cls:
        return "anthropic"
    if "openai" in cls:
        return "openai"
    raise ValueError(
        f"Cannot detect provider from client type '{cls}'. "
        "Pass provider='anthropic' or provider='openai' explicitly."
    )


def extract(
    text: str,
    schema: Any,
    *,
    client: Any | None = None,
    provider: str | None = None,
    model: str | None = None,
    system: str | None = None,
) -> Any:
    """
    Extract structured data from *text* according to *schema*.

    Parameters
    ----------
    text:
        The raw text (or any string prompt) to extract from.
    schema:
        What to extract into. Accepts:
        - A plain dict:            ``{"name": str, "age": int}``
        - A Pydantic model class:  ``class Person(BaseModel): ...``
    client:
        An already-constructed provider client (``anthropic.Anthropic()`` or
        ``openai.OpenAI()``).  If omitted, a default ``Anthropic()`` client is
        created automatically (requires ANTHROPIC_API_KEY in env).
    provider:
        ``"anthropic"`` (default) or ``"openai"``.  Detected automatically from
        *client* type when not given.
    model:
        Override the default model for the chosen provider.
    system:
        Optional system-prompt override.

    Returns
    -------
    dict | BaseModel
        A dict when *schema* is a plain dict; a validated Pydantic model
        instance when *schema* is a Pydantic class.

    Examples
    --------
    >>> from shapellm import extract
    >>> extract("Alice is 30 and lives in Paris", {"name": str, "age": int, "city": str})
    {'name': 'Alice', 'age': 30, 'city': 'Paris'}

    >>> from pydantic import BaseModel
    >>> class Person(BaseModel):
    ...     name: str
    ...     age: int
    >>> extract("Bob is 25", Person)
    Person(name='Bob', age=25)
    """
    # Build JSON schema + remember if caller wants Pydantic back
    json_schema, is_pydantic = to_json_schema(schema)

    # Resolve client
    if client is None:
        import anthropic as _ant
        client = _ant.Anthropic()
        resolved_provider = "anthropic"
    else:
        resolved_provider = provider or _detect_provider(client)

    resolved_model = model or _DEFAULTS.get(resolved_provider, "")

    # Dispatch to provider
    if resolved_provider == "anthropic":
        from .providers.anthropic import extract as _ant_extract
        raw = _ant_extract(
            text, json_schema,
            client=client, model=resolved_model, system=system
        )
    elif resolved_provider == "openai":
        from .providers.openai import extract as _oai_extract
        raw = _oai_extract(
            text, json_schema,
            client=client, model=resolved_model, system=system
        )
    else:
        raise ValueError(f"Unknown provider: {resolved_provider!r}")

    # Coerce to Pydantic model if schema was a Pydantic class
    if is_pydantic and _PYDANTIC:
        return schema.model_validate(raw)

    return raw

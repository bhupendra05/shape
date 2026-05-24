"""CLI — shape extract "text" --into '{"name": "str", "age": "int"}'"""
from __future__ import annotations

import json
import sys

import click
from rich.console import Console
from rich.syntax import Syntax

from .core import extract as _extract

console = Console()

_TYPE_MAP = {"str": str, "int": int, "float": float, "bool": bool}


def _parse_schema(raw: str) -> dict:
    """Parse JSON-string schema like '{"name": "str", "age": "int"}' into Python types."""
    parsed = json.loads(raw)
    result = {}
    for k, v in parsed.items():
        if isinstance(v, str) and v in _TYPE_MAP:
            result[k] = _TYPE_MAP[v]
        else:
            result[k] = v  # already a value (list, nested dict, etc.)
    return result


@click.group()
def main():
    """shape-ai — Structured output from any LLM in one line."""


@main.command()
@click.argument("text")
@click.option(
    "--into", "-i", required=True,
    help='JSON schema as string. e.g. \'{"name": "str", "age": "int"}\'',
)
@click.option(
    "--model", "-m", default=None,
    help="Model override (default: claude-opus-4-5 for Anthropic).",
)
@click.option(
    "--provider", "-p", default="anthropic",
    type=click.Choice(["anthropic", "openai"]),
    help="LLM provider (default: anthropic).",
)
@click.option(
    "--output", "-o",
    type=click.Choice(["json", "pretty"]),
    default="pretty",
    help="Output format.",
)
def extract(text: str, into: str, model: str | None, provider: str, output: str):
    """Extract structured data from TEXT.

    \b
    Examples:
      shape extract "Alice is 30, lives in Paris" --into '{"name": "str", "age": "int", "city": "str"}'
      shape extract "Order #1234, $49.99, shipped" --into '{"order_id": "str", "amount": "float", "status": "str"}'
    """
    try:
        schema = _parse_schema(into)
    except json.JSONDecodeError as e:
        console.print(f"[red]Invalid schema JSON:[/red] {e}")
        sys.exit(1)

    try:
        if provider == "anthropic":
            import anthropic
            client = anthropic.Anthropic()
        else:
            import openai
            client = openai.OpenAI()

        result = _extract(text, schema, client=client, provider=provider, model=model)
    except Exception as e:
        console.print(f"[red]Extraction failed:[/red] {e}")
        sys.exit(1)

    if output == "json":
        click.echo(json.dumps(result, indent=2))
    else:
        console.print()
        console.print("[bold green]✓ Extracted[/bold green]")
        console.print()
        console.print(Syntax(json.dumps(result, indent=2), "json", theme="monokai"))
        console.print()


if __name__ == "__main__":
    main()

"""
shape-ai — Structured output from any LLM in one line.

    from shapellm import extract

    data = extract("John is 28 and lives in NYC", {"name": str, "age": int, "city": str})
    # → {"name": "John", "age": 28, "city": "NYC"}
"""
from .core import extract

__version__ = "0.1.0"
__all__ = ["extract"]

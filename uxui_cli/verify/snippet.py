"""How a Source adapter writes a `snippet` (Story 3.7, AD-12): one normalization for the CSS and HTML adapters."""
from __future__ import annotations


def snippet_text(text: str) -> str:
    """Whitespace runs (line breaks included) as one space, trimmed: the same fact gives the same `snippet` whatever
    its indentation or line endings."""
    return " ".join(text.split())

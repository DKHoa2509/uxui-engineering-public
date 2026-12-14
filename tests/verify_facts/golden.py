"""Golden facts of the Source adapters (Story 6.1, AD-10) for the fixed samples in `tests/fixtures/verify_facts/`.

`.venv/bin/python -m tests.verify_facts.golden` rewrites the golden files after a deliberate adapter or schema change;
review the diff: a changed fact changes what every Check sees.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from uxui_cli.verify import css_facts, facts_document, html_facts, jsx_facts

ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "tests" / "fixtures" / "verify_facts"
SAMPLE_FILES = ("sample.css", "sample.html", "sample.tsx")  # Story 6.3: the JSX/TSX adapter's sample
_ADAPTERS = {".css": css_facts, ".html": html_facts, ".tsx": jsx_facts}


def golden_path(sample: str) -> Path:
    return SAMPLES / f"{sample}.facts.json"


def facts_of(sample: str) -> dict[str, Any]:
    """Facts document of one sample, as its Source adapter emits it (path relative to the samples folder)."""
    text = (SAMPLES / sample).read_text(encoding="utf-8")
    return facts_document(_ADAPTERS[Path(sample).suffix](text, sample))


def dumps(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> None:
    for sample in SAMPLE_FILES:
        golden_path(sample).write_text(dumps(facts_of(sample)), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()

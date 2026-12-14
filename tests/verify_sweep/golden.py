"""Golden output of the `raw-literal-sweep` lexer (Story 6.9b) on the fixed sample set `tests/fixtures/verify_sweep/`.

`python -m tests.verify_sweep.golden` rewrites `tests/fixtures/verify_sweep/golden.json`; the test compares.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import structural_keys, sweep_file

SAMPLES = Path(__file__).resolve().parents[1] / "fixtures" / "verify_sweep"
GOLDEN = SAMPLES / "golden.json"
SAMPLE_SUFFIXES = (".tsx", ".ts", ".js", ".css", ".scss", ".html", ".vue")


def sweep_samples() -> dict[str, Any]:
    out: dict[str, Any] = {}
    structural = structural_keys(DEFAULT_STRUCTURAL_VALUES)
    for path in sorted(SAMPLES.iterdir()):
        if path.suffix not in SAMPLE_SUFFIXES:
            continue
        swept = sweep_file(path.read_text(encoding="utf-8"), path.name, None, structural, None)
        out[path.name] = {
            "facts": [{"line": f.line, "column": f.column, "literal": f.literal, "kind": f.literal_kind,
                       "matchRule": f.match_rule, "property": f.property,
                       "tokenRefs": list(f.token_refs) if f.token_refs is not None else None} for f in swept.facts],
            "unanalyzed": swept.unanalyzed, "recovered": swept.recovered}
    return out


if __name__ == "__main__":
    GOLDEN.write_text(json.dumps(sweep_samples(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

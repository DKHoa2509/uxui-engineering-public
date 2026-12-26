"""Run ten focused public behavior comparisons (not a release gate).

Usage (prepared dev interpreter): python -m tools.public_paired
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .cli_context import CONSUMERS, cli_contract, context_contract, help_contract
from .harness import EARLIER, LATER, prepare
from .verifier import verify_contract, wrapper_contract


def plans() -> dict:
    pairs = {
        "cli[commands]": ("PUBLIC_PAIRED_CLI_CONTRACT", cli_contract),
        "cli[help]": ("PUBLIC_PAIRED_CLI_CONTRACT", help_contract),
    }
    for name in CONSUMERS:
        for install in (False, True):
            case = f"{name}-{'after-init' if install else 'as-shipped'}"
            pairs[f"context[{case}]"] = (
                "PUBLIC_PAIRED_CONTEXT_CONTRACT", partial(context_contract, name=name, install=install)
            )
        pairs[f"verify[{name}]"] = (
            "PUBLIC_PAIRED_VERIFIER_CONTRACT", partial(verify_contract, name=name)
        )
        pairs[f"retired-wrapper[{name}]"] = (
            "RETIRED_WRAPPER_REFUSAL", partial(wrapper_contract, name=name)
        )
    if len(pairs) != 10:
        raise ValueError(f"expected 10 comparisons, got {len(pairs)}")
    return pairs


def run(only: str | None = None) -> dict:
    cases = plans()
    with TemporaryDirectory(prefix="uxui-pair-") as tmp:
        root = Path(tmp)
        sides = prepare(root)

        def one(item: tuple) -> dict:
            index, (case_id, (scope, action)) = item
            result = {"case": case_id, "scope": scope, "currentPublic": "NOT_RUN"}
            if only is not None and only not in case_id:
                return result
            work = root / f"case-{index}"
            work.mkdir()
            try:
                result["evidence"] = action((sides[0].in_case(work), sides[1].in_case(work)), work)
                result["currentPublic"] = "OBSERVED"
            except (AssertionError, RuntimeError, ValueError) as problem:
                result["currentPublic"] = "INCOMPLETE"
                result["error"] = str(problem)[:1800]
                print(f"{case_id}: {result['error']}", file=sys.stderr)
            return result

        with ThreadPoolExecutor(max_workers=4) as pool:
            observed = list(pool.map(one, enumerate(cases.items())))

    return {"kind": "PUBLIC_PAIRED_BEHAVIOR",
            "publicAnchors": [{"commit": p[0], "tree": p[1], "version": p[2]} for p in (EARLIER, LATER)],
            "cases": observed, "releaseEligibility": "NOT_EVALUATED"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Run only case IDs containing this string; other cases remain NOT_RUN")
    doc = run(parser.parse_args().only)
    print(json.dumps(doc, sort_keys=True, indent=2))
    return 1 if any(c["currentPublic"] == "INCOMPLETE" for c in doc["cases"]) else 0


if __name__ == "__main__":
    sys.exit(main())

"""Run ten focused public behavior comparisons (not a release or history gate).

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
from .harness import EARLIER, LATER, ROOT, prepare
from .verifier import verify_contract, wrapper_contract

CONTEXT = "tests/test_context_parity.py::test_story_4_1a_status_doctor_context_envelopes_match_pre_story_code"
CLI = "tests/test_cli_split_parity.py::test_cli_split_same_output_before_and_after"
VERIFY = "tests/test_verify_move_parity.py::test_story_3_1_"


def plans() -> dict:
    pairs = {
        f"{CLI}[commands]": ("PUBLIC_PAIRED_CLI_CONTRACT", cli_contract),
        f"{CLI}[help]": ("PUBLIC_PAIRED_CLI_CONTRACT", help_contract),
    }
    for name in CONSUMERS:
        for install in (False, True):
            case = f"{name}-{'after-init' if install else 'as-shipped'}"
            pairs[f"{CONTEXT}[{case}]"] = (
                "PUBLIC_PAIRED_CONTEXT_CONTRACT", partial(context_contract, name=name, install=install)
            )
        pairs[f"{VERIFY}uxui_verify_envelope_same_as_before_the_move[{name}]"] = (
            "PUBLIC_PAIRED_VERIFIER_CONTRACT", partial(verify_contract, name=name)
        )
        pairs[f"{VERIFY}tools_verify_consumer_same_exit_code_and_issues[{name}]"] = (
            "RETIRED_WRAPPER_REFUSAL", partial(wrapper_contract, name=name)
        )
    history_ids = (ROOT / "tests/history_parity_ids.txt").read_text(encoding="utf-8").splitlines()
    if len(pairs) != 10 or not set(pairs) <= set(history_ids):
        raise ValueError("Unexpected historical IDs: don't reclassify the original ledger")
    return pairs


def run(only: str | None = None) -> dict:
    cases = plans()
    with TemporaryDirectory(prefix="uxui-pair-") as tmp:
        root = Path(tmp)
        sides = prepare(root)

        def one(item: tuple) -> dict:
            index, (legacy_id, (scope, action)) = item
            result = {"historyNode": legacy_id, "scope": scope, "originalLegacy": "NOT_REPRODUCED",
                      "currentPublic": "NOT_RUN"}
            if only is not None and only not in legacy_id:
                return result
            work = root / f"case-{index}"
            work.mkdir()
            try:
                result["evidence"] = action((sides[0].in_case(work), sides[1].in_case(work)), work)
                result["currentPublic"] = "OBSERVED"
            except (AssertionError, RuntimeError, ValueError) as problem:
                result["currentPublic"] = "INCOMPLETE"
                result["error"] = str(problem)[:1800]
                print(f"{legacy_id}: {result['error']}", file=sys.stderr)
            return result

        with ThreadPoolExecutor(max_workers=4) as pool:
            observed = list(pool.map(one, enumerate(cases.items())))

    return {"kind": "PUBLIC_PAIRED_BEHAVIOR_NOT_LEGACY_PROOF",
            "publicAnchors": [{"commit": p[0], "tree": p[1], "version": p[2]} for p in (EARLIER, LATER)],
            "cases": observed, "legacyHistoryStatus": "NOT_REPRODUCED", "releaseEligibility": "NOT_EVALUATED"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Run only case IDs containing this string; other cases remain NOT_RUN")
    doc = run(parser.parse_args().only)
    print(json.dumps(doc, sort_keys=True, indent=2))
    return 1 if any(c["currentPublic"] == "INCOMPLETE" for c in doc["cases"]) else 0


if __name__ == "__main__":
    sys.exit(main())

"""SM-1 release gate (Story 1.1, AD-19): ledger vs PRD §7.2 plus test evidence of the release commit.

CLI:  python -m tests.ledger.gate --release R1 --evidence evidence.json
      python -m tests.ledger.gate --version 4.0.0a1 [--evidence evidence.json]   (PR mode)
      python -m tests.ledger.gate --pyproject pyproject.toml [--evidence ...]     (PR mode)
      --pr-outcomes <outcome_plugin JSON> fills evidence["pr"] from a pytest run.
Evidence JSON: {"pr": {nodeid: outcome}} (outcomes: see constants). Every test a closed entry lists must have passed;
a listed test with no outcome (deselected, not run) blocks like a failed one.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

from .constants import (
    ALL_SEVERE_FROM_RELEASE,
    GATE_SIZES,
    LEDGER_PATH,
    MINIMUM_RELEASE,
    OUTCOME_PASSED,
    RELEASE_ORDER,
    RELEASE_VERSIONS,
    SEVERE,
    TESTS_DIR,
    release_index,
)
from .ledger import collect_node_ids, entry_tests, load_and_validate, structure_errors
from .store import entries

_VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-?(alpha|beta|rc|a|b)\.?(\d+))?$")
# Pre-release stage rank; a final release (no stage) sorts after every pre-release.
_STAGE_RANK = {"a": 0, "alpha": 0, "b": 1, "beta": 1, "rc": 2}
_FINAL_RANK = 3


def parse_version(text: str) -> tuple[int, int, int, int, int]:
    """Order key for SemVer pre-releases (4.0.0-alpha.2) and PEP 440 spellings (4.0.0a2)."""
    m = _VERSION_RE.fullmatch(text.strip())
    if not m:
        raise ValueError(f"unsupported version string: {text!r}")
    stage = _STAGE_RANK[m.group(4)] if m.group(4) else _FINAL_RANK
    return int(m.group(1)), int(m.group(2)), int(m.group(3)), stage, int(m.group(5) or 0)


def pyproject_version(pyproject: Path) -> str:
    """`project.version`, or the string literal a dynamic `{attr = "pkg.mod.NAME"}` names (Story 1.5).

    The module is read with `ast`, never imported, as setuptools reads it statically.
    """
    cfg = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    if "version" in cfg["project"]:
        return cfg["project"]["version"]
    module, _, name = cfg["tool"]["setuptools"]["dynamic"]["version"]["attr"].rpartition(".")
    source = pyproject.parent.joinpath(*module.split(".")).with_suffix(".py")
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and [getattr(t, "id", None) for t in node.targets] == [name]:
            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                return node.value.value
    raise ValueError(f"{source}: no string literal assignment to {name}")


def releases_passed(version: str) -> list[str]:
    """Milestones whose PRD §7.1 version is at or below `version`."""
    current = parse_version(version)
    return [r for r in RELEASE_ORDER if parse_version(RELEASE_VERSIONS[r]) <= current]


def _evidence_errors(entry_id: str, entry: dict[str, Any], evidence: dict[str, Any]) -> list[str]:
    if not entry.get("tests"):
        return [f"{entry_id}: closed entry has no tests to give evidence"]
    pr = evidence.get("pr") or {}
    return [f"{entry_id}: test {node_id} has PR outcome {pr.get(node_id)!r}, expected 'passed'"
            for node_id in entry_tests(entry) if pr.get(node_id) != OUTCOME_PASSED]


def check_gate(ledger: dict[str, Any], release: str, evidence: dict[str, Any]) -> list[str]:
    """Errors blocking the SM-1 gate of `release` (R1..R4); empty list means the gate passes."""
    if release not in RELEASE_ORDER:
        return [f"unknown release {release!r}"]
    ents = entries(ledger)
    gate = release_index(release)
    errors = [f"{i}: minimum-set ID missing from ledger" for i in sorted(MINIMUM_RELEASE) if i not in ents]
    for entry_id, due_release in sorted(MINIMUM_RELEASE.items()):
        if entry_id in ents and ents[entry_id].get("release") != due_release:
            errors.append(f"{entry_id}: release {ents[entry_id].get('release')!r} differs from PRD §7.2 ({due_release})")
    due = [i for i, r in MINIMUM_RELEASE.items() if release_index(r) <= gate]
    if len(due) != GATE_SIZES[release]:
        errors.append(f"{release}: cumulative mandatory set has {len(due)} IDs, PRD expects {GATE_SIZES[release]}")
    if gate >= release_index(ALL_SEVERE_FROM_RELEASE):
        due += [i for i, e in ents.items() if i not in MINIMUM_RELEASE and e.get("severity") in SEVERE]
    for entry_id in sorted(set(due)):
        entry = ents.get(entry_id)
        if entry is None:
            continue
        if entry.get("status") != "closed":
            errors.append(f"{entry_id}: due at {release} but status is {entry.get('status')!r}")
            continue
        errors.extend(_evidence_errors(entry_id, entry, evidence))
    return _unique(errors)


def check_pr(ledger: dict[str, Any], version: str, evidence: dict[str, Any], collected: list[str], root: Path) -> list[str]:
    """PR mode: structure, evidence of every closed entry, and every milestone at or below `version`."""
    errors = structure_errors(ledger, collected, root)
    for entry_id, entry in sorted(entries(ledger).items()):
        if entry.get("status") == "closed":
            errors.extend(_evidence_errors(entry_id, entry, evidence))
    for release in releases_passed(version):
        errors.extend(check_gate(ledger, release, evidence))
    return _unique(errors)


def _unique(errors: list[str]) -> list[str]:
    return list(dict.fromkeys(errors))


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="python -m tests.ledger.gate", description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--release", choices=RELEASE_ORDER)
    mode.add_argument("--version", dest="version")
    mode.add_argument("--pyproject", type=Path)
    ap.add_argument("--evidence", type=Path, default=None)
    ap.add_argument("--pr-outcomes", type=Path, default=None, help="outcome_plugin output to use as evidence['pr']")
    ap.add_argument("--ledger", type=Path, default=LEDGER_PATH)
    ap.add_argument("--repo-root", type=Path, default=TESTS_DIR.parent)
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    evidence = json.loads(args.evidence.read_text(encoding="utf-8")) if args.evidence else {}
    if args.pr_outcomes:
        evidence["pr"] = json.loads(args.pr_outcomes.read_text(encoding="utf-8"))["outcomes"]
    ledger, errors = load_and_validate(args.ledger)
    if not errors:
        collected = collect_node_ids(args.repo_root)
        if args.release:
            errors = structure_errors(ledger, collected, args.repo_root) + check_gate(
                ledger, args.release, evidence)
            label = f"SM-1 gate {args.release} ({RELEASE_VERSIONS[args.release]})"
        else:
            version = args.version or pyproject_version(args.pyproject)
            errors = check_pr(ledger, version, evidence, collected, args.repo_root)
            label = f"PR mode at version {version} (milestones passed: {', '.join(releases_passed(version)) or 'none'})"
    else:
        label = "ledger validation"
    for err in _unique(errors):
        print(f"BLOCK: {err}", file=sys.stderr)
    print(f"{label}: {'BLOCKED' if errors else 'PASSED'} ({len(_unique(errors))} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

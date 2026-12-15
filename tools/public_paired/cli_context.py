"""Six public behavior comparisons corresponding to the older CLI/context test families."""
from __future__ import annotations

import json
from pathlib import Path

from .harness import ARC, Side, consumers, equal, fingerprint, normalize

CONSUMERS = ("enterprise", "marketing")
COMMAND_PATHS = """
import argparse, json
from uxui_cli.cli import build_parser
def paths(parser, prefix=()):
    out=[prefix]
    for act in parser._actions:
        if isinstance(act,argparse._SubParsersAction):
            for name, child in act.choices.items():
                out += paths(child, (*prefix,name))
    return out
print(json.dumps(paths(build_parser())))
"""


def _normalized_process(side: Side, project: Path, root: Path, p) -> tuple:
    return p.returncode, normalize(p.stdout, side, project, root), normalize(p.stderr, side, project, root)


def help_contract(sides: tuple[Side, Side], root: Path) -> dict:
    witnesses = [side.python("-c", COMMAND_PATHS) for side in sides]
    assert all(p.returncode == 0 and not p.stderr for p in witnesses)
    paths = json.loads(witnesses[0].stdout)
    assert paths == json.loads(witnesses[1].stdout) and len(paths) > 12
    for path in paths:
        outputs = [_normalized_process(s, root, root, s.cli(*path, "--help")) for s in sides]
        assert outputs[0][0] == outputs[1][0] == 0
        assert all(data[1].strip() and not data[2].strip() for data in outputs)
        equal(*outputs, f"help {path}")
    results = [_normalized_process(s, root, root, s.cli("rules", "--unsupported-prototype-opt")) for s in sides]
    assert all(p[0] == 2 and "unrecognized arguments" in p[2] for p in results)
    equal(*results, "unknown option usage")
    return {"equalHelpPaths": len(paths), "unknownOption": "exit-2"}


def cli_contract(sides: tuple[Side, Side], root: Path) -> dict:
    projects = consumers(sides, root, "marketing", install=False)
    before = [fingerprint(p) for p in projects]
    requests = [
        ("--version",), ("status", "--project", "{p}"), ("status", "--project", "{p}", "--json"),
        ("doctor", "--project", "{p}", "--json"), ("skills", "list", "--project", "{p}", "--json"),
    ]
    rejected = [("no-such-uxui-command",), ("verify", "--scope", "not-a-real-scope", "--json")]
    for args in requests + rejected:
        raw = [s.cli(*(a.replace("{p}", str(p)) for a in args)) for s, p in zip(sides, projects)]
        expected = 2 if args in rejected else 1 if args[0] == "doctor" else 0
        assert all(result.returncode == expected for result in raw), [
            (r.returncode, r.stdout[:250], r.stderr[:250]) for r in raw
        ]
        if args[:2] == ("skills", "list"):
            data = []
            for side, p, result in zip(sides, projects, raw):
                env = json.loads(result.stdout)
                skill, = (r for r in env["skills"] if r["name"] == "uxui-audit")
                contract = json.loads((side.code / "workflows/workflow-contracts.json").read_text(encoding="utf-8"))
                declared, = (r for r in contract["skills"] if r["name"] == "uxui-audit")
                assert skill["description"] == declared["description"]
                skill["description"] = "<INTENTIONAL_AUDIT_DISCOVERY_DESCRIPTION_CHANGE>"
                data.append((result.returncode, normalize(env, side, p, root), result.stderr))
            equal(*data, "skills list")
        elif args[0] in ("status", "doctor"):
            records = [json.loads(r.stdout) for r in raw]
            if args[0] == "doctor":
                assert all("UNINITIALIZED" in [f["code"] for f in record["findings"]] for record in records)
            equal(*[normalize(d, s, p, root) for s, p, d in zip(sides, projects, records)], str(args))
        else:
            equal(*[_normalized_process(s, p, root, r) for s, p, r in zip(sides, projects, raw)], str(args))
    assert before == [fingerprint(p) for p in projects]
    return {"successfulCommands": len(requests) - 1, "doctorUninitialized": "exit-1",
            "usageErrors": len(rejected), "readOnly": True}


def _context_delta(data: dict, expected_arcs: tuple[str, ...]) -> dict:
    summary = data["applicableRulesSummary"]
    rules = data["rules"]
    actual_arcs = tuple(r["id"] for r in rules if r["id"].startswith("ARC-"))
    assert actual_arcs == expected_arcs
    for r in rules:
        if r["id"] in ARC:
            assert (r["level"], r["method"], r["wcag"], r["platforms"]) == ("SHOULD", "manual", [], ["web"])
    assert summary["total"] == 127 + len(ARC)
    assert summary["matched"] == len(rules)
    for key, level in (("mustIds", "MUST"), ("shouldIds", "SHOULD"), ("mayIds", "MAY")):
        assert summary[key] == [r["id"] for r in rules if r["level"] == level]
    assert summary["total"] >= summary["matched"]
    return {
        **data, "rules": [r for r in rules if r["id"] not in ARC],
        "applicableRulesSummary": {
            **summary, "total": 127, "matched": len(rules) - len(expected_arcs),
            "shouldIds": [i for i in summary["shouldIds"] if i not in ARC],
        },
    }


def context_contract(sides: tuple[Side, Side], root: Path, name: str, install: bool) -> dict:
    projects = consumers(sides, root, name, install)
    snapshots = [fingerprint(p) for p in projects]
    commands = [
        ("status",), ("doctor",), ("context", "--full"), ("context", "--full", "--task", "accessibility form"),
        ("context", "--full", "--task", "audit"), ("rules", "--id", "A11Y-001"),
    ]
    for args in commands:
        outputs = [s.json(args[0], p, *args[1:]) for s, p in zip(sides, projects)]
        expected = 1 if args[0] == "doctor" else 0
        assert outputs[0][0] == outputs[1][0] == expected, (args, outputs)
        if args[0] == "doctor":
            for _, data in outputs:
                codes = {f["code"] for f in data["findings"]}
                assert ("UNINITIALIZED" in codes) == (not install) and "HOST_NOT_AVAILABLE" in codes, codes
        a, b = [normalize(data, s, p, root) for s, p, (_, data) in zip(sides, projects, outputs)]
        if args[0] == "context":
            b = _context_delta(b, () if args[-1] == "accessibility form" else ARC)
        elif args[0] == "rules":
            assert a["totalRules"] == 127 and b["totalRules"] == 132
            b = {**b, "totalRules": 127}
        equal(a, b, f"{name} {args}")
    assert snapshots == [fingerprint(p) for p in projects]
    if install:
        rc, older_on_new = sides[0].json("context", projects[1], "--full")
        assert rc == 4 and older_on_new["reasonCode"] == "UNTRUSTED_RUNTIME", older_on_new
        rc, newer_on_new = sides[1].json("context", projects[1], "--full")
        assert rc == 0 and newer_on_new["pinStatus"] == "PINNED_OK", newer_on_new
        assert snapshots == [fingerprint(p) for p in projects]
        # Identical corruption, with each CLI's genuinely installed manifest rather than a fake prior runtime.
        results = []
        for s, p in zip(sides, projects):
            path = p / "vendor/rulebook/core/components.md"
            path.write_bytes(path.read_bytes() + b"\nsynthetic pin mismatch\n")
            rc, env = s.json("context", p, "--full")
            assert rc == 4 and env.get("reasonCode") == "PIN_MISMATCH", (s.name, rc, env)
            results.append(normalize(env, s, p, root))
        equal(*results, "preserve tampered Runtime refusal")
    else:
        denied = [s.cli("rules", "--level", "NOT_A_LEVEL", "--project", str(p), "--json")
                  for s, p in zip(sides, projects)]
        assert all(p.returncode == 2 and "invalid choice" in p.stderr for p in denied)
        equal(*[_normalized_process(s, p, root, r) for s, p, r in zip(sides, projects, denied)],
              "same level usage refusal")
    return {"consumer": name, "installed": install, "exactCommands": len(commands),
            "targetedNegative": "tampered-pin" if install else "invalid-rule-level",
            "oldCliRejectsNewPinUntilCliUpgrade": True if install else None}

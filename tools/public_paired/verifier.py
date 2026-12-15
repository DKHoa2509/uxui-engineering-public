"""Paired verifier product contracts and exact refusal of the already-retired wrapper."""
from __future__ import annotations

from pathlib import Path

from .harness import Side, consumers, equal, fingerprint, normalize

NEGATIVE = b"\n.public-proof-regression { color: #0a0b0c; }\n"


def _verify_view(env: dict, side: Side, project: Path, root: Path) -> dict:
    # The count is deliberately *outside* the verdict: ARC adds five manual Rules, not any detector.
    assert env["rulesNotStaticallyChecked"] == {"before": 124, "after": 129}[side.name]
    return {**normalize(env, side, project, root), "rulesNotStaticallyChecked": 124}


def verify_contract(sides: tuple[Side, Side], root: Path, name: str) -> dict:
    projects = consumers(sides, root, name, install=True)
    clean, broken = [], []
    for side, project in zip(sides, projects):
        original = fingerprint(project)
        rc, env = side.json("verify", project, "--scope", "full")
        assert rc == 0 and env.get("status") == "PASS" and env.get("issues") == [], (side.name, rc, env)
        assert fingerprint(project) == original
        clean.append(_verify_view(env, side, project, root))
        css = project / "src/app.css"
        css.write_bytes(css.read_bytes() + NEGATIVE)
        fixture_snapshot = fingerprint(project)
        rc, env = side.json("verify", project, "--scope", "full")
        assert rc == 1 and env.get("status") == "FAIL", (side.name, rc, env)
        identified = [i for i in env["issues"]
                      if i.get("ruleId") == "FND-001" and i.get("file") == "src/app.css"
                      and i.get("value") == "#0a0b0c"]
        assert identified, (side.name, env["issues"])
        assert fingerprint(project) == fixture_snapshot
        broken.append(_verify_view(env, side, project, root))
    equal(*clean, f"{name} clean verifier envelope")
    equal(*broken, f"{name} failing verifier envelope")
    return {"consumer": name, "clean": "PASS", "intentionalRawColor": "FND-001/FAIL",
            "identicalIssueEvidence": True, "readOnly": True}


def wrapper_contract(sides: tuple[Side, Side], root: Path, name: str) -> dict:
    projects = consumers(sides, root, name, install=True)
    pair = []
    for side, project in zip(sides, projects):
        assert not (project / "vendor/rulebook/tools/verify.py").exists()
        snapshot = fingerprint(project)
        r = side.python("tools/verify.py", "--mode", "consumer", "--root", str(project))
        assert r.returncode == 2 and not r.stdout and "tools/verify.py --mode consumer was removed" in r.stderr
        assert "uxui verify --project <consumer root> --json" in r.stderr
        rc, data = side.json("verify", project, "--scope", "full")
        assert rc == 0 and data["status"] == "PASS" and data["issues"] == []
        assert snapshot == fingerprint(project)
        pair.append((r.returncode, normalize(r.stderr, side, project, root), _verify_view(data, side, project, root)))
    equal(*pair, f"{name} retired bypass refusal and viable supported CLI")
    return {"consumer": name, "retiredWrapper": "exit-2", "actualSupportedCli": "PASS",
            "doesNotReproduceHistoricalWrapper": True}

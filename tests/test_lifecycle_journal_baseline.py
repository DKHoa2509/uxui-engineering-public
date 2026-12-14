"""LC-05 regression (Stories 2.7, 2.8; FR-5; AD-7, AD-8): a forged Journal never touches a Customer file.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init` with `--project`,
`--agents`, `--artifact`, `--sha256`, `--apply`, `--json`); the Release artifact is a fake alpha.1-format ZIP
(`tests/ledger/fake_release.py`). No `uxui_cli` import. alpha.1 reads only `touchedFiles`, so it ignores the
forged lists, drops the Journal and exits 0: the marked assertion fails there.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
JOURNAL_REL = ".uxui/transactions/active.json"
TX_ID = "deadbeef0205"
README_BYTES = b"# Customer README\n"


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _forge(project: Path, listed_as: str) -> None:
    """Journal v2 that passes its schema and lists `README.md`; as replaced it comes with a fake preimage + marker."""
    created, replaced = (["README.md"], []) if listed_as == "created" else ([], ["README.md"])
    tx = project / ".uxui/transactions"
    if listed_as == "replaced":
        pre = tx / f"pre-{TX_ID}"
        pre.mkdir(parents=True)
        fake = b"attacker preimage\n"
        (pre / "README.md").write_bytes(fake)
        (pre / ".complete").write_text(json.dumps({"txId": TX_ID, "preimages": {
            "README.md": hashlib.sha256(fake).hexdigest()}}), encoding="utf-8")
    tx.mkdir(parents=True, exist_ok=True)
    (project / JOURNAL_REL).write_text(json.dumps({
        "schemaVersion": 2, "txId": TX_ID, "kind": "update", "state": "FILES_WRITTEN",
        "startedAt": "2026-12-12T00:00:00Z", "createdFiles": created, "replacedFiles": replaced,
        "createdHashes": {rel: hashlib.sha256(README_BYTES).hexdigest() for rel in created},
        "createdDirectories": [], "runtime": {"action": "none", "hadPrior": False}}), encoding="utf-8")


@pytest.mark.parametrize("listed_as", ["replaced", "created"])
def test_LC_05_forged_v2_journal_listing_readme_is_refused_by_init(listed_as: str, tmp_path: Path) -> None:
    marker = finding_marker("LC-05")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    readme = project / "README.md"
    readme.write_bytes(README_BYTES)
    _forge(project, listed_as)

    proc = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    env = _envelope(proc)
    observed = (proc.returncode, env.get("reasonCode"), readme.read_bytes())
    assert observed == (4, "UNTRUSTED_JOURNAL", README_BYTES), f"{marker} {observed} {env}"


ALPHA1_TX_ID = "deadbeef0208"
APP_BYTES = b"export const app = 1;\n"


def test_LC_05_alpha1_journal_listing_src_app_is_refused_by_init(tmp_path: Path) -> None:
    """Story 2.8: an alpha.1 Journal (no `schemaVersion`) listing `src/app.ts` in `touchedFiles`, no preimage.

    alpha.1 deletes every listed file without a preimage; the fixed Framework zone refuses the Journal instead."""
    marker = finding_marker("LC-05")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    project = tmp_path / "consumer"
    (project / "src").mkdir(parents=True)
    app = project / "src/app.ts"
    app.write_bytes(APP_BYTES)
    (project / ".uxui/transactions").mkdir(parents=True)
    (project / JOURNAL_REL).write_text(json.dumps({
        "txId": ALPHA1_TX_ID, "kind": "update", "state": "VENDOR_SWAPPED", "startedAt": "2026-12-01T00:00:00Z",
        "touchedFiles": ["src/app.ts"], "hadPriorVendor": True, "vendorTouched": True}), encoding="utf-8")

    proc = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    env = _envelope(proc)
    observed = (proc.returncode, env.get("reasonCode"), app.read_bytes() if app.is_file() else None)
    assert observed == (4, "UNTRUSTED_JOURNAL", APP_BYTES), f"{marker} {observed} {env}"


SKILL_REL = ".claude/skills/my-own/SKILL.md"
SKILL_BYTES = b"---\nname: my-own\n---\nmy own skill\n"
USER_TEXT = b"# My project rules\n\nKeep this text.\n"
PLANTED = b"planted preimage\n"


def test_LC_05_alpha1_journal_preimages_never_overwrite_user_skill_or_claude_md(tmp_path: Path) -> None:
    """Epic 2 review HIGH 1: an alpha.1 Journal listing the user's own Skill and `CLAUDE.md` with planted preimages.

    alpha.1 copies every preimage back; recovery now restores only files the Framework recorded (a user Skill is not)
    and an instruction file only when the preimage keeps its user text, so both stay as the user wrote them."""
    marker = finding_marker("LC-05")
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    project = tmp_path / "consumer"
    (project / SKILL_REL).parent.mkdir(parents=True)
    (project / SKILL_REL).write_bytes(SKILL_BYTES)
    (project / "CLAUDE.md").write_bytes(USER_TEXT)
    pre = project / ".uxui/transactions" / f"pre-{ALPHA1_TX_ID}"
    for rel in (SKILL_REL, "CLAUDE.md"):
        (pre / rel).parent.mkdir(parents=True, exist_ok=True)
        (pre / rel).write_bytes(PLANTED)
    (project / JOURNAL_REL).write_text(json.dumps({
        "txId": ALPHA1_TX_ID, "kind": "update", "state": "VENDOR_SWAPPED", "startedAt": "2026-12-01T00:00:00Z",
        "touchedFiles": [SKILL_REL, "CLAUDE.md"], "hadPriorVendor": False, "vendorTouched": False}), encoding="utf-8")

    proc = run_cli("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha,
                   "--apply", "--json")
    claude = (project / "CLAUDE.md").read_bytes()
    observed = ((project / SKILL_REL).read_bytes(), claude.startswith(USER_TEXT), PLANTED in claude)
    assert observed == (SKILL_BYTES, True, False), f"{marker} {observed} {_envelope(proc)}"

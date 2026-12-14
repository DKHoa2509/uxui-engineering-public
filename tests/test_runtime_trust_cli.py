"""Story 3.3 (FR-10; AD-4, AD-20, AD-21): verify trusts Runtime data only through the Trust catalog.

The CLI runs as a child through the Story 2.10b runner (`tests.ledger.cli.run_cli`); a Runtime is trusted only when
its digest is in the catalog (extended only with the test's own release ZIPs) or is the CLI's own payload.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from tests.frameworkdata.trust import own_payload_trust
from tests.runtime_trust.project import (
    APPROVED,
    FND_001,
    JOURNAL_REL,
    LOCK_REL,
    VENDOR_REL,
    add_raw_color,
    downgrade_fnd_001,
    edit_config,
    edit_lock,
    init_local,
    install_release,
    mcp_verify,
    regenerate_manifest_and_lock,
    sample_repo,
    verify,
)

BLOCKED_EXIT = 4
CONFIG_EXIT = 2


def _blocked(code: int, env: dict, reason: str) -> None:
    assert (code, env["status"], env["reasonCode"]) == (BLOCKED_EXIT, "BLOCKED", reason), env
    assert env["runtimeTrust"] is None and env["runtimeVersion"] is None, env


# --- AC 1: a lowered Rule with a regenerated manifest and Lock is not trusted -------------------------------


def test_story_3_3_ac1_downgraded_rule_with_regenerated_manifest_and_lock_is_untrusted_in_cli_and_mcp(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "pr")
    init_local(repo)
    assert verify(repo)[1]["runtimeTrust"] == own_payload_trust()
    downgrade_fnd_001(repo)
    regenerate_manifest_and_lock(repo)
    code, env = verify(repo)
    _blocked(code, env, "UNTRUSTED_RUNTIME")
    via_mcp = mcp_verify(repo)
    assert (via_mcp["status"], via_mcp["reasonCode"]) == ("BLOCKED", "UNTRUSTED_RUNTIME"), via_mcp


# --- AC 2: the three trust levels -----------------------------------------------------------------------------


def test_story_3_3_ac2_runtime_trust_is_catalog_local_dev_or_cli_bundled(tmp_path: Path, two_releases: dict) -> None:
    # r1: the fixture's rebuild of 4.0.0-alpha.1, whose digest no committed catalog lists (r2 is the committed tree
    # at 4.0.0-alpha.2 once R1 is prepared, so the CLI's own catalog lists it).
    fake = two_releases["r1"]
    catalog_repo, local_repo, bare_repo = (sample_repo(tmp_path, n) for n in ("catalog", "local", "bare"))
    install_release(catalog_repo, fake)
    init_local(local_repo)
    init_local(bare_repo)
    (bare_repo / LOCK_REL).unlink()  # config kept, no Lock: the CLI's own data
    # The CLI's own payload is `local-dev`, or `catalog` on a release commit (its digest is in the bundled catalog).
    seen = [
        ("catalog", verify(catalog_repo, trust_zips=(fake["consumerZip"],))),
        (own_payload_trust(), verify(local_repo)),
        ("cli-bundled", verify(bare_repo)),
    ]
    for level, (code, env) in seen:
        assert env["runtimeTrust"] == level, env
    assert seen[0][1][1]["runtimeVersion"] == fake["version"]
    # Without the release ZIP the CLI's own catalog does not hold the fake release: not trusted.
    _blocked(*verify(catalog_repo), "UNTRUSTED_RUNTIME")


# --- AC 4: no Lock --------------------------------------------------------------------------------------------


def test_story_3_3_ac4_no_lock_uses_cli_bundled_data_and_ignores_the_repo_runtime_and_pins(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "nolock")
    init_local(repo)
    (repo / LOCK_REL).unlink()
    downgrade_fnd_001(repo)  # the repo's own Runtime, never read without a Lock
    edit_config(repo, packageManifestSha256="0" * 64, packagePath=VENDOR_REL)
    add_raw_color(repo)
    code, env = verify(repo)
    assert env["runtimeTrust"] == "cli-bundled" and env["reasonCode"] != "PIN_MISMATCH", env
    assert env["status"] == "FAIL" and any(i.get("ruleId") == FND_001 for i in env["issues"]), env
    assert env["runtimeRoot"] != str((repo / VENDOR_REL).resolve())


def test_story_3_3_ac4_release_without_lock_checks_config_first_then_is_lock_missing(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "release")
    init_local(repo)
    (repo / LOCK_REL).unlink()
    code, env = verify(repo, "--release")
    assert (code, env["status"], env["reasonCode"]) == (CONFIG_EXIT, "ERROR", "CONFIG_INVALID"), env
    assert "Unapproved config" in env["error"] and env["runtimeTrust"] is None
    edit_config(repo, **APPROVED)
    _blocked(*verify(repo, "--release"), "LOCK_MISSING")
    assert verify(repo)[1]["runtimeTrust"] == "cli-bundled"


# --- AC 5: overridden trust, extra files, digest != Pin, open Journal -----------------------------------------


def test_story_3_3_ac5_lock_written_with_allow_untrusted_runtime_is_untrusted(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "allowed")
    init_local(repo)
    edit_lock(repo, runtimeTrust="untrusted-allowed")
    _blocked(*verify(repo), "UNTRUSTED_RUNTIME")


def test_story_3_3_ac5_file_outside_the_manifest_or_bytecode_is_pin_mismatch(tmp_path: Path) -> None:
    for rel in ("extra.md", "__pycache__/x.pyc"):
        repo = sample_repo(tmp_path, rel.replace("/", "_"))
        init_local(repo)
        extra = repo / VENDOR_REL / rel
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_bytes(b"not in the manifest\n")
        _blocked(*verify(repo), "PIN_MISMATCH")


def test_story_3_3_ac5_runtime_digest_other_than_the_pin_is_pin_mismatch(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "digest")
    init_local(repo)
    edit_lock(repo, runtimeDigest="0" * 64)
    _blocked(*verify(repo), "PIN_MISMATCH")


def test_story_3_3_open_journal_is_incomplete_transaction(tmp_path: Path) -> None:
    repo = sample_repo(tmp_path, "journal")
    init_local(repo)
    journal = repo / JOURNAL_REL
    journal.parent.mkdir(parents=True, exist_ok=True)
    journal.write_text("{}\n", encoding="utf-8")
    _blocked(*verify(repo), "INCOMPLETE_TRANSACTION")
    via_mcp = mcp_verify(repo)
    assert (via_mcp["status"], via_mcp["reasonCode"]) == ("BLOCKED", "INCOMPLETE_TRANSACTION"), via_mcp


# --- Audit TP-13: a PR that rewrites every trust input the repository holds still gets no trusted Runtime --------


def _tree(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*"))


def test_tp13_pr_rewriting_runtime_manifest_lock_and_config_pin_is_untrusted_and_leaves_no_file(tmp_path: Path) -> None:
    """The audit's scenario: `tokens.css` edited, `MANIFEST.json` re-hashed, Lock Pin and config pin rewritten to
    match. The trust root is the Trust catalog of the installed CLI (the Consumer CI template installs it from the
    SHA-256-checked wheel), so nothing in the repository makes the edited Runtime trusted, and the run writes nothing
    (alpha.1 left `vendor/rulebook/tools/__pycache__/` behind)."""
    repo = sample_repo(tmp_path, "tp13")
    init_local(repo)
    css = repo / VENDOR_REL / "tokens" / "tokens.css"
    css.write_text(css.read_text(encoding="utf-8") + "\n:root { --tp13: 0; }\n", encoding="utf-8", newline="\n")
    regenerate_manifest_and_lock(repo)
    manifest_sha = hashlib.sha256((repo / VENDOR_REL / "MANIFEST.json").read_bytes()).hexdigest()
    edit_config(repo, packageManifestSha256=manifest_sha, packagePath=VENDOR_REL)
    before = _tree(repo)
    _blocked(*verify(repo), "UNTRUSTED_RUNTIME")
    via_mcp = mcp_verify(repo)
    assert (via_mcp["status"], via_mcp["reasonCode"]) == ("BLOCKED", "UNTRUSTED_RUNTIME"), via_mcp
    assert _tree(repo) == before

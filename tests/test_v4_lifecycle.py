"""v4 lifecycle: reproducible build, init, coexistence, archive safety, full update/rollback/uninstall transitions (L-01..L-08, L-11..L-14, D-01)."""
from __future__ import annotations

import stat
import zipfile
from pathlib import Path
import pytest

from uxui_cli.constants import (
    EXIT_INVALID,
    EXIT_OK,
    FRAMEWORK_ROOT,
    ConflictError,
    load_json,
    sha256_file,
    write_json,
    write_text,
)
from uxui_cli.context import project_status
from uxui_cli.lifecycle import (
    init_project,
    rollback_project,
    uninstall_project,
    update_project,
    validate_and_extract_zip,
)
from uxui_cli.release_builder import build_release_bundle
from uxui_cli.verify import run_verify

from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs


def test_d01_reproducible_double_build(tmp_path: Path) -> None:
    a = build_release_bundle(FRAMEWORK_ROOT, tmp_path / "build-a", version="4.0.0-alpha.1", commit_sha="abcdef1")
    b = build_release_bundle(FRAMEWORK_ROOT, tmp_path / "build-b", version="4.0.0-alpha.1", commit_sha="abcdef1")
    assert a["consumerZipSha256"] == b["consumerZipSha256"]
    assert a["sourceZipSha256"] == b["sourceZipSha256"]
    assert (tmp_path / "build-a/SHA256SUMS.txt").read_bytes() == (tmp_path / "build-b/SHA256SUMS.txt").read_bytes()
    assert a["artifacts"]["uxui-engineering-4.0.0-alpha.1-consumer.zip"]["bytes"] < 1024 * 1024


def test_l01_l03_fresh_init_dry_run_and_idempotent(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    before_files = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())

    # L-03 dry-run: zero writes
    plan = init_project(
        repo,
        **stack_inputs(repo),
        hosts=["claude", "codex"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=False,
    )
    assert plan["applied"] is False
    after_dry = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if p.is_file())
    assert before_files == after_dry

    # L-01 apply
    res = init_project(
        repo,
        **stack_inputs(repo),
        hosts=["claude", "codex"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    assert res["applied"] is True
    assert (repo / "design.config.json").is_file()
    assert (repo / ".uxui/lock.json").is_file()
    assert (repo / ".claude/skills/uxui-audit/SKILL.md").is_file()
    assert (repo / ".agents/skills/uxui-audit/SKILL.md").is_file()
    assert not (repo / ".gemini/skills").exists()  # only requested adapters

    # L-03 idempotent re-init produces no diff
    lock_sha = sha256_file(repo / ".uxui/lock.json")
    cfg_sha = sha256_file(repo / "design.config.json")
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=None,  # Story 2.12: the config is the source of Hosts once it exists
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    assert sha256_file(repo / ".uxui/lock.json") == lock_sha
    assert sha256_file(repo / "design.config.json") == cfg_sha

    # Deterministic verify PASSES on initialized consumer
    r1_trusted = trusting(Path(two_releases["r1"]["consumerZip"]))  # Story 3.3: verify reads only trusted Runtimes
    ver, code = run_verify(repo, scope="full", release=False, trust_catalog=r1_trusted)
    assert code == EXIT_OK, ver
    assert ver["status"] == "PASS"

    # --scope changed --release rejected
    ver_bad, code_bad = run_verify(repo, scope="changed", release=True, trust_catalog=r1_trusted)
    assert code_bad == EXIT_INVALID
    assert ver_bad["reasonCode"] == "INVALID_SCOPE"
    assert ver_bad["status"] == "ERROR"  # Story 3.4a: alpha.1 printed FAIL


def test_l02_coexistence_bmad_superpowers_and_crlf(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    original_agents = b"# Existing BMAD / Superpowers Instructions\r\nKeep this untouched!\r\n"
    (repo / "AGENTS.md").write_bytes(original_agents)
    (repo / ".bmad-core").mkdir()
    write_text(repo / ".bmad-core/plan.md", "# Approved BMAD Plan\n")

    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["codex"],
        profile="landing-content",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    updated_bytes = (repo / "AGENTS.md").read_bytes()
    assert updated_bytes.startswith(original_agents)
    assert b"\r\n" in updated_bytes
    assert (repo / ".bmad-core/plan.md").read_text(encoding="utf-8") == "# Approved BMAD Plan\n"


def test_l04_l05_malicious_archives_rejected(tmp_path: Path, two_releases: dict) -> None:
    # L-04 bad digest
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(Path(two_releases["r1"]["consumerZip"]), tmp_path / "x1", expected_sha256="0" * 64)
    assert exc.value.reason_code == "ARTIFACT_DIGEST_MISMATCH"

    # L-05 traversal
    z_trav = tmp_path / "trav.zip"
    with zipfile.ZipFile(z_trav, "w") as zf:
        zf.writestr("../escape.txt", "boom")
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(z_trav, tmp_path / "x2", expected_sha256=sha256_file(z_trav))
    assert exc.value.reason_code == "ARCHIVE_PATH_TRAVERSAL"

    # L-05 symlink entry
    z_sym = tmp_path / "sym.zip"
    with zipfile.ZipFile(z_sym, "w") as zf:
        zi = zipfile.ZipInfo("pkg/link")
        zi.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(zi, "/etc/passwd")
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(z_sym, tmp_path / "x3", expected_sha256=sha256_file(z_sym))
    assert exc.value.reason_code == "ARCHIVE_SYMLINK"

    # L-05 casefold duplicate
    z_dup = tmp_path / "dup.zip"
    with zipfile.ZipFile(z_dup, "w") as zf:
        zf.writestr("pkg/README.md", "a")
        zf.writestr("pkg/readme.md", "b")
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(z_dup, tmp_path / "x4", expected_sha256=sha256_file(z_dup))
    assert exc.value.reason_code == "ARCHIVE_DUPLICATE_CASEFOLD"

    # L-05 zip bomb (high expansion ratio > 100x on >1MB)
    z_bomb = tmp_path / "bomb.zip"
    with zipfile.ZipFile(z_bomb, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("pkg/zero.bin", b"\x00" * (2 * 1024 * 1024))
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(z_bomb, tmp_path / "x5", expected_sha256=sha256_file(z_bomb))
    assert exc.value.reason_code == "ARCHIVE_ZIP_BOMB"


def test_l06_l07_l11_l12_l13_l14_full_lifecycle_transitions(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    app_sha = sha256_file(repo / "src/app.css")

    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["claude", "codex"],
        profile="saas-erp-crm",
        channel="preview",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    # Add customer local context + unknown config field
    write_text(repo / ".uxui/project-context.md", "# Custom Brand Notes\nDO NOT DELETE\n")
    cfg = load_json(repo / "design.config.json")
    cfg["customCustomerMeta"] = {"team": "platform-core"}
    write_json(repo / "design.config.json", cfg)

    # L-14: major upgrade refused without --allow-major
    with pytest.raises(ConflictError) as exc:
        update_project(
            repo,
            artifact_zip=Path(two_releases["r5"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r5"]["consumerZip"])),
            artifact_sha256=two_releases["r5"]["consumerZipSha256"],
            target_version="5.0.0",
            allow_major=False,
            apply=True,
        )
    assert exc.value.reason_code == "MAJOR_UPGRADE_REFUSED"

    # L-14: stable channel excludes prerelease (Story 2.12: the Channel is read from the config only)
    channel_before = cfg["agentIntegration"]["channel"]
    cfg["agentIntegration"]["channel"] = "stable"
    write_json(repo / "design.config.json", cfg)
    with pytest.raises(ConflictError) as exc:
        update_project(
            repo,
            artifact_zip=Path(two_releases["r2"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r2"]["consumerZip"])),
            artifact_sha256=two_releases["r2"]["consumerZipSha256"],
            target_version="4.0.0-alpha.2",
            apply=True,
        )
    assert exc.value.reason_code == "CHANNEL_EXCLUDED"
    cfg["agentIntegration"]["channel"] = channel_before
    write_json(repo / "design.config.json", cfg)

    # L-11: modified managed file blocks update
    managed_skill = repo / ".claude/skills/uxui-audit/SKILL.md"
    orig_skill_bytes = managed_skill.read_bytes()
    managed_skill.write_bytes(orig_skill_bytes + b"\n<!-- local edit -->\n")
    with pytest.raises(ConflictError) as exc:
        update_project(
            repo,
            artifact_zip=Path(two_releases["r2"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r2"]["consumerZip"])),
            artifact_sha256=two_releases["r2"]["consumerZipSha256"],
            target_version="4.0.0-alpha.2",
            apply=True,
        )
    assert exc.value.reason_code == "MODIFIED_MANAGED_FILE"
    managed_skill.write_bytes(orig_skill_bytes)  # restore

    # L-06 + L-07: real two-release update alpha.1 -> alpha.2
    upd = update_project(
        repo,
        artifact_zip=Path(two_releases["r2"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r2"]["consumerZip"])),
        artifact_sha256=two_releases["r2"]["consumerZipSha256"],
        target_version="4.0.0-alpha.2",
        apply=True,
    )
    assert upd["toVersion"] == "4.0.0-alpha.2"
    assert project_status(repo)["installedVersion"] == "4.0.0-alpha.2"
    assert project_status(repo)["pinMatch"] is True
    assert sha256_file(repo / "src/app.css") == app_sha
    assert load_json(repo / "design.config.json")["customCustomerMeta"] == {"team": "platform-core"}
    assert "DO NOT DELETE" in (repo / ".uxui/project-context.md").read_text(encoding="utf-8")

    # L-14: downgrade refused without --allow-downgrade
    with pytest.raises(ConflictError) as exc:
        update_project(
            repo,
            artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
            artifact_sha256=two_releases["r1"]["consumerZipSha256"],
            target_version="4.0.0-alpha.1",
            allow_downgrade=False,
            apply=True,
        )
    assert exc.value.reason_code == "DOWNGRADE_REFUSED"

    # L-12 (Story 2.12, AD-9): rollback never writes the config, so the customer's newer edits are kept
    cfg2 = load_json(repo / "design.config.json")
    cfg2["owner"] = "New Customer Owner"
    write_json(repo / "design.config.json", cfg2)
    cfg_bytes = (repo / "design.config.json").read_bytes()
    rb = rollback_project(repo, to_version="4.0.0-alpha.1", apply=True)
    assert rb["toVersion"] == "4.0.0-alpha.1"
    assert (repo / "design.config.json").read_bytes() == cfg_bytes
    assert load_json(repo / "design.config.json")["owner"] == "New Customer Owner"
    assert project_status(repo)["installedVersion"] == "4.0.0-alpha.1"
    assert project_status(repo)["pinMatch"] is True

    # L-13: uninstall preserves locally modified managed file + customer files
    managed_skill.write_bytes(orig_skill_bytes + b"\n# keep my edit\n")
    un = uninstall_project(repo, apply=True)
    assert ".claude/skills/uxui-audit/SKILL.md" in un["retainedModifiedFiles"]
    assert managed_skill.is_file()  # modified file retained!
    assert not (repo / ".claude/skills/uxui-build/SKILL.md").exists()  # unchanged managed removed!
    assert (repo / "design.config.json").is_file()
    assert (repo / ".uxui/project-context.md").is_file()
    assert not (repo / "vendor/rulebook").exists()

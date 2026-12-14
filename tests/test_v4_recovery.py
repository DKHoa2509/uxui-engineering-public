"""v4 crash recovery, locking, v3 migration and duplicate-skill detection (L-09, L-10, L-15, L-16, A-06)."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
import pytest

from uxui_cli.constants import EXIT_OK, FRAMEWORK_ROOT, ConflictError, load_json, write_text
from uxui_cli.context import project_doctor, project_status
from uxui_cli.lifecycle import (
    init_project,
    project_lock,
    recover_incomplete_transaction,
    uninstall_project,
    update_project,
)
from uxui_cli.verify import run_verify

from tests.conftest import _make_sample_web_repo
from tests.frameworkdata.trust import trusting
from tests.fixtures.init_inputs import stack_inputs


def test_l09_l10_crash_recovery_and_concurrent_lock(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["codex"],
        profile="saas-erp-crm",
        channel="preview",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )

    # L-09: crash injected at each commit stage recovers cleanly to alpha.1
    for stage in ("PREIMAGES_SAVED", "RUNTIME_SWAPPED", "FILES_WRITTEN"):
        with pytest.raises(RuntimeError, match="Injected crash"):
            update_project(
                repo,
                artifact_zip=Path(two_releases["r2"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r2"]["consumerZip"])),
                artifact_sha256=two_releases["r2"]["consumerZipSha256"],
                target_version="4.0.0-alpha.2",
                apply=True,
                inject_crash_stage=stage,
            )
        assert project_status(repo)["incompleteTransaction"] is True
        rec = recover_incomplete_transaction(repo)
        assert rec is not None
        st = project_status(repo)
        assert st["incompleteTransaction"] is False
        assert st["installedVersion"] == "4.0.0-alpha.1"
        assert st["pinMatch"] is True

    # L-10: concurrent lock conflict
    with project_lock(repo, timeout_sec=0.2):
        with pytest.raises(ConflictError) as exc:
            with project_lock(repo, timeout_sec=0.15):
                pass
        assert exc.value.reason_code == "CONCURRENT_LOCK"


def test_fresh_init_and_uninstall_crash_recovery(tmp_path: Path, two_releases: dict) -> None:
    """Fresh init crash removes partial vendor/rulebook; uninstall crash restores vendor/rulebook intact."""
    repo = _make_sample_web_repo(tmp_path)
    with pytest.raises(RuntimeError, match="Injected crash"):
        init_project(
            repo,
            **stack_inputs(repo),
            hosts=["codex"],
            profile="saas-erp-crm",
            artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
            artifact_sha256=two_releases["r1"]["consumerZipSha256"],
            apply=True,
            inject_crash_stage="RUNTIME_SWAPPED",
        )
    assert (repo / "vendor/rulebook").is_dir()
    rec = recover_incomplete_transaction(repo)
    assert rec is not None and "vendor/rulebook" in rec["removed"]
    assert not (repo / "vendor/rulebook").exists()

    # Now cleanly init, then crash mid-uninstall -> recovery must restore vendor/rulebook + lock
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["codex"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    with pytest.raises(RuntimeError, match="Injected crash"):
        uninstall_project(repo, apply=True, inject_crash_stage="FILES_WRITTEN")
    rec2 = recover_incomplete_transaction(repo)
    assert rec2 is not None and "vendor/rulebook" in rec2["restored"]
    st = project_status(repo)
    assert st["initialized"] is True and st["pinMatch"] is True


def test_l15_l16_v3_migration_unicode_and_no_ui(tmp_path: Path, two_releases: dict) -> None:
    # L-15 (Story 2.12, AD-9): a real v3 enterprise config (schemaVersion 1) is converted in memory only; its
    # bytes stay as they are and verify reads it as it is.
    ent = tmp_path / "dự-án-tiếng-việt"  # L-16 Unicode path!
    shutil.copytree(FRAMEWORK_ROOT / "consumers/enterprise", ent)
    old_bytes = (ent / "design.config.json").read_bytes()
    assert load_json(ent / "design.config.json")["schemaVersion"] == 1

    init_project(
        ent,
        **stack_inputs(ent),
        hosts=None,  # the config is the source of Hosts
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    assert (ent / "design.config.json").read_bytes() == old_bytes
    assert (ent / "vendor/rulebook/tokens/tokens.css").is_file()
    assert (ent / "vendor/rulebook/tokens/runtime.css").is_file()
    r1_trusted = trusting(Path(two_releases["r1"]["consumerZip"]))  # Story 3.3: verify reads only trusted Runtimes
    ver, code = run_verify(ent, scope="full", release=False, trust_catalog=r1_trusted)
    assert code == EXIT_OK, ver

    # L-16: backend-only no-ui repo
    backend = tmp_path / "backend-api"
    backend.mkdir()
    write_text(backend / "main.py", "print('hello')\n")
    init_project(
        backend,
        **stack_inputs(backend),
        hosts=["codex"],
        profile="no-ui",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    ver_b, code_b = run_verify(backend, scope="full", release=False, trust_catalog=r1_trusted)
    assert code_b == EXIT_OK
    assert ver_b["status"] == "N/A"


def test_a06_duplicate_skill_detection(tmp_path: Path, two_releases: dict) -> None:
    repo = _make_sample_web_repo(tmp_path)
    init_project(
        repo,
        **stack_inputs(repo),
        hosts=["claude"],
        profile="saas-erp-crm",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    # Story 8.11: the same Skill in the project and in the user's Claude Code Skill folder (temporary
    # CLAUDE_CONFIG_DIR, conftest); alpha.1's `.claude-plugin/skills` inside the project is no Host source any more.
    skill = sorted(p.parent for p in (repo / ".claude/skills").glob("*/SKILL.md"))[0]
    shutil.copytree(skill, Path(os.environ["CLAUDE_CONFIG_DIR"]) / "skills" / skill.name)

    doc = project_doctor(repo)
    assert doc["status"] == "ISSUES_FOUND"
    assert any(f["code"] == "DUPLICATE_SKILL_SOURCE" for f in doc["findings"])


def test_ac_no_ui_with_tsx_file_ui_is_config_invalid_naming_the_file(tmp_path: Path, two_releases: dict) -> None:
    # Story 5.4 (FR-53, AD-9): `platform: no-ui` with File UI (counted by `config`, `.tsx` included) is CONFIG_INVALID,
    # exit 2, and the Envelope names the File UI found; without File UI the run stays N/A, exit 0 (L-16 above).
    backend = tmp_path / "no-ui-with-tsx"
    backend.mkdir()
    write_text(backend / "main.py", "print('hello')\n")
    init_project(
        backend,
        **stack_inputs(backend),
        hosts=["codex"],
        profile="no-ui",
        artifact_zip=Path(two_releases["r1"]["consumerZip"]), trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])),
        artifact_sha256=two_releases["r1"]["consumerZipSha256"],
        apply=True,
    )
    write_text(backend / "src/page.tsx", "export const Page = () => null;\n")
    ver, code = run_verify(backend, scope="full", release=False,
                           trust_catalog=trusting(Path(two_releases["r1"]["consumerZip"])))
    assert (code, ver["status"], ver["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), ver
    assert ver["uiFilesFound"] == ["src/page.tsx"]

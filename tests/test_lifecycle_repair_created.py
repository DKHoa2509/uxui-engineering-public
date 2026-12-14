"""Epic 2 review MEDIUM 1 (FR-5; AD-7, AD-8; LC-05, LC-09): `repair --apply` of a damaged Journal removes the Framework
files the interrupted Transaction created, found from the Runtime it swapped in (never from the Journal), or reports
them; it never ends in silent success with such a file left. That Runtime proves ownership only when the Trust catalog
`repair` runs with lists it (security review of HIGH 1); else the file is kept and reported. Post-fix tests of LC-05.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import Release, build_release, init, ok
from uxui_cli.lifecycle import update_project

R1 = "4.0.0-alpha.1"
JOURNAL_REL = ".uxui/transactions/active.json"
USER_SKILL_REL = ".claude/skills/my-own/SKILL.md"
USER_SKILL = b"---\nname: my-own\n---\nmy own skill\n"


@pytest.fixture(scope="module")
def release(tmp_path_factory: pytest.TempPathFactory) -> Release:
    return build_release(tmp_path_factory.mktemp("repair-created-release"), R1, new_skill=False)


R2 = "4.0.0-alpha.2"
NEW_SKILL_REL = ".claude/skills/uxui-new/SKILL.md"


def _crashed_update(tmp_path: Path, release: Release, stage: str) -> tuple[Path, Release]:
    """The Journal is cut in half, so the created Skill is found from the Runtime the Transaction swapped in."""
    r2 = build_release(tmp_path / "r2", R2, new_skill=True)
    project = tmp_path / "consumer"
    project.mkdir()
    ok(init(project, release))
    (project / USER_SKILL_REL).parent.mkdir(parents=True)
    (project / USER_SKILL_REL).write_bytes(USER_SKILL)
    with pytest.raises(RuntimeError, match="Injected crash"):
        update_project(project, artifact_zip=r2.zip_path, trust_catalog=trusting(r2.zip_path), artifact_sha256=r2.sha256,
                       target_version=R2, apply=True, inject_crash_stage=stage)
    journal = project / JOURNAL_REL
    journal.write_bytes(journal.read_bytes()[: len(journal.read_bytes()) // 2])
    return project, r2


@pytest.mark.parametrize("stage", ["FILES_WRITTEN", "RUNTIME_SWAPPED"])
def test_LC_05_repair_removes_skill_created_by_interrupted_update(
        stage: str, tmp_path: Path, release: Release) -> None:
    project, r2 = _crashed_update(tmp_path, release, stage)

    env = ok(run_cli("repair", "--project", project, "--apply", "--json", trust_zips=(r2.zip_path,)))

    assert not (project / NEW_SKILL_REL).exists(), env
    assert (stage != "FILES_WRITTEN") or NEW_SKILL_REL in env["repair"]["removed"], env
    assert (project / USER_SKILL_REL).read_bytes() == USER_SKILL
    status = ok(run_cli("status", "--project", project, "--json"))
    assert (status["installedVersion"], status["pinMatch"], status["managedDrift"]) == (
        R1, True, {"modified": [], "missing": []}), status


def test_LC_05_repair_keeps_and_reports_skill_of_an_untrusted_runtime(tmp_path: Path, release: Release) -> None:
    """The same crash, `repair` run without the new Release in its Trust catalog: nothing proves the Skill is the
    Framework's, so it stays and is listed in `kept` (never removed on the word of `.uxui/transactions/`)."""
    project, _ = _crashed_update(tmp_path, release, "FILES_WRITTEN")

    env = ok(run_cli("repair", "--project", project, "--apply", "--json"))

    assert (project / NEW_SKILL_REL).exists(), env
    assert NEW_SKILL_REL in env["repair"]["kept"] and NEW_SKILL_REL not in env["repair"]["removed"], env
    assert (project / USER_SKILL_REL).read_bytes() == USER_SKILL

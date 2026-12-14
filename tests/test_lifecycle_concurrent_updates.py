"""Story 2.6a (FR-3, FR-5; AD-6): two `update --apply` racing never downgrade a committed version.

From alpha.1, `update --to alpha.3 --apply` and `update --to alpha.2 --apply` start together, 20 rounds,
the start order alternating. After each round the repo is consistent (`status`: Pin matches, no open
Journal), and alpha.3 committed means the repo ends at alpha.3; a blocked run exits 4 with
`CONCURRENT_LOCK`, `STALE_PLAN` or `DOWNGRADE_REFUSED`. CLI only (`tests.ledger.cli`).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli, start_cli
from tests.lifecycle_guards.consumer import Release, build_release, envelope, init, ok

R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
ROUNDS = 20
BLOCKED_CODES = {"CONCURRENT_LOCK", "STALE_PLAN", "DOWNGRADE_REFUSED"}


@pytest.fixture(scope="module")
def setup(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict[str, Release], Path]:
    base = tmp_path_factory.mktemp("concurrent-updates")
    releases = {v: build_release(base, v, new_skill=False) for v in (R1, R2, R3)}
    template = base / "template"
    template.mkdir()
    ok(init(template, releases[R1]))
    return releases, template


def _args(project: Path, rel: Release) -> list[str]:
    return ["update", "--project", str(project), "--to", rel.version, "--artifact", str(rel.zip_path),
            "--sha256", rel.sha256, "--apply", "--json"]


@pytest.mark.parametrize("round_no", range(ROUNDS))
def test_story_2_6a_parallel_updates_never_downgrade(
    round_no: int, tmp_path: Path, setup: tuple[dict[str, Release], Path]
) -> None:
    releases, template = setup
    project = tmp_path / "consumer"
    shutil.copytree(template, project, symlinks=True)
    order = (R3, R2) if round_no % 2 == 0 else (R2, R3)
    children = {v: start_cli(*_args(project, releases[v])) for v in order}
    results = {v: children[v].wait() for v in order}

    for v, r in results.items():
        if r.returncode != 0:
            env = envelope(r)
            assert (r.returncode, env.get("reasonCode") in BLOCKED_CODES) == (4, True), (v, env)
    final = json.loads((project / ".uxui/lock.json").read_text(encoding="utf-8"))["runtimeVersion"]
    assert final in {v for v, r in results.items() if r.returncode == 0} | {R1}
    if results[R3].returncode == 0:
        assert final == R3, f"alpha.3 committed but the repo ended at {final} without --allow-downgrade"
    status = run_cli("status", "--project", str(project), "--json")
    st = envelope(status)
    assert status.returncode == 0 and st.get("pinMatch") is True and not st.get("incompleteTransaction"), st
    assert not (project / ".uxui/transactions/active.json").exists()

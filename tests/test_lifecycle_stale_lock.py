"""Alpha.6 R2 finding (L-10, AD-6, LC-03): a plan made from a Lock another Transaction has replaced is stale.

The snapshot read the Lock twice: parsed for the plan, then its bytes for the fingerprint. When another `update` committed
between the two, the plan knew the old version and the fingerprint the new bytes, so nothing was stale under the project
lock: an update to alpha.2 then overwrote an installed alpha.3 without `--allow-downgrade` (seen in
`tests/test_lifecycle_concurrent_updates.py` under load). Here the interleaving is fixed, not left to timing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from tests.lifecycle_guards.consumer import Release, build_release, init, ok
from uxui_cli.frameworkdata import TrustCatalog
from uxui_cli.kernel import ConflictError
from uxui_cli.lifecycle import update_project

R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
LOCK_REL = ".uxui/lock.json"


def _update(project: Path, rel: Release) -> None:
    update_project(project, artifact_zip=rel.zip_path, artifact_sha256=rel.sha256, target_version=rel.version, apply=True,
                   trust_catalog=TrustCatalog(()), allow_untrusted_runtime=True)


def test_a6_r2_update_planned_on_a_replaced_lock_is_stale(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    releases = {v: build_release(tmp_path / "rel", v, new_skill=False) for v in (R1, R2, R3)}
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, releases[R1]))
    snapshot = sys.modules["uxui_cli.lifecycle.planner.snapshot"]
    real = snapshot.read_lock

    def interleaved(path: Path, *, rel: str) -> object:
        lock = real(path, rel=rel)  # the Lock of R1 is parsed ...
        monkeypatch.setattr(snapshot, "read_lock", real)
        _update(project, releases[R3])  # ... then the other update commits, before the Lock's bytes are captured
        return lock

    monkeypatch.setattr(snapshot, "read_lock", interleaved)
    with pytest.raises(ConflictError) as refused:
        _update(project, releases[R2])
    assert refused.value.reason_code in ("STALE_PLAN", "DOWNGRADE_REFUSED")
    assert json.loads((project / LOCK_REL).read_text(encoding="utf-8"))["runtimeVersion"] == R3

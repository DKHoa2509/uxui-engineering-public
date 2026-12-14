"""Self-test of the fake alpha.1 consumer artifact (Story 1.1).

The audit-regression-proof job runs test_fake_release_init_apply_exits_zero on the baseline
commit as its fixture check, so this module may import only `tests.ledger` helpers that are
standard-library only — never `uxui_cli` internals.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FIXED_ZIP_DATE, REGULAR_FILE_MODE, build_fake_consumer_zip

VERSION = "4.0.0-alpha.1"


def test_fake_release_init_apply_exits_zero(tmp_path: Path) -> None:
    zip_path, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION)
    project = tmp_path / "project"
    project.mkdir()
    proc = run_cli("init", "--project", project, "--artifact", zip_path, "--sha256", digest, "--apply", "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    result = json.loads(proc.stdout)
    assert result["applied"] is True and result["runtimeVersion"] == VERSION
    assert (project / "vendor/rulebook/MANIFEST.json").is_file()
    assert (project / ".claude/skills/uxui-fixture/SKILL.md").is_file()


def test_fake_release_is_byte_identical_and_alpha1_shaped(tmp_path: Path) -> None:
    a_path, a_sha = build_fake_consumer_zip(tmp_path / "a", "4.0.0-alpha.2")
    b_path, b_sha = build_fake_consumer_zip(tmp_path / "b", "4.0.0-alpha.2")
    assert a_sha == b_sha and a_path.read_bytes() == b_path.read_bytes()
    _, other_sha = build_fake_consumer_zip(tmp_path / "c", "4.0.0-alpha.3")
    assert other_sha != a_sha

    top = "uxui-engineering-4.0.0-alpha.2-consumer"
    with zipfile.ZipFile(a_path) as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        assert names == sorted(names) and all(n.startswith(top + "/") for n in names)
        assert all(i.date_time == FIXED_ZIP_DATE and i.external_attr >> 16 == REGULAR_FILE_MODE for i in infos)
        manifest = json.loads(zf.read(f"{top}/MANIFEST.json"))
    assert set(manifest) == {"version", "kind", "files"}
    assert manifest["version"] == "4.0.0-alpha.2" and manifest["kind"] == "consumer"
    assert set(manifest["files"]) == {n[len(top) + 1:] for n in names} - {"MANIFEST.json"}

"""Story 7.4 (FR-52; AD-6, AD-8, AD-10, AD-12, AD-22): `uxui baseline` records the current Issues through the write
pipeline. Fixture: the staged Reference consumer `enterprise` with an R2 config (CSS/HTML and JSX/TSX adapters), a git
root, a Lock (`tests.sweep_repos.sweep_repo(release=True)`)."""
from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, read_config, write_config
from tests.exception_fixtures import live_expires
from tests.sweep_repos import sweep_repo, verify
from uxui_cli.config import config_path
from uxui_cli.kernel import Level, Status, reason
from uxui_cli.main import main
from uxui_cli.verify import baseline_schema, issue_fingerprint, project_baseline
from uxui_cli.verify import baseline_schema_errors as schema_errors

BASELINE_REL = "governance/uxui-baseline.json"
MANIFEST_REL = ".uxui/managed-files.json"
RAW_CSS = ".x { color: #ff0000; }\n.y { padding: 13px; }\n"
SHARED_TS = "export const brand = '#123456'\n"
EXEMPT_CSS = "\n.hero { padding:13px; }\n.hero-title { margin:13PX; }\n"
TSX = "export const A = () => <div style={{ color: '#ff0000' }} />\n"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _repo(enterprise: Path, dest: Path, files: dict[str, str] | None = None, **cfg: Any) -> Path:
    return sweep_repo(enterprise, dest, {"src/bad.css": RAW_CSS, "lib/colors.ts": SHARED_TS, **(files or {})},
                      release=True, **cfg)


def _register(repo: Path, entries: list[dict[str, Any]]) -> None:
    (repo / config_path(read_config(repo), "exceptions")).write_text(json.dumps(entries) + "\n", encoding="utf-8")


def _entry(**changes: Any) -> dict[str, Any]:
    return {"id": "EX-HERO", "ruleId": "FND-001", "checkId": "css-design-values", "glob": "src/app.css",
            "value": "13px", "ticket": "UX-12", "reason": "Brand hero", "owner": "A", "reviewer": "B",
            "expires": live_expires(), "mitigation": "Reviewed", **changes}


def _baseline(capsys: pytest.CaptureFixture[str], repo: Path, *args: str) -> tuple[int, dict[str, Any]]:
    code = main(["baseline", "--project", str(repo), *args, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git/" not in p.as_posix()}


def _recorded(repo: Path) -> list[dict[str, Any]]:
    doc: dict[str, Any] = json.loads((repo / BASELINE_REL).read_text(encoding="utf-8"))
    return list(doc["entries"])


def test_story_7_4_ac1_one_fingerprint_for_crlf_and_vietnamese_paths(enterprise: Path, tmp_path: Path) -> None:
    name = "src/Thẻ.tsx"
    lf = sweep_repo(enterprise, tmp_path / "lf", {unicodedata.normalize("NFC", name): TSX}, release=True)
    crlf = sweep_repo(enterprise, tmp_path / "crlf", {}, release=True)
    (crlf / unicodedata.normalize("NFD", name)).write_bytes(TSX.replace("\n", "\r\n").encode("utf-8"))
    entries = [project_baseline(repo).render(None).entries for repo in (lf, crlf)]
    assert entries[0] == entries[1] and len(entries[0]) == 1
    entry = entries[0][0]
    assert entry.file == unicodedata.normalize("NFC", name)
    windows = unicodedata.normalize("NFD", name).replace("/", "\\")
    assert entry.fingerprint == entry.computed() == issue_fingerprint(
        entry.rule_id, entry.check_id, windows, entry.snippet, entry.occurrence)
    for repo in (lf, crlf):
        env, code = verify(repo)
        assert code == 1
        assert [(i["file"], i["fingerprint"]) for i in env["issues"] if i.get("file")] == [
            (entry.file, entry.fingerprint)]


def test_story_7_4_ac1_baseline_has_no_second_fingerprint_function() -> None:
    package = Path(__file__).resolve().parents[1] / "uxui_cli" / "verify" / "baseline"
    for module in package.glob("*.py"):
        text = module.read_text(encoding="utf-8")
        assert "hashlib" not in text and "sha256" not in text, module.name


def test_story_7_4_ac2_dry_run_plans_counts_and_writes_nothing(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    (repo / "src" / "app.css").write_text((repo / "src" / "app.css").read_text(encoding="utf-8") + EXEMPT_CSS,
                                          encoding="utf-8")
    _register(repo, [_entry()])
    env, _ = verify(repo)
    assert len(env["acceptedRisks"]) == 2
    before = _tree(repo)
    code, plan = _baseline(capsys, repo, "--dry-run")
    assert code == 0, plan
    assert plan["applied"] is False and plan["baselinePath"] == BASELINE_REL and plan["fileAction"] == "create"
    recorded = [i for i in env["issues"] if i.get("file")]
    shared = [i for i in recorded if i["file"] == "lib/colors.ts"]
    assert plan["baselineEntries"] == {"total": len(recorded), "byAppScope": {"default": len(recorded) - len(shared)},
                                       "shared": len(shared), "added": len(recorded), "removed": 0}
    assert shared and len(recorded) == len(env["issues"])
    assert _tree(repo) == before, "dry-run must write 0 bytes"


@pytest.mark.parametrize("variant", ["strict", "expired"])
def test_story_7_4_ac2_run_level_issues_never_enter_the_baseline(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], variant: str) -> None:
    repo = _repo(enterprise, tmp_path / "r", tier="strict" if variant == "strict" else "standard")
    (repo / "src" / "app.css").write_text((repo / "src" / "app.css").read_text(encoding="utf-8") + EXEMPT_CSS,
                                          encoding="utf-8")
    _register(repo, [_entry(expires="2000-01-01") if variant == "expired" else _entry()])
    env, _ = verify(repo)
    run_level = [i for i in env["issues"] if not i.get("file")]
    assert len(run_level) == 1, env["issues"]
    code, _ = _baseline(capsys, repo, "--apply")
    assert code == 0
    entries = _recorded(repo)
    assert len(entries) == len(env["issues"]) - 1 and all(e["file"] for e in entries)
    assert run_level[0]["fingerprint"] not in {e["fingerprint"] for e in entries}


def test_story_7_4_ac3_apply_writes_a_managed_file_of_source_baseline(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    code, env = _baseline(capsys, repo, "--apply")
    assert code == 0, env
    assert env["transaction"]["state"] == "COMMITTED"
    data = (repo / BASELINE_REL).read_bytes()
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    assert manifest["files"][BASELINE_REL] == {"sha256": hashlib.sha256(data).hexdigest(), "owner": "framework",
                                               "source": "baseline"}
    doc = json.loads(data)
    assert data.decode("utf-8") == json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    assert schema_errors(doc) == [] and doc["schemaVersion"] == 1
    for entry in doc["entries"]:
        assert set(entry) == {"ruleId", "checkId", "file", "snippet", "occurrence", "formula", "fingerprint"}
        assert entry["formula"] == "uxuiFingerprint/v1"
        assert entry["fingerprint"] == issue_fingerprint(entry["ruleId"], entry["checkId"], entry["file"],
                                                         entry["snippet"], entry["occurrence"])
    assert env["baselineEntries"]["total"] == len(doc["entries"]) > 0
    assert not any(k in json.dumps(doc) for k in ("timestamp", "runId", "generatedAt"))


def test_story_7_4_ac4_hand_edited_baseline_stops_with_exit_4(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    assert _baseline(capsys, repo, "--apply")[0] == 0
    path = repo / BASELINE_REL
    doc = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**doc, "entries": doc["entries"][:1]}, indent=2) + "\n", encoding="utf-8")
    edited = path.read_bytes()
    for mode in ("--dry-run", "--apply"):
        code, env = _baseline(capsys, repo, mode)
        assert (code, env["reasonCode"]) == (4, "MODIFIED_MANAGED_FILE"), env
        assert env["modifiedManagedFiles"] == [BASELINE_REL]
    assert path.read_bytes() == edited


def test_story_7_4_ac5_two_applies_on_unchanged_code_give_identical_bytes(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    assert _baseline(capsys, repo, "--apply")[0] == 0
    first = (repo / BASELINE_REL).read_bytes()
    code, env = _baseline(capsys, repo, "--apply")
    assert code == 0 and env["fileAction"] == "unchanged"
    assert (repo / BASELINE_REL).read_bytes() == first


def test_story_7_4_ac6_schema_owned_by_verify_and_invalid_baseline_is_baseline_invalid(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    assert _baseline(capsys, repo, "--apply")[0] == 0
    doc = json.loads((repo / BASELINE_REL).read_text(encoding="utf-8"))
    assert schema_errors(doc) == [] and baseline_schema()["properties"]["schemaVersion"] == {"const": 1}
    env, code = verify(repo)
    assert env["reasonCode"] != "BASELINE_INVALID"
    broken = {**doc, "entries": [{k: v for k, v in e.items() if k != "formula"} for e in doc["entries"]]}
    assert schema_errors(broken)
    (repo / BASELINE_REL).write_text(json.dumps(broken, indent=2) + "\n", encoding="utf-8")
    env, code = verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "BASELINE_INVALID"), env
    assert env["baselineErrors"] and all("formula" in e["error"] for e in env["baselineErrors"])
    code = main(["verify", "--project", str(repo), "--release", "--json"])
    out = json.loads(capsys.readouterr().out)
    assert (code, out["reasonCode"]) == (2, "BASELINE_INVALID")


def test_story_7_4_ac6_baseline_invalid_is_a_run_error_code() -> None:
    code = reason("BASELINE_INVALID")
    assert (code.level, code.status, code.exit_code) == (Level.RUN, Status.ERROR, 2)


def test_story_7_4_other_baseline_path_is_refused_before_planning(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    cfg = read_config(repo)
    write_config(repo, {**cfg, "paths": {**cfg.get("paths", {}), "baseline": "ops/baseline.json"}})
    before = _tree(repo)
    code, env = _baseline(capsys, repo, "--apply")
    assert (code, env["reasonCode"]) == (2, "PATH_BOUNDARY_DENIED"), env
    assert _tree(repo) == before


def test_story_7_4_baseline_is_read_only_through_the_safe_reader(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    outside = tmp_path / "elsewhere.json"
    outside.write_text('{"schemaVersion": 1, "entries": []}\n', encoding="utf-8")
    (repo / BASELINE_REL).parent.mkdir(parents=True, exist_ok=True)
    (repo / BASELINE_REL).symlink_to(outside)
    env, code = verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "BASELINE_INVALID"), env
    assert [e["pointer"] for e in env["baselineErrors"]] == [""]

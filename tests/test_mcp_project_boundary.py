"""Audit 2026-12-22 items 60 and 61 (FR-13; AD-17): what the MCP server and the read-only services may open.

Item 60: `--project` is the boundary, for the path a call names and for the repo root found from it.
Item 61: a config, Lock, Token bridge or Runtime whose real path lies outside its project is not read.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.fixtures.init_inputs import stack_inputs
from uxui_cli import mcp
from uxui_cli.context import ContextRequest, DoctorRequest, StatusRequest, run_context, run_doctor, run_status
from uxui_cli.frameworkdata import TrustCatalog, open_runtime
from uxui_cli.kernel import ConflictError, project_file
from uxui_cli.lifecycle import init_project

DENIED, LINK, TRAVERSAL = "PATH_BOUNDARY_DENIED", "SYMLINK_FORBIDDEN", "PATH_TRAVERSAL"
MARK = "outside-content"
TOOLS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("uxui_status", {}), ("uxui_doctor", {}), ("uxui_context", {}), ("uxui_rules", {}), ("uxui_skills_list", {}),
    ("uxui_skill_read", {"skillName": "uxui-audit"}), ("uxui_verify", {"scope": "full"}), ("uxui_tokens", {}))
URIS = tuple(r["uri"] for r in mcp.RESOURCES_SPEC)


def _config(directory: Path, name: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "design.config.json").write_text(json.dumps({"name": name}), encoding="utf-8")
    return directory


def _server(project: Path, **kw: Any) -> mcp.UxuiMcpServer:
    srv = mcp.UxuiMcpServer(project, **kw)
    assert "result" in (srv.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}}) or {})
    return srv


def _ask(srv: mcp.UxuiMcpServer, method: str, params: dict[str, Any]) -> dict[str, Any]:
    resp = srv.handle_request({"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    assert resp is not None
    return resp


def _tool(srv: mcp.UxuiMcpServer, name: str, **args: Any) -> str:
    return json.dumps(_ask(srv, "tools/call", {"name": name, "arguments": args}))


def _read(srv: mcp.UxuiMcpServer, uri: str) -> str:
    return json.dumps(_ask(srv, "resources/read", {"uri": uri}))


@pytest.fixture()
def mono(tmp_path: Path) -> Path:
    """A monorepo with one config at its root, and two apps: `web` without a config, `other` with its own."""
    root = _config(tmp_path / "mono", "mono-root")
    (root / ".git").mkdir()
    (root / "apps/web/src").mkdir(parents=True)
    _config(root / "apps/other", MARK)
    (root / "apps/web/link").symlink_to(root / "apps/other", target_is_directory=True)
    return root


def test_audit60_no_call_leaves_the_project_given_at_start(mono: Path) -> None:
    srv = _server(mono / "apps/web")
    for asked in ("../other", "apps/other", str(mono / "apps/other"), "link", "..", str(mono)):
        expected = "MISSING_PATH" if asked == "apps/other" else DENIED  # relative to `--project`, not to the repo root
        for name, args in TOOLS:
            assert expected in _tool(srv, name, projectPath=asked, **args), (asked, name)
        for uri in URIS:
            answer = _read(srv, f"{uri}?projectPath={asked}")
            assert expected in answer and MARK not in answer, (asked, uri)


def test_audit60_repo_root_above_the_project_is_refused_with_the_way_out(mono: Path) -> None:
    srv = _server(mono / "apps/web")
    answers = [_tool(srv, name, **args) for name, args in TOOLS] + [_read(srv, uri) for uri in URIS]
    answers += [_tool(srv, "uxui_status", projectPath="src"), json.dumps(_ask(srv, "prompts/get", {"name": "uxui-audit"}))]
    for answer in answers:
        assert DENIED in answer and "Start the server with --project" in answer, answer
        assert "mono-root" not in answer and str(mono) not in answer, answer


def test_audit60_an_app_with_its_own_config_is_its_own_project(mono: Path) -> None:
    srv = _server(mono / "apps/other")
    assert MARK in _read(srv, "uxui://config") and DENIED in _read(srv, "uxui://config?projectPath=../web")
    assert json.loads(_ask(srv, "tools/call", {"name": "uxui_status"})["result"]["content"][0]["text"])["projectRoot"] == str(mono / "apps/other")


def test_audit60_repo_and_workspace_projects_still_reach_what_they_hold(mono: Path, tmp_path: Path) -> None:
    repo = _server(mono)
    for asked in ("apps/web", "apps/web/src", str(mono / "apps/web")):  # the repo root found is `--project` itself
        assert "mono-root" in _read(repo, f"uxui://config?projectPath={asked}"), asked
    assert MARK in _read(repo, "uxui://config?projectPath=apps/other") and "mono-root" in _read(repo, "uxui://config")
    assert "mono-root" in _read(_server(mono / "design.config.json"), "uxui://config")  # a file: its directory
    workspace = _server(tmp_path)
    assert "mono-root" in _read(workspace, "uxui://config?projectPath=mono/apps/web")
    assert json.loads(_ask(workspace, "resources/read", {"uri": "uxui://config"})["result"]["contents"][0]["text"]) == {"initialized": False}


def test_audit60_workspace_inside_another_checkout_serves_its_repos(tmp_path: Path) -> None:
    (tmp_path / ".git").mkdir()
    _config(tmp_path / "work/repo", "own-repo")
    srv = _server(tmp_path / "work")
    assert "own-repo" in _read(srv, "uxui://config?projectPath=repo") and DENIED in _read(srv, "uxui://config")


def test_audit60_allow_external_paths_keeps_the_wider_reach(mono: Path) -> None:
    srv = _server(mono / "apps/web", allow_external_paths=True)
    assert "mono-root" in _read(srv, "uxui://config") and MARK in _read(srv, "uxui://config?projectPath=../other")


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    project = _make_sample_web_repo(tmp_path)
    init_project(project, **stack_inputs(project), hosts=["claude"], apply=True)
    return project


def _move_and_link(repo: Path, rel: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).rename(dest)
    (repo / rel).symlink_to(dest, target_is_directory=dest.is_dir())


SERVICES = {"status": lambda p: run_status(StatusRequest(project=p)), "doctor": lambda p: run_doctor(DoctorRequest(project=p)),
            "context": lambda p: run_context(ContextRequest(project=p))}


@pytest.mark.parametrize("rel", ["design.config.json", ".uxui/lock.json"])
def test_audit61_config_or_lock_outside_the_project_is_refused(repo: Path, tmp_path: Path, rel: str) -> None:
    outside = tmp_path / "elsewhere" / "file.json"
    _move_and_link(repo, rel, outside)
    for name, run in SERVICES.items():
        with pytest.raises(ConflictError) as e:
            run(repo)
        assert e.value.reason_code == LINK and str(outside) not in str(e.value), name
    srv = _server(repo)
    uris = ("uxui://config",) if rel == "design.config.json" else ("uxui://rulebook", "uxui://rule-index", "uxui://skills")
    for uri in uris:
        answer = _read(srv, uri)
        assert LINK in answer and str(outside) not in answer, answer
    assert LINK in _tool(srv, "uxui_verify", scope="full")


def test_audit61_config_that_is_not_json_never_reaches_the_agent(tmp_path: Path) -> None:
    (tmp_path / "note.txt").write_text(MARK, encoding="utf-8")
    project = tmp_path / "project"
    project.mkdir()
    (project / "design.config.json").symlink_to(Path("..") / "note.txt")
    answer = _read(_server(project), "uxui://config")
    assert LINK in answer and MARK not in answer


@pytest.mark.parametrize("rel", ["vendor", "vendor/rulebook"])
def test_audit61_runtime_outside_the_project_is_not_read(repo: Path, tmp_path: Path, rel: str) -> None:
    _move_and_link(repo, rel, tmp_path / "elsewhere" / "runtime")
    with pytest.raises(ConflictError) as e:
        open_runtime(repo, TrustCatalog(()))
    assert e.value.reason_code == LINK
    status = run_status(StatusRequest(project=repo))
    assert (status["pinMatch"], status["vendorManifestSha256"]) == (False, None) and "outside" in status["runtimeIntegrityError"]
    assert "PIN_MISMATCH" in {f["code"] for f in run_doctor(DoctorRequest(project=repo))["findings"]}
    srv = _server(repo)
    assert LINK in _read(srv, "uxui://rulebook") and LINK in _tool(srv, "uxui_skill_read", skillName="uxui-audit")


def test_audit61_manifest_outside_the_project_is_not_hashed(repo: Path, tmp_path: Path) -> None:
    _move_and_link(repo, "vendor/rulebook/MANIFEST.json", tmp_path / "elsewhere" / "MANIFEST.json")
    status = run_status(StatusRequest(project=repo))
    assert (status["pinMatch"], status["vendorManifestSha256"]) == (False, None)


def test_audit61_token_bridge_outside_the_project_is_refused(repo: Path, tmp_path: Path) -> None:
    outside = tmp_path / "bridge.json"
    outside.write_text("{}", encoding="utf-8")
    config = repo / "design.config.json"
    rel = json.loads(config.read_text(encoding="utf-8")).get("paths", {}).get("tokenBridge", "governance/token-bridge.json")
    (repo / rel).unlink(missing_ok=True)
    (repo / rel).parent.mkdir(parents=True, exist_ok=True)
    (repo / rel).symlink_to(outside)
    with pytest.raises(ConflictError) as e:
        run_doctor(DoctorRequest(project=repo))
    assert e.value.reason_code == LINK


def test_audit61_package_manifest_outside_the_project_is_reported_not_read(tmp_path: Path) -> None:
    project = _make_sample_web_repo(tmp_path)
    (project / "package.json").write_text('{"name": "web"}', encoding="utf-8")
    _move_and_link(project, "package.json", tmp_path / "elsewhere" / "package.json")
    stack = run_context(ContextRequest(project=project, full=True))["detectedStack"]
    assert any(e.startswith("package.json: ") and "outside" in e for e in stack["manifestErrors"]), stack


def test_audit61_symlinks_that_stay_inside_the_project_keep_working(repo: Path) -> None:
    before = run_status(StatusRequest(project=repo))
    _move_and_link(repo, "design.config.json", repo / "config" / "design.json")
    _move_and_link(repo, "vendor/rulebook", repo / "third-party" / "rulebook")
    after = run_status(StatusRequest(project=repo))
    assert after["pinMatch"] is True and {**after, "timestamp": 0} == {**before, "timestamp": 0}
    assert "schemaVersion" in _read(_server(repo), "uxui://config")
    assert open_runtime(repo, TrustCatalog(())).source == repo / "vendor/rulebook"


def test_audit61_project_file(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    assert project_file(root, "not/there.json") == root / "not/there.json"
    for rel in ("../x", str(tmp_path / "x")):
        with pytest.raises(ConflictError) as e:
            project_file(root, rel)
        assert e.value.reason_code == TRAVERSAL

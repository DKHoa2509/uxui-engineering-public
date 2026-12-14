"""Story 8.6 (FR-28, AD-2): `uxui mcp serve` refuses to run from inside the project; `init --apply` writes no
machine path into the Consumer repo.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from tests.cli_resolution_fixtures import git, new_project
from tests.ledger.cli import install_copy, run_cli
from tests.ledger.fake_release import build_fake_consumer_zip
from uxui_cli.kernel import Status, exit_code

R1 = "4.0.0-alpha.1"
INITIALIZE = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}}
# Drive letters: `C:\` or `C:/` (not the `s://` of a URL).
DRIVE_LETTER = re.compile(r"(?<![A-Za-z])[A-Za-z]:(\\|/(?!/))")
MACHINE_PREFIXES = ("/Users/", "/home/")


def test_story_8_6_mcp_serve_from_cli_copy_inside_project_refused(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    site = install_copy(project / "vendor")
    proc = run_cli("mcp", "serve", "--project", project, code_root=site, input_text=json.dumps(INITIALIZE) + "\n",
                   timeout=60)
    assert proc.returncode == exit_code(Status.NOT_RUN, "CLI_NOT_RESOLVABLE") == 3, proc
    assert proc.stdout == "", proc
    assert "CLI_NOT_RESOLVABLE" in proc.stderr, proc


def test_story_8_6_mcp_serve_from_cli_outside_project_answers(tmp_path: Path) -> None:
    project = new_project(tmp_path / "p")
    site = install_copy(tmp_path / "install")
    proc = run_cli("mcp", "serve", "--project", project, code_root=site, input_text=json.dumps(INITIALIZE) + "\n",
                   timeout=60)
    assert proc.returncode == 0, proc
    assert json.loads(proc.stdout.splitlines()[0])["id"] == 1


def _repo_files(project: Path) -> list[Path]:
    out = git(project, "ls-files", "-z", "--cached", "--others", "--exclude-standard").stdout
    return [project / rel for rel in out.split("\0") if rel]


def test_story_8_6_init_apply_writes_no_machine_path(tmp_path: Path) -> None:
    home = tmp_path / "home"
    site = install_copy(home / ".local" / "share" / "uxui")
    project = new_project(tmp_path / "consumer")
    zip_path, sha = build_fake_consumer_zip(tmp_path / "zip", R1)
    proc = run_cli("init", "--project", project, "--agents", "claude", "--artifact", zip_path, "--sha256", sha,
                   "--apply", "--json", code_root=site, env={"HOME": str(home)})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    files = _repo_files(project)
    assert files, "init wrote nothing"
    banned = {str(home), str(home.resolve()), str(site), str(site.resolve()), *MACHINE_PREFIXES}
    for path in files:
        text = path.read_bytes().decode("utf-8", errors="replace")
        rel = path.relative_to(project).as_posix()
        assert not [b for b in banned if b in text], (rel, [b for b in banned if b in text])
        assert DRIVE_LETTER.search(text) is None, (rel, DRIVE_LETTER.search(text))

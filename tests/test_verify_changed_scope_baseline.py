"""MV-02 and TP-02 regression (Story 3.5; FR-11; AD-13): `--scope changed` holds the files of an untracked directory.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --artifact
--sha256 --apply --json`, `verify --project --scope changed --json`). The Release artifact is an alpha.1-format ZIP
of the consumer content of the Framework under test (`framework_root()`: on the proof job the a1e18fb worktree, so
its Runtime holds the alpha.1 verifier scripts that a1e18fb runs; after the fix the Runtime is data only).

alpha.1 listed changed files with `git status --porcelain`, which names an untracked directory (`?? src/widgets/`)
instead of its files, so the Issue of `src/widgets/new.css` was dropped as "not changed" and the run was `PASS`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import framework_root, run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

VERSION = "4.0.0-alpha.1"
# Consumer content of an alpha.1 Release (`tools/release.py` consumer kind), as folders and top-level files.
RELEASE_DIRS = ("core", "profiles", "patterns", "governance", "testing", "templates", "images", "tokens", "schemas",
                "adapters", "references", "skills", "workflows")
RELEASE_FILES = ("README.md", "RULEBOOK.md", "AGENTS.md", "DESIGN.md", "CHANGELOG.md", "RELEASE.md",
                 "LICENSE-NOTICE.md", "rule-index.json", ".editorconfig")
RELEASE_TOOLS = ("common.py", "build_tokens.py", "build_rule_index.py", "verify.py", "lint_consumer.py", "install.py",
                 "validate_skills.py", "requirements.txt")
# The Story 3.5 AC fixture: a raw color (`FND-001`) in a new file of a new, untracked directory.
NEW_REL = "src/widgets/new.css"
RAW_COLOR_CSS = ".bad{color:#ff0000}\n"
INDEX_HTML = (
    '<!doctype html><html lang="vi" data-brand="default" data-theme="light" data-density="comfortable">'
    '<head><meta charset="utf-8"><title>Demo</title>'
    '<link rel="stylesheet" href="../vendor/rulebook/tokens/tokens.css">'
    '<link rel="stylesheet" href="../vendor/rulebook/tokens/runtime.css">'
    '<link rel="stylesheet" href="app.css"></head>'
    '<body><main><h1>Demo</h1><button type="button" class="btn">OK</button></main></body></html>\n'
)
APP_CSS = (".btn { background: var(--ds-component-button-primary-bg); color: var(--ds-component-button-primary-fg); "
           "min-height: var(--ds-component-button-height); padding-inline: var(--ds-component-button-padding-x); }\n")
GIT_TIMEOUT_SEC = 60


def _release_source(dest: Path) -> Path:
    fw = framework_root()
    for name in RELEASE_DIRS:
        if (fw / name).is_dir():
            shutil.copytree(fw / name, dest / name)
    for name in RELEASE_FILES:
        if (fw / name).is_file():
            shutil.copy2(fw / name, dest / name)
    (dest / "tools").mkdir()
    for name in RELEASE_TOOLS:
        if (fw / "tools" / name).is_file():
            shutil.copy2(fw / "tools" / name, dest / "tools" / name)
    return dest


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, encoding="utf-8", timeout=GIT_TIMEOUT_SEC)


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def test_mv02_tp02_changed_scope_includes_untracked_dir(tmp_path: Path) -> None:
    markers = f"{finding_marker('MV-02')} {finding_marker('TP-02')}"
    artifact, digest = build_fake_consumer_zip(tmp_path / "dist", VERSION, source=_release_source(tmp_path / "release-src"))
    project = tmp_path / "web-app"
    (project / "src").mkdir(parents=True)
    (project / "src/index.html").write_text(INDEX_HTML, encoding="utf-8", newline="\n")
    (project / "src/app.css").write_text(APP_CSS, encoding="utf-8", newline="\n")
    init = run_cli("init", "--project", project, "--artifact", artifact, "--sha256", digest, "--apply", "--json")
    assert init.returncode == 0, init.stdout + init.stderr
    _git(project, "init", "-q")
    _git(project, "add", "-A")
    _git(project, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "installed")
    (project / "src/widgets").mkdir()
    (project / NEW_REL).write_text(RAW_COLOR_CSS, encoding="utf-8", newline="\n")

    # Story 3.3 (AD-4): the fake release is trusted the way the release step trusts a real one (runner catalog).
    proc = run_cli("verify", "--project", project, "--scope", "changed", "--json", trust_zips=(artifact,))
    env = _envelope(proc)
    issues = [(i.get("ruleId"), i.get("file")) for i in env.get("issues", [])]
    observed = (env.get("status"), proc.returncode, issues)
    assert observed == ("FAIL", 1, [("FND-001", NEW_REL)]), f"{markers} {observed} {env}"

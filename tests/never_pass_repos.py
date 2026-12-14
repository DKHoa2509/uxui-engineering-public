"""Story 7.5b fixtures and runner (FR-51; AD-5): one repo per conformance gap with that gap in EVERY App scope, the
clean `PASS` repo, and `run_case`, which runs `uxui verify` with one entry of the flag table and reads the run status
(the Envelope, or `runs[0].invocations[0].properties` of a SARIF log).

Repos are `app_scope_repo` (App scopes `web` = `src`, `admin` = `admin`, git root, approved config, Lock) with an empty
seeded Token bridge, a copy of every seeded file under `docs/uxui/` and `-2` names (so the `paths.*` values of the key
table point at files that exist) and two commits, then one
staged edit of `src/app.css` (so `--scope changed`/`staged` and `--base HEAD~1` have a file to read). The runs of
`--project {sub}` copy the repo to `apps/sub` (a project of its own below the git root, with every gap and Issue of
the repo) for their run only.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, NamedTuple

import pytest

from tests.app_scope_repos import ADMIN, WEB, app_scope_repo, git_commit_all, read_config, write_config
from tests.baseline_filter_fixtures import baseline
from tests.contrast_fixtures import TOKENS_CSS
from tests.exception_fixtures import live_expires
from tests.never_pass_tables import alt
from tests.token_bridge_fixtures import BRIDGE_REL, full_bridge_doc, write_bridge
from uxui_cli.main import main
from uxui_cli.tokens import seed_token_bridge

GAP_CODES = ("EXTERNAL_CONFIG", "CHECKS_DISABLED", "SCOPE_EXCLUDED", "TOKEN_BRIDGE_UNAPPROVED", "TOKEN_BRIDGE_ACTIVE",
             "BASELINE_NOT_EMPTY", "EXCEPTIONS_ACTIVE")
SUB = "apps/sub"
EXTERNAL = "review/design.config.json"  # beside the repo (`tmp_path/review`): `EXTERNAL_CONFIG`
# Directories of the governance files a config names: an external config reads them next to itself (Story 5.7).
GOVERNANCE_DIRS = ("governance", "testing")
SEEDED = ("governance/exceptions.json", "testing/performance-budget.json", "testing/support-matrix.json")
ALT_ROOT = "docs/uxui"
OFF = {"enabled": False, "reason": "Fixture", "replacedBy": "manual review"}
TWO_LENGTHS = "\n.hero { padding:13px; }\n.hero-title { margin:13PX; }\n"
EDIT = "\n/* edited */\n"
SARIF = "sarif"


class Case(NamedTuple):
    repo: Path
    config: Path  # the config file the key table edits
    argv: tuple[str, ...]  # arguments every run of the case takes


def _mirror(repo: Path, rels: tuple[str, ...]) -> None:
    for rel in rels:
        src = repo / rel
        if src.is_file():
            for dest in (repo / alt(rel), repo / ALT_ROOT / rel):
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dest)


def _finish(repo: Path) -> None:
    """Seeded copies, two commits and one staged edit (`EDIT` in `src/app.css`)."""
    _mirror(repo, (*SEEDED, BRIDGE_REL, "governance/uxui-baseline.json"))
    (repo / "lib").mkdir(exist_ok=True)
    (repo / "lib" / "util.ts").write_text("export const one = 1;\n", encoding="utf-8")
    git_commit_all(repo)
    app = repo / "src" / "app.css"
    app.write_text(app.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    git_commit_all(repo)
    app.write_text(app.read_text(encoding="utf-8") + EDIT, encoding="utf-8")
    subprocess.run(["git", "add", "src/app.css"], cwd=repo, check=True, capture_output=True)


def clean_repo(enterprise: Path, dest: Path) -> Path:
    """Story 7.5b AC 4 start: only `--ds-*` tokens, an empty seeded Token bridge, no gap (`PASS`)."""
    repo = app_scope_repo(enterprise, dest, legacy=False)
    write_bridge(repo, seed_token_bridge())
    return repo


def dirty_case(enterprise: Path, dest: Path, files: dict[str, str], **cfg: Any) -> Case:
    """Story 7.5b AC 4: the clean repo with one App scope (`web`), `files` written and the config keys `cfg` set."""
    repo = clean_repo(enterprise, dest)
    shutil.rmtree(repo / ADMIN)
    cfg = {"scopes": [s for s in read_config(repo)["scopes"] if s["name"] == WEB], **cfg}
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    write_config(repo, {**read_config(repo), **cfg})
    _finish(repo)
    return Case(repo, repo / "design.config.json", ())


def gapped_case(enterprise: Path, dest: Path, code: str, capsys: pytest.CaptureFixture[str]) -> Case:
    """The clean repo with gap `code` in every App scope (`web` and `admin`)."""
    repo = clean_repo(enterprise, dest)
    cfg = read_config(repo)
    if code == "CHECKS_DISABLED":
        write_config(repo, {**cfg, "checks": {"img-alt": OFF}})
    elif code == "SCOPE_EXCLUDED":
        write_config(repo, {**cfg, "excludeGlobs": ["**/index.html"]})
    elif code in ("TOKEN_BRIDGE_UNAPPROVED", "TOKEN_BRIDGE_ACTIVE"):
        admin_tokens = f"{ADMIN}/{TOKENS_CSS.split('/', 1)[1]}"  # each App scope reads its own token source
        write_bridge(repo, full_bridge_doc(approved=code == "TOKEN_BRIDGE_ACTIVE", tokenSources=[admin_tokens]))
        (repo / admin_tokens).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(repo / TOKENS_CSS, repo / admin_tokens)
    elif code == "BASELINE_NOT_EMPTY":
        for app in ("src", ADMIN):
            (repo / app / "base.css").write_text(".x { color: #ff0000; }\n", encoding="utf-8")
        assert baseline(capsys, repo, "--apply")[0] == 0
    elif code == "EXCEPTIONS_ACTIVE":
        register = [exception_entry(f"EX-{app.upper()}", f"{app}/*.css") for app in ("src", ADMIN)]
        for app in ("src", ADMIN):
            css = repo / app / "app.css"
            css.write_text(css.read_text(encoding="utf-8") + TWO_LENGTHS, encoding="utf-8")
        (repo / cfg["exceptionRegisterRef"]).write_text(json.dumps(register, indent=2) + "\n", encoding="utf-8")
    _finish(repo)
    if code == "EXTERNAL_CONFIG":
        external = config_copy(repo / "design.config.json", dest.parent / EXTERNAL)
        return Case(repo, external, ("--config", str(external)))
    return Case(repo, repo / "design.config.json", ())


def config_copy(config: Path, dest: Path) -> Path:
    """A byte copy of `config` at `dest`, the governance files next to it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(config, dest)
    for name in GOVERNANCE_DIRS:
        shutil.copytree(config.parent / name, dest.parent / name, dirs_exist_ok=True)
    return dest


def exception_entry(ex_id: str, glob: str) -> dict[str, Any]:
    """A live Story 6.9 exception: raw length `13px` (FND-001, `css-design-values`) in the files of `glob`."""
    return {"id": ex_id, "ruleId": "FND-001", "checkId": "css-design-values", "glob": glob, "value": "13px",
            "ticket": "UX-12", "reason": "Brand hero", "owner": "A", "reviewer": "B", "expires": live_expires(),
            "mitigation": "Reviewed"}


def run_case(capsys: pytest.CaptureFixture[str], case: Case, flag_argv: tuple[str, ...] = ()) -> tuple[int, dict[str, Any]]:
    """`uxui verify` on `case` with `flag_argv` (`{sub}`, `{repo}`: the sub project, the repo); the run fields."""
    copy = case.repo / "config-copy" / "design.config.json"  # elsewhere in the repo
    if "{copy}" in flag_argv:
        config_copy(case.config, copy)
    argv = [a.replace("{sub}", str(case.repo / SUB)).replace("{repo}", str(case.repo)).replace("{copy}", str(copy))
            for a in flag_argv]
    if "--project" not in argv:
        argv = ["--project", str(case.repo), *argv]
    if "--config" not in argv:
        argv += case.argv
    if "--format" not in argv:
        argv.append("--json")
    sub = case.repo / SUB
    if "{sub}" in flag_argv:  # only for its runs: the root run reads every git-listed file, the sub project's too
        shutil.copytree(case.repo, sub, ignore=shutil.ignore_patterns(".git", SUB.split("/")[0], "config-copy"))
    try:
        code = main(["verify", *argv])
    finally:
        shutil.rmtree(sub, ignore_errors=True)
    out: dict[str, Any] = json.loads(capsys.readouterr().out)
    if "--format" in argv and argv[argv.index("--format") + 1] == SARIF:
        props: dict[str, Any] = out["runs"][0]["invocations"][0]["properties"]
        return code, {**props, "exitCode": code}
    return code, out


def read_doc(path: Path) -> dict[str, Any]:
    doc: dict[str, Any] = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else seed_token_bridge()
    return doc


def write_doc(path: Path, doc: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")

#!/usr/bin/env python3
"""Optional local demo; clones publicly available Git objects only from this checkout."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir

from public_evidence import PUBLIC_BASE, PUBLIC_TREE, ROOT, inventories, project_results, selected_nodes

TIMEOUT_SECONDS = 1200


def _get_git_source(source: Path, env: dict[str, str]) -> None:
    def git(*args: str, cwd: Path = ROOT) -> str:
        return subprocess.check_output(["git", *args], cwd=cwd, env=env, text=True, timeout=90).strip()

    source.mkdir()
    git("init", "--quiet", cwd=source)
    # Transfer only objects reachable from the exact public anchor, even if ROOT has extra local refs.
    # No configured remote, credential helper, tags, remote network fetch or push.
    git("-c", "protocol.file.allow=always", "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
        str(ROOT), PUBLIC_BASE, cwd=source)
    git("checkout", "--quiet", "--detach", PUBLIC_BASE, cwd=source)
    actual = git("show", "-s", "--format=%H %T", "HEAD", cwd=source).split()
    if actual != [PUBLIC_BASE, PUBLIC_TREE] or git("status", "--porcelain", cwd=source):
        raise ValueError("Expected exact clean publicly merged source")


def run(run_fixtures: bool, scratch_parent: Path | None = None) -> dict:
    parent = (scratch_parent or Path(gettempdir())).resolve()
    if not parent.is_dir():
        raise ValueError("--scratch-parent must be an existing directory")
    parent_git = subprocess.run(
        ["git", "-C", str(parent), "rev-parse", "--is-inside-work-tree"],
        capture_output=True, text=True, timeout=10, check=False,
    )
    if parent_git.returncode == 0 and parent_git.stdout.strip() == "true":
        raise ValueError("Choose a --scratch-parent outside any Git checkout")
    with TemporaryDirectory(prefix="uxui-public-proof-", dir=parent) as tmp:
        root = Path(tmp)
        source, home, test_tmp = root / "public", root / "home", root / "test-tmp"
        home.mkdir(mode=0o700)
        test_tmp.mkdir(mode=0o700)
        env = {
            "PATH": os.defpath + os.pathsep + str(Path(sys.executable).parent),
            "HOME": str(home), "TMPDIR": str(test_tmp),
            "TEMP": str(test_tmp), "TMP": str(test_tmp),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1",
            "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
        }
        _get_git_source(source, env)
        rows, nodes, original = inventories(source)
        if not run_fixtures:
            return project_results(rows, nodes, original, {}, None)
        out = root / "fixture-outcomes.json"
        env.update({"PYTHONPATH": str(source), "UXUI_LEDGER_OUTCOMES": str(out)})
        subprocess.run([sys.executable, "tools/build_runtime_payload.py"], cwd=source, env=env,
                       stdout=sys.stderr, check=True, timeout=TIMEOUT_SECONDS)
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider",
             "-p", "tests.ledger.outcome_plugin", "-m", "not history_parity",
             *selected_nodes(rows, nodes)],
            cwd=source, env=env, stdout=sys.stderr, timeout=TIMEOUT_SECONDS,
        )
        blob = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
        module = blob.get("uxuiCliModule")
        if ((proc.returncode == 0 and not module)
                or (module and not Path(module).resolve().is_relative_to(source.resolve()))):
            raise ValueError("Cannot confirm the exact CLI source used by pytest")
        return project_results(rows, nodes, original, blob.get("outcomes", {}), proc.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="Run exact named public fixtures rather than inventory only")
    parser.add_argument("--scratch-parent", type=Path,
                        help="Existing scratch directory outside any Git checkout")
    args = parser.parse_args()
    doc = run(args.run, args.scratch_parent)
    print(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True))
    return 1 if doc["localPublicFixtureStatus"] == "INCOMPLETE" else 0


if __name__ == "__main__":
    sys.exit(main())

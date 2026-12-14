"""E2E-03 regression, `doctor` half (Story 5.8; FR-24): on the audit's Next.js app (every File UI `.tsx`) with
`adapters: ["css-html"]` and Host `gemini` configured but absent from the machine, alpha.1 `doctor` said `HEALTHY` with
no finding.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --agents --artifact
--sha256 --apply --json`, `doctor --project --json`); the Release artifact is a fake alpha.1-format ZIP. After `init`
the test sets the App scope's Source adapters to `["css-html"]` (alpha.1 `init` already wrote that; R2 `init` seeds
none, Story 5.3), so both CLIs face the same config. `PATH` holds only `git`, so no Host CLI is found; `HOME` is a temp
directory. No `uxui_cli` import.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

ALPHA1_VERSION = "4.0.0-alpha.1"
CSS_HTML = "css-html"
TSX_FILES = ("src/app/page.tsx", "src/app/layout.tsx", "src/components/Button.tsx")


def _next_tsx_app(root: Path) -> Path:
    root.mkdir(parents=True)
    manifest = {"name": "next-tsx", "dependencies": {"next": "^16.0.0", "react": "^19.2.3", "react-dom": "^19.2.3"}}
    (root / "package.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    (root / "next.config.js").write_text("module.exports = {}\n", encoding="utf-8")
    for rel in TSX_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("export default function C() { return <main className='p-4' /> }\n", encoding="utf-8")
    return root


def _css_html_everywhere(config_file: Path) -> None:
    """The audit's config: `css-html` on the root and on every App scope (alpha.1 `init` wrote exactly this)."""
    cfg: dict[str, Any] = json.loads(config_file.read_text(encoding="utf-8"))
    cfg["adapters"] = [CSS_HTML]
    for scope in cfg.get("scopes") or []:
        scope["adapters"] = [CSS_HTML]
        scope.pop("inScope", None)
        scope.pop("outOfScopeReason", None)
    config_file.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def _isolated_env(tmp_path: Path) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    git = shutil.which("git")
    if git is not None:
        (bin_dir / "git").symlink_to(git)
    home = tmp_path / "home"
    home.mkdir()
    return {"PATH": str(bin_dir), "HOME": str(home), "XDG_CONFIG_HOME": str(home / ".config"),
            "CLAUDE_CONFIG_DIR": str(home / ".claude"), "CODEX_HOME": str(home / ".codex")}


def test_e2e_03_doctor_reports_unusable_adapter_and_missing_host(tmp_path: Path) -> None:
    env = _isolated_env(tmp_path)
    repo = _next_tsx_app(tmp_path / "next-tsx")
    zip_path, sha = build_fake_consumer_zip(tmp_path / "release", ALPHA1_VERSION)
    init = run_cli("init", "--project", repo, "--agents", "gemini", "--artifact", zip_path, "--sha256", sha,
                   "--apply", "--json", env=env)
    assert init.returncode == 0, init.stdout + init.stderr
    _css_html_everywhere(repo / "design.config.json")
    proc = run_cli("doctor", "--project", repo, "--json", env=env)
    doctor = json.loads(proc.stdout)
    codes = [f.get("code") for f in doctor.get("findings", [])]
    marker = finding_marker("E2E-03")
    status = doctor.get("status")
    assert "ADAPTER_UNUSABLE" in codes, f"{marker} css-html reads no .tsx File UI, doctor said {status} {codes}"
    assert "HOST_NOT_AVAILABLE" in codes, f"{marker} gemini is configured but not on PATH, doctor said {codes}"
    unusable = next(f for f in doctor["findings"] if f["code"] == "ADAPTER_UNUSABLE")
    hosts = [f["host"] for f in doctor["findings"] if f["code"] == "HOST_NOT_AVAILABLE"]
    assert (unusable["adapter"], unusable["uncheckedUiFileCount"], hosts) == (CSS_HTML, len(TSX_FILES), ["gemini"])
    assert (doctor["status"], proc.returncode) == ("ISSUES_FOUND", 1)

"""Story 8.8 AC 3-5 (FR-29; AD-15, AD-16, AD-18): the real-install CI job and the adapter Skill hashes.

AC 4: the install job lives in its own workflow file, outside the core PR gate, and no core job `needs` it.
AC 3: Host CLI versions and tarball hashes are pinned in the workflow and match the npm lockfile `npm ci` installs;
`HOME` / `CODEX_HOME` are temporary (the probe sets them), no secret or Host credential is referenced, the
pre-check time limit is a named constant. AC 5: every adapter `SKILL.md` has the hash of `skills/<name>/SKILL.md`.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import pytest
import yaml

from uxui_cli.hosts import contract_skill_names, read_workflow_contract

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
CORE_GATE = "verify.yml"
INSTALL_WORKFLOW = "host-install.yml"
PROBE = "tools/host_install_probe.py"
LOCK = ROOT / ".github" / "host-install" / "package-lock.json"
PINS = {"@anthropic-ai/claude-code": ("CLAUDE_CODE_VERSION", "CLAUDE_CODE_INTEGRITY"),
        "@openai/codex": ("CODEX_VERSION", "CODEX_INTEGRITY")}
# Core PR gate jobs (verify.yml): Python tests + drift check, browser and negative regression suites.
CORE_JOBS = {"verify", "browser-and-negative"}
CREDENTIAL_RE = re.compile(r"secrets\.|ANTHROPIC_|OPENAI_|CLAUDE_CODE_OAUTH|CODEX_API")
INSTALL_HOSTS = ("claude", "codex")


def _workflows() -> dict[str, dict[str, Any]]:
    return {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(WORKFLOWS.glob("*.yml"))}


def _runs(job: dict[str, Any]) -> str:
    return "\n".join(str(s.get("run", "")) for s in job.get("steps", []))


def _needs(job: dict[str, Any]) -> list[str]:
    needs = job.get("needs") or []
    return [needs] if isinstance(needs, str) else list(needs)


def test_story_8_8_install_job_is_in_its_own_workflow_and_no_core_job_needs_it() -> None:
    flows = _workflows()
    install = {(name, jid) for name, wf in flows.items() for jid, job in wf["jobs"].items() if PROBE in _runs(job)}
    assert install == {(INSTALL_WORKFLOW, "host-install")}, install
    assert CORE_JOBS <= set(flows[CORE_GATE]["jobs"]) and CORE_GATE != INSTALL_WORKFLOW
    install_ids = {jid for _, jid in install}
    for name, wf in flows.items():
        for jid, job in wf["jobs"].items():
            assert not install_ids & set(_needs(job)) or name == INSTALL_WORKFLOW, f"{name}:{jid} needs the install job"
    assert _needs(flows[INSTALL_WORKFLOW]["jobs"]["host-install"]) == []


def test_story_8_8_workflow_pins_versions_and_hashes_equal_to_the_npm_lockfile() -> None:
    wf = _workflows()[INSTALL_WORKFLOW]
    env, lock = wf["env"], json.loads(LOCK.read_text(encoding="utf-8"))["packages"]
    for package, (version_key, hash_key) in PINS.items():
        entry = lock[f"node_modules/{package}"]
        assert (entry["version"], entry["integrity"]) == (env[version_key], env[hash_key]), package
        assert re.fullmatch(r"\d+\.\d+\.\d+", env[version_key]) and env[hash_key].startswith("sha512-")
    assert all(v.get("integrity", "").startswith("sha512-") for k, v in lock.items() if k), "unhashed lock entry"
    runs = _runs(wf["jobs"]["host-install"])
    assert "npm ci" in runs and "npm install" not in runs
    for key in ("CLAUDE_CODE_VERSION", "CODEX_VERSION"):
        assert "--expect-version" in runs and f"${key}" in runs, key


def test_story_8_8_precheck_limit_is_named_and_no_credential_reaches_the_job() -> None:
    text = (WORKFLOWS / INSTALL_WORKFLOW).read_text(encoding="utf-8")
    wf = yaml.safe_load(text)
    for key in ("PREFLIGHT_TIMEOUT_SEC", "STEP_TIMEOUT_SEC"):
        assert re.fullmatch(r"\d+", wf["env"][key]), key
        assert f"${key}" in _runs(wf["jobs"]["host-install"]), key
    assert CREDENTIAL_RE.findall(text) == []


@pytest.mark.parametrize("host", INSTALL_HOSTS)
def test_story_8_8_every_adapter_skill_md_has_the_hash_of_the_canonical_skill(host: str) -> None:
    names = contract_skill_names(read_workflow_contract(ROOT))
    adapter = ROOT / "adapters" / host / "skills"
    assert sorted(p.name for p in adapter.iterdir() if p.is_dir()) == sorted(names)
    for name in names:
        digest = hashlib.sha256((adapter / name / "SKILL.md").read_bytes()).hexdigest()
        assert digest == hashlib.sha256((ROOT / "skills" / name / "SKILL.md").read_bytes()).hexdigest(), f"{host}/{name}"

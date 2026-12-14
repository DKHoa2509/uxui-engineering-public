"""Story 2.12: the config is the source of Hosts and Channel (FR-8, FR-9; AD-8, AD-9, AD-16, AD-25; LC-11, LC-14).

Post-fix tests (`fixTests` of LC-11): they use flags alpha.1 lacks or import `uxui_cli`. The CLI runs through
`tests.ledger.cli.run_cli`; Release artifacts are fake alpha.1-format ZIPs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip
from uxui_cli.config import DEFAULT_HOSTS, LEGACY_PIN_FIELDS, convert_config, load_schemas
from uxui_cli.hosts import HOST_INSTRUCTION_FILES, HOST_SKILL_DIRS
from uxui_cli.kernel import EXIT_INVALID, Level, Status, reason

ROOT = Path(__file__).resolve().parents[1]
ENTERPRISE = ROOT / "consumers" / "enterprise"
R1, R2, R3 = "4.0.0-alpha.1", "4.0.0-alpha.2", "4.0.0-alpha.3"
CONFIG_REL = "design.config.json"
LOCK_REL = ".uxui/lock.json"
MANIFEST_REL = ".uxui/managed-files.json"
MANAGED_MARKER = "uxui:managed"
HOSTS_KEY = "agentIntegration.hosts"
CHANNEL_KEY = "agentIntegration.channel"


def _env(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    out = json.loads(proc.stdout)
    assert isinstance(out, dict), proc.stdout
    return out


def _ok(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return _env(proc)


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _zip(tmp: Path, version: str) -> tuple[Path, str]:
    return build_fake_consumer_zip(tmp / f"zip-{version}", version)


def _init(project: Path, tmp: Path, *extra: str) -> dict[str, Any]:
    z, sha = _zip(tmp, R1)
    return _ok(run_cli("init", "--project", project, *extra, "--artifact", z, "--sha256", sha, "--apply", "--json"))


def _update(project: Path, tmp: Path, version: str, *extra: str) -> subprocess.CompletedProcess[str]:
    z, sha = _zip(tmp, version)
    return run_cli("update", "--project", project, "--to", version, "--artifact", z, "--sha256", sha, *extra, "--json")


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _host_paths(project: Path, host: str) -> list[str]:
    """Managed entries (files and blocks) of the Ownership manifest that belong to `host`."""
    manifest = _json(project / MANIFEST_REL)
    rels = [*manifest.get("files", {}), *manifest.get("managedBlocks", {})]
    return [r for r in rels if r.startswith(HOST_SKILL_DIRS[host] + "/") or r == HOST_INSTRUCTION_FILES[host]]


def _installed(tmp_path: Path, agents: str = "claude") -> Path:
    project = tmp_path / "repo"
    project.mkdir()
    _init(project, tmp_path, "--agents", agents)
    return project


# --- AC 1: flags on a repo with a config are CONFIG_IS_SOURCE ------------------------------------------------------

def test_story_2_12_kernel_enum_has_config_is_source_and_config_invalid() -> None:
    for code in ("CONFIG_IS_SOURCE", "CONFIG_INVALID"):
        rc = reason(code)
        assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.ERROR, EXIT_INVALID)


@pytest.mark.parametrize(("argv", "keys"), [
    (("init", "--agents", "claude,gemini"), [HOSTS_KEY]),
    (("init", "--channel", "stable"), [CHANNEL_KEY]),
    (("init", "--agents", "claude", "--channel", "dev"), [HOSTS_KEY, CHANNEL_KEY]),
    (("install", "--version", R1, "--agents", "claude"), [HOSTS_KEY]),
    (("update", "--to", R2, "--channel", "preview"), [CHANNEL_KEY]),
])
def test_lc_11_source_flag_on_an_existing_config_names_the_key_and_writes_nothing(
        tmp_path: Path, argv: tuple[str, ...], keys: list[str]) -> None:
    project = _installed(tmp_path)
    before = _tree(project)
    version = R2 if argv[0] == "update" else R1
    z, sha = _zip(tmp_path, version)
    proc = run_cli(*argv, "--project", project, "--artifact", z, "--sha256", sha, "--apply", "--json")
    env = _env(proc)
    assert (proc.returncode, env["status"], env["reasonCode"]) == (EXIT_INVALID, "ERROR", "CONFIG_IS_SOURCE")
    assert env["configKeys"] == keys and all(k in env["error"] for k in keys)
    assert _tree(project) == before


def test_lc_11_init_flags_still_seed_a_fresh_config(tmp_path: Path) -> None:
    project = tmp_path / "repo"
    project.mkdir()
    _init(project, tmp_path, "--agents", "claude,gemini", "--channel", "dev")
    cfg = _json(project / CONFIG_REL)
    assert cfg["agentIntegration"]["hosts"] == ["claude", "gemini"] and cfg["agentIntegration"]["channel"] == "dev"
    assert not set(LEGACY_PIN_FIELDS) & set(cfg)
    assert sorted(_json(project / LOCK_REL)["adapters"]) == ["claude", "gemini"]


# --- AC 2: removing a Host; Channel only from the config ----------------------------------------------------------

def test_lc_11_update_drops_every_managed_entry_of_a_removed_host_and_keeps_the_others(tmp_path: Path) -> None:
    project = _installed(tmp_path, "claude,gemini")
    cfg_path = project / CONFIG_REL
    cfg = _json(cfg_path)
    cfg["agentIntegration"]["hosts"] = ["claude"]
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    edited = cfg_path.read_bytes()
    env = _ok(_update(project, tmp_path, R2, "--apply"))
    assert env["configDiff"] == "" and cfg_path.read_bytes() == edited
    assert _host_paths(project, "gemini") == [] and _host_paths(project, "claude")
    assert not (project / HOST_INSTRUCTION_FILES["gemini"]).exists()
    assert MANAGED_MARKER in (project / HOST_INSTRUCTION_FILES["claude"]).read_text(encoding="utf-8")
    assert sorted(_json(project / LOCK_REL)["adapters"]) == ["claude"]


def test_lc_11_dropped_host_file_keeps_the_user_text_around_the_block(tmp_path: Path) -> None:
    project = _installed(tmp_path, "claude,gemini")
    gemini = project / HOST_INSTRUCTION_FILES["gemini"]
    # LF kept (`newline="\n"`): on Windows text mode would turn the managed block into CRLF, a modified block.
    gemini.write_text("# Mine\n\n" + gemini.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    cfg_path = project / CONFIG_REL
    cfg = _json(cfg_path)
    cfg["agentIntegration"]["hosts"] = ["claude"]
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    _ok(_update(project, tmp_path, R2, "--apply"))
    text = gemini.read_text(encoding="utf-8")
    assert "# Mine" in text and MANAGED_MARKER not in text
    assert _host_paths(project, "gemini") == []


def test_story_2_12_channel_is_read_from_config_and_not_copied_to_the_lock(tmp_path: Path) -> None:
    project = _installed(tmp_path)
    cfg_path = project / CONFIG_REL
    cfg = _json(cfg_path)
    cfg["agentIntegration"]["channel"] = "stable"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    refused = _update(project, tmp_path, R2, "--apply")
    assert refused.returncode != 0 and _env(refused)["reasonCode"] == "CHANNEL_EXCLUDED"
    cfg["agentIntegration"]["channel"] = "dev"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    _ok(_update(project, tmp_path, R2, "--apply"))
    lock = _json(project / LOCK_REL)
    assert lock["channel"] == "preview" and "agentIntegration" not in lock  # the installed Runtime's Channel
    assert _json(cfg_path)["agentIntegration"]["channel"] == "dev"


# --- AC 3: the config is seeded: no write command changes it ------------------------------------------------------

def test_story_2_12_update_rollback_init_uninstall_leave_the_config_byte_identical(tmp_path: Path) -> None:
    project = _installed(tmp_path)
    cfg_path = project / CONFIG_REL
    _ok(_update(project, tmp_path, R2, "--apply"))
    cfg = _json(cfg_path)
    cfg["product"] = "edited-after-backup"
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    edited = cfg_path.read_bytes()
    preview = _ok(run_cli("rollback", "--project", project, "--to", R1, "--json"))
    assert "edited-after-backup" in preview["configDiff"]  # the slot's config is only shown
    _ok(run_cli("rollback", "--project", project, "--to", R1, "--apply", "--json"))
    assert cfg_path.read_bytes() == edited and _json(project / LOCK_REL)["runtimeVersion"] == R1
    _init(project, tmp_path)
    assert cfg_path.read_bytes() == edited
    _ok(run_cli("uninstall", "--project", project, "--apply", "--json"))
    assert cfg_path.read_bytes() == edited


# --- AC 4: alpha.1 forms converted in memory only ------------------------------------------------------------------

def test_story_2_12_convert_config_is_pure_and_drops_the_legacy_pin_fields() -> None:
    v1 = _json(ENTERPRISE / CONFIG_REL)
    src = {**v1, "rulebookVersion": "0.0.1", "packagePath": "elsewhere", "packageManifestSha256": "0" * 64}
    frozen = deepcopy(src)
    out, notes = convert_config(src, schemas=load_schemas())
    assert src == frozen
    assert out["schemaVersion"] == 2 and not set(LEGACY_PIN_FIELDS) & set(out)
    assert out["agentIntegration"]["hosts"] == list(DEFAULT_HOSTS)
    assert any("schemaVersion 1" in n for n in notes)


def test_story_2_12_context_without_a_lock_is_uninitialized_whatever_the_config_pins(tmp_path: Path) -> None:
    project = tmp_path / "repo"
    shutil.copytree(ENTERPRISE, project, ignore=shutil.ignore_patterns("vendor"))
    cfg = _json(project / CONFIG_REL)
    cfg.update(packagePath="vendor/rulebook", packageManifestSha256="0" * 64)
    (project / CONFIG_REL).write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    env = _ok(run_cli("context", "--project", project, "--json"))
    assert env["pinStatus"] == "UNINITIALIZED"
    status = _ok(run_cli("status", "--project", project, "--json"))
    assert status["installedVersion"] is None


# --- AC 6: an alpha.1 schema 1 config ------------------------------------------------------------------------------

def test_lc_11_schema_1_config_keeps_its_bytes_and_default_hosts_until_the_user_sets_them(tmp_path: Path) -> None:
    project = tmp_path / "repo"
    shutil.copytree(ENTERPRISE, project, ignore=shutil.ignore_patterns("vendor"))
    cfg_path = project / CONFIG_REL
    original = cfg_path.read_bytes()
    _init(project, tmp_path)
    assert cfg_path.read_bytes() == original
    assert sorted(_json(project / LOCK_REL)["adapters"]) == sorted(DEFAULT_HOSTS)
    env = _ok(_update(project, tmp_path, R2, "--apply"))
    assert env["filesDeleted"] == [] and cfg_path.read_bytes() == original
    for host in DEFAULT_HOSTS:
        assert _host_paths(project, host), host
    refused = run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json")
    assert refused.returncode == EXIT_INVALID and _env(refused)["configKeys"] == [HOSTS_KEY]
    cfg = _json(cfg_path)
    cfg["agentIntegration"] = {"hosts": ["claude"]}
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    _ok(_update(project, tmp_path, R3, "--apply"))
    assert _host_paths(project, "codex") == [] and _host_paths(project, "gemini") == []
    for host in ("codex", "gemini"):
        f = project / HOST_INSTRUCTION_FILES[host]
        assert not f.exists() or MANAGED_MARKER not in f.read_text(encoding="utf-8")
    assert sorted(_json(project / LOCK_REL)["adapters"]) == ["claude"]

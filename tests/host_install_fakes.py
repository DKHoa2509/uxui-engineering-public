"""Fake Claude Code and Codex CLIs for `tools/host_install_probe.py` tests (Story 8.8).

The probe gives its child a clean env, so each fake's behavior is baked into its own file: `behavior` maps a step
key (`version`, `marketplace-add`, `install`, `list-skills`) to `{"out", "err", "rc", "sleep"}` overrides. Every
call appends `{"argv", "envKeys", "home", "claudeConfigDir", "codexHome", "stdinIsTty"}` to `log`.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

PROBE = Path(__file__).resolve().parents[1] / "tools/host_install_probe.py"
PLUGIN_ID = "uxui-engineering@uxui-engineering-marketplace"
CLAUDE_VERSION, CODEX_VERSION = "2.1.346", "0.177.3"

_COMMON = r'''
import json, os, sys, time
LOG, BEHAVIOR, SKILLS = {log!r}, json.loads({behavior!r}), json.loads({skills!r})
a = sys.argv[1:]
with open(LOG, "a", encoding="utf-8") as f:
    f.write(json.dumps({{"argv": a, "envKeys": sorted(os.environ), "home": os.environ.get("HOME"),
                        "claudeConfigDir": os.environ.get("CLAUDE_CONFIG_DIR"), "codexHome": os.environ.get("CODEX_HOME"),
                        "stdinIsTty": sys.stdin.isatty()}}) + "\n")
def act(key, out):
    b = BEHAVIOR.get(key, {{}})
    time.sleep(b.get("sleep", 0))
    sys.stdout.write(b.get("out", out)); sys.stderr.write(b.get("err", ""))
    sys.exit(b.get("rc", 0))
'''

_CLAUDE = r'''
if a == ["--version"]: act("version", "{version} (Claude Code)\n")
elif a[:3] == ["plugin", "marketplace", "add"]: act("marketplace-add", "Successfully added marketplace\n")
elif a[:2] == ["plugin", "install"]: act("install", "Successfully installed plugin\n")
elif a[:2] == ["plugin", "details"]:
    act("list-skills", "uxui-engineering\n\nComponent inventory\n  Skills (%d)  %s\n  Agents (0)\n" % (len(SKILLS), ", ".join(SKILLS)))
else: act("other", "")
'''

_CODEX = r'''
if a == ["--version"]: act("version", "codex-cli {version}\n")
elif a[:3] == ["plugin", "marketplace", "add"]: act("marketplace-add", "Added marketplace\n")
elif a[:2] == ["plugin", "add"]: act("install", json.dumps({{"pluginId": "{plugin_id}"}}) + "\n")
elif a == ["app-server"]:
    b = BEHAVIOR.get("list-skills", {{}})
    time.sleep(b.get("sleep", 0))
    for line in sys.stdin:
        msg = json.loads(line)
        if msg.get("id") == 1:
            print(json.dumps({{"id": 1, "result": {{"codexHome": os.environ.get("CODEX_HOME")}}}}), flush=True)
        elif msg.get("id") == 2:
            skills = [{{"name": "uxui-engineering:" + n, "pluginId": "{plugin_id}", "enabled": True}} for n in SKILLS]
            skills.append({{"name": "other-skill", "pluginId": None, "enabled": True}})
            print(json.dumps({{"id": 2, "result": {{"data": [{{"cwd": ".", "skills": skills, "errors": []}}]}}}}), flush=True)
            time.sleep(60)
else: act("other", "")
'''


def write_fake(path: Path, host: str, log: Path, skills: list[str], behavior: dict[str, Any] | None = None,
               version: str | None = None) -> Path:
    body = _CLAUDE if host == "claude" else _CODEX
    version = version or (CLAUDE_VERSION if host == "claude" else CODEX_VERSION)
    text = (f"#!{sys.executable}\n" + _COMMON.format(log=str(log), behavior=json.dumps(behavior or {}),
                                                     skills=json.dumps(skills))
            + body.format(version=version, plugin_id=PLUGIN_ID))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


def run_probe(tmp: Path, clis: dict[str, Path], *extra: str, env: dict[str, str] | None = None
              ) -> tuple[subprocess.CompletedProcess[str], dict[str, Any]]:
    out = tmp / "result.json"
    argv = [sys.executable, str(PROBE), "--out", str(out), "--work", str(tmp / "work"),
            "--hosts", ",".join(clis), *[f"--cli={h}={p}" for h, p in clis.items()], *extra]
    proc = subprocess.run(argv, capture_output=True, encoding="utf-8", env=env, timeout=120)
    doc = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {}
    return proc, doc


def calls(log: Path) -> list[dict[str, Any]]:
    return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []

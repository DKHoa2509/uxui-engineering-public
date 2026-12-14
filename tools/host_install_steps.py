"""One step of the Host install probe (Story 8.8, FR-29): run a Host CLI command with stdin closed and a time limit.

Used by `tools/host_install_probe.py`. A step ends `ok`, `failed` (a real error of the adapter or the CLI) or
`not_run` (the environment kept the step from running: CLI missing, login asked, input awaited until the time
limit, network error). Output is kept as a short tail; it never holds a secret because the probe passes no
credential to the child (see `clean_env`).
"""
from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

OK, FAILED, NOT_RUN, SKIPPED = "ok", "failed", "not_run", "skipped"
# Characters of stdout+stderr kept per step in the result file (enough for one error message).
OUTPUT_TAIL_CHARS = 1200
# A non-zero exit whose output matches this asked for a login or a credential. Phrases, not single words: a schema
# error such as "missing field `authentication`" is an adapter defect (`failed`), not a login prompt.
LOGIN_RE = re.compile(r"(not logged in|please (log|sign) ?in|run `?\S+ login|sign in to continue|authentication required|"
                      r"unauthori[sz]ed|invalid api key|missing api key|ANTHROPIC_API_KEY|OPENAI_API_KEY)", re.I)
# A non-zero exit whose output matches this could not reach the network.
NETWORK_RE = re.compile(r"(ENOTFOUND|ECONNREFUSED|ECONNRESET|ETIMEDOUT|EAI_AGAIN|getaddrinfo|could not resolve host|"
                        r"network (is )?unreachable|connection (refused|reset|timed out))", re.I)
# Environment variables copied into the child; everything else (tokens, API keys, CI variables) is dropped.
PASSED_ENV = ("PATH", "LANG", "LC_ALL", "TMPDIR", "SYSTEMROOT")
# Names of Host credentials; the result file records which ones the parent had (names only, never values).
AUTH_ENV_RE = re.compile(r"^(ANTHROPIC_|CLAUDE_CODE_OAUTH|OPENAI_|CODEX_API|AZURE_OPENAI)")


@dataclass
class Step:
    name: str
    argv: list[str]
    outcome: str = SKIPPED
    exitCode: int | None = None
    seconds: float = 0.0
    reason: str | None = None
    output: str = ""
    data: Any = field(default=None, repr=False)

    def report(self) -> dict[str, Any]:
        out = asdict(self)
        out.pop("data")
        return out


def clean_env(home: Path, codex_home: Path) -> dict[str, str]:
    """Child env: temporary `HOME`, `CLAUDE_CONFIG_DIR` under it, `CODEX_HOME`; no credential of the parent."""
    env = {k: os.environ[k] for k in PASSED_ENV if k in os.environ}
    env.update({"HOME": str(home), "CLAUDE_CONFIG_DIR": str(home / ".claude"), "CODEX_HOME": str(codex_home)})
    return env


def parent_auth_env_names() -> list[str]:
    return sorted(k for k in os.environ if AUTH_ENV_RE.match(k))


def _tail(text: str) -> str:
    return text[-OUTPUT_TAIL_CHARS:]


def classify_failure(exit_code: int, output: str) -> tuple[str, str]:
    """(outcome, reason) of a step that exited `exit_code` != 0."""
    if LOGIN_RE.search(output):
        return NOT_RUN, f"login or credential required (exit {exit_code})"
    if NETWORK_RE.search(output):
        return NOT_RUN, f"network error (exit {exit_code})"
    return FAILED, f"exit {exit_code}"


def run_step(step: Step, *, env: dict[str, str], cwd: Path, timeout: float) -> Step:
    """Run `step.argv` with stdin closed; fill outcome, exit code, seconds, reason and output tail."""
    start = time.monotonic()
    try:
        proc = subprocess.run(step.argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except FileNotFoundError:
        step.outcome, step.reason = NOT_RUN, f"CLI not found: {step.argv[0]}"
        return step
    except subprocess.TimeoutExpired as e:
        step.seconds = round(time.monotonic() - start, 2)
        step.outcome = NOT_RUN
        step.reason = f"no exit within {timeout:g}s with stdin closed (waiting for input or the network)"
        step.output = _tail(_text(e.stdout) + _text(e.stderr))
        return step
    step.seconds = round(time.monotonic() - start, 2)
    step.exitCode, step.output = proc.returncode, _tail(proc.stdout + proc.stderr)
    if proc.returncode == 0:
        step.outcome, step.data = OK, proc.stdout
    else:
        step.outcome, step.reason = classify_failure(proc.returncode, proc.stdout + proc.stderr)
    return step


def _text(raw: bytes | str | None) -> str:
    if raw is None:
        return ""
    return raw if isinstance(raw, str) else raw.decode("utf-8", "replace")


def _pump(stream: Any, lines: "queue.Queue[str | None]") -> None:
    for line in stream:
        lines.put(line)
    lines.put(None)


def run_jsonrpc_step(step: Step, messages: list[dict[str, Any]], answer_id: int, *, env: dict[str, str], cwd: Path,
                     timeout: float) -> Step:
    """Send JSON-RPC `messages` (one per line) to `step.argv`, wait for the reply with `answer_id`.

    The server stays open until the reply arrives (closing stdin first ends it before it answers); the reply's
    `result` goes to `step.data`. No reply within `timeout` → `not_run`; an `error` reply or an early exit → `failed`.
    """
    start = time.monotonic()
    try:
        proc = subprocess.Popen(step.argv, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        step.outcome, step.reason = NOT_RUN, f"CLI not found: {step.argv[0]}"
        return step
    lines: queue.Queue[str | None] = queue.Queue()
    threading.Thread(target=_pump, args=(proc.stdout, lines), daemon=True).start()
    try:
        assert proc.stdin is not None
        proc.stdin.write("".join(json.dumps(m) + "\n" for m in messages))
        proc.stdin.flush()
        _await_reply(step, lines, answer_id, start + timeout)
    except BrokenPipeError:
        step.outcome, step.reason = FAILED, "server closed its input before the request was sent"
    finally:
        proc.kill()
        _, err = proc.communicate()
        step.seconds = round(time.monotonic() - start, 2)
        step.exitCode = proc.returncode
        if step.outcome != OK:
            step.output = _tail(step.output + err)
            if step.outcome == FAILED and step.reason and not step.reason.startswith("JSON-RPC"):
                step.outcome, step.reason = _reclassify(step.reason, step.output)
    return step


def _reclassify(reason: str, output: str) -> tuple[str, str]:
    if LOGIN_RE.search(output):
        return NOT_RUN, f"login or credential required ({reason})"
    if NETWORK_RE.search(output):
        return NOT_RUN, f"network error ({reason})"
    return FAILED, reason


def _await_reply(step: Step, lines: "queue.Queue[str | None]", answer_id: int, deadline: float) -> None:
    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            step.outcome, step.reason = NOT_RUN, "no JSON-RPC reply within the time limit"
            return
        try:
            line = lines.get(timeout=left)
        except queue.Empty:
            continue
        if line is None:
            step.outcome, step.reason = FAILED, "server exited before replying"
            return
        try:
            msg = json.loads(line)
        except ValueError:
            step.output = _tail(step.output + line)
            continue
        if isinstance(msg, dict) and msg.get("id") == answer_id:
            if "error" in msg:
                step.outcome, step.reason = FAILED, f"JSON-RPC error {msg['error']}"
                step.output = _tail(json.dumps(msg["error"]))
            else:
                step.outcome, step.data = OK, msg.get("result")
            return

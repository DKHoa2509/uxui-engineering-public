"""Story 8.6 review fix (AD-2): `bin/uxui.cmd` starts nothing a repo can plant.

cmd.exe looks for a bare command in the current directory before PATH, so the `.cmd` part of the launcher may only
use cmd.exe built-ins and quoted absolute paths held in its own variables: Windows PowerShell by absolute path under
`%SystemRoot%`, then the CLI PowerShell resolved, checked again (absolute drive path, exists, not under the current
directory). Text checks: no Windows runner here.
"""
from __future__ import annotations

import re

from tests.cli_resolution_fixtures import launcher_path
from uxui_cli.hosts import LAUNCHER_EXIT, PS_BEGIN, PS_EXE

CMD_BUILTINS = {"@echo", "echo", "setlocal", "set", "if", "for", "call", "exit", "rem"}
# Quoted variables the `.cmd` may start: PowerShell (absolute, under %SystemRoot%) and the checked CLI.
STARTABLE = ('"%UXUI_PS%"', '"%UXUI_RESOLVED%"')


def _cmd_part() -> list[str]:
    text = (launcher_path().parent / "uxui.cmd").read_text(encoding="utf-8")
    return text.split(PS_BEGIN + "\n", 1)[0].splitlines()


def test_story_8_6_cmd_launcher_calls_powershell_by_absolute_path() -> None:
    lines = _cmd_part()
    assert PS_EXE == r"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
    assert f'set "UXUI_PS={PS_EXE}"' in lines
    assert any(ln.startswith('if not exist "%UXUI_PS%" (') and f"exit /b {LAUNCHER_EXIT})" in ln for ln in lines)
    runs = [ln for ln in lines if ln.startswith("for /f")]
    assert len(runs) == 1 and '(`""%UXUI_PS%" -NoProfile' in runs[0], runs
    assert not re.search(r"(?<![\\%\w])powershell(\.exe)?\s", " ".join(ln for ln in lines if not ln.startswith("REM")))


def test_story_8_6_cmd_launcher_never_searches_the_current_directory() -> None:
    lines = _cmd_part()
    code = [ln for ln in lines if not ln.upper().startswith("REM ")]
    set_at = code.index('set "NoDefaultCurrentDirectoryInExePath=1"')
    assert code[:set_at] == ["@echo off", "setlocal"], code[:set_at]
    for ln in code:
        first = ln.split()[0]
        assert first.lower() in CMD_BUILTINS or first.startswith(STARTABLE), ln
    for ln in code:  # every `(` block runs only built-ins
        for block in re.findall(r"\((echo [^)]*?)\)$", ln):
            assert block.split("&")[-1].strip().startswith("exit /b"), ln


def test_story_8_6_cmd_launcher_checks_the_resolved_path_before_running_it() -> None:
    code = _cmd_part()
    run_at = code.index('"%UXUI_RESOLVED%" %*')
    guards = code[:run_at]
    assert any('"%UXUI_RESOLVED:~1,2%"==":\\"' in ln for ln in guards), "absolute drive path check"
    assert any(ln.startswith('if not exist "%UXUI_RESOLVED%"') for ln in guards), "exists check"
    assert 'call set "UXUI_REST=%%UXUI_RESOLVED:%CD%\\=%%"' in guards, "not under the current directory"
    assert any(ln.startswith('if /i not "%UXUI_REST%"=="%UXUI_RESOLVED%"') for ln in guards)

"""Plan of alpha.13, items 4a and 4i: each browser probe is one `.js` file its guide links to, the four files ship in the
Runtime as page scripts and nothing else does, and the sizes are written in `testing/test-matrix.md` only.
What the probes measure is checked in three engines by the `phone-probe` job (`tools/*_probe_check.py`)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from uxui_cli.kernel import VERSION
from uxui_cli.release import RUNTIME_PAGE_SCRIPTS, build_runtime_tree, populate_distribution, runtime_code_files

ROOT = Path(__file__).resolve().parents[1]
BASE = "testing/probe-base.js"
PROBES = {"phone": "uxuiPhone", "density": "uxuiDensity", "focus": "uxuiFocus"}
MAX_LINES = 300
SIZE = r"\d+×\d+"


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_the_page_scripts_are_the_probe_files_of_the_repository() -> None:
    assert RUNTIME_PAGE_SCRIPTS == {p.relative_to(ROOT).as_posix() for p in (ROOT / "testing").glob("*.js")}
    assert RUNTIME_PAGE_SCRIPTS == {BASE, *(f"testing/{name}-probe.js" for name in PROBES)}


@pytest.mark.parametrize("rel", sorted(RUNTIME_PAGE_SCRIPTS))
def test_a_probe_file_stays_small_and_says_what_it_is(rel: str) -> None:
    text = _read(rel)
    assert len(text.splitlines()) <= MAX_LINES
    assert text.startswith("/* ")


@pytest.mark.parametrize(("name", "api"), PROBES.items())
def test_a_guide_links_to_its_code_and_holds_no_copy(name: str, api: str) -> None:
    guide, code = _read(f"testing/{name}-probe.md"), _read(f"testing/{name}-probe.js")
    assert f"]({name}-probe.js)" in guide and "](probe-base.js)" in guide and "page.evaluate(" in guide
    assert f"window.{api} = " not in guide and f"window.{api} = " in code
    [functions] = re.findall(r"\n  return \{ (.+) \};\n\}\)\(\);\n$", code)
    assert [f for f in functions.split(", ") if f"{api}.{f}" not in guide and f"`{f}()`" not in guide] == []


def test_only_the_probes_ship_as_code_and_never_executable(tmp_path: Path) -> None:
    tree = build_runtime_tree(ROOT, tmp_path / "runtime")
    assert all((tree / rel).read_bytes() == (ROOT / rel).read_bytes() for rel in RUNTIME_PAGE_SCRIPTS)
    assert runtime_code_files(tree) == []
    (tree / "testing/other.js").write_text("x", encoding="utf-8")
    (tree / "core/focus-probe.js").write_text("x", encoding="utf-8")
    assert runtime_code_files(tree) == ["core/focus-probe.js", "testing/other.js"]


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX execute bits")
def test_a_probe_with_an_execute_bit_is_refused(tmp_path: Path) -> None:
    tree = build_runtime_tree(ROOT, tmp_path / "runtime")
    (tree / BASE).chmod(0o755)
    assert runtime_code_files(tree) == [BASE]


def test_another_script_beside_the_probes_does_not_ship(tmp_path: Path) -> None:
    source = tmp_path / "source"
    (source / "testing").mkdir(parents=True)
    for name in ("phone-probe.js", "phone-probe.mjs", "helper.js"):
        (source / "testing" / name).write_text("x\n", encoding="utf-8")
    out = populate_distribution(source, tmp_path / "out", kind="consumer", version=VERSION)
    assert [p.name for p in (out / "testing").iterdir()] == ["phone-probe.js"]


def test_the_sizes_are_written_in_the_matrix_only() -> None:
    table = re.findall(rf"^\| ({SIZE}) \| (cảm ứng|chuột) \| ([x–]) \| ([x–]) \| ([x–]) \| (\d+|–) \|$", _read("testing/test-matrix.md"), re.M)
    assert ("1024×768", "cảm ứng") in {row[:2] for row in table}
    assert all(any(row[column] == "x" for row in table) for column in (2, 3, 4))
    for name in PROBES:
        guide = _read(f"testing/{name}-probe.md")
        assert "](test-matrix.md#cỡ-màn-của-các-bộ-đo)" in guide
        assert set(re.findall(SIZE, guide)) <= {row[0] for row in table}


def test_ci_runs_every_probe_in_three_engines() -> None:
    workflow = _read(".github/workflows/verify.yml")
    assert "playwright install --with-deps chromium firefox webkit" in workflow
    for name in PROBES:
        assert f'python tools/{name}_probe_check.py --fixtures "$RUNNER_TEMP/consumers"' in workflow
        assert f'PROBE = "testing/{name}-probe.js"' in _read(f"tools/{name}_probe_check.py")
    assert 'ENGINES = ("chromium", "firefox", "webkit")' in _read("tools/probe_page.py")

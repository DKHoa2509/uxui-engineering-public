"""Story 6.7 security follow-up (AD-2, AD-5, AD-11): the static config reader stays inside the project and bounded.

- A Tailwind config candidate that is a symlink (to a file outside the project or inside it), or larger than the read
  cap, is refused: listed in `tailwindUnresolved` with the reason, and a file using a theme class has the Check
  `NOT_RUN` (`TAILWIND_CONFIG_UNRESOLVED`): the run is `PARTIAL`, never `PASS`, never silently ignored. Story 6.9b:
  a symlinked candidate is also a file the sweep refuses (`notRunFiles`, `SOURCE_FILE_REFUSED`).
- Exponential `+` of strings and exponential object fan-out end fast as `evaluation budget exceeded` (`PARTIAL`).
Module name starts with `test_verify`: `exec_guard` blocks every process but `git` (AD-2).
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import ModuleReader, build_theme, scope_tailwind
from uxui_cli.verify import TAILWIND_BUDGET_REASON as BUDGET_REASON
from uxui_cli.verify import TAILWIND_KEY_TOO_LONG_REASON as KEY_TOO_LONG_REASON
from uxui_cli.verify import TAILWIND_MAX_KEY_LENGTH as MAX_KEY_LENGTH
from uxui_cli.verify import TAILWIND_MAX_TOTAL_SIZE as MAX_TOTAL_SIZE
from uxui_cli.verify import TAILWIND_OUTSIDE_REASON as OUTSIDE_REASON
from uxui_cli.verify import TAILWIND_SPREAD_KEY as SPREAD_KEY
from uxui_cli.verify import TAILWIND_SYMLINK_REASON as SYMLINK_REASON
from uxui_cli.verify import TailwindBudget as Budget
from uxui_cli.verify import TailwindBudgetExceeded as BudgetExceeded
from uxui_cli.verify import TailwindJsModule as JsModule
from uxui_cli.verify import TailwindUnread as Unread
from uxui_cli.verify import read_tailwind_candidate as read_candidate
from uxui_cli.verify import tailwind_config_layers as config_layers

CONFIG_UNRESOLVED = "TAILWIND_CONFIG_UNRESOLVED"
# Story 6.9b follow-up: `raw-literal-sweep` refuses the same symlink (one safe reader): the file is `NOT_RUN` too.
SWEEP_REFUSED = ("SOURCE_FILE_REFUSED",)
OUTSIDE_CONFIG = "module.exports = { theme: { extend: { colors: { primary: 'var(--ds-semantic-color-text-link)' } } } };\n"
USES_THEME = 'export const A = () => <div className="bg-primary" />;\n'
# Read cap of `tailwind_config.run_setup.MAX_CONFIG_BYTES` (1 MiB), passed by one byte.
OVER_CAP_BYTES = 1024 * 1024 + 1
# A run of the exponential configs below must end well within this (seconds); unbounded, they never end.
FAST_SECONDS = 20
# Doublings that stay within the depth bound (`js_values.MAX_DEPTH`, about two levels per binding); 256 characters
# doubled 13 times is 2 MiB of text or 8192 entries of 256: past the value size budget (1 000 000). A longer chain
# stops earlier, at the depth bound (also `NOT_RUN`).
DOUBLINGS = 14
SEED_TEXT = "x" * 256
LONG_CHAIN = 60
# `theme_build.MAX_UNRESOLVED_PARTS` (200) plus its one "list capped" entry.
MAX_LISTED_PARTS = 201


def _partial_with(env: dict[str, Any], reason: str, codes: tuple[str, ...] = ()) -> list[dict[str, Any]]:
    assert (env["status"], env["exitCode"]) == ("PARTIAL", 0), env["status"]
    assert env["reasonCodes"] == [*codes, CONFIG_UNRESOLVED] and env["issues"] == []
    return [u for u in env["tailwindUnresolved"] if reason in u["reason"]]


def test_symlinked_config_outside_the_project_is_refused(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    outside = tmp_path / "outside.js"
    outside.write_text(OUTSIDE_CONFIG, encoding="utf-8")
    repo = _project(enterprise, tmp_path, {"src/a.tsx": USES_THEME})
    (repo / "tailwind.config.js").symlink_to(outside)
    env, _ = _verify(repo)
    assert [(u["file"], u["keyPath"]) for u in _partial_with(env, "refused", SWEEP_REFUSED)] == [
        ("tailwind.config.js", "")]
    assert [n["file"] for n in env["notRunFiles"]] == ["tailwind.config.js"]


def test_config_reference_to_a_symlink_is_refused(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/a.tsx": USES_THEME, "src/tw.css": '@config "../tw/linked.js";\n',
                                           "real.js": OUTSIDE_CONFIG})
    (repo / "tw").mkdir()
    (repo / "tw" / "linked.js").symlink_to(repo / "real.js")  # inside the project, still a symlink
    env, _ = _verify(repo)
    assert [u["file"] for u in _partial_with(env, "symlink", SWEEP_REFUSED)] == ["tw/linked.js"]
    assert [n["file"] for n in env["notRunFiles"]] == ["tw/linked.js"]


def test_config_over_the_read_cap_is_refused(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    big = OUTSIDE_CONFIG + "//" + "x" * OVER_CAP_BYTES + "\n"
    env, _ = _verify(_project(enterprise, tmp_path, {"tailwind.config.js": big, "src/a.tsx": USES_THEME}))
    assert [u["file"] for u in _partial_with(env, "larger than")] == ["tailwind.config.js"]


def _doubling(step: str, seed: str, colors: str, count: int = DOUBLINGS) -> str:
    """`v0 = seed`, `v<i> = step(v<i-1>)` for `count` steps; the theme colors are `colors` of the last."""
    last = f"v{count - 1}"
    lines = [f"const v0 = {seed};"] + [f"const v{i} = {step.format(p=f'v{i - 1}')};" for i in range(1, count)]
    return "\n".join(lines) + "\nmodule.exports = { theme: { extend: { colors: " + colors.format(last=last) + " } } };\n"


def test_exponential_string_concat_ends_fast_as_budget_exceeded(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = _doubling("{p} + {p}", f"'{SEED_TEXT}'", "{{ primary: {last} }}")
    started = time.monotonic()
    env, _ = _verify(_project(enterprise, tmp_path, {"tailwind.config.js": config, "src/a.tsx": USES_THEME}))
    assert time.monotonic() - started < FAST_SECONDS
    assert _partial_with(env, "evaluation budget exceeded")


def test_exponential_object_fan_out_ends_fast_as_budget_exceeded(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = _doubling("{{ a: {p}, b: {p} }}", f"{{ c: '{SEED_TEXT}' }}", "{last}")
    started = time.monotonic()
    env, _ = _verify(_project(enterprise, tmp_path, {"tailwind.config.js": config, "src/a.tsx": USES_THEME}))
    assert time.monotonic() - started < FAST_SECONDS
    assert _partial_with(env, "evaluation budget exceeded")


def test_long_fan_out_chain_ends_fast_with_a_capped_list(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = _doubling("{{ a: {p}, b: {p} }}", "{ c: 'var(--x)' }", "{last}", LONG_CHAIN)
    started = time.monotonic()
    env, _ = _verify(_project(enterprise, tmp_path, {"tailwind.config.js": config, "src/a.tsx": USES_THEME}))
    assert time.monotonic() - started < FAST_SECONDS
    assert _partial_with(env, "nesting too deep")
    assert len(env["tailwindUnresolved"]) <= MAX_LISTED_PARTS


# Copies of one large string: each within `MAX_VALUE_SIZE`, together far past `budget.MAX_TOTAL_SIZE` (8 000 000).
LARGE_DOUBLINGS = 12  # 256 * 2**11 = 524 288 characters
COPIES = 64


def _no_import(importer: str, spec: str, name: str) -> Any:
    raise AssertionError(f"no import expected: {importer} {spec} {name}")


def test_many_copies_of_a_large_string_stop_at_the_total_budget() -> None:
    lines = [f"const w{i} = v{LARGE_DOUBLINGS - 1} + '{i}';" for i in range(COPIES)]
    source = _doubling("{p} + {p}", f"'{SEED_TEXT}'", "{{}}", LARGE_DOUBLINGS) + "\n".join(lines) + "\n"
    module = JsModule(source, "tailwind.config.js", _no_import)
    values = [module.value(module.bindings[f"w{i}"]) for i in range(COPIES)]
    assert module.budget.spent <= MAX_TOTAL_SIZE
    assert isinstance(values[-1], Unread) and values[-1].reason == BUDGET_REASON


def test_many_spread_copies_of_a_large_object_stop_at_the_total_budget() -> None:
    keys = ", ".join(f"k{i}: 1" for i in range(20_000))
    lines = [f"const big = {{ {keys} }};"] + [f"const c{i} = {{ ...big, x{i}: 1 }};" for i in range(COPIES * 8)]
    module = JsModule("\n".join(lines) + "\n", "tailwind.config.js", _no_import)
    last = [module.value(module.bindings[f"c{i}"]) for i in range(COPIES * 8)][-1]
    assert module.budget.spent <= MAX_TOTAL_SIZE
    assert isinstance(last, dict) and last[SPREAD_KEY][0].reason == BUDGET_REASON


def test_config_reached_through_a_symlinked_folder_is_refused(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/a.tsx": USES_THEME, "src/tw.css": '@config "../tw/real.js";\n',
                                           "real/real.js": OUTSIDE_CONFIG})
    (repo / "tw").symlink_to(repo / "real", target_is_directory=True)  # the file is regular, its folder a symlink
    env, _ = _verify(repo)
    # Not listed as a project file (the listing never enters a symlinked folder), so never read: still listed, NOT_RUN.
    assert [u["reason"] for u in _partial_with(env, "tw/real.js")] == ["config file not found: tw/real.js"]


def test_read_through_a_symlinked_folder_is_refused(tmp_path: Path) -> None:
    root = (tmp_path / "repo").resolve()
    (root / "real").mkdir(parents=True)
    # The reader decodes raw bytes without universal-newline conversion.
    config = root / "real" / "tailwind.config.js"
    config.write_bytes(OUTSIDE_CONFIG.encode("utf-8"))
    (root / "tw").symlink_to(root / "real", target_is_directory=True)
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "tailwind.config.js").write_bytes(OUTSIDE_CONFIG.encode("utf-8"))
    (root / "ext").symlink_to(tmp_path / "out", target_is_directory=True)
    refused: dict[str, str] = {}
    assert read_candidate(root, None, "tw/tailwind.config.js", refused) is None
    assert read_candidate(root, None, "ext/tailwind.config.js", refused) is None
    assert read_candidate(root, None, "real/tailwind.config.js", refused) == OUTSIDE_CONFIG
    crlf = OUTSIDE_CONFIG.replace("\n", "\r\n")
    config.write_bytes(crlf.encode("utf-8"))
    assert read_candidate(root, None, "real/tailwind.config.js", refused) == crlf
    assert refused == {"tw/tailwind.config.js": SYMLINK_REASON, "ext/tailwind.config.js": OUTSIDE_REASON}


def test_fifo_candidate_is_not_read_and_does_not_block(tmp_path: Path) -> None:
    if not hasattr(os, "mkfifo"):
        pytest.skip("no FIFOs on this platform")
    os.mkfifo(tmp_path / "tailwind.config.js")
    refused: dict[str, str] = {}
    assert read_candidate(tmp_path.resolve(), None, "tailwind.config.js", refused) is None


# Keys of the largest allowed length, doubled: about 2**KEY_LEVELS names of KEY_LEVELS keys each, far past
# `MAX_TOTAL_SIZE` once joined (theme names, key paths), while the value itself stays small (shared parts).
KEY_LEVELS = 12


def _key_fan_out(leaf: Any) -> dict[str, Any]:
    tree: Any = leaf
    for level in range(KEY_LEVELS):
        stem = f"{level}".ljust(MAX_KEY_LENGTH - 1, "k")
        tree = {stem + "a": tree, stem + "b": tree}
    return tree


def test_object_key_over_the_length_cap_is_not_read(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    long_key = "p" * (MAX_KEY_LENGTH + 1)
    config = f"module.exports = {{ theme: {{ extend: {{ colors: {{ {long_key}: 'var(--x)' }} }} }} }};\n"
    env, _ = _verify(_project(enterprise, tmp_path, {"tailwind.config.js": config, "src/a.tsx": USES_THEME}))
    assert [u["keyPath"] for u in _partial_with(env, KEY_TOO_LONG_REASON)] == ["theme.extend.colors"]


def test_long_key_fan_out_names_stop_at_the_total_budget() -> None:
    with pytest.raises(BudgetExceeded):
        build_theme([{"theme": {"colors": _key_fan_out("#fff")}}], 3, "t", Budget())


def test_long_key_fan_out_paths_stop_at_the_total_budget() -> None:
    out: list[Any] = []
    with pytest.raises(BudgetExceeded):
        config_layers({"theme": {"colors": _key_fan_out("#fff")}}, "t.js", out, Budget())  # walked for unread parts


def test_candidate_past_the_budget_is_one_unresolved_part_for_both_sections() -> None:
    files = {"tailwind.config.js": "module.exports = { theme: { extend: { colors: { primary: '#fff' } } } };\n"}
    reader = ModuleReader(frozenset(files), files.get, [])
    reader.budget.spent = MAX_TOTAL_SIZE  # the run's budget is used up before the theme names are built
    scope = scope_tailwind(["."], [], frozenset(files), reader)
    assert [(p.file, p.key_path, p.reason) for p in scope.unresolved] == [("tailwind.config.js", "", BUDGET_REASON)]
    assert scope.kinds == frozenset({"color", "length"})

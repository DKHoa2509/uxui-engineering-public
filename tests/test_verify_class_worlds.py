"""Plan alpha.13, 2a and 2c: contrast of classes that depend on a condition, and classes of CSS modules."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from tests.test_verify_use_contrast import _bridged, _of
from uxui_cli.verify import CLASS_CONTRAST_CHECK_ID

SAME = "bg-foreground text-foreground"  # one color on itself: ratio 1 in every theme
GOOD, INVERSE = "bg-background text-foreground", "bg-foreground text-background"


def _use(decl: str, value: str, inner: str = "x") -> str:
    return f"{decl}\nexport const A = ({{ k, on, up }}) => <p className={{{value}}}>{inner}</p>;\n"


@pytest.mark.parametrize(("decl", "value", "issues"), [
    # The text of one entry is never on the background of another.
    (f"const T = {{ a: '{GOOD}', b: '{INVERSE}' }};", "T[k]", 0),
    (f"const T = {{ a: '{GOOD}', b: '{SAME}' }};", "T[k]", 1),
    ("const T = { a: 'bg-foreground', b: 'bg-background' };", "cn('text-foreground', T[k])", 1),
    # Equal conditions choose together.
    ("", "cn(on ? 'bg-foreground' : 'bg-background', on ? 'text-background' : 'text-foreground')", 0),
    ("", "cn(on ? 'bg-foreground' : 'bg-background', on ? 'text-foreground' : 'text-background')", 2),
    ("", f"on ? '{SAME}' : '{GOOD}'", 1),
])
def test_only_classes_that_are_there_together_pair(enterprise: Path, tmp_path: Path, decl: str,  # noqa: F811
                                                   value: str, issues: int) -> None:
    env, _ = _verify(_bridged(enterprise, tmp_path, {"src/A.tsx": _use(decl, value)}))
    assert len(_of(env, CLASS_CONTRAST_CHECK_ID)) == issues
    assert env["contrastDiagnostics"]["total"] == 0


@pytest.mark.parametrize("value", [
    "cn(on ? 'bg-foreground' : 'bg-background', up ? 'text-background' : 'text-foreground')",
    "cn(" + ", ".join(f"c{i} ? 'bg-foreground' : 'text-foreground'" for i in range(7)) + ")",
])
def test_two_free_conditions_are_not_decided(enterprise: Path, tmp_path: Path, value: str) -> None:  # noqa: F811
    env, _ = _verify(_bridged(enterprise, tmp_path, {"src/A.tsx": _use("", value)}))
    assert _of(env, CLASS_CONTRAST_CHECK_ID) == []
    assert {c["cause"] for c in env["contrastDiagnostics"]["byCause"]} == {"mixed-choices"}


def test_a_background_behind_that_is_one_of_several_is_not_decided(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    decl = "const T = { a: 'bg-foreground', b: 'bg-background' };"
    env, _ = _verify(_bridged(enterprise, tmp_path, {
        "src/A.tsx": _use(decl, "T[k]", "<b className=\"text-foreground\">x</b>")}))
    assert _of(env, CLASS_CONTRAST_CHECK_ID) == []
    assert env["contrastDiagnostics"]["total"] == 1


def test_what_is_wrong_with_a_constant_is_told_once(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    uses = "".join("<p className={C} />" for _ in range(5))
    env, _ = _verify(_project(enterprise, tmp_path, {
        "src/A.tsx": f"const C = 'text-[#123456]';\nexport const A = () => <>{uses}</>;\n"}))
    assert [(i["file"], i["line"]) for i in env["issues"]] == [("src/A.tsx", 1)]


MODULE = "import s from '{}';\nexport const A = () => <p className={{s.title}} />;\n"
CSS = ".title { opacity: 1; }\n"


@pytest.mark.parametrize(("files", "status"), [
    ({"src/A.tsx": MODULE.format("./a.module.css"), "src/a.module.css": CSS}, "PASS"),
    ({"src/x/A.tsx": MODULE.format("../a.module.css"), "src/a.module.css": CSS}, "PASS"),
    ({"src/A.tsx": MODULE.format("@/a.module.css"), "src/a.module.css": CSS,
      "tsconfig.json": '{"compilerOptions": {"paths": {"@/*": ["./src/*"]}}}'}, "PASS"),
    ({"src/A.tsx": MODULE.format("@/a.module.css"), "src/a.module.css": CSS}, "PARTIAL"),  # no such alias
    ({"src/A.tsx": MODULE.format("./b.module.css"), "src/a.module.css": CSS}, "PARTIAL"),  # no such file
    ({"src/A.tsx": MODULE.format("pkg/a.module.css"), "src/a.module.css": CSS}, "PARTIAL"),  # of a package
    ({"src/A.tsx": MODULE.format("./a.css"), "src/a.css": CSS}, "PARTIAL"),  # no CSS module
])
def test_a_class_of_a_module_of_the_project_is_no_gap(enterprise: Path, tmp_path: Path, files: dict[str, str],  # noqa: F811
                                                      status: str) -> None:
    env: dict[str, Any] = _verify(_project(enterprise, tmp_path, files))[0]
    assert (env["status"], env["issues"]) == (status, [])


def test_the_module_itself_is_checked(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _verify(_project(enterprise, tmp_path, {"src/A.tsx": MODULE.format("./a.module.css"),
                                                  "src/a.module.css": ".title { color: #123456; }\n"}))[0]
    assert (env["status"], [i["file"] for i in env["issues"]]) == ("FAIL", ["src/a.module.css"])


def test_a_file_full_of_module_names_ends_fast(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    start = time.perf_counter()
    _verify(_project(enterprise, tmp_path, {"src/a.ts": "export const a = '" + "x.module.css?" * 60_000 + "';\n"}))
    assert time.perf_counter() - start < 20

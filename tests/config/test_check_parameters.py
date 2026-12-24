"""Story 5.5 (FR-54; AD-5, AD-9, AD-10): `checks.<checkId>` declarations and Check parameter directions.

- `enabled: false` needs `reason` and `replacedBy` (root and `scopes[i]`); `config.disabled_checks` merges both.
- Every parameter declares a stricter direction; a looser value than the Framework default is `CONFIG_INVALID` naming
  its JSON Pointer and the default, at the root and in `scopes[i]` (every config, `--config` files included, goes
  through `config.check_config`). R2 Checks have no parameter yet: the direction cases use a schema with three
  synthetic parameters, and the real-Check loop asserts there is none to cover (TR-14 narrowed, see the ledger).
- No Check module holds a numeric threshold literal (AST).
A test named `test_ac_*` covers the acceptance criterion its name gives.
"""
from __future__ import annotations

import ast
import copy
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import DIRECTION, KIND, WHY, alpha1_config, schema_keys
from uxui_cli.config import (CONFIG_KEY_DEFAULTS, DisabledCheck, check_config, config_load_errors, convert_config,
                             disabled_checks, load_schema)
from uxui_cli.kernel import UxuiError
from uxui_cli.verify import VERIFY_CHECKS

ROOT = Path(__file__).resolve().parents[2]
VERIFY_DIR = ROOT / "uxui_cli" / "verify"
CSS, HTML = "css-design-values", "html-document"
IMG_ALT, CLICK = "img-alt", "click-non-interactive"  # Story 6.5: no parameter either
SWEEP = "raw-literal-sweep"  # Story 6.9b: no parameter either
CLASS_CONTRAST, DECLARATION_CONTRAST = "class-contrast", "declaration-contrast"  # Story 7.3b: read `minimum` only
# alpha.11 and after: no parameter either
PHONE = ("viewport-height", "select-appearance", "control-name", "hover-action", "hidden-text-room")
OFF = {"enabled": False, "reason": "covered by the repo's ESLint rule", "replacedBy": "pnpm lint"}
DECLARATION_KEYS = {"enabled", "reason", "replacedBy"}  # the keys of `checks.<checkId>` that are not parameters
# Story 7.3a (FR-57): the one parameter, the contrast threshold (`x-uxui-direction` min; read by contrast Checks only).
CONTRAST_PARAMETER = "minimum"
# Synthetic parameters of `checks.<checkId>` (name, schema, Framework default, looser value, stricter value).
SYNTHETIC = (("maxNesting", {"type": "integer", DIRECTION: "max"}, 3, 4, 2),
             ("minContrast", {"type": "number", DIRECTION: "min"}, 4.5, 4.4, 7.0),
             ("allowedUnits", {"type": "array", "items": {"type": "string"}, DIRECTION: "subset"},
              ["rem", "px"], ["rem", "px", "vw"], ["rem"]))
ORDERING = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
THRESHOLD_NAME_PARTS = ("MAX", "MIN", "LIMIT", "THRESHOLD")


def _v2(**extra: Any) -> dict[str, Any]:
    return {**convert_config(alpha1_config())[0], **extra}


def _scoped(checks: dict[str, Any], *, root: dict[str, Any] | None = None) -> dict[str, Any]:
    return _v2(profiles=[], checks=root or {}, scopes=[{"name": "web", "sourceRoots": ["src"]},
                                                     {"name": "admin", "sourceRoots": ["admin"], "checks": checks}])


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    return load_schema(2)


def test_ac_disabled_checks_merge_root_and_app_scope_per_check_id() -> None:
    cfg = _scoped({CSS: {"enabled": True}, HTML: OFF}, root={CSS: OFF})
    off = DisabledCheck(CSS, OFF["reason"], OFF["replacedBy"])
    assert disabled_checks(check_config(cfg)) == {"web": (off,), "admin": (DisabledCheck(HTML, off.reason, off.replaced_by),)}


@pytest.mark.parametrize("missing", ["reason", "replacedBy"])
def test_ac_enabled_false_without_reason_or_gate_is_config_invalid(missing: str) -> None:
    decl = {k: v for k, v in OFF.items() if k != missing}
    for cfg, pointer in ((_v2(checks={CSS: decl}), f"/checks/{CSS}/{missing}"),
                         (_scoped({CSS: decl}), f"/scopes/1/checks/{CSS}/{missing}")):
        with pytest.raises(UxuiError) as info:
            check_config(cfg)
        assert info.value.reason_code == "CONFIG_INVALID" and info.value.fields["configPaths"] == [pointer]
    assert check_config(_v2(checks={CSS: {"enabled": True}}))  # only a disabled Check needs them


def test_ac_app_scope_checks_schema_is_the_root_checks_schema(schema: dict[str, Any]) -> None:
    def strip(node: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in node.items() if k != WHY}
    scoped = schema["properties"]["scopes"]["items"]["properties"]["checks"]
    assert strip(scoped) == strip(schema["properties"]["checks"])


def test_ac_direction_walker_fails_on_a_parameter_without_direction(schema: dict[str, Any]) -> None:
    broken = copy.deepcopy(schema)
    jsx = broken["properties"]["adapterOptions"]["properties"]["jsx"]["properties"]
    jsx["maxDepth"] = {"type": "integer", KIND: "parameter", WHY: "synthetic"}
    missing = [p for p, sub, _ in schema_keys(broken) if sub.get(KIND) == "parameter" and "properties" not in sub
               and DIRECTION not in sub]
    assert missing == ["adapterOptions.jsx.maxDepth"]


def _synthetic(schema: dict[str, Any]) -> dict[int, dict[str, Any]]:
    out = copy.deepcopy(schema)
    targets = (out["properties"]["checks"], out["properties"]["scopes"]["items"]["properties"]["checks"])
    for target in targets:
        props = next(iter(target["patternProperties"].values()))["properties"]
        for name, sub, *_ in SYNTHETIC:
            props[name] = {**sub, KIND: "parameter", WHY: "synthetic Story 5.5 parameter"}
    return {2: out}


@pytest.mark.parametrize(("name", "default", "looser", "stricter"), [(n, d, lo, st) for n, _s, d, lo, st in SYNTHETIC])
def test_ac_looser_parameter_is_config_invalid_stricter_loads_root_and_app_scope(
        schema: dict[str, Any], monkeypatch: pytest.MonkeyPatch, name: str, default: Any, looser: Any,
        stricter: Any) -> None:
    monkeypatch.setitem(CONFIG_KEY_DEFAULTS, f"checks.*.{name}", default)
    schemas = _synthetic(schema)
    for build, pointer in ((lambda v: _v2(checks={CSS: {name: v}}), f"/checks/{CSS}/{name}"),
                           (lambda v: _scoped({CSS: {name: v}}), f"/scopes/1/checks/{CSS}/{name}")):
        errors = config_load_errors(build(looser), schemas=schemas)
        assert [e[0] for e in errors] == [[pointer]], errors
        assert repr(default) in errors[0][1] and "looser" in errors[0][1]
        assert config_load_errors(build(stricter), schemas=schemas) == []
        assert config_load_errors(build(default), schemas=schemas) == []


def test_ac_superset_parameter_is_never_looser(schema: dict[str, Any]) -> None:
    props = schema["properties"]["adapterOptions"]["properties"]
    assert props["tailwind"]["properties"]["configPath"][DIRECTION] == "superset"
    assert config_load_errors(_v2(adapterOptions={"tailwind": {"configPath": "tailwind.config.ts"}})) == []


def test_ac_tr14_current_checks_have_no_parameter_to_tighten(schema: dict[str, Any]) -> None:
    """R2: `checks.<checkId>` holds the declaration keys and, since Story 7.3a, only the contrast `minimum` (read by
    `token-contrast` and, Story 7.3b, `class-contrast` and `declaration-contrast`; `min`, so it only tightens)."""
    decl = next(iter(schema["properties"]["checks"]["patternProperties"].values()))
    assert set(decl["properties"]) == DECLARATION_KEYS | {CONTRAST_PARAMETER}
    assert decl["properties"][CONTRAST_PARAMETER][DIRECTION] == "min"
    params = [k for k in CONFIG_KEY_DEFAULTS if k.startswith("checks.*.") and k[len("checks.*."):] not in
              DECLARATION_KEYS]
    assert params == ["checks.*." + CONTRAST_PARAMETER] and {c.check_id for c in VERIFY_CHECKS} == {
        CSS, HTML, IMG_ALT, CLICK, SWEEP, CLASS_CONTRAST, DECLARATION_CONTRAST, *PHONE}


def _check_modules() -> list[Path]:
    # Story 6.1 (AD-10): each Check declares itself in its own module under `verify/checks/`.
    return sorted(p for p in (VERIFY_DIR / "checks").glob("*.py") if "_CHECK_ID = " in p.read_text(encoding="utf-8"))


def _threshold_literals(tree: ast.AST) -> list[int]:
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and any(isinstance(op, ORDERING) for op in node.ops):
            operands = [node.left, *node.comparators]
            lines += [o.lineno for o in operands if isinstance(o, ast.Constant)
                      and type(o.value) in (int, float)]
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                and type(node.value.value) in (int, float):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            lines += [node.lineno for n in names if any(part in n.upper() for part in THRESHOLD_NAME_PARTS)]
    return lines


def test_ac_tr14_check_modules_hold_no_numeric_threshold_literal() -> None:
    modules = _check_modules()
    assert [p.name for p in modules] == ["class_contrast.py", "click_non_interactive.py", "control_name.py",
                                         "css_design_values.py", "declaration_contrast.py", "hidden_text_room.py",
                                         "hover_action.py", "html_document.py", "img_alt.py", "raw_literal_sweep.py",
                                         "select_appearance.py", "viewport_height.py"]
    for path in modules:
        assert _threshold_literals(ast.parse(path.read_text(encoding="utf-8"))) == [], path
    assert _threshold_literals(ast.parse("MAX_LINES = 300\nif len(x) > 360: pass\n")) == [1, 2]

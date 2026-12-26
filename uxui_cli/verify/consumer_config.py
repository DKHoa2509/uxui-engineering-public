"""Consumer `design.config.json` and governance file checks of consumer verify (Story 3.1).

Moved from alpha.1 `tools/lint_consumer.py:validate_config` with its checks and messages unchanged.
`framework_root` is the Runtime the verifier runs from (alpha.1 `ROOT` of `tools/common.py`): schemas,
Profiles and the token mode catalog are read from it.
Story 2.12 (AD-9, AD-25): `rulebookVersion`, `packagePath` and `packageManifestSha256` are no longer read: the Pin is
the Lock's, and the Runtime is the one `frameworkdata.open_runtime` verified against it and the Trust catalog
(Story 3.3, AD-4; `run.py`). Without a Lock (`cli-bundled`) the CLI's own payload is used; `--release` needs a Lock.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from ..config import PROJECT_CONFIG_FILE, SOURCE_ADAPTER_SUFFIXES, app_scopes, check_config, config_invalid, declared_scopes
from ..config import config_path as seeded_path  # `config_path` is the config file parameter here
from ..frameworkdata import lock_file
from ..kernel import InvalidError, load_source_json, parse_source_json, require, source_inside
from ..tokens import catalog, preset_catalog
from .config_source import ConfigSource, resolve_config_source, seeded_file
from .index_view import IndexView

SCHEMA_V2 = "schemas/design.config.v2.schema.json"
SCHEMA_V1 = "schemas/design.config.schema.json"
# Owner values that are placeholders, not a named owner.
PLACEHOLDER_OWNER = re.compile(r"(?i)required|placeholder|tbd|chưa điền")
BUDGET_METRIC_KEYS = ("metric", "maximum", "unit", "method")
MODE_AXES = (("theme", "themes"), ("density", "densities"), ("brand", "brands"))
# Story 6.2 (FR-21): the Source adapters this install runs (`config.SOURCE_ADAPTER_SUFFIXES`): `css-html`, `jsx`.
EXECUTED_ADAPTERS = list(SOURCE_ADAPTER_SUFFIXES)
# Story 3.4a (AD-5, MV-15): the Reason code says what failed, not the message text. A failed config check is
# `CONFIG_INVALID` (ERROR, exit 2). A Pin mismatch is `frameworkdata.open_runtime`'s `PIN_MISMATCH` (Story 3.3).
CONFIG_INVALID = "CONFIG_INVALID"
_config = partial(require, reason_code=CONFIG_INVALID)
UNAPPROVED_MESSAGE = "Unapproved config/owner"
APPROVED_STATUS = "approved"


def config_schema_file(cfg: dict[str, Any]) -> str:
    """Runtime path of the JSON Schema of `cfg` (alpha.1: v2 for `schemaVersion` 2, else v1)."""
    return SCHEMA_V2 if cfg.get("schemaVersion") == 2 else SCHEMA_V1


def _check_schema(cfg: dict[str, Any], schema: dict[str, Any]) -> None:
    if cfg.get("schemaVersion") == 2:
        # Story 5.1 (AD-9): `config` owns the one v2 schema (App scopes, `paths`, `*Ref` aliases), not the Runtime.
        check_config(cfg)
        return
    errors = sorted(Draft202012Validator(schema).iter_errors(cfg), key=lambda e: list(map(str, e.path)))
    _config(not errors, "Config schema: " + "; ".join("/".join(map(str, e.path)) + ": " + e.message for e in errors))


def _check_approved(cfg: dict[str, Any]) -> None:
    """`--release` needs an approved config with a named owner; the error names each key to change (alpha.13)."""
    errors: list[tuple[list[str], str]] = []
    if cfg.get("status") != APPROVED_STATUS:
        errors.append((["/status"], f'set `status` to "{APPROVED_STATUS}" (now {json.dumps(cfg.get("status"))})'))
    if PLACEHOLDER_OWNER.search(str(cfg.get("owner", ""))):
        errors.append((["/owner"], f'set `owner` to a named person or team (now {json.dumps(cfg.get("owner"), ensure_ascii=False)})'))
    if errors:
        raise config_invalid(f"{UNAPPROVED_MESSAGE}: in {PROJECT_CONFIG_FILE}, ", errors)


def check_release_config(cfg: dict[str, Any], schema: dict[str, Any]) -> None:
    """The `--release` config checks that need no project Runtime (schema of the CLI's own payload, `owner`, `status`),
    run before the Lock check so a bad config is `CONFIG_INVALID` (exit 2) before `LOCK_MISSING` (Story 3.3)."""
    _check_schema(cfg, schema)
    _check_approved(cfg)


def validate_consumer_config(root: Path | str, config_path: str = "design.config.json", release: bool = False, *,
                             framework_root: Path, view: IndexView | None = None) -> tuple[dict[str, Any], list[Any]]:
    """Return `(config, exceptions)` or raise on the first failed check (alpha.1 text).

    `view` (review H-5, AD-13): the index of a `--scope staged` run. Config, governance files and the files exception
    entries name are then read from it, never from disk; directories (`sourceRoots`, `generatedRoots`) stay on disk.

    Errors carry `CONFIG_INVALID`; a path or JSON error keeps its own code (`MISSING_PATH`,
    `INVALID_JSON`, `PATH_TRAVERSAL` ...). Malformed values the schema let through are `CONFIG_INVALID`.
    """
    try:
        return _validate(root, config_path, release, Path(framework_root), view)
    except (ValueError, KeyError, TypeError) as e:
        raise InvalidError(str(e), reason_code=CONFIG_INVALID) from e  # alpha.1 text


def _read(root: Path, path: str, view: IndexView | None) -> Any:
    """A project JSON file: from disk, or from the index of a staged run (same path checks and error codes)."""
    if view is None:
        return load_source_json(source_inside(root, path))
    source_inside(root, path, exists=False)
    return parse_source_json(view.read_text(path))


def _read_seeded(root: Path, source: ConfigSource, cfg: dict[str, Any], key: str, view: IndexView | None) -> Any:
    """A seeded file `paths.<key>` (Story 5.1): project-relative, or next to an external config (Story 5.7), which is
    read from disk like the config itself, also in a staged run."""
    if source.external:
        return load_source_json(seeded_file(root, source, cfg, key))
    return _read(root, seeded_path(cfg, key), view)


def _is_file(root: Path, path: str, view: IndexView | None) -> bool:
    p = source_inside(root, path, exists=view is None)
    return p.is_file() if view is None else view.is_file(path)


def _validate(root: Path | str, config_path: str, release: bool, fw: Path,
              view: IndexView | None) -> tuple[dict[str, Any], list[Any]]:
    root = Path(root).resolve()
    # Story 5.7 (AD-9, AD-13): an external `--config` (outside the repo, or any other file than the root
    # `design.config.json`) is read from disk as given; its roots stay relative to the project root, its `paths.*` files
    # are read next to it (owner decision 2026-12-13; `config_source.seeded_file`).
    source = resolve_config_source(root, config_path)
    cfg = load_source_json(source.path) if source.external else _read(root, PROJECT_CONFIG_FILE, view)
    _config(isinstance(cfg, dict), "Config must be a JSON object")  # Story 2.12 (LC-14)
    _check_schema(cfg, load_source_json(fw / config_schema_file(cfg)))
    if release:
        _check_approved(cfg)
    _config(not PLACEHOLDER_OWNER.search(cfg["owner"]), "Placeholder owner")
    _check_platform(cfg, fw)
    for path in _checked_roots(cfg) + cfg["generatedRoots"]:
        p = source_inside(root, path)
        _config(p.is_dir(), "Not a directory " + path)
    for a in _checked_roots(cfg):
        for b in cfg["generatedRoots"]:
            pa, pb = source_inside(root, a), source_inside(root, b)
            _config(not (pa.is_relative_to(pb) or pb.is_relative_to(pa)), "Generated and authored roots overlap")
    _check_governance_files(root, source, cfg, view)
    exceptions = _read_seeded(root, source, cfg, "exceptions", view)  # Story 5.1: `paths` or `*Ref`
    _config(isinstance(exceptions, list), "Exception register must be array")
    # Story 6.9 (FR-25): each entry is checked by `exceptions.load_register` after File UI selection (it needs the
    # Runtime's Rule index and the File UI of each App scope): `EXCEPTION_INVALID` / `EXCEPTION_EXPIRED`.
    # Story 2.12: the Pin lives in the Lock only (`run.py` reads the Runtime through `open_runtime`); a release run
    # needs one (`verify` stops earlier with `LOCK_MISSING`, Story 3.3; this keeps `tools/lint_consumer.py` honest).
    _config(not release or lock_file(root).is_file(), "Production requires installed package pin")
    return cfg, exceptions


def _checked_roots(cfg: dict[str, Any]) -> list[str]:
    """Roots the run reads: root `sourceRoots` (alpha.1) plus, Story 5.4, those of every App scope in scope. An App
    scope declared `inScope: false` is never opened, so its roots need not exist (AD-9)."""
    roots = list(cfg["sourceRoots"])
    if declared_scopes(cfg):
        roots += [r for s in app_scopes(cfg) if s.in_scope for r in s.source_roots if r not in roots]
    return roots


def _check_adapters(cfg: dict[str, Any]) -> None:
    known = ", ".join(EXECUTED_ADAPTERS)
    if not declared_scopes(cfg):
        # Story 3.4a kept: a config without `scopes` names at least one Source adapter (`[]` checks nothing).
        _config(bool(cfg["adapters"]) and set(cfg["adapters"]) <= set(EXECUTED_ADAPTERS),
                "Unsupported or missing adapter; executed Source adapters: " + known)
        return
    # Story 5.4 (AD-9): with `scopes` each App scope runs its own Source adapters, and an App scope (or the root
    # default) may declare none: its File UI is unsupported. Story 6.2: `jsx` runs too.
    for adapters in [cfg["adapters"], *(s.adapters for s in app_scopes(cfg))]:
        _config(set(adapters) <= set(EXECUTED_ADAPTERS), "Unsupported adapter; executed Source adapters: " + known)


def _check_platform(cfg: dict[str, Any], fw: Path) -> None:
    if cfg["platform"] == "no-ui":
        _config(not cfg["profiles"] and not cfg["sourceRoots"], "no-ui must not declare UI roots/profile")
        return
    _config(cfg["platform"] == "web", "Unsupported platform adapter")
    # Story 5.1 (AD-9): `profiles` only adds Profiles for context; verify does not depend on it (default empty).
    _config(bool(cfg["sourceRoots"]) or bool(declared_scopes(cfg)), "UI config requires source roots")
    _config(set(cfg["profiles"]) <= {p.stem for p in (fw / "profiles").glob("*.md")}, "Unknown profile")
    token_cat = catalog(fw / "tokens")
    presets = preset_catalog(fw / "tokens")
    for modes in (cfg["modes"], *(s.get("modes") for s in declared_scopes(cfg) if isinstance(s.get("modes"), dict))):
        for axis, key in MODE_AXES:
            if key in modes:
                _config(set(modes[key]) <= set(token_cat[axis]) and modes[key], "Unknown/empty " + axis)
        preset = modes.get("preset")
        if preset is not None:
            _config(preset in presets, "Unknown preset " + str(preset))
    _check_adapters(cfg)


def _check_governance_files(root: Path, source: ConfigSource, cfg: dict[str, Any], view: IndexView | None) -> None:
    budget = _read_seeded(root, source, cfg, "performanceBudget", view)
    _config(isinstance(budget, dict) and budget.get("owner") and isinstance(budget.get("metrics"), list) and bool(budget["metrics"]),
            "Missing budget")
    for m in budget["metrics"]:
        _config(all(k in m for k in BUDGET_METRIC_KEYS) and type(m["maximum"]) in (int, float) and m["maximum"] > 0 and m["method"],
                "Invalid budget metric")
    support = _read_seeded(root, source, cfg, "supportMatrix", view)
    _config(isinstance(support.get("targets"), list) and bool(support["targets"]), "Empty support matrix")


def exception_file_ok(root: Path, cfg: dict[str, Any], view: IndexView | None) -> Callable[[str], bool]:
    """Story 6.9: whether the `file` of an alpha.1 register entry is a file under the checked roots (alpha.1 check; an
    unsafe or absent path keeps its own Reason code, as in alpha.1)."""
    def ok(path: str) -> bool:
        p = source_inside(root, path, exists=view is None)
        return _is_file(root, path, view) and any(p.is_relative_to(source_inside(root, x)) for x in _checked_roots(cfg))
    return ok

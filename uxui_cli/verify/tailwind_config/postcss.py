"""Tailwind config paths named in a `postcss.config.*` (Story 6.7; FR-23; AD-2, AD-11), read statically.

Two forms name a config: a call of the Tailwind plugin (`tailwindcss({ config: './x.js' })`, `tailwindcss('./x.js')`,
`require('tailwindcss')(…)`, with `tailwindcss` imported or required from `tailwindcss`) and the object form
(`plugins: { tailwindcss: { config: './x.js' } }`). A path relative to the PostCSS config's folder is a candidate; a
`config` value that is not static (an identifier, a call, a template with substitutions) is `Unread`. A plugin
without a `config` uses Tailwind's own lookup (`tailwind.config.*` up the folders), which the discovery already
covers.
"""
from __future__ import annotations

import posixpath
from typing import Any

from ..adapters.jsx_parse import walk
from .js_values import REQUIRE, JsModule, Unread

TAILWIND_PACKAGE = "tailwindcss"
CONFIG_KEY = "config"
KEY_PATH = "plugins.tailwindcss.config"
NOT_STATIC_REASON = "Tailwind plugin config is not static"


def _is_require_of_tailwind(module: JsModule, node: Any) -> bool:
    if node is None or node.type != "call_expression":
        return False
    function, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
    if function is None or module.src.text(function) != REQUIRE or arguments is None:
        return False
    args = [a for a in arguments.named_children if a.type != "comment"]
    return len(args) == 1 and module.value(args[0]) == TAILWIND_PACKAGE


def _is_tailwind_plugin(module: JsModule, node: Any) -> bool:
    if node is None:
        return False
    if node.type == "identifier":
        name = module.src.text(node)
        if module.imports.get(name, ("", ""))[0] == TAILWIND_PACKAGE:
            return True
        return _is_require_of_tailwind(module, module.bindings.get(name))
    return _is_require_of_tailwind(module, node)


def _from_options(module: JsModule, options: Any, out: list[str | Unread]) -> None:
    if isinstance(options, str):
        out.append(posixpath.normpath(posixpath.join(posixpath.dirname(module.file), options)))
    elif isinstance(options, dict) and CONFIG_KEY in options:
        _from_options(module, options[CONFIG_KEY], out)
    elif isinstance(options, Unread):
        out.append(options)
    elif options is not None and not isinstance(options, (dict, bool)):
        out.append(Unread(module.file, NOT_STATIC_REASON))


def postcss_config_refs(module: JsModule) -> list[str | Unread]:
    """Candidate config paths (project-relative) and unread `config` values of one PostCSS config."""
    out: list[str | Unread] = []
    for node in walk(module.root):
        if node.type == "call_expression" and _is_tailwind_plugin(module, node.child_by_field_name("function")):
            arguments = node.child_by_field_name("arguments")
            args = [a for a in arguments.named_children if a.type != "comment"] if arguments is not None else []
            if args:
                _from_options(module, module.value(args[0]), out)
        elif node.type == "pair":
            key = node.child_by_field_name("key")
            name = module.value(key) if key is not None and key.type == "string" else (
                module.src.text(key) if key is not None else None)
            if name == TAILWIND_PACKAGE:
                _from_options(module, module.value(node.child_by_field_name("value")), out)
    return out

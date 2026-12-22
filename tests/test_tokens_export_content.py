"""Story 6.8 AC 1-2: the pure export file set of `tokens` (FR-23; AD-14, AD-15).

`tokens.export_files(token_set, format, out_dir)` returns path -> text for `tailwind-v3`, `tailwind-v4` and `ts`;
each output covers exactly the semantic token set of the pinned Runtime (here: the CLI's own payload, the Runtime of
a project with no Lock). Node/tsc checks run only where those tools exist.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from uxui_cli.frameworkdata import TOKEN_EXPORT_FILE_NAMES, TOKEN_EXPORT_FORMATS, open_bundled_runtime
from uxui_cli.kernel import InvalidError, comment_marker_line
from uxui_cli.tokens import (
    EXPORT_GENERATOR,
    TokenSet,
    export_file_rel,
    export_files,
    flatten,
    theme_entries,
    token_set_from_runtime,
)

OUT = "src/design"
# Upper bound for one node/tsc run on the generated file.
TOOL_TIMEOUT_SEC = 120


@pytest.fixture(scope="module")
def pinned() -> TokenSet:
    return token_set_from_runtime(open_bundled_runtime())


def _semantic_paths() -> set[str]:
    doc = json.loads(open_bundled_runtime().read_text("tokens/semantic.json"))
    return {k[len("semantic."):] for k in flatten(doc)}


def _one(files: dict[str, str]) -> tuple[str, str]:
    assert len(files) == 1
    return next(iter(files.items()))


def test_story_6_8_ac1_export_files_is_one_file_per_format_under_out(pinned: TokenSet) -> None:
    for fmt in TOKEN_EXPORT_FORMATS:
        rel, text = _one(export_files(pinned, fmt, OUT))
        assert rel == f"{OUT}/{TOKEN_EXPORT_FILE_NAMES[fmt]}" == export_file_rel(fmt, OUT)
        assert text.splitlines()[0] == comment_marker_line(EXPORT_GENERATOR, Path(rel).suffix)
        assert text == _one(export_files(pinned, fmt, OUT))[1], "export must be deterministic"
    assert export_file_rel("ts", ".") == "tokens.ts"
    with pytest.raises(InvalidError):
        export_file_rel("tailwind-v5", OUT)


def test_story_6_8_ac2_token_set_is_the_semantic_set_of_the_pinned_runtime(pinned: TokenSet) -> None:
    assert set(pinned.paths) == _semantic_paths()
    assert pinned.default_mode == "default/light/comfortable"
    assert pinned.default_mode in pinned.modes
    assert all(set(values) == set(pinned.paths) for values in pinned.modes.values())


def test_story_6_8_ac2_v3_preset_declares_colors_as_ds_variables(pinned: TokenSet) -> None:
    _, text = _one(export_files(pinned, "tailwind-v3", OUT))
    assert "module.exports = {" in text and "extend: {" in text
    vars_used = set(re.findall(r'"var\(--ds-semantic-([a-z0-9-]+)\)"', text))
    assert vars_used == {p.replace(".", "-") for p in pinned.paths}, "v3 preset must cover every semantic token"
    colors = text.split("colors: {", 1)[1].split("},", 1)[0]
    assert '"text-primary": "var(--ds-semantic-color-text-primary)"' in colors
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", text), "the preset holds variables, never literal colours"


def test_story_6_8_ac2_v4_block_uses_theme_and_covers_every_semantic_token(pinned: TokenSet) -> None:
    _, text = _one(export_files(pinned, "tailwind-v4", OUT))
    assert re.search(r"^@theme inline \{$", text, re.M)
    decls = re.findall(r"^  (--[a-z0-9-]+): var\(--ds-semantic-([a-z0-9-]+)\);$", text, re.M)
    assert {v for _, v in decls} == {p.replace(".", "-") for p in pinned.paths}
    assert ("--color-text-primary", "color-text-primary") in decls
    assert len({name for name, _ in decls}) == len(decls), "theme variable names are unique"


def test_v4_theme_variables_use_namespaces_tailwind_turns_into_utilities(pinned: TokenSet) -> None:
    # Theme variables outside these namespaces are valid CSS, but Tailwind CSS v4 creates no utility from them.
    namespaces = ("color", "spacing", "radius", "backdrop-blur", "border-width", "text", "font", "font-weight", "leading",
                  "z-index", "transition-duration", "ease", "shadow")
    _, text = _one(export_files(pinned, "tailwind-v4", OUT))
    names = re.findall(r"^  --([a-z0-9-]+): ", text, re.M)
    assert [n for n in names if not n.startswith(tuple(f"{ns}-" for ns in namespaces))] == []
    assert "  --transition-duration-fast: var(--ds-semantic-motion-fast);" in text
    assert not re.search(r"^  --duration-", text, re.M)


def test_story_6_8_ac2_ts_module_exports_typed_constants_of_every_token(pinned: TokenSet) -> None:
    _, text = _one(export_files(pinned, "ts", OUT))
    for decl in ("export const TOKEN_CSS_VARS = {", "export type SemanticToken = keyof typeof TOKEN_CSS_VARS;",
                 "export const SEMANTIC_TOKENS: Readonly<Record<SemanticToken, string>> = {",
                 "export type TokenMode =", "export function tokenValue("):
        assert decl in text
    css_vars = text.split("export const TOKEN_CSS_VARS = {", 1)[1].split("} as const;", 1)[0]
    assert set(re.findall(r'^  "([a-z0-9.-]+)": "var\(', css_vars, re.M)) == set(pinned.paths)
    defaults = text.split("export const SEMANTIC_TOKENS", 1)[1].split("};", 1)[0]
    assert set(re.findall(r'^  "([a-z0-9.-]+)": ', defaults, re.M)) == set(pinned.paths)
    primary = pinned.modes[pinned.default_mode]["color.text.primary"]
    assert f'"color.text.primary": "{primary}",' in defaults


def test_story_6_8_tailwind_mapping_rejects_two_tokens_on_one_key() -> None:
    clash = TokenSet(types={"space.gap": "dimension", "size.gap": "dimension"},
                     modes={"d": {"space.gap": "1px", "size.gap": "2px"}}, default_mode="d")
    with pytest.raises(InvalidError, match="map to spacing.gap"):
        theme_entries(clash)
    odd = TokenSet(types={"misc.thing": "number"}, modes={"d": {"misc.thing": "1"}}, default_mode="d")
    rel, text = _one(export_files(odd, "tailwind-v4", OUT))
    assert "--uxui-misc-thing: var(--ds-semantic-misc-thing);" in text, "an unmapped token still gets an entry"


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_story_6_8_v3_preset_loads_in_node(pinned: TokenSet, tmp_path: Path) -> None:
    rel, text = _one(export_files(pinned, "tailwind-v3", OUT))
    target = tmp_path / Path(rel).name
    target.write_text(text, encoding="utf-8")
    script = f"const p=require({json.dumps(str(target))});" \
             "console.log(Object.values(p.theme.extend).reduce((n,o)=>n+Object.keys(o).length,0))"
    r = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=TOOL_TIMEOUT_SEC, check=False)
    assert r.returncode == 0, r.stderr
    assert int(r.stdout.strip()) == len(pinned.paths)


@pytest.mark.skipif(shutil.which("tsc") is None, reason="tsc not installed")
def test_story_6_8_ts_module_type_checks_strict(pinned: TokenSet, tmp_path: Path) -> None:
    rel, text = _one(export_files(pinned, "ts", OUT))
    target = tmp_path / Path(rel).name
    target.write_text(text, encoding="utf-8")
    r = subprocess.run(["tsc", "--noEmit", "--strict", "--target", "es2020", str(target)], capture_output=True,
                       text=True, timeout=TOOL_TIMEOUT_SEC, check=False)
    assert r.returncode == 0, r.stdout + r.stderr

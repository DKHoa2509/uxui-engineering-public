"""Story 6.7 (FR-23; AD-2, AD-5, AD-9, AD-10, AD-11): verify runs that read the repo's Tailwind config statically.

Run fixtures are copies of the Reference consumer `enterprise` with the JSX/TSX adapter enabled (`test_verify_jsx_run`);
this module's name starts with `test_verify`, so `exec_guard` blocks every process but `git` (no `node`, AD-2).
- AC 4: `a.tsx` (`bg-red-500`, `p-4`: Tailwind defaults, raw) has `FND-001` Issues; `b.tsx` (`bg-brand-ink`,
  `animate-wiggle-x`) makes the Check `NOT_RUN` for it (`TAILWIND_CLASS_UNRESOLVED`, only `bg-brand-ink` listed);
  `c.tsx` (`bg-primary`) is clean; prefix `tw-`, `[color:#ff0000]`, `!bg-[#f00]`, an unresolvable `[...]`/`!` class,
  HTML `class`, literal theme entries and `@apply` classes.
- AC 3: a theme section not read statically makes the Check `NOT_RUN` (`TAILWIND_CONFIG_UNRESOLVED`) only on files
  using a class of that section; the parts are listed in `tailwindUnresolved`.
- AC 5: the config is never run (a config that would write a file writes nothing).
- AC 6: v4 `@theme`; one theme per App scope; `configPath` outside the root is `CONFIG_INVALID`; `tailwindConfigPaths`.
Story 7.1a (AD-14): a repo token (`--primary`, `--brand`) is valid only when an approved Token bridge maps it, so the
fixtures using one carry such a bridge (`_bridged`); the runs then carry the gap `TOKEN_BRIDGE_ACTIVE` (never `PASS`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import full_bridge_doc, write_bridge
from uxui_cli.verify import ClassTokenFact, apply_themes, build_theme, jsx_facts, run_verify

CSS_CHECK = "css-design-values"
CLASS_CONTRAST = "class-contrast"  # Story 7.3b: reads `class_token` facts too
CLASS_UNRESOLVED = "TAILWIND_CLASS_UNRESOLVED"
CONFIG_UNRESOLVED = "TAILWIND_CONFIG_UNRESOLVED"
EXTEND_CONFIG = ("module.exports = {\n  theme: { extend: {\n    colors: { primary: 'hsl(var(--primary) / <alpha-value>)',"
                 " brand: '#ff0000' },\n    spacing: { 13: '13px' },\n  } },\n};\n")
TOKEN_CONFIG = "module.exports = { theme: { extend: { colors: { primary: 'var(--ds-semantic-color-text-primary)' } } } };\n"


def _issues(env: dict[str, Any], file: str) -> list[tuple[str, str]]:
    return sorted((i["property"], i["value"]) for i in env["issues"] if i["file"] == file and i["checkId"] == CSS_CHECK)


def _tsx(classes: str) -> str:
    return f'export const A = () => <div className="{classes}" />;\n'


def _bridged(repo: Path, mappings: dict[str, str] | None = None) -> Path:
    write_bridge(repo, full_bridge_doc(mappings))  # Story 7.3a: every contrast pair role mapped (`TWO_TOKENS` too)
    return repo


def _config(repo: Path, **extra: Any) -> None:
    path = repo / "design.config.json"
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **extra}, indent=2), encoding="utf-8")


# --- AC 4 -----------------------------------------------------------------------------------------------------

def test_story_6_7_defaults_are_raw_and_unresolved_classes_do_not_run(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _bridged(_project(enterprise, tmp_path, {"tailwind.config.js": EXTEND_CONFIG,
                                                    "src/a.tsx": _tsx("bg-red-500 p-4"),
                                                    "src/b.tsx": _tsx("bg-brand-ink animate-wiggle-x"),
                                                    "src/c.tsx": _tsx("bg-primary")}))
    env, code = _verify(repo)
    assert env["status"] != "PASS" and code != 0
    assert _issues(env, "src/a.tsx") == [("background-color", "#ef4444"), ("padding", "1rem")]
    assert _issues(env, "src/b.tsx") == [] and _issues(env, "src/c.tsx") == []
    assert env["unresolvedTailwindClasses"] == [{"file": "src/b.tsx", "checkIds": [CSS_CHECK, CLASS_CONTRAST],
                                                 "reasonCode": CLASS_UNRESOLVED, "classes": ["bg-brand-ink"]}]
    assert list(env["tailwindConfigPaths"].values()) == [["tailwind.config.js"]]  # the implicit App scope
    assert env["tailwindUnresolved"] == []


def test_story_6_7_unresolved_class_alone_is_partial(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    # Story 6.9b: a config without raw values (`raw-literal-sweep` reads `tailwind.config.*`); `bg-primary` is a
    # Framework token there, so no Token bridge is needed (Story 7.1a).
    repo = _project(enterprise, tmp_path, {"tailwind.config.js": TOKEN_CONFIG,
                                           "src/b.tsx": _tsx("bg-brand-ink"), "src/c.tsx": _tsx("bg-primary")})
    env, code = _verify(repo)
    assert (env["status"], env["reasonCodes"], code) == ("PARTIAL", [CLASS_UNRESOLVED], 0)


def test_story_6_7_literal_theme_entries_are_raw(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"tailwind.config.js": EXTEND_CONFIG, "src/d.tsx": _tsx("bg-brand p-13")})
    env, _ = _verify(repo)
    assert env["status"] == "FAIL"
    assert _issues(env, "src/d.tsx") == [("background-color", "#ff0000"), ("padding", "13px")]


def test_story_6_7_prefix_arbitrary_property_and_important(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = "module.exports = { prefix: 'tw-', important: true };\n"
    repo = _project(enterprise, tmp_path, {"tailwind.config.js": config,
                                           "src/e.tsx": _tsx("tw-bg-[#f00] [color:#ff0000] !tw-bg-[#0f0] bg-[#00f]")})
    env, _ = _verify(repo)
    assert _issues(env, "src/e.tsx") == [("background-color", "#0f0"), ("background-color", "#f00"),
                                         ("color", "#ff0000")]  # `bg-[#00f]` lacks the prefix: the repo's own class


def test_story_6_7_bracket_and_important_classes_are_never_own_names(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/e.tsx": _tsx("[color:#ff0000] !bg-[#f00]"),
                                           "src/f.tsx": _tsx("[bogus] !made-up")})
    env, _ = _verify(repo)
    assert _issues(env, "src/e.tsx") == [("background-color", "#f00"), ("color", "#ff0000")]
    assert [(u["file"], u["classes"]) for u in env["unresolvedTailwindClasses"]] == [("src/f.tsx", ["[bogus]", "!made-up"])]


def test_story_6_7_html_class_is_resolved(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    page = '<!doctype html><html lang="vi"><head><title>x</title></head><body><p class="bg-[#123456]">x</p></body></html>\n'
    env, code = _verify(_project(enterprise, tmp_path, {"src/extra.html": page}))
    assert (env["status"], code) == ("FAIL", 1)
    assert _issues(env, "src/extra.html") == [("background-color", "#123456")]


def test_story_6_7_apply_classes_use_the_theme(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = (".x { @apply bg-[#123456]; }\n.y { @apply bg-red-500; }\n.z { @apply bg-primary; }\n"
           ".w { @apply bg-brand-ink; }\n")
    env, _ = _verify(_bridged(_project(enterprise, tmp_path, {"tailwind.config.js": EXTEND_CONFIG,
                                                              "src/extra.css": css})))
    assert _issues(env, "src/extra.css") == [("background-color", "#123456"), ("background-color", "#ef4444")]
    assert [(u["file"], u["classes"]) for u in env["unresolvedTailwindClasses"]] == [("src/extra.css", ["bg-brand-ink"])]


def test_story_6_7_alpha_and_element_id_survive_the_theme() -> None:
    source = jsx_facts('export const A = () => <div className="bg-primary/10" />;\n', "src/A.tsx")
    theme = build_theme([{"theme": {"extend": {"colors": {"primary": "hsl(var(--primary) / <alpha-value>)"}}}}], 3, "t")
    themed = apply_themes(source, [theme])
    (fact,) = [f for f in themed.facts.facts if isinstance(f, ClassTokenFact)]
    before = next(f for f in source.facts if isinstance(f, ClassTokenFact))
    assert (fact.declarations, fact.alpha, fact.element_id) == ((("background-color", "var(--primary)"),), 0.1,
                                                                before.element_id)
    assert themed.facts.diagnostics_of("unresolved-class") == ()


# --- AC 3 -----------------------------------------------------------------------------------------------------

def test_story_6_7_unread_section_makes_only_its_users_not_run(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = ("module.exports = {\n  theme: { extend: { colors: makeColors() } },\n"
              "  plugins: [require('tailwindcss-animate')],\n};\n")
    repo = _project(enterprise, tmp_path, {"tailwind.config.js": config, "src/g.tsx": _tsx("bg-primary"),
                                           "src/h.tsx": _tsx("p-4 animate-in")})
    env, _ = _verify(repo)
    assert env["status"] != "PASS" and CONFIG_UNRESOLVED in env["reasonCodes"]
    assert _issues(env, "src/h.tsx") == [("padding", "1rem")]  # a length class: its Check still ran
    parts = [(u["file"], u["keyPath"]) for u in env["tailwindUnresolved"]]
    assert parts == [("tailwind.config.js", "theme.extend.colors"), ("tailwind.config.js", "plugins")]
    assert all(set(u) == {"appScope", "file", "keyPath", "reason"} for u in env["tailwindUnresolved"])
    assert env["unresolvedTailwindClasses"] == []  # `bg-primary` is decided by the unread section, not guessed


# --- AC 5 -----------------------------------------------------------------------------------------------------

def test_story_6_7_config_is_never_run(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    config = "require('fs').writeFileSync('ran.txt', 'x');\nmodule.exports = { theme: {} };\n"
    repo = _project(enterprise, tmp_path, {"tailwind.config.js": config, "src/a.tsx": _tsx("bg-[#123456]")})
    env, _ = _verify(repo)  # `exec_guard` fails the test on any process but `git`
    assert not (repo / "ran.txt").exists()
    assert _issues(env, "src/a.tsx") == [("background-color", "#123456")]


# --- AC 6 -----------------------------------------------------------------------------------------------------

def test_story_6_7_v4_theme_block_resolves_classes(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = '@import "tailwindcss";\n@theme {\n  --color-primary: var(--ds-semantic-color-text-link);\n}\n'
    repo = _project(enterprise, tmp_path, {"src/theme.css": css, "src/v.tsx": _tsx("bg-primary")})
    env, _ = _verify(repo)
    assert _issues(env, "src/v.tsx") == [] and env["unresolvedTailwindClasses"] == []
    assert list(env["tailwindConfigPaths"].values()) == [["src/theme.css"]]


def test_story_6_7_each_app_scope_reads_its_own_theme(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    own = "module.exports = {{ theme: {{ extend: {{ colors: {{ brand: {} }} }} }} }};\n"
    files = {"apps/a/tailwind.config.js": own.format("'var(--brand)'"), "apps/b/tailwind.config.js": own.format("'#ff0000'"),
             "apps/a/src/x.tsx": _tsx("bg-brand"), "apps/b/src/x.tsx": _tsx("bg-brand")}
    repo = _bridged(_project(enterprise, tmp_path, files), {"--brand": "semantic.color.action.primary.bg"})
    adapters = ["css-html", "jsx"]
    _config(repo, scopes=[{"name": "web", "sourceRoots": ["src"], "adapters": adapters},
                          {"name": "a", "sourceRoots": ["apps/a/src"], "adapters": adapters},
                          {"name": "b", "sourceRoots": ["apps/b/src"], "adapters": adapters,
                           "adapterOptions": {"tailwind": {"configPath": "apps/a/tailwind.config.js"}}}])
    env, _ = _verify(repo)
    assert _issues(env, "apps/a/src/x.tsx") == []
    assert _issues(env, "apps/b/src/x.tsx") == [("background-color", "#ff0000")]  # literal under one candidate
    assert env["tailwindConfigPaths"] == {"web": [], "a": ["apps/a/tailwind.config.js"],
                                          "b": ["apps/b/tailwind.config.js", "apps/a/tailwind.config.js"]}


def test_story_6_7_config_path_outside_the_root_is_config_invalid(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    (tmp_path / "outside.js").write_text("module.exports = {};\n", encoding="utf-8")
    repo = _project(enterprise, tmp_path, {"src/a.tsx": _tsx("bg-[#123456]")})
    _config(repo, adapterOptions={"tailwind": {"configPath": "../outside.js"}})
    env, code = run_verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "CONFIG_INVALID")

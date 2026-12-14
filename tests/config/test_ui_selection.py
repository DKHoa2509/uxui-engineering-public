"""Story 5.1 (FR-53; AD-9, AD-1, AD-10): the pure File UI selection per App scope, on a fixed path list."""
from __future__ import annotations

from typing import Any

from tests.config.helpers import alpha1_config
from uxui_cli.config import (OUT_OF_SCOPE_APP, EXCLUDE_GLOB, GENERATED_ROOT, OUTSIDE_SOURCE_ROOTS,
                             RUNTIME_DIR_WITHOUT_LOCK, check_config, select_ui_files)

PROJECT_PATHS = (
    "apps/web/src/page.tsx", "apps/web/src/App.CSS", "apps/web/src/index.html", "apps/web/src/doc.mdx",
    "apps/web/src/util.ts", "apps/web/src/logo.svg", "apps/web/src/page.test.tsx", "apps/web/src/__tests__/x.tsx",
    "apps/web/src/Button.stories.tsx", "apps/web/src/legacy.gen.tsx", "apps/web/dist/out.css",
    "apps/admin/main.css", "apps/admin/main.vue",
    "docs/site.css", "README.md", "vendor/rulebook/tokens/tokens.css", "packages/ui/gen/button.css",
)


def _cfg() -> dict[str, Any]:
    return check_config({**alpha1_config(), "generatedRoots": ["packages/ui/gen", "apps/web/dist"], "scopes": [
        {"name": "web", "sourceRoots": ["apps/web"], "excludeGlobs": ["**/*.gen.tsx"]},
        {"name": "admin", "sourceRoots": ["apps/admin"], "inScope": False}]})


def test_story_5_1_ui_files_per_scope_with_adapters_and_unsupported() -> None:
    sel = select_ui_files(PROJECT_PATHS, _cfg(), trusted_lock=True)
    web, admin = sel.scopes
    assert web.scope.name == "web"
    assert web.files == ["apps/web/src/App.CSS", "apps/web/src/doc.mdx", "apps/web/src/index.html",
                         "apps/web/src/page.tsx"]
    assert web.by_adapter == {"css-html": ["apps/web/src/App.CSS", "apps/web/src/index.html"]}
    assert web.unsupported == ["apps/web/src/doc.mdx", "apps/web/src/page.tsx"]
    assert web.excluded_count == 2  # `legacy.gen.tsx` (repo glob) and `dist/out.css` (generatedRoots)
    assert admin.files == [] and admin.excluded_count == 0


def test_story_5_1_uncovered_ui_files_by_detail_code() -> None:
    sel = select_ui_files(PROJECT_PATHS, _cfg(), trusted_lock=True)
    assert sel.uncovered == {
        GENERATED_ROOT: ["apps/web/dist/out.css", "packages/ui/gen/button.css"],
        OUT_OF_SCOPE_APP: ["apps/admin/main.css", "apps/admin/main.vue"],
        OUTSIDE_SOURCE_ROOTS: ["docs/site.css"],
        EXCLUDE_GLOB: ["apps/web/src/legacy.gen.tsx"],
    }
    assert len(sel.uncovered_files) == 6
    # Framework test/story globs are defaults, never a gap.
    assert sel.framework_excluded == ["apps/web/src/Button.stories.tsx", "apps/web/src/__tests__/x.tsx",
                                      "apps/web/src/page.test.tsx"]


def test_story_5_1_runtime_dir_counted_unless_the_lock_is_trusted() -> None:
    assert RUNTIME_DIR_WITHOUT_LOCK not in select_ui_files(PROJECT_PATHS, _cfg(), trusted_lock=True).uncovered
    sel = select_ui_files(PROJECT_PATHS, _cfg(), trusted_lock=False)
    assert sel.uncovered[RUNTIME_DIR_WITHOUT_LOCK] == ["vendor/rulebook/tokens/tokens.css"]


def test_story_5_1_selection_ignores_non_ui_files_and_svg_assets() -> None:
    sel = select_ui_files(PROJECT_PATHS, _cfg(), trusted_lock=True)
    seen = {p for s in sel.scopes for p in s.files} | set(sel.uncovered_files) | set(sel.framework_excluded)
    assert not {"README.md", "apps/web/src/util.ts", "apps/web/src/logo.svg"} & seen


def test_story_5_1_alpha1_config_selection_matches_source_roots() -> None:
    paths = ("src/a.css", "src/b.tsx", "lib/c.css", "vendor/x.css")
    sel = select_ui_files(paths, check_config(alpha1_config()), trusted_lock=True)
    (only,) = sel.scopes
    assert only.files == ["src/a.css", "src/b.tsx"]
    assert sel.uncovered == {OUTSIDE_SOURCE_ROOTS: ["lib/c.css"], GENERATED_ROOT: ["vendor/x.css"]}


def test_story_5_1_selection_does_not_depend_on_input_order() -> None:
    cfg = _cfg()
    a = select_ui_files(PROJECT_PATHS, cfg, trusted_lock=False)
    b = select_ui_files(tuple(reversed(PROJECT_PATHS)), cfg, trusted_lock=False)
    assert a == b

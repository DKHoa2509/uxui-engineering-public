"""Neutral two-app fixture of alpha.6 (A6-00): `alpha` and `beta` use the same token names with different presets.

`alpha` keeps the default preset, `beta` declares `clarity`. `shared=True` adds a file of no App scope (a `SCOPE_EXCLUDED` gap by design). Both apps start
clean, so a test adds exactly one thing and sees where it counts. Synthetic content only: no consumer repo is copied.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from tests.app_scope_repos import git_commit_all, read_config, release_repo, write_config
from uxui_cli.config import convert_config

ALPHA, BETA = "alpha", "beta"
TEXT, PAGE, SURFACE = ("--ds-semantic-color-text-primary", "--ds-semantic-color-bg-page", "--ds-semantic-color-bg-surface")
CLEAN_CSS = f".card {{ color: var({TEXT}); background-color: var({PAGE}); }}\n"
# An expression the Check does not compute (another color space).
UNRESOLVED_CSS = (f".mix {{ color: var({TEXT}); "
                  f"background-color: color-mix(in oklch, var({SURFACE}) 60%, var({PAGE})); }}\n")
PAGE_HTML = ('<!doctype html>\n<html lang="vi" data-brand="default" data-theme="light" data-density="comfortable">\n<head>'
             '<meta charset="utf-8"><title>Trang thử</title></head>\n<body><main><h1>Trang thử</h1></main></body></html>\n')
MODES = {"themes": ["light", "dark"], "densities": ["comfortable"], "brands": ["default"]}


def css_path(app: str) -> str:
    return f"apps/{app}/src/app.css"


def two_app_repo(enterprise: Path, dest: Path, *, shared: bool = False, **css: str) -> Path:
    """A committed repo of both apps; `css`: App scope name -> its `app.css` (default `CLEAN_CSS`)."""
    repo = release_repo(enterprise, dest)
    shutil.rmtree(repo / "src")  # the enterprise app itself
    for app in (ALPHA, BETA):
        src = repo / "apps" / app / "src"
        src.mkdir(parents=True)
        (src / "app.css").write_text(css.get(app, CLEAN_CSS), encoding="utf-8")
        (src / "index.html").write_text(PAGE_HTML, encoding="utf-8")
    if shared:
        (repo / "shared").mkdir()
        (repo / "shared" / "base.css").write_text(CLEAN_CSS, encoding="utf-8")
    cfg = convert_config(read_config(repo))[0]
    scopes = [{"name": ALPHA, "sourceRoots": [f"apps/{ALPHA}/src"], "modes": dict(MODES)},
              {"name": BETA, "sourceRoots": [f"apps/{BETA}/src"], "modes": {**MODES, "preset": "clarity"}}]
    write_config(repo, {**cfg, "profiles": [], "sourceRoots": [s["sourceRoots"][0] for s in scopes],
                        "scopes": scopes})
    git_commit_all(repo)
    return repo

"""Stack detection of a Consumer repo from package manifests and workspaces (Story 5.2; FR-24; audit MV-11, TR-01..03).

`detect_stack` walks the repo once (`stack_scan`), lists the workspaces with `config.list_workspaces`, and proposes one
App scope per workspace with UI (a UI framework dependency or a File UI under it): the directories that hold it, frameworks, the
Tailwind version its `package.json` declares, component libraries, and the Profiles `config.detect_profiles` finds.
A repo without workspaces is one App scope read from the root `package.json`. A directory in no workspace (for
example a vendored sample with its own `package.json`) is never proposed as `sourceRoots`.
`hasUi` needs UI evidence: a File UI by suffix or a UI framework; script files alone are none, nor are template files that
write HTML (a mail service has them). In a project with a UI those templates are File UI like any other (`ProjectScan.is_ui`).
The alpha.1 fields (`hasUi`, `suggestedProfile`, `frameworks`, `uiExtensions`, ...) stay; the 500-file cap and its
`filesScanned` / `boundedScanCapped` fields are gone. `cli` passes the result to `lifecycle.init_project` (AD-6).
Story 5.3 (E2E-03): each App scope adds `uiExtensions` / `unsupportedExtensions` (File UI suffixes under its source
roots, and those no installed Source adapter reads); the top-level `unsupportedExtensions` maps App scope -> them.
`suggestedGeneratedRoots`: the `config.SEEDED_GENERATED_ROOTS` that are real directories of the repo (not symlinks),
so `init` never seeds a generated root verify would refuse as `MISSING_PATH`.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Sequence

from ..config import (FRAMEWORK_PROFILES, IMPLICIT_APP_SCOPE_NAME, SECONDARY_SOURCE_DIRS, SEEDED_GENERATED_ROOTS,
                      SHADCN_MANIFEST_FILE, Workspace, dependency_names, detect_profiles, in_framework_globs, is_ui_file,
                      list_workspaces, unsupported_suffixes,
                      workspace_patterns)
from ..kernel import InvalidError
from .stack_scan import ROOT_DIR, ProjectScan, scan_project

# Dependency -> framework name reported (alpha.1 names, plus `vite`, Story 5.2).
FRAMEWORK_DEPENDENCIES: dict[str, str] = {
    "react": "react", "next": "next", "vue": "vue", "nuxt": "nuxt", "svelte": "svelte", "@sveltejs/kit": "svelte",
    "tailwindcss": "tailwindcss", "astro": "astro", "react-native": "react-native", "vite": "vite",
}
# Config files that name a framework even when the dependency is hoisted to the workspace root.
FRAMEWORK_CONFIG_PREFIXES: dict[str, str] = {"vite.config.": "vite", "next.config.": "next"}
# Dependencies that make a workspace a UI workspace (rendering libraries).
UI_FRAMEWORK_DEPENDENCIES = frozenset({
    "react", "react-dom", "next", "vue", "nuxt", "svelte", "@sveltejs/kit", "astro", "react-native", "preact",
    "solid-js", "@angular/core", "lit",
})
# Reported frameworks that build or bundle but render nothing: a library or a backend uses them too.
BUILD_TOOL_FRAMEWORKS = frozenset({"vite"})
# Component library -> dependency patterns (prefix `@scope/` means every package of that scope).
COMPONENT_LIBRARY_DEPENDENCIES: dict[str, tuple[str, ...]] = {
    "radix": ("@radix-ui/",), "mui": ("@mui/material", "@mui/joy", "@mui/base"), "antd": ("antd",),
}
SHADCN_LIBRARY = "shadcn"
TAILWIND_DEPENDENCY = "tailwindcss"
SOURCE_DIR = "src"
OUTSIDE_ROOTS_FIELD = "uiFilesOutsideSourceRoots"  # File UI of the workspace outside the proposed `sourceRoots`
# alpha.1 detection kept for the top-level fields.
BACKEND_MARKERS = ("pyproject.toml", "go.mod", "Cargo.toml", "pom.xml", "requirements.txt")
COUNTED_EXTENSIONS = (".html", ".css", ".scss", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".vue", ".svelte")
UNSUPPORTED_FOR_CSS_HTML = (".jsx", ".tsx", ".vue", ".svelte", ".scss", ".ts")
COMPONENT_DIR_NAMES = ("components", "ui", "design-system", "widgets")
COMPONENT_DIRS_SHOWN = 20  # alpha.1 cap of the `componentDirs` list
FALLBACK_PROFILE_CSS_HTML = "landing-content"  # alpha.1 suggestion without Profile signals
FALLBACK_PROFILE = "saas-erp-crm"


def _holds(directory: str, path: str) -> bool:
    return directory == ROOT_DIR or path == directory or path.startswith(directory + "/")


def _versions(manifest: Mapping[str, Any] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for field in ("peerDependencies", "optionalDependencies", "devDependencies", "dependencies"):
        value = (manifest or {}).get(field)
        if isinstance(value, Mapping):
            out.update({str(k): str(v) for k, v in value.items()})
    return out


def _frameworks(deps: Sequence[str], files: Sequence[str], directory: str) -> list[str]:
    found = {FRAMEWORK_DEPENDENCIES[d] for d in deps if d in FRAMEWORK_DEPENDENCIES}
    for f in files:
        name = PurePosixPath(f)
        if name.parent.as_posix() == directory:
            found.update(fw for prefix, fw in FRAMEWORK_CONFIG_PREFIXES.items() if name.name.startswith(prefix))
    return sorted(found)


def _component_libraries(deps: Sequence[str], directory: str, files: set[str]) -> list[str]:
    libs = {lib for lib, pats in COMPONENT_LIBRARY_DEPENDENCIES.items()
            for d in deps for p in pats if (d.startswith(p) if p.endswith("/") else d == p)}
    shadcn = SHADCN_MANIFEST_FILE if directory == ROOT_DIR else f"{directory}/{SHADCN_MANIFEST_FILE}"
    if shadcn in files:
        libs.add(SHADCN_LIBRARY)
    return sorted(libs)


def _scope_name(ws: Workspace, taken: set[str]) -> str:
    base = PurePosixPath(ws.path).name if ws.path != ROOT_DIR else IMPLICIT_APP_SCOPE_NAME
    name = base if base not in taken else ws.path.replace("/", "-")
    taken.add(name)
    return name


def _source_roots(ws: Workspace, ui_files: Sequence[str], dirs: set[str]) -> list[str]:
    """Where the File UI of the workspace really are: its first-level directories holding some, `src` first (`src` alone
    while there is no File UI yet). Hidden directories, `generatedRoots` and those holding only tests or stories are
    left out; served assets, documents and tests (`SECONDARY_SOURCE_DIRS`) too, unless a Source adapter would then read
    nothing. Without `src`, a workspace is its own source root, and the project root gets `.` only when all File UI lie at
    the root itself: `.` is never a good source root (it holds the Runtime and `generatedRoots`)."""
    prefix = "" if ws.path == ROOT_DIR else f"{ws.path}/"
    held: dict[str, bool] = {}  # first-level directory -> holds a File UI by suffix (not only templates)
    for rel in (f[len(prefix):] for f in ui_files if not in_framework_globs(f)):
        name, slash, _ = rel.partition("/")
        if slash and not name.startswith(".") and name not in SEEDED_GENERATED_ROOTS:
            held[name] = held.get(name, False) or is_ui_file(rel)
    if SOURCE_DIR not in held and prefix + SOURCE_DIR in dirs and not ui_files:
        return [prefix + SOURCE_DIR]
    if SOURCE_DIR not in held and prefix:
        return [ws.path]
    main = {name for name in held if name not in SECONDARY_SOURCE_DIRS}
    chosen = main if any(held[name] for name in main) else set(held)
    return [prefix + name for name in sorted(chosen, key=lambda n: (n != SOURCE_DIR, n))] or [ROOT_DIR]


def _app_scope(ws: Workspace, ws_files: list[str], scan: ProjectScan, workspaces: Sequence[Workspace],
               taken: set[str], all_files: set[str]) -> dict[str, Any] | None:
    manifest = scan.manifests.get(ws.path)
    deps = dependency_names(manifest)
    if not (set(deps) & UI_FRAMEWORK_DEPENDENCIES or any(is_ui_file(f) for f in ws_files)):
        return None
    ui_files = [f for f in ws_files if scan.is_ui(f)]
    source_roots = _source_roots(ws, ui_files, scan.dirs)
    tailwind = _versions(manifest).get(TAILWIND_DEPENDENCY) or _versions(scan.manifests.get(ROOT_DIR)).get(TAILWIND_DEPENDENCY)
    scope_files = [f for f in ws_files if any(_holds(r, f) for r in source_roots)]
    detection = detect_profiles(source_roots, scope_files, workspaces=workspaces, manifests=scan.manifests)
    # Story 5.3 (E2E-03): File UI suffixes under the source root, and those no installed Source adapter reads.
    ui_exts = Counter(PurePosixPath(f).suffix.lower() for f in scope_files if scan.is_ui(f))
    return {"name": _scope_name(ws, taken), "package": ws.name, "path": ws.path, "sourceRoots": source_roots,
            "frameworks": _frameworks(deps, ws_files, ws.path), "tailwindVersion": tailwind,
            "componentLibraries": _component_libraries(deps, ws.path, all_files), **detection.as_json(),
            "uiExtensions": {e: ui_exts[e] for e in sorted(ui_exts)}, "unsupportedExtensions": unsupported_suffixes(ui_exts),
            OUTSIDE_ROOTS_FIELD: len(ui_files) - sum(ui_exts.values())}


def project_workspaces(scan: ProjectScan) -> tuple[tuple[Workspace, ...], list[str]]:
    errors: list[str] = []
    try:
        patterns = workspace_patterns(scan.manifests.get(ROOT_DIR), scan.pnpm_workspace_text)
    except InvalidError as e:  # a broken pnpm-workspace.yaml: reported, then package.json#workspaces is read
        errors.append(str(e))
        patterns = workspace_patterns(scan.manifests.get(ROOT_DIR), None)
    return list_workspaces(patterns, scan.manifests), errors


def _proposed_scopes(scan: ProjectScan, workspaces: tuple[Workspace, ...]) -> list[dict[str, Any]]:
    owners = workspaces or (Workspace(str((scan.manifests.get(ROOT_DIR) or {}).get("name") or ROOT_DIR), ROOT_DIR),)
    by_ws: dict[str, list[str]] = {w.path: [] for w in owners}
    for f in scan.files:
        holding = [w.path for w in owners if _holds(w.path, f)]
        if holding:
            by_ws[max(holding, key=len)].append(f)
    taken: set[str] = set()
    all_files = set(scan.files)
    scopes = [_app_scope(w, by_ws[w.path], scan, workspaces, taken, all_files) for w in owners]
    return [s for s in scopes if s is not None]


def _suggested_profile(scopes: list[dict[str, Any]], has_css_html: bool, frameworks: list[str]) -> str:
    counts = Counter(p for s in scopes for p in s["detectedProfiles"])
    if counts:
        return max(FRAMEWORK_PROFILES, key=lambda p: (counts[p], -FRAMEWORK_PROFILES.index(p)))
    return FALLBACK_PROFILE_CSS_HTML if (has_css_html and not frameworks) else FALLBACK_PROFILE


def _generated_roots(project_root: Path) -> list[str]:
    root = Path(project_root)
    return [r for r in SEEDED_GENERATED_ROOTS if not (root / r).is_symlink() and (root / r).is_dir()]


def detect_stack(project_root: Path, scan: ProjectScan | None = None) -> dict[str, Any]:
    scan = scan or scan_project(project_root)
    workspaces, errors = project_workspaces(scan)
    scopes = _proposed_scopes(scan, workspaces)
    root_files = [f for f in scan.files if "/" not in f]
    frameworks = sorted({*_frameworks(dependency_names(scan.manifests.get(ROOT_DIR)), root_files, ROOT_DIR),
                         *(fw for s in scopes for fw in s["frameworks"])})
    ui_exts = dict(Counter(e for e in (PurePosixPath(f).suffix.lower() for f in scan.files) if e in COUNTED_EXTENSIONS))
    # Script files (`.js`, `.ts`, ...) are counted but prove nothing: a backend or a CLI has them too. A File UI does
    # (verify refuses `no-ui` for one), and so does a UI framework (its UI may live in `.js` files).
    has_ui = bool(scopes) or bool(set(frameworks) - BUILD_TOOL_FRAMEWORKS) or any(is_ui_file(f) for f in scan.files)
    has_css_html = bool(ui_exts.get(".css") or ui_exts.get(".html"))
    component_dirs = sorted(d for d in scan.dirs if PurePosixPath(d).name.lower() in COMPONENT_DIR_NAMES)
    return {
        "hasUi": has_ui,
        "suggestedPlatform": "web" if has_ui else "no-ui",
        "suggestedProfile": _suggested_profile(scopes, has_css_html, frameworks) if has_ui else "",
        "frameworks": frameworks,
        "backendMarkers": [m for m in BACKEND_MARKERS if m in root_files],
        "uiExtensions": {e: ui_exts[e] for e in sorted(ui_exts)},
        "unsupportedExtensionsForCssHtmlAdapter": sorted(e for e in UNSUPPORTED_FOR_CSS_HTML if ui_exts.get(e)),
        "componentDirs": component_dirs[:COMPONENT_DIRS_SHOWN],
        "workspaces": [w.as_json() for w in workspaces],
        "appScopes": scopes,
        "suggestedSourceRoots": [r for s in scopes for r in s["sourceRoots"]],
        "suggestedGeneratedRoots": _generated_roots(project_root),
        # Story 5.3 (E2E-03): App scope name -> its File UI suffixes no installed Source adapter reads.
        "unsupportedExtensions": {s["name"]: s["unsupportedExtensions"] for s in scopes if s["unsupportedExtensions"]},
        "manifestErrors": scan.manifest_errors + errors,
    }

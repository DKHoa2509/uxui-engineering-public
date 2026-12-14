"""Synthetic monorepo of Story 5.2 (FR-24; audit MV-11), written into a test's temporary directory.

`pnpm-workspace.yaml` (`apps/*`, `packages/*`) or `package.json#workspaces` (`npm=True`); a Vite + React + Tailwind 3
app with `components.json` (`apps/web`), a Next.js app (`apps/site`), a shared UI package (`packages/ui`), a package
without UI (`packages/utils`), `docs/vendor-sample/` with its own `package.json` and 50 `.tsx` files in no workspace,
and the build/dependency directories stack detection must never enter (`SKIPPED_DIRS`), each holding a
`package.json` and `.tsx` files that would change the result if read. Built at test time: `node_modules/` and
`dist/` are git-ignored in this repository.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SKIPPED_DIRS = ("node_modules", "dist", ".next", "out", ".turbo", "coverage", "storybook-static")
VENDOR_SAMPLE = "docs/vendor-sample"
VENDOR_SAMPLE_FILES = 50
WORKSPACE_GLOBS = ("apps/*", "packages/*")
WEB_TAILWIND = "^3.4.19"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _manifest(path: Path, doc: dict[str, Any]) -> None:
    _write(path / "package.json", json.dumps(doc, indent=2) + "\n")


def build_monorepo(root: Path, *, npm: bool = False) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    top: dict[str, Any] = {"name": "fixture-monorepo", "private": True}
    if npm:
        top["workspaces"] = list(WORKSPACE_GLOBS)
    else:
        _write(root / "pnpm-workspace.yaml", "packages:\n" + "".join(f"  - '{g}'\n" for g in WORKSPACE_GLOBS))
    _manifest(root, top)
    web = root / "apps/web"
    _manifest(web, {"name": "web", "dependencies": {"react": "^19.2.3", "react-dom": "^19.2.3",
                                                     "@radix-ui/react-dialog": "^1.1.0",
                                                     "@tanstack/react-table": "^8.21.3"},
                    "devDependencies": {"vite": "^8.3.1", "tailwindcss": WEB_TAILWIND}})
    _write(web / "components.json", json.dumps({"style": "default", "tsx": True}) + "\n")
    _write(web / "vite.config.ts", "export default {}\n")
    _write(web / "tailwind.config.js", "module.exports = { content: ['./src/**/*.tsx'] }\n")
    _write(web / "src/App.tsx", "export const App = () => <main className='p-4' />\n")
    _write(web / "src/index.css", "@tailwind base;\n")
    site = root / "apps/site"
    _manifest(site, {"name": "site", "dependencies": {"next": "^16.0.0", "react": "^19.2.3", "@mui/material": "^7.0.0"}})
    _write(site / "next.config.js", "module.exports = {}\n")
    _write(site / "src/app/page.tsx", "export default function Page() { return <main /> }\n")
    ui = root / "packages/ui"
    _manifest(ui, {"name": "@fixture/ui", "peerDependencies": {"react": "^19.0.0"}, "dependencies": {"antd": "^5.0.0"}})
    _write(ui / "src/Button.tsx", "export const Button = () => <button />\n")
    utils = root / "packages/utils"
    _manifest(utils, {"name": "@fixture/utils", "dependencies": {"zod": "^4.0.0"}})
    _write(utils / "src/index.ts", "export const one = 1\n")
    vendor = root / VENDOR_SAMPLE
    _manifest(vendor, {"name": "vendor-sample", "dependencies": {"react": "^18.0.0"}})
    for i in range(VENDOR_SAMPLE_FILES):
        _write(vendor / f"src/Sample{i:02d}.tsx", f"export const S{i} = () => <div />\n")
    for base in (root, web):
        for name in SKIPPED_DIRS:
            d = base / name
            _manifest(d / "trap", {"name": f"trap-{name}", "dependencies": {"vue": "^3.0.0", "openai": "^5.0.0"}})
            _write(d / "trap/Trap.tsx", "export const Trap = () => null\n")
            _write(d / "trap/pos/Register.vue", "<template />\n")
    return root

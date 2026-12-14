"""The synthetic project of the Story 6.10b benchmark (NFR-1, TR-21): the Chuẩn đích's file counts, generated.

`TARGET` holds the target repo's counts (about 7,000 File UI `.tsx`/`.css`; 8,897 `.ts` files in `apps/` and
`packages/`, rounded to 8,900); a share of the `.ts` files calls `cn()`/`cva()` (read by the Story 6.4 class-string
step), the rest does not (skipped by the Story 6.10a pre-filter). Files spread over `apps/*` and `packages/*`.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

TSX_SHARE = 5  # of every 7 File UI, 5 are `.tsx` and 2 `.css` (a React monorepo: components and their styles)
UI_PARTS = 7
MERGE_SHARE_PERCENT = 30  # `.ts` files calling `cn()`/`cva()` (variants, class helpers); the rest is plain logic
PERCENT = 100
WORKSPACES = 10  # `apps/app0..4`, `packages/pkg0..4`
FILES_PER_DIR = 50  # files per folder, like feature folders


@dataclass(frozen=True)
class Shape:
    ui_files: int
    ts_files: int
    test_files: int = 0  # Story 7.6a: Framework test files (`__tests__/`), so every run builds the import graph

    def scaled(self, divisor: int) -> Shape:
        tests = max(1, self.test_files // divisor) if self.test_files else 0
        return Shape(max(UI_PARTS, self.ui_files // divisor), max(1, self.ts_files // divisor), tests)


# Story 7.6a: the target repo has `__tests__` files beside its components (10% here); nothing imports them, so they are
# not File UI, but the import graph over every JS/TS file is built in every run, as on the target (AD-9).
TARGET = Shape(ui_files=7_000, ts_files=8_900, test_files=700)

TSX = """import {{ cn }} from "@/lib/cn";
import {{ buttonVariants }} from "./variants{i}";

export function Card{i}({{ title, active }}: {{ title: string; active: boolean }}) {{
  return (
    <section className={{cn("rounded-md border p-4", active && "bg-[var(--ds-semantic-color-surface-raised)]")}}>
      <h2 className="text-lg font-semibold">{{title}}</h2>
      <button className={{buttonVariants({{ size: "sm" }})}} style={{{{ marginTop: 8 }}}}>Open</button>
      <p style={{{{ color: "var(--ds-semantic-color-text-muted)" }}}}>Item {i}</p>
    </section>
  );
}}
"""
CSS = """.card-{i} {{
  color: var(--ds-semantic-color-text-primary);
  padding: var(--ds-semantic-space-inset-md);
  border-radius: var(--ds-semantic-radius-md);
}}
.card-{i}:hover {{ background: var(--ds-semantic-color-surface-raised); }}
"""
TS_MERGE = """import {{ cva }} from "class-variance-authority";

export const variants{i} = cva("inline-flex items-center rounded-md", {{
  variants: {{ size: {{ sm: "h-8 px-3 text-sm", lg: "h-10 px-6" }} }},
  defaultVariants: {{ size: "sm" }},
}});
"""
TEST = """import {{ Card{i} }} from "../Card{i}";

export const renders{i} = () => <Card{i} title="t" active />;
"""
TS_PLAIN = """export interface Row{i} {{ id: string; total: number; createdAt: string }}

export function sum{i}(rows: Row{i}[]): number {{
  return rows.reduce((acc, row) => acc + row.total, 0);
}}

export const PAGE_SIZE_{i} = 50;
"""


def _dir(kind: str, i: int) -> str:
    workspace = i % WORKSPACES
    root = f"apps/app{workspace}" if workspace < WORKSPACES // 2 else f"packages/pkg{workspace}"
    return f"{root}/src/{kind}/d{i // FILES_PER_DIR}"


def files(shape: Shape) -> dict[str, str]:
    """Project-relative path -> text of every generated file."""
    out: dict[str, str] = {"apps/app0/src/lib/cn.ts": "export const cn = (...a: unknown[]) => a.join(' ');\n"}
    tests = 0
    for i in range(shape.ui_files):
        if i % UI_PARTS < TSX_SHARE:
            out[f"{_dir('components', i)}/Card{i}.tsx"] = TSX.format(i=i)
            if tests < shape.test_files:
                out[f"{_dir('components', i)}/__tests__/Card{i}.test.tsx"] = TEST.format(i=i)
                tests += 1
        else:
            out[f"{_dir('styles', i)}/card{i}.css"] = CSS.format(i=i)
    for i in range(shape.ts_files):
        merge = i % PERCENT < MERGE_SHARE_PERCENT
        out[f"{_dir('lib', i)}/{'variants' if merge else 'model'}{i}.ts"] = (TS_MERGE if merge else TS_PLAIN).format(i=i)
    return out


def write_files(root: Path, texts: dict[str, str]) -> None:
    for rel, text in texts.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def touch(root: Path, rels: list[str], round_no: int) -> None:
    """Change each file (a trailing comment), so `changed`/`staged` see them and the cache key changes."""
    for rel in rels:
        path = root / rel
        path.write_text(path.read_text(encoding="utf-8") + f"/* edit {round_no} */\n", encoding="utf-8", newline="\n")

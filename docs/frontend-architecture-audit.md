# Frontend architecture audit: delivery plan and acceptance contract

## Problem and scope

A visual review can miss a duplicated layout, a token override or a shared component
that reaches into a single app. As a maintainer I need a read-only, evidence-backed
map of ownership and imports before deciding whether to change anything. Extend the
existing `uxui-audit` workflow; no new command, parser, dependency or mandatory tree.

## Decisions and implementation order

1. Define executable contracts for web-only advisory rules, task routing in English
   and Vietnamese, pin isolation, provenance and generated Host skills.
2. Add `ARC-001`–`ARC-005` to Core and its metadata. Use the project's actual
   resolver, entry points and exceptions as evidence, not folder-name guesses.
   Keep platform facts, engineering advice and project-specific policy separate.
3. Route `audit` and explicit architecture requests to the new family. Ask for
   file and line evidence, scope gaps, risks, alternatives and incremental fixes.
   Keep the existing verifier's claims and mandatory floor unchanged.
4. Regenerate the index, stamps, Skills, adapters, tokens and Runtime via the
   repository tools. Append a new trust pin; never retarget an old version.
5. Run package, drift, routing, skill and public regression gates. Rehearse a
   previous-pin upgrade including dry run, repeat, rollback and preserved local
   customizations. The release workflow and its SM-1 gate remain separate checks.

## Acceptance scenarios

| Given | Expected audit outcome |
|---|---|
| One-screen helper colocated with its route | No finding based on its folder alone. Identify who owns it. |
| Two visually identical buttons with different effects | Reuse the primitive when justified, not a shared business workflow. |
| UI imports an app store via an alias and a barrel | Show the resolved runtime chain and an injection alternative. |
| Supported public subpath or erased type import | Do not label as private entry or runtime cycle without evidence. |
| Dynamic target unknown, excluded vendor, older pin or partial sample | Report the gap and next check; no whole-system PASS. |
| An approved repository policy conflicts with advice | Cite its scope and exception; do not demote law, Host or the mandatory floor. |
| No web UI in scope | No architecture gate; explain non-applicability. |

**Visual Acceptance Matrix:** N/A. This changes a rule catalog and text-only audit
workflow, not a screen, route, theme, widget or interaction. When the audited project
requires visual evidence, apply its own screen × state × viewport × theme matrix
and identify gaps separately from import analysis.

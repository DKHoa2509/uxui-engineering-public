# Token bridge

For a repo that already has its own design tokens. The bridge maps each of your CSS custom properties to the Framework role it plays, so `uxui verify` can check code written with `var(--your-token)`. It exempts nothing: contrast is still measured, an unknown key stops the run, and no key can disable a Check. The rule is [FND-001](../core/foundations.md); a new project uses the Framework [tokens](../tokens/README.md) directly.

`uxui init` drafts an empty `governance/token-bridge.json` in your repo (the path is `paths.tokenBridge` of `design.config.json`). Without a mapping the file changes nothing.

## Example

A start, not a complete bridge: map every colour role your UI uses, or contrast stays partly unmeasured.

```json
{
  "schemaVersion": 1,
  "owner": "Design lead",
  "reviewer": "Accessibility lead",
  "approvedOn": "2026-12-22",
  "approvedDigest": "",
  "mappings": {
    "--primary": "semantic.color.action.primary.bg",
    "--border": ["semantic.color.border.divider", "component.table.divider"]
  },
  "tokenSources": ["src/styles/tokens.css"],
  "themes": {"light": ":root", "dark": ".dark"},
  "density": {"coarse": "@media (pointer: coarse)"},
  "scopes": [
    {
      "name": "default",
      "mappings": {"--sidebar": "semantic.color.chrome.bg", "--sidebar-foreground": "semantic.color.chrome.fg"},
      "tokenSources": ["packages/ui/**/*.css"]
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `schemaVersion` | Always `1` (required) |
| `mappings` | Required. Your property (`--name`, not `--ds-*`) → one role or a list of roles. A role is a full `semantic.*` or `component.*` path that exists in the Framework tokens; a primitive is refused |
| `tokenSources` | The `.css` files (paths or globs, relative to the repo) that define those properties. Later entries win |
| `themes` | Theme name → the selector your CSS uses for it |
| `density` | Density name → the selector or `@media` condition your CSS uses for it |
| `scopes` | Per App scope: `name` (a name in `scopes[]` of `design.config.json`), `mappings` laid over the root ones, and extra `tokenSources` (for example a shared package) |
| `owner`, `reviewer` | Who maintains the mapping, and a different person who approved it |
| `approvedOn` | Approval date, `YYYY-MM-DD` |
| `approvedDigest` | The digest of the content that was approved (see below) |
| `$comment` | Free text, ignored |

Any other key, an unknown role or a token source that is not `.css` is `TOKEN_BRIDGE_INVALID` (exit 2); `tokenBridgeErrors` lists every entry in error.

## Approve it

1. Fill in `mappings` and `tokenSources`, then `owner`, `reviewer` and `approvedOn`.
2. Run `uxui doctor --json` and read `tokenBridgeDigest`.
3. After the review, the reviewer copies that value into `approvedDigest`.

The digest covers `mappings`, `tokenSources`, `themes`, `density` and `scopes`. Changing any of them voids the approval: review again and record the new digest. The Framework cannot check who approved, so keep the approval in a reviewed pull request.

## What verify reports

| Bridge | Result |
|---|---|
| No mapping | No effect |
| Mapped, approval missing or out of date | At best `NO_NEW_ISSUES` with `TOKEN_BRIDGE_UNAPPROVED`; `detail` says what is missing |
| Mapped, but some colour roles are not | `PARTIAL` with `TOKEN_ROLE_UNMAPPED`: the contrast pairs of those roles are not measured. `tokenContrast[].missingRoles` of verify and `tokenRolesUnmapped` of `uxui doctor --json` list the roles. The app chrome roles (`semantic.color.chrome.*`), `semantic.color.text.danger`, `semantic.color.selection.border` and the status icons (`semantic.color.status.*.icon`) are optional: measured once mapped, never listed as missing |
| Mapped and approved | At best `NO_NEW_ISSUES` with `TOKEN_BRIDGE_ACTIVE`, never `PASS` |

`NO_NEW_ISSUES` gives exit 1 with `--release`, `PARTIAL` exit 3. Only a repo that uses the Framework tokens can get `PASS`.

[Back to the Rulebook](../RULEBOOK.md)

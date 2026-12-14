# Token migration — v1.2 → v2.0

Breaking names. Choose semantic purpose, not automatic string replacement. Original 118 tokens remain in archive. Map representative families below; review every consumer usage and theme before removing old aliases. Do not map ambiguous border blindly.

| v1.2 CSS name / family | v2.0 |
|---|---|
| `--color-action-primary` | `--ds-semantic-color-action-primary-bg` |
| `--color-action-primary-hover` | `--ds-semantic-color-action-primary-hover` |
| `--color-action-primary-text` | `--ds-semantic-color-action-primary-fg` |
| `--color-bg-page/surface/subtle` | `--ds-semantic-color-bg-page/surface/subtle` (choose one) |
| `--color-text-primary/secondary/muted` | `--ds-semantic-color-text-primary/secondary/muted` |
| `--color-border-default` | Divider: `--ds-semantic-color-border-divider`; input/control: `--ds-semantic-color-border-control` |
| `--color-border-strong` | Choose `--ds-semantic-color-border-control` if meaningful boundary |
| `--color-focus-ring` | `--ds-semantic-color-focus-ring` |
| `--color-success-text/bg/border` etc. | `--ds-semantic-color-status-success-fg/bg/border` (one property at a time; warning/danger/info similarly) |
| `--font-size-base` | `--ds-semantic-font-body` |
| `--font-size-sm` | `--ds-semantic-font-helper` or body/control in compact context |
| `--font-size-xs/lg/xl/2xl/3xl/4xl/5xl` | caption/lead/heading-small/heading-medium/heading-large/display/hero |
| `--space-4` (16px) | choose semantic spacing by use; card-padding, control-padding-x, stack-gap etc. |
| `--space-card-padding` | `--ds-semantic-space-card-padding` |
| `--space-section-gap` | `--ds-semantic-space-section-gap` |
| `--radius-control` | `--ds-semantic-radius-control` |
| `--shadow-sm` | `--ds-semantic-shadow-sm` |
| `--motion-duration-base` | `--ds-semantic-motion-base` |
| `--size-touch-target` | `--ds-semantic-size-hit-target` (set correct density; test actual hit area) |
| `--size-button-height-md` / `--size-input-height` | component button-height / input-height aliases |
| `--z-index-*` | `--ds-semantic-layer-*` |

Primitive scale names and raw numeric values are not public component API. For old CSS not in this table, inspect `tokens.json` and `rule-index.json` by purpose. Transitional aliases may be added in consuming repo with owner, deadline, tests and deprecation notice; not included automatically.

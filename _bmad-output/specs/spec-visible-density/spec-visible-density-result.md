---
status: built
interactive: false
review: medium
baseline_revision: 7846c92
---

# Result: visible density, button roles and copied parts

## Verification & AC Proof

| ID | Implementation | Test |
|---|---|---|
| AC-1 | `uxui_cli/tokens/control_box.py` | `tests/test_tokens_control_box_and_roles.py` |
| AC-2 | `optional` pairs in `tokens/contrast-pairs.json` | `tests/test_verify_token_contrast.py`, `tests/test_verify_shared_token_package.py` (counts unchanged) |
| AC-3 | `uxui_cli/verify/checks/field_border.py`, `divider_borders.py` | `tests/test_verify_field_border*.py` |
| AC-4 | `uxui_cli/verify/component_builds.py` | `tests/test_verify_component_builds.py` |
| AC-5 | `testing/density-probe.md` | `tools/density_probe_check.py`, job `phone-probe` |
| AC-6 | `core/`, `patterns/`, `profiles/` | `tests/test_density_rules.py`, `tests/test_context_compact.py` |
| AC-7 | `uxui_cli/hosts/skill_specs_*.py` | `tests/test_density_rules.py`, `tools/validate_skills.py` |

All tests run on GitHub Actions (pull request #26); none ran on the maintainer's machine.

## Review

Two independent reviews, then one of the fix pass. Confirmed and fixed: false `field-border` reports (per-side corrections, `:where`,
several `:not`, fields disabled through an ancestor), a quadratic lookup, false probe reports (rows in a horizontal scroller, filters
that are not the cause), checker cases that could not fail. Left as documented limits of the Check: a side turned off and restored by a
third rule, media queries that imply each other, resets in a declared lower layer.

NOT VERIFIED: a real phone; the height of a date input; the effect on the working speed of real users.

Found while preparing the release: the exact specificity also changes which parent background `declaration-contrast` measures on,
so `field-border` is not the only change that can turn `PASS` into `FAIL`; a test and a changelog line were added.

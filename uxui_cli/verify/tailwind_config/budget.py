"""Evaluation budget of the static config reader (Story 6.7 security follow-up; AD-2, AD-11).

A config is data the repo controls: its expressions are bounded by depth (`js_values.MAX_DEPTH`) and here by work and
size, per run. Every value node is evaluated once per module (cached by `JsModule`); each evaluation is one visit, at
most `MAX_EVALUATION_VISITS` in a run. A value's size counts string characters (keys included) plus one per object or array entry,
shared parts counted once per path (a `{a: x, b: x}` chain doubles): a value over `MAX_VALUE_SIZE`, or a `+` whose
result would be, is `Unread(BUDGET_REASON)` -> `tailwindUnresolved`, `TAILWIND_CONFIG_UNRESOLVED` (never PASS).
What a run builds is bounded too (`spend`): characters of each `+` result and entries of each object or array literal
count once, at most `MAX_TOTAL_SIZE` in a run, so many distinct copies of a large value (`s + 'a'`, `{ ...big }`)
cannot exhaust time or memory either. A key is at most `MAX_KEY_LENGTH` characters (longer: `Unread`), keys count in
a value's size, and the names and key paths `theme_build` joins from them are charged too (`spend_or_raise`): over
budget there, `BudgetExceeded` -> the candidate is one unresolved part (`NOT_RUN`).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

# Value nodes evaluated in one run: a real config tree (presets included) has a few thousand.
MAX_EVALUATION_VISITS = 200_000
# Characters plus entries of one value: the Tailwind default theme is about 20 000.
MAX_VALUE_SIZE = 1_000_000
# Characters and entries built in one run (sum over every `+`, object and array): a few times the largest real config.
MAX_TOTAL_SIZE = 8_000_000
# Characters of one object key: real theme keys are short names (`primary`, `2xl`, `DEFAULT`).
MAX_KEY_LENGTH = 256
BUDGET_REASON = "evaluation budget exceeded"
KEY_TOO_LONG_REASON = f"object key longer than {MAX_KEY_LENGTH} characters"


class BudgetExceeded(Exception):
    """Raised by `Budget.spend_or_raise` where a partial result cannot be marked `Unread` (theme names, key paths)."""


class Budget:
    """Visits and value sizes of one run (one `ModuleReader`)."""

    def __init__(self) -> None:
        self.visits = 0
        self.spent = 0
        self._sizes: dict[int, int] = {}
        self._keep: list[Any] = []  # keeps measured containers alive, so their `id` stays theirs

    def visit(self) -> bool:
        """Count one evaluation; False once the run is over budget."""
        self.visits += 1
        return self.visits <= MAX_EVALUATION_VISITS

    def spend(self, amount: int) -> bool:
        """Count `amount` characters or entries built; False once the run is over budget (nothing more is built)."""
        if self.spent + amount > MAX_TOTAL_SIZE:
            return False
        self.spent += amount
        return True

    def spend_or_raise(self, amount: int) -> None:
        if not self.spend(amount):
            raise BudgetExceeded(BUDGET_REASON)

    def size(self, value: Any) -> int:
        if isinstance(value, str):
            return len(value)
        if not isinstance(value, (Mapping, list)):
            return 1
        key = id(value)
        if key not in self._sizes:
            pairs = value.items() if isinstance(value, Mapping) else (("", item) for item in value)
            total = 1
            for name, item in pairs:
                total += len(name) + self.size(item)  # a key counts like a string
                if total > MAX_VALUE_SIZE:
                    break
            self._sizes[key] = total
            self._keep.append(value)
        return self._sizes[key]

    def too_big(self, value: Any) -> bool:
        return self.size(value) > MAX_VALUE_SIZE

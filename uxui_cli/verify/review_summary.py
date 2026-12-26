"""`consistencySignals` as short lines for a person at a terminal (feedback on alpha.11, point 51: nobody read them in the
JSON). `uxui verify` without `--json` and `--format` writes them to stderr; stdout stays the one Envelope document."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .component_builds import REPEATED_COMPONENT_BUILDS
from .consistency_signals import CONSISTENCY_SIGNALS_FIELD

REVIEW_PREFIX = "Review: "
_ADVICE = {
    "dangerTextOffStatus": "use --ds-semantic-color-text-danger, in a button --ds-component-button-danger-quiet-fg",
    "dividerButtonBorders": "the divider color is decorative, nothing holds it to 3:1",
    "largeControlSizes": "compact controls are lower for a mouse and 44px for a finger by themselves",
    "stickyWithoutScrollPadding": "give the box that scrolls a scroll-padding as high as the bar",
    "wordBreakOnRoot": "set it on the text that needs it",
    REPEATED_COMPONENT_BUILDS: "build it once and import it",
}


def _printable(text: str) -> str:
    """A file name may hold control characters, which a terminal would obey."""
    return "".join(c if c.isprintable() else "?" for c in text)


def _counted(count: int, noun: str) -> str:
    return f"{count} {noun}" + ("" if count == 1 else "s")


def _files(item: Mapping[str, Any]) -> list[str]:
    return [item["file"]] if "file" in item else [f for f in item.get("files", []) if isinstance(f, str)]


def _summary(name: str, items: Sequence[Mapping[str, Any]]) -> str:
    if name == REPEATED_COMPONENT_BUILDS:
        return ", ".join(f"{i['component']} built in {i['fileCount']} CSS files" for i in items)
    files = list(dict.fromkeys(f for i in items for f in _files(i)))
    places = sum(i.get("count", 1) for i in items)
    return f"{_counted(places, 'place')} in {_counted(len(files), 'file')}, first {files[0] if files else '-'}"


def review_lines(envelope: Mapping[str, Any]) -> list[str]:
    """One line per consistency signal that is not empty; none for a run that read no file."""
    signals = envelope.get(CONSISTENCY_SIGNALS_FIELD) or {}
    return [_printable(f"{REVIEW_PREFIX}{name}: {_summary(name, items)}"
                       + (f" ({_ADVICE[name]})" if name in _ADVICE else ""))
            for name, items in signals.items() if items]

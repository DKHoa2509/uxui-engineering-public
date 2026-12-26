"""What the text of an event handler does, as far as it can be read without running it (plan alpha.13, 1e). Pure.

A handler is given as the adapters write an attribute: `{(e) => { e.stopPropagation(); open(id) }}` in JSX, `save()` in HTML.
Everything here answers for a text it knows by shape; any other text is an action nobody here can name.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_ARROW = re.compile(r"(?:async\s+)?(?:\(\s*(?:([\w$]+)\s*(?::[^()]*)?)?\)|([\w$]+))\s*=>\s*", re.DOTALL)
_FUNCTION = re.compile(r"function\s*[\w$]*\s*\(\s*([\w$]*)\s*(?::[^()]*)?\)\s*(?=\{)", re.DOTALL)
_NAME = re.compile(r"[\w$]+(?:\??\.[\w$]+)*")
_SPACE = re.compile(r"\s+")
_RETURN = re.compile(r"^\s*(?:return|void)\b")
_QUOTES = re.compile(r"""^(["'`])([^"'`\\]*)\1$""")
_STOPS = r"(?:nativeEvent\.)?(?:stopPropagation|stopImmediatePropagation|preventDefault)\(\)"
_FOCUS = r"(?:focus|select|blur)\((?:\{[^{}]*\})?\)"
_REF_FOCUS = re.compile(r"[\w$.]+\.current[?!]?\." + _FOCUS)
_REF_CLICK = re.compile(r"([\w$.]+)\.current[?!]?\.click\(\)")
_GOES = re.compile(r"(?:(?:[\w$]+\??\.)*(?:navigate|push|replace|visit|goto|assign)\(|window\.open\(|(?:window\.)?location(?:\.href)?=)")
_TARGET, _CURRENT_TARGET = re.compile(r"\.target\b"), re.compile(r"\.currentTarget\b")
_CLOSE_CALL = re.compile(r"\.close\(")
# Longest handler read: a longer one is an action nobody here can name.
MAX_HANDLER_CHARS = 4000


@dataclass(frozen=True)
class Handler:
    """`param`: the name the event has (None: none given); `steps`: its statements without spaces."""

    text: str
    param: str | None
    steps: tuple[str, ...]


def _braces(value: str, jsx: bool) -> str:
    value = value.strip()
    return value[1:-1].strip() if jsx and value.startswith("{") and value.endswith("}") else value


def read_handler(value: str | None, jsx: bool) -> Handler | None:
    """The handler in an attribute value; None when there is none or it is too long to read."""
    if value is None or len(value) > MAX_HANDLER_CHARS:
        return None
    text = _braces(value, jsx)
    m = _ARROW.match(text) or _FUNCTION.match(text)
    if m is None and jsx:  # `{onClose}`: a function by its name
        return Handler(text, None, (_SPACE.sub("", text) + "()",) if _NAME.fullmatch(text) else (_SPACE.sub("", text),))
    param = next((g for g in m.groups() if g), None) if m is not None else "event"
    body = text[m.end():].strip() if m is not None else text
    if m is not None and body.startswith("{") and body.endswith("}"):
        body = body[1:-1]
    steps = tuple(_SPACE.sub("", _RETURN.sub("", s)) for s in re.split(r"[;\n]", body) if s.strip())
    if len(steps) == 1 and param and steps[0].endswith(f"({param})") and _NAME.fullmatch(steps[0][:-len(param) - 2]):
        steps = (steps[0][:-len(param) - 2] + "()",)  # `(e) => onClose(e)` is `onClose`
    return Handler(text, param, steps)


def _event(handler: Handler) -> str:
    return re.escape(handler.param) if handler.param else r"(?!)"


def stops(handler: Handler, step: str) -> bool:
    return re.fullmatch(rf"(?:{_event(handler)}\??\.|event\.){_STOPS}", step) is not None


def is_idle(handler: Handler) -> bool:
    """The handler offers no action: it stops the event, or moves the focus to what was clicked or to a ref."""
    own = re.compile(rf"\(?{_event(handler)}\.(?:target|currentTarget)(?:as[\w.]+\))?\)?[?!]?\.{_FOCUS}")
    return bool(handler.steps) and all(stops(handler, s) or own.fullmatch(s) or _REF_FOCUS.fullmatch(s)
                                       for s in handler.steps)


def action(handler: Handler) -> str | None:
    """What the handler does once the event is stopped, comparable with another one's; None: nothing."""
    return ";".join(s for s in handler.steps if not stops(handler, s)) or None


def checks_target(handler: Handler) -> bool:
    """It compares what was clicked with the element itself, or looks around it: a click on a child may do nothing."""
    return (_TARGET.search(handler.text) is not None and _CURRENT_TARGET.search(handler.text) is not None) or (
        ".closest(" in handler.text)


def closes(handler: Handler) -> bool:
    """`dialog.close()`, or a click on the backdrop told by its target."""
    return _CLOSE_CALL.search(handler.text) is not None or (
        _TARGET.search(handler.text) is not None and _CURRENT_TARGET.search(handler.text) is not None)


def clicked_ref(handler: Handler) -> str | None:
    """`linkRef` of `() => linkRef.current?.click()`."""
    done = action(handler)
    m = _REF_CLICK.fullmatch(done) if done is not None else None
    return m.group(1) if m is not None else None


def expression(value: str | None, jsx: bool) -> str | None:
    """An attribute value as an expression without spaces, a string without its quotes."""
    if value is None:
        return None
    text = _SPACE.sub("", _braces(value, jsx))
    m = _QUOTES.match(text)
    return (m.group(2) if m is not None else text) or None


def goes_to(handler: Handler, destination: str) -> bool:
    """The one step of the handler goes to `destination` (an `expression`): `navigate(x)`, `location.href = x`."""
    done = action(handler)
    m = _GOES.match(done) if done is not None else None
    if done is None or m is None:
        return False
    rest = done[m.end():]
    for quote in ("", '"', "'", "`"):
        written = quote + destination + quote
        if rest.startswith(written):
            after = rest[len(written):]
            if after in ("", ")") or (after.startswith((",{", ',"', ",'")) and ";" not in after):
                return True
    return False

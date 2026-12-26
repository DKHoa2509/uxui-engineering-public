"""Plan alpha.13, 1e: a click handler on an element that is no control has another way for the keyboard, or it has not."""
from __future__ import annotations

import time

import pytest

from uxui_cli.verify import ElementFact, html_facts, jsx_facts

NONE, REACHED, NOT_SHOWN = None, "reached", "not-shown"
BUTTON = '<button type="button"{}>b</button>'
MAX_SECONDS = 10


def _jsx(body: str, before: str = "", after: str = "") -> list[str | None]:
    """The state of the one element marked `data-t`."""
    text = f"{before}\nexport function W(p: any) {{\n  return (\n{body}\n  );\n}}\n{after}\n"
    return [f.keyboard for f in jsx_facts(text, "W.tsx").facts if isinstance(f, ElementFact) and "data-t" in dict(f.attributes)]


@pytest.mark.parametrize(("body", "state"), [
    # the handler offers no action
    ("<div data-t onClick={(e) => e.stopPropagation()}>a</div>", REACHED),
    ("<div data-t onClick={() => ref.current?.focus()}><input ref={ref} /></div>", REACHED),
    ("<div data-t onClick={() => { ref.current.focus(); save(); }}><input ref={ref} /></div>", NONE),
    # items of a composite widget
    ('<div role="menu" onKeyDown={k}><div data-t role="menuitem" tabIndex={-1} onClick={open}>a</div></div>', REACHED),
    ('<div role="menu"><div data-t role="menuitem" tabIndex={-1} onClick={open}>a</div></div>', NONE),
    ('<div role="tablist" onKeyDown={k}><div data-t role="tab" tabIndex={-1} onClick={open}>a</div></div>', NONE),
    ('<ul role="listbox" {...box}><li data-t role="option" onClick={open}>a</li></ul>', NOT_SHOWN),
    ('<div><input role="combobox" aria-controls="lb" onKeyDown={k} /><ul role="listbox" id="lb">'
     '<li data-t role="option" onClick={open}>a</li></ul></div>', REACHED),
    ('<div><input role="combobox" onKeyDown={k} /><ul role="listbox" id="lb">'
     '<li data-t role="option" onClick={open}>a</li></ul></div>', NOT_SHOWN),
    ('<ul><li data-t role="option" onClick={open}>a</li></ul>', NONE),
    ('<li data-t role="option" onClick={open}>a</li>', NOT_SHOWN),
    ('<Box><li data-t role="option" onClick={open}>a</li></Box>', NOT_SHOWN),
    # the same action on a control
    ("<><div data-t onClick={() => onClose()} />" + BUTTON.format(" onClick={onClose}") + "</>", REACHED),
    ("<div data-t onClick={open}>" + BUTTON.format(" onClick={(e) => { e.stopPropagation(); open(); }}") + "</div>", REACHED),
    ("<div data-t onClick={open}>" + BUTTON.format(" onClick={del}") + "</div>", NONE),
    ("<div data-t onClick={open}>" + BUTTON.format(" onClick={open} disabled") + "</div>", NONE),
    ("<div><div hidden>" + BUTTON.format(" onClick={open}") + "</div><p data-t onClick={open}>a</p></div>", NONE),
    ("<div data-t onClick={toggle}>On <Switch onCheckedChange={toggle} /></div>", REACHED),
    ("<div data-t onClick={save}><CustomIcon onClick={save} /></div>", NONE),
    # a link to the same place
    ("<tr data-t onClick={() => navigate(`/x/${id}`)}><td><Link to={`/x/${id}`}>a</Link></td></tr>", REACHED),
    ("<tr data-t onClick={() => remove(row.id)}><td><Link to={row.id}>a</Link></td></tr>", NONE),
    ('<div data-t onClick={open}><a href="mailto:a@example.com">a</a></div>', NONE),
    ('<div data-t onClick={() => r.current?.click()}><input type="file" ref={r} /></div>', REACHED),
    # the key of a control inside bubbles up
    ("<ul data-t onClick={pick}><li>" + BUTTON.format("") + "</li></ul>", REACHED),
    ("<form><div data-t onClick={pick}><button>b</button></div></form>", NONE),
    ("<div data-t onClick={pick}><T asChild>" + BUTTON.format("") + "</T></div>", NONE),
    ("<div data-t onClick={(e) => { if (e.target === e.currentTarget) shut(); }}>" + BUTTON.format("") + "</div>", NONE),
    ('<div data-t onClick={open}><input type="text" /></div>', NONE),
    # dialogs
    ("<dialog data-t onClick={(e) => ref.current.close()}>a</dialog>", REACHED),
    ("<dialog data-t open onClick={submit}>a</dialog>", NOT_SHOWN),
    # nothing
    ("<div data-t onClick={open}><ChevronDown /> Open</div>", NONE),
    ('<div data-t role="none" onClick={open}>a</div>', NONE),
    ('<label data-t htmlFor="email" onClick={remove}>a</label>', NONE),
])
def test_the_way_of_the_keyboard(body: str, state: str | None) -> None:
    assert _jsx(body) == [state]


def test_a_constant_of_the_file_is_read_and_a_parameter_is_not() -> None:
    body = "<div data-t onClick={stop}>a</div>"
    assert _jsx(body, "const stop = (e) => e.stopPropagation();") == [REACHED]
    assert _jsx(body, "const stop = (e) => { e.stopPropagation(); save(); };") == [NONE]
    assert _jsx(body, "const a = () => { const stop = (e) => e.stopPropagation(); };\nconst stop = save;") == [NONE]


def test_another_component_is_another_tree_but_for_a_backdrop() -> None:
    other = "export const B = () => <button onClick={shut}>b</button>;"
    assert _jsx("<div data-t onClick={shut} />", after=other) == [NONE]
    assert _jsx('<div data-t aria-hidden="true" onClick={shut} />', after=other) == [REACHED]


def test_html_is_one_tree() -> None:
    page = '<div data-t onclick="open_()">{}</div><button type="button" onclick="{}">b</button>'
    for handler, state in (("open_()", REACHED), ("remove()", NONE)):
        facts = html_facts(page.format("a", handler), "a.html").facts
        assert [f.keyboard for f in facts if isinstance(f, ElementFact) and f.tag == "div"] == [state]


def test_a_file_that_does_not_show_enough_is_partly_checked() -> None:
    source = jsx_facts('export const A = () => <li role="option" onClick={open}>a</li>;\n', "a.tsx")
    assert ["keyboard access" in d.message for d in source.diagnostics] == [True]


@pytest.mark.parametrize("part", [
    '<div onClick={() => r.current.click()}>a</div>',  # each asks for a control with this ref
    '<div aria-hidden="true" onClick={shut} />', "<div onClick={pick}><button>b</button></div>",
    '<ul role="listbox"><li role="option" onClick={pick}>a</li></ul>'])
def test_many_handlers_take_little_time(part: str) -> None:
    start = time.monotonic()
    jsx_facts("export const A = () => <>" + part * 4000 + "</>;\n", "a.tsx")
    jsx_facts("".join(f"export const A{i} = () => {part};\n" for i in range(4000)), "a.tsx")
    assert time.monotonic() - start < 3 * MAX_SECONDS


def test_one_handler_around_a_deep_page_takes_little_time() -> None:
    start = time.monotonic()
    html_facts('<div onclick="pick()">' + "<button>" * 6000, "a.html")
    assert time.monotonic() - start < MAX_SECONDS


def test_a_deep_page_of_handlers_takes_little_time() -> None:
    size = 3000
    text = "export const A = () => " + '<div onClick={open}>' * size + "a" + "</div>" * size + ";\n"
    start = time.monotonic()
    html_facts('<div onclick="open_()">' * size + "</div>" * size, "a.html")
    jsx_facts(text, "a.tsx")
    assert time.monotonic() - start < MAX_SECONDS

"""What today's page can do, collected from its code, and where the app does each of it
(ADR-045 I27).

:func:`collected` reads the page: its addresses, the screens, sheets and taps of its
script, everything its panel words, every way something is off, every audit event, and the
tests that read it. A :class:`Place` says where the app has one thing, or why it has none,
and :func:`wrong` holds the one to the other by name, both ways. The entries are the
lanes', a file for each (:data:`OWNERS`), put together by :func:`table`.

Nothing here is written down from memory. What is found is a tuple of names in their order,
so two reads of one page are the same.
"""

from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from functools import cache
from pathlib import Path
from types import ModuleType
from typing import Any

from invariant.oracle import contract, frontdoor, panel, talk, web, webactions, webpage
from invariant.oracle import signing as signing_page
from invariant.oracle.contract.core import Feature

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "oracle-app" / "src"

#: What is collected: the names of each group.
Collected = Mapping[str, tuple[str, ...]]
#: What the lanes write: an entry for each name of each group.
Table = Mapping[str, Mapping[str, "Place"]]

#: Whose file of entries has which group: ``tests/parity_<owner>.py``.
OWNERS: Mapping[str, str] = {
    "path": "door", "call": "door", "address": "door", "event": "door", "tests": "door",
    "step": "lines", "action": "lines", "hold": "lines", "card": "lines", "part of a line": "lines",
    "screen": "tasks", "ask": "tasks", "fact": "tasks", "lost": "tasks", "technical": "tasks",
    "part of a task": "tasks", "leftover": "tasks",
    "sheet": "rest", "tap": "rest", "request": "rest", "landing": "rest", "off": "rest",
    "part of the rest": "rest", "part of a sheet": "rest",
}


@dataclasses.dataclass(frozen=True)
class Place:
    """Where the app has one thing of today's page, or why it has none (a value).

    ``route`` is ``"GET /lines"`` below ``/api/v1``, ``screen`` a screen's name in the app,
    ``component`` a file below ``oracle-app/src``, and ``engine`` a name in a module,
    ``"oracle.stepwords:STEPS[merge]"``. ``says`` is a sentence that stands in the component
    or the module. ``tests`` hold it: ``"tests/x.py::test_y"``, or a title in one of the app's.

    Instead of a place one of three: ``stays`` says why it stands beside the app as it is,
    ``gone`` why it has none, with the need or the ruling that ``decided`` it, and ``owed``
    what is still to come.
    """

    route: str | None = None
    screen: str | None = None
    component: str | None = None
    engine: str | None = None
    says: str | None = None
    tests: tuple[str, ...] = ()
    stays: str | None = None
    gone: str | None = None
    decided: str | None = None
    owed: str | None = None


def each(names: str | Iterable[str], **place: Any) -> dict[str, Place]:
    """An entry for each of ``names``, words of one text or a list, that have one place.
    ``{}`` in its text is the name."""
    listed = names.split() if isinstance(names, str) else list(names)
    return {name: Place(**{key: value.replace("{}", name) if isinstance(value, str) else value
                           for key, value in place.items()}) for name in listed}


# -- reading the code ---------------------------------------------------------------------


_ADDRESS = re.compile(r"/(?:[a-z][\w.-]*(?:/[a-z][\w-]*)*)?")


def _tree(module: ModuleType) -> ast.Module:
    return ast.parse(inspect.getsource(module))


def _spoken(tree: ast.AST) -> Iterable[str]:
    """Every text of the code that is no docstring."""
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body
            and isinstance(node.body[0], ast.Expr)}
    return (node.value for node in ast.walk(tree) if isinstance(node, ast.Constant)
            and isinstance(node.value, str) and id(node) not in docs)


def paths_in(source: str) -> set[str]:
    """Every address a module's code speaks of."""
    return {text for text in _spoken(ast.parse(source)) if _ADDRESS.fullmatch(text)}


def events_in(source: str) -> set[str]:
    """Every audit event a module writes under its own name."""
    return {value.value for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Dict)
            for key, value in zip(node.keys, node.values, strict=True)
            if isinstance(key, ast.Constant) and key.value == "event"
            and isinstance(value, ast.Constant)}


def _entries_in(source: str) -> set[str]:
    """The events ``webactions`` writes through its own ``_entry``."""
    return {node.args[0].value for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "_entry"
            and isinstance(node.args[0], ast.Constant)}


def taps_in(script: str) -> set[str]:
    """The names of the script's ``on``: what a tap, a field or a key ends in."""
    block = re.search(r"^( *)const on = \{\n(.*?)^\1\};", script, re.DOTALL | re.MULTILINE)
    if block is None:
        return set()
    inner = re.search(r"^ +", block[2])
    return set(re.findall(rf"^{inner[0] if inner else ''}(\w+):", block[2], re.MULTILINE))


def screens_in(script: str) -> set[str]:
    return set(re.findall(r'ui\.screen === "(\w+)"', script))


def _calls_in(script: str) -> set[str]:
    """Every address the script asks, without its query."""
    return {found for found in re.findall(r'"(/[a-z][\w/.-]*)\??[^"]*"', script)
            if found.startswith("/api/") or found.endswith(".js")}


def _asked_for(script: str) -> set[str]:
    listed = re.search(r"const ASKED = \[(.*?)\]", script, re.DOTALL)
    return set(re.findall(r'"(\w+)"', listed[1])) if listed else set()


#: What the page's frame does beside ``on``: the button in its header and the composer's.
_BESIDE = ("refresh", "sendMessage", "stopTurn", "newapp")


def _beside(script: str, page: str) -> set[str]:
    return {name for name in _BESIDE if f'id="{name}"' in page
            or re.search(rf"function {name}\(", script)}


def _fields(function: Callable[..., Any]) -> set[str]:
    """The fields of everything a function puts together: of each dictionary it writes, and
    each it sets by its name."""
    tree = ast.parse(inspect.getsource(function).lstrip())
    keys = [key for node in ast.walk(tree) if isinstance(node, ast.Dict) for key in node.keys]
    keys += [target.slice for node in ast.walk(tree) if isinstance(node, ast.Assign)
             for target in node.targets if isinstance(target, ast.Subscript)]
    return {key.value for key in keys if isinstance(key, ast.Constant)
            and isinstance(key.value, str)}


#: What each screen, card and sheet is made of, by the function that puts it together, in
#: the groups the lanes have.
_PARTS: Mapping[str, Mapping[str, Callable[..., Any]]] = {
    "part of a line": {
        "view": panel.view, "chain": panel._chain_screen, "projects": panel._start_projects,
        "confirm": panel.confirm_words, "job": webactions.Job.to_dict},
    "part of a task": {
        "card": panel._card, "detail": panel._detail, "leftovers": panel._leftovers},
    "part of the rest": {
        "landing": panel._landing_screen, "verdict": panel._landing_verdict,
        "reviews": panel.reviews_screen, "signature": panel._signing_request,
        "start": panel.start_words},
}
#: Of these, what only names the row it is of, or is how one text is drawn.
_NO_PART = frozenset({"row", "key", "id", "text", "tone", "label", "at", "href", "opens",
                      "primary", "kind", "request"})

#: The words of the page that say that something is off, or that the page itself is not well.
_OFF = re.compile(
    r"talk_why_\w+|push_(?:no_extra|needs_https|unreadable|home_screen|unsupported|blocked|lost|failed)"
    r"|signing_(?:http|unsupported|failed|register_failed|approve_failed|decline_failed)"
    r"|watcher_off|insecure|unpaired|stale|never|moved|lost|expired|refresh_failed|confirm_failed"
    r"|unreached|audit_error|phone_rules_unreadable|cant_read_\w+|window_gone"
    r"|changed_\w+|alerts_\w+|settings_lost\w*|see_\w+|proposal_(?:no_start|later)")

#: What of a chain's own words is collected: all that is technical, and what is said of a task that
#: is under way or has landed. The rest is listed (``parity_unread``).
_OF_A_CHAIN = re.compile(r"tech_\w+|now_\w+|landed_other")


def said_on_sheets(script: str) -> set[str]:
    """Every fixed word each sheet of the script has, as ``confirmSheet.runs_as``."""
    return {f"{sheet}.{word}" for sheet, body in re.findall(
        r"^  function (\w+Sheet)\(h,(.*?)^  \}", script, re.DOTALL | re.MULTILINE)
            for word in re.findall(r"\bWORDS\.(\w+)", body)}


def _words_in(function: Callable[..., Any]) -> set[str]:
    """The names of ``panel.WORDS`` a function takes, one of two by a condition too."""
    return {node.value for one in ast.walk(ast.parse(inspect.getsource(function).lstrip()))
            if isinstance(one, ast.Subscript) and getattr(one.value, "id", "") == "WORDS"
            for node in ast.walk(one.slice) if isinstance(node, ast.Constant)}


#: A text of a script that is no name, no style and no address: two words and more.
_SENTENCE = re.compile(r'"([A-Z][a-z’]+(?: [\w’.,:;?!-]{2,})+)"')


def sentences_in(script: str) -> set[str]:
    """Every sentence the script itself has, and does not take from ``panel.WORDS``."""
    return set(_SENTENCE.findall(re.sub(r"^\s*//.*$", "", script, flags=re.MULTILINE)))


def _joined(pairs: Iterable[tuple[str, str | None]]) -> set[str]:
    return {f"{one}/{other or ''}" for one, other in pairs}


def _held(pairs: Iterable[tuple[str, str | None]]) -> set[str]:
    return {f"{status}/{by}" if by else status for status, by in pairs}


def _events() -> set[str]:
    """Every audit event that is written while today's page is used, its own and those of the
    modules it asks."""
    from invariant.oracle import phonerules

    own = inspect.getsource(webactions)
    return (_entries_in(own) | {event for module in (signing_page, phonerules) for event
                                in events_in(inspect.getsource(module))}
            | set(talk.EVENTS.values()) | {_alerts_ended()})


def _alerts_ended() -> str:
    from invariant.cli import alerts_wiring

    return alerts_wiring.ALERTS_ENDED


#: The old page's own addresses in a test, and never those of ``/api/v1``.
_OLD_CALL = re.compile(r"/api/(?!v1\b)\w+")


def _reads_the_page(path: Path) -> bool:
    tree = ast.parse(path.read_text("utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            named = {alias.name for alias in node.names}
            if (node.module or "").endswith(("oracle.panel", "oracle.webpage")) or (
                    (node.module or "").endswith("invariant.oracle")
                    and named & {"panel", "webpage"}):
                return True
        if isinstance(node, ast.Import) and any(
                alias.name.endswith(("oracle.panel", "oracle.webpage")) for alias in node.names):
            return True
    return any(_OLD_CALL.search(text) for text in _spoken(tree))


def _tests() -> set[str]:
    """Every test file that reads today's page, but for the comparison's own."""
    found = [*ROOT.glob("tests/*.py"), *ROOT.glob("src/invariant/cli/commands/*/tests/*.py")]
    return {str(path.relative_to(ROOT)) for path in found
            if "parity" not in path.name and _reads_the_page(path)}


@cache
def collected() -> Collected:
    """What today's page can do, says and is held to, by name."""
    script, page = webpage._SCRIPT, webpage.page("n", panel.WORDS, app=True)
    source = {module: inspect.getsource(module) for module in (web, webpage, frontdoor)}
    groups: dict[str, set[str]] = {
        "path": {path for text in source.values() for path in paths_in(text)
                 if not path.startswith("/app")} | _calls_in(script),
        "call": _calls_in(script),
        "address": _asked_for(script),
        "screen": screens_in(script) | {"overview"},
        "sheet": set(re.findall(r"function (\w+Sheet)\(h,", script)),
        "tap": taps_in(script) | _beside(script, page),
        **{group: {f"{screen}.{name}" for screen, function in screens.items()
                   for name in _fields(function) - _NO_PART}
           for group, screens in _PARTS.items()},
        "leftover": set(panel._LEFTOVER),
        "part of a sheet": said_on_sheets(script),
        "card": set(panel._CHAIN_RANK) | {panel.ORACLE_ROW, panel.ALERTS_ROW} | _kinds(script)
        | {f"oracle.{name}" for name in panel._ORACLE},
        "step": set(panel._STEPS),
        "action": set(panel._CHAIN_STEPS),
        "ask": _joined(panel._ASKS), "fact": _joined(panel._FACTS),
        "lost": set(panel._LOST), "hold": _held(panel._CHAIN_WORDS),
        "request": set(panel._RULINGS), "landing": set(panel._NAMED) | set(panel._RULING_WORDS),
        "technical": set(panel._TECHNICAL) | {f"reported/{word}" for word in panel._REPORTED},
        "off": {name for name in panel.WORDS if _OFF.fullmatch(name)} | set(panel._NO_CLOSE)
        | set(panel._NO_RERUN),
        "event": _events(),
        "tests": _tests(),
    }
    groups["part of a line"] |= (
        {f"confirm.{word}" for word in _words_in(panel.confirm_words)}
        | {f"job.{word}" for word in panel._RESULT}
        | {f"chain.{word}" for word in _chain_words()}
        | {f"chain.landed/{state}" for state in panel._CHAIN["landed"]})
    return {group: tuple(sorted(names)) for group, names in groups.items()}


def _chain_words() -> set[str]:
    return {str(name) for name in panel._CHAIN if _OF_A_CHAIN.fullmatch(str(name))}


# -- what is not collected -------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Unread:
    """Why a table, or a name of one, is not collected (a value). ``held``: the entries that hold
    what it says, each as ``"group: name"``. ``tests``: those that hold it where no entry's do."""

    why: str
    held: tuple[str, ...] = ()
    tests: tuple[str, ...] = ()


def tables_in(module: ModuleType) -> set[str]:
    """Every table and every fixed sentence a module has under a name of its own."""
    named = [target.id for node in _tree(module).body
             if isinstance(node, (ast.Assign, ast.AnnAssign))
             for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
             if isinstance(target, ast.Name)]
    return {name for name in named if _is_a_table(getattr(module, name))}


def _is_a_table(value: Any) -> bool:
    """Whether it holds words or names: neither a number, nor one bare name."""
    return " " in value if isinstance(value, str) else not isinstance(value, (int, float))


@cache
def tables_read() -> frozenset[str]:
    """The tables of ``panel`` the collectors take their names from, by their own code."""
    return frozenset(re.findall(r"\bpanel\.(_?[A-Z][A-Z_]*)\b", "".join(
        map(inspect.getsource, (collected.__wrapped__, _chain_words)))))


def _collected_words() -> set[str]:
    return ({name for name in panel.WORDS if _OFF.fullmatch(name)} | _words_in(panel.confirm_words)
            | {said.partition(".")[2] for said in said_on_sheets(webpage._SCRIPT)})


def unread(tables: Mapping[str, Unread], partly: Mapping[str, Mapping[str, Unread]],
           table: Table) -> list[str]:
    """What of ``panel`` is neither collected nor listed, or listed and not there, a sentence each
    that begins with its name. ``partly`` are the tables that are collected in part."""
    there = tables_in(panel)
    said = _unlisted("", there - tables_read(), tables)
    for name, listed in partly.items():
        read = _collected_words() if name == "WORDS" else {*_chain_words(), "landed"}
        said += _unlisted(f"{name} ", {str(key) for key in getattr(panel, name)} - read, listed)
    every = [one for listed in (tables, *partly.values()) for one in listed.values()]
    return said + [f"{held}: there is no such entry" for held in dict.fromkeys(
        held for one in every for held in one.held)
        if held.partition(": ")[2] not in table.get(held.partition(": ")[0], {})] + [
        f"{test} is not there" for test in dict.fromkeys(
            test for one in every for test in one.tests) if not is_a_test(test)]


def _unlisted(of: str, found: set[str], listed: Mapping[str, Unread]) -> list[str]:
    return ([f"{of}{name}: neither collected nor listed" for name in sorted(found - set(listed))]
            + [f"{of}{name}: listed, and collected or not there"
               for name in sorted(set(listed) - found)])


def _kinds(script: str) -> set[str]:
    """The kinds of card the script draws in a way of their own."""
    listed = re.search(r"const CARDS = \{(.*?)\}", script)
    return set(re.findall(r"(\w+):", listed[1])) if listed else set()


# -- looking up what an entry names -----------------------------------------------------------


@cache
def _routes() -> frozenset[str]:
    """Every route of the contract, as ``"GET /lines"``."""
    found = []
    for path in Path(contract.__file__).parent.glob("[a-z]*.py"):
        module = importlib.import_module(f"{contract.__name__}.{path.stem}")
        feature = getattr(module, "FEATURE", None)
        if isinstance(feature, Feature):
            found += [f"{route.method} {route.path}" for route in feature.routes]
    return frozenset(found)


@cache
def _screens() -> frozenset[str]:
    """Every screen of the app, by the entries of its features."""
    return frozenset(name for path in APP.glob("plugins/*/index.ts")
                     for name in re.findall(r'\bpath: "([^"]*)"', path.read_text("utf-8")))


_NAMED = re.compile(r"(?P<module>[\w.]+):(?P<name>[\w.]+)(?:\[(?P<key>.+)\])?")


def _module(name: str) -> ModuleType | None:
    try:
        return importlib.import_module(f"invariant.{name}")
    except ImportError:
        return None


def _is_named(engine: str) -> bool:
    """Whether a module has the name, a field of a value too, and its table the key. A key of
    several parts is written with a stroke between them."""
    said = _NAMED.fullmatch(engine)
    found: Any = _module(said["module"]) if said else None
    if said is None or found is None:
        return False
    for part in said["name"].split("."):
        if hasattr(found, part):
            found = getattr(found, part)
        elif part in getattr(found, "__annotations__", {}):
            found = None
        else:
            return False
    key = said["key"]
    return key is None or found is not None and (
        key in found or tuple(key.split("/")) in found)


@cache
def _titles(path: Path) -> str:
    return path.read_text("utf-8")


def is_a_test(name: str) -> bool:
    """Whether a test is there: its file, and in it the function, with or without its class,
    or the title of one of the app's own."""
    file, _, title = name.partition("::")
    path = ROOT / file
    if not path.is_file():
        return False
    if not title:
        return True
    if path.suffix != ".py":
        return title in _titles(path)
    *_, last = title.split("::")
    return re.search(rf"^ *(?:async )?(?:def|class) {re.escape(last)}\b", _titles(path),
                     re.MULTILINE) is not None


@cache
def _documents() -> str:
    return "\n".join(path.read_text("utf-8") for path in sorted(ROOT.glob("docs/decisions/**/*.rst")))


def _is_decided(by: str) -> bool:
    number = re.fullmatch(r"ruling (\d+)", by)
    return (f".. _adr-045-ruling-{number[1]}:" if number else f":id: {by}\n") in _documents()


def _source_of(place: Place) -> str:
    """The text of everything an entry names, a sentence broken over lines made whole."""
    texts = []
    if place.component is not None and (APP / place.component).is_file():
        texts.append((APP / place.component).read_text("utf-8"))
    module = _module(place.engine.partition(":")[0]) if place.engine else None
    if module is not None:
        texts.append("\n".join(_spoken(_tree(module))))
    return "\n".join(texts)


# -- holding the one to the other --------------------------------------------------------------


def wrong(found: Collected, table: Table) -> list[str]:
    """What is wrong, a sentence each that begins with the thing's group and name."""
    said = []
    for group, names in found.items():
        entries = table.get(group, {})
        for name in names:
            if name not in entries:
                said.append(f"{group} {name}: the table has no entry for it")
            else:
                said += [f"{group} {name}: {why}" for why in _wrong_in(entries[name])]
        said += [f"{group} {name}: today's page has no such thing"
                 for name in entries if name not in names]
    return said + [f"{group}: no such group is collected" for group in table if group not in found]


def _wrong_in(place: Place) -> Iterable[str]:
    where = [place.route, place.screen, place.component, place.engine]
    others = [place.stays, place.gone, place.owed]
    if not any(one is not None for one in (*where, *others)):
        yield "it names no place, and not why it has none"
        return
    if sum((any(one is not None for one in where), *(one is not None for one in others))) > 1:
        yield "it says both where it is and why it has no place"
        return
    if place.owed is not None:
        return
    if place.gone is not None:
        if place.decided is None:
            yield "nobody decided that it goes"
        elif not _is_decided(place.decided):
            yield f"{place.decided} is not in the documents"
        return
    yield from _not_there(place)
    if not place.tests:
        yield "no test is named"
    yield from (f"{name} is not there" for name in place.tests if not is_a_test(name))


def _not_there(place: Place) -> Iterable[str]:
    if place.route is not None and place.route not in _routes():
        yield f"the contract has no {place.route}"
    if place.screen is not None and place.screen not in _screens():
        yield f"the app has no screen {place.screen}"
    if place.component is not None and not (APP / place.component).is_file():
        yield f"oracle-app/src/{place.component} is not there"
    if place.engine is not None and not _is_named(place.engine):
        yield f"{place.engine} is not there"
    if place.says is not None and place.says not in _source_of(place):
        yield f"nothing it names says “{place.says}”"


def owed(table: Table) -> list[str]:
    """What is still to come."""
    return [f"{group} {name}: {place.owed}" for group, entries in table.items()
            for name, place in entries.items() if place.owed is not None]


# -- the lanes' entries as one table -------------------------------------------------------------


def merged(files: Mapping[str, Table], owners: Mapping[str, str] = OWNERS) -> dict[str, Any]:
    """The entries of all files as one table. A group is written in its owner's file alone."""
    whole: dict[str, Any] = {}
    for owner, entries in files.items():
        for group in entries:
            if owners.get(group) != owner:
                raise ValueError(f"{group} is written by {owner} and belongs to "
                                 f"{owners.get(group, 'nobody')}")
        whole.update(entries)
    return whole


def table(owners: Sequence[str] = tuple(dict.fromkeys(OWNERS.values()))) -> dict[str, Any]:
    """The table as the lanes have it now."""
    return merged({owner: importlib.import_module(f"parity_{owner}").TABLE for owner in owners})

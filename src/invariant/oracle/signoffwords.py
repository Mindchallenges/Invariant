"""What an agent asks the user to sign, in plain words (ADR-045 I13).

**The signed plan says what is asked, and nothing else does** (DEC_ADR_045_I13B). A
ruling's plan says what it is ``about``: the rule with its title, the path, the level.
The ways that stand beside a request are of what stops the work, which need not be the
same, so they are read for :func:`others` alone.

Two tables of functions say it: :data:`RULINGS` by what a ruling does
(``core/routes.Deed``) and :data:`COMMANDS` by the plan's command for everything else.
Each makes a :class:`Said` of an :class:`Asking`. **Where nobody can name in words what
is signed there are no rows,** and the app shows the exact lines opened, which are
always whole. That is so for a command neither table knows, for a plan that does not say
what it is about, and for a task that has no title here.

Tables and pure functions; what words a way is lent (:class:`WayMaker`).
"""

from __future__ import annotations

import datetime
import re
import shlex
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Protocol

from ..core.plainwords import plain
from ..core.signing import SigningRequest
from .contract.shared import Detail, Follows, Ways
from .reads import spelled

Payload = Mapping[str, Any]
Rows = tuple[Detail, ...]


class WayMaker(Protocol):
    """The engine's ways as the contract's values, in the app's marks: an Adapter's port
    (``patterns.rst#gof.adapter``) that the CLI fills with ``oracle/waywords``."""

    @property
    def for_task(self) -> Callable[[str, str], str]: ...

    def said(self, text: str) -> str: ...

    def follows(self, found: Mapping[str, Any] | None) -> Follows | None: ...

    def ways(self, offers: Iterable[Mapping[str, Any]], withheld: Iterable[Mapping[str, str]],
             then: Callable[[Mapping[str, Any]], str], place: Callable[[str], str]) -> Ways: ...

#: The row that says who signs, and the one that says how far a pass goes.
SIGNED_BY = "Signed by"
PASS = "Pass"

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")
#: What a worktree's folder adds to the name of its project.
_WORKTREE = re.compile(r"-wt-[0-9a-f]{8}$")
#: How many titles are said, and how long one may be, before the rest is counted.
_NAMED = 3
_LONGEST = 90

# -- what is asked ----------------------------------------------------------------------


@dataclass(frozen=True)
class Asking:
    """A signed plan as the tables read it (a value). ``way`` is the engine's word on
    a ruling: what it does, and the title of what it is about. ``places`` are where a
    change that names no project is made, and ``task`` gives the title of an entry or of
    a task under way, where the line has one. ``registered`` says how a command is told
    each project the plan is made in, ``None`` for one it cannot be told, and ``for_task``
    is how a line is typed for one task (``core/routes.for_task``). ``effort_words`` says
    what one of the host's effort levels is called, and ``route_words`` what a route is."""

    command: str
    payload: Payload
    who: str
    way: Mapping[str, Any] | None = None
    places: tuple[str, ...] = ()
    task: Callable[[Any], str | None] = lambda _key: None
    registered: Callable[[], tuple[str | None, ...]] = tuple
    for_task: Callable[[str, str], str] = field(kw_only=True)
    effort_words: Callable[[str], str] = field(kw_only=True)
    route_words: Callable[[str], str] = field(default=str, kw_only=True)

    def placed(self, line: str) -> str:
        """``line``, which acts on the tree it is typed in, for the tree that is meant."""
        return placed(line, self.session, self.for_task)

    @property
    def session(self) -> str | None:
        """The task it was asked in, whose tree a ruling is written in."""
        return self.payload.get("session")

    @property
    def projects(self) -> list[str]:
        """The options that name the plan's projects, wherever a line is typed."""
        return [f"--project {shlex.quote(one) if one else '<the project>'}"
                for one in self.registered()]

    @property
    def about(self) -> Payload:
        return self.payload.get("about") or {}

    @property
    def name(self) -> str:
        """The title of what a ruling is about, in quotation marks."""
        return f"“{self.about.get('title')}”"

    @property
    def by(self) -> str:
        """How a line at a terminal ends: who rules, and why."""
        why = shlex.quote(str(self.payload["reason"])) if self.payload.get("reason") else "<why>"
        return f"--by {shlex.quote(self.who)} --reason {why}"


@dataclass(frozen=True)
class Said:
    """What is asked, in words (a value). ``card`` ends "Billing asks for your
    sign-off: ...". ``rows`` are those of "What you sign" that are its own. ``line`` is
    what does the same at the Mac or does nothing, ``None`` where there is none, for
    which ``no_line`` says why. ``lands``: it is named again once the work has landed."""

    card: str
    title: str
    signed: str
    does: str
    rows: Rows = ()
    line: str | None = None
    lands: bool = False
    no_line: str = ""


#: Where a passkey is asked for at a terminal too: what says why this page has none.
NO_LINE = "invariant oracle status"
PASSKEY_ALONE = "What a task works with is allowed with a passkey alone."
UNKNOWN_LINE = "What it was asked with is not known here, so no line at the Mac does the same."
#: At a terminal nobody is asked for a passkey, so no line there asks for this one.
AT_THE_MAC = "Without a passkey a conversation is opened at the Mac."
#: A new limit alone: once the last of the tracks has ended, its line would begin others.
ENDED_TRACKS = "Typed after the last of these tasks has ended, a line would begin new tracks."


def placed(line: str, session: str | None, for_task: Callable[[str, str], str]) -> str:
    """``line``, which acts on the tree it is typed in, for the tree that is meant: that
    of the task it was asked in, or of a folder only its reader knows."""
    return (for_task(line, session) if session
            else f"cd <the project’s folder> && {line}")


#: What neither table can say.
ANY = Said("something only you can allow", "Allow what an agent asks for?", "What you allowed",
           "Writes what the lines below show, and nothing else.", no_line=UNKNOWN_LINE)


def asked(it: Asking) -> Said:
    """What ``it`` asks for."""
    if it.way is not None:
        # The layer map has no title of its own: its words name it.
        if it.way["id"] in _MAP or it.about.get("title"):
            return RULINGS[it.way["id"]](it)
    elif it.command in COMMANDS:
        return COMMANDS[it.command](it)
    return ANY if it.way is None else replace(ANY, line=it.placed(it.way["line"]))


def reason_of(payload: Payload) -> str | None:
    """Why it is asked for, in the words of whoever asks."""
    return str(payload.get("reason") or "").strip() or None


def project_name(identity: object) -> str | None:
    """A project as its folder or its repository is called, or ``None``."""
    return _WORKTREE.sub("", str(identity or "").rstrip("/").rpartition("/")[2]) or None


def _listed(said: Sequence[str], most: int = _NAMED) -> str:
    named = list(said[:most])
    if len(said) > most:
        named.append(f"{len(said) - most} more")
    return named[0] if len(named) == 1 else f"{', '.join(named[:-1])} and {named[-1]}"


def _titled(rules: Sequence[Mapping[str, Any]]) -> str:
    return _listed([f"“{rule['title']}”" for rule in rules if rule.get("title")] or ["none"])


def _some(count: int, one: str, many: str) -> str:
    return f"one {one}" if count == 1 else f"{count} {many}"


# -- the rulings ------------------------------------------------------------------------

_LAYERS = "all the rules about which layer may use which"
#: The deeds that are about the layer map.
_MAP = ("layers-warn", "layers-off", "layers-hold", "layers-hold-warn")


def _ruling(it: Asking, card: str, title: str, signed: str, *rows: Detail) -> Said:
    assert it.way is not None  # a ruling is one because the engine has its way
    return Said(card, title, signed, f"{it.way['does']} {it.way['reach']}", rows,
                it.placed(it.way["line"]), lands=True)


def _of_the_rule(it: Asking, card: str, title: str, signed: str, name: str, value: str,
                 *more: Detail) -> Said:
    return _ruling(it, card, title, signed, Detail("Rule", str(it.about["title"])),
                   Detail(name, value), *more)


def _once(it: Asking) -> Said:
    over = it.about.get("over")
    return _of_the_rule(
        it, f"a one-time pass for {it.name}", f"Give {it.name} a one-time pass?",
        "A one-time pass", PASS, "one-time, for this one landing",
        *((Detail("You sent its finding back", str(over)),) if over else ()))


def _path(it: Asking) -> str:
    """The path of a pass as the file is called: what stands for itself in a pattern is
    written bare."""
    return re.sub(r"\[([\[*?])\]", r"\1", str(it.about.get("path")))


def _pass_for(count: str, among: Callable[[Asking], str]) -> Callable[[Asking], Said]:
    def said(it: Asking) -> Said:
        many = count.format(path=it.about.get("path"))
        return _of_the_rule(
            it, f"a standing pass from {it.name}, for {many}",
            f"Give {many} a standing pass from {it.name}?", "A standing pass", PASS,
            f"standing, for {among(it)}")
    return said


def _level(card: str, title: str, signed: str, now: str, *, of_the_map: bool = False
           ) -> Callable[[Asking], Said]:
    """A rule, or the whole layer map, that is held otherwise from now on: looser, or
    again."""
    def said(it: Asking) -> Said:
        what = _LAYERS if of_the_map else it.name
        on = (Detail("Rules", "every one about which layer may use which") if of_the_map
              else Detail("Rule", str(it.about["title"])))
        return _ruling(it, card.format(what=what), title.format(what=what), signed, on,
                       Detail("From now on", now))
    return said


def _retired(it: Asking) -> Said:
    return _of_the_rule(it, f"removing {it.name}", f"Remove {it.name}?", "A house rule removed",
                        "From now on", "it is no house rule any more")


def _approved(it: Asking) -> Said:
    return _ruling(
        it, f"what the plug-in {it.name} uses", f"Approve what the plug-in {it.name} uses?",
        "What a plug-in may use", Detail("Plug-in", str(it.about["title"])),
        Detail("It may use", _listed(it.about.get("uses") or ["nothing"])))


def _essential(it: Asking) -> Said:
    return _ruling(
        it, f"the plug-in {it.name} in every build", f"Keep the plug-in {it.name} in every build?",
        "A plug-in in every build", Detail("Plug-in", str(it.about["title"])),
        Detail("From now on", "every build has it"))


#: What each ruling asks for, by its deed's id in ``core/routes``.
RULINGS: Mapping[str, Callable[[Asking], Said]] = {
    "once": _once,
    "file": _pass_for("one file", _path),
    "files": _pass_for("every file that {path} names",
                       lambda it: f"every file that {it.about.get('path')} names"),
    "under": _pass_for("everything under {path}",
                       lambda it: f"{it.about.get('path')} and everything beneath it"),
    "line": _pass_for("one exact text in one file", lambda it: f"one exact text in {_path(it)}"),
    "text-files": _pass_for(
        "one exact text in every file that {path} names",
        lambda it: f"one exact text in every file that {it.about.get('path')} names"),
    "text-under": _pass_for(
        "one exact text in everything under {path}",
        lambda it: f"one exact text in {it.about.get('path')} and everything beneath it"),
    "warn": _level("making {what} only warn", "Make {what} only warn?",
                   "A rule that only warns", "it warns and stops nothing"),
    "off": _level("switching {what} off", "Switch {what} off?", "A house rule switched off",
                  "it is switched off"),
    "layers-warn": _level("making {what} only warn", "Make {what} only warn?",
                          "Layer rules that only warn", "they warn and stop nothing",
                          of_the_map=True),
    "layers-off": _level("switching {what} off", "Switch {what} off?",
                         "The layer rules switched off", "they are switched off",
                         of_the_map=True),
    "hold": _level("making {what} stop the work", "Make {what} stop the work?",
                   "A rule that stops the work", "it stops the work"),
    "hold-warn": _level("making {what} warn again", "Make {what} warn again?",
                        "A rule that warns again", "it warns again and stops nothing"),
    "layers-hold": _level("making {what} stop the work", "Make {what} stop the work?",
                          "Layer rules that stop the work", "they stop the work",
                          of_the_map=True),
    "layers-hold-warn": _level("making {what} warn again", "Make {what} warn again?",
                               "Layer rules that warn again",
                               "they warn again and stop nothing", of_the_map=True),
    "retire": _retired,
    "approve": _approved,
    "essential": _essential,
}


# -- everything else that is signed -----------------------------------------------------


def _added(it: Asking) -> Said:
    rules, sections = it.about.get("rules") or (), it.about.get("sections") or ()
    if not rules:
        return _unnamed(it, "new house rules", "Add new house rules?")
    count = _some(len(rules), "house rule", "house rules")
    return Said(
        "one new house rule" if len(rules) == 1 else f"{len(rules)} new house rules",
        f"Add {count}?", "New house rules",
        "Adds the house rules below. Every change from now on is held to them.",
        (Detail("House rules", _titled(rules)),
         *((Detail("Under", _listed([f"“{one}”" for one in sections])),) if sections else ())),
        it.placed(f"invariant guidelines add <file with the rules> {it.by}"))


def _amended(it: Asking) -> Said:
    """New words, other places, or both. Places that are only more of them stand beside
    either and are asked for by nothing."""
    reworded, wider = it.about.get("new_words") or (), it.about.get("more_places") or ()
    placed = it.about.get("other_places") or ()
    if not reworded and not placed:
        return _unnamed(it, "new words for house rules", "Give house rules new words?")
    rules = list(dict.fromkeys(str(one.get("rule")) for one in (*reworded, *placed)))
    count = _some(len(rules), "house rule", "house rules")
    what = " and ".join([*(["new words"] if reworded else []),
                         *(["other places"] if placed else [])])
    does = [*(["puts new words in place of the old ones"] if reworded else []),
            *(["changes where rules hold"] if placed else []),
            *(["lets rules look at more of the project"] if wider else [])]
    did = ", and ".join(does)
    return Said(
        f"{what} for {count}", f"Give {count} {what}?",
        f"{what[:1].upper()}{what[1:]} for house rules",
        f"{did[:1].upper()}{did[1:]}. Every change from now on is held to them.",
        (*((Detail("New words", _titled(reworded)),) if reworded else ()),
         *((Detail("Whose words", "your own"),)
           if reworded and it.about.get("own_words") else ()),
         *((Detail("Other places", _titled(placed)),) if placed else ()),
         *(Detail(name, _in_each(placed, key)) for name, key in (
             ("Not there any more", "gone"), ("There from now on", "come"))
           if any(one.get(key) for one in placed)),
         *((Detail("More to look at", _titled(wider)),) if wider else ())),
        it.placed(f"invariant guidelines amend <file with the new words> {it.by}"))


def _in_each(rules: Sequence[Mapping[str, Any]], key: str) -> str:
    """The places of each rule that has any, every one, since they are what is signed; with
    the rule's title where there are several."""
    said = [(str(one.get("title")), ", ".join(map(str, one[key]))) for one in rules
            if one.get(key)]
    return said[0][1] if len(rules) == 1 else "; ".join(
        f"“{title}”: {places}" for title, places in said)


def _filled(layers: Sequence[str]) -> str:
    """The map of the layers as it is written: each that was named with its files."""
    files: dict[str, list[str]] = {}
    for one in layers:
        layer, _, path = str(one).partition("=")
        files.setdefault(layer.strip(), []).append(path.strip())
    if not files:
        return "a map of them, to be filled"
    return "a map of them, filled: " + ", ".join(
        f"{layer} with {_listed(paths)}" for layer, paths in files.items())


def _defaults(it: Asking) -> Said:
    added, updated = it.payload.get("added") or {}, it.payload.get("updated") or ()
    given = it.payload.get("asked")
    options = [f"--{name} {shlex.quote(str(one))}" for name in ("layer", "update")
               for one in (given or {}).get(name) or ()]
    return Said(
        "the default house rules", "Take the default house rules?", "The default house rules",
        "Writes the default house rules into this project. Every change is held to them.",
        (Detail("House rules", f"{len(added.get('rules') or ())} new"),
         *((Detail("Newer words", _some(len(updated), "rule", "rules")),) if updated else ()),
         *((Detail("The layers", _filled((given or {}).get("layer") or ())),)
           if added.get("layers") else ()),
         *((Detail("The plug-ins", "a map of them, to be filled"),)
           if added.get("plugins") else ()),
         *((Detail("The patterns", "their pages"),) if added.get("catalogue") else ()),
         *((Detail("Settings", "changed with it"),) if it.payload.get("settings") else ())),
        None if given is None else
        it.placed(" ".join(["invariant guidelines adopt", *options])),
        no_line=UNKNOWN_LINE)


def _passkey(it: Asking) -> Said:
    name, key = it.payload.get("name"), it.payload.get("key_id")
    if not name or not key:
        return _unnamed(it, "removing a passkey", "Remove a passkey?")
    return Said(
        f"removing {name}’s passkey", f"Remove {name}’s passkey?", "A passkey removed",
        "It can sign nothing any more. What it signed before stays signed.",
        (Detail("Passkey", f"{name}’s, added on {day(str(it.payload.get('added')))}"),),
        f"invariant guidelines signer revoke -- {shlex.quote(str(key))}")


def _device(it: Asking) -> Said:
    """One more trusted device. The code is made once it is signed, and no plan holds it."""
    ttl, name = it.payload.get("ttl"), it.payload.get("name")
    if not ttl:
        return _unnamed(it, "one more trusted device", "Trust one more device?")
    works = f"once, for {left(float(ttl))}"
    return Said(
        "one more trusted device", "Trust one more device?", "One more trusted device",
        (f"Makes a link and a code, which work {works}. The device that uses them can then read "
         "every project and talk to its agents."),
        (Detail("Device", str(name) if name else "the one that uses the code"),
         Detail("The code works", works)),
        "invariant oracle web pair" + (f" --name {shlex.quote(str(name))}" if name else ""))


def _setting(it: Asking) -> Said:
    name, typed, level = (it.payload.get(key) for key in ("name", "typed", "level"))
    if not name:
        return _unnamed(it, "a changed setting", "Change a setting?")
    where = _listed(it.places) if it.places else None
    if level == "user":
        where = f"{THIS_MAC}, for every project without a value of its own"
    elif level == "store":
        where = f"{where}, and every project that shares its store"
    out = typed == ["--unset"]
    return Said(
        f"another value for “{name}”", f"Change “{name}”?", "A changed setting",
        ("Takes the value out, so the one below it holds again."
         if out else "Writes the new value.") + " It holds from the next task on.",
        (*(Detail(called, str(it.payload[key])) for called, key in (
            ("Setting", "name"), ("Until now", "was"), ("From now on", "becomes"))
            if it.payload.get(key) is not None),
         *((Detail("Where", where),) if where else ())),
        _setting_line(it, typed, level) if typed else None, no_line=UNKNOWN_LINE)


def _setting_line(it: Asking, typed: Sequence[str], level: str | None) -> str:
    """The same change: its value as it is typed, at its level, and in the same place,
    which is this Mac, a project by its name, or the folder it was asked in."""
    on = [str(it.payload.get("key")), *typed]
    options = [*([f"--level {shlex.quote(level)}"] if level else []),
               *([] if it.payload.get("here") or level == "user" or it.places == (THIS_MAC,)
                 else it.projects), it.by]
    # A value may begin like an option; what comes after the two strokes is none.
    bare = typed != ["--unset"] and any(one.startswith("-") for one in on)
    words = [*options, "--", *map(shlex.quote, on)] if bare else [*map(shlex.quote, on), *options]
    line = " ".join(["invariant config set", *words])
    return f"cd <the folder it was asked in> && {line}" if it.payload.get("here") else line


#: How a part of a change names the user's own file.
THIS_MAC = "this Mac"


def _first(brief: object) -> str | None:
    """The first sentence of a task's brief, where a person can read it."""
    first = str(brief or "").strip().split("\n")[0].split(". ")[0].rstrip(".")
    return first if first and plain(first) and len(first) <= _LONGEST else None


def _of_all(it: Asking, of: str) -> list[str | None]:
    """The title of the task a plan is about, then of each one joined into it: the
    signature is for all of them. One in the user's own words goes by the label the plan has
    for it, which is its name on the line."""
    joined, label = it.payload.get("joined") or (), str(it.payload.get("ref") or "")
    return [(label if it.payload.get("words") and label and plain(label) else None)
            or it.task(it.payload.get(of)) or _first(it.payload.get("brief")),
            *(it.task(one.get("entry")) or _first(one.get("brief")) for one in joined)]


def _works_with(it: Asking) -> dict[str, str]:
    """The route, the model and the effort a plan holds, each in words and by its row's
    name."""
    route, model, effort = (str(it.payload.get(key) or "").strip()
                            for key in ("methodology", "model", "effort"))
    found = {"Route": it.route_words(route) if route else "",
             "Model": model[:1].upper() + model[1:],
             "Effort": it.effort_words(effort) if effort else ""}
    return {name: value for name, value in found.items() if value}


#: What each thing of a task's own is called in a sentence, by its row's name.
_OWN = {"Route": "a route", "Model": "a model", "Effort": "an effort"}
#: Where a new task is to stand, by the plan's word for it.
_STANDS = {"next": "Next on the line", "end": "At the end of the line"}
#: How the plan names the task that another is to stand behind.
_AFTER = "after "


def _place(it: Asking) -> Rows | None:
    """The row of where a new task is to stand: no row where the plan holds no place, and
    ``None`` where nobody can say which it is."""
    place = str(it.payload.get("place") or "")
    if not place:
        return ()
    before = it.task(place.removeprefix(_AFTER)) if place.startswith(_AFTER) else None
    says = _STANDS.get(place) or (f"Behind “{before}”" if before else None)
    return (Detail("Place", says),) if says else None


def _together(own: Mapping[str, str]) -> str:
    """What a task works with, as one part of a sentence: "Large, high effort and the route
    “A fix”"."""
    level, route = own.get("Effort"), own.get("Route")
    runs = ", ".join(filter(None, (
        own.get("Model"), level and f"{level[:1].lower()}{level[1:]} effort")))
    return " and ".join(filter(None, (runs, route and f"the route “{route}”")))


def _runs_on(of: str, nobody: str, title: str, signed: str, does: str
             ) -> Callable[[Asking], Said]:
    """What a task works with: a route, a model, an effort, whatever the plan holds, and
    where a new one is to stand.
    ``of`` is the plan's key for a task the line has already, and ``nobody`` what one
    is called that has no title here. ``does`` can say how many ``tasks`` it is, or how
    many ``more``, and what is of ``their`` own."""
    def said(it: Asking) -> Said:
        own, titles = _works_with(it), _of_all(it, of)
        if not own:
            return _unnamed(it, "what a task works with", "Change what a task works with?")
        count, known, place = len(titles), all(titles), _place(it)
        if known:
            task = f"“{titles[0]}”" + (
                f" and {_some(count - 1, 'more task', 'more tasks')}" if count > 1 else "")
        else:
            task = nobody if count == 1 else f"{count} tasks"
        words = {
            "task": task, "their": "its" if count == 1 else "their",
            "with": _together(own), "own": _listed([_OWN[one] for one in own]),
            "tasks": "one task" if count == 1 else f"{count} tasks, done as one,",
            "more": "one more task" if count == 1 else f"{count} tasks, done as one,"}
        named = (Detail("Task", str(titles[0])) if count == 1
                 else Detail("Tasks", _listed([f"“{one}”" for one in titles], count)))
        return Said(f"{_listed([f'the {one.lower()}' for one in own])} for {task}",
                    title.format(**words), signed.format(**words), does.format(**words),
                    (named, *place, *(Detail(*one) for one in own.items()))
                    if known and place is not None else (),
                    # A route alone takes a typed yes at the Mac too, so that is not said of it.
                    no_line=UNKNOWN_LINE if "Route" in own and "Model" not in own
                    else PASSKEY_ALONE)
    return said


def _tasks(it: Asking, entries: Sequence[Any]) -> str | None:
    """The titles of tasks on the line, or ``None`` where one has none here."""
    titles = [it.task(entry) for entry in entries]
    return _listed([f"“{one}”" for one in titles]) if titles and all(titles) else None


def _joined(it: Asking) -> Said:
    entries = [it.payload.get("entry"), *(it.payload.get("joined") or ())]
    named = _tasks(it, entries)
    return Said(
        "several tasks done as one", f"Do {len(entries)} tasks as one, one after the other?",
        "Several tasks done as one",
        "One agent does them one after the other. Each keeps its own acceptance.",
        (Detail("Tasks", named),) if named else (),
        " ".join(["invariant queue join", *map(str, entries), *it.projects]))


def _parallel(it: Asking) -> Said:
    entries, more = it.payload.get("entries") or (), it.payload.get("add") or ()
    limit = it.payload.get("limit")
    named = _tasks(it, entries or more)
    if more:
        title = f"Take {_some(len(more), 'more task', 'more tasks')} into the parallel tracks?"
    elif entries:
        title = f"Let {_some(len(entries), 'task', 'tasks')} be under way at the same time?"
    else:
        title = f"Let up to {limit} tasks be under way at the same time?"
    words = [shlex.quote(str(it.payload.get("project"))),
             *([f"--entries {','.join(map(str, entries))}"] if entries else ()),
             *(f"--add {one}" for one in more), *([f"--limit {limit}"] if limit else ())]
    known = named is not None or not (entries or more)
    return Said(
        "more tasks on parallel tracks" if more else "parallel tracks", title, "Parallel tracks",
        ("Lets tasks be under way beside each other, up to a limit, where they do not change the "
         "same files. After the last one it is one at a time again."),
        (*((Detail("Tasks", named),) if named else ()),
         *((Detail("At the same time", f"{limit} at most"),) if limit else ())) if known else (),
        " ".join(["invariant oracle chain parallel", *words]) if entries or more else None,
        no_line=ENDED_TRACKS)


def _conversation(it: Asking) -> Said:
    """A conversation opened by hand, by the name every list has for it, with all that its
    agent is told first."""
    name, own = spelled(str(it.payload.get("name") or "")), _works_with(it)
    if name is None or not own:
        return _unnamed(it, "a new conversation", "Open a new conversation?")
    words, runs = it.payload.get("words"), _together(own)
    return Said(
        f"a new conversation, “{name}”, with {runs}", f"Open “{name}” with {runs}?",
        "A new conversation",
        "Opens it on the Mac, in the project’s main folder. " + (
            "Its agent begins with the message below." if words else
            "Its agent does nothing before you write to it."),
        (Detail("Conversation", name), *(Detail(*one) for one in own.items()),
         *((Detail("First message", str(words)),) if words else ())),
        no_line=AT_THE_MAC)


def _unnamed(_it: Asking, card: str, title: str) -> Said:
    """A plan that does not hold what it is about: its lines say it."""
    return Said(card, title, ANY.signed, ANY.does, no_line=UNKNOWN_LINE)


#: What each command asks for that is no ruling on a rule or a plug-in.
COMMANDS: Mapping[str, Callable[[Asking], Said]] = {
    "guidelines add": _added,
    "guidelines amend": _amended,
    "guidelines adopt": _defaults,
    "guidelines signer revoke": _passkey,
    "oracle web pair": _device,
    "config set": _setting,
    "queue add": _runs_on(
        "retry_of", "a new task", "Put {task} on the line, to work with {with}?",
        "New work with {own} of its own", "Puts {more} on the line, with {own} of {their} own."),
    "queue model": _runs_on(
        "entry", "a task", "Let {task} work with {with}?", "Waiting work with {own} of its own",
        "Gives {tasks} {own} of {their} own."),
    "queue join": _joined,
    "oracle chain parallel": _parallel,
    "oracle start-session": _conversation,
    "session next": _runs_on(
        "resumes", "the same work", "Go on with {task}, with {with}?",
        "The same work with {own} of its own",
        "The line goes on with this work, with {own} of its own."),
}


def signs(what: Said, it: Asking, project: str | None) -> Rows:
    """The table "What you sign"; empty where the exact lines have to say it."""
    if not what.rows:
        return ()
    task = it.task(it.payload.get("session"))
    return (*what.rows,
            *((Detail("Project", project),) if project else
              (Detail("Where", _listed(it.places)),)
              if it.places and not any(row.name == "Where" for row in what.rows) else ()),
            *((Detail("Task", task),)
              if task and not any(row.name == "Task" for row in what.rows) else ()),
            Detail(SIGNED_BY, it.who))


# -- the ways ----------------------------------------------------------------------------


def _then(offer: Mapping[str, Any]) -> str:
    if offer["at_mac"]:
        return "Once it has run, decline the request above."
    after = ("fixes it" if offer["recommended"] else
             "asks you to sign this one" if offer["asks"] else "does this itself")
    return f"This declines the request above. The agent then {after}."


def after_asking(request: SigningRequest, way: str) -> str:
    """What the agent does once the user asked for ``way`` instead."""
    offers = (request.choices or {}).get("offers") or ()
    offer = next((one for one in offers if one["id"] == way), None)
    if offer is not None and offer["recommended"]:
        return "The agent fixes it now. You need do nothing more."
    if offer is not None and not offer["asks"]:
        return "The agent does this now. You need do nothing more."
    return "The agent will send you a new request."


def askable(request: SigningRequest, way: str) -> bool:
    """Whether the user can ask for ``way`` instead, from here."""
    given = request.choices or {}
    return way != given.get("way") and any(
        offer["id"] == way and not offer["at_mac"] for offer in given.get("offers") or ())


def others(request: SigningRequest, session: str | None, wording: WayMaker) -> Ways | None:
    """The other ways through; ``None`` where the request came with none. One that is
    only at the Mac is of the task the request was asked in."""
    given = request.choices
    if given is None:
        return None
    return wording.ways(
        [offer for offer in given["offers"] if offer["id"] != given.get("way")],
        given["withheld"], _then, lambda line: placed(line, session, wording.for_task))


def more(way: Mapping[str, Any] | None, wording: WayMaker) -> Rows:
    """What stands behind "More about this choice"."""
    if way is None:
        return ()
    return tuple(Detail(name, wording.said(str(way[key]))) for name, key in (
        ("When it is right", "when"), ("What is not checked", "skips"),
        ("How it is undone", "undo"), ("For", "good"), ("Against", "cost")))


# -- days and hours ----------------------------------------------------------------------


def day(written: str, now: float | None = None) -> str:
    """A date as it is read, "2 December 2026"; without its year where ``now`` is
    in the same one."""
    try:
        date = datetime.date.fromisoformat(written)
    except ValueError:
        return written
    this = now is not None and (
        datetime.datetime.fromtimestamp(now, datetime.UTC).astimezone().year == date.year)
    return f"{date.day} {_MONTHS[date.month - 1]}" + ("" if this else f" {date.year}")


def left(seconds: float) -> str:
    """How long there still is: "23 hours", "30 minutes", "a minute"."""
    minutes = int(seconds // 60)
    count, unit = (minutes // 60, "hour") if minutes >= 60 else (minutes, "minute")
    if minutes <= 1:
        return "a minute"
    return f"{count} {unit}" + ("s" if count > 1 else "")

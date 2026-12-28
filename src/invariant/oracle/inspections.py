"""What the agents found on work that has landed, for the app (ADR-045 I26B): the engine's half
of the feature ``oracle-reviews``, and its entry.

The landings are read by ``oracle/reviews``, and whether a finding can be sent back is
``oracle/reviewactions``' to say. Both are the host's, so what the feature needs of them is
lent to it (:class:`Lent`) and none is imported. Their names for a reason, a pass and how a
finding stands are the keys of the tables here, each of which is asked in its order: why a
landing is worth a look (:data:`WORTH`), what a pass let through (:data:`PASSES`), and why a
finding cannot be sent back (:data:`WHY_NOT`).

A feature is a declared list the composition root is handed (``slots.Contribution``), so no
pattern is named.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from http import HTTPStatus
from itertools import groupby
from typing import Any

from ..core.errors import InvariantError
from ..core.plainwords import plain
from . import slots
from .contract import reviews as contract
from .contract.shared import Count, Detail, Opens
from .reads import Reads, called
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup

#: The feature's id, in the app and here.
FEATURE = "oracle-reviews"
#: Its screens there: the list, and one landing.
INSPECTIONS, LANDING = "inspections", "landing"

NO_CALLS = "No calls for you here"
UNREAD = ("What the agents found cannot be read now. Oracle asks again by itself, and nothing is "
          "lost.")
#: By which setting a project says for how long its landings are kept, for who looks for it.
SET_WITH, KEPT_BY = "Set for each project with", "oracle.reviews.days"
GONE = "This landing is not kept any more. No calls for you here."
UNREAD_ONE = "What was found on it cannot be read now. Oracle asks again by itself."
#: What a house rule goes by whose name is not known, and where none can be read at all.
RULE_GONE, UNNAMED = "a house rule that is gone", "a house rule"
_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September",
           "October", "November", "December")

Read = Mapping[str, Any]


@dataclass(frozen=True)
class Lent:
    """What the inspections are given of the host, by injection
    (``patterns.rst#enterprise.dependency-injection``).

    ``landings`` answers all landings of the last days, ``findings`` one landing's, each with
    the key it is sent back by or ``None``, and ``None`` for a landing that is not kept. Both
    raise an ``InvariantError`` where that cannot be read. ``most`` is the letters a note may
    have.
    """

    landings: Callable[[], Mapping[str, Any]]
    findings: Callable[[str], Sequence[tuple[Mapping[str, Any], str | None]] | None]
    most: int


# -- numbers, days and names ------------------------------------------------------------------


def _many(n: int, one: str, several: str | None = None) -> str:
    return f"{n} {one if n == 1 else several or one + 's'}"


def _joined(names: Sequence[str]) -> str:
    """Names as a sentence lists them."""
    return " and ".join(part for part in (", ".join(names[:-1]), *names[-1:]) if part)


def _ended(said: str) -> str:
    """A quotation as the end of a sentence, whose own full stop is enough."""
    return f"“{said}”" if said.endswith((".", "!", "?", "…")) else f"“{said}”."


def _day(at: float) -> date:
    return datetime.fromtimestamp(at, timezone.utc).astimezone().date()


def days_of(at: float, now: float) -> str:
    """The days a landing stands under, by the Mac's calendar. A week begins on Monday."""
    day, today = _day(at), _day(now)
    monday, its_monday = (one - timedelta(days=one.weekday()) for one in (today, day))
    if day >= today:
        return "Today"
    if day == today - timedelta(days=1):
        return "Yesterday"
    if its_monday == monday:
        return "Earlier this week"
    if its_monday == monday - timedelta(days=7):
        return "Last week"
    return f"Week of {its_monday.day} {_MONTHS[its_monday.month - 1]}"


def _names(titles: Iterable[str | None], unknown: str) -> str:
    """The house rules in a sentence, by their names; ``unknown`` once for all without one."""
    return _joined(tuple(dict.fromkeys(f"“{title}”" if title else unknown for title in titles)))


# -- why a landing is worth a look, and what let it land ------------------------------------------


def _back(n: int) -> str:
    return "Its follow-up is not done yet." if n == 1 else "Their follow-ups are not done yet."


def _sent_back(n: int) -> str:
    return f"You sent {_many(n, 'finding')} back"


#: What a pass of the user's let through, by the reader's name for it: it is told how many places
#: or checkpoints that were, and which house rules it was given for.
PASSES: Mapping[str, Callable[[int, str], str]] = {
    "exception": lambda n, rules: (
        f"You allowed {'one place' if n == 1 else f'{n} places'} to break {rules}."),
    "grant": lambda n, rules: f"You gave {rules or 'it'} a one-time pass.",
    "override": lambda n, rules: (
        f"You let it go past {'a checkpoint' if n == 1 else f'{n} checkpoints'}."),
}


def _passes(why: Iterable[Read], unknown: str) -> tuple[str, ...]:
    return tuple(PASSES[one["ruling"]](one["n"], _names(one["rules"], unknown))
                 for reason in why for one in reason.get("passes") or ())


def _not_met(reason: Read, unknown: str) -> str:
    if reason["n"] > 1:
        return f"{reason['n']} house rules were not met."
    name = _names(reason["rules"], unknown)
    return f"{name[0].upper()}{name[1:]} was not met."


@dataclass(frozen=True)
class Standing:
    """A reason a landing stands out: its pill, and its sentence, which is told what the reader
    says of it and what a rule without a name goes by. A pass has none, since every pass is
    said beside whatever the first reason is."""

    pill: Callable[[int], str]
    says: Callable[[Read, str], str | None]


#: By the reader's name for it. The first the reader names is the pill.
WORTH: Mapping[str, Standing] = {
    "overturned": Standing(_sent_back, lambda reason, _: _back(reason["n"])),
    "fail": Standing(lambda n: f"Landed with {_many(n, 'fail')}", _not_met),
    "ruling": Standing(lambda _: "Landed under your pass", lambda *_: None),
}


# -- how a finding stands --------------------------------------------------------------------------


#: How a finding was judged, in a sentence and as a group's heading, in the order of the groups.
STATUSES: Mapping[str, tuple[str, str]] = {
    "fail": ("fail", "Did not pass"), "pass": ("pass", "Passed"),
    "na": ("not applicable", "Not applicable")}

#: Why a finding cannot be sent back, told the project's name; the first that is so.
WHY_NOT: tuple[tuple[Callable[[Read, bool], bool], str], ...] = (
    (lambda found, _: found["followed"] is True, "You sent it back. Its follow-up is not done yet."),
    (lambda found, _: found["status"] == "fail",
     "A fail cannot be sent back: it already stands against the work."),
    (lambda _, backlog: not backlog,
     "{name} keeps no backlog, so nothing can be sent back from here."),
    (lambda found, _: found["followed"] is None,
     "{name}’s line cannot be read now, so nothing can be sent back from here."),
    (lambda found, _: not found["rule"],
     "It is not known which house rule this is, so it cannot be sent back."),
)


def _applies_not(found: Read) -> str | None:
    if found["status"] != "na":
        return None
    why = " ".join((found.get("na") or "").replace("_", " ").replace("-", " ").split())
    return (f"It does not apply here: {why}." if why and plain(why) else
            "It does not apply here.")


def _written(found: Read) -> str:
    """What was written about it, where that is plain words."""
    note, yours = " ".join((found.get("note") or "").split()), found.get("by") == "user"
    if not note:
        return "The agent wrote nothing about it."
    if not plain(note):
        return (f"What {'you wrote' if yours else 'was found'} is in technical words. It stands "
                "under Technical details.")
    return f"{'You wrote' if yours else 'Found'}: {_ended(note)}"


def _who(found: Read) -> str:
    if found.get("by") == "user":
        return "You sent it back before it landed."
    return "An agent inspected it." if found.get("agent") else "It is not known who inspected it."


def _before(before: Sequence[Read]) -> str | None:
    """How it stood each time before this one."""
    if not before:
        return None
    said = ", then ".join(STATUSES[one["status"]][0] for one in before)
    return (f"It was inspected once more since: {said} before." if len(before) == 1 else
            f"It was inspected {len(before)} times before this: {said}.")


def _details(*named: tuple[str, str | None]) -> tuple[Detail, ...]:
    return tuple(Detail(name, value) for name, value in named if value)


def _technical(found: Read, before: Sequence[Read]) -> tuple[Detail, ...]:
    return _details(
        ("house rule", found["rule"]),
        ("inspected by", _judged_by(found)),
        ("why it does not apply", found.get("na")),
        ("what it cites", _cites(found)), ("what was read", _read_for(found)),
        ("what was written", (found.get("note") or "").strip()),
        *(named for one in before for named in _earlier(one)))


def _judged_by(found: Read) -> str:
    return ("you" if found.get("by") == "user" else
            " on ".join(filter(None, (found.get("agent"), found.get("model")))))


def _cites(found: Read) -> str:
    return "\n".join(found.get("evidence") or ())


def _read_for(found: Read) -> str:
    return ", ".join(found.get("read") or ())


def _earlier(one: Read) -> Iterable[tuple[str, str]]:
    """How a finding that was judged again stood before: what was written, by whom it was
    judged and what that rested on."""
    said = f"before, {STATUSES[one['status']][0]}"
    yield said, (one.get("note") or "").strip()
    yield f"{said}, inspected by", _judged_by(one)
    yield f"{said}, what it cites", _cites(one)
    yield f"{said}, what was read", _read_for(one)


# -- the two screens --------------------------------------------------------------------------------


class InspectionPage:
    """The routes of the inspections, over the reads of one moment.

    A landing without a pass and without a fail counts as one with no rule to judge, wherever
    that is said: a house rule that did not apply judged nothing.
    """

    def __init__(self, read: Callable[[], Reads], lent: Lent) -> None:
        self._read, self._lent = read, lent

    def group(self) -> RouteGroup:
        return RouteGroup(contract.FEATURE.id, (
            Endpoint(contract.GET_INSPECTIONS, lambda call: Data(self.inspections())),
            Endpoint(contract.GET_LANDING, self._one)))

    def counts(self, _reads: Reads) -> tuple[Count, ...]:
        """How many landed, for the first screen; nothing where none did or none can be read."""
        try:
            read = self._lent.landings()
        except InvariantError:
            return ()
        landings = read["landings"]
        if not landings:
            return ()
        worth = sum(1 for one in landings if one["why"])
        return (Count("landings", f"{_many(len(landings), 'landing')} in {_many(read['days'], 'day')}"
                      + (f", {worth} worth a look" if worth else ""),
                      Opens("screen", INSPECTIONS, {})),)

    # -- the list ---------------------------------------------------------------------------------

    def inspections(self) -> contract.Inspections:
        try:
            read, reads = self._lent.landings(), self._read()
        except InvariantError as exc:
            return self._unread(_details(("Why", str(exc))))
        why = _details(*((f"Why, of {error['project']}", error["error"])
                         for error in read["errors"]))
        if read["fewest"] is None and read["errors"]:
            return self._unread(why)
        landings, unnamed = read["landings"], self._unnamed(read)
        worth = tuple(contract.WorthALook(
            *self._whose(one, reads), *self._why(one["why"], unnamed(one)))
            for one in landings if one["why"])
        return contract.Inspections(
            self._first(read), worth, slots.SHOWN, self._more(len(worth)),
            tuple(self._clear((one for one in landings if not one["why"]), read["now"], reads)),
            self._notes(read), self._kept(read), (*_details((SET_WITH, KEPT_BY)), *why))

    @staticmethod
    def _unread(why: tuple[Detail, ...]) -> contract.Inspections:
        return contract.Inspections(UNREAD, (), slots.SHOWN, None, (), (), None, why)

    @staticmethod
    def _more(n: int) -> str | None:
        return f"{n - slots.SHOWN} more" if n > slots.SHOWN else None

    @staticmethod
    def _first(read: Read) -> str:
        """Whether anything is asked, and what a wrong finding asks for."""
        landings = read["landings"]
        if landings:
            return (f"{NO_CALLS}, and you sign none of it. It is what the agents found on work that "
                    "has already landed." + (
                        " If a finding looks wrong, send it back: a follow-up then goes first on "
                        "its line." if any(one["backlog"] for one in landings) else ""))
        days = read["fewest"] or read["days"]
        when = "in the last day" if days == 1 else f"in the last {days} days"
        return (f"{NO_CALLS}. In what can be read, nothing has landed {when}." if read["errors"]
                else f"{NO_CALLS}. Nothing has landed {when}.")

    @staticmethod
    def _whose(one: Read, reads: Reads) -> tuple[str, str, str, int, str, float]:
        """A landing by its key, with its project, its title and its time. It is called as its
        stop on the line is, while there is one."""
        project = reads.project(one["project_key"])
        title = next((task.title for task in (project.tasks if project is not None else ())
                      if task.landing == one["id"]), None)
        return (one["id"], one["project_key"], one["project"],
                project.tint if project is not None else 0,
                title or called(one["name"], one["session"], one["task"]), one["at"])

    @staticmethod
    def _why(why: Sequence[Read], unknown: str) -> tuple[str, str]:
        """The pill, and the sentences below it."""
        first = WORTH[why[0]["kind"]]
        said = first.says(why[0], unknown)
        return (first.pill(why[0].get("n", 1)),
                " ".join((*((said,) if said else ()), *_passes(why, unknown))))

    def _clear(self, landings: Iterable[Read], now: float,
               reads: Reads) -> Iterable[contract.ClearDays]:
        for title, group in groupby(landings, key=lambda one: days_of(one["at"], now)):
            found = tuple(group)
            yield contract.ClearDays(title, self._days(found), tuple(
                contract.LandingRow(*self._whose(one, reads),
                                    ", ".join(self._counted(one)) or "No house rule applied to it.")
                for one in found))

    @staticmethod
    def _days(landings: Sequence[Read]) -> str:
        n, without = len(landings), sum(map(_unjudged, landings))
        if n == 1:
            return f"1 landing, {'no rule to judge' if without else 'a pass'}"
        return f"{n} landings, " + (f"{without} with no rule to judge" if without
                                    else "every one a pass")

    @staticmethod
    def _counted(one: Read) -> tuple[str, ...]:
        return tuple(f"{one['counts'][status]} {said}" for status, (said, _) in STATUSES.items()
                     if one["counts"][status])

    def _notes(self, read: Read) -> tuple[str, ...]:
        """What the numbers leave out."""
        landings = read["landings"]
        said = []
        for n, one, several in (
                (sum(map(_unjudged, landings)), "had no rule to judge", "had no rule to judge"),
                (sum(1 for found in landings if found["no_commit"]),
                 "does not say which change it is", "do not say which change they are")):
            if n:
                said.append(f"{n} of these landings {one if n == 1 else several}."
                            if len(landings) > 1 else f"This landing {one}.")
        return (*said, *(_missing(error) for error in read["errors"]))

    @staticmethod
    def _kept(read: Read) -> str:
        fewest, most = read["fewest"] or read["days"], read["days"]
        return (f"Landings are kept here for {_many(most, 'day')}." if fewest == most else
                f"Landings are kept here for {fewest} to {most} days, as each project has it.")

    @staticmethod
    def _unnamed(read: Read) -> Callable[[Read], str]:
        """What a house rule of a landing goes by that has no name: its project's cannot be read,
        or it is gone."""
        unread = {error["project_key"] for error in read["errors"]
                  if error.get("part") == "ruleset"}
        return lambda one: UNNAMED if one["project_key"] in unread else RULE_GONE

    # -- one landing --------------------------------------------------------------------------------

    def _one(self, call: Call) -> Answer:
        try:
            return self._landing(call.query.get("id", ""))
        except InvariantError:
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, UNREAD_ONE)

    def _landing(self, key: str) -> Answer:
        read = self._lent.landings()
        of = key.rpartition("|")[0]
        errors = [error for error in read["errors"] if error["project_key"] == of]
        if any(not error.get("part") for error in errors):
            return Refused(HTTPStatus.SERVICE_UNAVAILABLE, UNREAD_ONE)
        one = next((one for one in read["landings"] if one["id"] == key), None)
        found = self._lent.findings(key) if one is not None else None
        if one is None or found is None:
            return Refused(HTTPStatus.NOT_FOUND, GONE)
        unknown = self._unnamed(read)(one)
        back = next((why["n"] for why in one["why"] if why["kind"] == "overturned"), 0)
        name = one["project"]
        return Data(contract.Landing(
            *self._whose(one, self._read()), self._says(one, back),
            (*((f"{_sent_back(back)}. {_back(back)}",) if back else ()),
             *_passes(one["why"], unknown)),
            self._counted(one), tuple(self._groups(found, one, unknown)),
            f"Sending it back files a follow-up with your note and puts it first on {name}’s "
            "line. The work that landed stays as it is.", self._lent.most,
            tuple(map(_missing, errors)),
            _details(("Commit", one["commit"] or "It was not kept."), ("Task", one["session"]),
                     *((f"Why, of {error['project']}", error["error"]) for error in errors))))

    @staticmethod
    def _says(one: Read, back: int) -> str:
        if back:
            follow_up, stands = ("a follow-up", "is") if back == 1 else ("follow-ups", "are")
            return (f"{NO_CALLS}. The work has landed and stays, and {follow_up} for what you sent "
                    f"back {stands} on the line.")
        return f"{NO_CALLS}. The work has landed, and " + (
            "nothing changes if you do nothing." if one["counts"]["total"]
            else "no house rule applied to it.")

    def _groups(self, found: Sequence[tuple[Read, str | None]], one: Read,
                unknown: str) -> Iterable[contract.Findings]:
        """The findings that stand, by how they do; no fail is folded away."""
        for status, (_, heading) in STATUSES.items():
            stand = tuple(self._finding(n, found, one, unknown) for n, (each, _) in enumerate(found)
                          if each["status"] == status and not each["superseded"])
            if not stand:
                continue
            shown = len(stand) if status == "fail" else slots.SHOWN
            yield contract.Findings(status, f"{heading}, {len(stand)}", shown,
                                    self._more(len(stand)) if len(stand) > shown else None, stand)

    @staticmethod
    def _finding(n: int, all_found: Sequence[tuple[Read, str | None]], one: Read,
                 unknown: str) -> contract.Finding:
        found, key = all_found[n]
        before = [each for each, _ in all_found[:n] if each["rule"] == found["rule"]]
        why_not = next((says.format(name=one["project"]) for so, says in WHY_NOT
                        if so(found, one["backlog"])), None)
        title = found["title"] if found["title"] != found["rule"] else None
        return contract.Finding(
            found["rule"] or "", title or f"{unknown[0].upper()}{unknown[1:]}",
            "back" if found["followed"] else found["status"], _applies_not(found),
            _written(found), _who(found), _before(before),
            None if why_not else key, why_not, _technical(found, before))


def _unjudged(one: Read) -> bool:
    return not one["counts"]["pass"] and not one["counts"]["fail"]


#: What is missing where a part of a project cannot be read, by the reader's name for the part.
_MISSING: Mapping[str | None, str] = {
    None: "{name} cannot be read now, so its landings are missing here.",
    "ruleset": "The house rules of {name} cannot be read, so its findings go without their names.",
    "queue": "The line of {name} cannot be read, so what you sent back may be missing here."}


def _missing(error: Read) -> str:
    return _MISSING[error.get("part")].format(name=error["project"])


def contribution(read: Callable[[], Reads], lent: Lent) -> slots.Contribution:
    """The feature as the host is handed it."""
    page = InspectionPage(read, lent)
    return slots.Contribution(FEATURE, routes=page.group(), counts=page.counts,
                              screens=(INSPECTIONS, LANDING))

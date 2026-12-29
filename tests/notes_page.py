"""A Mac with notes on its documents, for the tests of the notes (ADR-045 I24B), and the recorder
of what it answers.

The answers are the engine's, over the library's own routes, a line in memory and a machine that
is made up, so what the app is shown can be held to what the engine says:

    PYTHONPATH=src:tests python -m notes_page

writes them. ``test_oracle_notes`` records again and compares. A note's id differs from run to
run, so its name in the test stands in for it. Nothing of this Mac is read or written.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import test_docs_routes as docs
from note_sorters import StandIn
from test_oracle_reads import BILLING, billing, entry, idle, lost, row, signal, start
from test_oracle_talk import PHONE, World, _host

from invariant.core.errors import StateError
from invariant.core.home import HOME_ENV
from invariant.core.queue import DONE, FAILED, QUEUED, SORTING, STARTED
from invariant.oracle import talk
from invariant.oracle.appapi import AppFront, Offered
from invariant.oracle.contract import documents as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import document, to_json
from invariant.oracle.documents import said
from invariant.oracle.documents.builds import LiveTask
from invariant.oracle.documents.feature import Course, Lent, Library, Registered
from invariant.oracle.exchange import Request
from invariant.oracle.reads import CLOSED, DELIVERED, OPEN_ITEM, Item

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/documents/tests/recorded.json"

#: The noon everything here happens at, on every Mac.
NOON = 1797422400.0
MINUTE, DAY = 60.0, 86400.0
#: Made up: what the stand-in for the scan finds.
SECRET = "correct-horse-battery"
PAGE = "design/tokens"
PAGES = {
    "index": ("Billing", "<section id='top'><h1>Billing</h1><p>What we send.</p></section>", None),
    PAGE: ("Access", "<section id='access'><h1>Access</h1><p>Who may.</p>"
           "<section id='s1'><h2>Part 1</h2><p>A token lasts a day.</p></section>"
           "<section id='s2'><h2>Part 2</h2>" + docs.need("DEC_1") + "</section></section>",
           "Design")}
NEEDS = [{"id": "DEC_1", "type": "dec", "type_name": "Decision", "title": "One token",
          "status": "accepted", "docname": PAGE}]
ALWAYS = Course(backlog=True, on_the_line=True, starts=True, items_start=True)


class Talks(World):
    """The conversations of the project, with the talker that sends to them."""

    def __init__(self) -> None:
        super().__init__(turn="ended")
        self.rows: list[dict[str, Any]] = []
        self.sender = self.talker()
        self.sender.fresh = self.sender.attention = None  # type: ignore[assignment]


class NoteMac(docs.Mac):
    """Billing with its documents landed, a line, a backlog and conversations."""

    def __init__(self, tmp_path: Path, landed: bool = True) -> None:
        tmp_path.mkdir(parents=True, exist_ok=True)
        super().__init__(tmp_path)
        self.registered[0] = Registered(BILLING, "Billing", 0, self.registered[0].root)
        self.at = NOON
        self.builds.clock = lambda: self.at
        self.sorter = StandIn()
        self.talks = Talks()
        self.talks.sender.fresh = self.document
        self.talks.sender.attention = lambda project, host: dict(self.talks.record)
        self.course: Course | None = ALWAYS
        self.fails = False
        self.unscanned = False
        self.scanned: list[str] = []
        self.lent = Lent(
            reads=self.reads, document=self.document, talk=self.talks.talk,
            talker=self.talks.sender, course=lambda root: self.course, private=self.private)
        self.library = Library(
            self.home, self.builds, lambda: self.registered, lambda key: self.tasks.get(key, []),
            sorter=self.sorter, lent=self.lent)
        self.book = self.library._notebook
        #: The files each task has changed: git is not asked here.
        self.touches: dict[str, set[str]] = {}
        self.library._touched = lambda project, tasks: {  # type: ignore[method-assign]
            task.session: frozenset(self.touches.get(task.session, ())) for task in tasks}
        self.front = AppFront(
            None, [self.library.group()], offered=lambda: Offered(False, False, None),
            own_page=lambda headers: headers.get("origin") == "own", body_cap=4096,
            clock=lambda: self.at)
        self.quiet()
        if landed:
            self.land(pages=PAGES, needs=NEEDS, touched={})

    # -- what the machine says ------------------------------------------------------------

    def quiet(self) -> None:
        """Nothing on the line and nothing in the backlog."""
        self.entries: list[dict[str, Any]] = []
        self.starts: list[dict[str, Any]] = []
        self.items: dict[str, Item] = {}
        self.state: dict[str, Any] = {}
        self.unread = False

    def reads(self) -> Any:
        if self.fails:
            raise StateError("the Mac is down")
        machine = billing(self.entries, self.starts, self.talks.rows, **self.state)
        machine.at = self.at
        if self.unread:
            machine.chains["projects"][BILLING]["error"] = "no line"
        return machine.reader(titles=lambda root: {i: one.title for i, one in self.items.items()},
                              items=lambda root: self.items).read()

    def document(self) -> dict[str, Any]:
        if self.fails:
            raise StateError("the Mac is down")
        return {"now": self.at, "projects": [
            {"project": {"key": BILLING, "name": "Billing"}, "rows": self.talks.rows}]}

    def private(self, root: Path, text: str) -> tuple[str, ...]:
        if self.unscanned:
            raise StateError("no patterns")
        self.scanned.append(text)
        return (SECRET,) if SECRET in text else ()

    def works(self, session: str = "s1", title: str = "Round the sums", **host: Any) -> None:
        """A task under way whose conversation is open."""
        of = {"turn": "ended", "host": f"h-{session}", **host}
        self.talks.rows.append(row(session, turn="busy", hosts=[_host(**of)]) | {
            "name": f"{title.replace(' ', '-').lower()}-{session}"})
        self.tasks.setdefault(BILLING, []).append(LiveTask(session, title, self.tmp / session))

    # -- the app's door -------------------------------------------------------------------

    def send(self, request: Request) -> Any:
        return self.front.answer(request, request.headers, urlsplit(request.path), PHONE)

    def tap(self, path: str, body: Mapping[str, Any], status: int = 200) -> Any:
        """The data of a ``POST``, held to the schema, or the sentence of a refusal."""
        response = self.send(Request("POST", f"/api/v1{path}", {
            "origin": "own", "content-type": "application/json"},
            json.dumps(body, ensure_ascii=False).encode()))
        found = json.loads(response.body)
        assert response.status == status, found
        assert response.header("content-encoding") is None
        if status != 200:
            return found["error"]
        written = document(contract.FEATURE)
        route = next(r for r in written["x-routes"] if r["path"] == f"/api/v1{path}" and r["method"] == "POST")
        check(found["data"], {**route["answer"], "$defs": written["$defs"]})
        return found["data"]

    def keep(self, words: str = "This is too long.", once: str = "once-1", status: int = 200,
             **more: Any) -> Any:
        return self.tap("/notes", {
            "once": once, "project": BILLING, "page": PAGE, "need": None, "place": "s1",
            "heading": "Part 1", "quote": "A token lasts a day.", "words": words, **more}, status)

    def change(self, note: str, do: str, words: str | None = None, status: int = 200) -> Any:
        return self.tap("/notes/change", {"id": note, "do": do, "words": words}, status)

    def tell(self, session: str = "s1", once: str = "tell-1", status: int = 200,
             **more: Any) -> Any:
        return self.tap("/notes/tell", {
            "once": once, "session": session, "project": BILLING, "page": PAGE, "place": "s1",
            "heading": "Part 1", "quote": "A token lasts a day.", "words": "Make it an hour.",
            **more}, status)

    def notes(self, status: int = 200, page: str = PAGE, project: str = BILLING) -> Any:
        return self.ask("/notes", status, project=project, page=page)

    def note(self) -> Any:
        (found,) = self.notes()["notes"]
        return found

    def everything_kept(self) -> str:
        """What stands in any file under this Mac's folder."""
        return "".join(file.read_text("utf-8", "replace") for file in self.tmp.rglob("*")
                       if file.is_file())


# -- every way a note can stand ------------------------------------------------------------------

CHANGE, TRY = ("change", "take_back"), ("change", "try", "take_back")


@dataclass(frozen=True)
class Row:
    """A row of the page's table: how a note gets there, and what is said and offered then.
    ``opens`` is the entry its sentence speaks of."""

    does: Callable[[NoteMac, str], None]
    says: str
    may: tuple[str, ...] = ()
    tone: str = "plain"
    opens: str | None = None
    open: bool = True


def _sorting(state: str = QUEUED, before: int = 0, **given: Any) -> Callable[[NoteMac, str], None]:
    """Its sorting is on the line in ``state``, with ``before`` queued ones ahead of it."""
    def does(mac: NoteMac, note: str) -> None:
        asked, more = _asked(mac, note), dict(given)        # a row is asked for more than once
        machine = {key: more.pop(key) for key in ("starts", "signals", "alive") if key in more}
        mac.entries += [entry(f"Q8{n}", ref="BUG_1") for n in range(before)]
        mac.entries.append(entry(asked, ref=SORTING, state=state, added_by="oracle",
                                 **more.pop("entry", {})))
        if state == STARTED:
            mac.sorter.goes(BILLING, asked, STARTED)
            mac.entries[-1]["session"] = "s9"
            mac.starts = [start(asked, "s9", ref=SORTING, **machine.get("starts", {}))]
            mac.talks.rows = [row("s9", signals=machine.get("signals", ()),
                                  alive=machine.get("alive", True))]
        elif "starts" in machine:
            mac.entries.append(entry("Q70", ref="BUG_9", state=STARTED, session="s1"))
            mac.starts = [start("Q70", "s1")]
        mac.course = more.pop("course", mac.course)
        mac.unread = more.pop("unread", False)
        mac.state = dict(more)
    return does


def _asked(mac: NoteMac, note: str) -> str:
    mac.book.look()
    return mac.book.get(note).asked


def _ended(state: str, times: int = 1) -> Callable[[NoteMac, str], None]:
    def does(mac: NoteMac, note: str) -> None:
        for _ in range(times):
            asked = _asked(mac, note)
            mac.sorter.goes(BILLING, asked, state)
            mac.entries.append(entry(asked, ref=SORTING, state=state))
            mac.book.look()
    return does


def _shut(mac: NoteMac, note: str) -> None:
    mac.sorter.shut = True
    mac.book.look()


def _off(mac: NoteMac, note: str) -> None:
    mac.sorter.takes_off(BILLING, _asked(mac, note))
    mac.book.look()


def _nothing(mac: NoteMac, note: str) -> None:
    _asked(mac, note)
    mac.book.nothing(note, "The page says so already.")


def _became(stands: str | None = OPEN_ITEM, state: str | None = None, before: int = 0,
            covered: bool = False, entry_: Mapping[str, Any] | None = None,
            course: Course = ALWAYS, unread: bool = False) -> Callable[[NoteMac, str], None]:
    def does(mac: NoteMac, note: str) -> None:
        _asked(mac, note)
        mac.book.became(note, "IDEA_7", covered)
        if stands is not None:
            mac.items = {"IDEA_7": Item("Tokens last an hour", stands)}
        mac.entries += [entry(f"Q8{n}", ref="BUG_1") for n in range(before)]
        if state is not None:
            mac.entries.append(entry("Q90", ref="IDEA_7", state=state, **(entry_ or {})))
        if state == STARTED:
            mac.starts = [start("Q90", "s1", ref="IDEA_7")]
        mac.course, mac.unread = course, unread
    return does


_WAITS = "Waits to be sorted."
_BY_HAND = Course(True, True, starts=False, items_start=False)
#: Only what the backlog puts on the line starts by itself, and only what the user puts there does.
_BACKLOG_STARTS = Course(True, True, starts=False, items_start=True)
_YOURS_START = Course(True, True, starts=True, items_start=False)
#: An entry the backlog put on the line.
_MIRRORED = {"added_by": "backlog"}
_FIRST = "In the backlog, and on the line. "

#: Every row of ``interfaces/oracle-app/notes``, "How a note stands", by the name the app's tests
#: know its answer by, and the same rows where something makes them hold in another way.
ROWS: dict[str, Row] = {
    "kept": Row(lambda mac, note: None, "Kept. It goes to an agent to be sorted.", CHANGE),
    "held": Row(_shut, "Kept. The line cannot be written just now; it is tried again by itself.",
                CHANGE, "warn"),
    "failed": Row(_ended(FAILED), "Not sorted yet: the task for it did not finish.",
                  TRY, "warn"),
    "twice": Row(_ended(DONE, 2), "Not sorted yet: two tasks ended without it.",
                 TRY, "warn"),
    "off": Row(_off, "Not sorted: you took that task off the line.", TRY),
    "nothing": Row(_nothing, "No item came of it. The agent says: “The page says so already.”",
                   CHANGE, open=False),
    "sorting_calls": Row(_sorting(STARTED, signals=[signal("waiting", "permission")]),
                         "The task that sorts it needs you.", (), "warn", "Q1"),
    "sorting_lost": Row(_sorting(STARTED, starts={"lost": lost()}, alive=False),
                        "The task that sorts it needs you.", (), "warn", "Q1"),
    "sorting": Row(_sorting(STARTED), "An agent is sorting it now.", (), "plain", "Q1"),
    "sorting_reopens": Row(_sorting(STARTED, starts={"lost": lost(due=NOON + 60)}, alive=False),
                           "An agent is sorting it now.", (), "plain", "Q1"),
    "paused": Row(_sorting(paused={"by": "user"}),
                  f"{_WAITS} The line is paused, so that waits until you resume it.",
                  CHANGE, "plain", "Q1"),
    "paused_by_hand": Row(_sorting(course=_BY_HAND, paused={"by": "user"}),
                          "Waits to be sorted, once you resume the line and start “Sort your "
                          "notes” there.", CHANGE, "plain", "Q1"),
    "by_hand": Row(_sorting(course=_BY_HAND),
                   "Waits to be sorted, once you start “Sort your notes” on the line.",
                   CHANGE, "plain", "Q1"),
    "line_held": Row(_sorting(idle=idle("Q1", window={"session": None})),
                     f"{_WAITS} Nothing starts on the line now; the line says why.",
                     CHANGE, "plain", "Q1"),
    "line_held_by_the_budget": Row(_sorting(usage={"hold": "over"}, starts={}),
                                   f"{_WAITS} Nothing starts on the line now; the line says why.",
                                   CHANGE, "plain", "Q1"),
    "line_held_by_starts": Row(_sorting(idle=idle("Q1", failed=2)),
                               f"{_WAITS} Nothing starts on the line now; the line says why.",
                               CHANGE, "plain", "Q1"),
    "waits_for_something": Row(_sorting(entry={"unmet": [{"on": "BUG_9", "state": "open"}]}),
                               f"{_WAITS} The line says why.", CHANGE, "plain", "Q1"),
    "others_first": Row(_sorting(before=2), f"{_WAITS} 2 tasks are before that.",
                        CHANGE, "plain", "Q1"),
    "one_first": Row(_sorting(before=1), f"{_WAITS} 1 task is before that.",
                     CHANGE, "plain", "Q1"),
    "beside": Row(_sorting(starts={}, beside={
        "winding": False, "next": "Q1", "limit": None, "withheld": None, "failed": 0,
        "stopped": False}), f"{_WAITS} Its turn comes at the latest when the parallel tracks are done.",
        CHANGE, "plain", "Q1"),
    "comes_next": Row(_sorting(starts={}),
                      f"{_WAITS} That comes next, when the task under way is done.",
                      CHANGE, "plain", "Q1"),
    "soon": Row(_sorting(), f"{_WAITS} That starts by itself soon.", CHANGE,
                "plain", "Q1"),
    "line_unread": Row(_sorting(unread=True), _WAITS, CHANGE),
    "not_seen_yet": Row(lambda mac, note: mac.book.look(), _WAITS, CHANGE),
    "landed": Row(_became(DELIVERED, DONE), "The work has landed.", open=False),
    "dropped": Row(_became(CLOSED), "It was dropped.", open=False),
    "worked_on": Row(_became(state=STARTED), "Being worked on.", opens="Q90"),
    "task_failed": Row(_became(state=FAILED), "In the backlog. A task for it did not finish.",
                       opens="Q90"),
    "item_by_hand": Row(_became(state=QUEUED, entry_={"mode": "propose"}),
                        f"{_FIRST}It starts when you start it.", opens="Q90"),
    "backlog_by_hand": Row(_became(state=QUEUED, before=1, entry_=_MIRRORED, course=_YOURS_START),
                           f"{_FIRST}It starts when you start it.", opens="Q90"),
    "backlog_by_itself": Row(_became(state=QUEUED, entry_=_MIRRORED, course=_BACKLOG_STARTS),
                             f"{_FIRST}It stands first on the line.", opens="Q90"),
    "backlog_behind_yours": Row(
        _became(state=QUEUED, before=1, entry_=_MIRRORED, course=_BACKLOG_STARTS),
        f"{_FIRST}1 task is before it.", opens="Q90"),
    "item_waits": Row(_became(state=QUEUED, before=4), f"{_FIRST}4 tasks are before it.",
                      opens="Q90"),
    "item_first": Row(_became(state=QUEUED), f"{_FIRST}It stands first on the line.",
                      opens="Q90"),
    "not_on_the_line": Row(_became(), "In the backlog, not on the line."),
    "backlog_unread": Row(_became(stands=None), "In the backlog."),
    "item_unread": Row(_became(state=QUEUED, unread=True), "In the backlog."),
    "covered": Row(_became(state=QUEUED, before=4, covered=True),
                   "An item that was there covers it: “Tokens last an hour”. "
                   f"{_FIRST}4 tasks are before it.", opens="Q90"),
}


def stands(folder: Path, name: str) -> tuple[NoteMac, dict[str, Any]]:
    """A Mac with one note that stands as the row ``name`` has it, and what it answers."""
    mac = NoteMac(folder / name)
    ROWS[name].does(mac, mac.keep()["note"]["id"])
    return mac, mac.notes()


# -- the recorder --------------------------------------------------------------------------------

_ID = re.compile(r'"id": "([\w-]{12,})"')
_BOTH = "s1", "s2"


def _numbered(whole: dict[str, Any]) -> dict[str, Any]:
    """The same with the names a Mac makes up counted, since they differ each time."""
    met: dict[str, int] = {}
    return json.loads(_ID.sub(
        lambda found: f'"id": "made-up-{met.setdefault(found[1], len(met) + 1)}"',
        json.dumps(whole, ensure_ascii=False)))


#: What can become of a message, each with a reason where there is one.
SENT = {"held": (talk.HELD, None), "waits": (talk.QUEUED, None), "typed": (talk.TYPED, None),
        "delivered": (talk.DELIVERED, None), "not_confirmed": (talk.NOT_CONFIRMED, None),
        "someone_types": (talk.REFUSED, talk.WHY_TYPING), "closed": (talk.REFUSED, talk.WHY_GONE),
        "taken_back": (talk.CANCELLED, None)}


def send(state: str, reason: str | None = None) -> dict[str, Any]:
    """A message as the talker lists it."""
    return {"id": "sent-1", "row": f"{BILLING}|s1", "kind": talk.KIND_MESSAGE, "state": state,
            "reason": reason, "what": None, "at": NOON, "length": 20}


def _pages(folder: Path) -> dict[str, Any]:
    """The page's other answers: nobody left a note, what becomes of one, and whom one can go to."""
    def mac(name: str, course: Course = ALWAYS, sessions: tuple[str, ...] = (), **host: Any
            ) -> NoteMac:
        made = NoteMac(folder / name)
        made.course = course
        for session, title in zip(sessions, ("Round the sums", "Print the letters"), strict=False):
            made.works(session, title, **host)
        return made

    several = mac("several")
    for number, words in enumerate(("The first one.", "The second one.", "The third one.")):
        several.at = NOON + number * MINUTE
        several.keep(words, once=f"several-{number}", place=f"s{number % 2 + 1}",
                     heading=f"Part {number % 2 + 1}")
    first, second, third = (note.id for note in several.book.of(BILLING))
    several.book.look()
    several.items = {"IDEA_7": Item("Tokens last an hour", OPEN_ITEM)}
    several.book.became(second, "IDEA_7", False)
    several.book.nothing(third, "The page says so already.")
    _ended(FAILED)(several, first)
    gone = mac("gone")
    gone.keep(place="s1", heading="Part 9")
    gone.shelf().put(docs.make(folder / "newer", pages={
        **PAGES, PAGE: ("Access", "<section id='access'><h1>Access</h1></section>", "Design")},
        needs=[], touched={}), "c2", NOON)
    paused = mac("paused")
    paused.state = {"paused": {"by": "user"}}
    two = mac("two", sessions=_BOTH)
    two.touches["s2"] = {f"{PAGE}.rst"}
    needed = NoteMac(folder / "needed")
    ROWS["sorting_calls"].does(needed, needed.keep()["note"]["id"])
    told = mac("told", sessions=("s1",), turn="running")
    told.tell()
    return {
        "none": mac("none").notes(), "several": several.notes(), "section_gone": gone.notes(),
        "becomes_no_line": mac("noline", Course(True, False, True, False)).notes(),
        "becomes_no_line_by_itself": mac("emptied", Course(True, False, True, True)).notes(),
        "becomes_all_by_hand": mac("allhand", Course(True, False, False, False)).notes(),
        "becomes_started_by_hand": mac("hand", Course(True, True, False, True)).notes(),
        "becomes_items_by_hand": mac("items", Course(True, True, True, False)).notes(),
        "becomes_paused": paused.notes(),
        "no_backlog": mac("nob", Course(False, True, True, True), ("s1",)).notes(),
        "no_backlog_no_agent": mac("nobody", Course(False, True, True, True)).notes(),
        "one_agent": mac("one", sessions=("s1",)).notes(),
        "two_agents": two.notes(),
        "agent_not_writable": mac("shut", sessions=("s1",), tty=None).notes(),
        "told": told.notes(), "sorting_needs_you": needed.notes(),
    }


def _behind(folder: Path) -> dict[str, Any]:
    """The tasks behind a page: none, one, and more than stand there."""
    mac = NoteMac(folder)

    def tasks(count: int) -> Any:
        mac.items = {f"IDEA_{n}": Item(f"Tokens, step {n}", OPEN_ITEM, ("DEC_1",))
                     for n in range(1, count + 1)}
        mac.entries = [entry(f"Q{n}", ref=f"IDEA_{n}") for n in range(1, count + 1)]
        return mac.ask("/documents/tasks", project=BILLING, page=PAGE)

    return {"none": tasks(0), "one": tasks(1), "many": tasks(5)}


def record(folder: Path) -> dict[str, Any]:
    """Every answer, by its name: a note in each state, the page, and what a tap is answered."""
    states = {name: stands(folder / "states", name)[1]["notes"][0] for name in ROWS}
    mac = NoteMac(folder / "taps")
    refused = mac.keep(f"The word is {SECRET}.")
    kept = mac.keep()
    return _numbered({"states": states, "pages": _pages(folder / "pages"), "kept": {
        "kept": kept, "private": refused,
        "taken_back": mac.change(kept["note"]["id"], "take_back"),
        "left_out": mac.keep(once="another", quote=f"It is {SECRET}.")},
        "behind": _behind(folder / "behind"),
        "sent": {name: to_json(said.sent(send(*how))) for name, how in SENT.items()}})


def text_of(whole: dict[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()

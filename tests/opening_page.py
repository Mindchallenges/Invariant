"""A conversation opened from the app, over a made-up machine (ADR-045 I26D).

What the feature's tests share with what records its answers for the app's own tests
(``opening_recorded``). The turns, the runs, the page's signing desk and the passkey are the
real ones; the machine's reads are recorded small, as those of the lines' tests, and two
things are stood in for. :class:`Talks` is what is asked of each project and of the Mac, the
port ``TalkDesk``, held to the same cases as the real filling by ``test_talk_wiring``.
:class:`Opening` is the command: it asks for the passkey as ``oracle start-session --sign``
does, reads the first message from the file it is given, holds its name to the one it is told,
and puts a conversation on the made-up Mac.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from string import whitespace
from types import SimpleNamespace

from settings_page import Clock, StoodInFor
from test_oracle_reads import BILLING, Machine, entry, row, start, state
from webauthn_fake import RP_ID

from invariant.cli.run_wiring import HandedFiles, signed_runs, signs
from invariant.cli.setting_wiring import RUN_ENV
from invariant.core.errors import StateError
from invariant.core.home import load_user_config, signers_of
from invariant.core.signing import unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import newtalk
from invariant.oracle.contract import opening as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import read, schema_of, to_json
from invariant.oracle.contract.shared import RunSignature, RunTurn
from invariant.oracle.routes import Data, Refused, RouteGroup, Router
from invariant.oracle.signing import SigningPage
from invariant.oracle.startsession import LABEL_FORMAT, MAX_PROMPT, session_name

WEBSITE = "/work/website/.git"
NAME = "Look at the slow report"
#: What a conversation of that name is called, by the command and by every list.
WINDOW, SAID = "billing-look-at-the-slow-report", "Billing look at the slow report"
WORDS = "Look at the slow report.\n\nIt takes a minute since Monday. Say first what you find."
UNREAD = StateError("invariant.yaml is torn")
PAUSED = {"paused": {"at": "then", "reason": "you"}}
#: A line that takes parallel tracks, as ``chainview`` says it.
PARALLEL = {"beside": {"winding": False, "next": None, "limit": None, "withheld": None,
                       "failed": 0, "stopped": False}}


@dataclass(frozen=True)
class Works:
    """How a project's own conversations work: its model and effort, whether anything on its
    line starts by itself, and whether its agents work in a program Oracle opens."""

    model: str = "opus"
    effort: str = "high"
    starts: bool = True
    ours: bool = True


class Talks:
    """The port ``TalkDesk`` over a Mac that does not exist. ``works`` are by a project's
    folder, an exception for one that cannot be read, and ``named`` by its key its name."""

    MODELS = (("sonnet", "Sonnet"), ("opus", "Opus"), ("fable", "Fable"))
    #: What the made-up program takes for its own.
    TAKES = ("!", "#", "&")

    def __init__(self, home: Path, works: dict[Path, Works | Exception], roots: dict[str, Path],
                 clock) -> None:
        self.works, self.roots, self.clock = works, roots, clock
        self.files = HandedFiles(home, "conversation")
        self.named = {BILLING: "Billing", WEBSITE: "Website"}
        self.secret: tuple[str, ...] = ()
        self.always: tuple[str, ...] = ("fable",)
        #: The open conversations of a project by their names, each with its key once the scan
        #: sees it; what its main folder has that nobody saved; and whether anybody can look.
        self.open: dict[str, dict[str, str | None]] = {}
        self.unsaved: int | None = 0
        self.blind = False

    def _own(self, root: Path) -> Works:
        found = self.works[root]
        if isinstance(found, Exception):
            raise found
        return found

    def opens(self, root):
        return self._own(root).ours

    def models(self, root):
        own, order = self._own(root).model, [value for value, _ in self.MODELS]
        rows = [(None, dict(self.MODELS)[own]), *(one for one in self.MODELS if one[0] != own)]
        return [SimpleNamespace(
            value=value, says=says, locked=value is not None and (
                order.index(value) > order.index(own) or value in self.always),
            size=("same" if value is None else
                  "bigger" if order.index(value) > order.index(own) else "smaller"))
                for value, says in rows]

    def weigh(self, root, model):
        own, order = self._own(root), [value for value, _ in self.MODELS]
        was, becomes = (f"{dict(self.MODELS)[value]}, {own.effort} effort"
                        for value in (own.model, model or own.model))
        return SimpleNamespace(
            was=was, becomes=becomes, always=model in self.always,
            bigger=order.index(model or own.model) > order.index(own.model))

    def starts(self, root):
        return self._own(root).starts

    def private(self, root, text):
        self._own(root)
        return tuple(one for one in self.secret if one in text)

    def takes(self, words):
        # What nobody sees before the first letter is no beginning.
        return not words.lstrip(f"{whitespace}\u200b\u2060\ufeff").startswith(("-", "/", *self.TAKES))

    def prepared(self, project, label, words, model):
        self._own(self.roots[project])
        # The time is the same on every Mac that records it.
        label = label or time.strftime(LABEL_FORMAT, time.gmtime(self.clock()))
        there = self.open.get(project, {})
        name = session_name(self.named[project], label, set(there))
        more = [f"--model {model}"] if model else []
        return SimpleNamespace(
            name=name, label=label, others=len(there), unsaved=self.unsaved, folder=str(
                self.roots[project].name), taken=name != session_name(self.named[project], label, set()),
            command=" ".join(["agent", "--name", name, *more, *([repr(words)] if words else [])]))

    def found(self, project, name):
        if self.blind:
            raise StateError("nobody can look")
        return self.open.get(project, {}).get(name)

    def hold(self, words):
        return self.files.hold(words)

    def puts(self, project: str, name: str, seen: bool = True) -> None:
        """One is open on the Mac, and with ``seen`` the scan has it."""
        self.open.setdefault(project, {})[name] = f"{project}|host:h-{name}" if seen else None

    def goes_on(self, project: str, name: str, session: str, to: str | None = None) -> None:
        """The agent of ``name`` has begun a task. With ``to``, that task went on in the
        conversation of this name, and the first is still open: no key leads to it."""
        here = self.open.setdefault(project, {})
        here[name], here[to or name] = None, f"{project}|{session}"


class Opening(StoodInFor):
    """``oracle start-session``, as the run of the page begins it, over a :class:`Page`. It
    answers as the real one does: what it refuses is on the error output, and there is no
    answer then, but where the signature was refused."""

    signed_with = "--by"

    @staticmethod
    def told(argv):
        parser = argparse.ArgumentParser()
        for flag in ("--json", "--sign"):
            parser.add_argument(flag, action="store_true")
        parser.add_argument("verb", nargs=2)
        parser.add_argument("project")
        for name in ("--name", "--if-named", "--prompt-file", "--model", "--by"):
            parser.add_argument(name)
        return parser.parse_args(argv)

    def asks(self):
        return self.told(self.argv[3:]).by

    def writes(self):
        told, over = self.told(self.argv[3:]), self.over
        words = (Path(told.prompt_file).read_text(encoding="utf-8")
                 if told.prompt_file is not None else None)
        over.handed.append(words)
        name = over.desk.prepared(told.project, told.name, words, told.model).name
        if name != told.if_named:
            return ({"written": False, "refused": f"another window took the name {told.if_named}",
                     "signed": None}, 1) if told.sign else ("", 1)
        if over.fails == "before":
            return "", 1
        over.desk.puts(told.project, name, seen=over.seen)
        return ("", 1) if over.fails == "after" else (
            {"written": True, "name": name, "signed": self.request}, 0)


class Slow(Opening):
    """The command while nothing has come of it yet, until it ``goes``."""

    let = False

    def _go(self):
        if self.let:
            super()._go()

    def goes(self):
        self.let = True


@dataclass
class Page:
    """The feature over two projects, asked as the app asks it."""

    home: Path
    key: object
    line: tuple = ()
    current: tuple = ()
    rows: tuple = ()
    works: Works | Exception = field(default_factory=Works)
    #: What cannot be read: a whole project's scan, and a line alone.
    unread: bool = False
    torn: bool = False
    more: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.clock, self.audit, self.commands = Clock(), [], []
        self.handed: list[str | None] = []
        #: Whether the command fails, "before" or "after" it opened one, and whether the scan
        #: sees one that was opened.
        self.fails, self.seen = "", True
        self.read_anew, self.device, self.served, self.held = 0, "phone", RP_ID, Opening
        self.roots = {BILLING: self.home / "billing", WEBSITE: self.home / "website"}
        self.desk = Talks(self.home, {self.roots[BILLING]: self.works,
                                      self.roots[WEBSITE]: Works("sonnet", "low")},
                          self.roots, self.clock)
        self.signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()),
                                   self.clock)
        self.runs = signed_runs(self.signing, self._start, self.clock, self.audit.append,
                                variable=RUN_ENV, named="conversation")
        self.runs._sleep = lambda seconds: setattr(self.clock, "now", self.clock.now + seconds)
        self.lent = newtalk.Lent(
            desk=self.desk, runs=self.runs, signers=lambda: signers_of(load_user_config()),
            sign=signs(self.signing), command=("python", "-m", "invariant"),
            root_of=lambda key: self.roots.get(key), fresh=self._anew, most=MAX_PROMPT,
            clock=self.clock)
        self.reads()
        self.router = Router([RouteGroup(
            "sessions", newtalk.OpeningTalks(lambda: self.kept, self.lent).endpoints())])

    # -- the machine -------------------------------------------------------------------------

    def _anew(self) -> None:
        self.read_anew += 1
        self.reads()

    def reads(self) -> None:
        """Read the made-up machine."""
        torn = {"error": "the line is torn", "error_from": "queue"} if self.torn else {}
        self.kept = Machine(
            state(self.line, self.current, **self.more, **torn),
            {**state([]), "key": WEBSITE, "name": "Website", "root": "/work/website"},
            rows={BILLING: list(self.rows)},
            unread={BILLING: "it is torn"} if self.unread else None).read()

    def _start(self, argv, env):
        self.commands.append(self.held(self, argv, env, self.clock))
        return self.commands[-1]

    # -- as the app asks -----------------------------------------------------------------------

    def ask(self, method, path, request=None, device=None, **query):
        endpoint, parts = self.router.find(method, path)
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id=device or self.device, name="Ada’s iPhone"), query=query,
            parts=parts,
            request=request, clock=self.clock, rp_id=self.served))
        if isinstance(answer, Data):
            told = json.loads(json.dumps(to_json(answer.value)))
            check(told, schema_of(endpoint.route.answer))
            assert to_json(read(endpoint.route.answer, told)) == told
            return answer.value
        assert isinstance(answer, Refused) and answer.sentence.endswith(".")
        return answer

    def show(self, project=BILLING):
        return self.ask("GET", "/conversation/new", project=project)

    def plan(self, name=NAME, words=None, model=None, project=BILLING, device=None):
        return self.ask("POST", "/conversation/new/plan",
                        contract.Opening(project, name, words, model), device=device)

    def open(self, turn, **more):
        return self.ask("POST", "/conversation/new/open", RunTurn(turn), **more)

    def opened(self, turn, **more):
        return self.ask("GET", "/conversation/new/opened", turn=turn, **more)

    def begins(self, turn):
        """The yes, and a look at it, as the app does."""
        self.open(turn)
        return self.opened(turn)

    def back(self, turn, **more):
        return self.ask("POST", "/conversation/new/decline", RunTurn(turn), **more)

    def sign(self, ask, **more):
        given = self.key.get(unb64url(ask.challenge))
        return self.ask("POST", "/conversation/new/sign",
                        RunSignature(ask.request, **{**given, **more}))

    def put(self, *wanted, **more):
        """Plan it, open it, with the passkey where it asks, and look."""
        turn = self.plan(*wanted, **more).turn
        begun = self.open(turn)
        if isinstance(begun, Refused):
            return begun
        now = self.opened(turn)
        if now.change.ask is not None:
            self.sign(now.change.ask)
            now = self.opened(turn)
        return now

    def left(self) -> list[str]:
        """The private files that are there now."""
        return sorted(one.name for one in (self.home / "web" / "handed").glob("*"))


def by_hand(session="s9", **more) -> dict:
    """A task somebody began in a conversation of their own, which the line does not follow."""
    return row(session, **more)


def going(*sessions: str) -> dict:
    """Tasks of the line that are under way, for a :class:`Page`."""
    return {"line": tuple(entry(f"Q{n}", state="started", session=one)
                          for n, one in enumerate(sessions, 1)),
            "current": tuple(start(f"Q{n}", one, id=f"C{n}") for n, one in enumerate(sessions, 1)),
            "rows": tuple(row(one) for one in sessions)}

"""A task put on a line from the app, over a made-up machine (ADR-045 I26C).

What the feature's tests share with what records its answers for the app's own tests
(``adding_recorded``). The turns, the runs, the page's signing desk and the passkey are the
real ones; the machine's reads are recorded small, as those of the lines' tests, and two
things are stood in for. :class:`Projects` is what each project's tasks can be, the port
``TaskDesk``, held to the same cases as the real filling by ``test_adding_wiring``.
:class:`Added` is the command: it asks for the passkey as ``queue add`` does, reads the words
from the file it is given, and puts an entry on the made-up line.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar

from settings_page import Clock, StoodInFor
from test_oracle_reads import BILLING, Machine, entry, offer, state
from webauthn_fake import RP_ID

from invariant.cli.run_wiring import HandedFiles, signed_runs, signs
from invariant.cli.setting_wiring import RUN_ENV
from invariant.core.errors import StateError
from invariant.core.home import load_user_config, signers_of
from invariant.core.plainwords import plain, sentence, short
from invariant.core.signing import unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import lineroutes
from invariant.oracle.contract import adding as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import read, schema_of, to_json
from invariant.oracle.contract.shared import RunSignature, RunTurn
from invariant.oracle.reads import stop_key
from invariant.oracle.routes import Data, Refused, Router
from invariant.oracle.signing import SigningPage

WEBSITE = "/work/website/.git"
WORDS = "Send the invoice again. Ada never got it.\n\nThe address is in the notes."
TITLE = "Send the invoice again"


@dataclass(frozen=True)
class Works:
    """How a project's own tasks work: its route, model and effort, and whether its line
    starts anything by itself."""

    route: str = "tdd"
    model: str = "opus"
    effort: str = "high"
    starts: bool = True


class Projects:
    """The port ``TaskDesk`` over projects that do not exist. ``works`` are by their folder, an
    exception for one that cannot be read."""

    ROUTES = (("tdd", "A new feature"), ("spec-first", "A design first"), ("bugfix", "A fix"),
              ("docs-project", "A project of documents only"),
              ("docs", "A change to the documents"), ("chore", "A small chore"),
              ("none", "No steps at all"))
    MODELS = (("sonnet", "Sonnet"), ("opus", "Opus"), ("fable", "Fable"))
    EFFORTS = (("low", "Low"), ("medium", "Medium"), ("high", "High"), ("xhigh", "Extra high"),
               ("max", "Highest"))
    WARNS: ClassVar = {"none": "Nothing checks the work before it lands."}
    #: Each route has fewer checkpoints than the ones before it, and these besides.
    BESIDES: ClassVar = {"bugfix": ("spec-first",), "chore": ("docs-project", "docs")}

    def __init__(self, home: Path, works: dict[Path, Works | Exception]) -> None:
        self.works, self.files = works, HandedFiles(home, "task")
        #: The words that are private, the ones that are on a line, and the models that are
        #: always signed for.
        self.secret: tuple[str, ...] = ()
        self.lines: dict[Path, list[str]] = {}
        #: What the open tasks of a line are called, and how a project's own ids begin.
        self.names: dict[Path, list[str]] = {}
        self.ids: dict[Path, str] = {}
        self.always: tuple[str, ...] = ("fable",)

    def _own(self, root: Path) -> Works:
        found = self.works[root]
        if isinstance(found, Exception):
            raise found
        return found

    def _of(self, of: str, root: Path):
        return {"route": self.ROUTES, "model": self.MODELS, "effort": self.EFFORTS}[of], getattr(
            self._own(root), of)

    def choices(self, root, of):
        return list(self._choices(root, of))

    def _choices(self, root, of):
        ladder, own = self._of(of, root)
        order = [value for value, _ in ladder]
        for value, says in [(None, dict(ladder)[own]), *ladder]:
            if value == own:
                continue
            fewer = of == "route" and self._fewer(root, value)
            above = order.index(value or own) > order.index(own)
            bigger = of != "route" and above
            size = ("same" if value is None else
                    "bigger" if bigger or of == "route" and not fewer else "smaller")
            yield SimpleNamespace(
                value=value, says=says, size=size,
                locked=fewer or bigger or (of == "model" and value in self.always),
                warning=self.WARNS.get(value) if fewer else None)

    def _fewer(self, root, route):
        own, order = self._own(root).route, [value for value, _ in self.ROUTES]
        return route is not None and (
            order.index(route) > order.index(own) or route in self.BESIDES.get(own, ()))

    def weigh(self, root, route, model, effort):
        own = self._own(root)
        fewer = self._fewer(root, route)
        return SimpleNamespace(
            was=self._words(own, None, None, None), becomes=self._words(own, route, model, effort),
            fewer=fewer, always=model in self.always, warning=self.WARNS.get(route) if fewer else None,
            bigger=any([v for v, _ in ladder].index(picked or has) > [v for v, _ in ladder].index(has)
                       for ladder, has, picked in ((self.MODELS, own.model, model),
                                                   (self.EFFORTS, own.effort, effort))))

    def _words(self, own, route, model, effort):
        return (f"{dict(self.ROUTES)[route or own.route]}, {dict(self.MODELS)[model or own.model]}, "
                f"{dict(self.EFFORTS)[effort or own.effort].lower()} effort")

    def starts(self, root):
        return self._own(root).starts

    def private(self, root, words):
        self._own(root)
        return tuple(one for one in self.secret if one in words)

    def there(self, root, words):
        self._own(root)
        return words.strip() in self.lines.get(root, ())

    def called(self, root, words):
        self._own(root)
        said = sentence(words)
        an_id = re.fullmatch(rf"Q\d+|{re.escape(self.ids.get(root, ''))}(BUG|IDEA)_\S+", said)
        first = said if re.search(r"\w", said) and plain(said) and not an_id else (
            "A task of your own")
        taken = ("Sort your notes", *self.names.get(root, ()))
        return next(name for name in (short(first), *(
            f"{short(first, 79 - len(str(n)))} {n}" for n in range(2, 99))) if name not in taken)

    def hold(self, words):
        return self.files.hold(words)


class Added(StoodInFor):
    """``queue add``, as the run of the page begins it, over a :class:`Page`. It answers as the
    real one does: what it refuses is on the error output, and there is no answer then."""

    signed_with = "--by"

    @staticmethod
    def told(argv):
        parser = argparse.ArgumentParser()
        parser.add_argument("--json", action="store_true")
        parser.add_argument("verb", nargs=2)
        for flag in ("--next", "--sign"):
            parser.add_argument(flag, action="store_true")
        for name in ("--brief-file", "--after", "--methodology", "--model", "--effort", "--by",
                     "--project"):
            parser.add_argument(name)
        return parser.parse_args(argv)

    def asks(self):
        return self.told(self.argv[3:]).by

    def writes(self):
        told = self.told(self.argv[3:])
        words = Path(told.brief_file).read_text(encoding="utf-8")
        self.over.handed.append(words)
        if self.over.fails:
            return "", 2
        made = self.over.puts(Path(told.project), words, told)
        if made is None:
            return "", 2
        return {"written": True, "entry": made, "signed": self.request}, 0


class Slow(Added):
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
    works: Works | Exception = field(default_factory=Works)
    website: Works | Exception = field(default_factory=Works)
    unread: tuple[str, ...] = ()
    usage: dict = field(default_factory=dict)
    more: dict = field(default_factory=dict)
    #: How much is free on its machine; ``None`` where nobody asks.
    space: object = None
    #: How many of the two projects are there.
    count: int = 2

    def __post_init__(self) -> None:
        self.clock, self.audit, self.commands = Clock(), [], []
        self.handed: list[str] = []
        self.fails, self.read_anew, self.device, self.served = False, 0, "phone", RP_ID
        self.held = Added
        self.roots = dict([(BILLING, self.home / "billing"),
                           (WEBSITE, self.home / "website")][:self.count])
        self.entries = [dict(one) for one in self.line]
        self.desk = Projects(self.home, {
            self.home / "billing": self.works, self.home / "website": self.website})
        self.signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()),
                                   self.clock)
        self.runs = signed_runs(self.signing, self._start, self.clock, self.audit.append,
                                variable=RUN_ENV, named="task-added")
        self.runs._sleep = lambda seconds: setattr(self.clock, "now", self.clock.now + seconds)
        self.lent = lineroutes.Lent(
            desk=self.desk, runs=self.runs, signers=lambda: signers_of(load_user_config()),
            sign=signs(self.signing), command=("python", "-m", "invariant"),
            root_of=self.roots.get, fresh=self._anew)
        self.reads()
        self.router = Router([lineroutes.group(lambda: self.kept, tuple, self.lent)])

    # -- the machine -------------------------------------------------------------------------

    def _anew(self) -> None:
        self.read_anew += 1
        self.reads()

    def reads(self, **more) -> None:
        """Read the made-up machine."""
        self.more = {**self.more, **more}
        self.desk.names[self.home / "billing"] = [
            one["ref"] for one in self.entries if one["state"] in ("queued", "started")]
        offers = [offer("remove", one["id"]) for one in self.entries if one["state"] == "queued"]
        states = [state(self.entries, self.current, offered=offers, **self.more),
                  {**state([]), "key": WEBSITE, "name": "Website", "root": "/work/website"}]
        states = states[:self.count]
        self.kept = Machine(*states, usage=self.usage, space=self.space, unread={
            key: "it is torn" for key in self.unread}).read()

    def puts(self, root, words, told) -> dict | None:
        """What the command does to the line, ``None`` where it refuses."""
        ids = [one["id"] for one in self.entries]
        behind = next((one for one in self.entries if one["id"] == told.after), None)
        if told.after is not None and (behind is None or behind["state"] not in (
                "queued", "started")):
            return None
        first = next((at for at, one in enumerate(self.entries) if one["state"] == "queued"),
                     len(self.entries))
        at = ids.index(told.after) + 1 if behind else first if told.next else len(self.entries)
        made = entry(f"Q{max((int(one[1:]) for one in ids), default=0) + 1}",
                     ref=self.desk.called(root, words),
                     brief=words.strip(), words=True, model=told.model, effort=told.effort,
                     methodology=told.methodology,
                     unmet=[(told.after, "pending")] if told.after else [])
        self.entries.insert(at, made)
        self.desk.lines.setdefault(root, []).append(words.strip())
        return made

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
        return self.ask("GET", "/adding", **({"project": project} if project else {}))

    def wants(self, words=WORDS, place="end", after=None, project=BILLING, **picked):
        whole = {"route": None, "model": None, "effort": None, **picked}
        return contract.NewTask(project, words, place, after and stop_key(project, after), **whole)

    def plan(self, words=WORDS, device=None, **wanted) -> contract.AddingPlan | Refused:
        return self.ask("POST", "/adding/plan", self.wants(words, **wanted), device=device)

    def apply(self, turn, **more):
        return self.ask("POST", "/adding/apply", RunTurn(turn), **more)

    def added(self, turn, **more):
        return self.ask("GET", "/adding/added", turn=turn, **more)

    def begins(self, turn):
        """The yes, and a look at it, as the app does."""
        self.apply(turn)
        return self.added(turn)

    def back(self, turn, **more):
        return self.ask("POST", "/adding/decline", RunTurn(turn), **more)

    def sign(self, ask, **more):
        given = self.key.get(unb64url(ask.challenge))
        return self.ask("POST", "/adding/sign",
                        RunSignature(ask.request, **{**given, **more}))

    def put(self, words=WORDS, **wanted):
        """Plan it, put it on the line, with the passkey where it asks, and look."""
        turn = self.plan(words, **wanted).turn
        begun = self.apply(turn)
        if isinstance(begun, Refused):
            return begun
        now = self.added(turn)
        if now.change.ask is not None:
            self.sign(now.change.ask)
            now = self.added(turn)
        return now

    def left(self) -> list[str]:
        """The private files that are there now."""
        return sorted(one.name for one in (self.home / "web" / "handed").glob("*"))


#: A line with one task under way and two to come.
LINE = (entry("Q1", ref="BUG_1", state="started", session="s1"), entry("Q2", ref="IDEA_2"),
        entry("Q3", ref="IDEA_3"))
UNREAD = StateError("invariant.yaml is torn")

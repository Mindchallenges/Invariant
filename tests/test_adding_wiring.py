"""ADR-045 I26C: what adding a task asks of a project (``cli/adding_wiring``), over real
projects; the stand-in of the page's own tests is held to the same cases. Then a task really
put on a line: by the real command, from the plan to its stop."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from adding_page import TITLE, WORDS, Projects, Works
from settings_page import Clock, Held, a_signer
from test_oracle_scan import make_project
from webauthn_fake import RP_ID

from invariant.cli import adding_wiring, setting_wiring
from invariant.cli import main as cli
from invariant.core.errors import InvariantError
from invariant.core.home import load_user_config, signers_of
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.queue import queue_path, read_queue
from invariant.core.signing import unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import adding, lineroutes
from invariant.oracle.contract.adding import NewTask
from invariant.oracle.contract.shared import RunSignature, RunTurn
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.reads import Reader
from invariant.oracle.routes import Data, Router
from invariant.oracle.signing import SigningPage

#: Not a person's: the domain is one nobody can have.
PRIVATE = "somebody@example.com"
#: What a long first sentence is cut to.
LONG = "word " * 15 + "word…"
OTHER = Works("chore", "sonnet", "low", starts=False)


def has(root: Path, **settings) -> None:
    """``host__window_model="sonnet"``."""
    path = root / MANIFEST_RELPATH
    raw = yaml.safe_load(path.read_text())
    for name, value in settings.items():
        at = raw
        *way, last = name.split("__")
        for step in way:
            at = at.setdefault(step, {})
        at[last] = value
    path.write_text(yaml.safe_dump(raw))


def waits(root: Path, *entries) -> None:
    path = queue_path(Manifest.locate(root))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"version": 1, "next": 9, "entries": [
        {"added_by": "user", "ref": f"work {n}", "id": f"Q{n}", **one}
        for n, one in enumerate(entries, 1)]}))


class Real:
    def __init__(self, tmp_path):
        self.desk = adding_wiring.ProjectTasks(tmp_path / "oracle", cli._queue_at)
        self.usual = make_project(tmp_path, "Billing").root
        self.other = make_project(tmp_path, "Website").root
        has(self.other, methodology__pipeline=OTHER.route, host__window_model=OTHER.model,
            host__window_effort=OTHER.effort, oracle__chain__queue="propose")
        self.torn = make_project(tmp_path, "Torn").root
        (self.torn / MANIFEST_RELPATH).write_text("version: [")
        waits(self.usual, {"state": "queued", "brief": WORDS, "ref": "Go on"},
              {"state": "started", "brief": "Go.", "ref": LONG}, {"state": "done", "brief": "Over.",
                                                                 "ref": "Over"})
        has(self.other, items__id_prefix="SHOP-")


class Made:
    def __init__(self, tmp_path):
        self.usual, self.other, self.torn = (tmp_path / name for name in "abc")
        self.desk = Projects(tmp_path / "oracle", {
            self.usual: Works(), self.other: OTHER, self.torn: InvariantError("torn")})
        self.desk.secret = (PRIVATE,)
        self.desk.lines = {self.usual: [WORDS, "Go."]}
        self.desk.names, self.desk.ids = {self.usual: ["Go on", LONG]}, {self.other: "SHOP-"}


@pytest.fixture(params=[Real, Made], ids=["the projects", "the stand-in"])
def there(request, tmp_path):
    return request.param(tmp_path)


class TestTheTwoFillingsOfItsPort:
    """The real one, and the one the page's own tests stand on."""

    def rows(self, found):
        return [(one.value, one.says, one.size, one.locked, one.warning) for one in found]

    def test_the_routes(self, there):
        assert self.rows(there.desk.choices(there.usual, "route")) == [
            (None, "A new feature", "same", False, None),
            ("spec-first", "A design first", "smaller", True, None),
            ("bugfix", "A fix", "smaller", True, None),
            ("docs-project", "A project of documents only", "smaller", True, None),
            ("docs", "A change to the documents", "smaller", True, None),
            ("chore", "A small chore", "smaller", True, None),
            ("none", "No steps at all", "smaller", True,
             "Nothing checks the work before it lands.")]
        assert self.rows(there.desk.choices(there.other, "route")) == [
            (None, "A small chore", "same", False, None),
            ("tdd", "A new feature", "bigger", False, None),
            ("spec-first", "A design first", "bigger", False, None),
            ("bugfix", "A fix", "bigger", False, None),
            ("docs-project", "A project of documents only", "smaller", True, None),
            ("docs", "A change to the documents", "smaller", True, None),
            ("none", "No steps at all", "smaller", True,
             "Nothing checks the work before it lands.")]

    def test_the_models(self, there):
        assert self.rows(there.desk.choices(there.usual, "model")) == [
            (None, "Opus", "same", False, None), ("sonnet", "Sonnet", "smaller", False, None),
            ("fable", "Fable", "bigger", True, None)]
        assert self.rows(there.desk.choices(there.other, "model")) == [
            (None, "Sonnet", "same", False, None), ("opus", "Opus", "bigger", True, None),
            ("fable", "Fable", "bigger", True, None)]

    def test_the_efforts(self, there):
        assert [row[:4] for row in self.rows(there.desk.choices(there.usual, "effort"))] == [
            (None, "High", "same", False), ("low", "Low", "smaller", False),
            ("medium", "Medium", "smaller", False), ("xhigh", "Extra high", "bigger", True),
            ("max", "Highest", "bigger", True)]

    @pytest.mark.parametrize(("picked", "becomes", "asks"), [
        ((None, None, None), "A new feature, Opus, high effort", (False, False, False)),
        (("chore", "sonnet", None), "A small chore, Sonnet, high effort", (True, False, False)),
        ((None, "fable", "low"), "A new feature, Fable, low effort", (False, True, True)),
        (("none", None, "xhigh"), "No steps at all, Opus, extra high effort", (True, True, False))])
    def test_what_all_three_would_need(self, there, picked, becomes, asks):
        found = there.desk.weigh(there.usual, *picked)
        assert (found.was, found.becomes) == ("A new feature, Opus, high effort", becomes)
        assert (found.fewer, found.bigger, found.always) == asks
        assert (found.warning is not None) == (picked[0] == "none")

    def test_it_is_measured_by_the_projects_own(self, there):
        found = there.desk.weigh(there.other, "tdd", "opus", None)
        assert (found.was, found.fewer, found.bigger) == (
            "A small chore, Sonnet, low effort", False, True)

    def test_whether_its_line_starts_anything(self, there):
        assert there.desk.starts(there.usual) and not there.desk.starts(there.other)

    def test_what_is_private(self, there):
        assert there.desk.private(there.usual, f"Write to {PRIVATE} today.") == (PRIVATE,)
        assert there.desk.private(there.usual, WORDS) == ()

    def test_the_very_same_words(self, there):
        said = there.desk.there
        assert said(there.usual, f" {WORDS}\n") and said(there.usual, "Go.")
        assert not said(there.usual, "Over.") and not said(there.usual, WORDS + "x")
        assert not said(there.other, WORDS)

    @pytest.mark.parametrize(("words", "name"), [
        (WORDS, TITLE), ("Go on. Now.", "Go on 2"), ("Over.", "Over"),
        ("word " * 40, "word " * 14 + "word… 2"), ("Send it!\nNow.", "Send it!"),
        ("Send   it\ttwice. Ok", "Send it twice"), ("Sort your notes.", "Sort your notes 2"),
        *[(words, "A task of your own") for words in (
            "Look at src/app/store.py. Then stop.", "Mend BUG_12.", "Q7", "BUG_a", "?!",
            "Run invariant item show BUG_12.")]])
    def test_what_it_would_be_called(self, there, words, name):
        assert there.desk.called(there.usual, words) == name

    def test_a_project_whose_ids_begin_in_its_own_way(self, there):
        assert there.desk.called(there.other, "SHOP-BUG_a") == "A task of your own"
        assert there.desk.called(there.other, "BUG_a") == "BUG_a"

    def test_the_private_file(self, there, tmp_path):
        held = there.desk.hold(WORDS)
        assert held.path.parent == tmp_path / "oracle" / "web" / "handed"
        assert held.path.name.startswith("task-") and not held.path.exists()
        held.before()
        assert held.path.read_text(encoding="utf-8") == WORDS
        held.after()
        assert not held.path.exists()

    def test_a_project_that_cannot_be_read(self, there):
        for asked in (lambda: there.desk.choices(there.torn, "route"),
                      lambda: there.desk.weigh(there.torn, None, None, None),
                      lambda: there.desk.starts(there.torn),
                      lambda: there.desk.private(there.torn, WORDS),
                      lambda: there.desk.there(there.torn, WORDS),
                      lambda: there.desk.called(there.torn, WORDS)):
            with pytest.raises(InvariantError):
                list(asked() or ())


def test_a_line_that_cannot_be_read_says_so(tmp_path):
    root = make_project(tmp_path, "Billing").root
    waits(root)
    queue_path(Manifest.locate(root)).write_text("{")
    with pytest.raises(InvariantError):
        adding_wiring.ProjectTasks(tmp_path / "oracle", cli._queue_at).there(root, WORDS)


# -- over the real command ---------------------------------------------------------------------


class Really(Held):
    """``queue add`` itself, with what it says of an error kept for the test."""

    signed_with = "--sign"
    errors = ""

    def _go(self):
        out = io.StringIO()
        with contextlib.redirect_stderr(out):
            try:
                super()._go()
            finally:
                self.errors = out.getvalue()


class Mac:
    """Two registered projects, the page's desk and the real command, in this process."""

    def __init__(self, tmp_path, patched) -> None:
        self.key, self.clock, self.audit, self.commands = a_signer(), Clock(), [], []
        self.manifest = make_project(tmp_path, "Billing")
        self.name = str(self.manifest.state_root)
        patched.setattr(setting_wiring, "_start", self._start)
        index = ProjectIndex(oracle_home())
        self.reader = self._reader(index)
        signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()), self.clock)
        self.lent = lineroutes.Lent(**adding_wiring.lent(
            oracle_home(), signing=signing, audit=self.audit.append, clock=self.clock,
            fresh=self.reader.drop, queue_of=cli._queue_at, root_of=lambda key: (
                self.manifest.root if key == self.name else None)))
        self.router = Router([lineroutes.group(self.reader.read, tuple, self.lent)])

    def _reader(self, index):
        def document():
            return {"now": self.clock(), "oracle": {}, "projects": [
                {"project": {"key": one.key, "name": one.name, "root": str(one.root)}, "rows": [],
                 "unread": None} for one in index.list()]}

        return Reader(document, cli._oracle_chain_reader(index).read, ended=lambda key: {},
                      clock=self.clock)

    def _start(self, argv, env):
        self.commands.append(Really(argv, env, self.clock))
        return self.commands[-1]

    def ask(self, method, path, request=None, **query):
        endpoint, _ = self.router.find(method, path)
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id="phone", name="Ada’s iPhone"), query=query, request=request, rp_id=RP_ID))
        return answer.value if isinstance(answer, Data) else answer

    def put(self, words=WORDS, place="end", after=None, **picked):
        whole = {"route": None, "model": None, "effort": None, **picked}
        plan = self.ask("POST", "/adding/plan", NewTask(
            self.name, words, place, after and f"{self.name}|stop:{after}", **whole))
        assert plan.refused is None, plan.refused
        self.ask("POST", "/adding/apply", RunTurn(plan.turn))
        now = self.ask("GET", "/adding/added", turn=plan.turn)
        if now.change.ask is not None:
            given = self.key.get(unb64url(now.change.ask.challenge))
            self.ask("POST", "/adding/sign", RunSignature(now.change.ask.request, **given))
            now = self.ask("GET", "/adding/added", turn=plan.turn)
        assert now.change.state == "done", (now, self.commands[-1].errors)
        assert self.lent.command == self.commands[-1].argv[:3]
        return plan, now

    @property
    def line(self):
        return read_queue(queue_path(self.manifest)).entries


@pytest.fixture
def mac(tmp_path, monkeypatch):
    return Mac(tmp_path, monkeypatch)


class TestOverTheRealCommand:
    def test_the_words_go_on_the_line_as_they_are(self, mac):
        plan, done = mac.put()
        (entry,) = mac.line
        assert (entry.brief, entry.words, entry.ref) == (WORDS, True, plan.title)
        assert plan.title == TITLE
        assert done.change.says == f"“{TITLE}” is the only task on the line."
        assert (done.stop, done.off.words) == (f"{mac.name}|stop:{entry.id}", "Take it off again")

    def test_each_place(self, mac):
        mac.put("The first.")
        mac.put("The second.")
        _, last = mac.put("The last. Really.")
        assert last.change.says == "“The last” stands at the end, after 2 others."
        _, first = mac.put("The very first.", place="next")
        assert first.change.says == "“The very first” comes next."
        _, behind = mac.put("In between.", place="after", after="Q1")
        assert behind.change.says == (
            "“In between” stands behind “The first” and waits until that has landed.")
        assert [one.id for one in mac.line] == ["Q4", "Q1", "Q5", "Q2", "Q3"]
        assert tuple(mac.line[2].waits_on) == ("Q1",)

    def test_its_name_is_the_one_that_was_shown(self, mac):
        for words in (WORDS, WORDS + " Today.", "Mend src/app/store.py.", "word " * 40,
                      "word " * 41, "Sort your notes."):
            plan, _ = mac.put(words)
            assert mac.line[-1].ref == plan.title

    def test_one_signature_for_route_model_and_effort(self, mac):
        plan, done = mac.put(route="none", model="fable", effort="max")
        (entry,) = mac.line
        assert (entry.methodology, entry.model, entry.effort) == ("none", "fable", "max")
        assert entry.signed and len(mac.commands) == 1
        assert plan.warning == "Nothing checks the work before it lands."
        assert done.stop.endswith("|stop:Q1")

    def test_no_word_of_it_is_in_the_audit_or_left_on_the_mac(self, mac):
        mac.put(route="none")
        assert [one["event"] for one in mac.audit] == ["task-added-begun", "task-added-over"]
        assert "invoice" not in repr(mac.audit)
        assert list((oracle_home() / "web" / "handed").iterdir()) == []


def test_what_is_lent_is_what_the_feature_takes(tmp_path):
    signing = SimpleNamespace(desk=None, looked_at=lambda run: False)
    lent = adding.Lent(**adding_wiring.lent(
        tmp_path, signing=signing, audit=print, clock=Clock(), fresh=lambda: None, queue_of=None,
        root_of=lambda key: None))
    assert lent.command[1:] == ("-m", "invariant") and list(lent.signers()) == []


def test_what_a_start_before_left_is_gone(tmp_path):
    left = tmp_path / "web" / "handed" / "task-0123.txt"
    left.parent.mkdir(parents=True)
    left.write_text(WORDS, encoding="utf-8")
    adding_wiring.ProjectTasks(tmp_path, cli._queue_at)
    assert not left.exists()

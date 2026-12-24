# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""What a sign-off says is asked is what the plan it signs is about.

Each command that is signed is run for real, or its use case is, and its request is
read as the app reads it: the title, the card, the table and the line for the Mac are
held against what was typed. The ways beside a request are of the case that stops the
work, which need not be the plan's target: a pattern, another file, the whole layer map
(DEC_ADR_045_I13B, DEC_ADR_044_I4).
"""

from __future__ import annotations

import dataclasses
import json
import re
import shlex
from types import SimpleNamespace

import pytest
from adr_044_shop import CASES
from settings_projects import git, make
from test_adr_044_blocked import (  # noqa: F401 - the fixtures
    broken,
    built,
    offers,
    shop,
)
from test_adr_044_signature_routes import RULE, User
from test_idea_087_signed_model_entries import (  # noqa: F401
    FakeModels,
    _domain,
    _record,
    project,
)
from test_oracle_reads import NOW as READ_AT
from test_oracle_reads import billing, entry, row
from webauthn_fake import RP_ID

from invariant.cli import main as cli
from invariant.cli import signoff_wiring
from invariant.cli.commands.oracle import parallel
from invariant.cli.commands.queue import join
from invariant.core import home
from invariant.core.guidelines import matches
from invariant.core.identity import repo_identity
from invariant.core.routes import one_file
from invariant.core.signing import Confirmation
from invariant.core.signingstore import signing_home
from invariant.oracle import panel, signoffs
from invariant.oracle.contract import signing as contract
from invariant.oracle.devices import DeviceStore
from invariant.oracle.signing import SigningPage

INNER = "layers.inner-depends-inward"
WHY = ("--to", "owner", "--reason", "it is late")
ALL_LAYERS = "all the rules about which layer may use which"


class Screen:
    """The app's screen and card, and today's card, for one request."""

    def __init__(self, request, tmp_path, machine=None, registered=tuple) -> None:
        now = float(request.when)
        page = SigningPage(signing_home(), lambda: home.signers_of(home.load_user_config()),
                           lambda: now)
        store = DeviceStore(tmp_path / "devices")
        machine = machine or billing()
        feature = signoff_wiring.signoff_page(
            signoffs, signing=page, devices=store, audit=lambda _line: None, clock=lambda: now,
            reads=machine.read, registered=registered).contribution()
        look = next(e for e in feature.routes.endpoints if e.route is contract.GET_REQUEST)
        self.request = request
        self.found = look.answer(SimpleNamespace(
            device=SimpleNamespace(id="d", name="d"), query={"id": request.id}, request=None,
            clock=lambda: now, rp_id=RP_ID)).value
        self.card = next(card.says for card in feature.cards(machine.read())
                         if card.action.opens.query == {"id": request.id})
        _view, cards = panel.signing_view(page.view(None), now)
        self.todays = next(card["title"] for _when, card in cards
                           if card["request"] == request.id)

    @property
    def table(self) -> dict[str, str]:
        return {one.name: one.value for one in self.found.signs}

    @property
    def others(self) -> set[str]:
        return {way.id for way in self.found.others.open}


@pytest.fixture
def user(shop, monkeypatch) -> User:
    return User(monkeypatch)


@pytest.fixture
def asked(shop, user, tmp_path):
    """Runs a command that has to be signed, and reads the request it filed."""
    def run(*argv: str) -> Screen:
        code, text = shop.run(*argv)
        assert code == 1 and "waiting for a signature" in text, text
        return Screen(user.request, tmp_path)
    return run


def at_a_terminal(argv, session: str) -> list[str]:
    """What was typed, as the user types it who needs no passkey for it, and in the
    task it was asked in, wherever they type it."""
    return ["invariant", *("--by" if word == "--to" else word for word in argv), "--id", session]


def the_line(screen: Screen) -> list[str]:
    typed = shlex.split(re.sub(r"<[^>]*>", "OPEN", screen.found.signing.line))
    cli.build_parser().parse_args(typed[1:])            # its own reader takes it
    return typed


# -- the house rules ---------------------------------------------------------------------------


#: What is typed; the title, the end of the card and of today's card; the table's rows.
RULINGS = {
    "a file": (
        ("guidelines", "except", RULE, "app/m.py"),
        "Give one file a standing pass from “No printing”?",
        "a standing pass from “No printing”, for one file.",
        "Give this file a standing pass: “No printing”",
        {"Rule": "No printing", "Pass": "standing, for app/m.py"}),
    "a pattern": (
        ("guidelines", "except", RULE, "lib/**"),
        "Give every file that lib/** names a standing pass from “No printing”?",
        "a standing pass from “No printing”, for every file that lib/** names.",
        "Give every file a pattern names a standing pass: “No printing”",
        {"Rule": "No printing", "Pass": "standing, for every file that lib/** names"}),
    "a folder": (
        ("guidelines", "except", RULE, "app"),
        "Give everything under app a standing pass from “No printing”?",
        "a standing pass from “No printing”, for everything under app.",
        "Give everything under a path a standing pass: “No printing”",
        {"Rule": "No printing", "Pass": "standing, for app and everything beneath it"}),
    "another file": (
        ("guidelines", "except", RULE, "app/other.py"),
        "Give one file a standing pass from “No printing”?",
        "a standing pass from “No printing”, for one file.",
        "Give this file a standing pass: “No printing”",
        {"Pass": "standing, for app/other.py"}),
    "a line": (
        ("guidelines", "except", RULE, "app/m.py", "--fingerprint", "0a1b2c3d4e5f"),
        "Give one exact text in one file a standing pass from “No printing”?",
        "a standing pass from “No printing”, for one exact text in one file.",
        "Give one exact text in one file a standing pass: “No printing”",
        {"Rule": "No printing", "Pass": "standing, for one exact text in app/m.py"}),
    "a text in a pattern": (
        ("guidelines", "except", RULE, "lib/**", "--fingerprint", "0a1b2c3d4e5f"),
        "Give one exact text in every file that lib/** names a standing pass from “No printing”?",
        "a standing pass from “No printing”, for one exact text in every file that lib/** names.",
        "Give one exact text a standing pass in every file a pattern names: “No printing”",
        {"Pass": "standing, for one exact text in every file that lib/** names"}),
    "a text in a folder": (
        ("guidelines", "except", RULE, "app", "--fingerprint", "0a1b2c3d4e5f"),
        "Give one exact text in everything under app a standing pass from “No printing”?",
        "a standing pass from “No printing”, for one exact text in everything under app.",
        "Give one exact text a standing pass in everything under a path: “No printing”",
        {"Pass": "standing, for one exact text in app and everything beneath it"}),
    "only warns": (
        ("guidelines", "loosen", RULE, "--level", "warn"),
        "Make “No printing” only warn?", "making “No printing” only warn.",
        "Make the rule only warn: “No printing”",
        {"Rule": "No printing", "From now on": "it warns and stops nothing"}),
    "off": (
        ("guidelines", "loosen", RULE, "--level", "off"),
        "Switch “No printing” off?", "switching “No printing” off.",
        "Switch the rule off: “No printing”",
        {"Rule": "No printing", "From now on": "it is switched off"}),
    "removed": (
        ("guidelines", "retire", RULE),
        "Remove “No printing”?", "removing “No printing”.", "Remove the rule: “No printing”",
        {"Rule": "No printing", "From now on": "it is no house rule any more"}),
    "once": (
        ("override", RULE),
        "Give “No printing” a one-time pass?", "a one-time pass for “No printing”.",
        "Give it a one-time pass: “No printing”",
        {"Rule": "No printing", "Pass": "one-time, for this one landing"}),
    "the layer map only warns": (
        ("guidelines", "loosen", "layers", "--level", "warn"),
        f"Make {ALL_LAYERS} only warn?", f"making {ALL_LAYERS} only warn.",
        f"Make {ALL_LAYERS} only warn",
        {"Rules": "every one about which layer may use which",
         "From now on": "they warn and stop nothing"}),
    "the layer map off": (
        ("guidelines", "loosen", "layers", "--level", "off"),
        f"Switch {ALL_LAYERS} off?", f"switching {ALL_LAYERS} off.",
        f"Switch {ALL_LAYERS} off",
        {"Rules": "every one about which layer may use which",
         "From now on": "they are switched off"}),
    "a plug-in in every build": (
        ("guidelines", "plugins", "essential", "loose"),
        "Keep the plug-in “Loose” in every build?", "the plug-in “Loose” in every build.",
        "Keep the plug-in in every build: “Loose”",
        {"Plug-in": "Loose", "From now on": "every build has it"}),
    "what a plug-in uses": (
        ("guidelines", "plugins", "approve", "ext"),
        "Approve what the plug-in “External” uses?", "what the plug-in “External” uses.",
        "Approve what the plug-in needs: “External”",
        {"Plug-in": "External", "It may use": "network"}),
}


@pytest.mark.parametrize("name", RULINGS)
def test_a_ruling_is_asked_for_as_its_plan_is(asked, name):
    typed, title, card, todays, table = RULINGS[name]
    screen = asked(*typed, *WHY)
    assert screen.found.title == title
    assert screen.card.endswith(f"asks for your sign-off: {card}")
    assert screen.todays == todays
    assert table.items() <= screen.table.items() and screen.table["Signed by"] == "owner"
    session = screen.request.plan["payload"]["session"]
    assert session and the_line(screen) == at_a_terminal((*typed, *WHY), session)
    assert screen.found.recorded and [one.name for one in screen.found.more] == [
        "When it is right", "What is not checked", "How it is undone", "For", "Against"]


class TestBesideAnotherCase:
    """The same, with something stopping the work whose ways stand beside it."""

    @pytest.mark.parametrize("level", ["warn", "off"])
    def test_the_layer_map_is_not_the_one_rule_that_stops(self, shop, asked, level):
        broken(shop, "layer")
        screen = asked("guidelines", "loosen", "layers", "--level", level, *WHY)
        assert screen.request.choices["case"]["rule"] == INNER
        title = screen.request.choices["case"]["title"]
        said = json.dumps([screen.found.title, screen.found.does, screen.card, screen.todays,
                           screen.table], ensure_ascii=False)
        assert title not in said and INNER not in said and ALL_LAYERS in screen.found.title
        assert screen.found.does.startswith(
            "Every rule about which layer may use which still looks" if level == "warn" else
            "No rule about which layer may use which looks")
        assert screen.found.follows.says == (
            "It holds from now on. That ends when it is raised again.")
        assert the_line(screen)[1:4] == ["guidelines", "loosen", "layers"]
        assert ("warn" in screen.others) == (level == "off")

    @pytest.mark.parametrize("path, own", [
        ("app/**", False), ("app/other.py", False), ("app/m.py", True)])
    def test_a_pass_for_what_the_case_does_not_offer_can_be_narrowed(
        self, shop, asked, path, own
    ):
        """The way of the case names its own file: asked for only where that is
        the path, and offered beside every other."""
        broken(shop, "regex")
        screen = asked("guidelines", "except", RULE, path, *WHY)
        assert (screen.request.choices["way"] == "file") == own
        assert ("file" in screen.others) == (not own)
        assert the_line(screen)[4] == path and "app/m.py" not in (
            screen.found.signing.line if not own else "")
        assert screen.found.follows.says.startswith("It stays until somebody takes it out.")

    def test_one_line_of_the_case_is_its_way_and_another_is_not(self, shop, asked):
        typed = shlex.split(offers(broken(shop, "regex"))["line"]["command"])
        stamp = typed[typed.index("--fingerprint") + 1]
        for given, own in ((stamp, True), ("0a1b2c3d4e5f", False)):
            screen = asked("guidelines", "except", RULE, "app/m.py", "--fingerprint", given, *WHY)
            assert (screen.request.choices["way"] == "line") == own
            assert given in screen.found.signing.line

    def test_where_the_two_disagree_the_plan_wins(self, shop, asked, tmp_path):
        """However it came about: a request whose ways are of another rule, and
        which says it takes another of them."""
        broken(shop, "layer")
        screen = asked("guidelines", "loosen", "layers", "--level", "warn", *WHY)
        theirs = {**screen.request.choices, "way": "once"}
        shop.change(CASES["regex"].write, None)
        plan = Confirmation(
            "guidelines except", "Billing", (), ("a line",), "Record it?",
            {"entry": "", "about": {"rule": RULE, "title": "No printing", "path": "lib/**"}})
        request = signing_home().file(
            plan, who="owner", keys=list(screen.request.keys), rp_id=RP_ID,
            now=screen.request.when, choices=theirs)
        found = Screen(request, tmp_path)
        assert found.found.title == RULINGS["a pattern"][1]
        assert found.table["Pass"] == RULINGS["a pattern"][4]["Pass"]
        assert found.todays == RULINGS["a pattern"][3]
        assert "lib/**" in found.found.signing.line and "override" not in found.found.signing.line
        # Nor what follows: that of another rule says nothing of this one.
        assert found.found.follows is None

    def test_a_plan_that_does_not_say_what_it_is_about_shows_its_lines(self, shop, asked, tmp_path):
        """One filed before plans said it, still open for a day."""
        broken(shop, "regex")
        request = asked("guidelines", "except", RULE, "app/m.py", *WHY).request
        older = {**request.plan, "payload": {
            key: value for key, value in request.plan["payload"].items() if key != "about"}}
        path = signing_home().root / "requests" / f"{request.id}.json"
        path.write_text(json.dumps({**request.to_dict(), "plan": older}))
        found = Screen(signing_home().request(request.id), tmp_path)
        assert found.table == {} and found.found.title == "Allow what an agent asks for?"
        assert found.found.lines == tuple(request.plan["shown"])
        assert "No printing" not in found.card


# -- as wide as what is signed -------------------------------------------------------------------


#: Every form a path can have, over the shop's own files and four more.
TREE = {"app/[id].py": "x = 1\n", "app/i.py": "x = 1\n", "app/[raw]/a.py": "x = 1\n",
        "app/deep/er.py": "x = 1\n"}
PATHS = ("app/m.py", "app", "app/", "./app/m.py", "app/deep", "app/**", "app/*.py", "app/?.py",
         "app/gone.py", "gone", "app/[[]id].py", "app/[id].py", "app/[[]raw]", "app/[raw]", "*.md",
         "app/m.py/", "app/[!m].py", "t.sh")
#: What may be said only of what is known to be one file; and never of a mark, which is a text.
ONE_FILE = re.compile(r"\b(?:one|this|the|that|a) (?:whole )?file\b", re.IGNORECASE)
ONE_LINE = re.compile(r"\b(?:one|this|the) line\b", re.IGNORECASE)


@pytest.mark.parametrize("mark", [None, "0a1b2c3d4e5f"], ids=["whole", "a text"])
@pytest.mark.parametrize("path", PATHS)
def test_no_word_is_narrower_than_the_pass(shop, asked, path, mark):
    """The engine's own matcher says which files the pass covers, in this tree and in
    one that has grown beneath the path: more than one, or none there yet, and no text
    speaks of one file."""
    shop.change(TREE)
    screen = asked("guidelines", "except", RULE, path,
                   *(("--fingerprint", mark) if mark else ()), *WHY)
    about = screen.request.plan["payload"]["about"]
    files = [one.relative_to(shop.root).as_posix() for one in shop.root.rglob("*")
             if one.is_file() and ".git/" not in one.as_posix()]
    covered = [rel for rel in files if matches(rel, about["path"])]
    found = screen.found
    said = [found.title, found.does, found.said and found.said.title, screen.card, screen.todays,
            *screen.table.values(), *(one.value for one in found.more)]
    narrow = about["covers"] == "file"
    for text in filter(None, said):
        assert narrow or not ONE_FILE.search(text), (covered, text)
        assert not (mark and ONE_LINE.search(text)), text
    # One is said of one that is there, and it is not made wider than it is.
    named = one_file(about["path"])
    assert narrow == (named is not None and (shop.root / named).is_file())
    if narrow:
        assert covered == [named]
        assert "one file" in found.title and named in screen.table["Pass"]
    else:
        assert about["path"] in found.title and about["path"] in screen.table["Pass"]


def test_a_pass_over_a_finding_the_user_sent_back_says_so(shop, asked, monkeypatch):
    monkeypatch.setattr(cli, "user_overturn", lambda _ctx, _rule: SimpleNamespace(
        name="ov-1", note="It prints a key."))
    assert asked("override", RULE, *WHY).table["You sent its finding back"] == "It prints a key."


ADDED = """rules:
  - {id: shop.kept, section: shop, title: Letters are kept, statement: They are., severity: warn,
     phases: [review], applies_to: ["app/**"], check: {kind: judgement, evidence: citation,
     scope: diff}}
"""
AMENDED = """decision: DEC_1
rules:
  - id: shop.no-print
    statement: Nothing prints.
  - id: shop.seams
    statement: Seams stay.
    applies_to: ["more/**"]
  - id: shop.whole
    applies_to: ["other/**"]
"""


def test_new_rules_and_new_words_name_each_rule(asked, tmp_path):
    (tmp_path / "add.yaml").write_text(ADDED)
    screen = asked("guidelines", "add", str(tmp_path / "add.yaml"), *WHY)
    assert screen.table["House rules"] == "“Letters are kept”"
    assert screen.found.title == "Add one house rule?"
    assert the_line(screen)[1:4] == ["guidelines", "add", "OPEN"]
    (tmp_path / "amend.yaml").write_text(AMENDED)
    screen = asked("guidelines", "amend", str(tmp_path / "amend.yaml"), *WHY)
    assert screen.table["New words"] == "“No printing” and “Seams are kept”"
    assert screen.table["More to look at"] == "“Seams are kept” and “The file reads well”"
    assert screen.found.title == "Give 2 house rules new words?"


def test_the_defaults_say_what_they_bring(asked):
    screen = asked("guidelines", "adopt", "--to", "owner")
    brought = screen.request.plan["payload"]["added"]
    assert screen.table["House rules"] == f"{len(brought['rules'])} new"
    assert (screen.table.get("The layers") is not None) == brought["layers"]
    assert the_line(screen) == ["invariant", "guidelines", "adopt", "--id",
                                screen.request.plan["payload"]["session"]]


# -- the line -------------------------------------------------------------------------------------


@pytest.fixture
def filed(tmp_path, monkeypatch):
    """Files a plan as its command does, and reads it over a line with two tasks."""
    who = User(monkeypatch)
    machine = billing(entries=[entry("Q1", "BUG_1"), entry("Q2", "IDEA_2"), entry("Q3", "BUG_9")],
                      rows=[row("s1")])

    # Registered under a name of its own: that is what a command is told.
    root = make(tmp_path / "Billing", "Books")
    git(root, "remote", "add", "origin", "https://example.org/acme/Billing.git")
    entries = [SimpleNamespace(key="k", name="Books", root=str(root))]

    def file(plan: Confirmation) -> Screen:
        plan = dataclasses.replace(plan, project=repo_identity(root).key)
        return Screen(signing_home().file(
            plan, who="owner", keys=[who.auth.key_id], rp_id=RP_ID, now=int(READ_AT)),
            tmp_path, machine, lambda: entries)
    return file


def test_a_model_is_asked_for_its_own_task(filed, project):
    models = FakeModels(record=_record)
    domain = _domain(project, models)
    domain.add("work", brief="Send the reminders. Then more.", model="fable")
    screen = filed(models.signed[-1][0])
    assert screen.found.title == "Put “Send the reminders” on the line, to work with Fable?"
    assert (screen.table["Task"], screen.table["Model"]) == ("Send the reminders", "Fable")
    assert "“Send the reminders”" in screen.card
    domain.add("other", brief="Run src/x.py first.")
    domain.set_model("Q2", "fable")
    screen = filed(models.signed[-1][0])
    # What the line calls Q2, whatever its brief says.
    assert screen.found.title == "Let “Send the reminders” work with Fable?"
    assert screen.found.signing.line == "invariant oracle status"


def test_a_task_nobody_can_name_shows_the_lines(filed, project):
    models = FakeModels(record=_record)
    _domain(project, models).add("work", brief="Run src/x.py first.", model="fable")
    screen = filed(models.signed[-1][0])
    assert screen.table == {} and screen.found.lines
    assert screen.found.title == "Put a new task on the line, to work with Fable?"


def test_going_on_names_the_task_it_goes_on_with(filed):
    screen = filed(Confirmation("session next", "", (), ("a line",), "Go on?", {
        "resumes": "s1", "ref": "x", "brief": None, "model": "fable"}))
    assert screen.table["Task"] == "Round the sums"
    assert screen.found.title == "Go on with “Round the sums”, with Fable?"


def confirmed(command: str, run) -> Confirmation:
    """The plan a command asks a yes for, which is given no answer."""
    kept: list[Confirmation] = []

    def confirm(shown, payload, question):
        kept.append(Confirmation(command, "", (), tuple(shown), question, payload))

    assert run(confirm) == 1
    return kept[0]


def test_tasks_done_as_one_are_named(filed):
    joined = SimpleNamespace(id="Q1", ref="BUG_1", joined=[
        {"entry": "Q2", "ref": "IDEA_2"}, {"entry": "Q3", "ref": "BUG_9"}])
    screen = filed(confirmed(join.COMMAND, lambda confirm: join.join_command(
        SimpleNamespace(entries=["Q1", "Q2", "Q3"]), confirm=confirm, after=None, emit=None,
        queue=SimpleNamespace(join=lambda _ids, check=False: joined))))
    assert screen.table["Tasks"] == (
        "“Import the invoices”, “Send the reminders” and “Round the sums”")
    assert screen.found.title == "Do 3 tasks as one, one after the other?"
    assert the_line(screen) == ["invariant", "queue", "join", "Q1", "Q2", "Q3", "--project",
                                "Books"]


@pytest.mark.parametrize("payload, title, rows, line", [
    ({"entries": ["Q1", "Q2"], "limit": 2}, "Let 2 tasks be under way at the same time?",
     {"Tasks": "“Import the invoices” and “Send the reminders”", "At the same time": "2 at most"},
     ["--entries", "Q1,Q2", "--limit", "2"]),
    ({"add": ["Q3"]}, "Take one more task into the parallel tracks?",
     {"Tasks": "“Round the sums”"}, ["--add", "Q3"]),
    ({"limit": 5}, "Let up to 5 tasks be under way at the same time?",
     {"At the same time": "5 at most"}, None),
])
def test_parallel_tracks_name_their_tasks_and_their_limit(filed, payload, title, rows, line):
    screen = filed(Confirmation(parallel.COMMAND, "", (), ("a line",), "?",
                                {"project": "Billing", **payload}))
    assert screen.found.title == title and rows.items() <= screen.table.items()
    if line is None:
        # Typed once the batch is over it would begin another, of everything on the line.
        assert screen.found.signing.line == "invariant oracle status"
    else:
        assert the_line(screen) == ["invariant", "oracle", "chain", "parallel", "Billing", *line]


def test_a_task_the_line_no_longer_has_shows_the_lines(filed):
    screen = filed(Confirmation(join.COMMAND, "", (), ("a line",), "?",
                                {"entry": "Q1", "joined": ["Q77"]}))
    assert screen.table == {} and screen.found.lines == ("a line",)

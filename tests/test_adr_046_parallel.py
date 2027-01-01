# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-046 D10, D21, D23: the commands of a batch over a real repository and a real state root: switching
it on at a terminal or by signature, adding, the limit, switching off, what the status says; joining
entries; and the steps of a finished session's hand-over in a batch. No window opens.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_adr_027_chain import (  # noqa: F401 - fixtures are used by name
    _fresh_usage,
    _scan_without_a_probe,
    project,
)
from test_idea_087_signed_model_entries import (  # noqa: F401 - fixtures are used by name
    Phone,
    auth,
    signer,
)

from invariant.cli import main as cli
from invariant.cli import session_next
from invariant.cli.main import main
from invariant.cli.session_next import HandOver, HandOverOrder
from invariant.core.errors import UsageError
from invariant.core.manifest import Manifest
from invariant.core.room import NORMAL, TIGHT, Reading
from invariant.core.signingstore import signing_home
from invariant.domains.session import SessionDomain
from invariant.oracle.chain import LEAVES, Candidate, Verdict

PLAN = "oracle", "chain", "parallel", "demo"


class Desk:
    """A terminal with the queue's project, and what each command said."""

    def __init__(self, capsys, monkeypatch) -> None:
        self.capsys, self.monkeypatch = capsys, monkeypatch
        self.asked: list[str] = []
        monkeypatch.setattr(cli, "_machine_reading", lambda: Reading(0.4, NORMAL))
        monkeypatch.setattr("os.cpu_count", lambda: 16)

    def at_a_terminal(self, answer: str) -> None:
        self.monkeypatch.setattr(cli, "_stdin_is_terminal", lambda: True)
        self.monkeypatch.setattr("builtins.input", lambda text: (self.asked.append(text), answer)[1])

    def run(self, *argv: str) -> tuple[int, str]:
        self.capsys.readouterr()
        code = main(list(argv))
        said = self.capsys.readouterr()
        return code, said.out + said.err

    def json(self, *argv: str) -> tuple[int, dict]:
        self.capsys.readouterr()
        code = main([*argv, "--json"])
        return code, json.loads(self.capsys.readouterr().out)

    def queue(self, ref: str, *parts: str, **more: str) -> str:
        argv = ["--parts", ",".join(parts)] if parts else []
        for name, value in more.items():
            argv += [f"--{name.replace('_', '-')}", *([value] if value else [])]
        code, said = self.json("queue", "add", ref, *argv)
        assert code == 0, said
        return said["entry"]["id"]

    @property
    def ledger(self) -> dict:
        path = Path(os.environ["INVARIANT_HOME"]) / "oracle" / "chain.json"
        document = json.loads(path.read_text()) if path.exists() else {"projects": {}}
        return next(iter(document["projects"].values()), {})

    @property
    def sharing(self) -> Path:
        return Path(Manifest.locate(Path.cwd()).state_root) / "sharing.json"


@pytest.fixture
def desk(project, capsys, monkeypatch) -> Desk:
    return Desk(capsys, monkeypatch)


@pytest.fixture
def queued(desk) -> Desk:
    desk.queue("numbers", "src/numbers.py")
    desk.queue("theme")
    desk.queue("rules", "src/numbers.py", "src/rules.py")
    desk.queue("rename", unknown="", why="it renames every module")
    desk.queue("a proposal", propose="")
    return desk


# -- the plan ----------------------------------------------------------------------------------


def test_a_dry_run_shows_the_plan_and_changes_nothing(queued):
    code, said = queued.run(*PLAN, "--dry-run")
    assert code == 0
    assert said.splitlines() == [
        "demo: these run side by side, at most 4 at a time:",
        "  Q1 numbers: starts first",
        "  Q2 theme: says first which files it changes, then goes on",
        "  Q3 rules: next, after theme, which says its files first",
        "  Q4 rename: next, after theme, which says its files first",
        "left out: Q5 a proposal (a proposal, which only you start)",
        "this machine now: 0.4 waiting for each core, memory normal",
        ("these share most of what they change and could be one session: Q1 numbers, Q3 rules "
         "(src/numbers.py). To join them: invariant queue join Q1 Q3"),
        "when the last one has landed, demo runs one task at a time again",
        "nothing was switched on (--dry-run)"]
    assert "batch" not in queued.ledger and not queued.sharing.exists()


def test_the_plan_names_who_works_by_hand_and_what_the_backlog_may_fill(queued):
    root = Path.cwd()
    assert main(["session", "start", "my-work", "--id", "hand"]) == 0
    assert main(["session", "isolate", "--execute", "--id", "hand"]) == 0
    tree = next(p for p in root.parent.rglob("*-hand") if p.is_dir())
    (tree / "new.py").write_text("x = 1\n")
    queued.monkeypatch.setattr(cli, "_machine_reading", lambda: Reading(2.3, TIGHT))
    code, said = queued.run(*PLAN, "--dry-run", "--entries", "Q1")
    assert code == 0
    assert "by hand, beside them: my-work-hand, which holds 1 file. You can close it first" in said
    assert "2.3 waiting for each core, memory tight; the first start waits until this machine is " \
           "less busy (2.3 per core) and has more free memory" in said


def test_named_entries_bring_in_what_they_wait_for(desk):
    first, _other = desk.queue("base", "a.py"), desk.queue("other", "b.py")
    desk.queue("named", "c.py", waits_on=first)
    code, said = desk.json(*PLAN, "--dry-run", "--entries", "Q3")
    assert code == 0 and [e["entry"] for e in said["plan"]["entries"]] == ["Q1", "Q3"]
    assert said["plan"]["joined"] == ["Q1"]
    assert said["plan"]["entries"][1] == {"entry": "Q3", "ref": "named", "how": "later",
                                          "why": "waits on base, which is running"}


def test_an_entry_a_real_session_took_up_is_in_the_plan_and_is_not_started(desk):
    bug = desk.json("item", "new", "bug", "--title", "It breaks")[1]["id"]
    desk.queue(bug, "a.py"), desk.queue("other", "b.py")
    assert main(["session", "start", f"{bug}-Q1", "--id", "1a2b3c4d"]) == 0
    name = cli.Context(cwd=Path.cwd()).sessions.require("1a2b3c4d").name
    assert name == f"{bug.lower().replace('_', '-')}-q1-1a2b3c4d", "small letters, its id at the end"
    _, said = desk.json(*PLAN, "--dry-run")
    first, second = said["plan"]["entries"]
    assert first["how"] == "later" and f"was taken up by the session {name}" in first["why"], (
        "it has no window: nobody is known to work in it")
    assert second["how"] == "starts"
    desk.at_a_terminal("y")
    assert desk.run(*PLAN)[0] == 0
    code, said = desk.run("oracle", "chain", "start", "demo", "--entry", "Q1")
    assert code == 2 and f"Q1 {bug} was taken up by the session {name}" in said
    _starts(desk, opened=1)
    assert f"  next      {bug}: was taken up by the session {name}" in desk.run(
        "oracle", "chain", "status", "demo")[1]
    assert f"was taken up by the session {name}" in desk.run("queue", "list")[1]


# -- switching on ----------------------------------------------------------------------------------


def test_at_a_terminal_it_shows_the_plan_and_asks(queued):
    queued.at_a_terminal("y")
    code, said = queued.run(*PLAN)
    assert code == 0 and "Q1 numbers: starts first" in said
    assert queued.asked == ["Run these 4 tasks of demo side by side? [y/N] "]
    batch = queued.ledger["batch"]
    assert batch["entries"] == ["Q1", "Q2", "Q3", "Q4"] and batch["limit"] == 4
    assert batch["by"] == {"how": "mac", "who": None, "record": None}
    assert queued.sharing.exists(), "the guard is on from now on"
    assert "demo runs side by side now, at most 4 at a time" in said


def test_switched_on_while_the_chain_is_paused_it_says_that_nothing_starts(queued):
    assert main(["oracle", "chain", "pause", "demo"]) == 0
    queued.at_a_terminal("y")
    assert "nothing starts until invariant oracle chain resume demo" in queued.run(*PLAN)[1]


@pytest.mark.parametrize("answer", ["", "n", "maybe"])
def test_without_a_yes_nothing_is_written(queued, answer):
    queued.at_a_terminal(answer)
    code, _ = queued.run(*PLAN)
    assert code == 1 and "batch" not in queued.ledger and not queued.sharing.exists()


def test_an_agent_with_no_terminal_and_no_signer_is_refused(queued):
    code, said = queued.run(*PLAN)
    assert code == 1 and "only you say yes to this" in said
    assert "batch" not in queued.ledger and not queued.sharing.exists()


def test_signed_on_the_oracle_the_record_stays_with_the_batch(queued, auth, signer):
    Phone(auth, queued.monkeypatch)
    code, said = queued.json(*PLAN, "--limit", "3", "--to", "owner")
    assert code == 0 and said["written"] is True
    by = queued.ledger["batch"]["by"]
    assert (by["how"], by["who"], by["record"]) == ("signed", "owner", said["signed"])
    plan = by["signed"]["plan"]
    assert "  left out: Q5 a proposal (a proposal, which only you start)" in plan["shown"]
    assert plan["command"] == "oracle chain parallel"
    assert plan["payload"] == {"project": "demo", "entries": ["Q1", "Q2", "Q3", "Q4"], "limit": 3}
    assert not list(Path.cwd().rglob("signed-rulings.jsonl")), "it writes no file of a project"


def test_the_same_command_finds_its_request_whatever_the_machine_measures(
        queued, auth, signer):
    phone = Phone(auth, queued.monkeypatch, sign=False)
    code, said = queued.json(*PLAN)
    assert code == 1 and said["refused"] == "not signed yet"
    queued.monkeypatch.setattr(cli, "_machine_reading", lambda: Reading(1.1, NORMAL))
    code, again = queued.json(*PLAN)
    assert again["request"] == said["request"]
    assert len(signing_home().open_requests(int(phone.now))) == 1
    queued.queue("queued since", "z.py")
    code, other = queued.json(*PLAN)
    assert other["request"] != said["request"], "another batch is another plan"


def test_a_queue_that_changed_while_it_was_asked_switches_nothing_on(queued):
    def answer(_text):
        queued.queue("queued since", "z.py")
        return "y"

    queued.at_a_terminal("y")
    queued.monkeypatch.setattr("builtins.input", answer)
    code, said = queued.run(*PLAN)
    assert code == 2 and "changed since the plan was made" in said
    assert "batch" not in queued.ledger and not queued.sharing.exists()


@pytest.mark.parametrize(("argv", "why"), [
    (["--limit", "1"], "at least 2"), (["--limit", "17"], "16 cores"),
    (["--entries", "Q9"], "no entry 'Q9'"), (["--entries", "Q5"], "no entry of demo's queue"),
    (["--off"], "no batch is on"), (["--add", "Q1"], "no batch is on"),
    (["--off", "--limit", "3"], "--off goes without --limit"),
    (["--add", "Q1", "--entries", "Q2"], "--add goes without --entries"),
])
def test_what_makes_no_sense_is_refused_and_writes_nothing(queued, argv, why):
    queued.at_a_terminal("y")
    code, said = queued.run(*PLAN, *argv)
    assert code == 2 and why in said, said
    assert "batch" not in queued.ledger and queued.asked == []


def test_an_empty_queue_has_no_batch(desk):
    assert desk.run(*PLAN)[0] == 2


# -- while one is on ---------------------------------------------------------------------------------


@pytest.fixture
def on(queued) -> Desk:
    queued.at_a_terminal("y")
    assert queued.run(*PLAN)[0] == 0
    queued.asked.clear()
    return queued


def test_a_second_batch_is_refused(on):
    code, said = on.run(*PLAN)
    assert code == 2 and "a batch is on already" in said


def test_adding_and_a_higher_limit_ask_a_lower_one_does_not(on):
    on.queue("later", "z.py")
    assert on.run(*PLAN, "--add", "Q6")[0] == 0
    assert on.ledger["batch"]["entries"][-1] == "Q6"
    assert on.run(*PLAN, "--add", "Q6")[0] == 2
    assert on.run(*PLAN, "--limit", "6")[0] == 0 and on.ledger["batch"]["limit"] == 6
    assert on.asked == ["Take Q6 into the batch of demo? [y/N] ",
                        "Let up to 6 tasks of demo run at once? [y/N] "]
    on.at_a_terminal("n")
    assert on.run(*PLAN, "--limit", "7")[0] == 1 and on.ledger["batch"]["limit"] == 6
    on.asked.clear()
    assert on.run(*PLAN, "--limit", "2")[0] == 0 and on.ledger["batch"]["limit"] == 2
    assert on.asked == []


def test_switched_off_with_nothing_running_it_is_over_at_once(on):
    code, said = on.run(*PLAN, "--off")
    assert code == 0 and "the batch of demo is over: nothing ran" in said
    assert "batch" not in on.ledger and not on.sharing.exists()
    assert on.ledger["batches"][0]["left"] == ["Q1", "Q2", "Q3", "Q4"]


def _starts(desk, opened: int = 0) -> None:
    """The oracle's step makes the starts it may, as its watcher would, the clock moved on."""
    if opened:
        desk.monkeypatch.setattr(cli, "_start_launch", lambda _p: (
            {"name": "demo-x", "successor": {"pid": os.getpid()}}, []))
    index = cli._project_index()
    step, now = cli._oracle_chain_step(index, cli._oracle_notifier()), time.time()
    entry = index.match("demo")
    document = {"projects": [{"project": {"key": entry.key, "name": "demo", "root": entry.root},
                              "rows": []}]}
    for minute in range(3):
        step.step(document, now + 61 * minute)


def test_the_status_says_who_runs_what_holds_and_why_each_of_the_others_waits(on):
    opened = SimpleNamespace(n=0)

    def launch(_prepared):
        opened.n += 1
        return {"name": f"demo-{opened.n}", "successor": {"pid": os.getpid()}}, []

    on.monkeypatch.setattr(cli, "_start_launch", launch)
    _starts(on)
    code, said = on.run("oracle", "chain", "status", "demo")
    assert code == 0
    lines = said.splitlines()
    assert lines[0].startswith("demo: side by side, 2 of 4 places taken, 2 to go; 0 started today (2 "
                               "chained), daily cap none")
    shown = [re.sub(r"\d+ minutes?|just now", "<time>", line) for line in lines[1:5]]
    assert shown == [
        "  opening   numbers, <time>", "  opening   theme, <time>",
        "  next      rules: after theme, which says its files first",
        "  next      rename: after theme, which says its files first"]
    assert not any("following" in line or "waits on" in line for line in lines)
    _, document = on.json("oracle", "chain", "status", "demo")
    [row] = document["projects"]
    assert row["batch"]["to_go"] == 2 and row["batch"]["running"] == 2
    assert [p["entry"] for p in row["batch"]["passed"]] == ["Q3", "Q4"]
    assert on.run("oracle", "next", "demo")[1].splitlines()[0] == (
        "demo: side by side, 2 of 4 places taken, 2 to go")
    # beside the entry on the queue, for as long as it is passed over
    _, listed = on.run("queue", "list")
    after = listed.splitlines()[listed.splitlines().index(next(
        line for line in listed.splitlines() if " Q3 " in line)) + 1]
    assert after.strip() == "next, after theme, which says its files first"
    assert on.json("queue", "list")[1]["beside"]["Q3"].startswith("next, after theme")
    assert on.run(*PLAN, "--off")[0] == 0
    assert "ending    switched off; what runs lands" in on.run(
        "oracle", "chain", "status", "demo")[1]


def _changed(on, **more) -> None:
    """The batch on the ledger, as a tick would have written it."""
    path = Path(os.environ["INVARIANT_HOME"]) / "oracle" / "chain.json"
    ledger = json.loads(path.read_text())
    [state] = [s for s in ledger["projects"].values() if s.get("batch")]
    for key, value in more.items():
        (state if key == "paused" else state["batch"])[key] = value
    path.write_text(json.dumps(ledger))


def test_right_after_the_switch_the_status_names_every_entry(on):
    """No tick has been: the watcher may be down."""
    said = on.run("oracle", "chain", "status", "demo")[1]
    waits = len(on.json("oracle", "chain", "status", "demo")[1]["projects"][0]["batch"]["passed"])
    assert waits == len(on.ledger["batch"]["entries"]) and f"0 of 4 places taken, {waits} to go" in said
    listed = on.run("queue", "list")[1]
    assert "       next, as soon as there is a place and room" in listed


def test_one_added_is_named_at_once(on):
    more = on.queue("one more", "more.py")
    on.at_a_terminal("y")
    assert on.run(*PLAN, "--add", more)[0] == 0
    assert more in on.ledger["batch"]["passed"]


def test_switched_off_with_an_end_that_fails_it_does_not_say_that_something_runs(on):
    from invariant.core.errors import StateError
    from invariant.domains.sharing import SharingDomain

    def held(_self):
        raise StateError("its lock was held too long")

    on.monkeypatch.setattr(SharingDomain, "close", held)
    code, said = on.run(*PLAN, "--off")
    assert code == 0 and "nothing runs in it" in said and "What runs goes on" not in said
    assert on.ledger["batch"]["winding"] == "off"
    status = on.run("oracle", "chain", "status", "demo")[1]
    assert "nothing runs any more" in status and "what runs lands" not in status


def test_switched_off_no_entry_is_promised_a_start(on):
    _starts(on, 1)
    assert on.run(*PLAN, "--off")[0] == 0
    left = on.ledger["batch"]["passed"]
    said = on.run("oracle", "chain", "status", "demo")[1]
    runs = len(on.ledger["current"])
    assert left and f"side by side, {runs} of 4 places taken, {len(left)} entries stay on the queue" in said
    listed = on.run("queue", "list")[1]
    for text in (said, listed):
        assert "as soon as there is a place" not in text
        assert ("stays on the queue; nothing new starts in this batch, and afterwards one task runs "
                "at a time") in text


@pytest.mark.parametrize(("changed", "listed", "status"), [
    ({"paused": {"reason": "lunch", "by": "user", "since": "x"}},
     "next, once the chain is resumed", ": once the chain is resumed"),
    ({"hold": {"kind": "hours", "why": "outside the hours"}},
     "next, as soon as something new may start: outside the hours",
     ": as soon as something new may start")])
def test_no_entry_is_promised_a_start_a_pause_or_a_limit_prevents(on, changed, listed, status):
    _changed(on, **changed)
    said, list_said = on.run("oracle", "chain", "status", "demo")[1], on.run("queue", "list")[1]
    assert listed in list_said and status in said
    assert "as soon as there is a place" not in said + list_said


def test_a_start_by_hand_names_its_entry_and_the_paused_batch_says_so(on):
    code, said = on.run("oracle", "chain", "start", "demo")
    assert code == 2 and "starts its entries by itself" in said
    on.monkeypatch.setattr(cli, "_start_launch", lambda _p: (
        {"name": "demo-x", "successor": {"pid": os.getpid()}}, []))
    assert on.run("oracle", "chain", "start", "demo", "--entry", "Q1")[0] == 0
    code, said = on.run("oracle", "chain", "start", "demo", "--entry", "Q3")
    assert code == 2 and "Q3 rules cannot start now: src/numbers.py is being changed by numbers" in said
    assert main(["oracle", "chain", "pause", "demo", "--reason", "lunch"]) == 0
    assert on.run("oracle", "chain", "status", "demo")[1].startswith(
        "demo: PAUSED: lunch; side by side, 1 of 4 places taken")


def test_with_no_batch_the_queue_and_the_status_read_as_ever(queued):
    _, listed = queued.run("queue", "list")
    assert "could be one session" not in listed and "next, " not in listed
    assert "beside" not in queued.json("queue", "list")[1]
    assert queued.run("oracle", "chain", "status", "demo")[1].startswith(
        "demo: idle; following nothing; ")


# -- joining entries (D23) ---------------------------------------------------------------------------------


def test_entries_are_offered_and_stay_apart_until_the_user_says_yes(queued):
    code, said = queued.run("queue", "join")
    assert code == 0 and said.strip() == (
        "Q1 numbers, Q3 rules share most of what they change (src/numbers.py). One session could do "
        "them one after the other: invariant queue join Q1 Q3")
    assert queued.run("queue", "join", "Q1", "Q3")[0] == 1, "nobody could be asked"
    queued.at_a_terminal("n")
    assert queued.run("queue", "join", "Q1", "Q3")[0] == 1
    assert "(with" not in queued.run("queue", "list")[1]
    queued.at_a_terminal("y")
    code, said = queued.run("queue", "join", "Q1", "Q3")
    assert code == 0 and "Q1 numbers is one session with Q3 rules" in said
    listed = queued.run("queue", "list")[1]
    assert "(parts src/numbers.py, src/rules.py) (with Q3 rules)" in listed
    assert "Q3  done     rules (the rest is carried by Q1)" in listed
    assert queued.run("queue", "join")[1].strip() == (
        "no queued entries share most of what they change")


def test_joined_by_signature(queued, auth, signer):
    Phone(auth, queued.monkeypatch)
    code, said = queued.json("queue", "join", "Q1", "Q3", "--to", "owner")
    assert code == 0 and said["joined"] == ["Q3"] and said["signed"].startswith("sr-")


@pytest.mark.parametrize("argv", [
    ("queue", "join", "Q1", "Q3", "--to", "owner"), (*PLAN, "--to", "owner")])
def test_a_yes_that_is_kept_in_hand_asks_for_no_session(queued, auth, signer, monkeypatch, argv):
    """So neither command takes the shared ``--id``: there is nothing it could name (IDEA_042)."""
    def no(self, *args, **more):
        raise AssertionError("a session was looked for")

    Phone(auth, queued.monkeypatch)
    for asks in ("resolve", "current"):
        monkeypatch.setattr(SessionDomain, asks, no)
    code, said = queued.json(*argv)
    assert code == 0 and "sr-" in json.dumps(said)


def test_a_join_that_makes_no_sense_asks_nobody(queued):
    queued.at_a_terminal("y")
    for argv in (["Q1"], ["Q1", "Q5"], ["Q1", "Q9"]):
        assert queued.run("queue", "join", *argv)[0] == 2
    assert queued.asked == []


# -- a finished session's steps in a batch (D7) ---------------------------------------------------------------


class Steps:
    """The hand-over's hands: what it was told to do, in order."""

    def __init__(self, *verdicts: Verdict, others: bool = True, ends: str = "ended",
                 claim: Exception | None = None, binds: bool = True) -> None:
        self.verdicts, self.others = list(verdicts), others
        self.ends, self.claims, self.binds = ends, claim, binds
        self.did: list[str] = []
        self.said: list[str] = []

    def choose(self, _order):
        self.did.append("choose")
        return self.verdicts.pop(0) if len(self.verdicts) > 1 else self.verdicts[0]

    def leaves(self, _order) -> bool:
        self.did.append("leaves")
        return self.others

    def claim(self, _order, candidate):
        self.did.append("claim")
        if self.claims is not None:
            raise self.claims
        return {"id": "C1", "entry": candidate.entry, "reserved": True}

    def launch(self, _candidate):
        self.did.append("launch")
        return {"name": "demo-next", "pid": 1}

    def launched(self, *_args): ...

    def bound(self, *_args):
        return "s2" if self.binds else None

    def alive(self, _pid) -> bool:
        return self.binds

    def busy(self, _opened): ...

    def close(self, _opened): ...

    def settle(self, *_args):
        self.did.append("settle")

    def fail(self, *_args):
        self.did.append("fail")

    def end_window(self, _order):
        self.did.append("end")
        return self.ends, []

    def ask(self, *_args):
        self.did.append("ask")

    def tell(self, _order, line):
        self.said.append(line)

    def record(self, _order, outcome):
        self.did.append(f"record {outcome}")


ORDER = HandOverOrder("/work/demo", "s1", 77, "h1", 3, end=True, final=True)
GO = Verdict("start", candidate=Candidate("queue", "next", entry="Q2"), beside=True)
LEAVE = Verdict(LEAVES, reasons=["all 4 places are taken"], beside=True)


def _hand_over(steps: Steps, order: HandOverOrder = ORDER, **kw):
    return HandOver(order, steps, 1, poll=0, clock=lambda: 0.0, sleep=lambda s: None, **kw).run()


def test_it_starts_one_in_its_place_and_ends_its_window():
    steps = Steps(GO)
    assert _hand_over(steps).outcome == "ended"
    assert steps.did == ["choose", "claim", "launch", "settle", "end", "record ended"]


def test_it_ends_its_window_with_nothing_started_while_others_run():
    steps = Steps(LEAVE)
    result = _hand_over(steps)
    assert steps.did == ["choose", "leaves", "end", "record ended"] and steps.said == []
    assert result.lines[0] == ("nothing was started here: all 4 places are taken. Other tasks of the "
                               "batch are not finished yet")


def test_a_window_the_person_typed_in_stays_and_is_told_why():
    steps = Steps(LEAVE, ends=session_next.USERS)
    assert _hand_over(steps).outcome == "asked"
    [said] = steps.said
    assert said == ("invariant session next: nothing was started here: all 4 places are taken. "
                    "Other tasks of the batch are not finished yet. You typed in this window after its landing, so "
                    "it stays open; it holds nothing")


def test_one_whose_window_is_kept_open_leaves_it():
    steps = Steps(LEAVE)
    assert _hand_over(steps, HandOverOrder("/w", "s1", 77, "h", 1, end=False, final=True)).lines[-1] \
        == "this window stays open"
    assert "end" not in steps.did


def test_the_last_one_chooses_again_as_on_any_day():
    nothing = Verdict("idle", reasons=["nothing is queued"])
    steps = Steps(LEAVE, nothing, others=False)
    assert _hand_over(steps).outcome == "withheld"
    assert steps.did == ["choose", "leaves", "choose", "record withheld"]


def test_where_somebody_was_quicker_it_leaves():
    steps = Steps(GO, claim=UsageError("Q2 next is no longer the next of the batch in demo"))
    assert _hand_over(steps).outcome == "ended"
    assert steps.did == ["choose", "claim", "leaves", "end", "record ended"]


def test_after_one_that_did_not_come_up_the_oracle_fills_the_place():
    steps = Steps(GO, binds=False)
    result = _hand_over(steps, failover=3)
    assert result.outcome == "unbound" and steps.did.count("claim") == 1
    assert steps.said[-1] == ("invariant session next: what comes next in this batch is the "
                              "oracle's to start. This window stays open")


class Records:
    """The project's sessions and its queue, as a hand-over's real hands ask them."""

    def __init__(self, state: str) -> None:
        self.session = SimpleNamespace(id="s9", host_session_id="h9", state=state, created=2.0)
        self.did: list[tuple] = []

    machine = SimpleNamespace(terminal=("abandoned", "torn_down"))

    def by_host_session(self, _host):
        return self.session if self.session.state not in self.machine.terminal else None

    def list(self):
        return [SimpleNamespace(id="s1", host_session_id="h1", state="torn_down", created=1.0),
                self.session]

    def get(self, _sid):
        return self.session

    def mark(self, *argv, **_more):
        self.did.append(("mark", *argv))

    def session_bound(self, _key, _claim, session):
        self.did.append(("bound", session))


@pytest.mark.parametrize(("state", "looks", "bound", "did"), [
    ("registered", True, "s9", ["mark", "bound"]), ("abandoned", True, "s9", ["bound"]),
    ("abandoned", False, None, [])])
def test_a_look_that_is_over_before_the_hand_over_saw_it_is_bound_and_left_to_the_step(
        state, looks, bound, did):
    records = Records(state)
    parts = SimpleNamespace(host_of={5: "h9"}.get, sessions=lambda: records, queue=lambda: records,
                            step=records, key="K")
    hands = session_next.CliHandOverHands(parts)
    candidate = Candidate("queue", "next", entry="Q2", looks=looks)
    found = hands.bound(ORDER, candidate, {"pid": 5})
    assert found == bound
    if found:
        hands.settle(ORDER, {"entry": "Q2"}, candidate, found, {"name": "w"})
    assert [what for what, *_ in records.did] == did


# -- what the status says of each task ------------------------------------------------------------------


def test_each_kind_of_line_the_status_has():
    from invariant.cli.commands.oracle import batch_head, batch_lines
    from invariant.core.sharing import LATE_SECONDS, Sharing, Sign
    from invariant.oracle import batchview

    now = 1_000_000.0
    shared = Sharing.begun(now)
    starts = []
    for n, (ref, parts, waits, since) in enumerate([
            ("runs", ["a.py"], "", now), ("asks", ["b.py"], "waits for you", now),
            ("is stuck", ["c.py"], "is stuck", now), ("looks", None, "", now),
            ("looks long", None, "", now - LATE_SECONDS), ("alone", None, "", now),
            ("tests", ["d.py"], "", now)], start=1):
        entry = f"Q{n}"
        shared.start(entry, name=ref, parts=parts, place=n, now=since, running=True,
                     looking=ref.startswith("looks"))
        shared.signs[entry] = Sign(waits=waits)
        starts.append({"entry": entry, "ref": ref, "session": f"s{n}", "at_epoch": now - 60 * n * n})
    starts += [{"entry": "Q8", "ref": "opens", "session": None, "at_epoch": now},
               {"entry": "Q9", "ref": "lost", "session": "s9", "at_epoch": now - 8000,
                "lost": {"why": "spent", "since_epoch": now, "project": "demo", "label": "x"}},
               {"entry": "Q10", "ref": "untimed", "session": "s10"}]
    batch = {"limit": 12, "since": "then", "by": {}, "winding": "finished",
             "hold": {"kind": "room", "why": "waits until this machine is less busy (2.3 per core)"},
             "passed": {"Q11": {"ref": "next one", "kind": "next",
                                "why": "next, as soon as there is a place and room"}}}
    assert batchview.view({}, None, now) is None
    assert batchview.view({"batch": batch, "current": starts[:1]}, None, now)["tasks"][0][
        "kind"] == "running"
    seen = batchview.view({"batch": batch, "current": starts}, shared, now,
                          {"s7": "waits for the tests of runs, 40 seconds so far"}.get)
    assert batch_head(seen) == "side by side, 10 of 12 places taken, 1 entry stays on the queue"
    lines = batch_lines(seen)
    assert lines[:8] == [
        "  running   runs, 1 minute", "  asks you  asks, 4 minutes",
        "  stuck     is stuck, 9 minutes", "  looking   looks: which files it changes",
        ("  looking   looks long: which files it changes; it is late, and nobody waits for its answer "
         "any longer"),
        "  running   alone, 36 minutes, by itself",
        "  running   tests, 49 minutes, waits for the tests of runs, 40 seconds so far",
        "  opening   opens, just now"]
    assert lines[8].startswith("  stuck     lost, 2 hours, the window of Q9 lost has been gone since ")
    assert lines[9:] == [
        "  running   untimed",
        ("  waiting   nothing new starts now: waits until this machine is less busy (2.3 per core)"),
        ("  ending    its own entries are finished; what still runs lands, then one task at a time "
         "again"),
        ("  later     next one: stays on the queue; nothing new starts in this batch, and "
         "afterwards one task runs at a time")]
    going = batchview.view({"batch": {**batch, "winding": None}, "current": starts}, shared, now)
    assert batch_head(going) == "side by side, 10 of 12 places taken, 1 to go"
    assert batch_lines(going)[-1] == "  next      next one: as soon as there is a place and room"
    empty = batchview.view({"batch": {**batch, "passed": {}}, "current": starts}, shared, now)
    assert batch_head(empty) == "side by side, 10 of 12 places taken, ending"
    over = batchview.view({"batch": batch, "current": []}, None, now)
    assert batch_lines(over)[-2] == (
        "  ending    nothing runs any more; the oracle closes it at its next look, then one task at a "
        "time again")


def test_a_reason_that_is_no_promise_says_what_holds_every_start_only_to_whoever_did_not_hear_it():
    from invariant.oracle import batchview

    def why(kind: str, words: str, whole: bool = True, hold: str = "daily_cap") -> str:
        batch = {"winding": None, "hold": {"kind": hold, "why": "2 of 2 today"},
                 "passed": {"Q1": {"ref": "one", "kind": kind, "why": words}}}
        return batchview.reasons({"batch": batch}, whole)["Q1"]["why"]

    assert why("taken", "waits for two") == "waits for two; nothing new starts now: 2 of 2 today"
    assert why("taken", "waits for two", whole=False) == "waits for two"
    for only in ("failures", "scan"):  # a finished session may still go on to the next
        assert why("taken", "x", hold=only) == "x; the oracle starts nothing new now: 2 of 2 today"
        assert batchview.holds({"kind": only, "why": "x"}) == "the oracle starts nothing new now: x"
    assert why("loop", "is held by a loop") == "is held by a loop"

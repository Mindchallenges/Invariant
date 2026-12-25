"""A task that a rule stopped, and the choice sent to its agent (ADR-044 increment 5, D9).

The refusals are real: a small project whose task one of its own rules refuses, read by the
oracle as it reads any other. What the app is shown is held to what the terminal prints, and
a tap is followed until the text stands in the recorder that types nothing."""

from __future__ import annotations

import contextlib
import io
import json
import shlex
from pathlib import Path

import pytest
from adr_044_shop import CASES, GATES, Shop, build
from tasks_page import GATE, STOPPED, TaskMac, found, gates, refused
from test_oracle_gates import pipeline as pipeline_view
from test_oracle_reads import signal
from test_oracle_scan import tree_fingerprint

from invariant.cli import main as cli_main
from invariant.core import rules
from invariant.core.manifest import Manifest
from invariant.core.plainwords import plain
from invariant.core.routes import Returns, advance_to
from invariant.oracle import gates as gate_cache
from invariant.oracle import taskwords
from invariant.oracle.gates import declared, evaluate_row, summarise
from invariant.oracle.scan import Row

CHANGED = "This has changed. Look again."
TITLE = found()["case"]["title"]
RULE = found()["case"]["rule"]


@pytest.fixture(scope="module")
def built(tmp_path_factory) -> Path:
    return build(tmp_path_factory.mktemp("shop") / "shop")


@pytest.fixture
def shop(built, capsys, monkeypatch) -> Shop:
    return Shop(built, capsys, monkeypatch)


@pytest.fixture
def make(tmp_path):
    made = []

    def one(**fields) -> TaskMac:
        made.append(TaskMac(tmp_path / str(len(made)), **fields))
        return made[-1]

    return one


def read_of(shop: Shop) -> Row:
    """The task as the scan would hand it to the cache."""
    root = Manifest.locate(shop.root).state_root
    (session,) = [one for one in shop.json("session", "list")["sessions"]
                  if one["state"] not in ("abandoned", "torn_down")]
    return Row(kind="session", project=str(root), root=str(shop.root), session_id=session["id"],
               name=session["name"], state=session["state"], pipeline=pipeline_view("reviewing"))


# -- what the cache carries ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["regex", "layer", "imports"])
def test_a_refused_task_has_the_ways_the_terminal_prints(shop, name):
    shop.begin()
    shop.change(CASES[name].write)
    told = shop.stopped()[CASES[name].rule]
    row = read_of(shop)
    before = tree_fingerprint(Path(row.project))
    report = summarise(evaluate_row(row), "reviewing")
    assert tree_fingerprint(Path(row.project)) == before          # nothing was written
    (mine,) = [one for one in report.choices if one["case"]["rule"] == CASES[name].rule]
    assert mine["case"]["title"] == told["case"]["title"]
    assert [way["id"] for way in mine["offers"]] == [way["id"] for way in told["offers"]]
    assert mine["follows"] == told["follows"] and mine["withheld"] == told["withheld"]
    assert set(GATES) <= set(report.asked) and report.to_dict()["choices"] == list(report.choices)
    json.dumps(report.to_dict())


def test_a_task_nothing_stops_carries_no_ways(shop):
    shop.begin()
    report = summarise(evaluate_row(read_of(shop)), "reviewing")
    assert not [one for one in report.choices if one["case"]["rule"]]


def test_a_checkpoint_nobody_can_ask_now_answers_from_its_declaration():
    spec = next(one for one in rules.all_rules() if one.id == "test.all_pass")
    known = declared("test.all_pass")
    assert (known["case"]["title"], known["case"]["gates"]) == (spec.title, ["test.all_pass"])
    assert [way["id"] for way in known["offers"]] == ["fix"] and known["withheld"] == []
    assert known["case"]["found"] is None
    assert known["follows"] == spec.returns.follows.to_dict()
    assert declared("nobody.knows") is None


# -- what counts as stopping it -----------------------------------------------------------


def test_a_stop_is_a_refusal_that_still_holds(make):
    stopped = make(**STOPPED).look()
    assert [(one.title, one.rule) for one in stopped.stopped] == [(TITLE, RULE)]
    # What a task owes next on its route is no stop.
    fresh = make(gates=gates(found())).look()
    assert fresh.stopped == () and fresh.says.startswith("No calls for you here.")
    # Asked again, and not owed any more.
    settled = make(**{**STOPPED, "gates": gates()}).look()
    assert settled.stopped == ()
    # Its agent said that it does not get on.
    said = {"signals": [signal("stuck", "reported")], "report": {"outcome": "blocked"}}
    assert make(**said, gates=gates(found())).look().stopped[0].title == TITLE


@pytest.mark.parametrize("cache", [None, gates(found(), stale=True),
                                   gates(timed_out=True, asked=())])
def test_without_an_answer_of_now_the_declaration_speaks(make, cache):
    mac = make(**{**STOPPED, "record": refused("test.all_pass"), "gates": cache})
    (one,) = mac.look().stopped
    assert (one.title, one.rule) == (declared("test.all_pass")["case"]["title"], "test.all_pass")
    assert one.found is None and [way.id for way in one.ways.open] == ["fix"]
    assert one.ways.withheld == () and one.follows is not None


def test_a_checkpoint_the_cache_does_not_ask_stands_as_it_was_refused(make):
    mac = make(**{**STOPPED, "record": refused("session.deliverables_complete"),
                  "gates": gates(asked=(GATE,))})
    assert [one.rule for one in mac.look().stopped] == ["session.deliverables_complete"]


def test_one_nobody_can_name_is_counted_and_never_named_by_its_id(make):
    mac = make(**{**STOPPED, "record": refused("ours.own_step"), "gates": None})
    (one,) = mac.look().stopped
    assert one.title == "A checkpoint" and one.ways is None and one.follows is None
    (card,) = mac.cards()
    assert card.says == "“Round the sums” is stopped by a checkpoint."


# -- the card and the screen ----------------------------------------------------------------


def test_the_card_names_what_stops_it_by_its_title(make):
    def says(*stops):
        (card,) = make(**{**STOPPED, "gates": gates(*stops)}).cards()
        assert plain(card.says) and RULE not in card.says
        return card.says

    other = found("a layer's rule", title="The core stands alone")
    assert says(found()) == f"“Round the sums” cannot go on. Stopped by “{TITLE}”."
    third = found("a plug-in's rule", title="Another")
    assert says(found(), other, third) == (
        f"“Round the sums” cannot go on. Stopped by “{TITLE}” and 2 more.")
    waits = make(**{**STOPPED, "signals": [signal("waiting", "input")]})
    assert waits.cards()[0].says == (
        f"“Round the sums” waits for an answer that can only be given on the Mac. Stopped by “{TITLE}”.")
    waits.asked = [{"id": "a1", "session": "s1"}]
    assert "Stopped by" not in waits.cards()[0].says


def test_the_screen_has_three_and_counts_the_rest(make):
    stops = [found(title=f"Rule number {n}") for n in range(5)]
    for n, one in enumerate(stops):
        one["case"]["rule"] = f"shop.n{n}"
    task = make(**{**STOPPED, "gates": gates(*stops)}).look()
    assert len(task.stopped) == 3 and task.stopped_more == 2


def test_each_way_is_the_engines_in_the_marks_of_the_app(make):
    given = found()
    (one,) = make(**{**STOPPED, "gates": gates(given)}).look().stopped
    assert [way.id for way in one.ways.open] == [way["id"] for way in given["offers"]]
    fix, *others = one.ways.open
    assert fix.recommended and fix.then == "The agent goes on and fixes it. You sign nothing."
    for way in others:
        same = next(each for each in given["offers"] if each["id"] == way.id)
        assert way.then == (
            "Once it has run at the Mac, write to the agent that it can go on." if way.at_mac else
            "A choice that needs your signature comes back here for you to sign." if same["asks"]
            else "The agent does this itself. You sign nothing.")
        assert way.title == same["title"].replace("'", "’") and "'" not in way.does + way.reach + way.cost
    assert one.found == given["case"]["found"].replace("'", "’")
    assert [each.title for each in one.ways.withheld] == [
        each["title"].replace("'", "’") for each in given["withheld"]]
    assert {d.name: d.value for d in one.technical}["Rule"] == RULE


# -- the choice -----------------------------------------------------------------------------


def test_one_tap_sends_one_message_that_names_the_way_by_its_title(make):
    mac = make(**STOPPED)
    status, sent = mac.choose(RULE, "file", "The old letters only.")
    assert status == 200 and sent["back"] == "Undo", sent
    assert mac.talk.typed == []                           # it can still be undone
    mac.goes()
    ((_, _, typed),) = mac.talk.typed
    assert typed == (
        f"About “{TITLE}”: I choose “Give this file a standing pass”. Do it now. If it needs my "
        "signature, ask for my sign-off and wait. Take no other way past this rule."
        "\n\nThe old letters only.")
    assert RULE not in typed and "file\"" not in typed
    held = [line for line in mac.lines if line["event"] == "talk-held"]
    assert len(held) == 1 and TITLE not in json.dumps(mac.lines)


def test_taken_back_in_time_nothing_is_typed(make):
    mac = make(**STOPPED)
    _, sent = mac.choose(RULE, "once")
    assert mac.post("undo", id=sent["id"])[0] == 200
    mac.goes()
    assert mac.talk.typed == []


@pytest.mark.parametrize("change, rule, way", [
    ({"gates": gates()}, RULE, "file"),                   # it stops nothing any more
    ({}, "shop.another", "file"),                         # it never did
    ({}, RULE, "approve"),                                # it has no such way
    ({}, RULE, "force"),                                  # that one is at the Mac only
    ({"gates": gates(found(), stale=True)}, RULE, "file"),  # nobody can tell now
])
def test_a_choice_that_does_not_hold_any_more_sends_nothing(make, change, rule, way):
    mac = make(**STOPPED)
    mac.row.update(change)
    mac.reader.drop()
    assert mac.choose(rule, way) == (409, CHANGED)
    mac.goes()
    assert mac.talk.typed == [] and mac.read()["sends"] == []


def test_a_checkpoint_shown_from_its_declaration_can_be_told_to_be_fixed(make):
    mac = make(**{**STOPPED, "record": refused("test.all_pass"), "gates": None})
    assert mac.choose("test.all_pass", "fix")[0] == 200
    mac.goes()
    assert "I choose “Fix the cause”" in mac.talk.typed[0][2]


def test_two_rules_with_one_title_are_told_apart_by_their_section(make):
    one, other = found(), found(returns=Returns.FILE)
    one["case"]["section"], other["case"]["section"] = "SOLID", "The shop"
    other["case"]["rule"] = "shop.other"
    mac = make(**{**STOPPED, "gates": gates(one, other)})
    assert mac.choose("shop.other", "once")[0] == 200
    mac.goes()
    assert mac.talk.typed[0][2].startswith(f"About “{TITLE}”, under The shop: I choose ")


def test_the_cache_says_the_section_only_where_a_title_is_shared():
    def case(rule, title):
        return {"case": {"rule": rule, "title": title}}

    given = [case("a.one", "Same"), case("b.one", "Same"), case("c.one", "Alone")]
    told = gate_cache.told_apart(given, {"a.one": "First", "b.one": "Second", "c.one": "X"}.get)
    assert [one["case"].get("section") for one in told] == ["First", "Second", None]


# -- where nothing can be written ---------------------------------------------------------------


@pytest.mark.parametrize("host, why", [
    ({"tty": None}, "This page cannot write to the task’s conversation. Answer it on the Mac."),
    ({"alive": False}, "Its conversation is closed, so nothing can be sent to its agent.")])
def test_a_window_that_cannot_be_written_to_gives_the_text_and_no_button(make, host, why):
    mac = make(**STOPPED, host=host, current=[] if "alive" in host else None)
    task = mac.look()
    (one,) = task.stopped
    assert (task.can_tell, task.why_not) == (False, why)
    copies = {copied.way: copied for copied in one.copies}
    assert set(copies) == {way.id for way in one.ways.open}
    assert (copies["fix"].text, copies["fix"].run) == ("Fix what stops the landing.", False)
    assert all(copied.run and copied.text.startswith("invariant ")
               for way, copied in copies.items() if way != "fix")
    mac.goes()
    assert mac.talk.typed == []


def test_the_sentence_for_the_fix_names_the_step_that_was_refused(make):
    given = found(step=advance_to("reviewing"))
    (one,) = make(**{**STOPPED, "gates": gates(given)}, host={"tty": None}).look().stopped
    assert one.copies[0].text == "Fix what stops the next step."


def test_of_two_lines_that_are_one_or_the_other_only_the_titles_own_is_copied(make):
    """Pasted together they would switch the rule off, where the way says that it only warns."""
    (one,) = make(**STOPPED, host={"tty": None}).look().stopped
    assert len(next(each for each in found()["offers"] if each["id"] == "warn")[
        "command"].splitlines()) == 2
    (line,) = next(each for each in one.copies if each.way == "warn").text.splitlines()
    assert "--level warn" in line


def test_where_it_can_be_written_to_nothing_is_there_to_copy(make):
    (one,) = make(**STOPPED).look().stopped
    assert one.copies == ()


@pytest.mark.parametrize("shape", ["the user's rule", "a finding", "a layer's rule",
                                   "a plug-in's rule", "a checkpoint", "a dead entry"])
def test_every_line_to_copy_is_a_command_and_names_the_task(make, shape):
    """Wherever it is typed, it does the same or nothing."""
    task = make(**{**STOPPED, "gates": gates(found(shape))}, host={"tty": None},
                worktree="/work/billing s1").look()
    parser = cli_main.build_parser()
    lines = [line for one in task.stopped for copied in one.copies if copied.run
             for line in copied.text.splitlines()]
    assert lines
    for line in lines:
        # A setting is written in the folder it is typed in, so its line goes there first.
        folder, there, line = line.rpartition(" && ")
        assert not there or shlex.split(folder) == ["cd", "/work/billing s1"]
        filled = line.replace("<who>", "ada").replace("<why>", "x").replace("<signer>", "ada")
        with contextlib.redirect_stderr(io.StringIO()) as said:
            try:
                args = parser.parse_args(shlex.split(filled)[1:])
            except SystemExit:
                pytest.fail(f"{line}\n{said.getvalue()}")
        assert there or args.id == "s1", line


def test_the_words_of_a_choice_hold_no_id():
    assert taskwords.choice("A title", "A way") == (
        "About “A title”: I choose “A way”. Do it now. If it needs my signature, ask for my "
        "sign-off and wait. Take no other way past this rule.")

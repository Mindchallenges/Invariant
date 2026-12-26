"""What the Mac says of a house rule in the app (ADR-045 I19B), sentence by sentence as
``docs/architecture/interfaces/oracle-app/house-rules.rst`` has it."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest
from app_words import in_the_source_of, old_words
from settings_page import ARule, Passed, on

from invariant.core.plainwords import plain
from invariant.domains.settingread import day_words
from invariant.oracle import phones, rulebook, rulewords
from invariant.oracle.contract.rulebook import RulePlanning

TODAY = date(2026, 12, 26)
LAYER = "This rule comes from the layer map, and only the whole map is lowered."


@pytest.mark.parametrize("under_way, says", [
    (0, None),
    (1, ("A task is under way in Billing. It may have to repeat its checks, which can cost it an "
         "hour or more.")),
    (3, ("3 tasks are under way in Billing. They may have to repeat their checks, which can cost "
         "each an hour or more.")),
    (None, ("It cannot be told whether a task is under way in Billing. One that is may have to "
            "repeat its checks, which can cost it an hour or more.")),
])
def test_a_task_under_way_is_said_first_and_only_where_there_is_one(under_way, says):
    """ADR-045 ruling 44: a rule may be changed all the same."""
    assert rulewords.careful("Billing", under_way) == says
    assert says is None or plain(says)


def test_two_reasons_are_one_warning():
    gone = "No work is held to this rule any more."
    assert rulewords.careful("Billing", 0, gone) == gone
    assert rulewords.careful("Billing", 1, gone).startswith(f"{gone} A task is under way in ")


def test_a_day_is_said_once_for_settings_rules_and_devices():
    assert day_words(date(2026, 12, 2), TODAY) == "2 December"
    assert day_words(date(2025, 12, 2), TODAY) == "2 December 2025"
    assert rulewords.day("2025-12-02", TODAY) == "2 December 2025"
    assert rulewords.day("in the autumn", TODAY) == "in the autumn"


# -- what the user changed -----------------------------------------------------------------

DEC = {n: on("Ada", f"2026-12-{n:02}") for n in (1, 3, 10)}


@pytest.mark.parametrize("rule, says", [
    ({"passes": (Passed("src/a.py", DEC[10]),)},
     "1 file has a standing pass. By you, on 10 December."),
    ({"level": "warn", "ruled": DEC[3]}, "Only warns. By you, on 3 December."),
    ({"level": "off", "ruled": DEC[3]}, "Switched off. By you, on 3 December."),
    ({"ruled": DEC[1], "reworded": "2026-12-01"}, "Your own words. By you, on 1 December."),
    ({"passes": (Passed("src/a.py", DEC[10]),), "level": "warn", "ruled": DEC[3]},
     "1 file has a standing pass. Only warns. By you, on 10 December."),
    ({"passes": (Passed("src/a.py", DEC[3]), Passed("src/b.py", DEC[10], "m"),
                 Passed("src/c.py"))},
     "1 file and 1 line have a standing pass. By you, on 10 December."),
    ({"passes": (Passed("src/*.py", DEC[3]), Passed("old/", DEC[3]))},
     "2 places have a standing pass. By you, on 3 December."),
    ({"level": "warn", "ruled": on("Bo", "2025-12-03")},
     "Only warns. By Bo, on 3 December 2025."),
])
def test_what_is_different_is_said_whole_with_the_last_day(rule, says):
    assert rulewords.changed(ARule("r", **rule), "Ada", TODAY)[0] == says


@pytest.mark.parametrize("rule", [
    {}, {"level": "warn"}, {"passes": (Passed("src/a.py"),)}, {"ruled": DEC[1]},
    {"reworded": "2026-12-01"}])
def test_what_nobody_ruled_on_or_was_only_added_is_no_change_of_the_users(rule):
    assert rulewords.changed(ARule("r", **rule), "Ada", TODAY) is None


def test_another_name_has_other_words():
    said, day = rulewords.changed(ARule("r", ruled=DEC[1], reworded="2026-12-01"), None, TODAY)
    assert (said, day) == ("Other words. By Ada, on 1 December.", "2026-12-01")


@pytest.mark.parametrize("levels, says", [
    (("blocker", "blocker"), "Every one stops the work."), (("blocker", "warn"), "1 only warns."),
    (("warn", "off", "warn"), "2 only warn, 1 is switched off."), (("off",) * 2, "2 are switched off.")])
def test_how_a_topic_holds(levels, says):
    assert rulewords.topic(levels) == says


# -- the table of one ----------------------------------------------------------------------


@pytest.mark.parametrize("places, but_not, says", [
    (("**",), (), "Everywhere in Billing."), ((), (), "Everywhere in Billing."),
    (("**/*.py", "**/*.ts"), (), "Every file that ends in .py or .ts."),
    (("**/*.py", "**/*.ts", "**/*.d.ts"), (), "Every file that ends in .py, .ts or .d.ts."),
    (("src/**",), (), "In 1 place of Billing."),
    (("src/**", "**/*.py", "a", "b"), (), "In 4 places of Billing."),
    (("**",), ("old/**", "gen/**"), "Everywhere in Billing, but for 2 places."),
])
def test_where_it_holds(places, but_not, says):
    assert rulewords.where(ARule("r", places=places, but_not=but_not), "Billing") == says


@pytest.mark.parametrize("rule, says", [
    ({"ruled": DEC[1]}, "As it is now since 1 December, by you."),
    ({"ruled": DEC[1], "reworded": "2026-12-01"}, "As it is now since 1 December, by you."),
    ({"ruled": DEC[10], "reworded": "2026-12-01"},
     "As it is now since 10 December, by you. In these words since 1 December."),
    ({"reworded": "2026-12-01"}, "In these words since 1 December."),
    ({"came": "default"}, "It came with the rules every project starts with."),
    ({"came": "layers"}, "It follows from the project’s list of layers."),
    ({"came": "plug-ins"}, "It follows from the project’s list of plug-ins."),
    ({}, "It is Billing’s own."),
])
def test_since_when(rule, says):
    assert rulewords.since(ARule("r", **rule), "Billing", "Ada", TODAY) == says


def test_a_pass_says_for_how_much_until_when_and_by_whom():
    assert [rulewords.standing(one, "Ada", TODAY) for one in (
        Passed("a", DEC[10]), Passed("a", DEC[10], "mark"), Passed("a"))] == [
        "Until somebody takes the pass out. By you, on 10 December.",
        "One line of it. Until somebody takes the pass out. By you, on 10 December.",
        "Until somebody takes the pass out. Written into the rules by hand."]


# -- what may be done to it ----------------------------------------------------------------


def test_a_way_that_is_not_open_says_why_and_the_one_it_holds_in_never_does():
    ways = rulewords.holds(ARule("r", refused={
        "warn": "x", "blocker": "The rule stops the work already.", "off": "It stays."}))
    assert [(way.level, way.now, way.why_not) for way in ways] == [
        ("blocker", True, None),
        ("warn", False, "It says itself which finds stop the work, so it cannot only warn."),
        ("off", False, "It stays. Look at it on the Mac.")]


@pytest.mark.parametrize("level, refused, says", [
    ("blocker", (), "Only warn, or switch it off and keep it."),
    ("warn", (), "Stop the work again, or switch it off and keep it."),
    ("off", (), "Stop the work again, or only warn."),
    ("blocker", ("warn",), "Switch it off and keep it."), ("off", ("warn",), "Stop the work again."),
    ("off", ("warn", "blocker"), "It is switched off."),
])
def test_the_row_that_changes_how_it_holds_says_what_it_can_do(level, refused, says):
    assert rulewords.hold_says(level, refused) == says


@pytest.mark.parametrize("came", ["layers", "plug-ins"])
def test_a_rule_of_a_list_says_of_each_row_what_the_list_decides(came):
    rule = ARule("r", came=came, refused=dict.fromkeys(
        ("pass", "words", "remove", "blocker", "warn", "off"), LAYER))
    said = [rulewords.closed(act, rule, True) for act in ("pass", "hold", "words", "remove")]
    assert len(set(said)) == 4
    assert all("at the Mac" in one and plain(one) for one in said)
    assert said[1] == (f"It holds as the whole list of {came} does. The list is changed at the "
                       "Mac.")
    assert [way.why_not for way in rulewords.holds(rule)] == [None, said[1], said[1]]


def test_a_list_that_takes_a_pass_gives_one():
    assert rulewords.closed("pass", ARule("r", came="layers", refused={"remove": LAYER}),
                            True) is None


def test_a_reason_says_what_to_do_about_it():
    asks = "A checkpoint answers this rule, and no standing pass reaches that."
    rule = ARule("r", checked_by="checkpoint", refused={"pass": asks, "remove": "It stays."})
    # How it holds is not what its checkpoint goes by, so making it looser is no way.
    assert rulewords.closed("pass", rule, True) == (
        f"{asks} What the checkpoint does is changed in Settings, under “Checkpoints”.")
    assert rulewords.closed("remove", rule, True) == "It stays. Look at it on the Mac."
    assert rulewords.closed("hold", rule, True) is None
    assert rulewords.closed("pass", ARule("r", level="off"), True) == (
        "It is switched off, so it asks nothing anywhere. Switch it on again first.")


def wanted(act, **fields):
    whole = dict.fromkeys(("path", "mark", "level", "title", "asks", "places"))
    return RulePlanning(project="p", act=act, rule="r", reason="Why.", **{**whole, **fields})


@pytest.mark.parametrize("why", rulebook.NO_DRAFT)
def test_every_reason_for_no_draft_is_said_with_what_to_do(why):
    for asked in (wanted("pass", path="a.py"), wanted("remove"), wanted("words", asks="b")):
        said = rulewords.not_drafted(why, asked, "Billing", rulebook.ACTS[asked.act].unlike)
        assert said.endswith(".") and "{" not in said and "_" not in said


@pytest.mark.parametrize("asked, says", [
    (wanted("pass", path="a.py"), ("There is no such file in Billing. Type it as it stands in the "
                                   "project, with its folders.")),
    (wanted("words", places="[", asks="b"), (
        "One of these places cannot be read. Put a comma between two of them, as in: src/**, "
        "docs/**.")),
    (wanted("words", asks="b"),
     "These words cannot be taken as they are. Type them in another way."),
    (wanted("remove"), "The Mac cannot make this change. Look at the rule there.")])
def test_what_does_not_fit_is_named(asked, says):
    assert rulewords.not_drafted("unfit", asked, "Billing",
                                 rulebook.ACTS[asked.act].unlike) == says


@pytest.mark.parametrize("at, asks, breaks", [
    ((3,), "It asks nothing about line 3 any more: x = 1, in a.py", "Line 3 may break the rule"),
    ((1, 4), "It asks nothing about lines 1 and 4 any more: x = 1, in a.py",
     "Lines 1 and 4 may break the rule"),
    ((1, 4, 9), "It asks nothing about lines 1, 4 and 9 any more: x = 1, in a.py",
     "Lines 1, 4 and 9 may break the rule")])
def test_a_pass_for_a_text_names_every_line_it_stands_on(at, asks, breaks):
    said = rulewords.asks_nothing("a.py", "x = 1", at)
    assert said.splitlines() == [
        asks, "The same line anywhere else in this file has the pass too."]
    assert rulewords.may_break("a.py", "x = 1", at) == f"{breaks} from now on: x = 1, in a.py"


@pytest.mark.parametrize("level, checked_by, says", [
    ("blocker", "agent", ("Every agent is held to the new words from the next task on. What was "
                          "found by the old words is inspected again.")),
    ("warn", "program", ("Every agent reads the new words from the next task on. The program that "
                         "checks it does not read these words: what it looks for stays the same.")),
    ("off", "agent", ("It is switched off, so nobody is held to the new words until you switch it "
                      "on.")),
    ("blocker", "checkpoint", (
        "Every agent reads the new words from the next task on. Its checkpoint goes on all the "
        "same. What that does is changed in Settings, under “Checkpoints”."))])
def test_new_words_say_what_goes_by_them_and_what_does_not(level, checked_by, says):
    assert rulewords.ROWS["words"].about(ARule("r", level=level, checked_by=checked_by)) == says


def test_what_the_rows_are_is_one_table():
    assert list(rulewords.ROWS) == ["pass", "hold", "words", "remove"]
    assert set(rulebook.ACTS) == {*rulewords.ROWS, "add"}
    for module in (rulebook, rulewords):
        assert not re.search(r'\bact (==|!=|in [("])', Path(module.__file__).read_text("utf-8")), (
            f"{module.__name__} asks which act it is")


def test_no_word_the_app_left_behind_is_in_it():
    """But for what is typed at the Mac."""
    for module in (rulewords, rulebook, phones):
        assert old_words(text for text in in_the_source_of(module)
                         if "invariant " not in text) == [], module.__name__

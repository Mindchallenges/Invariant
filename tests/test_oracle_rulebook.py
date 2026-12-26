# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""A project's house rules from the app (ADR-045 I19B): the list, one rule, the lines of a
file, and every change with its passkey.

The rules and the commands that write them are stood in for
(``settings_page.RulesThere``); the turns, the runs, the request and the passkey's answer
are the real ones, as for a setting. At the end each change is made once over a real
project, by the real commands.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from settings_page import ABook, ARule, Held, Page, Passed, a_signer, on
from settings_projects import make
from test_adr_032_user_rules import OCP, SRP, no_terminal  # noqa: F401
from test_guidelines_commit import billing, git  # noqa: F401
from test_rule_wiring import NO_PRINT, desk, shop  # noqa: F401
from webauthn_fake import RP_ID

from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.rulebook import places_of
from invariant.oracle.rulebook import NO_DRAFT
from invariant.oracle.signedruns import SIGN_SECONDS

MOVED_ON = "Something changed since this was shown. Nothing was written. Look again first."
UNREAD = ("The house rules of Billing cannot be read. Look at them on the Mac. Until then none can "
          "be changed here.")
GONE = "This rule is not in the house rules any more."
FROM = "In Billing, from the next task on."
UNDER_WAY = ("A task is under way in Billing. It may have to repeat its checks, which can cost it "
             "an hour or more.")
SUMS = "src/billing/sums.py"
LAYER = {act: "This rule comes from the layer map." for act in (
    "words", "remove", "blocker", "warn", "off")}
RULES = (
    ARule("code.sums", ruled=on("Ada", "2026-12-01"), reworded="2026-12-01"),
    ARule("code.floats", "No sum is a float", checked_by="program", level="warn",
          ruled=on("Ada", "2026-12-03"), passes=(
              Passed("src/old.py", on("Ada", "2026-12-10")), Passed("src/hand.py"))),
    ARule("code.names", "Names are whole words", came="default", places=("**",)),
    ARule("parts.inward", "The inside knows nothing outside", "parts", came="layers",
          checked_by="program", refused=LAYER, places=("src/**", "lib/**")),
    ARule("parts.gate", "Seams are kept", "parts", level="off", checked_by="checkpoint",
          refused={"pass": "A checkpoint answers this rule."}))


@pytest.fixture
def page(tmp_path, monkeypatch):
    made = Page({name: make(tmp_path / name.lower(), name) for name in ("Billing", "Website")},
                a_signer(), monkeypatch)
    made.clock.now = 1_797_422_400.0  # 2026-12-16
    made.rules.books[made.billing] = ABook(RULES)
    made.rules.files = {SUMS: ("a = 1", "b = float(a)", "c = 2", "b = float(a)", "d = float(c)"),
                        "src/clean.py": ("a = 1",), "README.md": ()}
    return made


def refused(answer, status, says):
    assert (answer.status, answer.sentence) == (status, says)


def said(details):
    return [(one.name, one.value) for one in details]


class TestTheList:
    def test_what_you_changed_stands_first_the_newest_before_the_others(self, page):
        shown = page.house()
        assert shown.asked == ("No calls for you here. The rules hold until you change one, and "
                               "every change asks for your passkey.")
        assert shown.unread is None and shown.project == "key-billing"
        assert [(row.id, row.says) for row in shown.changed] == [
            ("code.floats", "1 file has a standing pass. Only warns. By you, on 10 December."),
            ("code.sums", "Your own words. By you, on 1 December.")]

    def test_every_rule_stands_under_its_topic(self, page):
        shown = page.house()
        # A topic with no rule in it is not drawn.
        assert [(t.title, t.says, len(t.rules)) for t in shown.topics] == [
            ("How the parts may use each other", "1 is switched off.", 2),
            ("How code is built", "1 only warns.", 3)]
        assert [(row.title, row.says) for row in shown.topics[0].rules] == [
            ("The inside knows nothing outside", "It stops the work."),
            ("Seams are kept", "It is switched off.")]

    def test_what_a_new_one_needs(self, page):
        adding = page.house().adding
        assert adding.warning is None and adding.why_not is None
        assert [(way.level, way.says, way.more, way.now) for way in adding.holds] == [
            ("blocker", "It stops the work", None, False),
            ("warn", "It only warns", "A good start for a new rule on old code.", False)]
        page.under_way["key-billing"] = 1
        assert page.house().adding.warning == UNDER_WAY

    def test_two_names_can_sign_so_none_of_them_is_you(self, page):
        other = replace(page.settings_page.ports.signers()[0], name="Bo")
        page.settings_page.rules._signers = lambda: [
            *page.settings_page.ports.signers(), other]
        assert page.house().changed[1].says == "Other words. By Ada, on 1 December."

    def test_none_there_yet(self, page):
        shown = page.house("key-website")
        assert (shown.asked, shown.unread) == (
            None, ("Website has no house rules yet. They are begun at the Mac. Until then no "
                   "change is held to any."))
        assert shown.topics == () and shown.adding is None
        assert said(shown.technical) == [("Begin them", "invariant guidelines adopt")]
        # They can be read: there are none.
        assert [p.unread for p in shown.projects] == [None, None]

    def test_they_cannot_be_read(self, page):
        page.rules.books[page.billing] = StateError("rules.yaml: line 3")
        shown = page.house()
        assert (shown.asked, shown.unread, shown.adding) == (None, UNREAD, None)
        assert said(shown.technical) == [
            ("Show what is wrong", "invariant check guidelines.ruleset_valid")]
        assert [p.unread for p in page.house("key-website").projects] == [UNREAD, None]

    def test_the_older_form_is_only_read(self, page):
        page.rules.books[page.billing] = ABook(RULES, keeps_rulings=False)
        shown = page.house()
        assert shown.asked == "No calls for you here. The rules hold until you change one."
        assert shown.adding.holds == () and shown.adding.why_not == (
            "They are written in an older form, which keeps no word of yours, so they are changed "
            "at the Mac.")
        rule = page.rule()
        assert rule.says == (
            "No calls for you. It stops the work. The rules are written in an older form, which "
            "keeps no word of yours, so they are changed at the Mac.")
        whys = [act.why_not for act in rule.acts]
        assert len(set(whys)) == 4 and all(why.endswith("at the Mac.") for why in whys)
        assert ("Bring them into the newer form", "invariant guidelines adopt") in said(
            rule.technical)
        assert page.ruling("remove").refused == "It is removed at the Mac."
        assert page.ruling("add", title="a", asks="b", places="c", level="warn").refused == (
            shown.adding.why_not)

    def test_the_project_is_gone_and_there_is_none(self, page):
        refused(page.house("key-shop"), 404, "This project is not here any more.")
        assert page.ask("GET", "/rulebook").project == "key-billing"
        page.settings_page.rules._projects = tuple
        shown = page.ask("GET", "/rulebook")
        assert (shown.project, shown.unread, shown.projects) == (
            None, ("No project is registered on this Mac yet. The house rules of the first one stand "
                   "here once it is."), ())


class TestOne:
    def test_it_is_said_whole(self, page):
        rule = page.rule()
        assert (rule.name, rule.topic, rule.title) == (
            "Billing", "How code is built", "Sums are round")
        assert rule.says == "No calls for you. It holds as it is until you change it."
        assert said(rule.facts) == [
            ("How it holds", "It stops the work."),
            ("Who checks it", "An agent judges each change."),
            ("Where", "In 1 place of Billing."),
            ("Since", "As it is now since 1 December, by you.")]
        assert (rule.places, rule.one_line, rule.passes) == (("src/**",), False, ())
        assert said(rule.technical) == [
            ("Rule", "code.sums"), ("File", "docs/rules.yaml"), ("Holds in", "src/**"),
            ("Show them all", "invariant guidelines show"),
            ("Show which page was changed by hand",
             "invariant check guidelines.generated_current")]

    def test_its_four_rows(self, page):
        assert [(act.id, act.title, act.says, act.why_not) for act in page.rule().acts] == [
            ("pass", "Give a pass", "One file.", None),
            ("hold", "Make it looser", "Only warn, or switch it off and keep it.", None),
            ("words", "Change its words", "What it asks, or where it holds.", None),
            ("remove", "Remove it", "For good, in this project.", None)]
        assert page.rule("code.floats").acts[0].says == "One file, or one line."

    def test_what_a_sheet_says_from_the_moment_it_opens(self, page):
        assert [act.warning for act in page.rule().acts] == [
            None, None, None, "No work is held to this rule any more."]
        page.under_way["key-billing"] = 1
        assert [act.warning for act in page.rule().acts] == [
            *[UNDER_WAY] * 3, f"No work is held to this rule any more. {UNDER_WAY}"]

    def test_what_is_allowed_to_break_it(self, page):
        assert [(one.path, one.says) for one in page.rule("code.floats").passes] == [
            ("src/old.py", "Until somebody takes the pass out. By you, on 10 December."),
            ("src/hand.py", "Until somebody takes the pass out. Written into the rules by hand.")]

    def test_one_that_is_switched_off(self, page):
        rule = page.rule("parts.gate")
        assert rule.says == "No calls for you. It is switched off until you change it."
        assert [act.title for act in rule.acts][1] == "Switch it on again"
        assert rule.acts[2].about.startswith(
            "It is switched off, so nobody is held to the new words until you switch it on. ")
        assert rule.acts[0].why_not and rule.acts[0].warning is None

    def test_one_that_follows_from_a_list(self, page):
        rule = page.rule("parts.inward")
        assert [act.why_not is None for act in rule.acts] == [True, False, False, False]
        assert any("tighten layers" in one.value for one in rule.technical)
        assert page.ruling("hold", "parts.inward", level="warn").refused == rule.acts[1].why_not

    def test_the_question_is_not_answered_twice_on_one_screen(self, page):
        for one in RULES:
            rule = page.rule(one.id)
            texts = [rule.says, *(fact.value for fact in rule.facts),
                     *(act.why_not or act.about for act in rule.acts)]
            assert len(set(texts)) == len(texts) and all(map(plain, texts)), one.id

    def test_gone_unread_and_no_project(self, page):
        refused(page.rule("code.nothing"), 404, GONE)
        refused(page.rule(project="key-shop"), 404, "This project is not here any more.")
        assert page.rule(project="key-website").status == 409
        page.rules.books[page.billing] = OSError("no")
        refused(page.rule(), 409, UNREAD)


class TestTheLinesOfAFile:
    def test_the_same_text_is_one_choice(self, page):
        found = page.lines(f" ./{SUMS} ", "code.floats")
        assert found.says is None
        assert [(one.at, one.text) for one in found.lines] == [
            ((2, 4), "b = float(a)"), ((5,), "d = float(c)")]

    @pytest.mark.parametrize("path, id_, says", [
        ("src/clean.py", "code.floats", (
            "Nothing in this file breaks the rule now, so there is no line to pick. Name another "
            "file, or give the whole file a pass.")),
        ("nowhere.py", "code.floats", (
            "There is no such file in Billing. Type it as it stands in the project, with its "
            "folders.")),
        ("README.md", "code.floats", "The rule does not look at this file, so it needs no pass."),
        (SUMS, "code.sums", ("An agent judges this rule by the whole change, so it has no line to "
                             "pick. Give the whole file a pass."))])
    def test_there_are_none_and_why(self, page, path, id_, says):
        found = page.lines(path, id_)
        assert (found.says, found.lines) == (says, ())

    def test_nobody_can_tell(self, page, monkeypatch):
        monkeypatch.setattr(page.rules, "breaks", lambda *_: None)
        found = page.lines(SUMS, "code.floats")
        assert (found.says, found.lines) == (NOT_TOLD, ())
        line = {"path": SUMS, "mark": "mark-d = float(c)"}
        assert page.ruling("pass", "code.floats", **line).refused == NOT_TOLD
        assert page.ruling("pass", "code.floats", path=SUMS).refused is None

    def test_fifty_at_most(self, page):
        page.rules.files["src/big.py"] = tuple(f"a{n} = float(1)" for n in range(312))
        found = page.lines("src/big.py", "code.floats")
        assert len(found.lines) == 50 and found.says == (
            "These are the first 50 of 312. For the others, give the file a pass.")

    def test_gone_and_unread(self, page, monkeypatch):
        refused(page.lines(SUMS, "code.nothing"), 404, GONE)
        assert page.lines(SUMS, project="key-shop").status == 404

        def torn(*_):
            raise StateError("torn")
        monkeypatch.setattr(page.rules, "breaks", torn)
        refused(page.lines(SUMS, "code.floats"), 409, UNREAD)


NOT_TOLD = ("Which lines of this file break the rule cannot be told. Give the whole file a pass.")
#: Each change: what is asked, how it was and becomes, why it asks, what is said at its end.
CHANGES = {
    "a file": (("pass", "code.sums", {"path": SUMS}), f"It asks here: {SUMS}",
               f"It asks nothing here any more: {SUMS}", "It allows more, so it needs your passkey.",
               f"It may break the rule from now on: {SUMS}"),
    "a line": (("pass", "code.floats", {"path": SUMS, "mark": "mark-d = float(c)"}),
               f"It asks here: {SUMS}",
               (f"It asks nothing about line 5 any more: d = float(c), in {SUMS}\n"
                "The same line anywhere else in this file has the pass too."),
               "It allows more, so it needs your passkey.",
               f"Line 5 may break the rule from now on: d = float(c), in {SUMS}"),
    "looser": (("hold", "code.sums", {"level": "warn"}), "It stops the work.", "It only warns.",
               "It allows more, so it needs your passkey.", "It only warns from now on."),
    "off": (("hold", "code.floats", {"level": "off"}), "It only warns.", "It is switched off.",
            "It allows more, so it needs your passkey.", "It is switched off from now on."),
    "stricter": (("hold", "code.floats", {"level": "blocker"}), "It only warns.",
                 "It stops the work.", "Every change of a house rule needs your passkey.",
                 "It stops the work from now on."),
    "words": (("words", "code.sums", {"asks": "Round once.", "places": "src/**"}),
              "Every sum is rounded once, where it is shown.", "Round once.",
              "Every change of a house rule needs your passkey.", "The rule has your words now."),
    "places": (("words", "code.sums", {"places": "lib/**, src/**"}), "It holds in: src/**",
               "It holds in: lib/**, src/**", "Every change of a house rule needs your passkey.",
               "The rule holds here from now on: lib/**, src/**"),
    "both": (("words", "code.sums", {"asks": "Round once.", "places": "lib/**"}),
             "Every sum is rounded once, where it is shown.\nIt holds in: src/**",
             "Round once.\nIt holds in: lib/**\nNot there any more: src/**",
             "Every change of a house rule needs your passkey.", "The rule has your words now."),
    "removed": (("remove", "code.sums", {}), "It stops the work.", "It is gone, for good.",
                "It allows more, so it needs your passkey.", "The rule is removed."),
    "new": (("add", None, {"title": "Dates are whole", "asks": "Write the year.",
                           "places": "src/**", "level": "warn"}), "There is no such rule.",
            ("Write the year.\nIt holds in: src/**\nIt only warns.\n"
             "It stands under “Your own rules”, and an agent judges each change by it."),
            "Every change of a house rule needs your passkey.", "The rule is added."),
}


class TestAChange:
    @pytest.mark.parametrize("name", CHANGES)
    def test_planned_signed_and_told(self, page, name):
        (act, id_, fields), was, becomes, why, told = CHANGES[name]
        planned = page.ruling(act, id_, **fields)
        assert (planned.where, planned.was, planned.becomes, planned.says, planned.refused) == (
            "In Billing", was, becomes, why, None)
        assert planned.locked and planned.lines and planned.signing.can
        assert planned.title == (fields.get("title") or page.rules.rule(page.billing, id_).title)
        before = page.rules.books[page.billing]
        assert page.runs == [] and page.rules.beside == []
        done = page.signed(planned)
        assert (done.state, done.says, done.holds) == ("done", told, FROM)
        assert page.rules.books[page.billing] != before
        assert [line["event"] for line in page.audit] == ["house-rule-begun", "house-rule-over"]
        # What the command needed beside its arguments was there while it ran, and is gone.
        assert page.rules.saw == [("the words",)] and page.rules.beside == []

    def test_who_is_asked_stands_before_what_may_begin_with_a_stroke(self, page):
        page.apply(page.ruling("pass", path=SUMS).turn)
        argv = page.runs[0].argv[3:]
        assert argv[:2] == ("--json", "guidelines")
        assert argv.index("--to") < argv.index("--") and argv[argv.index("--to") + 1] == "Ada"
        assert argv[argv.index("--") + 1:] == ("code.sums", SUMS)

    def test_what_a_command_with_nothing_behind_strokes_gets(self, page, monkeypatch):
        plain_draft = page.rules.draft

        def draft(*asked):
            made = plain_draft(*asked)
            made.argv = made.argv[:made.argv.index("--")]
            return made
        monkeypatch.setattr(page.rules, "draft", draft)
        page.apply(page.ruling("remove").turn)
        assert page.runs[0].argv[-2:] == ("--to", "Ada")

    def test_the_warning_is_of_the_plan_and_of_its_seal(self, page):
        page.under_way["key-billing"] = 1
        planned = page.ruling("remove")
        assert planned.warning == f"No work is held to this rule any more. {UNDER_WAY}"
        assert page.ruling("remove").turn == planned.turn
        page.under_way["key-billing"] = 2
        assert page.ruling("remove").turn != planned.turn
        refused(page.apply(planned.turn), 409, MOVED_ON)
        assert page.runs == []
        page.under_way["key-billing"] = None
        assert page.ruling("words", asks="Round.").warning.startswith("It cannot be told whether ")

    @pytest.mark.parametrize("how, status, says", [
        (lambda page: page.rules.changes(page.billing, "code.sums", asks="Other"), 409, MOVED_ON),
        (lambda page: page.rules.books.update({page.billing: ABook(RULES[1:])}), 409, GONE),
        (lambda page: page.rules.books.update({page.billing: StateError("torn")}), 409, UNREAD),
        (lambda page: page.rules.__setattr__("today", "2026-12-13"), 409, MOVED_ON),
        (lambda page: page.rules.__setattr__("why", "held"), 409, (
            "A task is writing in the documents of Billing, where its house rules are. Try again "
            "once it is done."))])
    def test_what_moved_between_the_sheet_and_the_tap(self, page, how, status, says):
        planned = page.ruling("remove")
        how(page)
        refused(page.apply(planned.turn), status, says)
        assert page.runs == []

    def test_what_moved_while_the_passkey_was_asked(self, page):
        """The command's own words have a file and an option in them, so they are not said."""
        planned = page.ruling("remove")
        page.apply(planned.turn)
        ask = page.change(planned.turn).ask
        page.rules.why = "unsaved"
        page.sign(ask)
        told = page.change(planned.turn)
        assert (told.state, told.says) == ("not_done", (
            "The house rules of Billing have changes nobody has kept yet. Keep them at the Mac, "
            "then try again."))
        page.rules.why = None
        assert page.change(planned.turn).says == told.says and page.rules.beside == []

    def test_a_reason_nobody_knows(self, page, monkeypatch):
        planned = page.ruling("remove")
        monkeypatch.setattr(page.rules, "writes", lambda *_: False)
        assert page.signed(planned).says == "It could not be changed. Look at it on the Mac."

    def test_going_back_and_nobody_signing(self, page):
        planned = page.ruling("remove")
        page.apply(planned.turn)
        back = page.ask("POST", "/settings/decline", contract.Declining(planned.turn))
        assert (back.state, back.says) == ("not_done", "You went back. Nothing was changed.")
        again = page.ruling("remove")
        assert again.turn != planned.turn
        page.apply(again.turn)
        page.change(again.turn)
        page.clock.now += SIGN_SECONDS + 1
        page.change(again.turn)
        assert page.change(again.turn).says == "Nobody signed in time. Nothing was changed."
        assert page.rules.beside == [] and page.rules.books[page.billing] == ABook(RULES)

    def test_where_no_passkey_can_be_asked(self, page):
        page.served.name = None
        planned = page.ruling("remove")
        assert not planned.signing.can and "no secure connection" in planned.signing.why_not
        assert planned.signing.line == (
            "invariant guidelines retire code.sums --by <your name> --reason <why>")
        assert page.apply(planned.turn).status == 409 and page.runs == []
        page.served.name = RP_ID
        assert page.ruling("remove").signing.can


#: What a change leaves as it is, for a rule something else than an agent checks.
CHECKPOINT = ("Its checkpoint goes on all the same. What that does is changed in Settings, under "
              "“Checkpoints”.")
PROGRAM = "The program that checks it does not read these words: what it looks for stays the same."
OFF = "It is switched off, so nobody is held to it until you switch it on."


class TestWhatIsSignedIsSaidWhole:
    """And no more than is so: at the passkey, and at the end."""

    @staticmethod
    def told(page, act, id_, **fields):
        planned = page.ruling(act, id_, **fields)
        done = page.signed(planned)
        assert done.state == "done"
        return planned.becomes, done.says, done.holds

    @pytest.mark.parametrize("act, id_, fields, becomes, says, holds", [
        ("words", "parts.gate", {"asks": "Through the door."},
         f"Through the door.\n{OFF}\n{CHECKPOINT}",
         f"The rule has your words now. {OFF} {CHECKPOINT}", "In Billing."),
        ("words", "parts.gate", {"places": "src/**, lib/**"},
         f"It holds in: src/**, lib/**\n{OFF}\n{CHECKPOINT}",
         f"The rule has these places now: src/**, lib/**. {OFF} {CHECKPOINT}", "In Billing."),
        ("words", "code.floats", {"asks": "Whole cents."}, f"Whole cents.\n{PROGRAM}",
         f"The rule has your words now. {PROGRAM}", FROM),
        # Its places are what a program goes by.
        ("words", "code.floats", {"places": "lib/**"},
         "It holds in: lib/**\nNot there any more: src/**",
         "The rule holds here from now on: lib/**", FROM),
        ("hold", "parts.gate", {"level": "blocker"}, f"It stops the work.\n{CHECKPOINT}",
         f"It stops the work from now on. {CHECKPOINT}", FROM),
        ("remove", "parts.gate", {}, f"It is gone, for good.\n{CHECKPOINT}",
         f"The rule is removed. {CHECKPOINT}", FROM)])
    def test_what_goes_on_as_before(self, page, act, id_, fields, becomes, says, holds):
        assert self.told(page, act, id_, **fields) == (becomes, says, holds)

    def test_a_text_on_several_lines(self, page):
        becomes, says, _holds = self.told(page, "pass", "code.floats", path=SUMS,
                                          mark="mark-b = float(a)")
        assert becomes == (f"It asks nothing about lines 2 and 4 any more: b = float(a), in {SUMS}\n"
                           "The same line anywhere else in this file has the pass too.")
        assert says == f"Lines 2 and 4 may break the rule from now on: b = float(a), in {SUMS}"

    def test_another_line_with_the_text_makes_it_another_plan(self, page):
        line = {"path": SUMS, "mark": "mark-b = float(a)"}
        planned = page.ruling("pass", "code.floats", **line)
        page.rules.files[SUMS] = (*page.rules.files[SUMS], "b = float(a)")
        refused(page.apply(planned.turn), 409, MOVED_ON)
        assert "lines 2, 4 and 6" in page.ruling("pass", "code.floats", **line).becomes

    def test_a_sheet_says_it_from_the_moment_it_opens(self, page):
        abouts = {act.id: act.about for act in page.rule("parts.gate").acts}
        assert all(abouts[act].endswith(CHECKPOINT) for act in ("hold", "words", "remove"))
        assert not any(CHECKPOINT in act.about for act in page.rule().acts)


class TestWhatCannotBeChanged:
    @pytest.mark.parametrize("act, id_, fields, says", [
        ("hold", "code.sums", {"level": "blocker"}, "It stands like this already."),
        ("words", "code.sums", {"asks": f" {RULES[0].asks} ", "places": "src/**"},
         "It stands like this already."),
        ("pass", "code.floats", {"path": "src/old.py"}, "This file has a pass already."),
        ("pass", "code.sums", {"path": "nowhere.py"}, (
            "There is no such file in Billing. Type it as it stands in the project, with its "
            "folders.")),
        ("pass", "code.sums", {"path": "README.md"},
         "The rule does not look at this file, so it needs no pass."),
        ("pass", "code.sums", {"path": SUMS, "mark": "m"}, (
            "An agent judges this rule by the whole change, so it has no line to pick. Give the "
            "whole file a pass.")),
        ("pass", "code.floats", {"path": SUMS, "mark": "mark-x"}, (
            "This line does not break the rule any more. Pick another one, or give the whole file a "
            "pass.")),
        ("pass", "parts.gate", {"path": SUMS},
         "It is switched off, so it asks nothing anywhere. Switch it on again first."),
        ("pass", "code.sums", {"path": " "}, "Type which file it is for."),
        ("hold", "code.sums", {}, "Pick how it should hold."),
        ("words", "code.sums", {"asks": ""}, "Say what it asks."),
        ("words", "code.sums", {"asks": "Round.", "places": " "}, "Say where it holds."),
        ("remove", "code.sums", {"reason": "  "}, "Say why. It is kept with the change."),
        ("add", None, {"title": "a", "asks": "b", "places": "c", "level": "off"},
         "Pick how it should hold."),
        ("add", None, {"asks": "b", "places": "c", "level": "warn"}, "Give it a name."),
    ])
    def test_it_is_said_and_nothing_can_begin(self, page, act, id_, fields, says):
        if act == "pass" and id_ == "code.floats" and fields["path"] == "src/old.py":
            page.rules.files["src/old.py"] = ("a = float(1)",)
        planned = page.ruling(act, id_, **fields)
        assert planned.refused == says
        assert (planned.turn, planned.locked, planned.says, planned.signing) == (
            None, False, None, None)

    def test_a_line_that_has_its_pass(self, page):
        page.rules.changes(page.billing, "code.floats", passes=(
            Passed(SUMS, on("Ada", "2026-12-10"), "mark-d = float(c)"),))
        line = {"path": SUMS, "mark": "mark-d = float(c)"}
        assert page.ruling("pass", "code.floats", **line).refused == "This line has a pass already."
        # The whole file is another pass.
        assert page.ruling("pass", "code.floats", path=SUMS).refused is None

    def test_a_way_it_cannot_hold_in(self, page):
        page.rules.changes(page.billing, "code.sums", refused={"warn": "It names entries."})
        way = page.rule().holds[1]
        assert way.why_not == ("It says itself which finds stop the work, so it cannot only warn.")
        assert page.ruling("hold", level="warn").refused == way.why_not

    @pytest.mark.parametrize("why", NO_DRAFT)
    def test_every_reason_of_the_mac(self, page, why):
        page.rules.why = why
        for planned in (page.ruling("pass", path=SUMS), page.ruling("words", asks="Round.")):
            assert planned.refused.endswith(".") and planned.turn is None
            # What would be signed is there, for what is written by hand.
            assert planned.lines and planned.becomes

    def test_nobody_and_nothing(self, page):
        refused(page.ruling("remove", "code.nothing"), 404, GONE)
        refused(page.ruling("remove", project="key-shop"), 404, "This project is not here any more.")
        assert page.ruling("remove", project="key-website").status == 409
        page.rules.books[page.billing] = StateError("torn")
        refused(page.ruling("remove"), 409, UNREAD)

    def test_a_desk_that_gives_up_while_it_drafts(self, page, monkeypatch):
        planned = page.ruling("remove")

        def torn(*_):
            raise StateError("torn")
        monkeypatch.setattr(page.rules, "draft", torn)
        refused(page.ruling("remove"), 409, UNREAD)
        refused(page.apply(planned.turn), 409, UNREAD)
        page.settings_page.rules._projects = tuple
        refused(page.apply(planned.turn), 409, "This project is not here any more.")


def test_a_comma_inside_of_braces_is_part_of_a_place():
    assert places_of(" src/**, **/*.{py,ts} ,,docs/** ") == ("src/**", "**/*.{py,ts}", "docs/**")


class TestOverRealRules:
    """Once with the rules, the plans and the commands as they are, so that what stands in
    for them above cannot say something else."""

    @pytest.fixture
    def page(self, shop, desk, monkeypatch):
        made = Page({"Billing": shop}, a_signer(), monkeypatch)
        made.settings_page.rules._desk = desk
        made.ruled = Held
        return made

    def test_the_list_and_every_rule(self, page):
        shown = page.house()
        assert shown.unread is None and shown.adding.why_not is None
        ids = [row.id for topic in shown.topics for row in topic.rules]
        assert {SRP, NO_PRINT, "tests.pass"} <= set(ids)
        for id_ in ids:
            rule = page.rule(id_)
            assert [act.id for act in rule.acts] == ["pass", "hold", "words", "remove"]
            for text in (rule.says, *(fact.value for fact in rule.facts),
                         *(act.why_not for act in rule.acts if act.why_not)):
                assert text.endswith(".") and plain(text.replace(".py", "")), (id_, text)

    @pytest.mark.parametrize("act, id_, fields", [
        ("pass", NO_PRINT, {"path": "app/m.py"}), ("hold", SRP, {"level": "warn"}),
        ("hold", NO_PRINT, {"level": "blocker"}),
        ("words", SRP, {"asks": "One reason: --to change.", "places": "app/**, lib/**"}),
        ("remove", OCP, {}),
        ("add", None, {"title": "Dates are whole", "asks": "Write the year.", "places": "app/**",
                       "level": "warn"})])
    def test_each_change_is_one_commit(self, page, act, id_, fields):
        before = git(page.billing, "rev-parse", "HEAD")
        planned = page.ruling(act, id_, reason="-- it is old", **fields)
        assert planned.refused is None and planned.lines
        done = page.signed(planned)
        assert (done.state, done.holds) == ("done", FROM), page.runs[0].said
        assert git(page.billing, "rev-parse", "HEAD~1") == before
        assert git(page.billing, "status", "--porcelain") == ""

    def test_one_line_of_a_file(self, page):
        first = page.lines("app/m.py", NO_PRINT).lines[0]
        assert (first.at, first.text) == ((1, 4), "print(1)")
        planned = page.ruling("pass", NO_PRINT, path="app/m.py", mark=first.mark)
        assert page.signed(planned).says == (
            "Lines 1 and 4 may break the rule from now on: print(1), in app/m.py")
        assert [one.text for one in page.lines("app/m.py", NO_PRINT).lines] == ["print(2)"]

    def test_changes_nobody_kept(self, page):
        planned = page.ruling("remove", SRP)
        path = page.billing / page.house().technical[0].value
        path.write_text(path.read_text() + "# mine\n")
        says = ("The house rules of Billing have changes nobody has kept yet. Keep them at the Mac, "
                "then try again.")
        assert page.ruling("remove", SRP).refused == says
        refused(page.apply(planned.turn), 409, says)

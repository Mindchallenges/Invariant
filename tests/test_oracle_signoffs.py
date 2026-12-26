"""ADR-045 increment 13, the engine's half: what an agent asks the user to sign, as
board 19 has it, and who can sign, as board 20 does.

``signoffs_page`` has the desk they are asked at, and the passkeys.
"""

from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace

import pytest
from app_words import in_the_source_of, old_words
from signoffs_page import (
    ADDED,
    AT,
    ON_RULE,
    PASS,
    RULE,
    SHOWN,
    Desk,
    Held,
    rows,
    waiting,
    ways,
)
from test_adr_044_routes import TITLE
from test_idea_087_signed_model_entries import project  # noqa: F401 - a fixture
from test_oracle_api_v1 import make, post, request
from test_oracle_reads import BILLING, NOW, Machine, billing, entry, row, state
from webauthn_fake import RP_ID, Authenticator, b64url

from invariant.cli import main as cli
from invariant.cli import setting_wiring, signer_removal, signoff_wiring
from invariant.core import home, routes
from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.core.signing import Assertion, Part, unb64url
from invariant.core.signingstore import LOG_NAME, RulingLog
from invariant.oracle import panel, signerkeys, signoffs, signoffwords, slots
from invariant.oracle.contract import signing as contract
from invariant.oracle.contract.core import to_json
from invariant.oracle.contract.shared import Opens
from invariant.oracle.deedwords import typeset
from invariant.oracle.signing import SigningPage


@pytest.fixture
def desk(tmp_path, monkeypatch):
    return Desk(tmp_path, monkeypatch)



# -- a request, open -----------------------------------------------------------------------


class TestWhatIsAsked:
    def test_board_19s_example_is_said_whole(self, desk):
        asked = desk.files(given=ways())
        desk.now += 12 * 60
        found = desk.look(asked)
        assert (found.id, found.state, found.project, found.name, found.tint) == (
            asked.id, "open", BILLING, "Billing", 0)
        assert found.title == f"Give “{TITLE}” a one-time pass?"
        assert found.says == ("The agent waits for your yes or no. Nothing is written until you "
                              "answer, and the request ends in 23 hours if you do not.")
        assert (found.since, found.ends) == (AT, AT + 24 * 3600)
        assert found.does == ("Lets this change pass this one rule, once. The rule stays as it is. "
                              "This rule, in this one landing. Every other rule still holds.")
        assert found.follows.permanent and found.follows.says.startswith("Permanent. ")
        assert "named under Inspections once the work lands" in found.recorded
        assert list(rows(found.more)) == ["When it is right", "What is not checked",
                                          "How it is undone", "For", "Against"]
        assert found.who == "An agent working in Billing asks you to sign this as Ada."
        assert found.reason == "The letters go out tonight."
        assert rows(found.signs) == {
            "Rule": TITLE, "Pass": "one-time, for this one landing", "Project": "Billing",
            "Signed by": "Ada"}
        assert found.lines == SHOWN and found.said is None and found.warning is None

    def test_what_the_passkey_is_asked_is_the_requests_own(self, desk):
        asked = desk.files(given=ways())
        found = desk.look(asked)
        assert found.signing.can and found.signing.why_not is None
        assert (found.ask.request, found.ask.challenge, found.ask.keys, found.ask.rp_id) == (
            asked.id, b64url(asked.challenge()), (desk.keys["Ada"].key_id,), RP_ID)

    def test_every_sentence_is_in_plain_words(self, desk):
        """No id, no rule's name and no command but in the lines, the line for the
        Mac and Technical details."""
        for way in ("once", "file", "warn", "retire", None):
            found = desk.look(desk.files(*RULING[way], given=ways(way)))
            said = [found.title, found.says, found.does, found.who, found.follows and
                    found.follows.says, found.recorded, *rows(found.more).values(),
                    *rows(found.signs).values()]
            for way in found.others.open:
                said += [way.title, way.when, way.does, way.reach, way.skips, way.recorded,
                         way.undo, way.good, way.cost, way.note, way.then]
            for text in filter(None, said):
                assert RULE not in text and "invariant " not in text and found.id not in text, text
            # Board 19's own words for who asks, an agent at its work.
            assert old_words(filter(None, said)) == [found.who]

    @pytest.mark.parametrize("ran, says", [
        (0, "24 hours"), (22.5 * 3600, "1 hour"), (23.5 * 3600, "30 minutes"),
        (24 * 3600 - 20, "a minute")])
    def test_how_long_is_left(self, desk, ran, says):
        asked = desk.files(given=ways())
        desk.now += ran
        assert f"the request ends in {says} if you do not." in desk.look(asked).says

    def test_a_worktrees_folder_is_not_a_projects_name(self, desk):
        asked = desk.files(project="Billing-wt-1a2b3c4d")
        found = desk.look(asked)
        assert (found.name, found.project) == ("Billing", BILLING)

    def test_a_project_the_mac_does_not_know_keeps_its_name(self, desk):
        found = desk.look(desk.files(project="example.org/acme/Website"))
        assert (found.project, found.name, found.tint) == (None, "Website", None)

    def test_the_macs_own_asks_for_no_project(self, desk):
        found = desk.look(desk.files("config set", CHANGE, project=""))
        assert (found.project, found.name, found.tint) == (None, None, None)
        assert found.who == "An agent asks you to sign this as Ada."

    def test_one_that_is_not_here(self, desk):
        for gone in ("0a1b2c3d4e5f", "", "../x"):
            assert desk.look(gone).status == 404

    def test_the_engines_sentences_have_the_apps_marks(self, desk):
        """And nothing else: not a title, the plan's lines, the line for the Mac
        or what the agent wrote."""
        title = "Billing's own"
        asked = desk.files(payload={**PASS, "reason": "It's late.",
                                    "about": {"rule": RULE, "title": title}}, shown=("it's a line",),
                           given=ways(title=title))
        found = to_json(desk.look(asked))
        assert found["title"] == f"Give “{title}” a one-time pass?"
        assert found["reason"] == "It's late." and found["lines"] == ["it's a line"]
        kept = [found.pop(key) for key in ("title", "reason", "lines", "technical", "signing")]
        found["others"]["open"] = [{**way, "line": None} for way in found["others"]["open"]]
        assert kept and rows(desk.look(asked).signs)["Rule"] == title
        said = json.dumps(found, ensure_ascii=False).replace(title, "")
        assert "'" not in said and "’s" in said

    def test_the_task_is_named_where_the_plan_says_whose_it_is(self, desk):
        desk.machine = billing(rows=[row("s1")])
        found = desk.look(desk.files(payload={**PASS, "session": "s1"}, given=ways()))
        assert rows(found.signs)["Task"] == "Round the sums"
        gone = desk.look(desk.files(payload={**PASS, "session": "s9"}, given=ways()))
        assert "Task" not in rows(gone.signs)

    def test_technical_details_have_what_the_sentences_leave_out(self, desk):
        asked = desk.files(given=ways())
        said = rows(desk.look(asked).technical)
        assert {asked.id, "example.org/acme/Billing", RULE, "override"} <= set(said.values())


# -- each command ----------------------------------------------------------------------------


CHANGE = {"key": "commands", "name": "Commands", "values": ["make"], "was": "none",
          "becomes": "one", "typed": ["make"], "warning": "The Mac runs this with your rights.", "projects": 2}
FILE = {"about": {**ON_RULE, "path": "src/letters.py", "covers": "file"}, "reason": "It is made."}
#: A ruling of each way, and of the one that is none.
RULING = {
    "once": ("override", PASS), "file": ("guidelines except", FILE),
    "line": ("guidelines except", {"about": {**FILE["about"], "fingerprint": "0a1b2c3d4e5f"}}),
    "warn": ("guidelines loosen", {"about": {**ON_RULE, "level": "warn"}}),
    "retire": ("guidelines retire", {"about": ON_RULE}),
    "hold": ("guidelines tighten", {"about": {**ON_RULE, "was": "warn", "level": "blocker"}}),
    "hold-warn": ("guidelines tighten", {"about": {**ON_RULE, "was": "off", "level": "warn"}}),
    None: ("guidelines loosen", {"about": {**ON_RULE, "level": "off"}}),
}
RULES = [{"rule": "a.b", "title": "Letters are kept"}, {"rule": "a.c", "title": "Sums are round"}]
#: Each command that files a request, a plan of it, and rows of its table.
COMMANDS = {
    "guidelines add": ({"about": {"rules": RULES}},
                       {"House rules": "“Letters are kept” and “Sums are round”"}),
    "guidelines amend": ({"about": {"new_words": RULES, "more_places": RULES[:1]}},
                         {"New words": "“Letters are kept” and “Sums are round”",
                          "More to look at": "“Letters are kept”"}),
    "guidelines amend, in the user's own words": (
        {"about": {"new_words": RULES[:1], "more_places": [], "own_words": True}},
        {"New words": "“Letters are kept”", "Whose words": "your own"}),
    "guidelines amend, other places": (
        {"about": {"new_words": [], "more_places": [], "own_words": True, "other_places": [
            {**RULES[0], "gone": ["docs/old/**", "old/**"], "come": ["src/new/**"]}]}},
        {"Other places": "“Letters are kept”", "Not there any more": "docs/old/**, old/**",
         "There from now on": "src/new/**"}),
    "guidelines amend, words and places of several": (
        {"about": {"new_words": RULES[:1], "more_places": RULES[1:], "other_places": [
            {**RULES[0], "gone": [], "come": ["a/**"]}, {**RULES[1], "gone": ["b/**"], "come": ["c"]}]}},
        {"New words": "“Letters are kept”", "Not there any more": "“Sums are round”: b/**",
         "There from now on": "“Letters are kept”: a/**; “Sums are round”: c",
         "More to look at": "“Sums are round”"}),
    "oracle web pair": ({"name": None, "ttl": 300}, {
        "Device": "the one that uses the code", "The code works": "once, for 5 minutes"}),
    "oracle web pair, by its name": ({"name": "Ada's iPad", "ttl": 60},
                                     {"Device": "Ada's iPad"}),
    "guidelines adopt": ({"added": {"rules": ["a", "b", "c"]}, "asked": {}}, {"House rules": "3 new"}),
    "guidelines adopt, its layers filled": (
        {"added": {"rules": ["a"], "layers": True},
         "asked": {"layer": ["entities=core/**", "entities=kern/**", "adapters=io/**"]}},
        {"House rules": "1 new", "The layers": (
            "a map of them, filled: entities with core/** and kern/**, adapters with io/**")}),
    "guidelines adopt, its layers empty": (
        {"added": {"rules": ["a"], "layers": True}, "asked": {}},
        {"The layers": "a map of them, to be filled"}),
    "config set": (CHANGE, {"Setting": "Commands", "Until now": "none", "From now on": "one"}),
    "queue add": ({"model": "large", "brief": "Round the sums. Then more."},
                  {"Task": "Round the sums", "Model": "Large"}),
    "queue model": ({"model": "large", "brief": "Round the sums"},
                    {"Task": "Round the sums", "Model": "Large"}),
    "session next": ({"model": "large", "brief": None, "resumes": "s1"},
                     {"Task": "Round the sums", "Model": "Large"}),
    "queue join": ({"entry": "Q1", "joined": ["Q2", "Q3"]}, {"Tasks": "“Import the invoices”, “Send the reminders” and “Round the sums”"}),
    "oracle chain parallel": ({"project": "Billing", "entries": ["Q1", "Q2"], "limit": 2},
                              {"Tasks": "“Import the invoices” and “Send the reminders”",
                               "At the same time": "2 at most"}),
    "oracle start-session": (
        {"name": "billing-look-at-the-slow-report", "model": "fable", "effort": "high"},
        {"Conversation": "Billing look at the slow report", "Model": "Fable", "Effort": "High"}),
    "guidelines signer revoke": ({"name": "Ada", "added": ADDED, "key_id": "k1"},
                                 {"Passkey": "Ada’s, added on 2 December 2026"}),
}


#: A task in the user's own words, as its plan holds it beside what is asked for.
NEW = {"ref": "Send the invoice again", "brief": "Send the invoice again.\nThe one of May.",
       "words": True}


class TestEachCommand:
    @pytest.mark.parametrize("command", COMMANDS)
    def test_it_has_its_words_and_its_table(self, desk, command):
        payload, wanted = COMMANDS[command]
        command, _, _case = command.partition(", ")
        desk.machine = billing(
            entries=[entry("Q1", "BUG_1"), entry("Q2", "IDEA_2"), entry("Q3", "BUG_9")],
            rows=[row("s1")])
        found = desk.look(desk.files(command, payload))
        said = rows(found.signs)
        assert wanted.items() <= said.items(), said
        assert said["Signed by"] == "Ada" and said["Project"] == "Billing"
        assert found.title.endswith("?") and found.title != signoffwords.ANY.title
        assert found.others is None and found.follows is None and found.more == ()
        assert plain(found.title) and plain(found.does)
        (card,) = desk.cards()
        assert plain(card.says) and signoffwords.ANY.card not in card.says

    @pytest.mark.parametrize("command, named, title, does", [
        ("queue model", {"entry": "Q1"}, "Let “Import the invoices” work with {}?",
         "Gives one task {} of its own."),
        ("queue add", {"retry_of": "Q1"}, "Put “Import the invoices” on the line, to work with {}?",
         "Puts one more task on the line, with {} of its own."),
        ("session next", {"resumes": "s1"}, "Go on with “Round the sums”, with {}?",
         "The line goes on with this work, with {} of its own."),
    ])
    @pytest.mark.parametrize("own, said, kind, called", [
        ({"model": "large"}, "Large", "a model", "model"),
        ({"model": None, "effort": "xhigh"}, "extra high effort", "an effort", "effort"),
        ({"model": "large", "effort": "high"}, "Large, high effort", "a model and an effort",
         "model and the effort"),
    ])
    def test_what_a_task_works_with_is_said_whole(
        self, desk, command, named, title, does, own, said, kind, called
    ):
        """The model, the effort, or both: whatever is signed, and nothing that is not."""
        desk.machine = billing(entries=[entry("Q1", "BUG_1")], rows=[row("s1")])
        found = desk.look(desk.files(command, {**named, **own}))
        assert (found.title, found.does) == (title.format(said), does.format(kind))
        told = rows(found.signs)
        assert {name: told.get(name) for name in ("Model", "Effort")} == {
            "Model": "Large" if own["model"] else None,
            "Effort": {"xhigh": "Extra high", "high": "High", None: None}[own.get("effort")]}
        (card,) = desk.cards()
        assert f"sign-off: the {called} for “" in card.says

    @pytest.mark.parametrize("own, said, kind, called", [
        ({}, "the route “No steps at all”", "a route", "the route"),
        ({"effort": "high"}, "high effort and the route “No steps at all”",
         "a route and an effort", "the route and the effort"),
        ({"model": "large", "effort": "high"}, "Large, high effort and the route “No steps at all”",
         "a route, a model and an effort", "the route, the model and the effort"),
    ])
    def test_a_route_is_something_of_its_own(self, desk, own, said, kind, called):
        """A route alone is a thing that is signed, so it is named and never shown as unknown."""
        found = desk.look(desk.files("queue add", {
            **NEW, "methodology": "none", "model": None, **own}))
        assert found.title == f"Put “Send the invoice again” on the line, to work with {said}?"
        assert found.does == f"Puts one more task on the line, with {kind} of its own."
        assert list(rows(found.signs)) == [
            "Task", "Route", *(["Model"] if "model" in own else []),
            *(["Effort"] if own else []), "Project", "Signed by"]
        assert rows(found.signs)["Route"] == "No steps at all"
        (card,) = desk.cards()
        assert f"sign-off: {called} for “Send the invoice again”" in card.says
        assert plain(found.title) and plain(card.says)

    @pytest.mark.parametrize("place, says", [
        ("next", "Next on the line"), ("end", "At the end of the line"),
        ("after Q1", "Behind “Import the invoices”")])
    def test_where_it_is_to_stand_is_signed_too(self, desk, place, says):
        desk.machine = billing(entries=[entry("Q1", "BUG_1")])
        found = desk.look(desk.files("queue add", {**NEW, "model": "large", "place": place}))
        assert [(one.name, one.value) for one in found.signs][:3] == [
            ("Task", "Send the invoice again"), ("Place", says), ("Model", "Large")]

    @pytest.mark.parametrize("place", ["after Q9", "somewhere"])
    def test_a_place_nobody_can_name_leaves_the_lines(self, desk, place):
        """All that a signature covers is shown, so no table leaves a part of it out."""
        found = desk.look(desk.files("queue add", {**NEW, "model": "large", "place": place}))
        assert found.signs == () and found.lines == SHOWN and found.title.endswith("?")

    @pytest.mark.parametrize("label, brief", [
        ("Send the invoice again", "Send the invoice again\nThe one of May, to Acme."),
        ("Send the invoice again 2", "Send the invoice again."),
        ("Send the invoice again, and again…", "Send the invoice again, " + "and again " * 12),
        ("A task of your own", "Look at src/letters.py")])
    def test_a_task_in_the_users_words_goes_by_its_name_on_the_line(self, desk, label, brief):
        """What is signed and what then stands on the line have one name, its number with it."""
        found = desk.look(desk.files("queue add", {
            "ref": label, "brief": brief, "words": True, "model": "large"}))
        assert rows(found.signs)["Task"] == label and f"“{label}”" in found.title
        (card,) = desk.cards()
        assert f"“{label}”" in card.says

    def test_an_id_is_no_name_even_with_the_users_words(self, desk):
        found = desk.look(desk.files("queue add", {
            "ref": "BUG_404", "brief": "Round the sums", "words": True, "model": "large"}))
        assert rows(found.signs)["Task"] == "Round the sums"

    def test_what_was_signed_before_reads_as_it_did(self, desk):
        """Without a word of a route, a place or the user's own words, as every plan was."""
        found = desk.look(desk.files("queue add", {
            "ref": "Tidy up", "brief": "x" * 200, "model": "large"}))
        assert found.signs == () and found.title == "Put a new task on the line, to work with Large?"
        found = desk.look(desk.files("queue add", {
            "ref": "Tidy up", "brief": "Round the sums", "model": "large", "effort": "high"}))
        assert [(one.name, one.value) for one in found.signs] == [
            ("Task", "Round the sums"), ("Model", "Large"), ("Effort", "High"),
            ("Project", "Billing"), ("Signed by", "Ada")]

    def test_every_task_done_with_it_is_named(self, desk):
        """One signature is for all of them, so no word here speaks of one alone."""
        desk.machine = billing(entries=[entry(f"Q{n}", ref) for n, ref in enumerate(
            ("BUG_1", "IDEA_2", "BUG_9"), 1)])
        joined = [{"entry": "Q2", "ref": "IDEA_2"}, {"entry": "Q3", "ref": "BUG_9"},
                  {"entry": "Q8", "ref": "BUG_8", "brief": "Print the labels. By name."}]
        plan = {"entry": "Q1", "model": "large", "effort": "high", "joined": joined}
        found = desk.look(desk.files("queue model", plan))
        assert found.title == (
            "Let “Import the invoices” and 3 more tasks work with Large, high effort?")
        assert found.does == "Gives 4 tasks, done as one, a model and an effort of their own."
        told = rows(found.signs)
        assert told["Tasks"] == ("“Import the invoices”, “Send the reminders”, “Round the sums” "
                                 "and “Print the labels”")
        assert "Task" not in told
        (card,) = desk.cards()
        assert "for “Import the invoices” and 3 more tasks." in card.says

    def test_one_of_them_without_a_name_leaves_the_lines(self, desk):
        desk.machine = billing(entries=[entry("Q1", "BUG_1")])
        joined = [{"entry": "Q8", "ref": "BUG_8"}]
        found = desk.look(desk.files("queue model", {
            "entry": "Q1", "model": "large", "joined": joined}))
        assert found.signs == () and found.lines == SHOWN
        assert found.title == "Let 2 tasks work with Large?"

    def test_every_ruling_the_engine_knows_has_its_words(self):
        assert set(routes.DEEDS) == set(signoffwords.RULINGS)

    @pytest.mark.parametrize("level, title, row", [
        ("blocker", "stop the work", "they stop the work"),
        ("warn", "warn again", "they warn again and stop nothing")])
    def test_the_layers_that_hold_again(self, desk, level, title, row):
        found = desk.look(desk.files("guidelines tighten", {
            "about": {"map": "layers", "was": "off", "level": level}}))
        assert found.title == f"Make all the rules about which layer may use which {title}?"
        assert rows(found.signs)["From now on"] == row

    def test_one_more_device_says_what_it_can_do_and_holds_no_code(self, desk):
        found = desk.look(desk.files("oracle web pair", {"name": None, "ttl": 300}, project=""))
        assert (found.title, found.does) == ("Trust one more device?", (
            "Makes a link and a code, which work once, for 5 minutes. The device that uses them "
            "can then read every project and talk to its agents."))
        assert found.signing.line == "invariant oracle web pair"

    @pytest.mark.parametrize(("words", "does"), [
        (None, "Its agent does nothing before you write to it."),
        ("Look at it.\n\nThen say why.", "Its agent begins with the message below.")])
    def test_a_new_conversation_goes_by_its_name_and_shows_its_first_message(
            self, desk, words, does):
        """ADR-045 I26D: whole, since all of it is signed."""
        found = desk.look(desk.files("oracle start-session", {
            "name": "billing-look-at-the-slow-report", "model": "fable", "effort": "high",
            **({"words": words} if words else {})}))
        assert found.title == "Open “Billing look at the slow report” with Fable, high effort?"
        assert found.does == f"Opens it on the Mac, in the project’s main folder. {does}"
        assert rows(found.signs).get("First message") == words
        assert [one.name for one in found.signs] == [
            "Conversation", "Model", "Effort", *(["First message"] if words else []), "Project",
            "Signed by"]
        (card,) = desk.cards()
        assert card.says == ("Billing asks for your sign-off: a new conversation, “Billing look "
                             "at the slow report”, with Fable, high effort.")
        assert old_words([found.title, found.does, card.says, *rows(found.signs)]) == []

    @pytest.mark.parametrize("name", [None, "", "BUG_12/x.py"])
    def test_one_without_a_name_to_say_shows_its_lines(self, desk, name):
        found = desk.look(desk.files("oracle start-session", {
            "name": name, "model": "fable", "effort": "high"}))
        assert found.signs == () and found.lines == SHOWN
        assert found.title == "Open a new conversation?"

    def test_without_a_passkey_it_is_opened_at_the_mac(self, desk):
        desk.rp_id = None
        found = desk.look(desk.files("oracle start-session",
                                     COMMANDS["oracle start-session"][0]))
        assert found.signing.why_not.endswith(
            "Without a passkey a conversation is opened at the Mac.")
        assert found.signing.line == signoffwords.NO_LINE

    def test_every_command_todays_page_words_is_known_here(self):
        assert set(panel._RULINGS) <= set(signoffwords.COMMANDS)

    def test_a_command_nobody_knows_shows_its_lines_and_no_table(self, desk):
        asked = desk.files("something new", {"x": 1}, shown=("a line", "  another"))
        found = desk.look(asked)
        assert found.signs == () and found.lines == ("a line", "  another")
        assert found.does == "Writes what the lines below show, and nothing else."
        assert desk.cards()[0].says == (
            "Billing asks for your sign-off: something only you can allow.")

    @pytest.mark.parametrize("about", [{}, {"rule": RULE}, {"rule": RULE, "title": ""}])
    @pytest.mark.parametrize("command", ["guidelines except", "guidelines loosen",
                                         "guidelines retire", "override"])
    def test_a_rule_the_plan_does_not_name_shows_its_lines_and_no_table(
        self, desk, command, about
    ):
        """Its id is no word, and the ways beside it are no witness of what it is."""
        found = desk.look(desk.files(command, {"about": about}, given=ways()))
        assert found.signs == () and found.lines == SHOWN
        assert found.title == signoffwords.ANY.title and TITLE not in desk.cards()[0].says

    @pytest.mark.parametrize("command", ["guidelines add", "guidelines amend", "config set",
                                         "guidelines signer revoke", "queue join",
                                         "oracle chain parallel", "queue model",
                                         "oracle web pair", "oracle start-session"])
    def test_a_plan_that_does_not_hold_its_target_shows_its_lines(self, desk, command):
        payload = {"entry": "Q9", "entries": ["Q9"]}
        found = desk.look(desk.files(command, payload))
        assert found.signs == () and found.lines == SHOWN and found.title.endswith("?")

    @pytest.mark.parametrize("way, title, row", [
        ("line", f"Give one exact text in one file a standing pass from “{TITLE}”?",
         ("Pass", "standing, for one exact text in src/letters.py")),
        ("file", f"Give one file a standing pass from “{TITLE}”?",
         ("Pass", "standing, for src/letters.py")),
        ("warn", f"Make “{TITLE}” only warn?",
         ("From now on", "it warns and stops nothing")),
        ("retire", f"Remove “{TITLE}”?",
         ("From now on", "it is no house rule any more")),
        ("hold", f"Make “{TITLE}” stop the work?", ("From now on", "it stops the work")),
        ("hold-warn", f"Make “{TITLE}” warn again?",
         ("From now on", "it warns again and stops nothing")),
    ])
    def test_each_way_has_its_title_and_what_is_signed(self, desk, way, title, row):
        # What makes a rule hold again is no way past a block, so none stands beside it.
        given = None if way.startswith("hold") else ways(way)
        found = desk.look(desk.files(*RULING[way], given=given))
        assert found.title == title and plain(found.does)
        assert rows(found.signs)["Rule"] == TITLE and rows(found.signs)[row[0]] == row[1]

    def test_a_rule_that_is_switched_off_is_not_said_to_warn(self, desk):
        """No way of its case is spelled like that, so the request names none."""
        found = desk.look(desk.files(*RULING[None], given=ways(None)))
        assert found.title == f"Switch “{TITLE}” off?"
        assert rows(found.signs)["From now on"] == "it is switched off"
        assert "warn" in {way.id for way in found.others.open}

    def test_a_ruling_says_why_in_the_words_it_is_written_with(self, desk):
        assert desk.look(desk.files(*RULING["file"])).reason == "It is made."
        assert desk.look(desk.files(*RULING["line"])).reason is None

    def test_a_setting_that_can_go_wrong_warns(self, desk):
        assert desk.look(desk.files("config set", CHANGE)).warning == CHANGE["warning"]

    def test_a_setting_says_where_it_holds(self, desk):
        """Its plan names no project, since others may read it: the request does,
        which stays on this Mac."""
        def of(*names):
            parts = [Part.of(name, "invariant.yaml", "a", "b") for name in names]
            return rows(desk.look(desk.files("config set", CHANGE, project="", parts=parts)).signs)

        said = of("example.org/acme/Billing", "Website")
        assert said["Where"] == "Billing and Website" and "Project" not in said
        assert of("this Mac")["Where"] == "this Mac"
        assert of("a", "b", "c", "d", "e")["Where"] == "a, b, c and 2 more"


class TestTheRealCommand:
    """``queue add --sign`` as it is typed, up to the task's launch, over one signing home."""

    def test_what_it_files_is_what_the_card_shows_and_what_then_holds(
            self, desk, project, tmp_path, monkeypatch, capsys):  # noqa: F811
        monkeypatch.setattr(cli, "_signing_clock", lambda: desk.now)
        monkeypatch.setattr(cli, "_signing_sleep", lambda seconds: setattr(
            desk, "now", desk.now + seconds))
        words = tmp_path / "words.txt"
        words.write_text("Send the invoice again.\nThe one of May.")

        def adds() -> dict:
            capsys.readouterr()
            cli.main(["--json", "queue", "add", "--brief-file", str(words), "--next",
                      "--methodology", "none", "--sign", "--by", "Ada"])
            return json.loads(capsys.readouterr().out)

        cli.main(["queue", "add", "Send the invoice again"])
        filed = adds()
        assert filed["refused"] == "not signed yet"
        found = desk.look(filed["request"])
        assert found.warning == "Nothing checks the work before it lands."
        assert found.title == ("Put “Send the invoice again 2” on the line, to work with the route "
                               "“No steps at all”?")
        said = rows(found.signs)
        assert (said["Task"], said["Place"], said["Route"]) == (
            "Send the invoice again 2", "Next on the line", "No steps at all")
        # The words themselves are signed whole.
        assert [line.strip().removeprefix("brief: ") for line in found.lines][1:3] == [
            "Send the invoice again.", "The one of May."]
        assert desk.sign(filed["request"]).state == "signed"
        written = adds()
        assert written["written"] and written["entry"]["ref"] == said["Task"]
        chosen = cli._queue_at(project).launch_model(written["entry"]["id"])
        assert (chosen.route, chosen.note) == ("none", None)


# -- the other ways through ---------------------------------------------------------------------


class TestTheOtherWays:
    def test_each_way_but_the_one_asked_for_in_the_engines_words(self, desk):
        given = ways()
        found = desk.look(desk.files(given=given))
        offered = {way["id"]: way for way in given["offers"]}
        assert [way.id for way in found.others.open] == [
            id_ for id_ in offered if id_ != "once"]
        assert found.others.open[0].id == "fix"
        for way in found.others.open:
            same = offered[way.id]
            assert (way.title, way.does, way.reach, way.skips, way.recorded, way.undo, way.good,
                    way.cost, way.note, way.recommended, way.at_mac) == tuple(
                typeset(same[key]) if isinstance(same[key], str) else same[key] for key in (
                    "title", "does", "reach", "skips", "recorded", "undo", "good", "cost", "note",
                    "recommended", "at_mac"))
            assert way.line == (
                signoffwords.placed(same["command"], None, routes.for_task) if way.at_mac else None)
        assert [(w.title, w.why) for w in found.others.withheld] == [
            (typeset(w["title"]), typeset(w["why"])) for w in given["withheld"]]

    def test_the_fix_says_who_does_it_and_every_other_when_it_is_right(self, desk):
        found = {way.id: way for way in desk.look(desk.files(given=ways())).others.open}
        assert found["fix"].when == "The agent fixes it. You sign nothing."
        assert found["fix"].recommended and found["fix"].follows is None
        assert found["file"].when.startswith("Right when ")
        assert found["file"].follows.says

    def test_what_comes_after_the_button_says_who_goes_on(self, desk):
        found = {way.id: way.then for way in desk.look(desk.files(given=ways())).others.open}
        assert found["file"] == ("This declines the request above. The agent then asks you to sign "
                                 "this one.")
        assert found["fix"] == "This declines the request above. The agent then fixes it."
        assert found["force"] == "Once it has run, decline the request above."
        free = ways("file", shape="a finding")
        found = {way.id: way.then for way in desk.look(desk.files(
            *RULING["file"], given=free)).others.open}
        assert found["once"] == "This declines the request above. The agent then does this itself."

    def test_asking_for_another_writes_nothing_and_reaches_the_command(self, desk):
        asked = desk.files(given=ways())
        found = desk.decline(asked, "It is only this file.", "file")
        assert found.state == "declined" and found.ask is None and found.others is None
        assert found.said.way == "Give this file a standing pass"
        assert found.said.note == "It is only this file."
        assert found.said.says == ("The agent will send you a new request.",)
        # What the waiting command reads: the note, the way, and the line it runs.
        told = desk.kept.declined(asked.id)
        assert told.note == "It is only this file." and told.route["id"] == "file"
        assert told.route["command"].startswith("invariant guidelines except")
        assert desk.kept.signature(asked.id) is None
        assert not (home.invariant_home() / LOG_NAME).exists()

    def test_only_a_way_the_user_signs_sends_a_new_request(self, desk):
        said = desk.decline(desk.files(given=ways()), None, "fix").said
        assert said.says == ("The agent fixes it now. You need do nothing more.",)
        free = desk.files(*RULING["file"], given=ways("file", shape="a finding"))
        assert desk.decline(free, None, "once").said.says == (
            "The agent does this now. You need do nothing more.",)

    @pytest.mark.parametrize("way", ["force", "once", "nothing"])
    def test_one_that_is_not_to_be_asked_for_here_is_refused(self, desk, way):
        """Only at the Mac, the one it asks for already, and one that is not there."""
        asked = desk.files(given=ways())
        assert desk.decline(asked, None, way).status == 400
        assert desk.look(asked).state == "open"

    def test_a_request_with_no_ways_takes_none(self, desk):
        asked = desk.files("queue add", COMMANDS["queue add"][0])
        assert desk.decline(asked, None, "fix").status == 400


# -- the answers ----------------------------------------------------------------------------------


class TestTheAnswer:
    def test_signed(self, desk):
        asked = desk.files(given=ways())
        found = desk.sign(asked)
        assert found.state == "signed" and found.ask is None and found.others is None
        assert (found.said.over, found.said.title) == ("Signed as Ada", "A one-time pass")
        assert found.said.says == (
            "What you signed is written now, and the agent carries on. You need do nothing more.",
            "Once the work has landed it is named under Inspections.")
        assert rows(found.said.facts) == {"Rule": TITLE, "Project": "Billing"}
        # What was kept is the signature the waiting command verifies.
        kept, _at = desk.kept.signature(asked.id)
        assert isinstance(kept, Assertion) and kept.key_id == desk.keys["Ada"].key_id
        assert desk.look(asked) == found

    def test_a_signature_from_another_device_is_seen(self, desk):
        asked = desk.files(given=ways())
        desk.sign(asked, device="Ada's iPad")
        assert desk.look(asked).state == "signed"
        assert [len(d.keys) for d in desk.store.devices()] == [0, 1]

    def test_declined_with_a_note_and_without_one(self, desk):
        with_note = desk.decline(desk.files(given=ways()), "Fix it first.")
        assert (with_note.said.over, with_note.said.title, with_note.said.note) == (
            "Nothing was written", "Declined", "Fix it first.")
        assert with_note.said.says[0].startswith("The agent reads your note and goes on from there.")
        bare = desk.decline(desk.files("queue add", {"model": "large"}))
        assert bare.said.note is None and bare.said.way is None
        assert bare.said.says[0].startswith("The agent learns of it and goes on from there.")

    def test_ended_with_no_answer(self, desk):
        asked = desk.files(given=ways())
        desk.now += 24 * 3600 + 1
        found = desk.look(asked)
        assert found.state == "ended" and found.ask is None and not found.signing.can
        assert (found.said.over, found.said.title) == ("Nothing was written", "It has ended")

    @pytest.mark.parametrize("answer", ["signed", "declined", "ended"])
    def test_an_answer_is_given_once(self, desk, answer):
        asked = desk.files(given=ways())
        sent = desk.given(desk.look(asked).ask)
        if answer == "signed":
            desk.ask(contract.POST_SIGN, sent)
        elif answer == "declined":
            desk.decline(asked)
        else:
            desk.now += 24 * 3600 + 1
        assert desk.ask(contract.POST_SIGN, sent).status == 409
        assert desk.decline(asked, "no").status == 409
        assert desk.look(asked).state == answer

    def test_a_signature_that_does_not_hold_leaves_it_open(self, desk):
        asked, other = desk.files(given=ways()), desk.files("queue add", {"model": "large"})
        wrong = dataclasses.replace(desk.given(desk.look(other).ask), request=asked.id)
        answer = desk.ask(contract.POST_SIGN, wrong)
        assert (answer.status, answer.sentence) == (
            409, "This passkey did not fit. Nothing was signed. Try again.")
        assert desk.look(asked).state == "open"
        assert all(d.keys == () for d in desk.store.devices())

    def test_a_note_that_is_too_long_is_refused(self, desk):
        asked = desk.files(given=ways())
        assert desk.decline(asked, "x" * 281).status == 400
        assert desk.look(asked).state == "open"

    def test_one_that_is_not_here_takes_no_answer(self, desk):
        gone = SimpleNamespace(id="0a1b2c3d4e5f")
        sent = contract.Signature("0a1b2c3d4e5f", "k", "a", "c", "s")
        assert desk.decline(gone).status == 404
        assert desk.ask(contract.POST_SIGN, sent).status == 404

    def test_a_device_that_cannot_be_noted_costs_the_signature_nothing(self, desk, monkeypatch):
        def broken(*_):
            raise StateError("no")

        monkeypatch.setattr(desk.store, "keep_key", broken)
        assert desk.sign(desk.files(given=ways())).state == "signed"


# -- where this page cannot sign --------------------------------------------------------------------


class TestWhereItCannotBeSigned:
    def test_without_a_secure_connection_a_no_works_and_a_yes_does_not(self, desk):
        asked = desk.files(given=ways())
        sent = desk.given(desk.look(asked).ask)
        desk.rp_id = None
        found = desk.look(asked)
        assert found.ask is None and not found.signing.can
        assert found.signing.why_not == (
            "This page has no secure connection, so it cannot ask for your passkey.")
        assert desk.ask(contract.POST_SIGN, sent).status == 409
        assert desk.look(asked).state == "open"
        assert desk.decline(asked, None, "file").state == "declined"

    def test_over_plain_http_itself(self, desk):
        app = make(desk.store, desk.contribution.routes)
        device = desk.store.redeem(desk.store.issue("another").code)[1]
        asked = desk.files(given=ways())
        sent = dataclasses.asdict(desk.given(desk.look(asked).ask))
        assert app.handle(post("/api/v1/signing/sign", device, sent)).status == 409
        seen = app.handle(request(f"/api/v1/signing/request?id={asked.id}", device))
        assert json.loads(seen.body)["data"]["state"] == "open"
        said = app.handle(post("/api/v1/signing/decline", device,
                               {"request": asked.id, "note": "Not now.", "way": None}))
        assert said.status == 200 and json.loads(said.body)["data"]["state"] == "declined"

    def test_with_no_passkey_of_whom_it_asks(self, desk):
        asked = desk.files(given=ways())
        desk.signers.clear()
        desk.registers("Bea")
        found = desk.look(asked)
        assert found.ask is None and found.signing.why_not == (
            "No passkey that signs as Ada is registered for this page.")

    def test_under_another_name_than_the_requests(self, desk):
        found = desk.look(desk.files(given=ways(), rp_id="old.example.ts.net"))
        assert found.ask is None and "another address" in found.signing.why_not

    def test_the_line_is_the_same_ruling_at_a_terminal(self, desk):
        line = desk.look(desk.files(given=ways())).signing.line
        assert line == ("cd <the project’s folder> && invariant override "
                        f"{RULE} --by Ada --reason 'The letters go out tonight.'")
        line = desk.look(desk.files(*RULING["warn"], given=ways("warn"))).signing.line
        assert "\n" not in line and "--level warn --by Ada" in line and "--json" not in line

    @pytest.mark.parametrize("command, line", [
        ("guidelines add", ("cd <the project’s folder> && invariant guidelines add "
                            "<file with the rules> --by Ada --reason <why>")),
        ("config set", "invariant config set commands make --project <the project> --by Ada --reason <why>"),
        ("queue join", "invariant queue join Q1 Q2 Q3 --project <the project>"),
        ("guidelines adopt", "cd <the project’s folder> && invariant guidelines adopt"),
        ("guidelines signer revoke", "invariant guidelines signer revoke -- k1"),
        ("oracle chain parallel",
         "invariant oracle chain parallel Billing --entries Q1,Q2 --limit 2"),
        ("something new", "invariant oracle status"),
    ])
    def test_without_ways_it_is_the_commands(self, desk, command, line):
        payload = COMMANDS.get(command, ({}, {}))[0]
        assert desk.look(desk.files(command, payload)).signing.line == line

    @pytest.mark.parametrize("command", ["queue add", "queue model", "session next"])
    def test_what_a_task_works_with_is_signed_with_a_passkey_wherever_it_is(self, desk, command):
        desk.rp_id = None
        found = desk.look(desk.files(command, {"model": "large"}))
        assert found.signing.why_not.endswith("What a task works with is allowed with a passkey alone.")
        assert found.signing.line == "invariant oracle status"

    @pytest.mark.parametrize("own, alone", [({}, False), ({"model": "large"}, True)])
    def test_a_route_takes_a_typed_yes_too_so_that_is_not_denied(self, desk, own, alone):
        desk.rp_id = None
        why = desk.look(desk.files("queue add", {**NEW, "methodology": "none", **own})
                        ).signing.why_not
        assert ("with a passkey alone" in why) is alone
        assert alone or why.endswith("so no line at the Mac does the same.")


# -- the cards ------------------------------------------------------------------------------------------


class TestTheCards:
    def test_a_request_is_the_first_card_and_opens_its_screen(self, desk):
        asked = desk.files(given=ways())
        (card,) = desk.cards()
        assert card.kind == "signature" and slots.PLACES[card.kind].rank == 1
        assert card.says == f"Billing asks for your sign-off: a one-time pass for “{TITLE}”."
        assert (card.project, card.name, card.tint, card.since) == (BILLING, "Billing", 0, AT)
        assert card.action.words == "Look at it"
        assert card.action.opens == Opens("screen", "signoff", {"id": asked.id})
        assert "signoff" in desk.contribution.screens and card.session is None

    def test_an_answered_one_has_none(self, desk):
        desk.sign(desk.files(given=ways()))
        desk.decline(desk.files("queue add", {"model": "large"}))
        assert desk.cards() == ()

    def test_one_the_user_is_looking_at_already_has_none(self, desk):
        desk.registers("Ada", "second")
        begun = desk.ask(contract.POST_REMOVE, contract.Removing(desk.keys["second"].key_id))
        assert begun.state == "asks" and desk.cards() == ()
        assert desk.look(begun.ask.request).state == "open"

    def test_the_settings_own_runs_stay_without_a_card(self, desk):
        """Both features begin runs, and neither takes the other's word away."""
        page = SigningPage(desk.kept, list, lambda: desk.now)
        page.looked_at = {"a settings run"}.__contains__
        signoff_wiring.signoff_page(signoffs, signing=page, devices=desk.store,
                                    audit=lambda _line: None, clock=lambda: desk.now,
                                    reads=desk.machine.read, registered=tuple)
        assert page.looked_at("a settings run") and not page.looked_at("another")

    def test_requests_that_cannot_be_read_are_said(self, desk, monkeypatch):
        def broken(_now):
            raise StateError("no")

        monkeypatch.setattr(desk.kept, "open_requests", broken)
        (card,) = desk.cards()
        assert (card.kind, card.says, card.where) == (
            "problem", "The sign-offs asked of you cannot be read.", "Look at it on the Mac.")

    def test_a_passkey_that_waits_is_one_and_opens_who_can_sign(self, desk):
        pending = waiting(desk).pending
        (card,) = desk.cards()
        assert (card.kind, card.says) == ("signature", "A new device wants to sign as Ada.")
        assert card.action.opens == Opens("screen", "signers", {})
        assert card.project is None and card.since == desk.now and pending in card.key

    def test_one_nobody_can_say_yes_to_is_none(self, desk):
        waiting(desk, name="Bea")
        assert desk.cards() == ()

    def test_two_projects_ask_in_their_own_names(self, desk):
        web = "/work/web/.git"
        desk.machine = Machine(state(), state(key=web, name="Website", root="/work/web"))
        desk.files(given=ways())
        desk.now += 1
        desk.files("queue add", {"model": "large"}, project="example.org/acme/Website")
        assert [(c.name, c.tint) for c in desk.cards()] == [("Billing", 0), ("Website", 1)]


# -- who can sign ------------------------------------------------------------------------------------------


class TestWhoCanSign:
    def test_each_passkey_by_its_signer_and_its_devices(self, desk):
        found = desk.ask(contract.GET_SIGNERS)
        assert found.says == "No calls for you here, and nothing changes by itself."
        assert (found.here.can, found.here.why_not, found.here.has) == (True, None, False)
        (key,) = found.keys
        assert (key.name, key.devices, key.here, key.added, key.last) == (
            "Ada", (), False, "2 December", None)
        desk.sign(desk.files(given=ways()))
        desk.now += 60
        found = desk.ask(contract.GET_SIGNERS)
        assert found.here.has and found.keys[0].devices == ("Ada's iPhone",)
        assert found.keys[0].here and found.keys[0].last == NOW
        other = desk.ask(contract.GET_SIGNERS, device="Ada's iPad")
        assert not other.here.has and not other.keys[0].here

    def test_a_shared_passkey_names_every_device_that_used_it(self, desk):
        desk.sign(desk.files(given=ways()))
        desk.now += 60
        desk.sign(desk.files("queue add", {"model": "large"}), device="Ada's iPad")
        (key,) = desk.ask(contract.GET_SIGNERS).keys
        assert set(key.devices) == {"Ada's iPhone", "Ada's iPad"} and key.last == NOW + 60

    def test_a_day_of_another_year_says_which(self, desk):
        assert signoffwords.day("2025-01-09", NOW) == "9 January 2025"
        assert signoffwords.day("some day", NOW) == "some day"

    def test_the_key_itself_is_under_technical_details_alone(self, desk):
        found = desk.ask(contract.GET_SIGNERS)
        key_id = desk.keys["Ada"].key_id
        assert any(key_id in one.value for one in found.technical)
        assert any("guidelines signer revoke" in one.value for one in found.technical)
        shown = [found.says, *(k.name for k in found.keys), *(k.added for k in found.keys)]
        assert key_id not in " ".join(shown)

    def test_with_nobody_who_can_sign_it_says_how_to_begin(self, desk):
        home.user_config_path().write_text("version: 1\n")
        found = desk.ask(contract.GET_SIGNERS)
        assert found.keys == () and found.says == (
            "No device can sign yet. Make a passkey on this one to begin.")

    def test_a_new_one_waits_and_says_whose_it_is(self, desk):
        new = waiting(desk)
        found = desk.ask(contract.GET_SIGNERS)
        assert found.says == ("One device waits for your yes. Everything else here stays as it is "
                              "until you change it.")
        assert found.waiting == (new,)
        assert (new.name, new.device, new.at) == ("Ada", "Ada's iPad", desk.now)
        assert new.ask.request == new.pending and new.ask.keys == (desk.keys["Ada"].key_id,)
        assert new.line == f"invariant guidelines signer add {new.pending}"
        waiting(desk, called="newer")
        assert desk.ask(contract.GET_SIGNERS).says.startswith("2 devices wait for your yes.")
        # It signs nothing meanwhile, and its device is not told that it can.
        assert not desk.ask(contract.GET_SIGNERS, device="Ada's iPad").here.has

    def test_the_first_of_a_name_is_added_at_the_mac(self, desk):
        new = waiting(desk, name="Bea")
        assert new.ask is None and "signer add" in new.line

    def test_approving_it_lets_it_sign(self, desk):
        new = waiting(desk)
        found = desk.ask(contract.POST_APPROVE, desk.given(new.ask))
        assert found.waiting == () and len(found.keys) == 2
        assert [k.devices for k in found.keys] == [("Ada's iPhone",), ("Ada's iPad",)]
        assert desk.ask(contract.GET_SIGNERS, device="Ada's iPad").here.has
        assert desk.audit[-1]["event"] == "signer-approved"

    def test_only_a_passkey_of_that_name_approves_it(self, desk):
        desk.registers("Bea")
        new = waiting(desk)
        answer = desk.ask(contract.POST_APPROVE, desk.given(new.ask, "Bea"))
        assert (answer.status, answer.sentence) == (
            409, "This passkey did not fit. Nothing was signed. Try again.")
        assert len(desk.ask(contract.GET_SIGNERS).waiting) == 1

    def test_it_is_not_mine_ends_the_key(self, desk):
        new = waiting(desk)
        found = desk.ask(contract.POST_REFUSE, contract.Refusing(new.pending))
        assert found.waiting == () and desk.kept.registrations() == [] and desk.cards() == ()
        line = desk.audit[-1]
        assert (line["event"], line["device_name"], line["name"], line["pending"]) == (
            "signer-refused", "Ada's iPhone", "Ada", new.pending)
        assert desk.ask(contract.POST_APPROVE, desk.given(new.ask)).status == 404
        assert desk.ask(contract.POST_REFUSE, contract.Refusing(new.pending)).status == 404

    def test_refusing_needs_no_passkey_and_no_secure_connection(self, desk):
        new = waiting(desk)
        desk.rp_id = None
        found = desk.ask(contract.GET_SIGNERS)
        assert found.waiting[0].ask is None and not found.here.can
        assert found.here.why_not == (
            "This page has no secure connection, so no passkey can be made here.")
        assert desk.ask(contract.POST_REFUSE, contract.Refusing(new.pending)).waiting == ()

    def test_an_audit_that_cannot_be_written_undoes_nothing(self, desk):
        new = waiting(desk)

        def broken(_line):
            raise StateError("no")

        page = signoff_wiring.signoff_page(
            signoffs, signing=desk.page, devices=desk.store, audit=broken,
            clock=lambda: desk.now, reads=desk.machine.read, registered=tuple)
        assert page.keys.refuse(new.pending, desk.devices["Ada's iPhone"])
        assert desk.kept.registrations() == []

    def test_making_one_needs_a_name_and_a_challenge_that_still_holds(self, desk):
        begun = desk.ask(contract.POST_BEGIN)
        assert begun.expires == desk.now + 300 and begun.rp_id == RP_ID
        made, client = Authenticator().create(unb64url(begun.challenge))
        sent = contract.Made(begun.challenge_id, " ", b64url(made), b64url(client))
        assert desk.ask(contract.POST_ADD, sent).sentence == (
            "Type your name, in at most 64 letters.")
        desk.now += 301
        assert desk.ask(contract.POST_ADD, dataclasses.replace(sent, name="Ada")).status == 409
        assert desk.kept.registrations() == []

    def test_none_is_made_or_approved_without_a_secure_connection(self, desk):
        new = waiting(desk)
        sent = desk.given(new.ask)
        desk.rp_id = None
        assert desk.ask(contract.POST_BEGIN).status == 409
        assert desk.ask(contract.POST_ADD, contract.Made("0a1b2c3d4e5f", "Ada", "a", "c")
                        ).status == 409
        assert desk.ask(contract.POST_APPROVE, sent).status == 409


# -- one removed on the word of another -----------------------------------------------------------------------


class TestRemoving:
    @pytest.fixture
    def two(self, tmp_path, monkeypatch):
        desk = Desk(tmp_path, monkeypatch)
        desk.registers("Ada", "lost")
        return desk

    def begin(self, desk, called="lost", **more):
        return desk.ask(contract.POST_REMOVE, contract.Removing(desk.keys[called].key_id), **more)

    def test_the_one_that_stays_signs_and_the_other_signs_nothing_more(self, two):
        begun = self.begin(two)
        assert begun.state == "asks" and begun.says == "It waits for your passkey."
        assert begun.ask.keys == (two.keys["Ada"].key_id,)
        assert two.ask(contract.GET_REMOVAL, turn=begun.turn) == begun
        two.ask(contract.POST_REMOVAL_SIGN, two.given(begun.ask))
        done = two.ask(contract.GET_REMOVAL, turn=begun.turn)
        assert (done.state, done.says, done.holds) == (
            "done", "It can sign nothing any more.", "What it signed before stays signed.")
        config = home.load_user_config()
        assert [s.key_id for s in home.signers_of(config)] == [two.keys["Ada"].key_id]
        assert list(home.revoked_of(config)) == [two.keys["lost"].key_id]
        (record,) = [r for found in RulingLog(home.invariant_home() / LOG_NAME).records()
                     .by_id.values() for r in found]
        assert record["plan"]["command"] == "guidelines signer revoke"
        assert [line["event"] for line in two.audit] == [
            "signer-removal-begun", "signer-removal-over"]
        assert len(two.ask(contract.GET_SIGNERS).keys) == 1

    def test_the_one_that_goes_cannot_sign_for_it(self, two):
        begun = self.begin(two)
        answer = two.ask(contract.POST_REMOVAL_SIGN, two.given(begun.ask, "lost"))
        assert answer.status == 409
        assert two.ask(contract.GET_REMOVAL, turn=begun.turn).state == "asks"

    def test_the_last_one_is_not_removed_here(self, desk):
        answer = self.begin(desk, "Ada")
        assert (answer.status, answer.sentence) == (409, (
            "This is the last passkey that can sign here. Without one nothing could be signed, so "
            "it is removed at the Mac alone."))
        assert desk.runs == []

    def test_one_bound_to_another_address_does_not_count_as_staying(self, desk):
        desk.registers("Ada", "old", rp_id="old.example.ts.net")
        assert self.begin(desk, "Ada").status == 409
        assert self.begin(desk, "old").state == "asks"

    def test_another_signer_is_asked_where_the_name_has_no_other(self, desk):
        desk.registers("Bea")
        assert self.begin(desk, "Ada").ask.keys == (desk.keys["Bea"].key_id,)

    def test_a_second_tap_begins_nothing(self, two):
        begun = self.begin(two)
        assert self.begin(two) == begun and len(two.runs) == 1

    def test_one_at_a_time_for_a_device(self, two):
        two.registers("Ada", "third")
        self.begin(two)
        assert self.begin(two, "third").status == 409
        assert self.begin(two, "third", device="Ada's iPad").state == "asks"

    def test_going_back_writes_nothing_and_the_next_can_begin(self, two):
        begun = self.begin(two)
        gone = two.ask(contract.POST_REMOVAL_STOP, contract.Stopping(begun.turn))
        assert (gone.state, gone.says) == ("not_done", "You went back. Nothing was changed.")
        assert len(home.signers_of(home.load_user_config())) == 2
        again = self.begin(two)
        assert again.state == "asks" and again.turn != begun.turn
        two.ask(contract.POST_REMOVAL_SIGN, two.given(again.ask))
        assert two.ask(contract.GET_REMOVAL, turn=again.turn).state == "done"

    def test_nobody_signs_in_time(self, two):
        begun = self.begin(two)
        two.now += 181
        two.ask(contract.GET_REMOVAL, turn=begun.turn)
        late = two.ask(contract.GET_REMOVAL, turn=begun.turn)
        assert (late.state, late.says) == ("not_done", "Nobody signed in time. Nothing was changed.")

    def test_another_device_neither_sees_nor_signs_nor_ends_it(self, two):
        begun = self.begin(two)
        pad = {"device": "Ada's iPad"}
        assert two.ask(contract.GET_REMOVAL, turn=begun.turn, **pad).status == 404
        assert two.ask(contract.POST_REMOVAL_STOP, contract.Stopping(begun.turn), **pad
                       ).status == 404
        assert two.ask(contract.POST_REMOVAL_SIGN, two.given(begun.ask), **pad).status == 409

    def test_what_is_not_there_and_what_has_no_connection(self, two):
        assert two.ask(contract.POST_REMOVE, contract.Removing("none")).status == 404
        begun = self.begin(two)
        two.rp_id = None
        assert two.ask(contract.POST_REMOVAL_SIGN, two.given(begun.ask)).status == 409
        assert self.begin(two).status == 409

    def test_the_command_that_fails_says_so_in_plain_words(self, two):
        path = home.user_config_path()
        path.write_text("# mine\n" + path.read_text())
        found = self.begin(two)
        assert found.state == "not_done" and found.steps == ()
        assert found.says == ("Your own settings file holds notes of yours, which would be lost. "
                              "Remove it at the Mac.")

    def test_before_its_request_is_there_it_is_got_ready(self, two, monkeypatch):
        monkeypatch.setattr(Held, "poll", lambda self: None)
        begun = self.begin(two)
        assert (begun.state, begun.ask, begun.says) == (
            "working", None, "Getting it ready to sign.")


class TestTheRemovalItself:
    """``guidelines signer revoke --to``: ``cli/signer_removal``."""

    @pytest.fixture
    def two(self, desk):
        desk.registers("Ada", "lost")
        return desk

    def remove(self, desk, called="lost", to="Ada", *, answer=None, **more):
        """The removal, with ``answer`` given while it waits."""
        def sleep(_seconds):
            answer(desk.kept.open_requests(int(desk.now))[-1])

        return signer_removal.remove(desk.keys[called].key_id, to, clock=lambda: desk.now,
                                     sleep=sleep, **more)

    def signs(self, desk, key="Ada"):
        return lambda asked: desk.kept.put_signature(asked.id, Assertion.from_dict(
            desk.keys[key].get(asked.challenge())), at=int(desk.now))

    def test_signed_it_is_written_and_kept(self, two):
        done = self.remove(two, answer=self.signs(two))
        assert done["written"] and done["refused"] is None and done["signed"].startswith("sr-")
        assert list(home.revoked_of(home.load_user_config())) == [two.keys["lost"].key_id]
        # The watch over the user's own file knows whose word it was.
        assert setting_wiring.unallowed() == []

    def test_declined_nothing_is_written(self, two):
        done = self.remove(two, answer=lambda asked: two.kept.decline(asked.id, None, at=AT))
        assert not done["written"] and done["refused"] == "declined"
        assert home.revoked_of(home.load_user_config()) == {}

    def test_nobody_signs_and_the_wait_ends(self, two):
        def later(_asked):
            two.now += 3600

        done = self.remove(two, answer=later)
        assert not done["written"] and done["refused"] == "not signed yet" and done["request"]

    def test_the_file_changed_while_it_waited(self, two):
        def signs_late(asked):
            self.signs(two)(asked)
            home.revoke_signer(two.keys["lost"].key_id, "2026-12-16")

        done = self.remove(two, answer=signs_late)
        assert not done["written"] and "not here any more" in done["refused"]

    def test_a_signature_of_the_one_that_goes_is_refused(self, two):
        done = self.remove(two, answer=self.signs(two, "lost"))
        assert not done["written"] and "not one of" in done["refused"]
        assert len(home.signers_of(home.load_user_config())) == 2

    def test_the_last_one_asks_nobody(self, desk):
        done = self.remove(desk, "Ada")
        assert not done["written"] and "last passkey" in done["refused"]
        assert desk.kept.open_requests(int(desk.now)) == []

    def test_a_signer_nobody_knows_is_not_asked(self, two):
        done = self.remove(two, to="Bea")
        assert not done["written"] and "Bea" in done["refused"]
        assert two.kept.open_requests(int(two.now)) == []

    def test_an_unknown_key_is_refused(self, two):
        done = signer_removal.remove("none", "Ada")
        assert not done["written"] and "not here any more" in done["refused"]

    def test_run_by_itself_it_announces_and_as_the_pages_it_does_not(self, two):
        told = []
        self.remove(two, answer=lambda asked: two.kept.decline(asked.id, None, at=AT),
                    announce=told.append)
        assert len(told) == 1 and told[0].run is None
        two.registers("Ada", "third")
        self.remove(two, "third", answer=lambda asked: two.kept.decline(asked.id, None, at=AT),
                    announce=told.append, run="r1")
        assert len(told) == 1

    def test_the_app_begins_the_command_an_agent_has(self, two):
        two.ask(contract.POST_REMOVE, contract.Removing(two.keys["lost"].key_id))
        argv = two.runs[0].argv
        assert argv[1:3] == ["-m", "invariant"]
        args = cli.build_parser().parse_args(argv[3:])
        assert (args.func, args.key, args.to, args.json) == (
            cli.cmd_guidelines_signer_revoke, two.keys["lost"].key_id, "Ada", True)

    def test_an_id_that_begins_with_a_stroke_is_no_option(self):
        args = cli.build_parser().parse_args(
            ["guidelines", "signer", "revoke", "--to=Ada", "--", "-x"])
        assert (args.key, args.to) == ("-x", "Ada")
        args = cli.build_parser().parse_args(["guidelines", "signer", "revoke", "--", "-x"])
        assert (args.key, args.to) == ("-x", None)

    def test_the_command_says_what_became_of_it(self, two, capsys, monkeypatch):
        done = {"written": False, "refused": "declined", "signed": None}
        monkeypatch.setattr(signer_removal, "remove", lambda *_, **__: done)
        words = ["guidelines", "signer", "revoke", "k", "--to", "Ada"]
        assert cli.main(words) == 1
        assert "refused: declined. Nothing was written." in capsys.readouterr().out
        done.update(written=True, signed="sr-1")
        assert cli.main(words) == 0 and "signed: sr-1" in capsys.readouterr().out
        assert cli.main(["--json", *words]) == 0
        assert json.loads(capsys.readouterr().out) == done


# -- the feature whole ----------------------------------------------------------------------------------------------


def test_the_feature_hands_in_its_routes_its_screens_and_its_cards(desk):
    made = desk.contribution
    assert (made.id, made.screens) == ("oracle-signing", ("signoff", "signers"))
    assert [e.route for e in made.routes.endpoints] == list(contract.FEATURE.routes)
    assert made.counts is None and made.actions is None and made.background is None


def test_no_word_the_app_left_behind_is_in_it():
    for module in (signoffs, signoffwords, signerkeys):
        texts = [t for t in in_the_source_of(module)
                 if t not in signoffwords.COMMANDS and "invariant " not in t
                 and t != "An agent working in "]                   # board 19's own words
        assert old_words(texts) == [], module.__name__


def test_the_command_line_makes_it_after_the_settings():
    """The settings say of their runs that the user is looking; this feature adds
    its own to what was said, so it is made after them."""
    order = list(cli._ORACLE_FEATURES)
    assert order.index("oracle-settings") < order.index("oracle-signing")

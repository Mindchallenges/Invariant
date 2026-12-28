"""The comparison of today's page with the app: what is collected, and that the table is
held to it by name, both ways (ADR-045 I27).

The table's own rules are proven here over small tables made up for it. The real one is the
last class: it is whole once every lane has written its entries.
"""

from __future__ import annotations

import dataclasses
import inspect
from types import SimpleNamespace

import oracle_parity as parity
import parity_unread
import pytest
from oracle_parity import Collected, Place, Unread, collected, merged, wrong

from invariant.oracle import deedwords, panel, talkwords, taskwords, webpage

FOUND = collected()

#: An entry that holds: a route, a screen, a component, a name in a module and a test.
WHOLE = Place(
    route="GET /leftovers", screen="leftovers",
    component="plugins/sessions/ui/LeftoversScreen.tsx", engine="oracle.leftovers:STAYS",
    tests=("tests/test_oracle_leftovers.py",))


def about(place: Place) -> list[str]:
    """What is wrong with one thing whose entry is ``place``."""
    return wrong({"part": ("leftovers",)}, {"part": {"leftovers": place}})


class TestWhatIsCollected:
    @pytest.mark.parametrize("group, names", [
        ("path", {"/", "/old", "/pair", "/sw.js", "/manifest.webmanifest", "/icon-192.png",
                  "/api/state", "/api/confirm", "/api/act", "/api/start", "/api/start/confirm",
                  "/api/job", "/api/session", "/api/talk", "/api/talk/cancel",
                  "/api/talk/confirm", "/api/rules", "/api/rules/remove", "/api/review",
                  "/api/push/subscribe", "/api/push/unsubscribe", "/api/signing/register",
                  "/api/signing/sign", "/api/signing/approve", "/api/signing/decline"}),
        ("call", {"/api/state", "/api/act", "/api/signing/decline", "/sw.js"}),
        ("address", {"detail", "conversation", "chain", "landing", "leftovers", "signature",
                     "reviews", "settings"}),
        ("screen", {"overview", "detail", "conversation", "chain", "rules", "signature"}),
        ("sheet", {"confirmSheet", "permissionSheet", "ruleSheet", "startSheet", "resultSheet"}),
        ("tap", {"open", "back", "refresh", "sendMessage", "stopTurn", "undo", "declineRequest",
                 "overturnSend", "copy", "pushOn"}),
        ("part of a line", {"chain.tech_lost", "chain.tech_current", "chain.now_reproducing",
                            "chain.landed/ongoing", "confirm.cannot_undo", "job.stopped", "view.groups", "view.push", "chain.controls", "chain.brief",
                            "confirm.checked", "job.audit_error", "job.remote_control"}),
        ("part of a task", {"card.reply", "card.excerpt", "detail.attach",
                            "leftovers.technical"}),
        ("part of the rest", {"landing.ruling", "verdict.overturn", "start.facts",
                              "signature.outcomes"}),
        ("leftover", {"unmanaged", "tech_folder_detached", "tech_window", "no_close"}),
        ("part of a sheet", {"confirmSheet.runs_as", "resultSheet.why", "ruleSheet.remove_rule_cancel",
                             "startSheet.model_hint"}),
        ("card", {"oracle.lacks", "oracle.started", "loop", "paused", "usage", "proposal", "signing", "start", "fold",
                  "oracle|build", "oracle|alerts"}),
        ("step", {"tests", "merge", "teardown", "resume_force", "close", "attach", "overturn"}),
        ("action", {"move_up", "remove", "greenlight", "renew", "add_item"}),
        ("ask", {"waiting/permission", "stuck/reported", "docs_granted/"}),
        ("fact", {"stalled/limit", "docs_queued/", "parked/", "teardown_pending/"}),
        ("lost", {"again", "beside", "unstarted"}),
        ("hold", {"window_held", "limit_held/daily_cap", "held/unknown"}),
        ("request", {"guidelines amend", "queue model"}),
        ("landing", {"overturned", "fail", "ruling", "exception", "grant", "override"}),
        ("technical", {"reported/blocked", "docs_held", "step_owed", "host_conflict"}),
        ("off", {"changed_turn", "alerts_note_turn", "see_doctor", "proposal_no_start", "talk_why_typing", "push_home_screen", "signing_http", "watcher_off", "insecure",
                 "unpaired", "close_claimed", "rerun_unscoped"}),
        ("event", {"start", "done", "signing-declined", "signer-approved", "rule-removed",
                   "alerts-ended", "talk-held", "talk-delivered"}),
        ("tests", {"tests/test_oracle_webpage.py", "tests/test_oracle_panel.py",
                   "tests/test_oracle_web.py", "tests/test_oracle_conversations.py"}),
    ])
    def test_it_has_what_the_page_is_known_to_have(self, group, names):
        assert names <= set(FOUND[group])

    def test_every_group_has_something_and_an_owner(self):
        assert all(FOUND.values()) and set(FOUND) == set(parity.OWNERS)

    def test_no_name_is_there_twice_and_the_order_is_steady(self):
        for group, names in FOUND.items():
            assert list(names) == sorted(set(names)), group
        assert collected() == FOUND

    def test_no_other_address_of_the_app_is_among_the_paths(self):
        assert not [path for path in FOUND["path"] if path.startswith(("/api/v1", "/app"))]

    def test_the_front_door_is_read_with_the_page(self, monkeypatch):
        """What stands before the app is there after the swap too, and so is what it may gain."""
        gained = SimpleNamespace(getsource=lambda module: (
            'GAINED = "/gained.txt"' if module is parity.frontdoor else inspect.getsource(module)))
        monkeypatch.setattr(parity, "inspect", gained)
        assert "/gained.txt" in parity.collected.__wrapped__()["path"]

    def test_a_path_the_page_would_gain_is_found(self):
        source = 'def f(t):\n    """/api/no"""\n    return t in ("/api/new", "/Applications/x")\n'
        assert parity.paths_in(source) == {"/api/new"}

    def test_a_tap_and_a_screen_the_script_would_gain_are_found(self):
        script = ('const on = {\n    open: (key) => go(key),\n    fly: () => {\n      a: 1;\n'
                  '    },\n    copy: copy,\n};\nif (ui.screen === "moon") x();')
        assert parity.taps_in(script) == {"open", "fly", "copy"}
        assert parity.screens_in(script) == {"moon"}

    def test_an_event_a_module_would_gain_is_found(self):
        source = 'def f(a):\n    a({"event": "gone-by", "x": 1})\n    a({"event": other})\n'
        assert parity.events_in(source) == {"gone-by"}


class TestTheTable:
    def test_a_whole_entry_is_right(self):
        assert about(WHOLE) == []

    def test_a_thing_taken_out_of_the_table_fails_by_its_name(self):
        assert wrong({"tap": ("open", "undo")}, {"tap": {"open": WHOLE}}) == [
            "tap undo: the table has no entry for it"]

    def test_a_whole_group_taken_out_fails_too(self):
        assert wrong({"tap": ("undo",)}, {}) == ["tap undo: the table has no entry for it"]

    def test_an_entry_for_what_is_not_there_fails_by_its_name(self):
        assert wrong({"tap": ("open",)}, {"tap": {"open": WHOLE, "fly": WHOLE}, "moon": {}}) == [
            "tap fly: today's page has no such thing", "moon: no such group is collected"]

    @pytest.mark.parametrize("change, said", [
        ({"route": "GET /moon"}, "the contract has no GET /moon"),
        ({"route": "POST /leftovers"}, "the contract has no POST /leftovers"),
        ({"screen": "moon"}, "the app has no screen moon"),
        ({"component": "plugins/moon.tsx"}, "oracle-app/src/plugins/moon.tsx is not there"),
        ({"engine": "oracle.moon:STAYS"}, "oracle.moon:STAYS is not there"),
        ({"engine": "oracle.leftovers:MOON"}, "oracle.leftovers:MOON is not there"),
        ({"engine": "oracle.stepwords:STEPS[moon]"},
         "oracle.stepwords:STEPS[moon] is not there"),
        ({"says": "The moon is full."}, "nothing it names says “The moon is full.”"),
        ({"tests": ()}, "no test is named"),
        ({"tests": ("tests/test_moon.py",)}, "tests/test_moon.py is not there"),
        ({"tests": ("tests/test_oracle_leftovers.py::test_moon",)},
         "tests/test_oracle_leftovers.py::test_moon is not there"),
        ({"tests": ("oracle-app/src/plugins/sessions/leftovers.test.tsx::the moon",)},
         "oracle-app/src/plugins/sessions/leftovers.test.tsx::the moon is not there"),
    ])
    def test_an_entry_that_names_what_is_not_there_fails(self, change, said):
        assert about(dataclasses.replace(WHOLE, **change)) == [f"part leftovers: {said}"]

    @pytest.mark.parametrize("change", [
        {"engine": "oracle.stepwords:STEPS[close]"},
        {"engine": "oracle.leftovers:Stay.holds"},
        {"says": "It has closed already. It goes from this list by itself within a day."},
        {"tests": ("tests/test_oracle_parity.py::TestTheTable::test_a_whole_entry_is_right",)},
        {"tests": ("tests/test_oracle_parity.py::test_a_whole_entry_is_right",)},
        {"tests": ("oracle-app/src/plugins/sessions/leftovers.test.tsx",)},
    ])
    def test_an_entry_that_names_what_is_there_holds(self, change):
        assert about(dataclasses.replace(WHOLE, **change)) == []

    def test_an_entry_says_one_thing(self):
        assert about(Place()) == ["part leftovers: it names no place, and not why it has none"]
        both = dataclasses.replace(WHOLE, stays="It stands before the app.")
        assert about(both) == [
            "part leftovers: it says both where it is and why it has no place"]

    def test_what_stays_says_why_and_is_held_by_a_test(self):
        assert about(Place(stays="It stands before the app.",
                           tests=("tests/test_oracle_leftovers.py",))) == []
        assert about(Place(stays="It stands before the app.")) == [
            "part leftovers: no test is named"]

    def test_what_is_gone_names_who_decided_it(self):
        assert about(Place(gone="The line says it.", decided="DEC_ADR_045_I26B")) == []
        assert about(Place(gone="The line says it.", decided="ruling 37")) == []
        assert about(Place(gone="The line says it.")) == [
            "part leftovers: nobody decided that it goes"]
        assert about(Place(gone="The line says it.", decided="DEC_ADR_045_MOON")) == [
            "part leftovers: DEC_ADR_045_MOON is not in the documents"]

    def test_what_is_owed_is_said_and_not_called_wrong(self):
        table = {"part": {"leftovers": Place(owed="The user is asked.")}}
        assert wrong({"part": ("leftovers",)}, table) == []
        assert parity.owed(table) == ["part leftovers: The user is asked."]


class TestTheFilesOfTheLanes:
    def test_the_entries_of_all_are_one_table(self):
        one, other = {"tap": {"open": WHOLE}}, {"step": {"merge": WHOLE}}
        assert merged({"a": one, "b": other}, owners={"tap": "a", "step": "b"}) == {**one, **other}

    def test_a_group_has_one_owner(self):
        with pytest.raises(ValueError, match="tap is written by b and belongs to a"):
            merged({"a": {}, "b": {"tap": {"open": WHOLE}}}, owners={"tap": "a"})

    def test_many_that_have_one_place_are_written_once(self):
        assert parity.each("merge close", engine="oracle.stepwords:STEPS[{}]", tests=("t",)) == {
            "merge": Place(engine="oracle.stepwords:STEPS[merge]", tests=("t",)),
            "close": Place(engine="oracle.stepwords:STEPS[close]", tests=("t",))}

    def test_a_name_with_a_blank_is_given_in_a_list(self):
        assert set(parity.each(["queue add"], stays="x")) == {"queue add"}


class TestWhatIsNotCollected:
    """Every table and every word of the panel is collected, or listed with why it is not."""

    TABLE = parity.table()

    def unread(self, tables=parity_unread.TABLES, partly=parity_unread.PARTLY):
        return parity.unread(tables, partly, self.TABLE)

    def test_each_table_and_each_word_is_collected_or_listed(self):
        assert self.unread() == []

    def test_each_says_why(self):
        listed = (parity_unread.TABLES, *parity_unread.PARTLY.values())
        assert all(one.why.endswith(".") for each in listed for one in each.values())

    @pytest.mark.parametrize("name", ["_CHECKED_CLOSE", "_STILL_STANDS", "GROUPS"])
    def test_a_table_taken_off_the_list_fails_by_its_name(self, name):
        tables = {key: one for key, one in parity_unread.TABLES.items() if key != name}
        assert self.unread(tables) == [f"{name}: neither collected nor listed"]

    @pytest.mark.parametrize("of, name", [("WORDS", "lead_docs_free"), ("_CHAIN", "idle_line")])
    def test_and_so_does_a_word_of_a_table_that_is_collected_in_part(self, of, name):
        less = {key: one for key, one in parity_unread.PARTLY[of].items() if key != name}
        assert self.unread(partly={**parity_unread.PARTLY, of: less}) == [
            f"{of} {name}: neither collected nor listed"]

    @pytest.mark.parametrize("gained", [{"a": "x y"}, ("One thing",), frozenset({"a"}), "It is new."])
    def test_a_table_and_a_sentence_the_panel_would_gain_are_found(self, monkeypatch, gained):
        source = inspect.getsource(panel) + "\n_GAINED = None\n"
        monkeypatch.setattr(panel, "_GAINED", gained, raising=False)
        monkeypatch.setattr(parity.inspect, "getsource",
                            lambda one, real=inspect.getsource: source if one is panel else real(one))
        assert self.unread() == ["_GAINED: neither collected nor listed"]

    def test_a_word_the_panel_would_gain_is_found(self, monkeypatch):
        monkeypatch.setitem(panel.WORDS, "gained", "It is new.")
        monkeypatch.setitem(panel._CHAIN, "gained", "It is new.")
        assert self.unread() == ["WORDS gained: neither collected nor listed",
                                 "_CHAIN gained: neither collected nor listed"]

    def test_a_number_and_a_bare_name_are_no_table(self):
        assert not {"CARDS_SHOWN", "NEEDS", "SIGNING_RANK"} & parity.tables_in(panel)

    def test_one_that_is_not_there_and_an_entry_that_is_not_there_fail(self):
        more = {**parity_unread.TABLES, "_MOON": Unread("It is far.", ("tap: moon",))}
        assert self.unread(more) == ["_MOON: listed, and collected or not there",
                                     "tap: moon: there is no such entry"]

    def test_a_test_it_names_has_to_be_there(self):
        """What no entry holds is held by a test of its own, and that is looked up too."""
        there, gone = "tests/test_oracle_lines.py::test_a_loop", "tests/test_oracle_lines.py::test_the_moon"
        tables = {**parity_unread.TABLES, "GROUPS": Unread("It is far.", tests=(there, gone))}
        assert self.unread(tables) == [f"{gone} is not there"]

    def test_the_script_has_no_sentence_of_its_own(self):
        """All it says is a name of ``panel.WORDS``, and those are held above."""
        assert parity.sentences_in(webpage._SCRIPT) == set()
        assert parity.sentences_in('h("p", {text: "Nothing is here."});\n  // "It is new"') == {"Nothing is here."}

    def test_a_word_a_sheet_would_gain_is_found(self):
        script = "  function moonSheet(h, on) {\n    return h(WORDS.moon);\n  }\n  function other() {\n  }\n"
        assert parity.said_on_sheets(script) == {"moonSheet.moon"}

    # -- what the list says is held by a test

    def test_every_step_of_a_route_has_its_part(self):
        for route, (_, steps) in panel._LANES.items():
            states = {state for part in taskwords.ROUTES[route] for state in part.states}
            assert set(steps) <= states, route

    def test_every_kind_of_event_is_told(self):
        assert set(taskwords.EVENTS) == set(panel._RECENT) - {"job"}

    def test_every_place_an_action_runs_in_has_its_words(self):
        assert set(deedwords.PLACES) == set(panel._PLACE)

    def test_every_choice_of_a_permission_has_its_sheet(self):
        assert set(talkwords._SHEETS) == set(panel._SHEETS)


class TestThePageAndTheAppAsTheyAre:
    """Everything that is collected has its place, or the user let it go, and nothing is owed."""

    TABLE = parity.table()

    def test_the_page_calls_nothing_the_agent_does_not_answer(self):
        found: Collected = FOUND
        assert set(found["call"]) <= set(found["path"])

    @pytest.mark.parametrize("group", sorted(FOUND))
    def test_each_has_its_place_or_the_reason_it_has_none(self, group):
        assert wrong({group: FOUND[group]}, {group: self.TABLE.get(group, {})}) == []

    def test_nothing_is_owed(self):
        assert parity.owed(self.TABLE) == []

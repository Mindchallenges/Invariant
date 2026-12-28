"""ADR-045 increment 18, the engine's half: every setting read, planned, saved
and signed for from the page, over made-up projects whose files are real."""

from __future__ import annotations

import re
import shlex
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from settings_page import Clock, Page, a_signer
from settings_projects import TEXT, git, make, text_of
from webauthn_fake import RP_ID

from invariant.cli import main as cli
from invariant.cli import setting_wiring as wiring
from invariant.core import settings
from invariant.core.accepted import Unaccepted
from invariant.core.errors import ManifestError
from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.core.signing import Confirmation
from invariant.core.signingstore import signing_home
from invariant.oracle import settings as screen
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.core import schema_of
from invariant.oracle.contract.shared import Opens
from invariant.oracle.settings import DOORS, everywhere_words
from invariant.oracle.signedruns import SIGN_SECONDS, SignedRuns, turn_of
from invariant.oracle.signing import SigningPage

PUSH, COVER, CAP = "session.push", "methodology.gates.coverage_min", "oracle.chain.daily_cap"


@pytest.fixture
def key():
    return a_signer()


@pytest.fixture
def page(tmp_path, monkeypatch, key):
    return Page({name: make(tmp_path / name.lower(), name) for name in ("Billing", "Website")},
                key, monkeypatch,
                door=lambda door, device, project: "42" if door == "rules" else None)


def unaccepted(key):
    name = settings.find(key).name
    return Unaccepted(key, 1, 2, f"{name} went from 1 to 2, and nobody confirmed it.", None, None)


def rows(shown, group=None):
    return {row.key: row for g in shown.groups if group in (None, g.id) for row in g.rows}


class TestTheList:
    def test_every_project_has_its_button_and_the_first_is_shown(self, page):
        shown = page.ask("GET", "/settings")
        assert [(p.name, p.tint, p.unread) for p in shown.projects] == [
            ("Billing", 0, None), ("Website", 1, None)]
        assert shown.project == "key-billing" and shown.asked.startswith("No calls for you here, ")
        assert [g.title for g in shown.groups] == [
            "Line", "Checkpoints", "Models and agents", "House rules", "Project",
            "Trusted devices and passkeys", "Questions to you"]

    def test_what_waits_is_what_the_macs_watch_found(self, page):
        """The page looks and begins nothing: opening it is nobody's yes."""
        ports = page.settings_page.ports
        assert list(ports.waits()) == [] and wiring.mac_settings().ledger() is None
        config = user_config_path()
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text("version: 1\nchain:\n  machine_cap: 3\n")
        wiring.mac_settings().begin("2026-01-02")
        config.write_text("version: 1\nchain:\n  machine_cap: 9\n")
        assert [one.key for one in ports.waits()] == ["chain.machine_cap"]
        assert page.list().asked.startswith("Your call: Tasks at once on this Mac went from 3 to 9")

    def waiting(self, page, *found):
        object.__setattr__(page.settings_page.ports, "waits", lambda: list(found))
        return page.list()

    def test_a_loosened_setting_of_the_mac_is_your_call(self, page):
        shown = self.waiting(page, unaccepted("chain.machine_cap"))
        assert shown.asked == (
            "Your call: Tasks at once on this Mac went from 1 to 2, and nobody confirmed it. Put "
            "it back, or sign it at the Mac. Until you do, nothing starts by itself.")
        assert rows(shown)["chain.machine_cap"].first is True

    def test_a_default_for_every_project_says_where_it_is_put_back(self, page):
        shown = self.waiting(page, unaccepted(COVER))
        assert shown.asked.endswith("It is your default for every project: put it back at the "
                                    "Mac. Until you do, nothing starts by itself.")

    def test_several_are_counted_and_named(self, page):
        keys = ["chain.machine_cap", "chain.weekly_usage_max", COVER, CAP]
        shown = self.waiting(page, *(unaccepted(key) for key in keys))
        assert shown.asked == (
            "Your call: 4 settings on this Mac were loosened, and nobody confirmed it: Tasks at "
            "once on this Mac, Week’s budget, Tests must cover and 1 more. Put them back, or sign "
            "them at the Mac. Until you do, nothing starts by itself.")

    def test_a_list_that_cannot_be_read_is_no_yes(self, page):
        def torn():
            raise ManifestError("accepted.json is torn")

        object.__setattr__(page.settings_page.ports, "waits", torn)
        assert page.list().asked == (
            "Your call: your own settings on this Mac cannot be checked, so nothing starts by "
            "itself. Look at it on the Mac.")

    def test_a_projects_own_step_goes_by_its_summary_with_its_id_under_technical(self, page):
        path = page.billing / MANIFEST_RELPATH
        path.write_text(text_of(page.billing) + (
            "steps:\n  docs_review: {at: session.before_merge, run: 'true', "
            "summary: 'Is the text right?'}\n"))
        key = "enforcement.rules.step.docs_review"
        assert rows(page.list())[key].name == "Is the text right?"
        sheet = page.one(key)
        assert sheet.title == "Is the text right?"
        assert ("Setting", key) in [(d.name, d.value) for d in sheet.technical]

    def test_a_row_says_what_the_others_have(self, page):
        assert rows(page.list())[COVER].others is None
        page.finish(page.plan(COVER, "90", project="key-website").turn)
        mine, theirs = rows(page.list())[COVER], rows(page.list("key-website"))[COVER]
        assert (mine.value, mine.others) == ("85 %", "The other project: 90 %")
        assert (theirs.value, theirs.others) == ("90 %", "The other project: 85 %")
        assert rows(page.list())["chain.weekly_usage_max"].others is None

    def test_rows_with_no_sheet_of_a_setting(self, page):
        shown = rows(page.list())
        assert {f"door.{door.id}" for door in DOORS} <= set(shown)
        stands = {key: row.value for key, row in shown.items() if key.startswith("door.")}
        assert stands == {
            "door.rules": "42", "door.rule": None, "door.pass": None,
            "door.alerts": "Off", "door.devices": "Cannot be read",
            "door.signers": "1"}
        # The passkeys are a setting too, which has the one row.
        assert "signing.signers" not in shown and page.one("signing.signers").title

    def test_what_is_behind_more(self, page):
        checks = next(g for g in page.list().groups if g.id == "checks")
        assert checks.more == f"{sum(not row.first for row in checks.rows)} more"
        first = [row.name for row in checks.rows if row.first]
        assert first.index("Tests must cover") < first.index("Too little is covered")

    def test_no_row_carries_an_id(self, page):
        shown = rows(page.list())
        assert shown["host.window_model"].value == "Opus, the usual one"
        assert len({row.name for row in shown.values()}) == len(shown)

    def test_one_that_cannot_be_read_says_so_on_its_button(self, page):
        (page.website / MANIFEST_RELPATH).write_text("version: [")
        shown = page.list()
        assert shown.projects[1].unread and shown.projects[0].unread is None
        broken = page.list("key-website")
        assert broken.unread and broken.groups == ()
        assert page.one(COVER, "key-website").status == 409
        assert page.plan(COVER, "90", project="key-website").status == 409

    def test_a_project_is_read_again_only_when_its_files_changed(self, page, monkeypatch):
        page.list()
        seen = []
        plain = page.settings_page.ports.standing
        object.__setattr__(page.settings_page.ports, "standing",
                           lambda root: seen.append(root) or plain(root))
        page.list()
        assert seen == []
        path = page.billing / MANIFEST_RELPATH
        path.write_text(text_of(page.billing) + "# more\n")
        page.list()
        assert seen == [page.billing]

    def test_nobody_and_nothing(self, page):
        assert page.list("key-shop").status == 404
        assert page.one("no.such").status == 404 and page.one("enforcement.rules").status == 404
        assert page.one(COVER, "key-shop").status == 404


class TestOneSetting:
    def test_a_number(self, page):
        shown = page.one(COVER)
        assert (shown.by, shown.typed, shown.unit, shown.value) == ("number", "85", "%", "85 %")
        assert shown.everywhere == "Change it in both projects"
        assert [(c.value, c.says, c.locked) for c in shown.choices] == [
            (None, "Nothing is asked", True)]
        assert shown.source == "Set in this project."
        assert shown.allowed == "Changed by hand. Nobody’s word is written down for it."
        assert [d.name for d in shown.technical] == ["Setting", "File"]

    def test_a_length_of_time_in_what_a_person_thinks(self, page):
        shown = page.one("oracle.chain.health_after")
        assert (shown.typed, shown.unit, shown.value) == ("4", "hours", "4 hours")

    def test_choices_with_the_lock_on_each_that_is_looser(self, page):
        shown = page.one(PUSH)
        assert [(c.value, c.now, c.locked) for c in shown.choices] == [
            ("off", True, False), ("on", False, True)]

    def test_models_by_their_names_without_the_one_never_used(self, page):
        shown = page.one("host.window_model")
        assert shown.by == "choices" and shown.typed is None
        assert [(c.value, c.says, c.now, c.locked) for c in shown.choices] == [
            (None, "Opus, the usual one", True, False), ("sonnet", "Sonnet", False, False),
            ("opus", "Opus", False, False), ("fable", "Fable", False, True)]

    def test_several_that_hold_at_once(self, page):
        shown = page.one("host.forbidden_models")
        assert (shown.by, shown.typed) == ("several", "haiku")
        assert [(c.says, c.now, c.locked) for c in shown.choices][:2] == [
            ("Haiku", True, True), ("Sonnet", False, False)]
        assert page.one("privacy.allow").by == "entries"

    @pytest.mark.parametrize("key, says", [
        ("enforcement.rulings", "This is only shown."), ("records.queue", "changed at the Mac"),
        ("paths.docs", "They are moved at the Mac"),
        ("enforcement.rules.docs.mandate_kept", "so this stays on"),
        ("enforcement.rules.config.changes_signed", None)])
    def test_what_is_only_shown_says_why(self, page, key, says):
        shown = page.one(key)
        if says is None:
            return  # a check another builder adds; it is floored once it is there
        assert shown.by == "nothing" and says in shown.fixed and shown.everywhere is None
        assert shown.choices == ()

    def test_the_macs_own(self, page):
        shown = page.one("chain.weekly_usage_max")
        assert (shown.name, shown.everywhere) == ("On this Mac", None)
        assert shown.value == "95 %, the usual limit"
        assert shown.technical[1].value == "~/.invariant/config.yaml"

    def test_every_setting_can_be_shown(self, page):
        """One of each sort there is: its shape, its order and its lock."""
        sorts = {}
        for key in rows(page.list()):
            if not key.startswith("door."):
                entry = settings.find(key).entry
                sorts.setdefault((entry.shape, entry.order, entry.lock, entry.on), key)
        assert len(sorts) > 25
        for key in sorts.values():
            assert page.one(key).title


class TestNoTapLeadsNowhere:
    def test_every_row_of_the_catalogue_leads_somewhere(self, page):
        """What a tap shows says what the row is, and what can be done about it."""
        shown = rows(page.list())
        assert len(shown) > 100
        for key, row in shown.items():
            if key == "door.alerts":  # the app draws its sheet from routes of its own
                assert row.opens is None and page.alerts().says
                continue
            sheet = page.one(key)
            assert (sheet.title, bool(sheet.says)) == (row.name, True), key
            assert (sheet.by != "nothing") == (sheet.fixed is None), key

    @pytest.mark.parametrize("door", [d for d in DOORS if d.sheet], ids=lambda d: d.id)
    def test_what_is_done_at_the_mac_has_its_lines(self, page, door):
        sheet = page.one(f"door.{door.id}")
        assert (sheet.by, sheet.lock, sheet.choices, sheet.typed) == (
            "nothing", door.lock, (), None)
        assert "at the Mac" in sheet.fixed and sheet.technical
        for line in sheet.technical:
            program, *words = shlex.split(re.sub(r"<[^>]*>", "x", line.value))
            assert program == "invariant"
            # Its own reader takes the line, once what is in brackets is filled in.
            assert cli.build_parser().parse_args(words)

    def test_each_row_that_is_no_setting_leads_to_its_screen(self, page):
        """The house rules to those of the project that is shown."""
        for project in ("key-billing", "key-website"):
            shown = rows(page.list(project))
            rules = Opens("screen", "rules", {"project": project})
            assert {key: row.opens for key, row in shown.items() if row.opens is not None} == {
                "door.rules": rules, "door.rule": rules, "door.pass": rules,
                "door.devices": Opens("screen", "devices", {}),
                "door.signers": Opens("screen", "signers", {})}

    def test_the_screens_are_the_apps_in_their_order(self, page):
        assert page.settings_page.contribution().screens == (
            "settings", "model", "devices", "rules", "rule")

    def test_who_can_sign_has_its_screen_and_keeps_its_sheet(self, page):
        """The sheet is for an app that was built without the feature."""
        assert rows(page.list())["door.signers"].opens == Opens("screen", "signers", {})
        assert page.one("door.signers").fixed.endswith("there or at the Mac.")

    def test_it_says_in_which_folder(self, page):
        assert "in the folder of Billing" in page.one("door.pass").fixed
        assert page.one("door.pass").name == "Billing"
        assert page.one("door.devices").name == "On this Mac"
        assert "folder" not in page.one("door.devices").fixed

    def test_a_row_nobody_has_and_one_with_a_sheet_of_the_apps_own(self, page):
        assert page.one("door.garden").status == 404 and page.one("door.alerts").status == 404
        assert page.plan("door.pass", "x").status == 404


class TestAFreeChange:
    def test_planned_saved_and_kept(self, page):
        planned = page.plan(COVER, "90")
        assert (planned.where, planned.was, planned.becomes, planned.locked, planned.signing) == (
            "In Billing", "85 %", "90 %", False, None)
        assert text_of(page.billing) == TEXT % "Billing"
        done = page.finish(planned.turn)
        assert (done.state, done.says, done.holds) == (
            "done", "Changed to 90 %.", "In Billing, from the next task on.")
        assert "90" in text_of(page.billing) and git(page.billing, "status", "--porcelain") == ""
        assert [line["event"] for line in page.audit] == ["setting-begun", "setting-over"]

    def test_the_same_plan_has_the_same_turn_and_a_second_tap_begins_nothing(self, page):
        planned = page.plan(COVER, "90")
        assert page.plan(COVER, "90").turn == planned.turn
        page.finish(planned.turn)
        assert page.apply(planned.turn).state == "done" and len(page.runs) == 1
        assert page.plan(COVER, "95", device="tablet").turn != page.plan(COVER, "95").turn

    @pytest.mark.parametrize("value, says", [
        ("many", "Give a number, for example 12."), ("85", "It stands like this already.")])
    def test_a_word_half_typed_is_an_answer(self, page, value, says):
        planned = page.plan(COVER, value)
        assert (planned.turn, planned.refused) == (None, says)

    def test_in_both_and_one_is_busy(self, page):
        (page.website / MANIFEST_RELPATH).write_text((TEXT % "Website") + "# mine\n")
        planned = page.plan(COVER, "90", everywhere=True)
        assert planned.where == "In both projects"
        assert [(s.name, s.refused) for s in planned.steps] == [
            ("Billing", None), ("Website", "Its settings file has changes nobody has kept yet.")]
        done = page.finish(planned.turn)
        assert done.holds == "In Billing, from the next task on."
        assert [(s.name, s.ok) for s in done.steps] == [("Billing", True), ("Website", False)]

    def test_nothing_set_is_written_down_where_a_default_would_show(self, page):
        path = user_config_path()
        path.write_text(path.read_text() + "defaults:\n  oracle:\n    chain:\n      daily_cap: 3\n")
        planned = page.plan(CAP, None)
        assert (planned.was, planned.becomes, planned.locked) == ("3", "No limit", True)
        assert "'No limit'" in planned.signing.line
        path.write_text(path.read_text().split("defaults:")[0])
        page.finish(page.plan(CAP, "3").turn)
        assert "--unset" in page.plan(CAP, None).signing.line

    def test_a_turn_that_is_not_true_any_more_or_never_was(self, page):
        planned = page.plan(COVER, "90")
        assert page.apply(planned.turn, device="tablet").status == 404
        (page.billing / MANIFEST_RELPATH).write_text((TEXT % "Billing").replace("85", "60"))
        assert page.apply(planned.turn).status == 409
        assert page.apply("0" * 64).status == 404 and page.change("0" * 64).status == 404
        assert page.runs == []


class TestASignedChange:
    def test_asked_signed_and_kept(self, page):
        planned = page.plan(PUSH, "on")
        assert planned.says == "This makes it looser, so it needs your passkey."
        assert planned.warning == "Work leaves this Mac before you have seen it."
        assert planned.signing.can and planned.signing.line == (
            'invariant config set session.push on --project Billing --by <your name> '
            '--reason <why>')
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        assert (asks.state, asks.ask.rp_id, len(asks.ask.keys)) == ("asks", RP_ID, 1)
        assert text_of(page.billing) == TEXT % "Billing"
        # Its user is looking at it, so it needs no card.
        (request,) = signing_home().open_requests(int(page.clock()))
        assert page.settings_page.ports.runs.knows(request.run)
        assert page.signing.view(RP_ID)["requests"] == []
        assert not page.settings_page.ports.runs.knows("somebody-elses")
        page.sign(asks.ask)
        done = page.change(planned.turn)
        assert (done.state, done.says) == ("done", "Changed to On.")
        assert page.one(PUSH).allowed.startswith("Signed by Ada on ")

    def test_going_back_ends_it_before_it_answers(self, page):
        planned = page.plan(PUSH, "on")
        page.apply(planned.turn)
        page.change(planned.turn)
        back = page.ask("POST", "/settings/decline", contract.Declining(planned.turn))
        assert (back.state, back.says) == ("not_done", "You went back. Nothing was changed.")
        assert page.finish(page.plan(COVER, "90").turn).state == "done"
        assert page.ask("POST", "/settings/decline", contract.Declining("0" * 64)).status == 404

    def test_one_at_a_time_for_a_device(self, page):
        first = page.plan(PUSH, "on").turn
        page.apply(first)
        second = page.apply(page.plan(COVER, "90").turn)
        assert second.status == 409 and "still being made" in second.sentence
        assert page.finish(page.plan(COVER, "90", device="tablet").turn,
                           device="tablet").state == "done"

    def test_nobody_signs(self, page):
        turn = page.plan(PUSH, "on").turn
        page.apply(turn)
        assert page.change(turn).state == "asks"
        page.clock.now += SIGN_SECONDS + 1
        page.change(turn)
        assert page.change(turn).says == "Nobody signed in time. Nothing was changed."

    def test_a_passkey_that_does_not_fit(self, page):
        turn = page.plan(PUSH, "on").turn
        page.apply(turn)
        ask = page.change(turn).ask
        assert "did not fit" in page.sign(ask, signature="AAAA").sentence
        assert page.change(turn).state == "asks"
        other = contract.SettingSignature("0123456789ab", "a", "b", "c", "d")
        assert page.ask("POST", "/settings/sign", other).status == 409

    def test_where_no_passkey_can_be_asked(self, page):
        page.served.name = None
        planned = page.plan("commands.test", "make check")
        assert planned.says == "Every change here needs your passkey."
        assert not planned.signing.can and "no secure connection" in planned.signing.why_not
        assert page.apply(planned.turn).status == 409
        page.served.name = "elsewhere.example"
        assert "No passkey is registered" in page.plan(PUSH, "on").signing.why_not


def test_the_seal_covers_each_thing_it_is_over():
    one = ("phone", "digest", 0, b"secret")
    others = [("tablet", *one[1:]), ("phone", "other", *one[2:]), (*one[:2], 1, one[3]),
              (*one[:3], b"other")]
    assert len({turn_of(*one), *(turn_of(*other) for other in others)}) == 5


def test_how_many_projects():
    assert [everywhere_words(n) for n in (2, 3, 5, 20)] == [
        "both projects", "all three projects", "all five projects", "all 20 projects"]


class TestARunThatEndsBadly:
    def test_an_answer_that_cannot_be_read_and_one_that_never_ends(self):
        clock, ended = Clock(), []

        class Stuck:
            said, status = None, None

            def poll(self):
                return self.status

            def output(self):
                return "not an answer"

            def end(self):
                ended.append(1)

        desk = signing_home()
        process = Stuck()
        runs = SignedRuns(lambda argv, env: process, desk, clock, lambda line: None,
                          variable="RUN",
                          sleep=lambda seconds: setattr(clock, "now", clock.now + seconds))
        run = runs.begin("t1", "phone", ["x"], None)
        assert runs.asks(run) is None
        # Its request comes only after the user went back.
        desk.file(Confirmation("c", "", (), (), "?"), who="Ada", keys=["k"], rp_id="r",
                  now=int(clock()), run=run.id)
        assert runs.back("t1", "phone").over and ended == [1]
        assert desk.open_requests(int(clock())) == []
        assert runs.back("none", "phone") is None
        process.status = 1
        assert runs.begin("t2", "phone", ["x"], None).id != run.id
        assert runs.find("t2", "phone").said == {}


def test_a_real_command_changes_a_real_project(tmp_path, monkeypatch):
    """Once with nothing taken the place of: the process, its answer, its file."""
    root = make(tmp_path / "billing", "Billing")
    cli.main(["oracle", "projects", "add", str(root)])
    clock = Clock()
    signing = SigningPage(signing_home(), list, clock)
    made = wiring.settings_page(
        screen, registered=lambda: cli._project_index().list(), committer=cli.CheckoutCommitter,
        signing=signing, audit=lambda line: None, clock=clock, entry_of=lambda key: None,
        entries=None, alerts=None, rules=None, phones=None, under_way=lambda key: None)
    monkeypatch.setenv("PYTHONPATH", str(Path(cli.__file__).parents[2]))
    call = {"device": SimpleNamespace(id="phone", name="Ada’s iPhone"), "query": {}, "clock": clock, "rp_id": None}
    key = made.ports.projects()[0].key
    asked = {e.route.path: e.answer for e in made.routes().endpoints}
    planned = asked["/settings/plan"](SimpleNamespace(
        request=contract.Planning(key, COVER, "90", False), **call)).value
    asked["/settings/apply"](SimpleNamespace(request=contract.Applying(planned.turn), **call))
    run = made.ports.runs.find(planned.turn, "phone")
    run.process._process.wait(timeout=120)
    told = asked["/settings/change"](SimpleNamespace(
        **{**call, "query": {"turn": planned.turn}})).value
    assert (told.state, told.says) == ("done", "Changed to 90 %."), run.said
    assert "90" in text_of(root) and sys.executable in made.ports.command


def test_the_types_are_the_contracts():
    assert schema_of(contract.Setting)

"""The trusted devices from the app (ADR-045 I19B): who is trusted, one more on the word of a
passkey, one less, and what was always allowed from one.

What the Mac keeps of them and the commands that change it are stood in for
(``settings_page.DevicesThere``), but once at the end, where both are the real ones.
"""

from __future__ import annotations

import time
from dataclasses import replace

import pytest
from settings_page import ADevice, Allowed, Held, Page, a_signer
from settings_projects import make

from invariant.cli.device_wiring import PairedDevices
from invariant.core.plainwords import plain
from invariant.oracle.contract.shared import Opens
from invariant.oracle.devices import DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.phonerules import PhoneRuleDesk, PhoneRules
from invariant.oracle.phones import who_signs

LOST = ("This code cannot be shown any more. If nobody used it, it ends by itself within five "
        "minutes.")
ENDED = "The code has ended. No device can use it any more."
NOT_TRUSTED = "This device is not trusted any more."
UNREAD = ("Which devices are trusted cannot be read now. Look at it on the Mac. Until then none can "
          "be added or removed here.")
GONE = "This permission is not there any more. The agent asks you already."
HOUR = 3600


@pytest.fixture
def page(tmp_path, monkeypatch):
    made = Page({"Billing": make(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)
    made.clock.now = 1_797_076_800.0  # 2026-12-12, noon
    return made


def refused(answer, status, says):
    assert (answer.status, answer.sentence) == (status, says)


class TestTheList:
    def test_this_one_first(self, page):
        shown = page.trusted()
        assert shown.asked == "No calls for you here, and nothing changes by itself."
        assert [(one.name, one.here, one.says) for one in shown.devices] == [
            ("Ada’s iPhone", True, "In your hand now. Trusted since 2 December."),
            ("Ada’s iPad", False, "Trusted since 2 December.")]
        assert page.trusted(device="tablet").devices[0].name == "Ada’s iPad"
        assert shown.signers == Opens("screen", "signers", {})
        assert [one.value for one in shown.technical][:3] == [
            "invariant oracle web devices", "invariant oracle web pair",
            "invariant oracle web revoke <its number in the list>"]

    @pytest.mark.parametrize("ago, says", [
        (10 * 60, "Here a moment ago."), (2 * HOUR, "Last here today."),
        (24 * HOUR, "Last here yesterday."), (10 * 24 * HOUR, "Last here on 2 December.")])
    def test_when_another_was_here_last(self, page, ago, says):
        page.phones.known = [ADevice("tablet", "iPad", seen=page.clock.now - ago)]
        assert page.trusted().devices[0].says == f"{says} Trusted since 2 December."

    def test_a_day_of_another_year_and_one_that_is_none(self, page):
        page.phones.known = [ADevice("a", "a", "2025-12-02T08:00:00+00:00"), ADevice("b", "b", "?")]
        assert [one.says for one in page.trusted().devices] == [
            "Trusted since 2 December 2025.", "It is trusted."]

    def test_what_was_always_allowed_the_newest_first(self, page):
        page.phones.given = [
            Allowed("p1", "Bash(make test)", at="2026-12-02T07:00:00+00:00"),
            Allowed("p2", "Bash(git status)", "tablet", "Ada’s iPad",
                    at="2026-12-11T07:00:00+00:00"), Allowed("p3", "Bash(ls)")]
        shown = page.trusted()
        assert [(one.line, one.says) for one in shown.permissions] == [
            ("Bash(ls)", "In Billing, from Ada’s iPhone, today."),
            ("Bash(git status)", "In Billing, from Ada’s iPad, yesterday."),
            ("Bash(make test)", "In Billing, from Ada’s iPhone, on 2 December.")]
        assert shown.unlisted == ("What was allowed at the Mac is not listed here. Left alone, each "
                                  "permission stays.")
        assert [one.leaves for one in shown.devices] == [
            # Of the one in the hand: once it is out it shows no list any more.
            ("The 2 permissions it gave stay. If you do not want that, remove them in the list "
             "first."),
            "The 1 permission it gave stays. You can remove it in the list."]

    def test_none_was_given(self, page):
        shown = page.trusted()
        assert shown.permissions == () and [one.leaves for one in shown.devices] == [None, None]
        assert shown.unlisted == ("None was given from a device. What was allowed at the Mac is not "
                                  "listed here.")

    def test_the_permissions_cannot_be_read(self, page):
        page.phones.unread = True
        shown = page.trusted()
        assert (shown.permissions, shown.unlisted) == (
            None, "They cannot be read now. Look at them on the Mac.")
        assert {one.leaves for one in shown.devices} == {"What it was always allowed stays."}
        assert "invariant oracle web rules" in [one.value for one in shown.technical]
        refused(page.permission("p1"), 409,
                "What was always allowed cannot be read now. Look at it on the Mac.")

    def test_the_devices_cannot_be_read(self, page):
        page.phones.torn = True
        for answer in (page.trusted(), page.trust(), page.remove("tablet")):
            refused(answer, 409, UNREAD)

    @pytest.mark.parametrize("names, says", [
        ([], "Nobody can sign yet."), (["Ada"], "1 passkey, Ada’s."),
        (["Ada"] * 2, "2 passkeys, both Ada’s."), (["Ada"] * 3, "3 passkeys, all Ada’s."),
        (["Ada", "Bo", "Ada"], "3 passkeys, of Ada and Bo."),
        (["Ada", "Bo", "Cy"], "3 passkeys, of Ada, Bo and Cy.")])
    def test_who_can_sign_is_counted_by_passkeys(self, names, says):
        assert who_signs(names) == says


class TestOneMore:
    def test_what_the_passkey_is_asked(self, page):
        planned = page.trust()
        assert (planned.where, planned.was, planned.becomes) == (
            "On this Mac", "2 devices are trusted.",
            "One more is, as soon as it uses the code. The code works once, for five minutes.")
        assert planned.warning == "That device can then read every project and talk to its agents."
        assert planned.locked and planned.signing.can
        assert planned.signing.line == "invariant oracle web pair"
        assert page.trust().turn == planned.turn and page.runs == []

    def test_signed_shown_and_used(self, page):
        turn = page.trust().turn
        done = page.signed(page.trust())
        assert (done.state, done.says, done.holds) == (
            "done", "The code is there.", "It works once, for five minutes.")
        assert page.runs[0].argv[3:] == ("--json", "oracle", "web", "pair", "--to", "Ada")
        code = page.code(turn)
        assert (code.state, code.code, code.link) == (
            "open", "AVR7Y-TBRDE", "https://mac.example.invalid:7341/pair?code=AVR7Y-TBRDE")
        assert code.ends == page.clock.now + 300 and code.says.startswith("On the other device, ")
        page.phones.uses_it()
        used = page.code(turn)
        assert (used.state, used.code, used.link, used.ends) == ("used", None, None, None)
        assert used.says == "“iPad” is trusted now. It sees every project."
        assert page.trusted().devices[-1].name == "iPad"
        # What made it is in the audit, and the code is not.
        assert [line["event"] for line in page.audit] == ["device-begun", "device-over"]
        assert "AVR7Y" not in str(page.audit)

    def test_it_is_for_the_device_that_asked_alone(self, page):
        turn = page.trust().turn
        page.signed(page.trust())
        refused(page.code(turn, device="tablet"), 404, LOST)
        refused(page.stop_code(turn, device="tablet"), 404, LOST)
        assert page.code(turn).state == "open"

    @pytest.mark.parametrize("how", [
        lambda page: setattr(page.clock, "now", page.clock.now + 300),
        lambda page: page.phones.open.clear()])
    def test_it_is_over(self, page, how):
        turn = page.trust().turn
        page.signed(page.trust())
        how(page)
        over = page.code(turn)
        assert (over.state, over.code, over.says) == ("over", None, ENDED)

    def test_stopped(self, page):
        turn = page.trust().turn
        page.signed(page.trust())
        assert page.stop_code(turn).says == ENDED and page.phones.open == set()
        assert page.code(turn).state == "over"
        # Another begins anew.
        assert page.trust().turn != turn

    def test_stopped_and_used_a_moment_before(self, page):
        turn = page.trust().turn
        page.signed(page.trust())
        page.phones.uses_it()
        stopped = page.stop_code(turn)
        assert (stopped.state, stopped.says) == ("used", (
            "It was used already: “iPad” is trusted now. If that is not yours, remove it in the "
            "list."))

    def test_before_it_is_signed_and_where_there_is_none(self, page):
        turn = page.trust().turn
        refused(page.code(turn), 404, LOST)
        page.apply(turn)
        refused(page.code(turn), 409, "The code is not made yet.")
        # Taking a device out is a run of a device too, and has no code.
        page.finish(page.remove("tablet", device="mac").turn, device="mac")
        gone = page.settings_page.ports.runs
        assert page.code(next(iter(reversed(gone._runs))), device="mac").status == 404

    def test_a_turn_of_another_kind_has_none(self, page):
        planned = page.plan("methodology.gates.coverage_min", "90")
        page.finish(planned.turn)
        refused(page.code(planned.turn), 404, LOST)

    def test_no_address_in_the_private_network(self, page):
        page.phones.address = False
        turn = page.trust().turn
        assert page.signed(page.trust()).says == (
            "This Mac has no address in your private network now, so no other device could open "
            "Oracle. Connect it, then try again.")
        assert page.code(turn).sentence.startswith("No code was made, and no device is trusted. ")

    def test_it_could_not_be_made(self, page, monkeypatch):
        monkeypatch.setattr(page.phones, "issues", lambda *_: ("", 2))
        assert page.signed(page.trust()).says == (
            "No code was made, and no device is trusted. Try again, or make one at the Mac.")

    def test_where_no_passkey_can_be_asked(self, page):
        page.served.name = None
        planned = page.trust()
        assert not planned.signing.can and page.apply(planned.turn).status == 409


class TestOneLess:
    def test_it_is_free_and_at_once(self, page):
        planned = page.remove("tablet")
        assert (planned.locked, planned.says, planned.signing, planned.warning) == (
            False, None, None, None)
        assert (planned.where, planned.was, planned.becomes) == (
            "On this Mac", "“Ada’s iPad” is trusted.", "It is out, and sees nothing any more.")
        done = page.finish(planned.turn)
        assert (done.state, done.says, done.holds) == (
            "done", "“Ada’s iPad” is out. It sees nothing any more.", None)
        assert page.runs[0].argv[3:] == ("--json", "oracle", "web", "revoke", "--", "tablet")
        assert [one.name for one in page.trusted().devices] == ["Ada’s iPhone"]

    def test_it_is_not_there_any_more(self, page):
        refused(page.remove("nobody"), 404, NOT_TRUSTED)
        planned = page.remove("tablet")
        page.phones.known = page.phones.known[1:]
        refused(page.apply(planned.turn), 409, NOT_TRUSTED)

    def test_what_cannot_be_read_is_not_begun(self, page):
        planned = page.remove("tablet")
        page.phones.torn = True
        refused(page.apply(planned.turn), 409, UNREAD)

    def test_it_could_not_be_removed(self, page, monkeypatch):
        page.phones.stuck = True
        assert page.finish(page.remove("tablet").turn).says == (
            "It could not be removed, so it still sees Oracle. Try again, or remove it at the Mac.")
        page.phones.stuck = False

        def elsewhere(id_):
            page.phones.known = page.phones.known[1:]
            return "", 2
        monkeypatch.setattr(page.phones, "removes", elsewhere)
        assert page.finish(page.remove("tablet").turn).says == NOT_TRUSTED


class TestAPermission:
    @pytest.fixture(autouse=True)
    def given(self, page):
        page.phones.given = [Allowed("p1", "Bash(ls)"), Allowed("p2", "Bash(make test)")]

    def test_asked_about_and_taken_back(self, page):
        asked = page.permission("p1")
        assert asked.permission.line == "Bash(ls)" and asked.nonce
        left = page.take_back("p1", asked.nonce)
        assert [one.id for one in left.permissions] == ["p2"]

    def test_it_was_open_for_long_or_asked_about_elsewhere(self, page):
        asked = page.permission("p1")
        page.clock.now += 121
        says = "This was open for a while. Nothing was removed. Look again."
        refused(page.take_back("p1", asked.nonce), 409, says)
        first = page.permission("p1")
        page.permission("p1")
        refused(page.take_back("p1", first.nonce), 409, says)
        assert len(page.trusted().permissions) == 2

    def test_it_is_gone(self, page):
        refused(page.permission("p9"), 404, GONE)
        asked = page.permission("p1")
        page.phones.given = page.phones.given[1:]
        refused(page.take_back("p1", asked.nonce), 404, GONE)

    def test_the_mac_could_not_take_it_out(self, page):
        says = "It could not be taken out, so the agent goes on using it. Take it out at the Mac."
        page.phones.stuck = True
        refused(page.take_back("p1", page.permission("p1").nonce), 409, says)
        page.phones.stuck = False
        nonce = page.permission("p1").nonce
        page.phones.given, page.phones.take_back = page.phones.given, _torn
        refused(page.take_back("p1", nonce), 409, says)


def _torn(*_):
    raise OSError("no")


def test_every_sentence_is_in_plain_words(tmp_path, monkeypatch):
    made = Page({"Billing": make(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)
    made.phones.given = [replace(Allowed("p1", "Bash(ls)"), device_name="iPad")]
    shown = made.trusted()
    for text in (shown.asked, shown.unlisted, shown.signing, *(one.says for one in shown.devices),
                 *(one.says for one in shown.permissions), made.trust().becomes,
                 made.trust().warning):
        assert plain(text), text


def test_once_over_the_real_store_and_the_real_commands(tmp_path, monkeypatch, oracle_web):
    oracle_web.addresses = ["100.101.102.103"]
    made = Page({"Billing": make(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)
    made.clock.now, made.paired = time.time(), Held
    store = DeviceStore(oracle_home())
    book = PhoneRules(oracle_home())
    made.settings_page.phones._desk = PairedDevices(store, PhoneRuleDesk(
        book, lambda path, rule: ("removed", ""), lambda line: None))
    phone, _token = store.redeem(store.issue("iPhone").code)
    made.device = phone.id
    book.add({"device": phone.id, "device_name": phone.name, "project": "Billing",
              "rule": "Bash(ls)", "settings": "s.json"})
    (allowed,) = made.trusted().permissions
    assert allowed.says == "In Billing, from iPhone, today."

    turn = made.trust().turn
    assert made.signed(made.trust()).says == "The code is there."
    code = made.code(turn)
    assert code.state == "open" and code.link.endswith(code.code) and code.code[5] == "-"
    other, _token = store.redeem(code.code)
    assert made.code(turn).says == f"“{other.name}” is trusted now. It sees every project."
    assert made.finish(made.remove(other.id).turn).state == "done"
    assert [one.id for one in made.trusted().devices] == [phone.id]

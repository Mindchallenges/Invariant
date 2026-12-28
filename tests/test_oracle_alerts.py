"""BUG_237: how each paired device stands with alerts, and that none is lost in
silence: every way a subscription ends is told and audited, and why a device's
last one ended is kept. ``oracle/alerts``, ``oracle/push``, ``cli/alerts_wiring``."""

from __future__ import annotations

import json
import time

import pytest
from test_oracle_push import (
    APPLE,
    GOOGLE,
    NOW,
    ORIGIN,
    Browser,
    Post,
    _alert,
    _notifier,
)

from invariant.cli import alerts_wiring as wiring
from invariant.core.errors import StateError
from invariant.oracle import alerts, push
from invariant.oracle.devices import DeviceStore
from invariant.oracle.hostcards import Unheard
from invariant.oracle.notify import NobodyToNotify, NotifyError
from invariant.oracle.webactions import AUDIT_FILE

pytestmark = pytest.mark.skipif(push.unavailable() is not None,
                                reason="cryptography is not installed")
AT = "2026-10-22T03:33:20+00:00"


@pytest.fixture
def home(tmp_path):
    return tmp_path / "home"


@pytest.fixture
def told():
    return []


@pytest.fixture
def book(home, told):
    made = push.PushBook(home, clock=lambda: NOW, ended=told.append)
    made.ensure_key()
    return made


def on(book, device, endpoint=APPLE):
    book.subscribe(device, push.check_subscription(Browser(endpoint).subscription()), ORIGIN)


def pair(home, name="iPhone"):
    store = DeviceStore(home)
    store.redeem(store.issue(name).code)
    return next(one for one in store.devices() if one.name == name)


def gone(endpoint=APPLE):
    return push.Delivery(endpoint, ok=False, gone=True, status=410)


# -- how a device stands ---------------------------------------------------------------------


@pytest.mark.parametrize(("rows", "ended", "stands"), [
    ([{}], None, alerts.Standing("iPhone", alerts.ON)),
    ([{"last_error": "503", "last_error_at": AT}, {"last_ok": AT}], None,
     alerts.Standing("iPhone", alerts.ON)),
    ([{"last_error": "503", "last_error_at": AT}], {"why": "gone", "at": AT},
     alerts.Standing("iPhone", alerts.FAILING, AT, "503")),
    ([], {"why": alerts.GONE, "at": AT}, alerts.Standing("iPhone", alerts.LOST, AT)),
    ([], {"why": alerts.TURNED_OFF, "at": AT}, alerts.Standing("iPhone", alerts.OFF, AT)),
    ([], {"why": alerts.MOVED, "at": AT}, alerts.Standing("iPhone", alerts.MOVED_ON, AT)),
    ([], None, alerts.Standing("iPhone", alerts.NEVER)),
    ([], "no note", alerts.Standing("iPhone", alerts.NEVER)),
])
def test_each_device_stands_where_its_subscriptions_and_their_end_say(rows, ended, stands):
    found = alerts.standings({"d1": "iPhone"}, [{"device": "d1", **row} for row in rows],
                             {} if ended is None else {"d1": ended})
    assert found == (stands,)
    assert alerts.reaches(found) is (stands.state == alerts.ON)


def test_without_a_key_nothing_can_be_sent_so_nobody_is_reached(home):
    book = push.PushBook(home)
    on(book, "d1")
    assert book.standings({"d1": "iPhone"}) == (alerts.Standing("iPhone", alerts.NEVER),)


# -- every way one ends ---------------------------------------------------------------------------


def test_one_the_push_service_dropped_is_told_and_its_device_lost_them(book, told):
    on(book, "d1")
    on(book, "d1", GOOGLE)
    book.record([gone()])
    assert told == [alerts.Ended("d1", alerts.GONE, 1, 410)]
    assert book.standings({"d1": "iPhone"})[0].state == alerts.ON
    book.record([gone(GOOGLE)])
    assert told[1:] == [alerts.Ended("d1", alerts.GONE, 0, 410)]
    assert book.standings({"d1": "iPhone"}) == (alerts.Standing("iPhone", alerts.LOST, AT),)
    assert book.for_device("d1") == {"on": False, "count": 0, "error": None, "lost": True}
    on(book, "d1")
    assert book.standings({"d1": "iPhone"})[0].state == alerts.ON
    assert "d1" not in book._document()["ended"]


def test_turning_them_off_is_no_loss(book, told):
    on(book, "d1")
    assert book.unsubscribe("d1", "https://elsewhere.example/") == 0 and told == []
    assert book.unsubscribe("d1", None) == 1
    assert told == [alerts.Ended("d1", alerts.TURNED_OFF, 0)]
    assert book.standings({"d1": "iPhone"})[0].state == alerts.OFF
    assert book.for_device("d1")["lost"] is False


def test_a_revoked_device_leaves_nothing_behind(book, told):
    on(book, "d1")
    book.drop_device("d1")
    assert told == [alerts.Ended("d1", alerts.REVOKED, 0)]
    assert book._document()["ended"] == {}


def test_a_browser_paired_anew_takes_its_alerts_along(book, told):
    on(book, "old")
    on(book, "new")
    assert told == [alerts.Ended("old", alerts.MOVED, 0)]
    assert [one.state for one in book.standings({"old": "iPhone", "new": "Phone"})] == [
        alerts.MOVED_ON, alerts.ON]


def test_the_same_browser_subscribing_again_ends_nothing(book, told):
    on(book, "d1")
    on(book, "d1")
    assert told == [] and len(book.subscriptions()) == 1


def test_a_fifth_takes_the_oldests_place_and_says_so(book, told):
    for number in range(push.MAX_PER_DEVICE + 1):
        on(book, "d1", f"{APPLE}{number}")
    assert told == [alerts.Ended("d1", alerts.FULL, push.MAX_PER_DEVICE)]
    assert "ended" not in book._document()


def test_a_store_from_before_reads_as_it_did_and_a_broken_one_is_refused(home):
    path = home / push.PUSH_FILE
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"version": 1, "vapid": {"private": "x", "public": "y"},
                                "subscriptions": [{"device": "d1", "endpoint": APPLE}]}))
    book = push.PushBook(home)
    assert book.for_device("d1")["on"] is True
    assert book.standings({"d1": "iPhone", "d2": "iPad"}) == (
        alerts.Standing("iPhone", alerts.ON), alerts.Standing("iPad", alerts.NEVER))
    path.write_text('{"version": 1, "ended": []}')
    with pytest.raises(StateError, match="what ended"):
        book.standings({})


# -- put together: the audit, and what doctor says --------------------------------------------------


def audited(home) -> list[dict]:
    return [json.loads(line) for line in (home / AUDIT_FILE).read_text().splitlines()]


def test_each_end_has_its_line_with_the_devices_name_and_no_address(home):
    phone = pair(home)
    book = wiring.book(home)
    book.ensure_key()
    on(book, phone.id)
    with pytest.raises(NotifyError):
        push.PushNotifier(book, DeviceStore(home), Post(410)).notify(_alert())
    (line,) = audited(home)
    assert line.pop("at")
    assert line == {"event": "alerts-ended", "device": phone.id, "device_name": "iPhone",
                    "why": "gone", "status": 410, "left": 0}
    assert "https" not in (home / AUDIT_FILE).read_text()


def test_a_revoked_devices_line_has_its_name_all_the_same(home):
    phone = pair(home)
    on(wiring.book(home), phone.id)
    DeviceStore(home).revoke(phone.id)
    wiring.book(home, known=phone).drop_device(phone.id)
    (line,) = audited(home)
    assert (line["why"], line["device_name"]) == ("revoked", "iPhone") and "status" not in line


def test_a_line_that_cannot_be_written_costs_the_drop_nothing(home, monkeypatch, capsys):
    phone = pair(home)
    on(wiring.book(home), phone.id)
    monkeypatch.setattr(wiring.AuditLog, "record",
                        lambda self, line: (_ for _ in ()).throw(StateError("full")))
    assert wiring.book(home).unsubscribe(phone.id, None) == 1
    assert push.PushBook(home).subscriptions() == []
    assert "alerts of iPhone ended (off)" in capsys.readouterr().err
    (home / "web" / "devices.json").write_text("[]")
    on(wiring.book(home), phone.id)
    wiring.book(home).unsubscribe(phone.id, None)
    assert f"alerts of {phone.id} ended" in capsys.readouterr().err


def test_the_user_is_reached_only_where_that_is_known(home, monkeypatch):
    assert not wiring.reached(home) and not wiring.paired(home)
    phone = pair(home)
    assert wiring.paired(home) and not wiring.reached(home)
    book = wiring.book(home)
    book.ensure_key()
    on(book, phone.id)
    assert wiring.reached(home)
    book.record([push.Delivery(APPLE, ok=False, error="the push service answered 503")])
    assert not wiring.reached(home)
    book.record([push.Delivery(APPLE, ok=True)])
    assert wiring.reached(home)
    monkeypatch.setattr(wiring, "unavailable", lambda: "no cryptography")
    assert not wiring.reached(home)
    monkeypatch.undo()
    (home / push.PUSH_FILE).write_text("[]")
    assert not wiring.reached(home)
    (home / "web" / "devices.json").write_text("[]")
    assert wiring.paired(home) and not wiring.reached(home)


def test_doctor_says_how_each_stands_and_warns_where_nobody_is_reached(home, monkeypatch):
    assert wiring.check(home) is None
    phone, book = pair(home), wiring.book(home)
    book.ensure_key()
    said, warns = wiring.check(home)
    assert warns and said.startswith("no paired device gets alerts: iPhone has none")
    assert "Settings" in said
    on(book, phone.id)
    assert wiring.check(home) == ("iPhone gets them", False)
    book.record([gone()])
    said, warns = wiring.check(home)
    assert warns and "iPhone lost them (20" in said
    on(book, phone.id)
    book.unsubscribe(phone.id, None)
    said, warns = wiring.check(home)
    assert not warns and "iPhone has them off" in said          # the user's own choice
    on(book, "another")
    on(book, phone.id)
    on(book, "another")
    book.drop_device("another")                                 # paired anew, then removed
    said, warns = wiring.check(home)
    assert warns and "iPhone has none since its browser was paired anew" in said
    monkeypatch.setattr(wiring, "unavailable", lambda: "no cryptography")
    assert wiring.check(home) == ("no paired device gets alerts: no cryptography", True)
    (home / push.PUSH_FILE).write_text("[]")
    said, warns = wiring.check(home)
    assert warns and said.startswith("cannot be read")


def test_how_they_stand_while_they_reach_nobody(home, monkeypatch):
    """What the first screen says of it (DEC_ADR_045_I27B)."""
    def said(secure=True):
        return wiring.unheard(home, secure)

    assert said() == Unheard()                      # no device is there to be told
    phone, book = pair(home), wiring.book(home)
    book.ensure_key()
    assert said() == Unheard(none=True) and said(False) == Unheard(none=True, why="http")
    on(book, phone.id)
    assert said() == said(False) == Unheard()       # what is on arrives without a certificate too
    monkeypatch.setattr(wiring, "unavailable", lambda: "no cryptography")
    assert said() == Unheard(on=True, why="part")
    monkeypatch.undo()
    book.record([push.Delivery(APPLE, ok=False, error="the push service answered 503")])
    assert said() == Unheard(failing=("iPhone",), on=True)
    book.record([gone()])
    (dropped,) = said().lost
    assert (dropped.name, said()) == ("iPhone", Unheard(lost=(dropped,), none=True))
    assert abs(dropped.since - time.time()) < 600
    on(book, phone.id)
    book.unsubscribe(phone.id, None)
    assert said() == Unheard()                      # turned off everywhere: the user's own choice
    (home / push.PUSH_FILE).write_text("[]")
    assert said() == Unheard()                      # Settings says that it cannot be read


# -- one channel at a time -----------------------------------------------------------------------------


def test_a_notice_for_one_channel_goes_to_that_one_and_answers_for_it(home):
    from dataclasses import replace

    from invariant.oracle.notify import MAC, PUSH, FanOutNotifier, RecordingNotifier

    mac = RecordingNotifier()
    fan = FanOutNotifier([(MAC, mac), (PUSH, _notifier(home, Post()))])
    with pytest.raises(NobodyToNotify):
        fan.notify(replace(_alert(), only=PUSH))
    assert mac.sent == [] and [one.channel for one in fan.last] == [PUSH]
    fan.notify(replace(_alert(), only=MAC))
    assert len(mac.sent) == 1 and [one.channel for one in fan.last] == [MAC]


# -- the device in hand, for the app (ADR-045 I18B) ------------------------------------------------


@pytest.fixture
def two(home):
    """Two devices that have alerts on, and what reaches the push services."""
    phone, tablet = pair(home), pair(home, "iPad")
    desk = wiring.DeviceAlerts(home, Post())
    desk.key()
    desk.on(phone.id, Browser(APPLE).subscription(), "https://oracle.example")
    desk.on(tablet.id, Browser(GOOGLE).subscription(), "https://oracle.example")
    return phone.id, tablet.id


def test_a_device_turns_its_own_alerts_on_and_off(home, two):
    phone, tablet = two
    desk = wiring.DeviceAlerts(home, Post())
    assert desk.can() is True
    assert desk.key() == push.PushBook(home).key()["public"]
    assert (desk.stands(phone)["on"], desk.stands(phone)["lost"]) == (True, False)
    assert {row["origin"] for row in push.PushBook(home).subscriptions()} == {
        "https://oracle.example"}
    desk.off(phone, None)
    assert desk.stands(phone)["on"] is False and desk.stands(tablet)["on"] is True
    assert [line["device_name"] for line in audited(home)] == ["iPhone"]
    desk.off(tablet, "https://another.example")
    assert desk.stands(tablet)["on"] is True


def test_a_subscription_no_push_service_gave_is_refused(home, two):
    with pytest.raises(push.PushError):
        wiring.DeviceAlerts(home, Post()).on(
            two[0], Browser("https://example.org/x").subscription(), "https://oracle.example")


def test_a_test_goes_to_the_device_in_hand_alone(home, two):
    post = Post(201)
    assert wiring.DeviceAlerts(home, post).test(two[0], "A test.") is True
    assert [call["url"] for call in post.calls] == [APPLE]


def test_a_test_that_does_not_arrive_is_not_said_to_have_gone(home, two):
    """What became of the device by it is in how it stands."""
    phone, tablet = two

    def tried(*answers) -> tuple[bool, bool, bool]:
        desk = wiring.DeviceAlerts(home, Post(*answers))
        went = desk.test(phone, "A test.")
        return went, desk.stands(phone)["on"], desk.stands(phone)["lost"]

    assert tried(503) == tried(OSError("no route")) == (False, True, False)
    assert tried(410) == tried() == (False, False, True)
    assert wiring.DeviceAlerts(home, Post()).stands(tablet)["on"] is True


def test_what_the_mac_cannot_do_or_read(home, two, monkeypatch):
    desk = wiring.DeviceAlerts(home, Post())
    (home / push.PUSH_FILE).write_text("[]")
    for asked in (desk.key, lambda: desk.stands(two[0])):
        with pytest.raises(StateError):
            asked()
    monkeypatch.setattr(wiring, "unavailable", lambda: "web push needs the cryptography package")
    assert desk.can() is False


# -- what the app's first screen asks of them (ADR-045 I27) ------------------------------------


def test_who_lost_them_is_named_only_where_nobody_gets_any(home):
    def lost() -> tuple[str, ...]:
        return tuple(one.name for one in wiring.unheard(home, True).lost)

    assert lost() == ()                                  # no device is there
    phone, mac = pair(home, "Ada’s iPhone"), pair(home, "Ada’s Mac")
    book = wiring.book(home)
    book.ensure_key()
    assert lost() == ()                                  # none had any, so none lost them
    on(book, phone.id)
    on(book, mac.id, GOOGLE)
    book.record([gone()])
    assert lost() == ()                                  # the other one still gets them
    book.record([gone(GOOGLE)])
    assert lost() == ("Ada’s iPhone", "Ada’s Mac")
    on(book, mac.id, GOOGLE)
    book.unsubscribe(mac.id, None)
    assert lost() == ("Ada’s iPhone",)                   # turned off there: the user's choice
    (home / push.PUSH_FILE).write_text("{not json")
    assert lost() == ()                                  # nobody can say it: Settings does

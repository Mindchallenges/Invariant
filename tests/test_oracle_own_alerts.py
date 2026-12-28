"""ADR-045 I18B: the alerts of the device that asks, and of no other.

The Mac's book of them is stood in for (``settings_page.Subscribed``); that the real one
takes, drops and sends is ``test_oracle_alerts``'s and ``test_oracle_push``'s.
"""

from __future__ import annotations

import pytest
from settings_page import Page, a_signer
from settings_projects import make
from webauthn_fake import RP_ID

from invariant.core.plainwords import plain
from invariant.oracle import ownalerts
from invariant.oracle.contract.alerts import Alerts

NO_SECURE = "This page has no secure connection, so alerts cannot be turned on from here."
NO_PART = ("This Mac cannot send alerts: a part they need is missing there. To see which, run on the Mac: "
           "invariant doctor.")
UNREAD = ("What the Mac keeps of the alerts cannot be read. To see why, run on the Mac: invariant "
          "doctor.")
KEY = "BPublicKeyOfThisMac"
OFF, ON = "They are off.", "They are on."


@pytest.fixture
def page(tmp_path, monkeypatch):
    return Page({"Billing": make(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)


def refused(answer, sentence):
    assert (answer.status, answer.sentence) == (409, sentence)


def row(page, **more):
    shown = page.ask("GET", "/settings", **more)
    return next(row for g in shown.groups for row in g.rows if row.key == "door.alerts")


def test_off_on_and_off_again(page):
    assert page.alerts() == Alerts(False, True, None, KEY, OFF)
    assert page.alerts_on() == Alerts(True, True, None, KEY, ON)
    assert page.book.book["phone"] == [({
        "endpoint": "https://push.example.invalid/1", "keys": {"p256dh": "p", "auth": "a"}},
        f"https://{RP_ID}")]
    assert page.alerts_off() == Alerts(False, True, None, KEY, OFF)


def test_one_device_says_nothing_of_another(page):
    page.alerts_on()
    assert page.alerts(device="tablet").on is False
    page.alerts_off(device="tablet")
    assert page.alerts().on
    assert (row(page).value, row(page, device="tablet").value) == ("On", "Off")


def test_one_subscription_of_two_is_dropped(page):
    page.alerts_on()
    page.alerts_on("https://push.example.invalid/2")
    assert page.alerts_off("https://push.example.invalid/1").on
    assert page.alerts_off("https://push.example.invalid/2").on is False


def test_its_row_has_a_sheet_of_the_apps_own(page):
    assert (row(page).name, row(page).value, row(page).opens, row(page).lock) == (
        "Alerts on this device", "Off", None, "free")
    assert page.one("door.alerts").status == 404


def test_the_service_dropped_the_device(page):
    page.book.lost.add("phone")
    assert page.alerts() == Alerts(
        False, True, None, KEY,
        "They were lost: this device was dropped by the service that brings them.")
    assert page.alerts_on().says == ON


def test_the_last_one_did_not_arrive(page):
    page.alerts_on()
    page.book.error["phone"] = "410 Gone"
    assert page.alerts().says == (
        "They are on, but the last one did not arrive. What the Mac wrote down: “410 Gone”.")


@pytest.mark.parametrize("how, why, says", [
    ("http", NO_SECURE, ON), ("mac", NO_PART, "They are on, but this Mac can send none now.")])
def test_where_none_can_be_had(page, how, why, says):
    """Over plain HTTP those that are on arrive all the same."""
    page.alerts_on()
    if how == "http":
        page.served.name = None
    else:
        page.book.able = False
    assert page.alerts() == Alerts(True, False, why, None, says)
    refused(page.alerts_on("https://push.example.invalid/2"), why)
    assert len(page.book.book["phone"]) == 1
    # Whatever else does not work, they can be turned off.
    assert page.alerts_off().on is False


def test_a_browser_whose_service_is_not_known(page):
    page.book.unknown = True
    answer = page.alerts_on()
    refused(answer, "The Mac cannot send alerts to this browser: it does not know the service "
                    "that would bring them. Nothing was changed.")


def test_a_test_goes_to_this_device_alone(page):
    refused(page.alerts_test(), "They are off, so nothing was sent.")
    page.alerts_on()
    page.alerts_on(device="tablet")
    assert page.alerts_test().says == ON
    assert page.book.sent == [("phone", "This is the test you asked for. Your calls come here.")]


def test_a_test_that_did_not_go(page):
    page.alerts_on()
    page.book.fails = lambda device: None
    refused(page.alerts_test(), "It did not go: the service that brings the alerts did not take "
                                "it or could not be reached. Try again in a minute.")
    assert page.alerts().on


def test_a_test_by_which_the_device_was_dropped(page):
    page.alerts_on()
    page.book.fails = page.book.dropped
    refused(page.alerts_test(), "It did not go, since this device was dropped. Turn them on again.")
    assert (page.alerts().on, page.alerts().says) == (
        False, "They were lost: this device was dropped by the service that brings them.")


def test_a_test_from_a_mac_that_can_send_none(page):
    page.alerts_on()
    page.book.able = False
    refused(page.alerts_test(), NO_PART)
    assert page.book.sent == []


def test_a_test_goes_from_a_page_over_plain_http_too(page):
    page.alerts_on()
    page.served.name = None
    assert page.alerts_test().says == ON and len(page.book.sent) == 1


def test_turned_off_while_the_test_was_on_its_way(page):
    page.alerts_on()
    page.book.fails = lambda device: page.book.off(device, None)
    refused(page.alerts_test(), "They are off, so nothing was sent.")


def test_a_book_that_cannot_be_read(page):
    page.alerts_on()
    page.book.torn = True
    for answer in (page.alerts(), page.alerts_on(), page.alerts_off(), page.alerts_test()):
        refused(answer, UNREAD)
    assert row(page).value == "Cannot be read"


def test_it_says_it_in_plain_words():
    said = [value for name, value in vars(ownalerts).items()
            if name.isupper() and isinstance(value, str)]
    # What is to be run on the Mac is a line, and no plain word.
    assert len(said) > 8 and all(plain(one.removesuffix(" invariant doctor.")) for one in said)

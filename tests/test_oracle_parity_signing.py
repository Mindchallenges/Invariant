"""The app against today's page, items 10 and 14 of the parity list (ADR-045 I27): what is
signed, declined and asked for in another way, a passkey made, approved and refused, who can
sign, and what was always allowed from a device.

Everything goes through the web agent itself, over HTTPS and by ``/api/v1``, as a phone asks.
Beside them, what of the rest no other test holds by itself.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from types import SimpleNamespace
from urllib.parse import urlencode

import pytest
from parity_rest import REQUEST
from settings_page import Page, a_signer
from settings_projects import make as a_project
from signoffs_page import SHOWN, Desk, ways
from tasks_page import TaskMac, step
from test_oracle_reads import NOW, signal
from test_oracle_signoffs import COMMANDS
from test_oracle_web import TS4, TS_NAME, _served
from webauthn_fake import RP_ID, Authenticator, b64url

from invariant.cli.device_wiring import PairedDevices
from invariant.core import home
from invariant.core.signing import Assertion, unb64url
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.phonerules import PhoneRuleDesk, PhoneRules
from invariant.oracle.web import Request, WebApp

#: How the phone names the Mac.
HOST = f"{TS_NAME}:7341"


class Phones:
    """Trusted devices of one Mac, each asking the web agent as its browser does."""

    def __init__(self, folder, store: DeviceStore, group, clock) -> None:
        def nothing():
            raise AssertionError("no route here reads the projects")

        self.app = WebApp(store, nothing, [TS4], clock=clock, nonce=lambda: "N0NCE",
                          groups=(group,), served=_served(folder)[0])
        self.store = store

    def trusts(self, name: str) -> str:
        return self.store.redeem(self.store.issue(name).code)[1]

    def get(self, token: str, path: str, status: int = 200, **query):
        return self._read(self.app.handle(Request(
            "GET", f"/api/v1{path}?{urlencode(query)}", self._as(token))), status)

    def post(self, token: str, path: str, body, status: int = 200):
        return self._read(self.app.handle(Request(
            "POST", f"/api/v1{path}", {**self._as(token), "origin": f"https://{HOST}",
                                       "content-type": "application/json"},
            json.dumps(body).encode())), status)

    @staticmethod
    def _as(token: str) -> dict[str, str]:
        return {"host": HOST, "cookie": f"{COOKIE_NAME}={token}"}

    @staticmethod
    def _read(response, status):
        body = json.loads(response.body)
        assert response.status == status, body
        return body["data" if status == 200 else "error"]


@pytest.fixture
def desk(tmp_path, monkeypatch):
    return Desk(tmp_path, monkeypatch)


@pytest.fixture
def phones(tmp_path, desk):
    return Phones(tmp_path, desk.store, desk.contribution.routes, lambda: desk.now)


def given(ask, key: Authenticator) -> dict:
    """What the device's passkey answers to ``ask``."""
    return {"request": ask["request"], **key.get(unb64url(ask["challenge"]))}


# -- item 10: what is asked, and the answers -------------------------------------------------------


@pytest.mark.parametrize("command", REQUEST)
def test_item_10_each_command_todays_page_words(desk, command):
    """Each has a title of its own, and what is signed as a table or, where nobody can name it,
    by its lines."""
    found = desk.look(desk.files(command, COMMANDS[command][0]))
    assert found.title != desk.look(desk.files("something new", {})).title
    assert found.title.endswith("?") and found.does and found.lines == SHOWN


def test_item_10_a_request_whole(desk, phones):
    """The app says all that the desk knows of a request, which is what today's page draws."""
    asked = desk.files(given=ways())
    desk.now += 12 * 60
    (known,) = desk.page.view(RP_ID)["requests"]
    found = phones.get(phones.trusts("Ada’s phone"), "/signing/request", id=asked.id)
    assert found["id"] == known["id"] and found["name"] == "Billing"
    assert known["project"] == "example.org/acme/Billing"
    assert found["lines"] == known["shown"]
    assert found["ask"] == {"request": asked.id, "challenge": known["challenge"],
                            "keys": known["keys"], "rp_id": known["rp_id"]}
    assert found["reason"] == known["reason"] and known["who"] in found["who"]
    assert (found["since"], found["ends"]) == (known["when"], known["expires"])
    assert found["does"] and found["title"].endswith("?") and "waits for your yes or no" in found["says"]
    technical = {one["name"]: one["value"] for one in found["technical"]}
    assert (technical["Request"], technical["Command"], technical["Project"]) == (
        asked.id, known["command"], known["project"])
    (card,) = desk.cards()
    assert card.still == "What it allows waits until you have signed." and card.since == known["when"]


def test_item_10_signed(desk, phones):
    asked = desk.files(given=ways())
    phone = phones.trusts("Ada’s phone")
    found = phones.get(phone, "/signing/request", id=asked.id)
    signed = phones.post(phone, "/signing/sign", given(found["ask"], desk.keys["Ada"]))
    assert (signed["state"], signed["said"]["over"], signed["said"]["title"]) == (
        "signed", "Signed as Ada", "A one-time pass")
    # The waiting command has the signature it verifies, and nothing is asked any more.
    kept, _at = desk.kept.signature(asked.id)
    assert isinstance(kept, Assertion) and desk.cards() == ()
    assert phones.get(phone, "/signing/request", id=asked.id) == signed


def test_item_10_declined_with_a_note(desk, phones):
    asked = desk.files(given=ways())
    phone = phones.trusts("Ada’s phone")
    declined = phones.post(phone, "/signing/decline",
                           {"request": asked.id, "note": "Fix the cause.", "way": None})
    assert (declined["state"], declined["said"]["note"], declined["ask"]) == (
        "declined", "Fix the cause.", None)
    assert desk.kept.declined(asked.id).note == "Fix the cause."
    assert desk.kept.signature(asked.id) is None and desk.cards() == ()


def test_item_10_another_way_asked_for(desk, phones):
    asked = desk.files(given=ways())
    phone = phones.trusts("Ada’s phone")
    offered = [way["id"] for way in phones.get(phone, "/signing/request", id=asked.id)["others"]["open"]]
    assert "file" in offered and "once" not in offered
    after = phones.post(phone, "/signing/decline",
                        {"request": asked.id, "note": "Only this file.", "way": "file"})
    assert (after["said"]["way"], after["said"]["says"]) == (
        "Give this file a standing pass", ["The agent will send you a new request."])
    told = desk.kept.declined(asked.id)
    assert (told.note, told.route["id"]) == ("Only this file.", "file")


# -- item 10: a passkey, and who can sign ---------------------------------------------------------------


def makes(phones: Phones, token: str, name: str = "Ada") -> tuple[Authenticator, dict]:
    """A passkey made on the device, and who can sign as that device then reads it."""
    begun = phones.post(token, "/signing/signers/begin", {})
    key = Authenticator()
    made, client = key.create(unb64url(begun["challenge"]))
    return key, phones.post(token, "/signing/signers/add", {
        "challenge_id": begun["challenge_id"], "name": name, "attestation_object": b64url(made),
        "client_data_json": b64url(client)})


def test_item_10_a_passkey_made_and_approved(desk, phones):
    phone, tablet = phones.trusts("Ada’s phone"), phones.trusts("Ada’s tablet")
    key, after = makes(phones, tablet)
    assert after["here"]["has"] is False and [one["name"] for one in after["keys"]] == ["Ada"]
    seen = phones.get(phone, "/signing/signers")
    (new,) = seen["waiting"]
    assert (new["name"], new["device"]) == ("Ada", "Ada’s tablet")
    assert seen["says"].startswith("One device waits for your yes.")
    approved = phones.post(phone, "/signing/signers/approve", given(new["ask"], desk.keys["Ada"]))
    assert approved["waiting"] == [] and len(approved["keys"]) == 2
    assert [one["devices"] for one in approved["keys"]] == [["Ada’s phone"], ["Ada’s tablet"]]
    # It signs now: the next request is for both, as the user's own file has them.
    desk.signers = list(map(asdict, home.signers_of(home.load_user_config())))
    asked = desk.files(given=ways())
    found = phones.get(tablet, "/signing/request", id=asked.id)
    assert key.key_id in found["ask"]["keys"]
    assert phones.post(tablet, "/signing/sign", given(found["ask"], key))["state"] == "signed"


def test_item_10_a_passkey_refused(desk, phones):
    phone, tablet = phones.trusts("Ada’s phone"), phones.trusts("Ada’s tablet")
    makes(phones, tablet)
    (new,) = phones.get(phone, "/signing/signers")["waiting"]
    after = phones.post(phone, "/signing/signers/refuse", {"pending": new["pending"]})
    assert after["waiting"] == [] and len(after["keys"]) == 1 and desk.kept.registrations() == []
    phones.post(phone, "/signing/signers/approve", given(new["ask"], desk.keys["Ada"]), 404)


def test_item_10_who_can_sign(desk, phones):
    phone = phones.trusts("Ada’s phone")
    (known,) = desk.page.view(RP_ID)["registered"]
    (key,) = phones.get(phone, "/signing/signers")["keys"]
    assert (key["name"], key["added"], key["last"]) == (known["name"], "2 December", None)
    assert known["added"] == "2026-12-02"


# -- item 14: what was always allowed from a device -------------------------------------------------------


@pytest.fixture
def permitted(tmp_path, monkeypatch):
    """The settings over the real list of the permissions and a trusted phone. ``settings`` is what
    the project's own file still allows."""
    page = Page({"Billing": a_project(tmp_path / "billing", "Billing")}, a_signer(), monkeypatch)
    page.clock.now = NOW
    store, lines, settings = DeviceStore(tmp_path / "home", clock=page.clock), [], {"Bash(ls)", "Bash(make test)"}
    book = PhoneRules(tmp_path / "home", clock=page.clock)

    def remove_rule(path, rule):
        assert path == "/work/billing/settings.json"
        there = rule in settings
        settings.discard(rule)
        return ("removed" if there else "gone"), ""

    page.settings_page.phones._desk = PairedDevices(store, PhoneRuleDesk(book, remove_rule, lines.append))
    phones = Phones(tmp_path, store, page.settings_page.routes(), page.clock)
    token = phones.trusts("Ada’s iPhone")
    (phone,) = store.devices()
    for rule in ("Bash(ls)", "Bash(make test)"):
        book.add({"device": phone.id, "device_name": phone.name, "project": "Billing", "rule": rule,
                  "settings": "/work/billing/settings.json"})
    return SimpleNamespace(phones=phones, token=token, book=book, settings=settings, lines=lines)


def test_item_14_the_permissions_with_their_device(permitted):
    shown = permitted.phones.get(permitted.token, "/devices")
    assert [(one["line"], one["says"]) for one in shown["permissions"]] == [
        ("Bash(make test)", "In Billing, from Ada’s iPhone, today."),
        ("Bash(ls)", "In Billing, from Ada’s iPhone, today.")]
    assert shown["unlisted"] == (
        "What was allowed at the Mac is not listed here. Left alone, each permission stays.")


def _taken_back(on, line: str, status: int = 200):
    """The permission of ``line``: asked about, then taken back."""
    listed = on.phones.get(on.token, "/devices")["permissions"]
    asked = on.phones.get(on.token, "/devices/permission",
                          id=next(one["id"] for one in listed if one["line"] == line))
    assert asked["permission"]["line"] == line
    return on.phones.post(on.token, "/devices/permission/remove",
                          {"id": asked["permission"]["id"], "nonce": asked["nonce"]}, status)


def test_item_14_one_taken_back(permitted):
    left = _taken_back(permitted, "Bash(ls)")
    assert [one["line"] for one in left["permissions"]] == ["Bash(make test)"]
    assert permitted.settings == {"Bash(make test)"}
    assert [(line["event"], line["outcome"]) for line in permitted.lines] == [("rule-removed", "removed")]


def test_item_14_one_that_was_gone_already(permitted):
    permitted.settings.discard("Bash(ls)")          # taken out at the Mac
    assert _taken_back(permitted, "Bash(ls)", 404) == (
        "This permission is not there any more. The agent asks you already.")
    assert [rule.rule for rule in permitted.book.rules()] == ["Bash(make test)"]


# -- what of the rest no other test holds -----------------------------------------------------------------


@pytest.mark.parametrize("reason", ["rerun_unscoped", "rerun_unrecorded"])
def test_tests_the_page_cannot_run_again(tmp_path, reason):
    task = TaskMac(tmp_path, signals=[signal("error", "tests")],
                   recommendation=step(kind="info", argv=[], reason=reason)).look()
    assert "Its tests can only be run again in its own conversation, on the Mac." in task.going

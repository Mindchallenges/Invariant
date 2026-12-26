"""One more device trusted on the word of another (ADR-045 I19B): ``oracle web pair --to``.

The request, the signature, then the code, by the command itself. The phone is
``webauthn_fake``'s passkey, signing from the sleep seam, and the home a temporary one
(``conftest``). What nothing may hold is asked of every file of that home: the code and
its link.
"""

from __future__ import annotations

import json

import pytest
from test_adr_037_signed_rulings import Phone, _config, _signer
from web_seams import builds_seam, speech_seam  # noqa: F401
from webauthn_fake import Authenticator

from invariant.cli import main as cli
from invariant.cli import setting_wiring
from invariant.core.home import invariant_home
from invariant.core.signingstore import signing_home
from invariant.oracle.devices import DeviceStore, display_code
from invariant.oracle.home import oracle_home

TS4 = "100.101.102.103"
WARNING = "WARNING: That device can then read every project and talk to its agents."
WORDS = ("oracle", "web", "pair", "--to", "owner")


@pytest.fixture
def phone(monkeypatch, oracle_web):
    """A Mac in the private network with one signer, who signs at the first wait."""
    oracle_web.addresses = [TS4]
    auth = Authenticator()
    _config([_signer(auth)])
    return Phone(auth, monkeypatch)


@pytest.fixture
def told(monkeypatch):
    sent: list = []
    monkeypatch.setattr(cli, "_signing_announce", sent.append)
    return sent


def pair(capsys, *more):
    status = cli.main(["--json", *WORDS, *more])
    out = capsys.readouterr()
    return status, json.loads(out.out), out.err


def requests() -> list:
    return signing_home()._requests()


def store() -> DeviceStore:
    return DeviceStore(oracle_home())


def test_the_code_is_made_once_it_is_signed(phone, capsys, told):
    status, done, err = pair(capsys)
    assert status == 0 and done["written"] and done["refused"] is None
    assert set(done) == {"written", "refused", "signed", "id", "code", "name", "expires", "links"}
    assert done["links"] == [f"http://{TS4}:7341/pair?code={display_code(done['code'])}"]
    assert store().is_open(done["id"]) and store().pending() == 1
    (asked,) = told
    assert "waiting for a signature" in err and asked.id in err


def test_the_request_says_what_it_does_and_the_warning(phone, capsys, told):
    pair(capsys, "--name", "Ada's iPad", "--ttl", "120")
    plan = told[0].plan
    assert plan["command"] == "oracle web pair" and plan["question"] == "Trust one more device?"
    assert plan["shown"][0] == "Trust one more device" and WARNING in plan["shown"]
    assert f"WARNING: {plan['payload']['warning']}" == WARNING
    assert any("Ada's iPad" in line for line in plan["shown"])
    assert any("2 minutes" in line for line in plan["shown"])


def test_neither_the_code_nor_the_link_is_kept_or_said_on_the_way(phone, capsys):
    _status, done, err = pair(capsys)
    held = [path.read_bytes() for top in (invariant_home(), oracle_home())
            for path in top.rglob("*") if path.is_file()]
    log = (invariant_home() / "signed-rulings.jsonl").read_text()
    assert held and done["signed"] in log and "Trust one more device" in log
    for secret in (done["code"], display_code(done["code"]), done["links"][0]):
        assert all(secret.encode() not in one for one in held)
        assert secret not in err


def test_no_code_is_made_before_the_signature(phone, capsys, monkeypatch):
    seen = []
    monkeypatch.setattr(cli, "_signing_sleep", lambda seconds: (
        seen.append(store().pending()), phone.sleep(seconds)))
    pair(capsys)
    assert seen == [0]


def test_the_pages_own_run_is_not_announced_and_each_is_a_plan_of_its_own(
        phone, capsys, told, monkeypatch):
    for run in ("r1", "r2"):
        monkeypatch.setenv(setting_wiring.RUN_ENV, run)
        assert pair(capsys)[0] == 0
    assert told == [] and [one.run for one in requests()] == ["r1", "r2"]
    assert len({one.digest for one in requests()}) == 2


class TestRefused:
    def refused(self, capsys, *more):
        status, done, _err = pair(capsys, *more)
        assert status == 1 and not done["written"] and done["signed"] is None
        assert "code" not in done and "links" not in done and store().pending() == 0
        return done

    def test_a_mac_nobody_could_reach_asks_nobody(self, phone, capsys, oracle_web):
        oracle_web.addresses = []
        done = self.refused(capsys)
        assert done["blocked"] == "no-address" and "private network" in done["refused"]
        assert requests() == []

    def test_an_address_that_went_while_it_waited_spends_no_signature(
            self, phone, capsys, oracle_web, monkeypatch):
        def goes(seconds):
            oracle_web.addresses = []
            phone.sleep(seconds)

        monkeypatch.setattr(cli, "_signing_sleep", goes)
        assert self.refused(capsys)["blocked"] == "no-address"
        assert [one.spent for one in requests()] == [None]

    def test_devices_that_cannot_be_read_ask_nobody(self, phone, capsys):
        store().issue()
        (oracle_home() / "web" / "devices.json").write_text("{", encoding="utf-8")
        status, done, _err = pair(capsys)
        assert status == 1 and not done["written"] and done["refused"]
        assert requests() == []

    def test_a_signer_nobody_knows(self, phone, capsys):
        status = cli.main(["--json", *WORDS[:-1], "Bea"])
        done = json.loads(capsys.readouterr().out)
        assert status == 1 and "Bea" in done["refused"] and requests() == []

    def test_nobody_signs(self, phone, capsys, monkeypatch):
        phone.sign = False
        done = self.refused(capsys)
        assert done["refused"] == "not signed yet" and done["request"] == requests()[0].id

    def test_declined(self, phone, capsys, monkeypatch):
        monkeypatch.setattr(cli, "_signing_sleep", lambda _s: signing_home().decline(
            requests()[-1].id, "not now", at=int(phone.now)))
        done = self.refused(capsys)
        assert done["refused"] == "declined" and done["declined"]["note"] == "not now"

    @pytest.mark.parametrize("more", [("--ttl", "0"), ("--name", " ")])
    def test_what_no_code_can_be_made_for(self, phone, capsys, more):
        assert cli.main([*WORDS, *more]) == 2
        assert requests() == []


def test_in_words(phone, capsys):
    assert cli.main([*WORDS, "--name", "Ada's iPad"]) == 0
    out = capsys.readouterr().out
    assert "pairing code for Ada's iPad: " in out and "signed: sr-" in out
    phone.sign = False
    assert cli.main([*WORDS, "--name", "Another"]) == 1
    assert "refused: not signed yet. No code was made." in capsys.readouterr().out


def test_without_a_signer_named_it_asks_nobody(phone, capsys):
    assert cli.main(["--json", "oracle", "web", "pair"]) == 0
    done = json.loads(capsys.readouterr().out)
    assert set(done) == {"id", "code", "name", "expires", "links"} and done["name"] is None
    assert requests() == []


def test_the_devices_and_when_they_were_here(phone, capsys):
    device = store().redeem(store().issue("Ada's iPad").code)[0]
    cli.main(["oracle", "web", "devices"])
    assert "last here" not in capsys.readouterr().out
    store().here(device)
    cli.main(["oracle", "web", "devices"])
    assert "last here 20" in capsys.readouterr().out
    cli.main(["--json", "oracle", "web", "devices"])
    (one,) = json.loads(capsys.readouterr().out)["devices"]
    assert one["seen"] == store().devices()[0].seen
    cli.main(["--json", "oracle", "web", "revoke", "--", device.id])
    gone = json.loads(capsys.readouterr().out)
    assert gone["written"] is True and gone["revoked"]["id"] == device.id

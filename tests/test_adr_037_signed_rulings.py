# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-037 increment 1: a ruling signed on the oracle page, end to end in the CLI.

The user config's ``signing`` block and ``add_signer`` (``core/home``), the
ruled entry's ``signed`` key (``core/guidelines``, ``domains/guidelines``),
``guidelines signer add`` and ``list``, and ``_confirmed``'s second route
for every command that uses it: a request filed, announced and waited for, a
signature verified, the record logged and the ruling written. The phone is
``webauthn_fake``'s passkey, signing from the sleep seam.
"""

from __future__ import annotations

import datetime
import json

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    OCP,
    PYTHON,
    SRP,
    TODAY,
    no_terminal,
    parse,
    repo,
    run,
    session_repo,
    terminal,
    toy,
)
from test_guidelines_domain import RULESET_REL
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.core import guidelines, home
from invariant.core.errors import ManifestError
from invariant.core.signing import Assertion, SignedRecord, Signer
from invariant.core.signingstore import signing_home
from invariant.domains.guidelines import GuidelinesDomain

LOG_REL = "docs/guidelines/signed-rulings.jsonl"


def _config(signers=(), **extra) -> None:
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"version": 1, "signing": {"signers": [s.to_dict() for s in signers], **extra}}
    path.write_text(yaml.safe_dump(body))


def _signer(auth: Authenticator, name: str = "owner") -> Signer:
    return Signer(name=name, key_id=auth.key_id, public_key=auth.public_key, rp_id=RP_ID,
                  added="2026-11-30")


class Phone:
    """The sleep seam: the first sleep signs every open request, as the user would."""

    def __init__(self, auth: Authenticator | None, monkeypatch, *, sign: bool = True) -> None:
        self.auth = auth
        self.now = 1_764_500_000.0
        self.sign = sign
        self.sleeps = 0
        monkeypatch.setattr(cli_main, "_signing_clock", lambda: self.now)
        monkeypatch.setattr(cli_main, "_signing_sleep", self.sleep)

    def sleep(self, seconds: float) -> None:
        self.sleeps += 1
        self.now += seconds
        if self.sign:
            self.sign_open()

    def sign_open(self) -> None:
        desk = signing_home()
        for request in desk.open_requests(int(self.now)):
            if desk.signature(request.id) is None:
                desk.put_signature(
                    request.id, Assertion.from_dict(self.auth.get(request.challenge())),
                    at=int(self.now))


def _log(root) -> list[dict]:
    path = root / LOG_REL
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else []


# -- the user config's signing block (core/home) --------------------------------------


class TestUserConfig:
    def test_it_reads_the_signers_and_the_wait(self):
        auth = Authenticator()
        _config([_signer(auth)], wait_minutes=3)
        loaded = home.load_user_config()
        assert home.signers_of(loaded) == [_signer(auth)]
        assert home.wait_minutes(loaded) == 3

    def test_no_block_is_no_signer_and_the_default_wait(self):
        loaded = home.load_user_config()
        assert home.signers_of(loaded) == [] and home.wait_minutes(loaded) == 10

    @pytest.mark.parametrize("signing, why", [
        ([], "mapping"),
        ({"other": 1}, "signing.other"),
        ({"signers": {}}, "list"),
        ({"signers": [{"name": "a"}]}, "key_id"),
        ({"signers": [{"name": "a", "key_id": "k", "public_key": "p", "rp_id": "r",
                       "added": "today"}]}, "date"),
        ({"signers": [{"name": "a", "key_id": "k", "public_key": "p", "rp_id": "r",
                       "added": "2026-11-30", "x": 1}]}, "exactly"),
        ({"signers": [{"name": "a", "key_id": "k", "public_key": "p", "rp_id": "r",
                       "added": "2026-11-30"}] * 2}, "twice"),
        ({"wait_minutes": 0}, "wait_minutes"),
        ({"wait_minutes": 121}, "wait_minutes"),
        ({"wait_minutes": True}, "wait_minutes"),
    ])
    def test_a_malformed_block_is_refused_naming_the_file(self, signing, why):
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"version": 1, "signing": signing}))
        with pytest.raises(ManifestError, match=why):
            home.load_user_config()

    def test_add_signer_keeps_every_other_key(self):
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"version": 1, "chain": {"machine_cap": 4}}))
        auth = Authenticator()
        written = home.add_signer(_signer(auth))
        assert written.written
        loaded = home.load_user_config()
        assert loaded.chain == {"machine_cap": 4}
        assert home.signers_of(loaded) == [_signer(auth)]
        other = Authenticator()
        home.add_signer(_signer(other, "second"))
        assert [s.name for s in home.signers_of(home.load_user_config())] == ["owner", "second"]

    def test_add_signer_never_rewrites_a_file_with_comments(self):
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# mine\nversion: 1\n")
        written = home.add_signer(_signer(Authenticator()))
        assert not written.written and "signing" in written.by_hand
        assert path.read_text() == "# mine\nversion: 1\n"


# -- the ruled entry's signed key (core/guidelines, domains/guidelines) ----------------


class TestSignedKey:
    def test_a_ruled_carrying_signed_loads_and_counts_as_a_ruling(self):
        text = parse_text("signed: sr-abcdefabcdef")
        (srp,) = [r for r in parse(text).rules if r.id == SRP]
        (exc,) = srp.exceptions
        assert exc.ruled.signed == "sr-abcdefabcdef"
        assert exc.ruled != guidelines.Ruling(by="owner", date="2026-11-30", reason="r")

    @pytest.mark.parametrize("value", ["''", "3", "[a]"])
    def test_a_signed_that_is_not_a_record_id_string_is_refused(self, value):
        with pytest.raises(guidelines.RulesetError, match="signed"):
            parse(parse_text(f"signed: {value}"))

    def test_an_agents_edit_adding_signed_is_still_a_ruling_change(self):
        from invariant.core import rulings

        after = parse_text("signed: sr-aaaaaaaaaaaa")
        before = after.replace("          signed: sr-aaaaaaaaaaaa\n", "")
        assert rulings.changed_ruled(before, after)
        old_rule = next(r for r in parse(before).rules if r.id == SRP)
        new_rule = next(r for r in parse(after).rules if r.id == SRP)
        assert old_rule.exceptions[0].ruled != new_rule.exceptions[0].ruled

    def test_every_planner_writes_signed_into_its_ruled(self, repo):
        from test_adr_032_user_rules import context

        domain = GuidelinesDomain(context(repo))
        day = datetime.date(2026, 11, 30)
        edit = domain.plan_except(SRP, "app/m.py", by="owner", reason="r", today=day,
                                  signed="sr-aaaaaaaaaaaa")
        assert 'signed: "sr-aaaaaaaaaaaa"' in edit.after
        unsigned = domain.plan_except(SRP, "app/m.py", by="owner", reason="r", today=day)
        assert "signed" not in unsigned.after
        loosened = domain.plan_loosen(OCP, to="warn", by="owner", reason="r", today=day,
                                      signed="sr-bbbbbbbbbbbb")
        assert 'signed: "sr-bbbbbbbbbbbb"' in loosened.after
        retired = domain.plan_retire(OCP, by="owner", reason="r", today=day,
                                     signed="sr-cccccccccccc")
        assert 'signed: "sr-cccccccccccc"' in retired.after
        data = yaml.safe_load(retired.after)
        assert data["retired"][0]["ruled"]["signed"] == "sr-cccccccccccc"


def parse_text(signed_line: str) -> str:
    from test_adr_032_user_rules import RULESET

    return RULESET.replace(
        "    check:\n      kind: judgement",
        "    exceptions:\n      - path: app/m.py\n        reason: r\n        ruled:\n"
        f"          by: owner\n          date: \"2026-11-30\"\n          reason: r\n"
        f"          {signed_line}\n    check:\n      kind: judgement", 1)


# -- the signed route behind _confirmed -----------------------------------------------


class TestSignedExcept:
    def test_with_no_terminal_and_no_signer_the_refusal_stands(self, repo, capsys, no_terminal,
                                                                monkeypatch):
        monkeypatch.chdir(repo)
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "owner",
                         "--reason", "r")
        assert code == 1 and cli_main._NOT_AT_A_TERMINAL in text

    def test_a_signature_from_the_phone_writes_the_ruling_and_logs_it(
        self, repo, capsys, no_terminal, monkeypatch, _no_real_notifier
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth)])
        phone = Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "owner",
                         "--reason", "retired next release")
        assert code == 0, text
        (record,) = _log(repo)
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (srp,) = [r for r in data["rules"] if r["id"] == SRP]
        (exc,) = srp["exceptions"]
        assert exc["ruled"] == {"by": "owner", "date": TODAY, "reason": "retired next release",
                                "signed": record["id"]}
        assert record["who"] == "owner" and record["plan"]["command"] == "guidelines except"
        assert record["plan"]["files"][0]["path"] == RULESET_REL
        assert phone.sleeps == 1
        assert "waiting for a signature" in text and record["id"] in text
        assert _no_real_notifier.sent and "signature" in _no_real_notifier.sent[0].subtitle

    def test_json_takes_the_signed_route_and_reports_the_record(
        self, repo, capsys, monkeypatch
    ):
        monkeypatch.chdir(repo)
        monkeypatch.setattr(cli_main, "_stdin_is_terminal", lambda: True)
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, _text = run(capsys, "guidelines", "loosen", OCP, "--to", "warn", "--by", "owner",
                          "--reason", "r", "--json")
        assert code == 0
        (record,) = _log(repo)
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        (ocp,) = [r for r in data["rules"] if r["id"] == OCP]
        assert ocp["severity"] == "warn" and ocp["ruled"]["signed"] == record["id"]

    def test_a_timeout_names_the_request_and_a_rerun_writes_once_signed(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth)], wait_minutes=1)
        phone = Phone(auth, monkeypatch, sign=False)
        before = (repo / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "retire", OCP, "--by", "owner", "--reason", "r")
        assert code == 1 and "run the same command again" in text
        (request,) = signing_home().open_requests(int(phone.now))
        assert request.id in text and (repo / RULESET_REL).read_text() == before
        phone.sign_open()
        code, text = run(capsys, "guidelines", "retire", OCP, "--by", "owner", "--reason", "r")
        assert code == 0, text
        assert [r["id"] for r in _log(repo)] == ["sr-" + request.id]

    def test_a_by_naming_no_signer_is_refused(self, repo, capsys, no_terminal, monkeypatch):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())])
        Phone(None, monkeypatch, sign=False)
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "agent",
                         "--reason", "r")
        assert code == 1 and "names no registered signer" in text
        assert _log(repo) == []

    def test_a_ruleset_changed_after_the_signature_is_not_written(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth)])
        phone = Phone(auth, monkeypatch)
        original = phone.sleep

        def sign_then_edit(seconds):
            original(seconds)
            path = repo / RULESET_REL
            path.write_text(path.read_text() + "# an edit while it waited\n")

        monkeypatch.setattr(cli_main, "_signing_sleep", sign_then_edit)
        code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--by", "owner",
                         "--reason", "r")
        assert code != 0 and "changed" in text
        assert "exceptions" not in (repo / RULESET_REL).read_text()

    def test_plugins_rulings_take_the_signed_route_too(self, repo, capsys, no_terminal,
                                                       monkeypatch):
        monkeypatch.chdir(repo)
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "plugins", "essential", "nope", "--by", "owner",
                         "--reason", "r")
        assert code == 2 and "plugins" in text


class TestSignedAdopt:
    def test_an_agents_adopt_waits_for_the_signature_then_writes(
        self, toy, capsys, no_terminal, monkeypatch
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "adopt")
        assert code == 0, text
        assert (toy / RULESET_REL).is_file()
        (record,) = _log(toy)
        assert record["plan"]["command"] == "guidelines adopt"
        assert SignedRecord.from_dict(record).who == "owner"

    def test_several_signers_and_no_by_is_refused(self, toy, capsys, no_terminal, monkeypatch):
        _config([_signer(Authenticator()), _signer(Authenticator(), "second")])
        Phone(None, monkeypatch, sign=False)
        code, text = run(capsys, "guidelines", "adopt")
        assert code == 1 and "several signers" in text
        assert not (toy / RULESET_REL).exists()


class TestSignedOverride:
    def test_a_signed_override_records_signed_beside_by(self, session_repo, capsys,
                                                        no_terminal, monkeypatch):
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "override", SRP, "--reason", "it is fine", "--by", "owner",
                         "--json")
        assert code == 0, text
        (record,) = _log(session_repo)
        granted, _end = json.JSONDecoder().raw_decode(text[text.index("{"):])
        (grant,) = [g for g in granted["pending_overrides"] if g["rule"] == SRP]
        assert grant["by"] == "owner" and grant["signed"] == record["id"]
        assert any("session:" in line for line in record["plan"]["shown"])


# -- guidelines signer add and list ---------------------------------------------------


class TestSignerCommands:
    def _pending(self) -> dict:
        auth = Authenticator()
        return signing_home().add_registration(name="owner", key_id=auth.key_id,
                                               public_key=auth.public_key, rp_id=RP_ID,
                                               now=1_764_500_000)

    def test_add_at_a_terminal_writes_the_signer_and_drops_the_registration(
        self, toy, capsys, terminal
    ):
        pending = self._pending()
        asked = terminal("y")
        code, text = run(capsys, "guidelines", "signer", "add", pending["id"])
        assert code == 0, text
        assert asked and "Add this signer?" in asked[0]
        (signer,) = home.signers_of(home.load_user_config())
        assert signer.key_id == pending["key_id"] and signer.added == TODAY
        assert signing_home().registrations() == []

    def test_add_refuses_with_no_terminal_or_json(self, toy, capsys, no_terminal):
        pending = self._pending()
        code, text = run(capsys, "guidelines", "signer", "add", pending["id"])
        assert code == 1 and "terminal" in text
        assert home.signers_of(home.load_user_config()) == []

    def test_add_declined_writes_nothing(self, toy, capsys, terminal):
        pending = self._pending()
        terminal("n")
        code, _text = run(capsys, "guidelines", "signer", "add", pending["id"])
        assert code == 1 and home.signers_of(home.load_user_config()) == []

    def test_add_an_unknown_registration_is_refused(self, toy, capsys, terminal):
        terminal("y")
        code, text = run(capsys, "guidelines", "signer", "add", "abcdefabcdef")
        assert code == 2 and "no pending registration" in text

    def test_add_into_a_commented_config_prints_the_block(self, toy, capsys, terminal):
        pending = self._pending()
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# mine\nversion: 1\n")
        terminal("y")
        code, text = run(capsys, "guidelines", "signer", "add", pending["id"])
        assert code == 2 and "signers" in text
        assert signing_home().registrations() != []

    def test_list_shows_signers_and_pending(self, toy, capsys, no_terminal):
        auth = Authenticator()
        _config([_signer(auth)])
        pending = self._pending()
        code, text = run(capsys, "guidelines", "signer", "list")
        assert code == 0 and "owner" in text and pending["id"] in text
        code, text = run(capsys, "guidelines", "signer", "list", "--json")
        listed = json.loads(text)
        assert listed["signers"][0]["key_id"] == auth.key_id
        assert listed["pending"][0]["id"] == pending["id"]

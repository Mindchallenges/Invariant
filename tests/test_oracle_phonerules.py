"""The phone-rule list: every "always allow" given from a phone (ADR-029 increment 6).

``oracle/phonerules`` keeps ``web/phone-rules.json`` (ruling 12,
DEC_ADR_029_D54): an entry for each rule an always answered from the page
left in a Claude settings file, listed on the page and by ``invariant oracle
web rules``, removed through the host's ``remove_rule`` and then dropped, and
printed, not removed, when the device that added it is revoked.
"""

from __future__ import annotations

import json
import os
import stat

import pytest
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli.main import main
from invariant.core.errors import StateError, UsageError
from invariant.oracle import phonerules
from invariant.oracle.devices import DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.phonerules import RULES_FILE, PhoneRuleDesk, PhoneRules

NOW = 1_795_771_000.0


def entry(rule="Bash(python3 *)", settings="/p/.claude/settings.local.json", device="d1",
          **extra):
    return {"device": device, "device_name": "phone", "project": "invariant",
            "session": "session:f2", "host": "h1", "rule": rule, "settings": settings,
            **extra}


@pytest.fixture
def book(tmp_path):
    ids = iter(f"r{n}" for n in range(1, 100))
    return PhoneRules(tmp_path, clock=lambda: NOW, token=lambda: next(ids))


class TestTheRecord:
    def test_an_entry_is_kept_with_its_id_and_time(self, book, tmp_path):
        added = book.add(entry())
        assert added.id == "r1" and added.at == "2026-11-27T09:16:40+00:00"
        assert added.to_dict() == {"id": "r1", **entry(), "at": "2026-11-27T09:16:40+00:00"}
        assert book.rules() == [added]
        stored = json.loads((tmp_path / RULES_FILE).read_text())
        assert stored == {"version": 1, "rules": [added.to_dict()]}

    def test_it_is_private_to_its_owner(self, book, tmp_path):
        book.add(entry())
        assert stat.S_IMODE(os.stat(tmp_path / RULES_FILE).st_mode) == 0o600
        assert stat.S_IMODE(os.stat(tmp_path / "web").st_mode) == 0o700

    def test_the_same_rule_in_the_same_file_keeps_one_entry_the_newest(self, book):
        book.add(entry())
        book.add(entry(rule="Read"))
        newest = book.add(entry(device="d2"))
        assert [(r.id, r.rule, r.device) for r in book.rules()] == [
            ("r2", "Read", "d1"), ("r3", "Bash(python3 *)", "d2")]
        assert newest.id == "r3"

    def test_a_devices_rules(self, book):
        book.add(entry())
        book.add(entry(rule="Read", device="d2"))
        assert [r.rule for r in book.for_device("d2")] == ["Read"]

    def test_drop_removes_one_entry(self, book):
        book.add(entry())
        kept = book.add(entry(rule="Read"))
        assert book.drop("r1").rule == "Bash(python3 *)"
        assert book.rules() == [kept]
        assert book.drop("r1") is None

    def test_no_file_is_no_rules(self, book):
        assert book.rules() == [] and book.drop("r1") is None

    @pytest.mark.parametrize("body", ["[]", json.dumps({"version": 2, "rules": []}),
                                      json.dumps({"version": 1, "rules": [1]}),
                                      json.dumps({"version": 1, "rules": {}})])
    def test_a_shape_it_cannot_read_is_refused_not_rewritten(self, book, tmp_path, body):
        path = tmp_path / RULES_FILE
        path.parent.mkdir(parents=True)
        path.write_text(body)
        with pytest.raises(StateError):
            book.rules()
        with pytest.raises(StateError):
            book.add(entry())
        assert path.read_text() == body

    def test_unknown_keys_are_kept(self, book, tmp_path):
        path = tmp_path / RULES_FILE
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"version": 1, "later": True,
                                    "rules": [{**entry(), "id": "x", "at": "t", "more": 1}]}))
        book.add(entry(rule="Read"))
        stored = json.loads(path.read_text())
        assert stored["later"] is True and stored["rules"][0]["more"] == 1
        assert book.rules()[0].id == "x"


class Remover:
    def __init__(self, *codes):
        self.codes = list(codes)
        self.asked: list[tuple[str, str]] = []

    def __call__(self, settings, rule):
        self.asked.append((settings, rule))
        code = self.codes.pop(0) if self.codes else "removed"
        if code == "raise":
            raise OSError("boom")
        return code, "why" if code in ("failed", "refused") else ""


class TestRemoving:
    def test_removed_from_the_settings_then_dropped(self, book):
        book.add(entry())
        remover = Remover("removed")
        done = phonerules.remove(book, "r1", remover)
        assert (done.outcome, done.rule.rule) == ("removed", "Bash(python3 *)")
        assert remover.asked == [("/p/.claude/settings.local.json", "Bash(python3 *)")]
        assert book.rules() == []

    def test_one_already_gone_at_the_mac_is_reported_and_dropped(self, book):
        book.add(entry())
        assert phonerules.remove(book, "r1", Remover("gone")).outcome == "gone"
        assert book.rules() == []

    @pytest.mark.parametrize("code", ["failed", "refused", "raise"])
    def test_one_that_cannot_be_removed_keeps_its_entry(self, book, code):
        book.add(entry())
        done = phonerules.remove(book, "r1", Remover(code))
        assert done.outcome == "failed" and done.detail
        assert len(book.rules()) == 1

    def test_an_unknown_id_is_unknown(self, book):
        assert phonerules.remove(book, "nope", Remover()).outcome == "unknown"


class Device:
    def __init__(self, ident="d1", name="phone"):
        self.id, self.name = ident, name


class TestThePagesDesk:
    def desk(self, book, remover=None, lines=None):
        tokens = iter(f"n{n}" for n in range(1, 100))
        audit = (lines.append if lines is not None else (lambda line: None))
        return PhoneRuleDesk(book, remover or Remover(), audit,
                             timer=lambda: 0.0, token=lambda: next(tokens))

    def test_the_listing_carries_every_phones_rules_and_a_nonce(self, book):
        book.add(entry())
        book.add(entry(rule="Read", device="d2"))
        listed = self.desk(book).listing(Device())
        assert [r["id"] for r in listed["rules"]] == ["r1", "r2"]
        assert listed["nonce"] == "n1" and listed["expires_in"] == 120.0

    def test_a_removal_spends_its_nonce_and_is_audited_without_the_rule(self, book):
        book.add(entry())
        lines: list[dict] = []
        desk = self.desk(book, lines=lines)
        nonce = desk.listing(Device())["nonce"]
        status, body = desk.remove(Device(), "r1", nonce)
        assert (status, body["outcome"]) == (200, "removed")
        assert lines == [{"event": "rule-removed", "device": "d1", "device_name": "phone",
                          "id": "r1", "outcome": "removed"}]
        assert "python3" not in json.dumps(lines)
        assert desk.remove(Device(), "r1", nonce)[0] == 403

    def test_a_nonce_of_another_device_or_expired_is_refused(self, book):
        book.add(entry())
        now = [0.0]
        tokens = iter(["n1", "n2"])
        desk = PhoneRuleDesk(book, Remover(), lambda line: None, timer=lambda: now[0],
                             token=lambda: next(tokens))
        nonce = desk.listing(Device())["nonce"]
        assert desk.remove(Device("d2"), "r1", nonce)[0] == 403
        nonce = desk.listing(Device())["nonce"]
        now[0] = 121.0
        assert desk.remove(Device(), "r1", nonce)[0] == 403
        assert desk.remove(Device(), "r1", "")[0] == 403
        assert len(book.rules()) == 1

    def test_a_removal_that_fails_or_names_nothing_says_why(self, book):
        book.add(entry())
        desk = self.desk(book, Remover("failed"))
        status, body = desk.remove(Device(), "r1", desk.listing(Device())["nonce"])
        assert status == 409 and body["outcome"] == "failed" and body["error"]
        status, body = desk.remove(Device(), "zz", desk.listing(Device())["nonce"])
        assert status == 404

    def test_an_audit_line_that_cannot_be_written_costs_the_record_only(self, book):
        book.add(entry())

        def broken(line):
            raise StateError("disk full")

        desk = PhoneRuleDesk(book, Remover(), broken, timer=lambda: 0.0, token=lambda: "n")
        assert desk.remove(Device(), "r1", desk.listing(Device())["nonce"])[0] == 200

    def test_a_listing_that_cannot_be_read_says_so(self, book, tmp_path):
        (tmp_path / "web").mkdir()
        (tmp_path / RULES_FILE).write_text("[]")
        listed = self.desk(book).listing(Device())
        assert listed["rules"] == [] and listed["error"]
        assert self.desk(book).count() is None

    def test_the_count(self, book):
        assert self.desk(book).count() == 0
        book.add(entry())
        assert self.desk(book).count() == 1


# -- the CLI ---------------------------------------------------------------------------


def run_cli(capsys, *argv):
    code = main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


class TestTheCommands:
    def test_rules_lists_each_with_its_remove_line(self, capsys):
        PhoneRules(oracle_home()).add(entry())
        code, out = run_cli(capsys, "oracle", "web", "rules")
        rule = PhoneRules(oracle_home()).rules()[0]
        assert code == 0
        assert "Bash(python3 *)" in out and "invariant" in out and "phone" in out
        assert f"invariant oracle web rules remove {rule.id}" in out
        code, out = run_cli(capsys, "oracle", "web", "rules", "--json")
        assert json.loads(out) == {"rules": [rule.to_dict()]}

    def test_no_rules_says_so(self, capsys):
        code, out = run_cli(capsys, "oracle", "web", "rules")
        assert code == 0 and "no rules" in out

    def test_remove_takes_it_out_of_the_settings_through_the_host(self, capsys, _no_real_talk):
        rule = PhoneRules(oracle_home()).add(entry())
        code, out = run_cli(capsys, "oracle", "web", "rules", "remove", rule.id)
        assert code == 0 and "removed" in out
        assert _no_real_talk.removed == [("/p/.claude/settings.local.json", "Bash(python3 *)")]
        assert PhoneRules(oracle_home()).rules() == []

    def test_remove_of_one_already_gone_says_so(self, capsys, _no_real_talk):
        rule = PhoneRules(oracle_home()).add(entry())
        _no_real_talk.remove_code = "gone"
        code, out = run_cli(capsys, "oracle", "web", "rules", "remove", rule.id)
        assert code == 0 and "already gone" in out

    def test_remove_that_fails_keeps_it_and_fails(self, capsys, _no_real_talk):
        rule = PhoneRules(oracle_home()).add(entry())
        _no_real_talk.remove_code = "failed"
        code, out = run_cli(capsys, "oracle", "web", "rules", "remove", rule.id)
        assert code != 0 and "could not" in out
        assert len(PhoneRules(oracle_home()).rules()) == 1

    def test_remove_of_an_unknown_id_is_a_usage_error(self, capsys):
        code, out = run_cli(capsys, "oracle", "web", "rules", "remove", "nope")
        assert code == UsageError.exit_code and "oracle web rules" in out

    def test_revoke_prints_the_devices_rules_and_removes_none(self, capsys):
        store = DeviceStore(oracle_home())
        device, _ = store.redeem(store.issue("phone", ttl=300).code)
        rule = PhoneRules(oracle_home()).add(entry(device=device.id))
        PhoneRules(oracle_home()).add(entry(rule="Read", device="other"))
        code, out = run_cli(capsys, "oracle", "web", "revoke", device.id)
        assert code == 0 and "revoked" in out
        assert "Bash(python3 *)" in out and f"invariant oracle web rules remove {rule.id}" in out
        assert "Read" not in out
        assert len(PhoneRules(oracle_home()).rules()) == 2
        code, out = run_cli(capsys, "oracle", "web", "revoke", device.id, "--json")
        assert code == UsageError.exit_code

    def test_revoke_json_carries_the_rules(self, capsys):
        store = DeviceStore(oracle_home())
        device, _ = store.redeem(store.issue("phone", ttl=300).code)
        rule = PhoneRules(oracle_home()).add(entry(device=device.id))
        _, out = run_cli(capsys, "oracle", "web", "revoke", device.id, "--json")
        assert json.loads(out)["phone_rules"] == [rule.to_dict()]


def test_oracle_web_hands_the_page_the_desk_and_the_talker_the_book(capsys, oracle_web,
                                                                      _no_real_talk):
    from invariant.oracle.web import (
        LOOPBACK,  # noqa: F401 - the module the app comes from
    )

    oracle_web.addresses = ["100.101.102.103"]
    assert main(["oracle", "web"]) == 0
    app = oracle_web.servers[0].app
    assert isinstance(app.rules, PhoneRuleDesk)
    assert app.rules.remove_rule("/p/.claude/settings.json", "Read") == ("removed", "")
    assert _no_real_talk.removed == [("/p/.claude/settings.json", "Read")]
    app.sender.rules_book(entry())
    assert [r.rule for r in PhoneRules(oracle_home()).rules()] == ["Bash(python3 *)"]


def test_an_id_already_taken_is_drawn_again(tmp_path):
    ids = iter(["r1", "r1", "r2"])
    book = PhoneRules(tmp_path, clock=lambda: NOW, token=lambda: next(ids))
    book.add(entry())
    assert book.add(entry(rule="Read")).id == "r2"


def test_revoke_says_when_the_phone_rules_cannot_be_read(capsys):
    store = DeviceStore(oracle_home())
    device, _ = store.redeem(store.issue("phone", ttl=300).code)
    (oracle_home() / RULES_FILE).write_text("[]")
    code, out = run_cli(capsys, "oracle", "web", "revoke", device.id)
    assert code == 0 and "revoked" in out and "could not be read" in out

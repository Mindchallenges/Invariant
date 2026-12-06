# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-037 increment 2: the landing re-verifies a signed ruling, and the hook
guards the signers and the log (DEC_ADR_037_I2).

``guidelines.user_rules_ruled`` re-verifies each ruling carrying ``signed``
that the change adds: its record in ``signed-rulings.jsonl``, its plan's
digest, its signature with the signer's key from the user config, and the
plan bound to the ruling. ``config.rulings_by_user`` refuses an agent's edit
of the user config's ``signing`` block and of the log. The phone is
``webauthn_fake``'s passkey, as in increment 1's tests.
"""

from __future__ import annotations

import dataclasses
import json

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    SRP,
    context,
    gate,
    git,
    no_terminal,
    parse,
    repo,
    run,
)
from test_adr_037_signed_rulings import LOG_REL, Phone, _config, _signer, parse_text
from test_guidelines_domain import RULESET_REL, write
from webauthn_fake import RP_ID, Authenticator

from invariant.core import guidelines, home, rulings
from invariant.core.errors import ManifestError
from invariant.core.signing import (
    Assertion,
    Confirmation,
    SignedRecord,
    SigningRefused,
    challenge,
    read_record,
    verify_record,
)
from invariant.core.signingstore import RulingLog

GATE = "guidelines.user_rules_ruled"
HOOK = "config.rulings_by_user"


def _lines(root) -> list[dict]:
    return [json.loads(line) for line in (root / LOG_REL).read_text().splitlines()]


def _put(root, records: list[dict]) -> None:
    (root / LOG_REL).write_text("".join(json.dumps(r) + "\n" for r in records))


@pytest.fixture
def signed(repo, capsys, no_terminal, monkeypatch, _no_real_notifier):
    """``guidelines except`` signed on the phone: the ruleset and the log written."""
    monkeypatch.chdir(repo)
    auth = Authenticator()
    _config([_signer(auth)])
    Phone(auth, monkeypatch)
    code, text = run(capsys, "guidelines", "except", SRP, "app/m.py", "--to", "owner",
                     "--reason", "retired next release")
    assert code == 0, text
    return auth


# -- the gate ---------------------------------------------------------------------------


class TestTheGate:
    def test_a_signed_ruling_with_its_record_passes(self, repo, signed):
        verdict = gate(context(repo), GATE).verdict
        assert verdict.ok and not verdict.skipped, verdict.message

    def test_a_missing_record_fails(self, repo, signed):
        (repo / LOG_REL).write_text("")
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok
        assert "not in" in verdict.message and LOG_REL.rsplit("/", 1)[1] in verdict.message
        assert "did not read" not in verdict.message
        assert any("sign it on the oracle page" in fix for fix in verdict.fixes)

    def test_a_record_mangled_out_of_reading_is_missing_and_counted(self, repo, signed):
        (repo / LOG_REL).write_text("{not json\n")
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "1 line(s) of it did not read" in verdict.message

    def test_a_log_that_cannot_be_read_fails(self, repo, signed):
        (repo / LOG_REL).write_bytes(b"\xff\xfe not utf-8\n")
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "cannot read" in verdict.message

    def test_no_log_at_all_fails(self, repo, signed):
        (repo / LOG_REL).unlink()
        assert not gate(context(repo), GATE).verdict.ok

    def test_an_altered_plan_fails_on_its_digest(self, repo, signed):
        (record,) = _lines(repo)
        record["plan"]["payload"]["entry"] = record["plan"]["payload"]["entry"].replace(
            "retired next release", "anything at all")
        _put(repo, [record])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "digest" in verdict.message

    def test_an_altered_plan_with_its_digest_recomputed_fails_on_the_signature(self, repo, signed):
        (record,) = _lines(repo)
        record["plan"]["question"] = "Something else?"
        record["digest"] = Confirmation.from_dict(record["plan"]).digest()
        _put(repo, [record])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "challenge" in verdict.message

    def test_a_forged_signature_fails(self, repo, signed):
        (record,) = _lines(repo)
        forger = Authenticator()
        forged = forger.get(challenge(record["digest"], record["nonce"], record["who"],
                                      record["when"]))
        record.update({k: forged[k] for k in ("authenticator_data", "client_data_json",
                                              "signature")})
        _put(repo, [record])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "does not verify" in verdict.message

    def test_a_record_written_twice_fails(self, repo, signed):
        (record,) = _lines(repo)
        _put(repo, [record, record])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "more than once" in verdict.message

    def test_an_unreadable_record_fails(self, repo, signed):
        (record,) = _lines(repo)
        del record["nonce"]
        _put(repo, [record])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "nonce" in verdict.message

    def test_a_signer_this_machine_does_not_hold_fails(self, repo, signed):
        _config([])
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "owner" in verdict.message and "signers" in verdict.message

    def test_a_user_config_that_does_not_load_fails(self, repo, signed, monkeypatch):
        ctx = context(repo)

        def broken(env=None):
            raise ManifestError("the user config x: signing must be a mapping")

        monkeypatch.setattr(home, "load_user_config", broken)
        verdict = gate(ctx, GATE).verdict
        assert not verdict.ok and "user config" in verdict.message

    def test_a_ruling_reworded_after_the_signature_is_not_the_plans(self, repo, signed):
        path = repo / RULESET_REL
        text = path.read_text()
        assert text.count("retired next release") == 2
        path.write_text(text.replace('reason: "retired next release"\n          signed',
                                     'reason: "another reason"\n          signed', 1))
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "plan" in verdict.message

    def test_a_ruling_naming_a_record_id_the_log_lacks_fails(self, repo, signed):
        path = repo / RULESET_REL
        (record,) = _lines(repo)
        path.write_text(path.read_text().replace(record["id"], "sr-000000000000"))
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok and "sr-000000000000" in verdict.message

    def test_a_ruling_the_base_holds_is_not_verified_again(self, repo, signed):
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "signed ruling")
        git(repo, "branch", "-f", "master", "HEAD")
        _config([])
        (repo / LOG_REL).write_text("")
        verdict = gate(context(repo), GATE).verdict
        assert verdict.ok, verdict.message

    def test_no_signed_ruling_reads_no_user_config(self, repo, monkeypatch):
        ctx = context(repo)

        def unread(env=None):
            raise AssertionError("the user config was read")

        monkeypatch.setattr(home, "load_user_config", unread)
        assert gate(ctx, GATE).verdict.ok

    def test_an_unruled_change_and_a_bad_record_are_both_named(self, repo, signed):
        (repo / LOG_REL).write_text("")
        path = repo / RULESET_REL
        path.write_text(path.read_text().replace(
            "title: Open/closed\n    statement: One reason to change.\n    severity: blocker",
            "title: Open/closed\n    statement: One reason to change.\n    severity: warn"))
        verdict = gate(context(repo), GATE).verdict
        assert not verdict.ok
        assert "lowered" in verdict.message and "not in" in verdict.message
        assert any("sign it on the oracle page" in fix for fix in verdict.fixes)


# -- the pure parts ---------------------------------------------------------------------


def _record(auth: Authenticator, *, who: str = "owner") -> SignedRecord:
    plan = Confirmation(command="guidelines except", project="p", files=(), shown=("x",),
                        question="Record this exception?",
                        payload={"entry": "path: a\nruled:\n  by: owner\n  date: "
                                          "\"2026-11-30\"\n  reason: r\n"})
    digest, nonce, when = plan.digest(), "bm9uY2U", 1_764_500_000
    assertion = auth.get(challenge(digest, nonce, who, when))
    return SignedRecord(id="sr-abcdefabcdef", digest=digest, who=who, when=when, nonce=nonce,
                        plan=plan.to_dict(), **assertion)


class TestVerifyRecord:
    def test_a_record_verifies_with_its_signers_key(self):
        auth = Authenticator()
        assert verify_record(_record(auth), [_signer(auth)]) == _signer(auth)

    def test_another_key_of_the_same_name_is_not_the_records(self):
        auth = Authenticator()
        with pytest.raises(SigningRefused, match="key"):
            verify_record(_record(auth), [_signer(Authenticator())])

    def test_a_plan_that_does_not_read_is_refused(self):
        auth = Authenticator()
        record = dataclasses.replace(_record(auth), plan={"command": "x"})
        with pytest.raises(SigningRefused, match="plan"):
            verify_record(record, [_signer(auth)])

    def test_read_record_refuses_a_shape_that_is_no_record(self):
        with pytest.raises(SigningRefused, match="mapping"):
            read_record([1])
        raw = _record(Authenticator()).to_dict()
        raw["when"] = "soon"
        with pytest.raises(SigningRefused, match="when"):
            read_record(raw)
        raw = _record(Authenticator()).to_dict()
        raw["plan"] = "a plan"
        with pytest.raises(SigningRefused, match="plan"):
            read_record(raw)

    def test_read_record_round_trips(self):
        record = _record(Authenticator())
        assert read_record(json.loads(json.dumps(record.to_dict()))) == record

    def test_the_assertion_round_trips(self):
        record = _record(Authenticator())
        assert isinstance(record.assertion(), Assertion)


class TestTheLogsRead:
    def test_records_by_id_and_unreadable_lines_counted(self, tmp_path):
        path = tmp_path / "signed-rulings.jsonl"
        record = _record(Authenticator())
        RulingLog(path).append(record)
        with path.open("a") as handle:
            handle.write("not json\n[1]\n\n{\"no\": \"id\"}\n")
        RulingLog(path).append(record)
        read = RulingLog(path).records()
        assert list(read.by_id) == [record.id] and len(read.by_id[record.id]) == 2
        assert read.unreadable == 3

    def test_no_file_is_no_record(self, tmp_path):
        read = RulingLog(tmp_path / "none.jsonl").records()
        assert read.by_id == {} and read.unreadable == 0


class TestRulingsIn:
    def test_every_ruling_is_found_by_where_it_sits(self):
        ruleset = parse(parse_text("signed: sr-abcdefabcdef"))
        found = guidelines.rulings_in(ruleset)
        signed = [(where, r) for where, r in found if r.signed]
        assert len(signed) == 1
        where, ruling = signed[0]
        assert SRP in where and "exceptions" in where
        assert ruling.signed == "sr-abcdefabcdef"

    def test_plan_holds_ruling(self):
        ruling = guidelines.Ruling(by="owner", date="2026-11-30", reason="r", signed="sr-x")
        entry = "path: a\nruled:\n  by: owner\n  date: \"2026-11-30\"\n  reason: r\n"
        assert guidelines.plan_holds_ruling({"payload": {"entry": entry}}, ruling)
        dated = "ruled: {by: owner, date: 2026-11-30, reason: r}\n"
        assert guidelines.plan_holds_ruling({"payload": {"entry": dated}}, ruling)
        nested = "- id: x\n  ruled: {by: owner, date: '2026-11-30', reason: r}\n"
        assert guidelines.plan_holds_ruling({"payload": {"entry": nested}}, ruling)
        assert not guidelines.plan_holds_ruling(
            {"payload": {"entry": entry.replace("reason: r", "reason: s")}}, ruling)
        assert not guidelines.plan_holds_ruling({"payload": {"entry": "a: ["}}, ruling)
        assert not guidelines.plan_holds_ruling({"payload": {}}, ruling)
        assert not guidelines.plan_holds_ruling({}, ruling)


# -- the hook ---------------------------------------------------------------------------


def _edit(path, old: str, new: str) -> dict:
    return {"tool_name": "Edit", "tool_input": {
        "file_path": str(path), "old_string": old, "new_string": new}}


def _write(path, content: str) -> dict:
    return {"tool_name": "Write", "tool_input": {"file_path": str(path), "content": content}}


class TestTheHook:
    def _user_config(self) -> str:
        auth = Authenticator()
        _config([_signer(auth)], wait_minutes=10)
        return home.user_config_path().read_text()

    def test_an_agents_edit_adding_a_signer_is_refused(self, repo):
        text = self._user_config()
        other = _signer(Authenticator(), "intruder").to_dict()
        after = yaml.safe_load(text)
        after["signing"]["signers"].append(other)
        judged = gate(context(repo, payload=_write(home.user_config_path(),
                                                   yaml.safe_dump(after))), HOOK)
        assert judged.blocks
        assert "signing" in judged.verdict.message
        assert any("guidelines signer add" in fix for fix in judged.verdict.fixes)

    def test_removing_a_signer_or_changing_the_wait_is_refused_too(self, repo):
        text = self._user_config()
        assert gate(context(repo, payload=_edit(
            home.user_config_path(), "wait_minutes: 10", "wait_minutes: 120")), HOOK).blocks
        after = yaml.safe_load(text)
        del after["signing"]
        assert gate(context(repo, payload=_write(home.user_config_path(),
                                                 yaml.safe_dump(after))), HOOK).blocks

    def test_another_key_of_the_user_config_passes(self, repo):
        text = self._user_config()
        after = yaml.safe_load(text)
        after["chain"] = {"machine_cap": 4}
        judged = gate(context(repo, payload=_write(home.user_config_path(),
                                                   yaml.safe_dump(after))), HOOK)
        assert judged.verdict.ok and not judged.verdict.skipped

    def test_an_edit_that_does_not_read_as_yaml_and_names_signing_is_refused(self, repo):
        self._user_config()
        assert gate(context(repo, payload=_write(
            home.user_config_path(), "signing: [\n")), HOOK).blocks
        judged = gate(context(repo, payload=_write(home.user_config_path(), "chain: [\n")), HOOK)
        assert judged.verdict.ok

    def test_signing_in_a_project_manifest_is_not_the_signers(self, repo):
        manifest = repo / ".claude" / "invariant.yaml"
        text = manifest.read_text()
        judged = gate(context(repo, payload=_write(manifest, text + "signing: {}\n")), HOOK)
        assert judged.verdict.ok

    def test_an_agents_edit_of_the_log_is_refused(self, repo):
        log = write(repo, LOG_REL, '{"id": "sr-abcdefabcdef"}\n')
        judged = gate(context(repo, payload=_edit(log, "abcdef", "000000")), HOOK)
        assert judged.blocks and "signed-rulings.jsonl" in judged.verdict.message

    def test_even_an_append_or_a_new_log_is_refused(self, repo):
        log = repo / LOG_REL
        assert gate(context(repo, payload=_write(log, '{"id": "sr-x"}\n')), HOOK).blocks

    def test_a_log_of_that_name_elsewhere_is_not_its_business(self, repo):
        other = write(repo, "app/signed-rulings.jsonl", "")
        judged = gate(context(repo, payload=_write(other, "{}\n")), HOOK)
        assert judged.verdict.skipped


class TestChangedSigning:
    def test_any_change_to_the_block_is_named(self):
        before = "version: 1\nsigning: {wait_minutes: 10}\n"
        assert rulings.changed_signing(before, "version: 1\nsigning: {wait_minutes: 5}\n")
        assert rulings.changed_signing(before, "version: 1\n")
        assert rulings.changed_signing("", before)
        assert not rulings.changed_signing(before, before + "chain: {machine_cap: 2}\n")
        assert rulings.changed_signing(before, "a: [") is None

    def test_is_user_config(self, tmp_path):
        assert rulings.is_user_config(home.user_config_path())
        assert not rulings.is_user_config(tmp_path / "config.yaml")


def test_the_signer_in_the_fixture_is_bound_to_the_rp_id():
    assert _signer(Authenticator()).rp_id == RP_ID

"""ADR-037 increment 5: owner-signed guideline verdicts, and the pin a ruling keeps.

Rulings 11 to 14 and DEC_ADR_037_D16 to D20.

- **The pin** (ruling 11, D16). A rule whose statement, applies_to and check
  the pin holds unchanged is judged against the pin, however its exceptions
  or ruled entries moved the digest; the turn hook names exactly the rules a
  verdict is refused on, through the one judgement P1 asks; each verdict
  judged against a moved pin is logged in ``evidence["pin_judgements"]``.
- **The verdict request** (rulings 12 and 14, D17). ``guidelines verdicts
  propose`` checks every verdict before it files one request, waits for the
  owner's signature over the verdicts kept, checks the plan again, spends the
  nonce and records the kept verdicts carrying ``signed``.
- **The page** (D18). Reject with a note, keep again, sign the kept set, send
  back when nothing is kept; a rejection takes no passkey.
- **The reviewer** (ruling 13, D20) files and waits, since ruling 15 (D21) only
  where its host refused its own ``verdicts submit`` for permission.

The owner's phone is ``webauthn_fake``'s passkey, deciding from the sleep seam.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from test_domains import git_project
from test_guidelines_domain import RULESET_REL, write
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import guidelines, home, verdicts
from invariant.core.manifest import Manifest
from invariant.core.rules import RuleContext, _turn_guidelines, all_rules, plan_verdicts
from invariant.core.signing import (
    Assertion,
    Confirmation,
    Signer,
    SigningRefused,
    kept_digest,
    verify_record,
)
from invariant.core.signingstore import SigningHome, signing_home
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain
from invariant.domains.signing import (
    Decided,
    PlanChanged,
    Returned,
    VerdictSigning,
    Waiting,
    pick_signer,
)
from invariant.oracle.signing import SigningPage

REGISTERED = frozenset(spec.id for spec in all_rules())
PYTHON = {"name": "demo", "ecosystems": ["python"]}

RULESET = """\
version: 2
sections:
  - id: data
    title: Data safety
rules:
  - id: data.single-open
    section: data
    title: Only one store is open at a time
    statement: No code path holds two store handles at once.
    severity: blocker
    phases: [review]
    applies_to: ["app/*.py"]
    check:
      kind: judgement
      evidence: citation
      scope: file
  - id: data.closed
    section: data
    title: Every store is closed
    statement: Every opened store is closed on every path.
    severity: blocker
    phases: [review]
    applies_to: ["app/*.py"]
    check:
      kind: judgement
      evidence: citation
      scope: file
"""

CITE = [{"path": "app/m.py", "lines": [2, 2]}]
BOTH = [
    {"rule": "data.single-open", "status": "pass", "citations": CITE, "note": "one handle",
     "read": ["app/m.py", "docs/architecture/overview.rst"]},
    {"rule": "data.closed", "status": "pass", "citations": CITE},
]
NOW = 1_764_500_000.0


def _ruleset(text: str = RULESET) -> guidelines.Ruleset:
    return guidelines.parse(text, registered=REGISTERED)


def _config(signers) -> None:
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(
        {"version": 1, "signing": {"signers": [s.to_dict() for s in signers]}}))


def _signer(auth: Authenticator, name: str = "owner") -> Signer:
    return Signer(name=name, key_id=auth.key_id, public_key=auth.public_key, rp_id=RP_ID,
                  added="2026-12-04")


class Owner:
    """The sleep seam: at the first sleep the owner decides every open verdict
    request on the page, rejecting ``reject`` and signing the rest."""

    def __init__(self, auth, monkeypatch, signers, *, reject=None, after=None, sign=True):
        self.auth = auth
        self.signers = list(signers)
        self.reject = dict(reject or {})
        self.after = after
        self.sign = sign
        self.now = NOW
        self.decided: list[str] = []
        monkeypatch.setattr(cli_main, "_signing_clock", lambda: self.now)
        monkeypatch.setattr(cli_main, "_signing_sleep", self.sleep)
        monkeypatch.setattr(cli_main, "_signing_announce", lambda request: None)

    def page(self) -> SigningPage:
        return SigningPage(signing_home(), lambda: self.signers, clock=lambda: self.now)

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        if not self.sign:
            return
        page = self.page()
        for shown in page.view(RP_ID)["requests"]:
            if shown["kind"] != "verdicts" or shown["id"] in self.decided:
                continue
            self.decided.append(shown["id"])
            for rule, note in self.reject.items():
                status, body = page.reject({"request": shown["id"], "rule": rule, "note": note})
                assert status == 200, body
            fresh = next(r for r in page.view(RP_ID)["requests"] if r["id"] == shown["id"])
            if not fresh["kept"]:
                status, body = page.send_back({"request": shown["id"]})
            else:
                challenge = _unb64(fresh["challenge"])
                status, body = page.sign(
                    {"request": shown["id"], "assertion": self.auth.get(challenge)}, RP_ID)
            assert status == 200, body
            if self.after is not None:
                self.after()


def _unb64(text: str) -> bytes:
    import base64

    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sh(root: Path, *args: str) -> None:
    import subprocess

    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def review(tmp_path, monkeypatch, capsys):
    """A session in review, its pipeline pinned to RULESET, app/m.py changed."""
    root = tmp_path / "proj"
    root.mkdir()
    write(root, RULESET_REL, RULESET)
    write(root, "app/m.py", "one\ntwo\nthree\n")
    git_project(root, {"version": 1, "project": PYTHON, "guidelines": {"ruleset": RULESET_REL}})
    sh(root, "checkout", "-q", "-b", "work")
    monkeypatch.chdir(root)
    assert main(["session", "start", "signed-verdicts"]) == 0
    assert main(["pipeline", "start", "--task", "t"]) == 0
    manifest = Manifest.locate(root)
    session = SessionDomain(manifest).current(root)
    pipelines = PipelineDomain(manifest)
    record = pipelines.current(session.id)
    record.state = "reviewing"
    pipelines._save(session.id, record)
    write(root, "app/m.py", "one\nTWO\nthree\n")
    capsys.readouterr()
    return root


def _evidence(root: Path) -> dict:
    manifest = Manifest.locate(root)
    session = SessionDomain(manifest).current(root)
    return PipelineDomain(manifest).current(session.id).evidence


def _propose(capsys, tmp_path, entries, *extra) -> tuple[int, dict, str]:
    path = tmp_path / "proposal.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    capsys.readouterr()
    code = main(["guidelines", "verdicts", "propose", str(path), "--json", *extra])
    captured = capsys.readouterr()
    try:
        body = json.loads(captured.out)
    except ValueError:
        body = {}
    return code, body, captured.out + captured.err


# -- ruling 11: the pin (core/verdicts, core/rules, core/guidelines) --------------------------


def _with_exception(text: str, rule: str = "data.single-open") -> str:
    head = f"  - id: {rule}\n"
    at = text.index(head)
    end = text.find("  - id:", at + len(head))
    end = len(text) if end < 0 else end
    block = text[at:end].rstrip("\n") + (
        "\n    exceptions:\n      - path: app/legacy.py\n        reason: retired soon\n"
        "        ruled:\n          by: owner\n          date: \"2026-12-04\"\n"
        "          reason: signed on the page\n          signed: sr-aaaaaaaaaaaa\n")
    return text[:at] + block + text[end:]


class TestTheJudgement:
    def test_an_exception_or_a_ruling_keeps_the_rule_alike(self):
        before = _ruleset().by_id("data.single-open")
        after = _ruleset(_with_exception(RULESET)).by_id("data.single-open")
        assert before != after
        assert verdicts.judged_alike(before, after)
        loosened = replace(after, severity="warn", rationale="why", ruled=None)
        assert verdicts.judged_alike(before, loosened)

    @pytest.mark.parametrize("field, value", [
        ("statement", "Reworded."),
        ("applies_to", ("lib/*.py",)),
        ("exclude", ("app/x.py",)),
    ])
    def test_a_statement_applies_to_or_exclude_change_is_not_alike(self, field, value):
        before = _ruleset().by_id("data.single-open")
        assert not verdicts.judged_alike(before, replace(before, **{field: value}))

    def test_a_check_change_is_not_alike(self):
        before = _ruleset().by_id("data.single-open")
        changed = replace(before, check=replace(before.check, evidence="test"))
        assert not verdicts.judged_alike(before, changed)

    def test_the_one_judgement_answers_both_readers(self):
        rules = _ruleset(_with_exception(RULESET)).rules
        pinned = {r.id: r for r in _ruleset().rules}
        pinned["data.closed"] = replace(pinned["data.closed"], statement="Old wording.")
        args = {"pin": "aaaaaaaaaaaa", "tree_digest": "bbbbbbbbbbbb", "pinned_rules": pinned}
        assert verdicts.pinned_judgement(rules[0], **args) == "aaaaaaaaaaaa"
        assert verdicts.pinned_judgement(rules[1], **args) is None
        assert verdicts.refused_on_pin(rules, **args) == ("data.closed",)

    def test_nothing_refused_when_only_exceptions_moved(self):
        rules = _ruleset(_with_exception(RULESET)).rules
        pinned = {r.id: r for r in _ruleset().rules}
        assert verdicts.refused_on_pin(
            rules, pin="aaaaaaaaaaaa", tree_digest="bbbbbbbbbbbb", pinned_rules=pinned) == ()

    def test_unreadable_pinned_rules_refuse_every_verdict(self):
        rules = _ruleset().rules
        assert verdicts.refused_on_pin(
            rules, pin="aaaaaaaaaaaa", tree_digest="bbbbbbbbbbbb", pinned_rules=None) is None
        assert verdicts.refused_on_pin(
            rules, pin="aaaaaaaaaaaa", tree_digest="aaaaaaaaaaaa", pinned_rules=None) == ()


class TestTheHookWords:
    def _index(self, **kw) -> guidelines.TurnIndex:
        rule = _ruleset().rules[0]
        return guidelines.TurnIndex(source="r.yaml", digest="bbbbbbbbbbbb", total=2,
                                    phases=("review",), rules=(rule,), pin="aaaaaaaaaaaa",
                                    **kw)

    def test_nothing_refused_says_the_pin_judges_every_verdict(self):
        (_, line, _rule) = guidelines.render_turn_index(self._index(pin_refused=()), 40)
        assert "judged against the pin" in line and "refused" not in line

    def test_refused_rules_are_named_and_only_they(self):
        (_, line, _rule) = guidelines.render_turn_index(
            self._index(pin_refused=("data.closed",)), 40)
        assert "data.closed" in line and "every other rule is judged against the pin" in line
        assert "data.single-open" not in line

    def test_unreadable_pinned_rules_keep_the_old_refusal(self):
        (_, line, _rule) = guidelines.render_turn_index(
            self._index(pin_problem="no base recorded"), 40)
        assert "a verdict is refused until they agree" in line
        assert "no base recorded" in line


def _context(root: Path, digest: str, *, state="reviewing", base="work") -> RuleContext:
    return RuleContext(
        manifest=Manifest.locate(root), cwd=root,
        session={"id": "s", "base": base, "files": []},
        pipeline={"methodology": "tdd", "state": state,
                  "ruleset": {"path": RULESET_REL, "digest": digest, "error": None},
                  "evidence": {}},
    )


class TestThePinAfterAnExceptionOnlyRuling:
    def test_the_verdict_is_judged_against_the_pin_and_the_hook_agrees(self, review):
        pinned = _ruleset().digest
        write(review, RULESET_REL, _with_exception(RULESET))
        ctx = _context(review, pinned)
        plan = plan_verdicts(ctx, BOTH[1:])
        assert plan.ok, plan.problems
        assert plan.records[0].ruleset == pinned
        assert plan.tree != pinned
        assert plan.pin_judgements == (
            {"rule": "data.closed", "pin": pinned, "tree": plan.tree, "state": "reviewing"},)
        index = _turn_guidelines(ctx)
        assert index.pin == pinned and index.pin_refused == ()
        words = "\n".join(guidelines.render_turn_index(index, 40))
        assert "refused" not in words and "judged against the pin" in words

    def test_a_rule_whose_statement_changed_is_refused_by_both(self, review):
        pinned = _ruleset().digest
        write(review, RULESET_REL, _with_exception(RULESET).replace(
            "Every opened store is closed on every path.", "Every store closes."))
        ctx = _context(review, pinned)
        assert not plan_verdicts(ctx, BOTH[1:]).ok
        assert plan_verdicts(ctx, [{k: v for k, v in BOTH[0].items() if k != "read"}]).ok
        index = _turn_guidelines(ctx)
        assert index.pin_refused == ("data.closed",)
        assert "data.closed" in "\n".join(guidelines.render_turn_index(index, 40))

    def test_a_recorded_verdict_logs_its_pin_judgement(self, review, capsys):
        pinned = _ruleset().digest
        write(review, RULESET_REL, _with_exception(RULESET))
        path = review.parent / "one.json"
        path.write_text(json.dumps(BOTH[1:]), encoding="utf-8")
        assert main(["guidelines", "verdicts", "submit", str(path)]) == 0
        evidence = _evidence(review)
        assert evidence["verdicts"][0]["ruleset"] == pinned
        (logged,) = evidence["pin_judgements"]
        assert logged["rule"] == "data.closed" and logged["pin"] == pinned
        assert logged["tree"] != pinned


# -- the verdict request through the CLI (rulings 12 and 14, D17) -----------------------------


class TestTheRoundTrip:
    def test_filed_signed_and_recorded_carrying_signed(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        owner = Owner(auth, monkeypatch, [_signer(auth)])
        code, body, text = _propose(capsys, tmp_path, BOTH, "--by", "owner")
        assert code == 0, text
        assert body["rejected"] == []
        record_id = body["signed"]
        assert re.fullmatch(r"sr-[0-9a-f]{12}", record_id)
        assert {r["rule"] for r in body["recorded"]} == {"data.single-open", "data.closed"}
        assert re.fullmatch(r"[0-9a-f]{32}", body["token"])
        evidence = _evidence(review)
        assert [v["signed"] for v in evidence["verdicts"]] == [record_id, record_id]
        assert all("read" not in v for v in evidence["verdicts"])
        (signature,) = evidence["signatures"]
        assert signature["id"] == record_id and sorted(signature["kept"]) == sorted(
            ["data.single-open", "data.closed"])
        assert signature["plan"]["payload"]["verdicts"][0]["read"] == [
            "app/m.py", "docs/architecture/overview.rst"]
        from invariant.core.signing import SignedRecord

        verify_record(SignedRecord.from_dict(signature), [_signer(auth)])
        assert owner.decided
        assert main(["check", "guidelines.verdicts_complete"]) == 0

    def test_the_text_names_the_record_and_the_token(self, review, tmp_path, monkeypatch,
                                                     capsys):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)])
        path = tmp_path / "p.json"
        path.write_text(json.dumps(BOTH), encoding="utf-8")
        capsys.readouterr()
        assert main(["guidelines", "verdicts", "propose", str(path)]) == 0
        out = capsys.readouterr().out
        assert re.search(r"recorded 2 verdicts signed by owner \(record sr-[0-9a-f]{12}, "
                         r"ruleset [0-9a-f]{12}, state reviewing, token [0-9a-f]{32}\)", out)

    def test_a_refused_verdict_files_nothing(self, review, tmp_path, monkeypatch, capsys):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)])
        bad = [BOTH[0], {"rule": "data.closed", "status": "pass"}]
        code, body, _text = _propose(capsys, tmp_path, bad)
        assert code == 1
        assert body["recorded"] == [] and body["refused"][0]["predicate"] == "P2"
        assert signing_home().open_requests(int(NOW)) == []
        assert "verdicts" not in _evidence(review)

    def test_a_bad_read_files_nothing(self, review, tmp_path, monkeypatch, capsys):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)])
        code, body, _text = _propose(capsys, tmp_path, [{**BOTH[1], "read": "app/m.py"}])
        assert code == 1 and body["refused"][0]["predicate"] == "shape"
        assert signing_home().open_requests(int(NOW)) == []

    def test_no_signer_files_nothing(self, review, tmp_path, monkeypatch, capsys):
        Owner(Authenticator(), monkeypatch, [])
        code, body, _text = _propose(capsys, tmp_path, BOTH)
        assert code == 1 and "signer" in body["refused"]
        assert "verdicts" not in _evidence(review)

    def test_a_by_naming_no_signer_is_refused_and_files_nothing(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)])
        code, body, _text = _propose(capsys, tmp_path, BOTH, "--by", "nobody")
        assert code == 1 and "names no registered signer" in body["refused"]
        assert signing_home().open_requests(int(NOW)) == []

    def test_unsigned_it_names_the_request_and_a_rerun_finds_it(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        owner = Owner(auth, monkeypatch, [_signer(auth)], sign=False)
        code, body, text = _propose(capsys, tmp_path, BOTH)
        assert code == 1 and body["refused"] == "not signed yet"
        assert "waiting for a signature: request" in text
        request = body["request"]
        owner.sign = True
        code, body, _text = _propose(capsys, tmp_path, BOTH)
        assert code == 0 and body["request"] == request


class TestPartialRejection:
    def test_the_kept_are_recorded_and_the_rejected_come_back_with_their_notes(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)],
              reject={"data.closed": "line 2 opens, it does not close"})
        code, body, _text = _propose(capsys, tmp_path, BOTH)
        assert code == 1
        assert [r["rule"] for r in body["recorded"]] == ["data.single-open"]
        assert body["rejected"] == [
            {"rule": "data.closed", "note": "line 2 opens, it does not close"}]
        evidence = _evidence(review)
        assert [v["rule"] for v in evidence["verdicts"]] == ["data.single-open"]
        (signature,) = evidence["signatures"]
        assert signature["kept"] == ["data.single-open"]
        assert signature["rejected"] == body["rejected"]

    def test_the_text_names_each_returned_verdict(self, review, tmp_path, monkeypatch,
                                                   capsys):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)], reject={"data.closed": "cite the close"})
        path = tmp_path / "p.json"
        path.write_text(json.dumps(BOTH), encoding="utf-8")
        capsys.readouterr()
        assert main(["guidelines", "verdicts", "propose", str(path)]) == 1
        out = capsys.readouterr().out
        assert "returned by the owner:" in out and "data.closed: cite the close" in out

    def test_every_verdict_rejected_is_sent_back_and_nothing_recorded(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)],
              reject={"data.closed": "no", "data.single-open": "also no"})
        code, body, _text = _propose(capsys, tmp_path, BOTH)
        assert code == 1 and body["recorded"] == [] and body["signed"] is None
        assert {r["rule"] for r in body["rejected"]} == {"data.closed", "data.single-open"}
        assert "verdicts" not in _evidence(review)
        assert signing_home().open_requests(int(NOW) + 10) == []


class TestThePlanChangedAfterSigning:
    def test_a_cited_file_edited_after_the_signature_is_refused_and_nothing_recorded(
        self, review, tmp_path, monkeypatch, capsys
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        Owner(auth, monkeypatch, [_signer(auth)],
              after=lambda: write(review, "app/m.py", "one\nTHREE\nthree\n"))
        code, body, text = _propose(capsys, tmp_path, BOTH)
        assert code == 2, text
        assert "changed since it was signed" in body["refused"]
        assert "verdicts" not in _evidence(review)


# -- the flow (domains/signing) -----------------------------------------------------------------


def _verdict_plan(rules=("a.one", "a.two")) -> Confirmation:
    return Confirmation(
        command="guidelines verdicts propose", project="example.org/acme/widgets", files=(),
        shown=tuple(f"{r} pass" for r in rules), question="Sign the verdicts you keep?",
        payload={"session": "s", "state": "reviewing",
                 "verdicts": [{"rule": r, "status": "pass"} for r in rules]})


class TestTheFlow:
    def _flow(self, desk, auth, *, decide=None):
        now = [NOW]

        def sleep(seconds):
            now[0] += seconds
            if decide is not None:
                decide(desk, int(now[0]))

        return VerdictSigning(desk, [_signer(auth)], lambda request: None,
                              clock=lambda: now[0], sleep=sleep, wait_seconds=10)

    def test_a_spent_nonce_is_refused_and_writes_nothing(self, tmp_path):
        desk = SigningHome(tmp_path / "signing")
        auth = Authenticator()

        def decide(d, now):
            for r in d.open_requests(now):
                kept = list(r.rules)
                d.put_signature(r.id, Assertion.from_dict(auth.get(r.challenge(kept))),
                                at=now, kept=kept)

        flow = self._flow(desk, auth, decide=decide)
        plan = _verdict_plan()
        decided = flow.confirm(plan, by="owner")
        assert isinstance(decided, Decided)
        desk.spend_nonce(decided.request.nonce)
        with pytest.raises(SigningRefused, match="spent already"):
            flow.commit(decided, plan)

    def test_a_changed_plan_is_refused_with_exit_two_and_the_nonce_kept(self, tmp_path):
        desk = SigningHome(tmp_path / "signing")
        auth = Authenticator()

        def decide(d, now):
            for r in d.open_requests(now):
                d.put_signature(r.id, Assertion.from_dict(auth.get(r.challenge(list(r.rules)))),
                                at=now, kept=list(r.rules))

        flow = self._flow(desk, auth, decide=decide)
        decided = flow.confirm(_verdict_plan(), by="owner")
        with pytest.raises(PlanChanged) as caught:
            flow.commit(decided, _verdict_plan(rules=("a.one",)))
        assert caught.value.exit_code == 2
        assert not desk.nonce_spent(decided.request.nonce)
        record = flow.commit(decided, _verdict_plan())
        assert record.kept == ("a.one", "a.two")
        verify_record(record, [_signer(auth)])

    def test_a_signature_over_another_kept_set_does_not_verify(self, tmp_path):
        desk = SigningHome(tmp_path / "signing")
        auth = Authenticator()

        def decide(d, now):
            for r in d.open_requests(now):
                d.put_signature(r.id, Assertion.from_dict(auth.get(r.challenge(list(r.rules)))),
                                at=now, kept=["a.one"])

        flow = self._flow(desk, auth, decide=decide)
        with pytest.raises(SigningRefused):
            flow.confirm(_verdict_plan(), by="owner")

    def test_unsigned_waits_and_sent_back_returns(self, tmp_path):
        desk = SigningHome(tmp_path / "signing")
        auth = Authenticator()
        waited = self._flow(desk, auth).confirm(_verdict_plan(), by="owner")
        assert isinstance(waited, Waiting)

        def decide(d, now):
            for r in d.open_requests(now):
                for rule in r.rules:
                    d.reject(r.id, rule, f"no {rule}")
                d.send_back(r.id, at=now)

        returned = self._flow(desk, auth, decide=decide).confirm(_verdict_plan(), by="owner")
        assert isinstance(returned, Returned)
        assert returned.rejected == {"a.one": "no a.one", "a.two": "no a.two"}
        assert desk.open_requests(int(NOW)) == []

    def test_pick_signer_is_d7s_choice(self):
        auth, other = Authenticator(), Authenticator()
        who, keys = pick_signer([_signer(auth)], None)
        assert who == "owner" and keys == [_signer(auth)]
        with pytest.raises(SigningRefused, match="names none"):
            pick_signer([_signer(auth), _signer(other, "second")], None)
        with pytest.raises(SigningRefused, match="no signer"):
            pick_signer([], "owner")


class TestTheKeptDigest:
    def test_it_binds_the_kept_set_in_any_order(self):
        assert kept_digest("d", ["b", "a"]) == kept_digest("d", ["a", "b"])
        assert kept_digest("d", ["a"]) != kept_digest("d", ["a", "b"])
        assert kept_digest("d", ["a"]) != kept_digest("e", ["a"])


# -- the page (oracle/signing, D18) ----------------------------------------------------------


class TestThePage:
    @pytest.fixture
    def filed(self, tmp_path):
        desk = SigningHome(tmp_path / "signing")
        auth = Authenticator()
        request = desk.file(_verdict_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID,
                            now=int(NOW), kind="verdicts")
        page = SigningPage(desk, lambda: [_signer(auth)], clock=lambda: NOW)
        return desk, auth, request, page

    def test_the_view_lists_every_verdict_and_the_kept_challenge(self, filed):
        _desk, _auth, request, page = filed
        (shown,) = page.view(RP_ID)["requests"]
        assert shown["kind"] == "verdicts"
        assert [v["rule"] for v in shown["verdicts"]] == ["a.one", "a.two"]
        assert shown["kept"] == ["a.one", "a.two"]
        assert _unb64(shown["challenge"]) == request.challenge(["a.one", "a.two"])

    def test_a_rejection_changes_the_challenge_and_keep_restores_it(self, filed):
        _desk, _auth, request, page = filed
        status, body = page.reject({"request": request.id, "rule": "a.two", "note": "why"})
        assert status == 200 and body["rejected"] == "why"
        (shown,) = page.view(RP_ID)["requests"]
        assert shown["kept"] == ["a.one"]
        assert shown["verdicts"][1]["rejected"] == "why"
        assert _unb64(shown["challenge"]) == request.challenge(["a.one"])
        status, _ = page.reject({"request": request.id, "rule": "a.two", "note": None})
        assert status == 200
        assert page.view(RP_ID)["requests"][0]["kept"] == ["a.one", "a.two"]

    @pytest.mark.parametrize("sent, status", [
        ({"rule": "a.nine", "note": "x"}, 400),
        ({"rule": "a.one", "note": ""}, 400),
        ({"rule": "a.one", "note": "x" * 281}, 400),
        ({"rule": "a.one", "note": 3}, 400),
    ])
    def test_a_bad_rejection_is_refused(self, filed, sent, status):
        _desk, _auth, request, page = filed
        assert page.reject({"request": request.id, **sent})[0] == status

    def test_an_unknown_request_is_404_and_a_ruling_request_409(self, filed, tmp_path):
        desk, auth, _request, page = filed
        assert page.reject({"request": "abcdefabcdef", "rule": "a", "note": "x"})[0] == 404
        ruling = desk.file(_verdict_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID,
                           now=int(NOW))
        assert page.reject({"request": ruling.id, "rule": "a.one", "note": "x"})[0] == 409
        assert page.send_back({"request": ruling.id})[0] == 409
        assert page.send_back({"request": "abcdefabcdef"})[0] == 404

    def test_sign_verifies_over_the_kept_set_only(self, filed):
        desk, auth, request, page = filed
        page.reject({"request": request.id, "rule": "a.two", "note": "why"})
        stale = auth.get(request.challenge(["a.one", "a.two"]))
        assert page.sign({"request": request.id, "assertion": stale}, RP_ID)[0] == 400
        good = auth.get(request.challenge(["a.one"]))
        assert page.sign({"request": request.id, "assertion": good}, RP_ID)[0] == 200
        decision = desk.decision(request.id)
        assert decision.kept == ("a.one",) and decision.rejected == {"a.two": "why"}
        assert page.reject({"request": request.id, "rule": "a.one", "note": "late"})[0] == 409

    def test_nothing_kept_is_sent_back_never_signed(self, filed):
        desk, auth, request, page = filed
        assert page.send_back({"request": request.id})[0] == 409
        for rule in ("a.one", "a.two"):
            page.reject({"request": request.id, "rule": rule, "note": "no"})
        assert page.sign({"request": request.id,
                          "assertion": auth.get(request.challenge([]))}, RP_ID)[0] == 409
        assert page.send_back({"request": request.id}) == (
            200, {"returned": True, "request": request.id})
        assert desk.decision(request.id).assertion is None
        assert page.send_back({"request": request.id})[0] == 409

    def test_an_expired_request_takes_no_rejection(self, filed):
        desk, auth, request, _page = filed
        later = SigningPage(desk, lambda: [_signer(auth)], clock=lambda: NOW + 2 * 86400)
        assert later.reject({"request": request.id, "rule": "a.one", "note": "x"})[0] == 409


class TestTheRoutes:
    def test_the_web_app_routes_reject_and_return(self):
        from invariant.oracle import web

        assert web.SIGNING_REJECT_PATH in web.SIGNING_PATHS
        assert web.SIGNING_RETURN_PATH in web.SIGNING_PATHS
        assert web.body_cap(web.SIGNING_REJECT_PATH) == web.SIGNING_BODY_CAP


class TestTheRecordKey:
    def test_signed_is_the_engines_key(self):
        record = verdicts.VerdictRecord(
            rule="r", status="pass", citations=(), tests=(), na_condition=None, note=None,
            ruleset="aaaaaaaaaaaa", state="reviewing", surface="cli", signed="sr-aaaaaaaaaaaa")
        assert record.record()["signed"] == "sr-aaaaaaaaaaaa"
        assert "signed" not in replace(record, signed=None).record()
        sub, problems = verdicts.resubmitted(record.record())
        assert problems == () and sub.rule == "r"
        _sub, problems = verdicts.parse_entry({"rule": "r", "status": "pass", "signed": "x"})
        assert "unknown key signed" in problems[0].message


# -- the reviewer's instructions (ruling 13, D20) --------------------------------------------


AGENTS = Path(cli_main.__file__).resolve().parent.parent / "data" / "agents"


class TestTheReviewer:
    def test_for_the_exception_it_files_its_verdicts_for_signing_and_waits(self):
        # Since ruling 15 (DEC_ADR_037_D21) only where its host refused its own
        # verdicts submit for permission; tests/test_idea_085_* hold the rest.
        text = re.sub(r"\s+", " ", (AGENTS / "compliance-reviewer.md").read_text())
        assert "invariant guidelines verdicts propose" in text
        assert "outside the project tree" in text
        assert "returned by the owner" in text or "rejected" in text
        assert "only the reworked verdicts" in text
        assert "invariant guidelines verdict <rule-id> --status pass" not in text


# -- the page's verdict card (oracle/webpage, oracle/panel, D18) ----------------------------


def _verdict_request(**over):
    from webauthn_fake import RP_ID as rp

    return {"id": "a1b2c3d4e5f6", "kind": "verdicts", "project": "example.org/acme/widgets",
            "command": "guidelines verdicts propose", "shown": [], "question": "",
            "who": "owner", "challenge": "AQID", "rp_id": rp, "keys": ["CQ"], "expires": 0,
            "signed": False, "kept": ["a.one", "a.two"],
            "verdicts": [
                {"rule": "a.one", "status": "pass", "evidence": ["app/m.py 2-2"],
                 "note": "one handle", "read": ["app/m.py"], "rejected": None},
                {"rule": "a.two", "status": "pass", "evidence": ["app/m.py 2-2"],
                 "note": None, "read": [], "rejected": None}], **over}


def _card(answers: dict, case: str) -> dict:
    from test_adr_037_oracle_signing import _drive

    return _drive(answers, case)


def _engine():
    from test_oracle_web import ENGINE

    return ENGINE


@pytest.mark.skipif(_engine() is None, reason="no JavaScript engine runs here")
class TestTheVerdictCard:
    def _state(self, request):
        from test_adr_037_oracle_signing import _signing_state

        return _signing_state([request])

    def test_every_verdict_is_listed_with_reject_and_one_sign_for_the_kept(self):
        result = _card({"/api/state": [200, self._state(_verdict_request())]}, r"""
  const card = withClass(screen(), "sign-card")[0];
  say({title: texts(card, "card-title"), heads: texts(card, "row-title"),
       notes: texts(card, "note"), rejects: withClass(card, "pill").length,
       sign: !!button("Sign 2 kept…"), back: !!button("Send back")});""")
        assert result["title"] == ["Verdicts to sign"]
        assert result["heads"] == ["a.one · pass", "a.two · pass"]
        assert "Read: app/m.py" in result["notes"] and "one handle" in result["notes"]
        assert result["rejects"] == 2 and result["sign"] and not result["back"]

    def test_reject_posts_the_note_with_no_passkey(self):
        result = _card({"/api/state": [200, self._state(_verdict_request())],
                        "/api/signing/reject": [200, {"rejected": "why"}]}, r"""
  const card = () => withClass(screen(), "sign-card")[0];
  tap(find(card(), (n) => n.tagName === "BUTTON" && n.textContent === "Reject…"));
  const field = find(card(), (n) => n.tagName === "INPUT");
  field.fire("focus");
  field.value = "line 2 opens it";
  field.fire("input");
  tap(button("Reject"));
  await settle();
  say({posted: posted, gets: gets.length});""")
        assert result["posted"] == [
            {"request": "a1b2c3d4e5f6", "rule": "a.one", "note": "line 2 opens it"}]
        assert result["gets"] == 0

    def test_an_empty_note_posts_nothing_and_asks_why(self):
        result = _card({"/api/state": [200, self._state(_verdict_request())]}, r"""
  const card = () => withClass(screen(), "sign-card")[0];
  tap(find(card(), (n) => n.tagName === "BUTTON" && n.textContent === "Reject…"));
  tap(button("Reject"));
  say({posted: posted.length, notes: texts(card(), "note")});""")
        assert result["posted"] == 0
        assert "Write why, so the agent can act on it." in result["notes"]

    def test_a_rejected_verdict_shows_its_note_and_keep(self):
        request = _verdict_request(kept=["a.one"])
        request["verdicts"][1]["rejected"] = "cite the close"
        result = _card({"/api/state": [200, self._state(request)],
                        "/api/signing/reject": [200, {"rejected": None}]}, r"""
  const card = withClass(screen(), "sign-card")[0];
  const shown = withClass(card, "deletes").map((n) => n.textContent);
  const sign = !!button("Sign 1 kept…");
  tap(button("Keep"));
  await settle();
  say({shown: shown, sign: sign, posted: posted});""")
        assert any("Rejected: cite the close" in t for t in result["shown"])
        assert result["sign"]
        assert result["posted"] == [{"request": "a1b2c3d4e5f6", "rule": "a.two", "note": None}]

    def test_nothing_kept_offers_send_back_not_sign(self):
        request = _verdict_request(kept=[])
        for verdict in request["verdicts"]:
            verdict["rejected"] = "no"
        result = _card({"/api/state": [200, self._state(request)],
                        "/api/signing/return": [200, {"returned": True}]}, r"""
  const sign = find(screen(), (n) => n.tagName === "BUTTON" && /^Sign/.test(n.textContent));
  tap(button("Send back"));
  await settle();
  say({sign: !!sign, posted: posted, gets: gets.length,
       notes: texts(withClass(screen(), "sign-card")[0], "note")});""")
        assert not result["sign"] and result["gets"] == 0
        assert result["posted"] == [{"request": "a1b2c3d4e5f6"}]
        assert "Sent back. The agent reads each note." in result["notes"]

    def test_sign_gets_in_the_tap_with_the_kept_challenge(self):
        result = _card({"/api/state": [200, self._state(_verdict_request())],
                        "/api/signing/sign": [200, {"signed": True}]}, r"""
  tap(button("Sign 2 kept…"));
  const inTheTap = gets.slice();
  await settle();
  say({gets: inTheTap, posted: posted.map((p) => p.request)});""")
        assert result["gets"] == [{"inTap": True}]
        assert result["posted"] == ["a1b2c3d4e5f6"]


def test_every_verdict_word_is_in_the_panel():
    from invariant.oracle import panel

    for key in ("signing_verdicts", "signing_reject", "signing_reject_note",
                "signing_reject_send", "signing_rejected", "signing_keep", "signing_sign_kept",
                "signing_return", "signing_returned", "signing_note_needed",
                "signing_reject_failed", "signing_read"):
        assert panel.WORDS.get(key), key

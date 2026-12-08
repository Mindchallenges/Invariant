"""ADR-037 increment 5: the pin a ruling keeps, and the verdict record's engine key.

Ruling 11 and DEC_ADR_037_D16. A rule whose statement, applies_to and check
the pin holds unchanged is judged against the pin, however its exceptions or
ruled entries moved the digest; the turn hook names exactly the rules a
verdict is refused on, through the one judgement P1 asks; each verdict judged
against a moved pin is logged in ``evidence["pin_judgements"]``.

The same increment's verdict request (rulings 12 to 14, D17 to D20) was
retired by ADR-040 increment 5 (DEC_ADR_040_I5); what stays of it is the
``signed`` key a record written before carries, still the engine's. The
``review`` fixture and the signer helpers here are shared with the oversight
tests (ADR-040, IDEA_085).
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
from invariant.core.signing import Signer
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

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
    {"rule": "data.single-open", "status": "pass", "citations": CITE, "note": "one handle"},
    {"rule": "data.closed", "status": "pass", "citations": CITE},
]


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
    assert main(["session", "start", "pin-judgement"]) == 0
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
        assert plan_verdicts(ctx, BOTH[:1]).ok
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


class TestTheRecordKey:
    def test_signed_stays_the_engines_key(self):
        # ADR-040 I5: nothing writes signed now, but a record the retired
        # verdict request wrote keeps it, so the re-check drops it and a
        # submission naming it is refused.
        record = verdicts.VerdictRecord(
            rule="r", status="pass", citations=(), tests=(), na_condition=None, note=None,
            ruleset="aaaaaaaaaaaa", state="reviewing", surface="cli")
        assert "signed" not in record.record()
        sub, problems = verdicts.resubmitted({**record.record(), "signed": "sr-aaaaaaaaaaaa"})
        assert problems == () and sub.rule == "r"
        _sub, problems = verdicts.parse_entry({"rule": "r", "status": "pass", "signed": "x"})
        assert "unknown key signed" in problems[0].message


# -- the reviewer's instructions (ADR-040 D5) ------------------------------------------------


AGENTS = Path(cli_main.__file__).resolve().parent.parent / "data" / "agents"


class TestTheReviewer:
    def test_it_files_no_verdicts_for_signing(self):
        # ADR-040 D5 (ruling 10): a submission the host denies bails, naming
        # the submit line; the propose command is retired (I5).
        text = re.sub(r"\s+", " ", (AGENTS / "compliance-reviewer.md").read_text())
        assert "invariant guidelines verdicts propose" not in text
        assert "outside the project tree" in text
        assert "invariant guidelines verdict <rule-id> --status pass" not in text

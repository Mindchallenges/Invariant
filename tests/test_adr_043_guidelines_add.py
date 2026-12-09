# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-043 increment 1: ``guidelines add`` records the user's ruling that
adds rules of the project's own (DEC_ADR_043_D3, DEC_ADR_043_I1).

The text edit (``core/guidelines.add_rules``), its planner
(``domains/guidelines.plan_add``) and the command, at a terminal and on the
signing route, where the phone is ``webauthn_fake``'s passkey. The landing
gate re-verifies every added rule's signed ruling against the one record.
Every repository here is a scratch one; nothing reads the real ruleset.
"""

from __future__ import annotations

import datetime
import json

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    RULESET,
    SRP,
    TODAY,
    context,
    gate,
    no_terminal,
    parse,
    repo,
    run,
    terminal,
)
from test_adr_037_signed_rulings import LOG_REL, Phone, _config, _log, _signer
from test_guidelines_domain import RULESET_REL
from webauthn_fake import Authenticator

from invariant.core import guidelines
from invariant.core.signingstore import signing_home
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

DAY = datetime.date(2026, 12, 10)
RULED = {"by": "owner", "date": "2026-12-10", "reason": "the user's guidelines"}


def page_rule(rule_id: str, title: str, section: str = "page", indent: int = 2) -> str:
    pad = " " * indent
    return "".join(f"{pad}{line}\n" if line else "\n" for line in f"""\
- id: {rule_id}
  section: {section}
  title: {title}
  statement: >
    A card carries an action the user can take there,
    or one sentence saying where to act.
  severity: blocker
  owner: user
  phases: [design, review]
  applies_to:
    - app/page.py
  check:
    kind: judgement
    evidence: citation
    scope: diff
    not_applicable_when:
      - id: no_executable_change
        mechanical: {{no_executable_change: true}}
  fix: design
  rationale: >
    The user's guideline.
  links:
    - DEC_ADR_043_D2""".splitlines())


ADDITIONS = (
    "# the page's guidelines\n"
    "sections:\n"
    "  - id: page\n"
    "    title: The page\n"
    "rules:\n"
    + page_rule("page.every-row-acts", "Every row acts or explains")
    + page_rule("page.plain-words", "Plain words")
)


def _write_additions(root, text: str = ADDITIONS, name: str = "additions.yaml"):
    path = root / name
    path.write_text(text)
    return path


# -- the text edit (core/guidelines) ------------------------------------------------------


class TestAddRules:
    def test_it_appends_the_sections_and_rules_each_with_its_ruled(self):
        edit = guidelines.add_rules(RULESET, ADDITIONS, RULED)
        assert edit.text.startswith(RULESET.split("layers:")[0])
        assert RULESET.split("rules:\n")[1] in edit.text
        data = yaml.safe_load(edit.text)
        assert [s["id"] for s in data["sections"]] == ["solid", "page"]
        added = data["rules"][-2:]
        assert [r["id"] for r in added] == ["page.every-row-acts", "page.plain-words"]
        assert all(r["ruled"] == RULED for r in added)
        assert "# The project's ruleset; this comment is kept by every edit." in edit.text
        ruleset = parse(edit.text)
        assert ruleset.any_rule("page.plain-words").ruled == guidelines.Ruling(**RULED)

    def test_the_entry_is_what_is_written_and_reads_as_yaml(self):
        edit = guidelines.add_rules(RULESET, ADDITIONS, RULED)
        entry = yaml.safe_load(edit.entry)
        assert [s["id"] for s in entry["sections"]] == ["page"]
        assert [r["ruled"] for r in entry["rules"]] == [RULED, RULED]
        assert "# the page's guidelines" not in edit.entry

    def test_a_signed_ruling_is_written_with_its_record(self):
        ruled = {**RULED, "signed": "sr-abcdefabcdef"}
        edit = guidelines.add_rules(RULESET, ADDITIONS, ruled)
        assert all(r["ruled"]["signed"] == "sr-abcdefabcdef"
                   for r in yaml.safe_load(edit.text)["rules"][-2:])

    def test_rules_into_a_section_the_ruleset_holds_need_no_sections(self):
        additions = "rules:\n" + page_rule("solid.more", "More", section="solid", indent=0)
        edit = guidelines.add_rules(RULESET, additions, RULED)
        (added,) = yaml.safe_load(edit.text)["rules"][-1:]
        assert added["id"] == "solid.more" and added["section"] == "solid"
        assert "sections:" not in edit.entry
        assert "\n  - id: solid.more\n" in edit.text
        parse(edit.text)

    @pytest.mark.parametrize("additions, why", [
        ("- a\n", "mapping"),
        ("rules: []\nversion: 3\n", "version"),
        ("sections: []\n", "no rule"),
        ("rules:\n  - section: page\n", "id"),
        ("rules:\n" + page_rule("page.a", "A") + page_rule("page.a", "A"), "twice"),
        ("rules:\n" + page_rule(SRP, "Again", section="solid"), "holds"),
        ("rules:\n  - {id: page.a, section: page}\n  - id: page.b\n    ruled: {by: x}\n",
         "ruled"),
        ("rules:\n  - id: page.a\n    origin: {set: defaults}\n", "origin"),
        ("rules:\n  - id: page.a\n    exceptions: []\n", "exceptions"),
        ("sections:\n  - id: solid\n    title: Again\nrules:\n" + page_rule("page.a", "A"),
         "section solid"),
        ("rules: [{id: page.a}]\n", "inline"),
        ("rules:\n  - id: page.a\n", None),
    ])
    def test_it_refuses(self, additions, why):
        if why is None:
            # A rule the line editor copies but the ruleset cannot hold is the
            # validation's to refuse, not the edit's.
            guidelines.add_rules(RULESET, additions, RULED)
            return
        with pytest.raises(guidelines.RulesetError, match=why):
            guidelines.add_rules(RULESET, additions, RULED)

    def test_an_id_held_beyond_the_text_is_refused(self):
        with pytest.raises(guidelines.RulesetError, match="layers.inner-depends-inward"):
            guidelines.add_rules(
                RULESET, "rules:\n  - id: layers.inner-depends-inward\n", RULED,
                held=("layers.inner-depends-inward",))

    def test_a_retired_id_is_refused(self):
        retired = RULESET + 'retired:\n  - id: page.gone\n    ruled: {by: o, date: "2026-12-01", reason: r}\n'
        with pytest.raises(guidelines.RulesetError, match="retired"):
            guidelines.add_rules(retired, "rules:\n  - id: page.gone\n", RULED)

    def test_a_ruleset_that_does_not_read_is_refused(self):
        with pytest.raises(guidelines.RulesetError, match="not valid YAML"):
            guidelines.add_rules("rules: [\n", ADDITIONS, RULED)

    def test_a_ruleset_writing_rules_inline_is_refused(self):
        with pytest.raises(guidelines.RulesetError, match="inline"):
            guidelines.add_rules("version: 2\nsections: []\nrules: []\n", ADDITIONS, RULED)

    def test_a_result_that_does_not_read_back_is_unwritable(self, monkeypatch):
        monkeypatch.setattr(guidelines, "_exact", _never_exact)
        with pytest.raises(guidelines.EditUnwritable) as caught:
            guidelines.add_rules(RULESET, ADDITIONS, RULED)
        assert "page.plain-words" in caught.value.entry


def _never_exact(text, expected, entry):
    raise guidelines.EditUnwritable(["does not read back"], entry)


# -- the planner (domains/guidelines) ----------------------------------------------------


class TestPlanAdd:
    def test_it_plans_the_ruling_and_names_what_it_adds(self, repo):
        domain = GuidelinesDomain(context(repo))
        edit = domain.plan_add(ADDITIONS, by="owner", reason="the user's guidelines", today=DAY)
        assert edit.relpath == RULESET_REL and edit.before == RULESET
        assert edit.what == "add 2 rules (page.every-row-acts, page.plain-words) and the section page"
        assert yaml.safe_load(edit.after)["rules"][-1]["ruled"] == RULED
        signed = domain.plan_add(ADDITIONS, by="owner", reason="the user's guidelines",
                                 today=DAY, signed="sr-aaaaaaaaaaaa")
        assert 'signed: "sr-aaaaaaaaaaaa"' in signed.after

    def test_one_rule_into_a_held_section_is_worded_so(self, repo):
        domain = GuidelinesDomain(context(repo))
        additions = "rules:\n" + page_rule("solid.more", "More", section="solid")
        edit = domain.plan_add(additions, by="owner", reason="r", today=DAY)
        assert edit.what == "add 1 rule (solid.more)"

    def test_a_derived_rule_id_is_refused(self, repo):
        domain = GuidelinesDomain(context(repo))
        additions = "rules:\n" + page_rule("layers.inner-depends-inward", "X", section="solid")
        with pytest.raises(EditRefused, match="layers.inner-depends-inward"):
            domain.plan_add(additions, by="owner", reason="r", today=DAY)

    def test_a_result_that_does_not_validate_is_refused(self, repo):
        domain = GuidelinesDomain(context(repo))
        with pytest.raises(EditRefused, match="does not validate"):
            domain.plan_add("rules:\n  - id: page.a\n", by="owner", reason="r", today=DAY)

    def test_a_ruling_needs_words(self, repo):
        domain = GuidelinesDomain(context(repo))
        with pytest.raises(EditRefused, match="--reason"):
            domain.plan_add(ADDITIONS, by="owner", reason=" ", today=DAY)

    def test_an_edit_it_cannot_make_in_place_is_planned_to_add_by_hand(self, repo, monkeypatch):
        monkeypatch.setattr(guidelines, "_exact", _never_exact)
        edit = GuidelinesDomain(context(repo)).plan_add(ADDITIONS, by="o", reason="r", today=DAY)
        assert edit.after is None and "does not read back" in edit.why
        assert "page.plain-words" in edit.entry


# -- the command (cli/main) ---------------------------------------------------------------


class TestAddCommand:
    def test_at_a_terminal_it_asks_and_writes(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        asked = terminal("y")
        code, text = run(capsys, "guidelines", "add", str(path), "--by", "owner",
                         "--reason", "the user's guidelines")
        assert code == 0, text
        assert asked and "Add these rules?" in asked[0]
        assert "page.plain-words" in text and "the entry written" in text
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        assert data["rules"][-1]["ruled"] == {**RULED, "date": TODAY}
        assert _log(repo) == []

    def test_declined_at_a_terminal_writes_nothing(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        terminal("n")
        code, _text = run(capsys, "guidelines", "add", str(path), "--by", "owner",
                          "--reason", "r")
        assert code == 1 and (repo / RULESET_REL).read_text() == RULESET

    def test_with_no_terminal_and_no_signer_it_refuses(self, repo, capsys, no_terminal,
                                                       monkeypatch):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        code, text = run(capsys, "guidelines", "add", str(path), "--reason", "r")
        assert code == 1 and "terminal" in text
        assert (repo / RULESET_REL).read_text() == RULESET

    def test_signed_on_the_phone_it_writes_every_rule_and_the_landing_verifies_them(
        self, repo, capsys, no_terminal, monkeypatch, _no_real_notifier
    ):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "add", str(path), "--to", "owner",
                         "--reason", "the user's guidelines", "--json")
        assert code == 0, text
        (record,) = _log(repo)
        assert record["plan"]["command"] == "guidelines add"
        assert str(path) not in json.dumps(record["plan"])
        data = yaml.safe_load((repo / RULESET_REL).read_text())
        added = data["rules"][-2:]
        assert all(r["ruled"] == {**RULED, "date": TODAY, "signed": record["id"]}
                   for r in added)
        written, _end = json.JSONDecoder().raw_decode(text)
        assert written["written"] is True and written["signed"] == record["id"]
        verdict = gate(context(repo), "guidelines.user_rules_ruled").verdict
        assert verdict.ok and not verdict.skipped, verdict.message

    def test_a_signed_record_the_log_lost_fails_the_landing(
        self, repo, capsys, no_terminal, monkeypatch, _no_real_notifier
    ):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = run(capsys, "guidelines", "add", str(path), "--to", "owner",
                         "--reason", "r")
        assert code == 0, text
        (repo / LOG_REL).write_text("")
        verdict = gate(context(repo), "guidelines.user_rules_ruled").verdict
        assert not verdict.ok and "page.every-row-acts" in verdict.message

    def test_dry_run_prints_the_plan_and_writes_and_files_nothing(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        path = _write_additions(repo)
        _config([_signer(Authenticator())])
        code, text = run(capsys, "guidelines", "add", str(path), "--to", "owner",
                         "--reason", "r", "--dry-run")
        assert code == 0, text
        assert "page.plain-words" in text and "nothing was written" in text
        assert (repo / RULESET_REL).read_text() == RULESET
        assert signing_home().open_requests(2_000_000_000) == []
        code, text = run(capsys, "guidelines", "add", str(path), "--reason", "r",
                         "--dry-run", "--json")
        planned = json.loads(text)
        assert planned["dry_run"] is True and planned["written"] is False
        assert planned["file"] == RULESET_REL and "page.plain-words" in planned["entry"]

    def test_a_file_that_cannot_be_read_is_refused(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        terminal("y")
        code, text = run(capsys, "guidelines", "add", "missing.yaml", "--by", "owner",
                         "--reason", "r")
        assert code == 2 and "missing.yaml" in text
        assert (repo / RULESET_REL).read_text() == RULESET

    def test_a_refused_addition_exits_2_naming_why(self, repo, capsys, terminal, monkeypatch):
        monkeypatch.chdir(repo)
        path = _write_additions(repo, "rules:\n" + page_rule(SRP, "Again", section="solid"))
        terminal("y")
        code, text = run(capsys, "guidelines", "add", str(path), "--by", "owner",
                         "--reason", "r")
        assert code == 2 and SRP in text

# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-045 increment 1: ``guidelines amend`` changes a rule's words and adds
to where it looks, in one request for all of it (DEC_ADR_045_D4,
DEC_ADR_045_I1).

The text edit (``core/guidelines.amend_rules``), its planner
(``domains/guidelines.plan_amend``) and the command, at a terminal and on the
signing route, where the phone is ``webauthn_fake``'s passkey. Every
repository here is a scratch one; nothing reads the real ruleset.
"""

from __future__ import annotations

import datetime
import json

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    OCP,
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
from test_adr_037_signed_rulings import Phone, _config, _log, _signer
from test_guidelines_domain import RULESET_REL
from webauthn_fake import Authenticator

from invariant.core import guidelines, verdicts
from invariant.core.signingstore import signing_home
from invariant.domains.guidelines import EditRefused, GuidelinesDomain

DAY = datetime.date(2026, 12, 10)
WHY = "a line may show its tasks"
RULED = {"by": "owner", "date": "2026-12-10", "reason": WHY}
OLD = {"by": "owner", "date": "2026-11-30", "reason": "as first written",
       "signed": "sr-bbbbbbbbbbbb"}
DECISION = "DEC_ADR_045_D4"
COUNTED, NAMED = "page.counted", "page.named"
LAYER_RULE = "layers.inner-depends-inward"

PAGE_RULES = f"""\
  # The page's own rules.
  - id: {COUNTED}
    section: solid
    title: Counted
    statement: >
      It gets one row and its own screen, never a card
      per item.
    severity: blocker
    owner: user
    phases: [design, review]
    applies_to:
      - app/page.py
    check: {{kind: judgement, evidence: citation, scope: diff}}
    links:
      - DEC_ADR_043_D2
    ruled:
      by: "owner"
      date: "2026-11-30"
      reason: "as first written"
      signed: "sr-bbbbbbbbbbbb"
  - id: {NAMED}
    section: solid
    title: Named
    statement: |
      Name the ones that differ.

      Fix: fold the rest.
    severity: warn
    phases: [review]
    applies_to:
      - app/page.py
    check: {{kind: judgement, evidence: citation, scope: diff}}
    amended:
      - on: "2026-11-01"
        note: "worded again"
"""
PAGED = RULESET.rstrip("\n") + "\n" + PAGE_RULES

NEW_WORDS = """\
    statement: >
      It gets one row and its own screen, never a card per item. One
      exception: a line may show its tasks one by one.
"""
AMENDMENTS = f"""\
# the page's new words
decision: {DECISION}
rules:
  - id: {COUNTED}
{NEW_WORDS}\
    applies_to: [app/lines.py, "app/web/**"]
  - id: {NAMED}
    statement: |
      Name the ones that differ.

      One exception: a line.
  - id: {SRP}
    applies_to: ["**/*.ts"]
    links: [DEC_ADR_045_D4]
"""
WIDER = f"rules:\n  - id: {COUNTED}\n    applies_to: [app/lines.py]\n"


def rules_of(text: str) -> dict[str, dict]:
    return {rule["id"]: rule for rule in yaml.safe_load(text)["rules"]}


def amend(amendments: str = AMENDMENTS, text: str = PAGED, ruled=RULED, **kwargs):
    return guidelines.amend_rules(text, amendments, ruled, **kwargs)


# -- the text edit (core/guidelines) ------------------------------------------------------


class TestAmendRules:
    def test_the_new_words_stand_where_the_old_ones_did(self):
        edit = amend()
        now = parse(edit.text)
        counted = now.any_rule(COUNTED)
        assert counted.statement.strip() == (
            "It gets one row and its own screen, never a card per item. One exception: "
            "a line may show its tasks one by one.")
        assert NEW_WORDS in edit.text
        assert counted.applies_to == ("app/page.py", "app/lines.py", "app/web/**")
        assert now.any_rule(NAMED).statement == (
            "Name the ones that differ.\n\nOne exception: a line.")

    def test_a_reworded_rule_gets_its_ruling_and_one_more_amendment(self):
        now = parse(amend().text)
        counted, named = now.any_rule(COUNTED), now.any_rule(NAMED)
        assert counted.ruled == named.ruled == guidelines.Ruling(**RULED)
        written = guidelines.Amendment(on="2026-12-10", note=WHY, adr=DECISION)
        assert counted.amended == (written,)
        assert named.amended == (
            guidelines.Amendment(on="2026-11-01", note="worded again"), written)

    def test_a_rule_that_only_gains_paths_gets_neither(self):
        now, before = parse(amend().text), parse(PAGED)
        srp = now.any_rule(SRP)
        assert srp.applies_to == ("**/*.py", "**/*.ts") and srp.links == (DECISION,)
        assert srp.ruled is None and srp.amended == ()
        widened = parse(amend(WIDER).text).any_rule(COUNTED)
        assert widened.ruled == before.any_rule(COUNTED).ruled == guidelines.Ruling(**OLD)
        assert widened.amended == ()

    def test_every_other_byte_is_kept(self):
        text = amend().text
        assert text.startswith(PAGED.split("rules:\n")[0])
        assert "  # The page's own rules.\n" in text
        gone = [line for line in PAGED.splitlines() if line not in text.splitlines()]
        assert gone == [
            "      It gets one row and its own screen, never a card", "      per item.",
            '      date: "2026-11-30"',
            '      reason: "as first written"', '      signed: "sr-bbbbbbbbbbbb"',
            "      Fix: fold the rest.",
        ]

    def test_the_request_shows_the_old_words_beside_the_new(self):
        entry = amend().entry
        assert "# The words until now:\n    #   It gets one row and its own screen, never" in entry
        assert entry.index("never a card per item.\n") < entry.index("One\n      exception")
        read = {item["id"]: item for item in yaml.safe_load(entry)["rules"]}
        assert list(read) == [COUNTED, NAMED, SRP]
        assert read[COUNTED]["ruled"] == read[NAMED]["ruled"] == RULED
        assert read[COUNTED]["applies_to"] == ["app/lines.py", "app/web/**"]
        assert set(read[SRP]) == {"id", "applies_to", "links"}

    def test_a_signed_plan_is_found_to_hold_the_ruling(self):
        plan = {"payload": {"entry": amend().entry}}
        assert guidelines.plan_holds_ruling(plan, guidelines.Ruling(**RULED))

    def test_a_signed_ruling_is_written_with_its_record(self):
        text = amend(ruled={**RULED, "signed": "sr-abcdefabcdef"}).text
        assert rules_of(text)[COUNTED]["ruled"]["signed"] == "sr-abcdefabcdef"

    def test_a_long_list_two_rules_gain_is_written_out_once(self):
        many = [f"app/screens/number_{n}/**" for n in range(8)]
        amendments = yaml.safe_dump({"rules": [
            {"id": COUNTED, "applies_to": many}, {"id": NAMED, "applies_to": many}]})
        entry = amend(amendments).entry
        assert entry.count(many[3]) == 1
        assert f"the same 8 paths as {COUNTED}" in entry
        first, second = yaml.safe_load(entry)["rules"]
        assert first["applies_to"] == second["applies_to"] == many

    def test_what_a_rule_holds_already_is_named_and_skipped(self):
        edit = amend(
            f"decision: D\nrules:\n  - id: {COUNTED}\n"
            f"    applies_to: [app/page.py, app/lines.py]\n"
            f"    statement: It gets one row and its own screen, never a card per item.\n"
            f"  - id: {NAMED}\n    applies_to: [app/page.py]\n")
        assert rules_of(edit.text)[COUNTED]["applies_to"] == ["app/page.py", "app/lines.py"]
        assert rules_of(edit.text)[COUNTED]["ruled"] == OLD
        assert "# It has these already: app/page.py\n" in edit.entry
        assert "# It has these words already.\n" in edit.entry
        assert yaml.safe_load(edit.entry)["rules"][1] == {"id": NAMED}

    def test_a_statement_that_is_its_items_first_key_is_read(self):
        amendments = (
            f"decision: {DECISION}\nrules:\n- statement: New words.\n  id: {NAMED}\n")
        assert rules_of(amend(amendments).text)[NAMED]["statement"] == "New words."

    @pytest.mark.parametrize("amendments, why", [
        ("- a\n", "mapping"),
        ("decision: D\n", "names no rule"),
        ("rules: []\n", "names no rule"),
        ("version: 3\nrules:\n  - id: page.counted\n    links: [a]\n", "version"),
        ("rules:\n  - applies_to: [a]\n", "no id"),
        (WIDER + f"  - id: {COUNTED}\n    links: [a]\n", "twice"),
        ("rules:\n  - id: page.none\n    applies_to: [a]\n", "no rule page.none"),
        (f"rules:\n  - id: {LAYER_RULE}\n    applies_to: [a]\n", "change the map"),
        (f"rules:\n  - id: {COUNTED}\n    severity: warn\n", "severity"),
        (f"rules:\n  - id: {COUNTED}\n", "says nothing to change"),
        (f"rules:\n  - id: {COUNTED}\n    applies_to: a.py\n", "applies_to must be a list"),
        (f"rules:\n  - id: {COUNTED}\n    links: ['']\n", "links must be a list"),
        (f"decision: D\nrules:\n  - id: {COUNTED}\n    statement: ' '\n", "statement"),
        (f"rules:\n  - id: {COUNTED}\n    statement: New.\n", "decision"),
        (f"decision: [a]\nrules:\n  - id: {COUNTED}\n    statement: New.\n", "decision"),
        (f"rules:\n  - id: {COUNTED}\n    applies_to: [app/page.py]\n", "changes nothing"),
        (f"decision: D\nrules:\n  - {{id: {COUNTED}, statement: New.}}\n", "line of its own"),
    ])
    def test_it_refuses(self, amendments, why):
        with pytest.raises(guidelines.RulesetError, match=why):
            amend(amendments, derived=[LAYER_RULE])

    @pytest.mark.parametrize("old, new", [
        ("    amended:\n      - on: \"2026-11-01\"\n        note: \"worded again\"\n",
         "    amended: [{on: \"2026-11-01\", note: a}]\n"),
        ("    statement: |\n      Name the ones that differ.\n\n      Fix: fold the rest.\n",
         "    \"statement\": Name them.\n"),
    ])
    def test_a_rule_it_cannot_edit_in_place_comes_back_to_add_by_hand(self, old, new):
        assert old in PAGED
        with pytest.raises(guidelines.EditUnwritable) as caught:
            amend(text=PAGED.replace(old, new))
        assert "One exception: a line." in caught.value.entry

    def test_a_path_it_cannot_add_in_place_comes_back_with_the_whole_request(self):
        shared = PAGED.replace(
            "    applies_to: [\"**/*.py\"]\n", "    applies_to: &all [\"**/*.py\"]\n", 1
        ).replace("    applies_to: [\"**/*.py\"]\n", "    applies_to: *all\n", 1)
        assert "*all" in shared
        with pytest.raises(guidelines.EditUnwritable) as caught:
            amend(text=shared)
        assert COUNTED in caught.value.entry and SRP in caught.value.entry


OWN = f"""\
own_words: true
rules:
  - id: {COUNTED}
{NEW_WORDS}\
    places: [app/web/**, app/page.py]
"""


def placed(places: str, rule: str = COUNTED, head: str = "own_words: true") -> str:
    return f"{head}\nrules:\n  - id: {rule}\n    places: {places}\n"


class TestTheWholeListOfPlaces:
    """``places`` is where a rule holds from now on, and nowhere else (DEC_ADR_045_I19B)."""

    BLOCK = PAGED.replace(
        "    applies_to:\n      - app/page.py\n",
        "    applies_to:\n      # what it draws\n      - app/page.py\n      - 'app/old/**'  # going\n"
        "      - \"app/web/**\"\n", 1)

    def test_what_is_not_in_it_goes_and_what_stays_keeps_its_line(self):
        edit = amend(placed("[app/new.py, 'app/web/**', app/page.py]"), self.BLOCK)
        assert rules_of(edit.text)[COUNTED]["applies_to"] == [
            "app/page.py", "app/web/**", "app/new.py"]
        assert "      # what it draws\n      - app/page.py\n      - \"app/web/**\"\n" in edit.text
        gone = set(self.BLOCK.splitlines()) - set(edit.text.splitlines())
        assert "      - 'app/old/**'  # going" in gone and "      - app/page.py" not in gone

    @pytest.mark.parametrize("was, places, now", [
        ("[a.py, b.py, c.py]", "[b.py]", "[b.py]"),
        ("[a.py, b.py, c.py]", "[a.py]", "[a.py]"),
        ("[a.py, b.py]", "[c.py]", "[c.py]"),
        ('["a.py", "b.py"]', "[b.py, c.py]", '["b.py", "c.py"]'),
    ])
    def test_a_list_on_one_line_stays_on_one(self, was, places, now):
        text = PAGED.replace("    applies_to:\n      - app/page.py\n", f"    applies_to: {was}\n", 1)
        assert f"    applies_to: {now}\n" in amend(placed(places), text).text

    def test_every_place_may_go_for_others(self):
        edit = amend(placed("[docs/**]"))
        assert rules_of(edit.text)[COUNTED]["applies_to"] == ["docs/**"]

    def test_it_is_ruled_on_and_written_down(self):
        now = parse(amend(placed("[docs/**]")).text).any_rule(COUNTED)
        assert now.ruled == guidelines.Ruling(**RULED)
        assert now.amended == (guidelines.Amendment(on="2026-12-10", note=WHY),)

    def test_the_request_says_what_goes_and_what_comes(self):
        entry = amend(placed("[docs/**, app/web/**]")).entry
        assert '# It does not hold there any more:\n    #   "app/page.py"\n' in entry
        assert '# It holds there from now on:\n    #   "docs/**"\n    #   "app/web/**"\n' in entry
        assert yaml.safe_load(entry)["rules"][0]["places"] == ["docs/**", "app/web/**"]
        one = amend(placed("[app/page.py, docs/**]")).entry
        assert "any more" not in one

    def test_the_users_own_words_name_no_decision(self):
        edit = amend(OWN)
        now = parse(edit.text).any_rule(COUNTED)
        assert now.applies_to == ("app/page.py", "app/web/**") and "one by one" in now.statement
        assert now.amended == (guidelines.Amendment(on="2026-12-10", note=WHY),)
        assert now.ruled == guidelines.Ruling(**RULED) and "adr:" not in edit.entry

    def test_a_decision_is_named_with_places_too(self):
        now = parse(amend(placed("[docs/**]", head=f"decision: {DECISION}")).text)
        assert now.any_rule(COUNTED).amended[-1].adr == DECISION

    @pytest.mark.parametrize("amendments, why", [
        (placed("[docs/**]", head=""), "gets new places.*own_words: true"),
        (placed("[docs/**]", head="own_words: false"), "own_words is true"),
        (placed("[docs/**]", head="own_words: true\ndecision: D"), "one or the other"),
        (placed("[app/page.py]"), "has already"),
        (placed("[]"), "one or more"),
        (placed("docs/**"), "whole list"),
        (placed("[' ']"), "whole list"),
        (placed("[docs/**]\n    applies_to: [a.py]"), "names places and applies_to"),
    ])
    def test_it_refuses(self, amendments, why):
        with pytest.raises(guidelines.RulesetError, match=why):
            amend(amendments)

    def test_a_list_two_rules_share_comes_back_to_change_by_hand(self):
        shared = PAGED.replace(
            "    applies_to: [\"**/*.py\"]\n", "    applies_to: &all [\"**/*.py\"]\n", 1
        ).replace("    applies_to: [\"**/*.py\"]\n", "    applies_to: *all\n", 1)
        for rule in (SRP, OCP):
            with pytest.raises(guidelines.EditUnwritable) as caught:
                amend(placed("[docs/**]", rule=rule), shared)
            assert rule in caught.value.entry


class TestWhatIsAskedAgain:
    """A verdict answers a rule's words over the files it looks at, so a rule
    reworded or widened is another obligation (DEC_ADR_037_D16)."""

    def refused(self, amendments: str) -> tuple[str, ...]:
        before, now = parse(PAGED), parse(amend(amendments).text)
        return verdicts.refused_on_pin(
            now.rules, pin=before.digest, tree_digest=now.digest,
            pinned_rules={rule.id: rule for rule in before.rules})

    def test_a_reworded_and_a_widened_rule_are_and_no_other_is(self):
        assert set(self.refused(AMENDMENTS)) == {COUNTED, NAMED, SRP}
        assert self.refused(WIDER) == (COUNTED,)

    def test_new_links_alone_ask_nothing_again(self):
        assert self.refused(f"rules:\n  - id: {OCP}\n    links: [{DECISION}]\n") == ()


# -- the planner (domains/guidelines) ----------------------------------------------------


@pytest.fixture
def paged(repo, monkeypatch):
    (repo / RULESET_REL).write_text(PAGED)
    monkeypatch.chdir(repo)
    return repo


def _file(root, text: str = AMENDMENTS):
    path = root / "new-words.yaml"
    path.write_text(text)
    return str(path)


class TestPlanAmend:
    def plan(self, root, amendments: str = AMENDMENTS, **over):
        given = {"by": "owner", "reason": WHY, "today": DAY, **over}
        return GuidelinesDomain(context(root)).plan_amend(amendments, **given)

    def test_it_says_in_one_line_what_the_request_is(self, paged):
        edit = self.plan(paged)
        assert edit.what == (
            f"amend: new words for 2 rules ({COUNTED}, {NAMED}), more places for 2 rules")
        assert edit.asks and edit.relpath == RULESET_REL and edit.before == PAGED

    def test_paths_alone_ask_for_nothing(self, paged):
        edit = self.plan(paged, WIDER, by="", reason="")
        assert edit.what == "amend: more places for 1 rule" and not edit.asks
        assert parse(edit.after).any_rule(COUNTED).ruled == guidelines.Ruling(**OLD)

    def test_new_words_need_a_name_and_a_reason(self, paged):
        for over in ({"by": " "}, {"reason": " "}):
            with pytest.raises(EditRefused, match="--by and --reason"):
                self.plan(paged, **over)

    def test_a_rule_derived_from_the_map_is_refused_naming_the_map(self, paged):
        with pytest.raises(EditRefused, match="change the map"):
            self.plan(paged, f"rules:\n  - id: {LAYER_RULE}\n    applies_to: [a]\n")

    def test_a_whole_list_always_asks_and_says_what_goes(self, paged):
        edit = self.plan(paged, placed("[docs/**]"))
        assert edit.asks and edit.what == f"amend: other places for 1 rule ({COUNTED})"
        assert edit.shows == "what changes; the places of a rule are its whole list"
        assert edit.about == {
            "new_words": [], "more_places": [], "own_words": True, "other_places": [{
                "rule": COUNTED, "title": "Counted", "gone": ["app/page.py"], "come": ["docs/**"]}]}
        with pytest.raises(EditRefused, match="--by and --reason"):
            self.plan(paged, placed("[docs/**]"), reason=" ")

    def test_the_older_form_keeps_no_ruling_so_it_takes_none(self, paged):
        old = (
            "version: 1\nsections: [{id: solid, title: S}]\nrules:\n  - id: a.b\n"
            "    section: solid\n    title: T\n    statement: Old.\n    severity: warn\n"
            "    phases: [review]\n    applies_to: [a.py]\n"
            "    check: {kind: judgement, evidence: citation, scope: diff}\n")
        (paged / RULESET_REL).write_text(old)
        with pytest.raises(EditRefused, match="needs version 2"):
            self.plan(paged, placed("[b.py]", rule="a.b"))
        assert not self.plan(paged, "rules:\n  - id: a.b\n    applies_to: [b.py]\n").asks

    def test_a_result_that_does_not_validate_is_refused(self, paged, monkeypatch):
        entry = amend().entry
        monkeypatch.setattr(guidelines, "amend_rules", lambda *_, **__: (
            guidelines.RulesetEdit("version: 2\n", entry)))
        with pytest.raises(EditRefused, match="does not validate"):
            self.plan(paged)

    def test_an_edit_it_cannot_make_in_place_is_planned_to_add_by_hand(self, paged):
        inline = PAGED.replace(
            "    amended:\n      - on: \"2026-11-01\"\n        note: \"worded again\"\n",
            "    amended: [{on: \"2026-11-01\", note: a}]\n")
        (paged / RULESET_REL).write_text(inline)
        edit = self.plan(paged)
        assert edit.after is None and edit.asks and "inline" in edit.why


# -- the command (cli/main) ---------------------------------------------------------------


class TestAmendCommand:
    LINE = ("guidelines", "amend")

    def test_at_a_terminal_it_asks_and_writes(self, paged, capsys, terminal):
        asked = terminal("y")
        code, text = run(capsys, *self.LINE, _file(paged), "--by", "owner", "--reason", WHY)
        assert code == 0, text
        assert "Change these rules as shown?" in asked[0]
        assert "The words until now" in text
        now = parse((paged / RULESET_REL).read_text())
        assert now.any_rule(COUNTED).ruled == guidelines.Ruling("owner", TODAY, WHY)

    def test_declined_it_writes_nothing(self, paged, capsys, terminal):
        terminal("n")
        code, _ = run(capsys, *self.LINE, _file(paged), "--by", "owner", "--reason", WHY)
        assert code == 1 and (paged / RULESET_REL).read_text() == PAGED

    def test_unsigned_it_writes_nothing(self, paged, capsys, no_terminal, monkeypatch,
                                        _no_real_notifier):
        auth = Authenticator()
        _config([_signer(auth)], wait_minutes=1)
        Phone(auth, monkeypatch, sign=False)
        code, text = run(capsys, *self.LINE, _file(paged), "--to", "owner", "--reason", WHY)
        assert code == 1 and "not signed" in text
        assert (paged / RULESET_REL).read_text() == PAGED and _log(paged) == []

    def test_signed_every_rule_reads_as_proposed_and_the_landing_says_who(
        self, paged, capsys, no_terminal, monkeypatch, _no_real_notifier
    ):
        # The rule's old signature is no signed record here, so it is not held.
        text = PAGED.replace('      signed: "sr-bbbbbbbbbbbb"\n', "")
        (paged / RULESET_REL).write_text(text)
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        path = _file(paged)
        code, out = run(capsys, *self.LINE, path, "--to", "owner", "--reason", WHY, "--json")
        assert code == 0, out
        (record,) = _log(paged)
        assert record["plan"]["command"] == "guidelines amend" and record["who"] == "owner"
        assert path not in json.dumps(record["plan"])
        now = parse((paged / RULESET_REL).read_text())
        for rule_id in (COUNTED, NAMED):
            assert now.any_rule(rule_id).ruled == guidelines.Ruling(
                "owner", TODAY, WHY, signed=record["id"])
        assert now.any_rule(SRP).applies_to == ("**/*.py", "**/*.ts")
        assert now.any_rule(SRP).ruled is None
        verdict = gate(context(paged), "guidelines.user_rules_ruled").verdict
        assert verdict.ok and not verdict.skipped, verdict.message
        page = guidelines.render_checklist(now, "sphinx", source=RULESET_REL)
        assert "a line may show its tasks one by one" in page and DECISION in page

    def test_a_ruleset_changed_before_the_signature_is_not_written_over(
        self, paged, capsys, no_terminal, monkeypatch, _no_real_notifier
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        phone = Phone(auth, monkeypatch)
        changed = PAGED + "# another hand\n"
        sign = phone.sign_open

        def meanwhile():
            (paged / RULESET_REL).write_text(changed)
            sign()

        phone.sign_open = meanwhile
        code, text = run(capsys, *self.LINE, _file(paged), "--to", "owner", "--reason", WHY)
        assert code == 2 and "changed since the plan was signed" in text
        assert (paged / RULESET_REL).read_text() == changed

    @pytest.mark.parametrize("extra", [(), ("--json",)])
    def test_paths_alone_are_written_at_once(self, paged, capsys, no_terminal, extra):
        code, text = run(capsys, *self.LINE, _file(paged, WIDER), "--reason", "r", *extra)
        assert code == 0, text
        assert "no ruling was asked" in text or json.loads(text)["written"] is True
        assert rules_of((paged / RULESET_REL).read_text())[COUNTED]["applies_to"][-1] == (
            "app/lines.py")
        assert _log(paged) == []

    def test_dry_run_shows_the_request_and_files_nothing(self, paged, capsys, no_terminal):
        _config([_signer(Authenticator())])
        code, text = run(capsys, *self.LINE, _file(paged), "--to", "owner", "--reason", WHY,
                         "--dry-run")
        assert code == 0, text
        assert "what changes; places are added, and none is taken out:" in text and "nothing was written" in text
        assert 'by: "owner"' in text
        assert (paged / RULESET_REL).read_text() == PAGED
        assert signing_home().open_requests(2_000_000_000) == []

    def test_a_refused_file_exits_2(self, paged, capsys, terminal):
        terminal("y")
        for name in ("missing.yaml", _file(paged, "rules: []\n")):
            code, _ = run(capsys, *self.LINE, name, "--by", "owner", "--reason", WHY)
            assert code == 2 and (paged / RULESET_REL).read_text() == PAGED

"""ADR-040 increment 4, D9 (ruling 6): Overturn… on a recorded verdict.

The engine's half. The user's fail (``core/verdicts``): which verdict is
overturned, the record it becomes, the ``overturned`` standing that fails at
any severity, and the follow-up's words. The landing it holds
(``core/rules.blocking_verdict``). The route by the session's state
(``domains/overturn``): before the merge the user's fail is recorded into the
running pipeline; after the landing a follow-up item is filed and queued auto
at the head through the ``FollowUp`` port. The command
(``invariant guidelines verdicts overturn``), end to end in a project. The
sentence the oversight paragraph gains (``core/guidelines``). The page's half
is in ``test_adr_040_overturn_page``.
"""

from __future__ import annotations

import importlib
import json
import subprocess
from pathlib import Path

import pytest
import yaml
from test_guidelines_verdicts_complete import (
    RULESET_OBJ,
    facts,
    record,
)
from test_guidelines_verdicts_complete import standings as judged_standings

from invariant.cli.main import main
from invariant.core import guidelines, verdicts
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import StandingsRead, blocking_verdict
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

RULE = "data.single-open"
NOTE = "two handles stay open on the retry path"


def reading(rows, **given):
    """The facts with ``rows`` read for the user's overturn, the change now "D2"."""
    placed = list(enumerate(rows))
    return facts(
        overturn=lambda rule: verdicts.overturn_in_force(placed, rule, lambda: "D2"), **given)


def standings(rows, given=None):
    return judged_standings(rows, given or reading(rows))


def _overturn():
    """``domains/overturn``, imported where a test asks for it."""
    return importlib.import_module("invariant.domains.overturn")


# -- which verdict, and the user's fail (core/verdicts) --------------------------------------


class TestWhichVerdictIsOverturned:
    def test_the_latest_on_the_rule(self):
        first, latest = record(RULE, note="first"), record(RULE, note="second")
        found, why = verdicts.overturnable([first, record("data.tested"), latest], RULE)
        assert why is None
        assert found is latest

    def test_an_na_is_overturned(self):
        found, why = verdicts.overturnable([record(RULE, "na", na_condition="read-only")], RULE)
        assert why is None and found["status"] == "na"

    def test_no_verdict_on_the_rule(self):
        found, why = verdicts.overturnable([record("data.tested")], RULE)
        assert found is None
        assert why == f"no verdict on {RULE} is recorded in this session"

    def test_a_fail_is_not_overturned_it_only_tightens(self):
        found, why = verdicts.overturnable([record(RULE), record(RULE, "fail")], RULE)
        assert found is None
        assert why == (f"the latest verdict on {RULE} is a fail already; an overturn "
                       f"only tightens")

    def test_the_users_overturn_is_not_overturned_again(self):
        overturned = verdicts.overturn_record(record(RULE), NOTE, "green")
        found, why = verdicts.overturnable([record(RULE), overturned], RULE)
        assert found is None
        assert why == f"the user overturned {RULE} already; the session reworks it"


class TestTheUsersFail:
    def test_it_copies_the_evidence_and_says_what_it_overturned(self):
        latest = record(RULE, tests=["t::x"], agent="guideline-judge", token="ab", model="m")
        made = verdicts.overturn_record(latest, NOTE, "refactor")
        assert made == {
            "rule": RULE, "status": "fail", "citations": latest["citations"],
            "tests": ["t::x"], "na_condition": None, "note": NOTE,
            "ruleset": latest["ruleset"], "state": "refactor", "surface": "cli",
            "overturned": "pass",
        }
        assert made["citations"] is not latest["citations"]

    def test_a_submission_may_not_carry_overturned(self):
        sub, problems = verdicts.parse_entry(
            {"rule": RULE, "status": "fail", "overturned": "pass"})
        assert sub is None
        assert any("overturned" in p.message for p in problems)

    def test_a_record_read_back_drops_it(self):
        made = verdicts.overturn_record(record(RULE), NOTE, "green")
        sub, problems = verdicts.resubmitted(made)
        assert problems == () and sub.status == "fail"


class TestTheNote:
    @pytest.mark.parametrize(("note", "why"), [
        ("", "the note is empty; write why, so the session can act on it"),
        ("   ", "the note is empty; write why, so the session can act on it"),
        ("one\ntwo", "the note is more than one line; write it on one"),
        ("x" * 281, "the note is 281 characters; at most 280"),
    ])
    def test_it_is_one_line_of_1_to_280(self, note, why):
        assert verdicts.overturn_note(note, lambda text: ()) == (None, why)

    def test_its_ends_are_trimmed(self):
        assert verdicts.overturn_note(f"  {'x' * 280}  ", lambda text: ()) == ("x" * 280, None)

    def test_a_privacy_finding_refuses_it(self):
        found = verdicts.overturn_note("call 555", lambda text: ["phone (5**)"])
        assert found == (None, "the note carries phone (5**); write it without")


class TestTheOverturnedStanding:
    def test_it_fails_as_the_users_word(self):
        rows = [record(RULE), verdicts.overturn_record(record(RULE), NOTE, "green")]
        s = standings(rows)[RULE]
        assert s.standing == verdicts.OVERTURNED
        assert s.status == "fail" and s.reason == NOTE
        assert s.failing and s.blocks and not s.warns
        assert s.describe() == f"{RULE}: overturned by the user ({NOTE})"
        assert s.record()["standing"] == "overturned"

    def test_it_fails_at_warn_severity_too(self):
        rows = [verdicts.overturn_record(record("style.explained"), NOTE, "green")]
        s = standings(rows)["style.explained"]
        assert s.severity == "warn" and s.failing

    def test_it_carries_its_behaviour_as_data(self):
        """The gates read the flag and the fix, never the standing's kind."""
        rows = [verdicts.overturn_record(record(RULE), NOTE, "green", change="D1")]
        s = standings(rows)[RULE]
        assert s.holds_any_severity
        assert s.fix == (
            f"rework what the user's overturn names ({NOTE}), routed by {RULE}'s fix "
            f"kind, then judge the changed work again: invariant guidelines verdict {RULE} "
            f"--status pass --note '<why>' --cite <path> <first> <last> (refused while the change is still what was overturned; a fail does "
            f"not clear the overturn)")

    def test_any_other_standing_carries_neither(self):
        rows = [record(RULE)]
        s = standings(rows)[RULE]
        assert not s.holds_any_severity and s.fix == ""

    def test_no_engine_na_sets_it_aside(self):
        from invariant.core.findings import NaAnswer

        rows = [verdicts.overturn_record(record(RULE), NOTE, "green")]
        holds = reading(
            rows, na=lambda rule, condition, files: NaAnswer(rule.id, condition.id, True, "x"))
        assert standings(rows, holds)[RULE].standing == verdicts.OVERTURNED

    def test_only_a_later_pass_over_a_changed_change_answers_it(self):
        """ADR-040 ruling 13; ``test_bug_203_what_clears_an_overturn`` holds the rest."""
        fail = verdicts.overturn_record(record(RULE), NOTE, "green", change="D1")
        for later, stands in ((record(RULE, change="D2"), verdicts.CURRENT),
                              (record(RULE, change="D1"), verdicts.OVERTURNED),
                              (record(RULE, "fail", change="D2"), verdicts.OVERTURNED)):
            assert standings([record(RULE), fail, later])[RULE].standing == stands

    def test_no_held_grant_passes_it_as_it_passes_another_failure(self):
        """BUG_203; ``test_bug_203_override_of_an_overturn`` holds the rest."""
        rows = [verdicts.overturn_record(record(RULE), NOTE, "green")]
        found = verdicts.standings(RULESET_OBJ, rows, reading(rows), {RULE: "go on"})
        s = {x.rule: x for x in found}[RULE]
        assert s.blocks and not s.overridden


class TestItHoldsTheLanding:
    def _read(self, *found):
        return StandingsRead(status="standings", standings=found, ruleset="d")

    def _overturned(self, rule):
        rows = [verdicts.overturn_record(record(rule), NOTE, "green", change="D1")]
        return standings(rows)[rule]

    def test_blocking_verdicts_fails_on_an_overturned_warn_rule(self):
        s = self._overturned("style.explained")
        assert s.severity == "warn"
        verdict = blocking_verdict(self._read(s))
        assert not verdict.ok
        assert "style.explained: overturned by the user" in verdict.message
        assert verdict.fixes[0] == s.fix

    def test_its_message_names_no_severity(self):
        verdict = blocking_verdict(self._read(self._overturned("style.explained")))
        assert verdict.message.startswith(
            "1 judgement guideline(s) hold the landing, lacking a verdict that holds or "
            "failing: style.explained: overturned by the user")
        assert "at blocker" not in verdict.message

    def test_blocking_verdicts_fails_on_an_overturned_blocker_rule(self):
        s = self._overturned(RULE)
        verdict = blocking_verdict(self._read(s))
        assert not verdict.ok and verdict.fixes[0] == s.fix

    def test_any_standing_that_holds_at_any_severity_is_counted(self):
        """The gate reads the flag, whatever the standing's kind."""
        s = verdicts.Standing("style.explained", "warn", verdicts.MISSING,
                              holds_any_severity=True, fix="do the thing")
        verdict = blocking_verdict(self._read(s))
        assert not verdict.ok and verdict.fixes[0] == "do the thing"

    def test_verdicts_complete_names_the_same_rework(self):
        from invariant.core.rules import standings_verdict

        s = self._overturned(RULE)
        verdict = standings_verdict(self._read(s))
        assert not verdict.ok
        assert verdict.fixes[0] == s.fix
        assert s.fix.startswith(f"rework what the user's overturn names ({NOTE})")

    def test_a_current_fail_at_warn_still_does_not(self):
        s = verdicts.Standing("style.explained", "warn", verdicts.CURRENT, "fail")
        assert blocking_verdict(self._read(s)).ok


class TestTheFollowUpWords:
    def test_the_title_names_the_commit(self):
        assert (verdicts.followup_title(RULE, "0123456789abcdef", "s1")
                == f"Overturned verdict: {RULE} on 0123456789ab")

    def test_without_a_commit_it_names_the_session(self):
        assert (verdicts.followup_title(RULE, None, "s1")
                == f"Overturned verdict: {RULE} on session s1")

    def test_the_body_holds_the_note_and_the_citations(self):
        latest = record(RULE, tests=["t::x"], agent="guideline-judge", model="m")
        body = verdicts.followup_body(RULE, NOTE, latest, "s1", "ship-it")
        assert NOTE in body
        assert "app/m.py 2-2" in body and "test t::x" in body
        assert "ship-it (s1)" in body and "guideline-judge" not in body

    def test_the_brief_is_one_line_naming_the_item_and_the_route(self):
        brief = verdicts.followup_brief(RULE, "Overturned verdict: x on y", "IDEA_7", NOTE)
        assert "\n" not in brief
        assert "invariant item show IDEA_7" in brief and NOTE in brief
        assert "fix kind" in brief

    def test_the_evidence_lines(self):
        assert verdicts.evidence_lines(record(RULE, tests=["t::x"])) == [
            "app/m.py 2-2", "test t::x"]
        assert verdicts.evidence_lines(record(RULE, "na", na_condition="read-only")) == [
            "n/a read-only"]


# -- the route by the session's state (domains/overturn) -----------------------------------


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout.strip()


def _project(root: Path) -> Manifest:
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
    (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(
        {"version": 1, "project": {"name": "demo"}}), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    return Manifest.locate(root)


class FakeFollowUp:
    def __init__(self, open_titles=None):
        self.open = dict(open_titles or {})
        self.filed_items: list[tuple[str, str]] = []
        self.queued: list[tuple[str, str]] = []

    def filed(self, title):
        return self.open.get(title)

    def file(self, title, body):
        self.filed_items.append((title, body))
        return "IDEA_9"

    def queue(self, item, brief):
        self.queued.append((item, brief))
        return "Q12"


def _with_verdicts(m: Manifest, rows, *, state=None, landed=None):
    sessions = SessionDomain(m)
    session = sessions.start("work")
    pipelines = PipelineDomain(m)
    pipelines.start(session.id, task="t")
    current = pipelines.current(session.id)

    def put(pipeline):
        pipeline.evidence["verdicts"] = [dict(r, state=current.state) for r in rows]
        if landed is not None:
            pipeline.evidence["landed"] = landed
        if state is not None:
            pipeline.state = state
        return True

    pipelines._change(session.id, put)
    return sessions, pipelines, session


def _land(sessions, session, *, final="torn_down"):
    session = sessions.get(session.id)
    session.history += [{"from": "working", "to": "reviewed"},
                        {"from": "reviewed", "to": "merged"}]
    session.state = "merged"
    if final == "torn_down":
        session.history.append({"from": "merged", "to": "torn_down"})
        session.state = final
    sessions._save(session)
    return session


def _domain(sessions, pipelines, follow_up=None, scan=lambda text: ()):
    mod = _overturn()
    return mod.OverturnDomain(sessions, pipelines, follow_up or FakeFollowUp(), scan=scan)


class TestBeforeTheMerge:
    def test_the_users_fail_is_recorded_into_the_running_pipeline(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)])
        follow = FakeFollowUp()
        done = _domain(sessions, pipelines, follow).overturn(session.id, RULE, f" {NOTE} ")
        assert done.route == "recorded" and done.overturned == "pass"
        assert done.state == "designing"
        rows = pipelines.current(session.id).evidence["verdicts"]
        assert len(rows) == 2
        assert rows[-1]["overturned"] == "pass" and rows[-1]["note"] == NOTE
        assert rows[-1]["status"] == "fail" and rows[-1]["state"] == "designing"
        assert done.record == rows[-1]
        assert follow.filed_items == [] and follow.queued == []
        assert done.to_dict()["route"] == "recorded" and done.to_dict()["item"] is None

    def test_a_committed_pipeline_waits_for_its_merge(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)], state="committed")
        with pytest.raises(_overturn().OverturnRefused, match="once it has landed"):
            _domain(sessions, pipelines).overturn(session.id, RULE, NOTE)

    def test_no_running_pipeline(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions = SessionDomain(m)
        session = sessions.start("idle")
        with pytest.raises(_overturn().OverturnRefused, match="no pipeline is running"):
            _domain(sessions, PipelineDomain(m)).overturn(session.id, RULE, NOTE)

    def test_a_session_that_ended_without_a_merge_never_landed(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)])
        session = sessions.get(session.id)
        session.state = "abandoned"
        sessions._save(session)
        with pytest.raises(_overturn().OverturnRefused, match="it never landed"):
            _domain(sessions, pipelines).overturn(session.id, RULE, NOTE)

    def test_no_such_session(self, tmp_path):
        m = _project(tmp_path / "p")
        with pytest.raises(_overturn().OverturnRefused, match="no session 'nope'"):
            _domain(SessionDomain(m), PipelineDomain(m)).overturn("nope", RULE, NOTE)

    @pytest.mark.parametrize(("rows", "why"), [
        ([], "no verdict on"),
        ([record(RULE, "fail")], "a fail already"),
    ])
    def test_nothing_to_overturn(self, tmp_path, rows, why):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, rows)
        with pytest.raises(_overturn().OverturnRefused, match=why):
            _domain(sessions, pipelines).overturn(session.id, RULE, NOTE)

    def test_a_bad_note_writes_nothing(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)])
        domain = _domain(sessions, pipelines, scan=lambda text: ["email (a***)"])
        with pytest.raises(_overturn().OverturnRefused, match="the note carries email"):
            domain.overturn(session.id, RULE, NOTE)
        assert len(pipelines.current(session.id).evidence["verdicts"]) == 1


class TestAfterTheLanding:
    def test_a_follow_up_is_filed_and_queued_at_the_head(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(
            m, [record(RULE)], landed={"commit": "0123456789abcdef0", "at": 1.0})
        _land(sessions, session)
        follow = FakeFollowUp()
        done = _domain(sessions, pipelines, follow).overturn(session.id, RULE, NOTE)
        title = f"Overturned verdict: {RULE} on 0123456789ab"
        assert done.route == "filed" and done.title == title
        assert (done.item, done.entry) == ("IDEA_9", "Q12")
        assert follow.filed_items[0][0] == title and NOTE in follow.filed_items[0][1]
        assert follow.queued[0][0] == "IDEA_9" and NOTE in follow.queued[0][1]
        assert len(pipelines.current(session.id).evidence["verdicts"]) == 1

    def test_the_completed_pipelines_verdicts_count_and_the_store_landing(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE, "fail")])

        def complete(pipeline):
            pipeline.evidence["verdicts"] = [record(RULE, "fail")]
            return True

        pipelines._change(session.id, complete)
        raw = pipelines.store.read(pipelines.relpath(session.id))
        raw["completed"] = [{"evidence": {"verdicts": [record(RULE, "na")]}}]
        raw["current"]["evidence"]["verdicts"] = []
        pipelines.store.write(pipelines.relpath(session.id), raw)
        landed = _land(sessions, session)
        landed.landing = {"repo": "fedcba9876543210"}
        sessions._save(landed)
        follow = FakeFollowUp()
        done = _domain(sessions, pipelines, follow).overturn(session.id, RULE, NOTE)
        assert done.overturned == "na"
        assert done.title == f"Overturned verdict: {RULE} on fedcba987654"

    def test_a_landing_with_no_commit_names_the_session(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)])
        _land(sessions, session, final="merged")
        done = _domain(sessions, pipelines).overturn(session.id, RULE, NOTE)
        assert done.title == f"Overturned verdict: {RULE} on session {session.id}"

    def test_overturned_already(self, tmp_path):
        m = _project(tmp_path / "p")
        sessions, pipelines, session = _with_verdicts(m, [record(RULE)])
        _land(sessions, session)
        title = f"Overturned verdict: {RULE} on session {session.id}"
        follow = FakeFollowUp({title: "IDEA_3"})
        with pytest.raises(_overturn().OverturnRefused, match="overturned already: IDEA_3"):
            _domain(sessions, pipelines, follow).overturn(session.id, RULE, NOTE)
        assert follow.filed_items == [] and follow.queued == []


# -- the command ------------------------------------------------------------------------------


class TestTheCommand:
    def _session(self, m, rows, *, landed=False):
        sessions, _pipelines, session = _with_verdicts(m, rows)
        if landed:
            _land(sessions, session)
        return session

    def test_before_the_merge_it_records_the_users_fail(self, tmp_path, monkeypatch, capsys):
        m = _project(tmp_path / "p")
        session = self._session(m, [record(RULE)])
        monkeypatch.chdir(m.root)
        code = main(["guidelines", "verdicts", "overturn", session.id, RULE, "--note", NOTE])
        out = capsys.readouterr()
        assert code == 0, out.err
        assert out.out.splitlines()[0] == (
            f"recorded the user's fail on {RULE} in session {session.id} (state designing); "
            f"guidelines.blocking_verdicts holds its landing until the change differs from the "
            f"one overturned and the rule passes again")
        rows = PipelineDomain(m).current(session.id).evidence["verdicts"]
        assert rows[-1]["overturned"] == "pass"

    def test_after_the_landing_it_files_and_queues_at_the_head(
            self, tmp_path, monkeypatch, capsys):
        m = _project(tmp_path / "p")
        session = self._session(m, [record(RULE)], landed=True)
        monkeypatch.chdir(m.root)
        assert main(["queue", "add", "earlier work"]) == 0
        capsys.readouterr()
        code = main(["guidelines", "verdicts", "overturn", session.id, RULE, "--note", NOTE,
                     "--json"])
        out = capsys.readouterr()
        assert code == 0, out.err
        document = json.loads(out.out)
        assert document["route"] == "filed" and document["rule"] == RULE
        title = f"Overturned verdict: {RULE} on session {session.id}"
        assert document["title"] == title
        from invariant.cli.main import _items_of, _queue_of

        items = {i.id: i for i in _items_of(Manifest.locate(m.root)).list()}
        item = items[document["item"]]
        assert item.type == "idea" and item.title == title and NOTE in item.body
        queue = _queue_of(Manifest.locate(m.root)).list()
        head = queue.entries[0]
        assert head.id == document["entry"] and head.ref == document["item"]
        assert head.mode != "propose" and head.added_by == "user"
        assert NOTE in head.brief
        again = main(["guidelines", "verdicts", "overturn", session.id, RULE, "--note", NOTE])
        refused = capsys.readouterr()
        assert again == 1
        assert f"overturned already: {document['item']}" in refused.err

    def test_a_refusal_is_exit_1(self, tmp_path, monkeypatch, capsys):
        m = _project(tmp_path / "p")
        session = self._session(m, [record(RULE, "fail")])
        monkeypatch.chdir(m.root)
        code = main(["guidelines", "verdicts", "overturn", session.id, RULE, "--note", NOTE])
        assert code == 1
        assert "only tightens" in capsys.readouterr().err


# -- the sentence (core/guidelines) -----------------------------------------------------------


class TestTheSentence:
    def test_the_verdicts_line_ends_with_it_in_every_project(self):
        sentence = guidelines.OVERSIGHT_OVERTURN
        assert sentence == ("The user sees every recorded verdict on the oracle page "
                            "afterwards and may overturn any; an overturn reopens the work.")
        for judged in (True, False):
            assert guidelines.oversight(judged=judged)[1].endswith(" " + sentence)
        assert guidelines.OVERSIGHT_JUDGED in guidelines.OVERSIGHT[1]
        assert guidelines.OVERSIGHT_ON_SUBMIT.endswith(sentence)

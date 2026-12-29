"""ADR-043 increment 3 (D1, D5, D6, D7): reviews are information.

The read (``oracle/reviews``): each landing's standing verdicts, why it is
worth a look (a standing fail, the user's ruling, an overturn whose follow-up
has not landed) and whether its commit was kept. The words
(``oracle/panel``): the "Nothing here needs you" list with its Reviews and
Leftovers rows, the Reviews screen, a superseded verdict's "judged again".
The page's half is in ``test_adr_043_reviews_page``.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml
from test_oracle_panel import doc, orphan

from invariant.core.errors import StateError
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.core.queue import DONE, QUEUED, Entry, Queue, write_queue
from invariant.core.store import JsonStore
from invariant.core.verdicts import followup_brief, followup_title
from invariant.oracle import panel, projectreads, reviews

#: A Wednesday, noon UTC, a Wednesday in every local time: the week began on Monday.
NOW = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc).timestamp()
DAY = 86_400.0


def _verdict(rule, status, **more):
    return {"rule": rule, "status": status, "note": "n", "citations": [], "tests": [],
            "na_condition": None, **more}


def _session(sid, *, overrides=None, landing=None):
    return {"id": sid, "name": f"adr-043-inc-3-{sid}", "state": "torn_down",
            "history": [{"from": "reviewed", "to": "merged"}], "heartbeat": NOW - 3600,
            "landing": landing, "overrides": list(overrides or [])}


def _pipeline(verdicts=(), *, commit="c" * 40, at=NOW - 600, landings=None, overrides=None):
    evidence = {"verdicts": list(verdicts)}
    if commit is not None:
        evidence["landed"] = {"commit": commit, "at": at}
    if landings is not None:
        evidence["guidelines_landings"] = landings
    return {"current": {"state": "committed", "evidence": evidence, "finished": at,
                        "overrides": list(overrides or [])}, "completed": []}


def _write(root: Path, sid: str, session: dict, pipeline: dict) -> None:
    store = JsonStore(root)
    store.write(f"sessions/{sid}.json", session)
    store.write(f"pipelines/{sid}.json", pipeline)


def _document():
    return {"now": NOW, "projects": [{"project": {"key": "K", "name": "Heap", "root": "/k"},
                                      "rows": []}]}


def _reader(state: Path, queue: Path | None = None, days=14):
    return reviews.ReviewReader(
        clock=lambda: NOW,
        settings=lambda root: reviews.ProjectSettings(state, days, queue))


def _one(state, queue=None):
    read = _reader(state, queue).read(_document())
    assert len(read["landings"]) == 1, read
    return read, read["landings"][0]


# -- the read --------------------------------------------------------------------------------


class TestTheStandingVerdict:
    def test_a_superseded_fail_is_neither_counted_nor_named(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline([
            _verdict("a", "fail"), _verdict("b", "pass"), _verdict("a", "pass")]))
        _, landing = _one(tmp_path)
        assert landing["counts"] == {"pass": 2, "fail": 0, "na": 0, "total": 2}
        assert landing["why"] == []
        verdicts = _reader(tmp_path).verdicts(_document(), "K|s1")
        assert [v["superseded"] for v in verdicts] == [True, False, False]

    def test_a_standing_fail_names_the_landing(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline([
            _verdict("a", "pass"), _verdict("a", "fail"), _verdict("b", "na")]))
        _, landing = _one(tmp_path)
        assert landing["counts"] == {"pass": 0, "fail": 1, "na": 1, "total": 2}
        assert landing["why"] == [{"kind": "fail", "n": 1, "rules": [None]}]


class TestTheUsersRuling:
    def test_an_excepted_finding_a_spent_grant_and_a_forced_landing(self, tmp_path):
        landings = [{"forced": True, "grants": [{"guideline": "g", "outcome": "spent"}],
                     "gates": [{"rule": "guidelines.mechanical_clean",
                                "findings": [{"status": "excepted"}]}]}]
        _write(tmp_path, "s1", _session("s1"), _pipeline([_verdict("a", "pass")],
                                                          landings=landings))
        _, landing = _one(tmp_path)
        assert landing["why"] == [{
            "kind": "ruling", "rulings": ["exception", "grant", "override"], "passes": [
                {"ruling": "exception", "rules": [], "n": 1},
                {"ruling": "grant", "rules": [None], "n": 1},
                {"ruling": "override", "rules": [], "n": 1}]}]

    def test_which_rules_it_was_and_how_many_it_let_through(self, tmp_path):
        """What the app says of each (ADR-045 I26B): by the project's title for the rule, or
        the engine's for a checkpoint, and none for a rule neither knows."""
        found = {"status": "excepted", "rule": "oracle.plain-words"}
        landings = [{"grants": [{"guideline": "test.new_test_fails", "outcome": "spent"}],
                     "forced": True,
                     "gates": [{"findings": [
                         {**found, "citations": [{"path": path}]} for path in ("a", "b", "a")]}]}]
        _write(tmp_path, "s1", _session("s1", overrides=[
            {"rule": "gone.rule", "one_shot": True}, {"rule": "gone.rule", "one_shot": True},
            {"from": "a", "to": "b", "gates": ["docs.updated"]}]), _pipeline(
                [_verdict("oracle.plain-words", "fail")], landings=landings, overrides=[
                    {"from": "a", "to": "b", "gates": ["docs.updated", "test.all_pass"]},
                    {"from": "b", "to": "c", "gates": [], "structural": True}]))
        reader = reviews.ReviewReader(clock=lambda: NOW, settings=lambda root: (
            reviews.ProjectSettings(tmp_path, 14, None, {"oracle.plain-words": "Plain words"})))
        (landing,) = reader.read(_document())["landings"]
        assert landing["why"] == [
            {"kind": "fail", "n": 1, "rules": ["Plain words"]},
            {"kind": "ruling", "rulings": ["exception", "grant", "override"], "passes": [
                {"ruling": "exception", "rules": ["Plain words"], "n": 2},
                {"ruling": "grant", "rules": ["A new test must fail first", None], "n": 2},
                {"ruling": "override", "rules": [], "n": 3}]}]
        assert "passes" not in landing and "rulings" not in landing

    def test_a_landing_says_whether_its_project_keeps_a_backlog(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline())
        assert _one(tmp_path)[1]["backlog"] is True
        reader = reviews.ReviewReader(clock=lambda: NOW, settings=lambda root: (
            reviews.ProjectSettings(tmp_path, 14, backlog=False)))
        assert reader.read(_document())["landings"][0]["backlog"] is False

    def test_a_held_grant_and_a_new_finding_are_no_ruling(self, tmp_path):
        landings = [{"forced": False, "grants": [{"outcome": "held"}, "junk"],
                     "gates": [{"findings": [{"status": "new"}, "junk"]}, "junk"]}, "junk"]
        _write(tmp_path, "s1", _session("s1"), _pipeline(landings=landings))
        assert _one(tmp_path)[1]["why"] == []

    def test_a_forced_advance_of_the_pipeline_or_the_session(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline(
            overrides=[{"from": "reviewing", "to": "committed", "gates": ["docs.updated"]}]))
        _write(tmp_path, "s2", _session("s2", overrides=[
            {"from": "reviewed", "to": "merged", "gates": [], "structural": True}]), _pipeline())
        read = _reader(tmp_path).read(_document())
        assert [x["why"] for x in read["landings"]] == [[{
            "kind": "ruling", "rulings": ["override"],
            "passes": [{"ruling": "override", "rules": [], "n": 1}]}]] * 2

    def test_a_spent_grant_on_the_session_and_what_is_no_ruling(self, tmp_path):
        _write(tmp_path, "s1", _session("s1", overrides=[
            {"rule": "r", "one_shot": True},
            {"rule": "docs-lock.takeover", "unit": "u", "reason": "stale"},
            {"from": "a", "to": "b", "gates": []}, "junk"]), _pipeline())
        assert _one(tmp_path)[1]["why"] == [{
            "kind": "ruling", "rulings": ["grant"],
            "passes": [{"ruling": "grant", "rules": [None], "n": 1}]}]

    def test_a_fail_under_a_ruling_names_both_the_fail_first(self, tmp_path):
        landings = [{"grants": [{"outcome": "spent"}]}]
        _write(tmp_path, "s1", _session("s1"), _pipeline([_verdict("a", "fail")],
                                                          landings=landings))
        first, second = _one(tmp_path)[1]["why"]
        assert first == {"kind": "fail", "n": 1, "rules": [None]}
        assert (second["kind"], second["rulings"]) == ("ruling", ["grant"])


class TestTheOverturnsFollowUp:
    def _queue(self, tmp_path, *entries) -> Path:
        path = tmp_path / "queue.json"
        write_queue(path, Queue(entries=list(entries), next=len(entries) + 1))
        return path

    def _entry(self, n, title, state=QUEUED):
        return Entry(id=f"Q{n}", ref=f"IDEA_{n}", state=state,
                     brief=followup_brief("a", title, f"IDEA_{n}", "too lax"))

    def test_named_until_the_follow_up_has_landed(self, tmp_path):
        state = tmp_path / "state"
        _write(state, "s1", _session("s1"), _pipeline([_verdict("a", "pass"),
                                                       _verdict("b", "pass")]))
        title = followup_title("a", "c" * 40, "s1")
        queue = self._queue(tmp_path, self._entry(1, title),
                            self._entry(2, followup_title("b", "c" * 40, "s1"), DONE),
                            self._entry(3, followup_title("a", "d" * 40, "s9")),
                            Entry(id="Q4", ref="x"))
        _, landing = _one(state, queue)
        assert landing["why"] == [{"kind": "overturned", "n": 1}]
        write_queue(queue, Queue(entries=[self._entry(1, title, DONE)], next=2))
        assert _one(state, queue)[1]["why"] == []

    def test_a_landing_before_the_commit_was_kept_is_found_by_its_session(self, tmp_path):
        state = tmp_path / "state"
        _write(state, "s1", _session("s1"), _pipeline([_verdict("a", "pass")], commit=None))
        queue = self._queue(tmp_path, self._entry(1, followup_title("a", None, "s1")))
        assert _one(state, queue)[1]["why"] == [{"kind": "overturned", "n": 1}]

    def test_an_unreadable_queue_is_said_and_the_landings_still_listed(self, tmp_path):
        state = tmp_path / "state"
        _write(state, "s1", _session("s1"), _pipeline([_verdict("a", "pass")]))
        queue = tmp_path / "queue.json"
        queue.write_text("{", encoding="utf-8")
        read, landing = _one(state, queue)
        assert landing["why"] == []
        assert (read["errors"][0]["project"], read["errors"][0]["part"]) == ("Heap", "queue")
        assert "not valid JSON" in read["errors"][0]["error"]

    def test_the_queue_is_read_with_each_read(self, tmp_path, monkeypatch):
        state = tmp_path / "state"
        _write(state, "s1", _session("s1"), _pipeline([_verdict("a", "pass")]))
        queue = self._queue(tmp_path, self._entry(1, followup_title("a", "c" * 40, "s1")))
        parsed = []
        real = reviews.read_queue
        monkeypatch.setattr(reviews, "read_queue", lambda p: parsed.append(p) or real(p))
        reader = _reader(state, queue)
        reader.read(_document())
        reader.read(_document())
        assert parsed == [queue, queue]

    def test_no_queue_file_names_nothing(self, tmp_path):
        state = tmp_path / "state"
        _write(state, "s1", _session("s1"), _pipeline([_verdict("a", "pass")]))
        read, landing = _one(state, tmp_path / "none.json")
        assert landing["why"] == [] and read["errors"] == []


class TestTheCommitNotKept:
    def test_before_the_day_after_it_and_kept(self, tmp_path):
        kept = datetime.fromisoformat(reviews.COMMIT_KEPT_SINCE).timestamp()
        landing = reviews.landing_of("K", _session("s1"), _pipeline(commit=None, at=kept - 60))
        assert landing["no_commit"] == "before"
        later = reviews.landing_of("K", _session("s1"), _pipeline(commit=None, at=kept + 60))
        assert later["no_commit"] == "after"
        stamped = reviews.landing_of("K", _session("s1"), _pipeline(at=kept - 60))
        assert stamped["no_commit"] is None

    def test_the_read_carries_the_day(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline())
        read, _ = _one(tmp_path)
        assert read["kept_since"] == reviews.COMMIT_KEPT_SINCE == "2026-12-08"


class TestTheSettings:
    def test_the_projects_queue_is_found_with_its_state_root(self, tmp_path):
        root = tmp_path / "p"
        root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (root / MANIFEST_RELPATH).write_text(yaml.safe_dump({"version": 1}), encoding="utf-8")
        found = reviews.project_settings(str(root))
        assert found.queue is not None and found.queue.name == "queue.json"
        assert found.backlog is True

    def test_a_project_without_a_backlog_says_so(self, tmp_path):
        root = _project(tmp_path, None, None)
        (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(
            {"version": 1, "items": {"backend": "none"}}), encoding="utf-8")
        assert reviews.project_settings(str(root)).backlog is False

    def test_a_queue_that_cannot_be_found_is_none(self, tmp_path, monkeypatch):
        root = tmp_path / "p"
        root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (root / MANIFEST_RELPATH).write_text(yaml.safe_dump({"version": 1}), encoding="utf-8")

        def refuse(manifest):
            raise StateError("no store here")

        monkeypatch.setattr(projectreads, "queue_path", refuse)
        assert reviews.project_settings(str(root)).queue is None


# -- the words -------------------------------------------------------------------------------


def _header(sid="s1", *, at=NOW - 3600, why=(), counts=None, commit="0123456789abcdef",
            no_commit=None, project="Heap", key="K"):
    return {"id": f"{key}|{sid}", "session": sid, "name": f"adr-043-inc-3-{sid}",
            "commit": commit, "at": at, "no_commit": no_commit,
            "counts": counts or {"pass": 2, "fail": 0, "na": 1, "total": 3},
            "why": list(why), "project": project, "project_key": key}


def _read(landings=(), errors=(), days=14):
    return {"now": NOW, "days": days, "kept_since": "2026-12-08",
            "landings": list(landings), "errors": list(errors)}


FAIL = {"kind": "fail", "n": 1}


class TestTheRow:
    def test_the_count_and_the_exceptions(self):
        screen = panel.reviews_screen(_read([_header("s1", why=[FAIL]), _header("s2")]))
        assert screen["row"] == {"title": "Reviews", "opens": "reviews",
                                 "line": "2 landings in 14 days · 1 worth a look"}

    def test_none_worth_a_look_drops_the_second_part(self):
        assert panel.reviews_screen(_read([_header()]))["row"]["line"] == "1 landing in 14 days"

    def test_no_landing_and_a_failed_read(self):
        assert panel.reviews_screen(_read(days=7))["row"]["line"] == (
            "No landings in the last 7 days.")
        failed = panel.reviews_screen({"error": "OSError: gone"})
        assert failed["row"]["line"] == "The reviews cannot be read: OSError: gone"
        assert failed["error"] == failed["row"]["line"]
        assert failed["worth"] is None and failed["clear"] is None and failed["kept"] is None

    def test_no_reader_no_screen(self):
        assert panel.reviews_screen(None) is None


class TestTheScreen:
    def test_its_first_lines_say_nothing_is_asked(self):
        screen = panel.reviews_screen(_read([_header()]))
        assert screen["kicker"] == "Nothing here needs you"
        assert screen["title"] == "Reviews"
        assert "Nothing here waits for you, and you sign none of it." in screen["intro"]
        assert screen["kept"] == "Landings are kept here for 14 days."
        assert screen["empty"] is None

    def test_worth_a_look_names_each_with_one_chip_and_folds_past_three(self):
        named = [_header(f"s{n}", at=NOW - n * 60, why=[FAIL]) for n in range(1, 6)]
        screen = panel.reviews_screen(_read(named))
        worth = screen["worth"]
        assert worth["heading"] == "Worth a look · 5"
        assert worth["shown"] == 3 and worth["more"] == "2 more"
        first = worth["cards"][0]
        assert first["title"] == "Adr 043 inc 3"
        assert first["project"] == "Heap" and first["age"] == "1 min"
        assert first["chip"] == "Landed with 1 fail"
        assert first["note"] == "A rule did not pass, and the work landed."
        assert screen["landings"][first["id"]]["technical"] == [
            "Commit 0123456789abcdef", "Session s1"]

    @pytest.mark.parametrize(("why", "chip", "note"), [
        ([{"kind": "overturned", "n": 1}], "You overturned 1 verdict",
         "Its follow-up is on the queue and has not landed yet."),
        ([{"kind": "overturned", "n": 2}], "You overturned 2 verdicts",
         "Its follow-up is on the queue and has not landed yet."),
        ([{"kind": "fail", "n": 2}], "Landed with 2 fail",
         "2 rules did not pass, and the work landed."),
        ([{"kind": "ruling", "rulings": ["exception"]}], "Landed under your ruling",
         "It landed under your ruling: an exception to a rule."),
        ([FAIL, {"kind": "ruling", "rulings": ["exception", "grant", "override"]}],
         "Landed with 1 fail",
         ("It landed under your ruling: an exception to a rule, an exception for this "
          "session and a step you forced past a check.")),
        ([{"kind": "ruling", "rulings": ["grant", "override"]}], "Landed under your ruling",
         ("It landed under your ruling: an exception for this session and a step you "
          "forced past a check.")),
    ])
    def test_the_chip_is_the_first_reason_and_the_note_the_ruling_where_there_is_one(
            self, why, chip, note):
        card = panel.reviews_screen(_read([_header(why=why)]))["worth"]["cards"][0]
        assert (card["chip"], card["note"]) == (chip, note)

    def test_all_clear_by_period_newest_first(self):
        today = datetime.fromtimestamp(NOW, tz=timezone.utc).astimezone()
        monday = today - timedelta(days=today.weekday())
        at = [NOW - 3600, NOW - DAY, NOW - 2 * DAY,
              (monday - timedelta(days=3)).timestamp(),
              (monday - timedelta(days=10)).timestamp(),
              (monday - timedelta(days=11)).timestamp()]
        landings = [_header(f"s{n}", at=t) for n, t in enumerate(at)]
        clear = panel.reviews_screen(_read(landings, days=30))["clear"]
        assert clear["heading"] == "All clear · 6"
        week = (monday - timedelta(days=14)).date()
        assert [(p["title"], len(p["landings"])) for p in clear["periods"]] == [
            ("Today", 1), ("Yesterday", 1), ("Earlier this week", 1), ("Last week", 1),
            (f"Week of {week.day} December" if week.month == 12 else
             f"Week of {week.day} November", 2)]
        assert clear["periods"][0]["line"] == "1 landing · it passed"
        assert clear["periods"][-1]["line"] == "2 landings · every one a pass"
        assert clear["periods"][0]["landings"][0]["line"].endswith(" · 3 rules judged")

    def test_a_period_with_no_rule_to_judge_says_so(self):
        none = {"pass": 0, "fail": 0, "na": 0, "total": 0}
        one = panel.reviews_screen(_read([_header(counts=none)]))["clear"]["periods"][0]
        assert one["line"] == "1 landing · no rule to judge"
        two = panel.reviews_screen(_read([_header("a", counts=none),
                                          _header("b")]))["clear"]["periods"][0]
        assert two["line"] == "2 landings · 1 with no rule to judge"

    def test_the_commit_not_kept_and_no_rule_in_place_of_the_old_words(self):
        none = {"pass": 0, "fail": 0, "na": 0, "total": 0}
        screen = panel.reviews_screen(_read([
            _header("a", commit=None, no_commit="before", counts=none),
            _header("b", commit=None, no_commit="after"),
            _header("c", counts={"pass": 1, "fail": 1, "na": 0, "total": 2}, why=[FAIL])]))
        heads = [screen["landings"][f"K|{sid}"] for sid in "abc"]
        assert [head["line"] for head in heads] == [
            ("Landed before 8 December 2026, when invariant began keeping the landed commit"
             " · No rule applied to this change"),
            "The landed commit could not be kept · 3 rules judged", "2 rules judged"]
        assert heads[0]["technical"] == ["Session a"]
        assert screen["quiet"] == [
            "1 landing had no rule to judge.",
            "1 landed before 8 December 2026, when invariant began keeping the landed commit.",
            "1 landed without its commit kept."]

    def test_the_quiet_card_counts_in_the_plural_and_is_empty_with_none(self):
        none = {"pass": 0, "fail": 0, "na": 0, "total": 0}
        screen = panel.reviews_screen(_read([
            _header(f"s{n}", commit=None, no_commit=kind, counts=none)
            for n, kind in enumerate(["before", "before", "after", "after"])]))
        assert screen["quiet"] == [
            "4 landings had no rule to judge.",
            "2 landed before 8 December 2026, when invariant began keeping the landed commit.",
            "2 landed without their commit kept."]
        assert panel.reviews_screen(_read([_header()]))["quiet"] == []

    def test_no_landing_says_so_and_draws_no_group(self):
        screen = panel.reviews_screen(_read(errors=[{"project": "Heap", "error": "boom"}],
                                            days=7))
        assert screen["empty"] == "No landings in the last 7 days."
        assert screen["worth"] is None and screen["clear"] is None
        assert screen["notes"] == ["Heap: the reviews cannot be read: boom"]

    def test_a_landing_title_without_an_id_keeps_its_name(self):
        card = panel.reviews_screen(_read([{**_header(), "name": "plain", "session": "s9"}]))
        assert card["clear"]["periods"][0]["landings"][0]["title"] == "Plain"


# -- the user's ruling of 2026-12-11: a rule by its title, a landing never by its id ---------

_RULESET = """\
version: 1
sections:
  - id: oracle
    title: Oracle
rules:
  - id: oracle.plain-words
    section: oracle
    title: Plain words
    statement: No id outside Technical details.
    severity: blocker
    phases: [review]
    applies_to: ["src/**"]
    check:
      kind: judgement
      evidence: citation
      scope: diff
"""


def _project(tmp_path, ruleset=_RULESET, configured="docs/guidelines/ruleset.yaml"):
    root = tmp_path / "p"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    manifest = {"version": 1}
    if configured is not None:
        manifest["guidelines"] = {"ruleset": configured}
    (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
    (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(manifest), encoding="utf-8")
    if ruleset is not None:
        (root / "docs/guidelines").mkdir(parents=True)
        (root / "docs/guidelines/ruleset.yaml").write_text(ruleset, encoding="utf-8")
    return root


class TestARulesTitle:
    def test_the_settings_read_each_rules_title_from_the_projects_ruleset(self, tmp_path):
        found = reviews.project_settings(str(_project(tmp_path)))
        assert found.titles == {"oracle.plain-words": "Plain words"}

    def test_a_paused_rule_keeps_its_title(self, tmp_path):
        paused = _RULESET.replace("version: 1", "version: 2").replace(
            "severity: blocker", "severity: \"off\"\n    ruled: "
                                 "{by: u, date: 2026-12-11, reason: r}")
        found = reviews.project_settings(str(_project(tmp_path, paused)))
        assert found.titles == {"oracle.plain-words": "Plain words"}

    @pytest.mark.parametrize("ruleset", [None, "version: 1\nrules: ["])
    def test_no_ruleset_named_gives_no_title_and_is_no_failure(self, tmp_path, ruleset):
        found = reviews.project_settings(str(_project(tmp_path, ruleset, None)))
        assert found.titles == {} and found.ruleset_error is None

    @pytest.mark.parametrize(("ruleset", "why"), [
        (None, "could not be read"), ("version: 1\nrules: [", "problem")])
    def test_a_named_ruleset_that_does_not_load_gives_no_title_and_says_why(self, tmp_path,
                                                                            ruleset, why):
        found = reviews.project_settings(str(_project(tmp_path, ruleset)))
        assert found.titles == {}
        assert found.ruleset_error is not None and why in found.ruleset_error

    def test_a_ruleset_that_does_not_load_is_the_projects_failed_read(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline([_verdict("oracle.plain-words",
                                                                   "pass")]))
        reader = reviews.ReviewReader(clock=lambda: NOW, settings=lambda root: (
            reviews.ProjectSettings(tmp_path, 14, None, {}, "the ruleset has 1 problem(s): x")))
        read = reader.read(_document())
        assert len(read["landings"]) == 1
        assert read["errors"] == [{"project": "Heap", "project_key": "K", "part": "ruleset",
                                   "error": "the ruleset has 1 problem(s): x"}]
        assert [v["title"] for v in reader.verdicts(_document(), "K|s1")] == [
            "oracle.plain-words"]

    def test_a_ruleset_that_does_not_load_is_not_said_without_a_landing(self, tmp_path):
        reader = reviews.ReviewReader(clock=lambda: NOW, settings=lambda root: (
            reviews.ProjectSettings(tmp_path, 14, None, {}, "the ruleset has 1 problem(s): x")))
        assert reader.read(_document())["errors"] == []

    def test_the_screen_says_the_rules_titles_cannot_be_read(self):
        screen = panel.reviews_screen(_read([_header()], errors=[
            {"project": "Heap", "part": "ruleset", "error": "the ruleset has 1 problem(s): x"},
            {"project": "Other", "error": "boom"}]))
        assert screen["notes"] == [
            ("Heap: the rules' titles cannot be read, so each rule goes by its id: "
             "the ruleset has 1 problem(s): x"),
            "Other: the reviews cannot be read: boom"]

    def test_the_store_holds_the_ruleset_where_the_guidelines_are_kept_there(self, tmp_path):
        class Store:
            root = str(tmp_path / "store")

        class Kept:
            root = tmp_path / "p"
            store = Store()

            def get(self, key):
                return {"guidelines.ruleset": "guidelines/ruleset.yaml",
                        "records": {"guidelines": "store"}}.get(key)

        assert reviews._ruleset_place(Kept()) == (
            tmp_path / "store/guidelines/ruleset.yaml", tmp_path / "store")
        Kept.store = None
        assert reviews._ruleset_place(Kept()) == (
            tmp_path / "p/guidelines/ruleset.yaml", tmp_path / "p")

    def test_each_verdict_carries_its_rules_title_and_a_retired_rule_its_id(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline([
            _verdict("oracle.plain-words", "pass"), _verdict("gone.rule", "na")]))
        reader = reviews.ReviewReader(clock=lambda: NOW, settings=lambda root: (
            reviews.ProjectSettings(tmp_path, 14, None, {"oracle.plain-words": "Plain words"})))
        found = reader.verdicts(_document(), "K|s1")
        assert [(v["rule"], v["title"]) for v in found] == [
            ("oracle.plain-words", "Plain words"), ("gone.rule", "gone.rule")]

    def test_a_verdict_goes_by_its_title_and_status_in_words_and_its_id_is_technical(self):
        shown = panel.landing_verdicts([
            {**reviews.verdict_view(_verdict("oracle.plain-words", "pass")),
             "title": "Plain words"},
            {**reviews.verdict_view(_verdict("gone.rule", "na")), "title": "gone.rule"},
            {**reviews.verdict_view(_verdict("x.y", "fail")), "title": "X"}])
        assert [(v["title"], v["status"])
                for v in (*shown["passed"]["rows"], *shown["failed"]["cards"])] == [
            ("Plain words", "Pass"), ("gone.rule", "Not applicable"), ("X", "Fail")]
        assert [line.split(" · ")[0] for line in shown["technical"]] == [
            "Plain words: rule oracle.plain-words", "Rule gone.rule", "X: rule x.y"]

    def test_a_verdict_read_without_a_title_goes_by_its_id(self):
        shown = panel.landing_verdicts([reviews.verdict_view(_verdict("a.b", "pass"))])
        assert shown["passed"]["rows"][0]["title"] == "a.b"
        assert shown["technical"][0].startswith("Rule a.b")


class TestANamelessLanding:
    def test_the_read_carries_no_name_and_the_last_pipelines_task(self, tmp_path):
        session = {**_session("s1"), "name": None}
        pipeline = _pipeline()
        pipeline["completed"] = [{"task": "first", "evidence": {}}]
        pipeline["current"]["task"] = "ship the reviews"
        _write(tmp_path, "s1", session, pipeline)
        _, landing = _one(tmp_path)
        assert landing["name"] is None and landing["task"] == "ship the reviews"

    def test_a_named_landing_without_a_task(self, tmp_path):
        _write(tmp_path, "s1", _session("s1"), _pipeline())
        _, landing = _one(tmp_path)
        assert landing["name"] == "adr-043-inc-3-s1" and landing["task"] is None

    def test_it_is_titled_by_its_task_else_unnamed_never_by_its_id(self):
        screen = panel.reviews_screen(_read([
            {**_header("s1"), "name": None, "task": "Ship the reviews"},
            {**_header("s2", at=NOW - 7200), "name": None, "task": None},
            {**_header("s3", at=NOW - 9000), "name": "s3"}]))
        assert [c["title"] for c in screen["clear"]["periods"][0]["landings"]] == [
            "Ship the reviews", "Unnamed session", "Unnamed session"]
        for n in (1, 2, 3):
            assert screen["landings"][f"K|s{n}"]["technical"][-1] == f"Session s{n}"

    def test_a_sessions_card_and_a_landing_share_one_title(self):
        assert panel.session_title("fix-it-s1", "s1", None) == "Fix it"
        assert panel.session_title(None, "s1", " task ") == "task"
        assert panel.session_title("", "s1", "") == "Unnamed session"


class TestTheList:
    def test_reviews_then_leftovers_and_no_tile_for_reviews(self):
        view = panel.view(doc(orphan()), reviews=_read([_header()]))
        assert [t["id"] for t in view["tiles"]] == ["needs", "problems", "working",
                                                    "leftovers"]
        info = view["information"]
        assert info["heading"] == "Nothing here needs you"
        assert [(r["title"], r["opens"]) for r in info["rows"]] == [
            ("Reviews", "reviews"), ("Leftovers", "leftovers")]
        assert info["rows"][1]["line"] == "1 Claude window with no session"
        assert "leftovers_card" not in view

    def test_no_row_no_list(self):
        assert panel.view({"now": NOW, "projects": []})["information"] is None

    def test_the_old_words_are_gone_and_the_new_are_there(self):
        for gone in ("reviews_tile", "recent_reviews", "review_new", "review_no_commit",
                     "review_no_verdicts", "review_verdicts", "review_fails",
                     "review_overturn_send"):
            assert gone not in panel.WORDS
        for key in ("nothing_needs_you", "reviews_intro", "no_rule_applied",
                    "commit_before_kept", "landing_asked", "judged_again_since"):
            assert key in panel.WORDS
        assert json.dumps(panel.WORDS)

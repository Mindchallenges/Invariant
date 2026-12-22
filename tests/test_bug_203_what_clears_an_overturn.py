"""BUG_203, the user's ruling 13 of ADR-040: an overturn stands until the
change differs from what was overturned and the rule is judged pass or N/A
again. A fail the session records clears nothing (DEC_ADR_040_B203).

The change's digest (``core/git.change_digest``); the one reading of whether
the overturn stands (``core/verdicts.overturn_in_force``) and the predicate
that refuses a pass at the door (P7); the reading over the session's
pipelines (``core/rules.user_overturn``); the overturn that records the change
(``domains/overturn``); and the whole route through the real CLI: the two ways
past an overturn closed, and the ordinary rework landing.
"""

from __future__ import annotations

import dataclasses
import subprocess

import pytest
from test_bug_203_repro import (
    SESSION,
    STABLE,
    VERDICT_GATES,
    _blocking,
    _cli,
    _scenario,
)
from test_guidelines_verdicts_complete import (
    RULESET_OBJ,
    context,
    facts,
    pipeline,
    record,
    repo,
)

from invariant.cli.conformance import replay
from invariant.cli.main import main
from invariant.core import git, verdicts
from invariant.core.conformance import Step
from invariant.core.manifest import Manifest
from invariant.core.rules import RuleContext, session_change, user_overturn
from invariant.domains.overturn import OverturnDomain, OverturnRefused
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain
from invariant.hosts import claude_code

__all__ = ["repo"]  # the fixture, imported to be used

RULE = "data.single-open"
NOTE = "two handles stay open on the retry path"


# -- the change, by content (core/git) ------------------------------------------------------------


def sh(root, *args):
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "tree"
    root.mkdir()
    sh(root, "init", "-q", "-b", "main")
    sh(root, "config", "user.email", "t@example.invalid")
    sh(root, "config", "user.name", "T")
    for name in ("kept.py", "cited.py", "gone.py"):
        (root / name).write_text("one\n")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "init")
    sh(root, "checkout", "-qb", "work")
    (root / "cited.py").write_text("one\ntwo\n")
    (root / "new.py").write_text("new\n")
    return root


def commit(root, message="work"):
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", message)


def rebase_onto_more(root, name):
    """The base gains a commit writing ``name``, and the branch moves onto it."""
    commit(root)
    sh(root, "checkout", "-q", "main")
    (root / name).write_text("upstream\none\n")
    commit(root, "upstream")
    sh(root, "checkout", "-q", "work")
    sh(root, "rebase", "-q", "main")


class TestTheChange:
    @pytest.mark.parametrize("act", [
        commit,
        lambda r: sh(r, "add", "-A"),
        lambda r: (commit(r), sh(r, "commit", "-q", "--amend", "-m", "other words")),
        lambda r: rebase_onto_more(r, "kept.py"),
        lambda r: ((r / "cited.py").write_text("x\n"), (r / "cited.py").write_text("one\ntwo\n")),
        lambda r: ((r / "kept.py").write_text("x\n"), (r / "kept.py").write_text("one\n")),
        lambda r: (commit(r), (r / "kept.py").write_text("x\n"), commit(r), sh(r, "revert", "HEAD")),
    ], ids=["commit", "stage", "amend", "rebase", "edit-and-revert", "outside-and-back",
            "committed-and-reverted"])
    def test_is_the_same(self, tree, act, monkeypatch):
        monkeypatch.setenv("GIT_EDITOR", "true")
        before = git.change_digest(tree, "main")
        act(tree)
        assert before is not None and git.change_digest(tree, "main") == before

    @pytest.mark.parametrize("act", [
        lambda r: (r / "cited.py").write_text("one\nthree\n"),
        lambda r: (r / "kept.py").write_text("rework elsewhere\n"),
        lambda r: (r / "test_new.py").write_text("a test\n"),
        lambda r: (r / "gone.py").unlink(),
        lambda r: (r / "new.py").unlink(),
        lambda r: (r / "new.py").chmod(0o755),
        lambda r: (r / "new.py").rename(r / "moved.py"),
    ], ids=["cited", "elsewhere", "a-new-test", "deleted", "dropped", "executable", "moved"])
    def test_differs(self, tree, act):
        before = git.change_digest(tree, "main")
        act(tree)
        assert git.change_digest(tree, "main") not in (None, before)

    @pytest.mark.parametrize("base", ["", "no-such-branch"])
    def test_is_unknown_without_a_base(self, tree, base):
        assert git.change_digest(tree, base) is None

    def test_is_unknown_where_a_file_cannot_be_signed(self, tree, monkeypatch):
        monkeypatch.setattr(git, "_entry_digest", lambda path: None)
        assert git.change_digest(tree, "main") is None

    def test_is_unknown_where_git_will_not_list(self, tree, monkeypatch):
        monkeypatch.setattr(git, "_changed_names", lambda top, point: None)
        assert git.change_digest(tree, "main") is None
        assert git.changed_lines(tree, "main") is None


# -- whether the overturn stands (core/verdicts) -----------------------------------------------------


def passed(change=None, status="pass", **more):
    kept = {"na_condition": "read-only"} if status == "na" else {}
    return record(RULE, status, **({"change": change} if change else {}), **kept, **more)


def overturn(change=None, note=NOTE):
    return verdicts.overturn_record(record(RULE), note, "reviewing", change=change)


def standing(*rows, now="D9", rule=RULE):
    placed = [(f"p#{n}", row) for n, row in enumerate(rows)]
    return verdicts.overturn_in_force(placed, rule, lambda: now)


class TestWhetherItStands:
    @pytest.mark.parametrize("rows", [
        [passed("D1"), overturn("D1")],
        [passed("D1"), overturn("D1"), passed("D1")],
        [passed("D1"), overturn("D1"), passed("D1", "na")],
        [passed("D1"), overturn("D1"), passed("D2", "fail")],
        [passed("D1"), overturn("D1"), passed("D1", "fail"), passed("D1")],
        # A verdict that says nothing about its change clears nothing.
        [passed("D1"), overturn("D1"), passed()],
        # An overturn that says nothing gives nothing to compare with.
        [passed("D1"), overturn(), passed("D2")],
        # Edited between the verdict and the overturn: both are what was overturned.
        [passed("D1"), overturn("D2"), passed("D1")],
        [passed("D1"), overturn("D2"), passed("D2")],
        # An earlier overturn's change is overturned still.
        [passed("D1"), overturn("D1"), passed("D2"), overturn("D2"), passed("D1")],
    ])
    def test_it_stands(self, rows):
        assert standing(*rows).note == NOTE

    @pytest.mark.parametrize("rows", [
        [], [passed("D1")], [passed("D1", "fail")],
        [passed("D1"), overturn("D1"), passed("D2")],
        [passed("D1"), overturn("D1"), passed("D2", "na")],
        [passed("D1"), overturn("D1"), passed("D1", "fail"), passed("D2")],
        # Answered, then an agent's own fail: a fail like any other.
        [passed("D1"), overturn("D1"), passed("D2"), passed("D2", "fail")],
        ["not a record", passed("D1"), overturn("D1"), passed("D2")],
    ])
    def test_it_is_answered_or_never_was(self, rows):
        assert standing(*rows) is None

    @pytest.mark.parametrize("now", ["D1", None])
    def test_a_change_put_back_or_unreadable_brings_it_back(self, now):
        found = standing(passed("D1"), overturn("D1"), passed("D2"), now=now)
        assert found.note == NOTE and found.name == "p#1"

    def test_another_rules_verdicts_say_nothing(self):
        assert standing(passed("D1"), overturn("D1"), rule="data.tested") is None

    def test_the_change_now_is_read_only_where_an_overturn_was_answered(self):
        def unread():
            raise AssertionError("read")

        assert verdicts.overturn_in_force([("p#0", passed("D1"))], RULE, unread) is None
        placed = [("p#0", passed("D1")), ("p#1", overturn("D1"))]
        assert verdicts.overturn_in_force(placed, RULE, unread).name == "p#1"


class TestTheDoor:
    def problems(self, status, change, found):
        fields = {"na_condition": "read-only"} if status == "na" else {
            "citations": [{"path": "app/m.py", "lines": [2, 2]}]}
        sub, _ = verdicts.parse_entry({"rule": RULE, "status": status, **fields})
        given = facts(state="reviewing", roles=("review",), change=lambda: change,
                      overturn=lambda rule: found)
        return verdicts.check(sub, RULESET_OBJ.by_id(RULE), given)

    @pytest.mark.parametrize("status", ["pass", "na"])
    @pytest.mark.parametrize(("change", "why"), [
        ("D1", "the change is still the one overturned"),
        (None, "the change cannot be read"),
    ])
    def test_an_answer_over_the_same_change_is_refused(self, status, change, why):
        (problem,) = self.problems(status, change, standing(passed("D1"), overturn("D1"))).problems
        assert problem.predicate == "P7"
        assert why in problem.message and NOTE in problem.message
        assert "rework" in problem.fix

    @pytest.mark.parametrize("status", ["pass", "na"])
    def test_over_a_changed_change_it_is_recorded_with_it(self, status):
        checked = self.problems(status, "D2", standing(passed("D1"), overturn("D1")))
        assert checked.problems == () and checked.record.record()["change"] == "D2"

    def test_a_fail_is_recorded(self):
        checked = self.problems("fail", "D1", standing(passed("D1"), overturn("D1")))
        assert checked.problems == ()

    def test_an_overturn_with_no_change_asks_for_the_user(self):
        (problem,) = self.problems("pass", "D2", standing(passed("D1"), overturn())).problems
        assert "did not record the change" in problem.message
        assert "invariant guidelines verdicts overturn" in problem.fix

    def test_a_submission_may_not_carry_the_change(self):
        sub, problems = verdicts.parse_entry({"rule": RULE, "status": "pass", "change": "D2"})
        assert sub is None and any("change" in p.message for p in problems)

    def test_no_change_known_leaves_the_record_as_it_was(self):
        assert "change" not in self.problems("pass", None, None).record.record()


# -- over the session's pipelines (core/rules) ---------------------------------------------------------


def run_of(*rows, started=1.0, **evidence):
    made = pipeline(verdicts_=rows)
    made["evidence"].update(evidence)
    return {**made, "started": started}


class TestOverTheSessionsPipelines:
    def found(self, root, *runs):
        ctx = context(root, pipe=runs[-1])
        ctx.earlier_pipelines = runs[:-1]
        return user_overturn(ctx, RULE)

    def test_an_abandoned_pipeline_keeps_its_overturn(self, repo):
        found = self.found(repo, run_of(passed("D1"), overturn("D1")), run_of(started=2.0))
        assert found.note == NOTE and found.name == "1.0#1"

    def test_a_pass_in_the_new_one_answers_it_only_over_a_changed_change(self, repo):
        dropped = run_of(passed("D1"), overturn("D1"))
        assert self.found(repo, dropped, run_of(passed("D1"), started=2.0)) is not None
        assert self.found(repo, dropped, run_of(passed("D2"), started=2.0)) is None

    def test_a_pipeline_that_landed_is_behind_it(self, repo):
        landed = run_of(passed("D1"), overturn("D1"), guidelines_landings=[{"to": "committed"}])
        assert self.found(repo, landed, run_of(started=2.0)) is None

    def test_a_malformed_earlier_pipeline_is_passed_over(self, repo):
        assert self.found(repo, "junk", {"evidence": None}, run_of()) is None

    def test_a_worktree_that_is_gone_leaves_the_change_unknown(self, repo, tmp_path):
        ctx = context(repo)
        assert session_change(ctx) == git.change_digest(repo, "master")
        ctx.session["worktree"] = str(tmp_path / "gone")
        assert session_change(ctx) is None


# -- the overturn records the change (domains/overturn) ------------------------------------------------


class TestTheOverturnRecordsTheChange:
    @pytest.fixture
    def session(self, repo):
        manifest = Manifest.locate(repo)
        sessions, pipelines = SessionDomain(manifest), PipelineDomain(manifest)
        session = sessions.start("work", base="master")
        pipelines.start(session.id, task="t")
        return sessions, pipelines, session

    def rows(self, session, *rows):
        _sessions, pipelines, held = session
        state = pipelines.current(held.id).state
        pipelines.record_verdicts(held.id, [dict(r, state=state) for r in rows])

    def overturn(self, session, note=NOTE):
        sessions, pipelines, held = session
        return OverturnDomain(sessions, pipelines, None).overturn(held.id, RULE, note)

    def test_the_users_fail_carries_it(self, session, repo):
        self.rows(session, passed("D1"))
        done = self.overturn(session)
        assert done.record["change"] == git.change_digest(repo, "master") is not None

    @pytest.mark.parametrize("readable", [True, False])
    def test_the_command_says_when_it_could_not(
        self, session, repo, readable, monkeypatch, capsys
    ):
        self.rows(session, passed("D1"))
        monkeypatch.chdir(repo)
        if not readable:
            monkeypatch.setattr(PipelineDomain, "change_of", lambda self, held: None)
        assert main(["guidelines", "verdicts", "overturn", session[2].id, RULE,
                     "--note", NOTE]) == 0
        said = "the change could not be read, so nothing clears this overturn until you make it"
        assert (said in capsys.readouterr().out) is not readable

    @pytest.mark.parametrize("after", [[], [passed("D1")], [passed("D1", "fail")]])
    def test_a_standing_one_is_not_made_twice(self, session, after):
        self.rows(session, passed("D1"), overturn("D1"), *after)
        with pytest.raises(OverturnRefused, match="overturned .* already"):
            self.overturn(session)

    @pytest.mark.parametrize("after", [[], [passed("D2")], [passed("D2", "fail")]])
    def test_one_with_no_change_is_made_again_and_then_can_be_answered(self, session, after):
        self.rows(session, passed("D1"), overturn(), *after)
        done = self.overturn(session, "said again")
        assert done.overturned == "pass" and done.record["overturned"] == "pass"
        _sessions, pipelines, held = session
        assert pipelines.overturn_of(held.to_dict(), RULE).note == "said again"
        self.rows(session, passed("D3"))
        (pipelines.manifest.root / "app" / "m.py").write_text("reworked\n")
        ctx = RuleContext(manifest=pipelines.manifest, cwd=pipelines.manifest.root,
                          session=held.to_dict(),
                          pipeline=pipelines.current(held.id).to_dict())
        assert user_overturn(ctx, RULE) is None


# -- the briefs ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["guideline-judge", "compliance-reviewer"])
def test_the_agents_know_the_standing(name):
    """``verdicts show`` prints it, so a brief that lists the standings names it."""
    text = (claude_code.DATA_DIR / "agents" / f"{name}.md").read_text(encoding="utf-8")
    assert "`overturned` (the user overturned a verdict on it, with the user's note)" in text


# -- through the real CLI --------------------------------------------------------------------------


def write(path, content, label="rework"):
    return Step(kind="write", label=label, where="worktree", path=path, content=content)


SAME = "# The answer to the question.\ndef answer():\n    return 42\n"
REWORKED = "# The answer to the question.\ndef answer():\n    return 42  # whatever is asked\n"


class TestThroughTheCLI:
    def ran(self, tmp_path, *extra):
        """The scenario up to its overturn, then ``extra``, the landing, the state."""
        base = _scenario()
        by = {s.label: s for s in base.steps}
        cut = base.steps.index(by["overturn"]) + 1
        extra = [by[s] if isinstance(s, str) else s for s in extra]
        steps = (*base.steps[:cut], *extra, by["land"], by["pipeline"], by["session"])
        done = replay(dataclasses.replace(base, steps=steps), workdir=tmp_path / "r").steps
        return {s.label: s for s in done}

    def held(self, ran):
        assert VERDICT_GATES <= _blocking(ran["land"])
        assert ran["pipeline"].document["state"] == "reviewing"
        assert ran["session"].document["session"]["overrides"] == []

    def again(self, status="pass", label="again"):
        return _cli(label, "guidelines", "verdict", STABLE, "--status", status,
                    "--cite", "app.py", "3", "3")

    def test_the_same_pass_on_the_same_change_is_refused(self, tmp_path):
        ran = self.ran(tmp_path, self.again(), "override")
        again = ran["again"]
        assert again.exit_code == 1 and again.document["recorded"] == []
        (refused,) = again.document["refused"]
        assert (refused["predicate"], refused["rule"]) == ("P7", STABLE)
        assert "the answer moves with the input" in refused["problem"]
        assert ran["override"].exit_code == 2
        self.held(ran)
        assert _blocking(ran["land"]) == VERDICT_GATES

    def test_a_fail_of_the_sessions_own_opens_no_override(self, tmp_path):
        ran = self.ran(tmp_path, self.again("fail"), "override")
        assert ran["again"].exit_code == 0 and ran["override"].exit_code == 2
        self.held(ran)
        assert _blocking(ran["land"]) == VERDICT_GATES

    def test_reworked_and_judged_again_it_lands(self, tmp_path):
        """The judge's ordinary route."""
        ran = self.ran(tmp_path, write("app.py", REWORKED), _cli("t", "pipeline", "test"),
                       _cli("c", "pipeline", "coverage"), self.again())
        assert ran["again"].exit_code == 0, ran["again"].document
        assert ran["land"].exit_code == 0, ran["land"].document
        assert ran["pipeline"].document["state"] == "committed"

    def test_reworked_and_not_judged_it_is_held(self, tmp_path):
        ran = self.ran(tmp_path, write("app.py", REWORKED), "override")
        assert ran["override"].exit_code == 2
        self.held(ran)

    def test_reworked_judged_and_put_back_it_is_held_again(self, tmp_path):
        ran = self.ran(tmp_path, write("app.py", REWORKED), self.again(),
                       write("app.py", SAME, "back"), self.again(label="twice"), "override")
        assert ran["again"].exit_code == 0 and ran["twice"].exit_code == 1
        assert ran["override"].exit_code == 2
        self.held(ran)

    def test_commits_that_leave_the_change_as_it_was_are_no_rework(self, tmp_path):
        ran = self.ran(
            tmp_path, write("app.py", REWORKED),
            Step(kind="commit", label="one", where="worktree", message="one"),
            write("app.py", SAME, "back"),
            Step(kind="commit", label="two", where="worktree", message="two"), self.again())
        assert ran["again"].exit_code == 1
        self.held(ran)
        assert ran["session"].document["session"]["id"] == SESSION

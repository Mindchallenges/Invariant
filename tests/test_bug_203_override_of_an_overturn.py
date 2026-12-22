# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""BUG_203: an override never passes a verdict the user overturned, unless the
user gives it over that overturn (DEC_ADR_040_B203).

``test_bug_203_repro`` proves the symptom through the real CLI in one order:
the overturn, then the override. This file holds the rest: the standing and
what a grant does to it (``core/verdicts``), what the gates and the refusal
read (``core/rules``), the grant's ``over`` (``domains/session``), the other
order through the real CLI, and a guideline the user owns, whose override the
user may still give after the overturn and not before it.
"""

from __future__ import annotations

import dataclasses
import json

import pytest
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    SRP,
    no_terminal,
    repo,
    run,
    session_repo,
    terminal,
)
from test_adr_037_signed_rulings import Phone, _config, _log, _signer
from test_bug_203_repro import (
    SESSION,
    STABLE,
    VERDICT_GATES,
    _blocking,
    _cli,
    _scenario,
)
from test_guidelines_domain import RULESET_REL, write
from test_guidelines_override import sessions_in
from test_guidelines_verdicts_complete import (
    PYTHON,
    RULESET,
    RULESET_OBJ,
    SELECTOR,
    context,
    every_pass,
    facts,
    git_project,
    green,
    pipeline,
    record,
    sh,
)
from webauthn_fake import Authenticator

from invariant.cli import main as cli_main
from invariant.cli.conformance import replay
from invariant.core import verdicts
from invariant.core.errors import UsageError
from invariant.core.manifest import Manifest
from invariant.core.rules import (
    blocking_verdict,
    grants_over_overturn,
    guideline_override_refusal,
    read_standings,
    standings_verdict,
    user_overturn,
)
from invariant.domains.pipeline import PipelineDomain, _override_routes
from invariant.domains.session import SessionDomain

SINGLE = "data.single-open"
EXPLAINED = "style.explained"
NOTE = "two handles stay open on the retry path"
REASON = "reviewed by hand"
BOTH = [SINGLE, EXPLAINED]  # a blocker rule and a warn one


def overturned(rule=SINGLE, note=NOTE):
    """A pass on ``rule``, then the user's overturn of it."""
    return [record(rule), verdicts.overturn_record(record(rule), note, "reviewing")]


def standing_facts(rows):
    """The facts with ``rows`` read for the overturn that stands on a rule."""
    placed = list(enumerate(rows))
    return facts(overturn=lambda rule: verdicts.overturn_in_force(placed, rule, lambda: None))


def held(rule=SINGLE, **more):
    return {"rule": rule, "reason": REASON, "calls": 1, "granted": 0.0, **more}


# -- the standing under a grant (core/verdicts) ---------------------------------


class TestTheStandingUnderAGrant:
    def standing(self, rule, over=()):
        found = verdicts.standings(RULESET_OBJ, overturned(rule), standing_facts(overturned(rule)),
                                   {rule: REASON}, over=over)
        return {s.rule: s for s in found}[rule], found

    @pytest.mark.parametrize("rule", BOTH)
    def test_a_grant_not_given_over_the_overturn_passes_nothing(self, rule):
        s, found = self.standing(rule)
        assert s.blocks and not s.overridden and s.override is None
        (unused,) = verdicts.unused_grants(found, {rule: REASON})
        assert unused.why == s.refuses_grant
        assert "the user overturned its verdict" in unused.describe()
        assert f"invariant override {rule} --clear" in unused.describe()

    @pytest.mark.parametrize("rule", BOTH)
    def test_a_grant_given_over_it_passes_it(self, rule):
        s, found = self.standing(rule, over={rule})
        assert s.overridden and not s.blocks and s.failing
        assert verdicts.unused_grants(found, {rule: REASON}) == ()

    def test_no_other_standing_refuses_a_grant(self):
        found = verdicts.standings(RULESET_OBJ, [record(EXPLAINED, "fail")], facts(),
                                   {SINGLE: REASON, EXPLAINED: REASON})
        assert {s.refuses_grant for s in found} == {""}
        passed = {s.rule for s in found if s.overridden}
        assert passed == {SINGLE, EXPLAINED}


# -- the gates and the refusal (core/rules) ---------------------------------------------------


@pytest.fixture
def project(tmp_path):
    """A repository whose rules are all the project's, with a changed file."""
    root = tmp_path / "proj"
    root.mkdir()
    write(root, RULESET_REL, RULESET)
    write(root, "app/m.py", "x = 1\n")
    git_project(root, {"version": 1, "project": PYTHON, "guidelines": {"ruleset": RULESET_REL}})
    sh(root, "checkout", "-q", "-b", "work")
    write(root, "app/m.py", "x = 1\ny = 2\n")
    return root


def after_overturn(root, rule, *grants, then=()):
    """A context with every rule passed, ``rule`` overturned, ``grants`` held."""
    runs = [green(SELECTOR)]
    rows = every_pass(root, runs)
    latest = next(r for r in rows if r["rule"] == rule)
    rows += [verdicts.overturn_record(latest, NOTE, "reviewing", change="overturned"), *then]
    pipe = {**pipeline(verdicts_=rows, runs=runs), "started": 1.5}
    ctx = context(root, pipe=pipe)
    ctx.session["pending_overrides"] = list(grants)
    return ctx


class TestTheGates:
    @pytest.mark.parametrize("rule", BOTH)
    @pytest.mark.parametrize("judge", [blocking_verdict, standings_verdict])
    def test_a_grant_held_from_before_the_overturn_does_not_pass_it(self, project, rule, judge):
        verdict = judge(read_standings(after_overturn(project, rule, held(rule))))
        assert not verdict.ok and verdict.overridden == ()
        assert f"{rule}: overturned by the user ({NOTE})" in verdict.message
        assert not any("invariant override" in fix for fix in verdict.fixes)
        assert verdict.fixes[0].startswith("rework what the user's overturn names")

    def test_the_unused_grant_is_named_with_its_reason(self, project):
        verdict = standings_verdict(read_standings(after_overturn(project, SINGLE, held())))
        assert f"override held for {SINGLE} (reason: {REASON}), unused here" in verdict.detail
        assert "the user overturned its verdict" in verdict.detail

    def test_another_rules_fix_still_names_its_override(self, project):
        ctx = after_overturn(project, SINGLE, then=[{"rule": EXPLAINED}])
        fixes = " ".join(standings_verdict(read_standings(ctx)).fixes)
        assert f"invariant override {EXPLAINED}" in fixes
        assert f"invariant override {SINGLE}" not in fixes

    @pytest.mark.parametrize("judge", [blocking_verdict, standings_verdict])
    def test_the_grant_given_over_this_overturn_passes_it(self, project, judge):
        name = user_overturn(after_overturn(project, SINGLE), SINGLE).name
        ctx = after_overturn(project, SINGLE, held(over=name))
        assert grants_over_overturn(ctx) == {SINGLE}
        verdict = judge(read_standings(ctx))
        assert verdict.ok, verdict.message
        assert dict(verdict.overridden)[SINGLE] == f"{SINGLE}: overturned by the user ({NOTE})"

    def test_the_grant_given_over_an_earlier_overturn_does_not(self, project):
        name = user_overturn(after_overturn(project, SINGLE), SINGLE).name
        ctx = after_overturn(project, SINGLE, held(over=name), then=overturned())
        assert grants_over_overturn(ctx) == frozenset()
        assert not blocking_verdict(read_standings(ctx)).ok

    def test_nor_does_one_from_an_earlier_pipeline(self, project):
        name = user_overturn(after_overturn(project, SINGLE), SINGLE).name
        ctx = after_overturn(project, SINGLE, held(over=name))
        ctx.pipeline["started"] = 9.5
        assert not blocking_verdict(read_standings(ctx)).ok

    @pytest.mark.parametrize("rows", [None, "not a list"])
    def test_a_pipeline_with_no_verdicts_holds_no_overturn(self, project, rows):
        ctx = context(project, pipe={"state": "reviewing", "evidence": {"verdicts": rows}})
        assert user_overturn(ctx, SINGLE) is None

    def test_no_pipeline_holds_none_and_a_malformed_grant_is_skipped(self, project):
        ctx = context(project)
        ctx.pipeline = None
        ctx.session["pending_overrides"] = ["junk", held()]
        assert user_overturn(ctx, SINGLE) is None
        assert grants_over_overturn(ctx) == frozenset()


class TestTheRefusal:
    @pytest.mark.parametrize("rule", BOTH)
    def test_it_says_why_and_names_what_to_do_next(self, project, rule):
        why = guideline_override_refusal(after_overturn(project, rule), rule)
        assert "the user overturned" in why and "no override" in why
        assert NOTE in why and "rework" in why
        assert f"invariant guidelines verdict {rule}" in why
        assert "invariant override" not in why

    @pytest.mark.parametrize(("then", "lifted"), [
        (record(change="reworked"), True),
        (record(status="fail", change="reworked"), False),
        (record(), False),
    ])
    def test_only_a_pass_over_a_changed_change_lifts_it(self, project, then, lifted):
        """The user's ruling 13 of ADR-040."""
        ctx = after_overturn(project, SINGLE, then=[then])
        write(project, "app/m.py", "x = 1\ny = 3\n")
        assert (guideline_override_refusal(ctx, SINGLE) is None) is lifted

    def test_another_rule_is_not_refused(self, project):
        assert guideline_override_refusal(after_overturn(project, SINGLE), EXPLAINED) is None

    def test_a_rule_the_user_owns_is_not_refused(self, repo):
        ctx = context(repo, pipe=pipeline(verdicts_=overturned(SRP)))
        assert guideline_override_refusal(ctx, SRP) is None


# -- granting it (domains/session) -------------------------------------------------------------


class TestGrantingIt:
    def with_overturn(self, root):
        sessions, session = sessions_in(root, RULESET)
        pipelines = PipelineDomain(Manifest.locate(root))
        state = pipelines.start(session.id, task="t").state
        pipelines.record_verdicts(session.id, [dict(r, state=state) for r in overturned()])
        return sessions, session, pipelines, state

    def test_the_domain_refuses_it_and_writes_nothing(self, tmp_path):
        sessions, session, _pipelines, _state = self.with_overturn(tmp_path / "p")
        with pytest.raises(UsageError, match="the user overturned"):
            sessions.grant_override(session.id, SINGLE, REASON, cwd=tmp_path / "p")
        assert sessions.require(session.id).pending_overrides == []

    def test_a_grant_held_from_before_survives_the_refusal(self, tmp_path):
        sessions, session = sessions_in(tmp_path / "p", RULESET)
        sessions.grant_override(session.id, SINGLE, REASON, cwd=tmp_path / "p")
        pipelines = PipelineDomain(Manifest.locate(tmp_path / "p"))
        state = pipelines.start(session.id, task="t").state
        pipelines.record_verdicts(session.id, [dict(r, state=state) for r in overturned()])
        with pytest.raises(UsageError):
            sessions.grant_override(session.id, SINGLE, "again", cwd=tmp_path / "p")
        (kept,) = sessions.require(session.id).pending_overrides
        assert kept["reason"] == REASON and "over" not in kept

    def test_a_fail_of_the_sessions_own_does_not_open_it(self, tmp_path):
        sessions, session, pipelines, state = self.with_overturn(tmp_path / "p")
        pipelines.record_verdicts(session.id, [record(status="fail", state=state)])
        with pytest.raises(UsageError, match="the user overturned"):
            sessions.grant_override(session.id, SINGLE, REASON, cwd=tmp_path / "p")

    def test_nor_does_a_new_pipeline(self, tmp_path):
        sessions, session, pipelines, _state = self.with_overturn(tmp_path / "p")
        pipelines.advance(session.id, "abandoned", force=True, reason="starting over")
        pipelines.start(session.id, task="again")
        with pytest.raises(UsageError, match="the user overturned"):
            sessions.grant_override(session.id, SINGLE, REASON, cwd=tmp_path / "p")


# -- the other order, through the real CLI -------------------------------------------------------


class TestTheOtherOrder:
    def test_an_override_granted_before_the_overturn_does_not_land_it(self, tmp_path):
        base = _scenario()
        by = {s.label: s for s in base.steps}
        cut = base.steps.index(by["overturn"])
        steps = (*base.steps[:cut], by["override"], by["overturn"], by["land"],
                 _cli("again", "override", STABLE, "--reason", "x"),
                 by["pipeline"], by["session"],
                 _cli("status", "guidelines", "verdicts", "show"))
        ran = {s.label: s for s in
               replay(dataclasses.replace(base, steps=steps), workdir=tmp_path / "r").steps}
        assert ran["override"].exit_code == 0 and ran["overturn"].exit_code == 0
        assert ran["land"].exit_code != 0 and _blocking(ran["land"]) == VERDICT_GATES
        assert ran["again"].exit_code == 2
        assert ran["pipeline"].document["state"] == "reviewing"
        session = ran["session"].document["session"]
        assert session["id"] == SESSION and session["overrides"] == []
        assert [o["rule"] for o in session["pending_overrides"]] == [STABLE]
        (unused,) = ran["status"].document["unused_grants"]
        assert unused["rule"] == STABLE and "the user overturned" in unused["why"]


# -- a guideline the user owns --------------------------------------------------------------------


@pytest.fixture
def user_owned(session_repo, capsys):
    """A session on a rule the user owns, its pass recorded in a pipeline."""
    write(session_repo, "app/m.py", "x = 1\ny = 2\n")
    assert cli_main.main(["pipeline", "start", "--task", "t"]) == 0
    capsys.readouterr()
    return Owned(session_repo, capsys)


class Owned:
    def __init__(self, root, capsys):
        self.root, self.capsys = root, capsys
        manifest = Manifest.locate(root)
        self.sessions, self.pipelines = SessionDomain(manifest), PipelineDomain(manifest)
        (session,) = self.sessions.list()
        self.id = session.id
        self.judge()

    def judge(self):
        state = self.pipelines.current(self.id).state
        change = self.pipelines.change_of(self.sessions.require(self.id).to_dict())
        self.pipelines.record_verdicts(self.id, [record(SRP, state=state, change=change)])

    def overturn(self, note=NOTE):
        code, text = run(self.capsys, "guidelines", "verdicts", "overturn", self.id, SRP,
                         "--note", note)
        assert code == 0, text

    def override(self, *more):
        return run(self.capsys, "override", SRP, "--reason", REASON, *more)

    def held(self):
        return self.sessions.require(self.id).pending_overrides

    def standing(self):
        _code, text = run(self.capsys, "guidelines", "verdicts", "show", "--json")
        document = json.loads(text)
        return ({o["rule"]: o for o in document["owed"]}[SRP],
                {u["rule"]: u["why"] for u in document["unused_grants"]})


class TestAGuidelineTheUserOwns:
    def test_given_after_the_overturn_it_names_it_and_passes_it(self, user_owned, terminal):
        user_owned.overturn()
        terminal("y")
        code, text = user_owned.override("--by", "owner")
        assert code == 0, text
        assert f"over your overturn of its verdict: {NOTE}" in text
        assert f"{SRP}'s overturned verdict is passed there" in text
        (grant,) = user_owned.held()
        assert grant["by"] == "owner" and grant["over"]
        owed, unused = user_owned.standing()
        assert owed["standing"] == "overturned"
        assert owed["overridden"] and not owed["blocks"] and unused == {}

    def test_given_before_the_overturn_it_passes_nothing(self, user_owned, terminal):
        terminal("y")
        code, text = user_owned.override("--by", "owner")
        assert code == 0 and "overturn" not in text
        assert "over" not in user_owned.held()[0]
        user_owned.overturn()
        owed, unused = user_owned.standing()
        assert owed["blocks"] and not owed["overridden"]
        assert "the user overturned its verdict" in unused[SRP]

    def test_signed_after_the_overturn_the_signed_lines_carry_the_note(
        self, user_owned, no_terminal, monkeypatch
    ):
        user_owned.overturn()
        auth = Authenticator()
        _config([_signer(auth)])
        Phone(auth, monkeypatch)
        code, text = user_owned.override("--to", "owner")
        assert code == 0, text
        (signed,) = _log(user_owned.root)
        assert f"  over your overturn of its verdict: {NOTE}" in signed["plan"]["shown"]
        assert user_owned.held()[0]["signed"] == signed["id"]
        assert user_owned.standing()[0]["overridden"]

    def test_an_overturn_made_while_the_user_was_asked_is_not_the_one_named(
        self, user_owned, no_terminal, monkeypatch
    ):
        auth = Authenticator()
        _config([_signer(auth)])
        phone = Phone(auth, monkeypatch)
        sleep = phone.sleep

        def overturn_then_sign(seconds):
            if phone.sleeps == 0:
                cli_main.main(["guidelines", "verdicts", "overturn", user_owned.id, SRP,
                               "--note", NOTE])
            sleep(seconds)

        monkeypatch.setattr(cli_main, "_signing_sleep", overturn_then_sign)
        code, text = user_owned.override("--to", "owner")
        assert code == 0, text
        assert "over" not in user_owned.held()[0]
        assert user_owned.standing()[0]["blocks"]

    def test_a_second_overturn_is_not_passed_by_the_grant_over_the_first(
        self, user_owned, terminal
    ):
        user_owned.overturn()
        terminal("y")
        assert user_owned.override("--by", "owner")[0] == 0
        write(user_owned.root, "app/m.py", "x = 1\ny = 3\n")
        user_owned.judge()
        user_owned.overturn()
        assert user_owned.standing()[0]["blocks"]

    def test_with_no_terminal_and_no_signer_it_is_still_refused(self, user_owned, no_terminal):
        user_owned.overturn()
        assert user_owned.override()[0] == 1
        assert user_owned.held() == []


# -- what is said elsewhere --------------------------------------------------------------------


class TestWhatIsSaid:
    def test_session_status_says_the_grant_passes_nothing(self, user_owned, terminal):
        terminal("y")
        user_owned.override("--by", "owner")
        line = f"  override   {SRP} — {REASON} "
        _code, before = run(user_owned.capsys, "session", "status")
        assert line + "(guideline; one evaluation of" in before
        user_owned.overturn()
        _code, text = run(user_owned.capsys, "session", "status")
        assert line + "(guideline; passes nothing: the user overturned its verdict" in text

    def test_session_status_names_the_reach_of_a_grant_over_the_overturn(
        self, user_owned, terminal
    ):
        user_owned.overturn()
        terminal("y")
        user_owned.override("--by", "owner")
        _code, text = run(user_owned.capsys, "session", "status")
        assert f"  override   {SRP} — {REASON} (guideline; one evaluation of" in text

    def test_the_acknowledgements_refusal_says_an_overturn_is_reworked_first(self, project):
        from invariant.core.machines import load_pipeline_machine

        machine = load_pipeline_machine(Manifest.locate(project))
        text = _override_routes("guidelines.verdicts_complete", (), machine)
        assert "a verdict the user overturned is reworked and judged again first" in text


# -- a new pipeline in the same session --------------------------------------------------------


class TestAnAbandonedPipeline:
    def test_a_new_pipeline_does_not_drop_the_overturn(self, tmp_path):
        """The overturn, the pipeline abandoned, a fresh one over the same
        change, and the session's own override: it does not land."""
        base = _scenario()
        by = {s.label: s for s in base.steps}
        cut = base.steps.index(by["overturn"]) + 1
        agents = [dataclasses.replace(s, label=f"agent-{n}") for n, s in
                  enumerate(base.steps[:cut]) if s.kind == "hook" and s.where == "worktree"]
        steps = (*base.steps[:cut], _cli("drop", "pipeline", "advance", "abandoned"),
                 _cli("new", "pipeline", "start", "--methodology", "chore", "--task", "again"),
                 _cli("review", "pipeline", "advance", "reviewing"), *agents,
                 _cli("test", "pipeline", "test"), _cli("coverage", "pipeline", "coverage"),
                 by["override"], by["land"], by["pipeline"])
        ran = {s.label: s for s in
               replay(dataclasses.replace(base, steps=steps), workdir=tmp_path / "r").steps}
        assert ran["drop"].exit_code == 0 and ran["new"].exit_code == 0
        assert ran["override"].exit_code == 2
        assert _blocking(ran["land"]) == VERDICT_GATES
        assert ran["pipeline"].document["state"] == "reviewing"

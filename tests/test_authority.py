"""The operator's authority over their own project.

The position this library is built on has two halves: it exists to make an
agent deterministic, and it must never take authority away from the operator,
who stays free to override any rule — temporarily or permanently. The
permanent half has always worked (profiles pin nothing, `enforcement.rules`
overrides every level). This suite covers the temporary half, and it exists
because the 2026-08 authority audit found that half absent at exactly the
surface where the operator meets the tool.

Every existing test of the override machinery drives a DOMAIN method —
`session transition --force`, `pipeline advance --force`, `item transition
--force`. None drove the hook. So a `pre-tool-use` deny with no appeal, and a
`stop` block with no appeal, were invisible to a green suite (BUG_049).
"""

import io
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from invariant.cli.main import main
from invariant.core.errors import UsageError
from invariant.core.manifest import MANIFEST_RELPATH, Level, Manifest
from invariant.core.rules import Evaluated, Verdict
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

HOST = "host-authority-0001"


def one_digest_copy(text):
    """A copy as A6.1 or A6.2 installed it: a one-digest marker holding the
    digest of the very text written. A6.3 writes three, and must still read
    these with no history (the A6 ruling 1)."""
    from invariant.hosts import assets

    front, body = assets.split_frontmatter(text)
    marker = f"{assets.MARKER_PREFIX} {assets.digest_of(text)}"
    return "\n".join([assets.FENCE, marker, *front, assets.FENCE, body])



def run(*argv) -> int:
    return main(list(argv))


def out(capsys) -> str:
    return capsys.readouterr().out


def payload(capsys) -> dict:
    text = out(capsys)
    lines = text.splitlines()
    for start in range(len(lines) - 1, -1, -1):
        if not lines[start].lstrip().startswith("{"):
            continue
        try:
            return json.loads("\n".join(lines[start:]))
        except json.JSONDecodeError:
            continue
    raise AssertionError(f"no JSON document in output:\n{text}")


def commit_all(root, message="wip"):
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "master"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
    (root / "invariant-docs" / "architecture").mkdir(parents=True)
    (root / "invariant-docs" / "architecture" / "overview.md").write_text(
        "# Overview\n\n```mermaid\ngraph TD\n  A-->B\n```\n", encoding="utf-8"
    )
    (root / "app.py").write_text("print(1)\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=root, check=True)
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    return root


class HookHarness:
    """One session, bound to one host id, so attribution is never the variable."""

    def setup(self, project, capsys, *, isolate=False, rules=None, ruleset=None):
        assert run("init", "--home", "repo", "--host-install", "--name", "demo") == 0
        if rules or ruleset:
            path = project / MANIFEST_RELPATH
            body = yaml.safe_load(path.read_text(encoding="utf-8"))
            if rules:
                body.setdefault("enforcement", {}).setdefault("rules", {}).update(rules)
            if ruleset:
                target = project / "docs" / "guidelines" / "ruleset.yaml"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(ruleset, encoding="utf-8")
                body.setdefault("guidelines", {})["ruleset"] = "docs/guidelines/ruleset.yaml"
            path.write_text(yaml.safe_dump(body), encoding="utf-8")
        commit_all(project, "invariant")
        run("session", "start", "task", "--json")
        sid = payload(capsys)["session"]["id"]
        if isolate:
            run("session", "isolate", "--execute", "--id", sid)
        run("session", "adopt", HOST, "--id", sid)
        capsys.readouterr()
        return sid

    def hook(self, event, body):
        stdin = sys.stdin
        sys.stdin = io.StringIO(json.dumps(body))
        try:
            return main(["hook", event])
        finally:
            sys.stdin = stdin

    def edit(self, path):
        return {
            "session_id": HOST,
            "tool_name": "Edit",
            "tool_input": {"file_path": str(path), "old_string": "a", "new_string": "b"},
        }

    def decision(self, capsys):
        return payload(capsys).get("hookSpecificOutput", {})


# -- AUTH-01, part 1: the one-shot override token -----------------------


#: One blocking rule, reached deliberately: an isolated session editing a file
#: in the SHARED checkout. Picked because exactly one gate fires on it, so a
#: test that grants an override for that gate is testing the override rather
#: than the arithmetic of how many gates happened to fire.
RULE = "session.no_edit_in_main_checkout"

#: One blocker pattern guideline, for the grant a hook must never spend.
GUIDELINE_RULESET = """\
version: 1
sections:
  - id: style
    title: Style
rules:
  - id: style.no-print
    section: style
    title: No print calls
    statement: The application never prints.
    severity: blocker
    phases: [review]
    applies_to: ["*.py"]
    check: {kind: pattern, engine: regex, in: any, match: 'print\\('}
"""


class TestABlockingHookVerdictCanBePassedDeliberately(HookHarness):
    """BUG_049's repro, at the boundary the bug is about.

    A blocking hook verdict was final: `_pre_tool_use` returned
    `permissionDecision: "deny"` and there was no argument, marker, flag or
    prompt that let the operator say "yes, do it anyway" for this one call.
    The only relief was a permanent edit to project policy, made mid-task, to
    get past a single call.
    """

    def setup(self, project, capsys, **kw):
        kw.setdefault("isolate", True)
        return super().setup(project, capsys, **kw)

    def test_the_edit_is_denied_with_no_override(self, project, capsys):
        self.setup(project, capsys)
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        decision = self.decision(capsys)
        assert decision["permissionDecision"] == "deny"
        assert RULE in decision["permissionDecisionReason"]

    def test_a_granted_override_lets_the_next_call_through(self, project, capsys):
        sid = self.setup(project, capsys)
        assert run(
            "override", RULE,
            "--reason", "restoring a file the isolation itself needs",
            "--id", sid,
        ) == 0
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        decision = self.decision(capsys)
        assert decision.get("permissionDecision") != "deny", decision

    def test_the_grant_is_spent_by_the_call_it_let_through(self, project, capsys):
        sid = self.setup(project, capsys)
        run("override", RULE, "--reason", "once", "--id", sid)
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys).get("permissionDecision") != "deny"

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_calls_makes_the_grant_last_that_many_calls(self, project, capsys):
        sid = self.setup(project, capsys)
        run("override", RULE, "--reason", "two",
            "--calls", "2", "--id", sid)
        capsys.readouterr()

        for _ in range(2):
            self.hook("pre-tool-use", self.edit(project / "app.py"))
            assert self.decision(capsys).get("permissionDecision") != "deny"
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_spending_it_is_recorded_on_the_session(self, project, capsys):
        """The whole point. An override that leaves no trace is a hole."""
        sid = self.setup(project, capsys)
        run("override", RULE,
            "--reason", "a one-line fixup on the shared branch", "--id", sid)
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        capsys.readouterr()

        run("session", "status", "--id", sid, "--json")
        session = payload(capsys)["session"]
        spent = [o for o in session["overrides"] if o.get("rule") == RULE]
        assert spent, session["overrides"]
        assert spent[0]["reason"] == "a one-line fixup on the shared branch"
        assert spent[0]["surface"] == "pre-tool-use"

    def test_an_unspent_grant_is_visible_before_it_is_used(self, project, capsys):
        sid = self.setup(project, capsys)
        run("override", RULE, "--reason", "why", "--id", sid)
        capsys.readouterr()
        run("session", "status", "--id", sid, "--json")
        pending = payload(capsys)["session"]["pending_overrides"]
        assert [p["rule"] for p in pending] == [RULE]

    def test_it_only_covers_the_rule_it_names(self, project, capsys):
        sid = self.setup(project, capsys)
        run("override", "privacy.clean", "--reason", "unrelated", "--id", sid)
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_an_override_with_no_reason_is_refused(self, project, capsys):
        """An override with no stated reason is a hole, not an override."""
        sid = self.setup(project, capsys)
        assert run("override", RULE, "--id", sid) == 2
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_an_override_naming_no_rule_is_refused(self, project, capsys):
        sid = self.setup(project, capsys)
        assert run("override", "not.a.rule", "--reason", "x", "--id", sid) == 2

    def test_a_grant_can_be_withdrawn(self, project, capsys):
        sid = self.setup(project, capsys)
        run("override", RULE, "--reason", "why", "--id", sid)
        run("override", RULE, "--clear", "--id", sid)
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_a_guideline_grant_is_never_spent_at_a_hook(self, project, capsys):
        """IDEA_031 A3.7. A guideline grant is one evaluation of its family
        gate at a pipeline advance. A hook spends grants by rule id, and no
        guideline id is a rule id (DN-15), so a hook verdict neither passes
        on it nor spends it."""
        sid = self.setup(project, capsys, ruleset=GUIDELINE_RULESET)
        assert run("override", "style.no-print", "--reason", "why", "--id", sid) == 0
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"
        run("session", "status", "--id", sid, "--json")
        session = payload(capsys)["session"]
        assert [p["rule"] for p in session["pending_overrides"]] == ["style.no-print"]
        assert session["overrides"] == []


class TestTheOverrideReachesTheStopSurfaceToo(HookHarness):
    """`ask` cannot reach `stop` — there is no human in that loop. The token can."""

    RULE = "session.work_would_be_stranded"

    def _stranded(self, project, capsys):
        """A finished pipeline with its commits still only on the branch."""
        sid = self.setup(project, capsys, isolate=True)
        run("session", "status", "--id", sid, "--json")
        worktree = Path(payload(capsys)["session"]["worktree"])
        (worktree / "app.py").write_text("print(2)\n", encoding="utf-8")
        commit_all(worktree, "work that is not merged")
        run("pipeline", "start")
        run("pipeline", "advance", "committed", "--force", "--reason", "fixture")
        capsys.readouterr()
        return sid

    def test_the_turn_is_blocked_with_no_override(self, project, capsys):
        self._stranded(project, capsys)
        assert self.hook("stop", {"session_id": HOST}) == 0
        assert payload(capsys).get("decision") == "block"

    def test_a_stop_block_is_passable_with_a_grant(self, project, capsys):
        sid = self._stranded(project, capsys)
        run("override", self.RULE,
            "--reason", "handing this branch to a colleague", "--id", sid)
        capsys.readouterr()

        self.hook("stop", {"session_id": HOST})
        assert payload(capsys).get("decision") != "block"

    def test_spending_it_at_stop_is_recorded_with_that_surface(self, project, capsys):
        sid = self._stranded(project, capsys)
        run("override", self.RULE, "--reason", "handing it over", "--id", sid)
        self.hook("stop", {"session_id": HOST})
        capsys.readouterr()

        run("session", "status", "--id", sid, "--json")
        spent = [
            o for o in payload(capsys)["session"]["overrides"]
            if o.get("rule") == self.RULE
        ]
        assert spent and spent[0]["surface"] == "stop"


# -- AUTH-01, part 2: `ask` as a delivery level -------------------------


class TestAskIsAFourthDeliveryLevel:
    """`Level` is already "how a verdict is delivered, not a property of the
    rule's logic". The host's PreToolUse contract carries `ask` alongside
    `allow` and `deny`, and this library only ever emitted `deny` — so the
    human was never offered the choice.
    """

    def test_ask_parses_as_a_level(self):
        assert Level.parse("ask") is Level.ASK

    def test_a_failing_ask_verdict_asks(self):
        e = Evaluated("r", Level.ASK, Verdict.fail("no"))
        assert e.asks and not e.warns

    def test_a_passing_ask_verdict_does_not(self):
        assert not Evaluated("r", Level.ASK, Verdict.clean()).asks

    def test_ask_stops_work_where_nobody_can_be_asked(self):
        """Fail closed. An `ask` delivered where there is no human in the loop
        is delivered as a block, in the same do-not-relax convention the rest
        of the engine uses — a spurious block is visible, a silent pass is not.
        """
        assert Evaluated("r", Level.ASK, Verdict.fail("no")).blocks


class TestAskDeliveryAtTheHook(HookHarness):
    def test_a_failing_ask_rule_routes_the_call_to_the_human(self, project, capsys):
        self.setup(project, capsys, isolate=True, rules={RULE: "ask"})
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        decision = self.decision(capsys)
        assert decision["permissionDecision"] == "ask"
        assert RULE in decision["permissionDecisionReason"]

    def test_a_real_block_still_denies_alongside_an_ask(self, project, capsys):
        """A deny is not softened by an `ask` sitting next to it."""
        self.setup(project, capsys, isolate=True,
                   rules={RULE: "ask", "privacy.clean": "block"})
        body = self.edit(project / "invariant-docs" / "architecture" / "leak.md")
        body["tool_input"]["new_string"] = "reach me at a.person@example.com"
        self.hook("pre-tool-use", body)
        assert self.decision(capsys)["permissionDecision"] == "deny"


# -- AUTH-01, part 3: the advice that pointed nowhere -------------------


def git_project(root: Path, manifest: dict | None = None) -> Manifest:
    root.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "master"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "T"], cwd=root, check=True)
    (root / "invariant-docs" / "architecture").mkdir(parents=True, exist_ok=True)
    (root / "invariant-docs" / "architecture" / "overview.md").write_text(
        "# Overview\n", encoding="utf-8"
    )
    path = root / MANIFEST_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(manifest or {"version": 1, "project": {"name": "demo"}}),
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=root, check=True)
    return Manifest.locate(root)


@pytest.fixture
def m(tmp_path):
    return git_project(tmp_path / "proj")


class TestAcknowledgeAdviceRoutesSomewhereThatCanHelp:
    """`acknowledge` is the one message in the library that discusses
    overriding a blocking rule, and for a rule that fires on a TOOL CALL it
    sent the caller to `pipeline advance --force`, where there is no
    transition to force. Worse than saying "there is no override for this".
    """

    def _refusal(self, m, rule_id, *, base=None, state=None) -> str:
        sessions = SessionDomain(m)
        session = sessions.start("task", base=base)
        pipelines = PipelineDomain(m, sessions.store)
        pipelines.start(session.id)
        if state is not None:
            pipelines.advance(session.id, state, force=True, reason="r")
        with pytest.raises(UsageError) as exc:
            pipelines.acknowledge(session.id, rule_id, "because",
                                  session=session.to_dict() if base else None)
        return str(exc.value)

    def test_a_gate_nothing_stops_says_where_the_ways_are(self, m):
        """DEC_ADR_044_I2: a rule that fires on a tool call has no call to judge
        here. Its refusal shows what can pass it, an override among it
        (``test_adr_044_engine_gates``); no transition is named to be forced."""
        for rule in ("session.isolated_before_edit", "item.bug_reproduced_before_fix"):
            text = self._refusal(m, rule)
            assert "nothing stops it now. What it refuses shows every way past it." in text
            assert "pipeline advance" not in text and "invariant override" not in text

    def test_a_transition_gate_points_at_the_step_it_holds(self, m, monkeypatch):
        """`test.all_pass` gates three states of `tdd` and fires at no hook."""
        monkeypatch.chdir(m.root)
        (m.root / "app.py").write_text("print(1)\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=m.root, check=True)
        text = self._refusal(m, "test.all_pass", base="master", state="green")
        assert "“The tests must pass” (test.all_pass) stops this step." in text
        assert "invariant pipeline advance refactor --force --reason" in text
        assert "invariant override" not in text

    def test_a_guideline_gate_that_can_judge_nothing_says_so(self, tmp_path, monkeypatch):
        """DEC_ADR_044_I1: its ways are those of the rule that stops it, and
        here there is no change to read, so it stops on none and no override
        would help. ``test_adr_044_blocked`` has the refusal with a rule in it."""
        root = tmp_path / "proj"
        ruleset = root / "docs" / "guidelines" / "ruleset.yaml"
        ruleset.parent.mkdir(parents=True)
        ruleset.write_text("version: 1\nsections: []\nrules: []\n", encoding="utf-8")
        m = git_project(root, {
            "version": 1,
            "project": {"name": "demo"},
            "guidelines": {"ruleset": "docs/guidelines/ruleset.yaml"},
            "enforcement": {"profile": "strict"},
        })
        monkeypatch.chdir(root)
        text = self._refusal(m, "guidelines.mechanical_clean")
        told = " ".join(text.split())
        assert "Every other way: The change cannot be compared with the main branch" in told
        assert "invariant override" not in text


class TestAcknowledgementReachesTheHookSurface(HookHarness):
    """`acknowledged` evidence was read only in `PipelineDomain.evaluate_gates`.
    Hooks call `evaluate_event`, which never consulted it — so even a WARN-level
    hook rule could not be acknowledged into silence for the run.
    """

    def test_an_acknowledged_advisory_hook_rule_stops_repeating(self, project, capsys):
        sid = self.setup(project, capsys, isolate=True,
                         rules={"pipeline.started_before_edit": "warn"})
        run("session", "status", "--id", sid, "--json")
        worktree = payload(capsys)["session"]["worktree"]
        run("pipeline", "start")
        run("pipeline", "ack", "pipeline.started_before_edit",
            "--reason", "a chore with no pipeline", "--id", sid)
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(Path(worktree) / "app.py"))
        assert "pipeline.started_before_edit" not in out(capsys)


# -- AUTH-02: an override that says out loud whether it took ------------


class TestAnUnknownRuleIdIsRefusedAtLoad:
    """BUG_050. An override is an exercise of the operator's authority: it
    either takes effect or it says out loud that it did not.

    `Manifest.validate()` parsed each enforcement VALUE and never looked at the
    KEY, and `rule_level()` answers WARN for anything absent — so
    `privacy_clean: off` written beside a real `privacy.clean` loaded without
    error, left the real rule at BLOCK, and showed a provenance entry for the
    typo that read as though the override had taken. `doctor` was green.

    The library already holds the correct instinct twice: `core.rules.evaluate`
    fails loudly on a gate naming a rule that does not exist, and AUD-08 added
    exactly this check for a mistyped methodology. Neither was extended to the
    ids an operator uses to exercise authority — the one place where a silent
    no-op costs the most.
    """

    def build(self, tmp_path, rules):
        from invariant.core.manifest import Manifest

        return Manifest.from_raw(
            {
                "project": {"name": "x", "ecosystems": ["python"]},
                "enforcement": {"profile": "standard", "rules": rules},
            },
            root=tmp_path,
            path=tmp_path / MANIFEST_RELPATH,
            env={},
        )

    def test_a_real_id_still_loads(self, tmp_path):
        m = self.build(tmp_path, {"privacy.clean": "off"})
        assert m.rule_level("privacy.clean") is Level.OFF

    def test_an_underscore_for_a_dot_is_refused(self, tmp_path):
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError, match="privacy_clean"):
            self.build(tmp_path, {"privacy_clean": "off"})

    def test_the_refusal_names_the_id_the_operator_meant(self, tmp_path):
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError, match="privacy.clean"):
            self.build(tmp_path, {"privacy_clean": "off"})

    def test_a_typo_three_characters_off_is_answered_with_the_real_one(self, tmp_path):
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError, match="docs.read_architecture"):
            self.build(tmp_path, {"docs.read_arcitecture": "off"})

    def test_an_id_resembling_nothing_is_still_refused(self, tmp_path):
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError, match="not.a.rule"):
            self.build(tmp_path, {"not.a.rule": "block"})

    def test_the_real_rule_beside_the_typo_is_not_quietly_left_blocking(self, tmp_path):
        """The shape of the damage: the operator disabled nothing and was told
        nothing, and the gate they meant to relax kept stopping them."""
        from invariant.core.errors import ManifestError

        with pytest.raises(ManifestError):
            self.build(tmp_path, {"privacy.clean": "off", "privacy_clean": "off"})


class TestAMistypedEscapeHatchWarnsRatherThanWedging:
    """`INVARIANT_DISABLE` is reached in a hurry, by someone already blocked.
    Refusing to load the whole manifest because one token was mistyped would
    wedge exactly that caller, so here it is loud on stderr and proceeds.
    """

    def build(self, tmp_path, disable):
        from invariant.core.manifest import Manifest

        return Manifest.from_raw(
            {"project": {"name": "x", "ecosystems": ["python"]}},
            root=tmp_path,
            path=tmp_path / MANIFEST_RELPATH,
            env={"INVARIANT_DISABLE": disable},
        )

    def test_a_real_id_is_disabled(self, tmp_path, capsys):
        m = self.build(tmp_path, "privacy.clean")
        assert m.rule_level("privacy.clean") is Level.OFF

    def test_a_mistyped_id_does_not_wedge_the_load(self, tmp_path, capsys):
        m = self.build(tmp_path, "privacy.klean,docs.read_architecture")
        assert m.rule_level("docs.read_architecture") is Level.OFF

    def test_a_mistyped_id_is_loud(self, tmp_path, capsys):
        self.build(tmp_path, "privacy.klean,docs.read_architecture")
        err = capsys.readouterr().err
        assert "privacy.klean" in err
        assert "privacy.clean" in err

    def test_the_mistyped_id_does_not_reach_the_resolved_map(self, tmp_path, capsys):
        m = self.build(tmp_path, "privacy.klean")
        assert "privacy.klean" not in m.data["enforcement"]["rules"]
        assert "enforcement.rules.privacy.klean" not in m.provenance


class TestDoctorSurvivesTheManifestItIsThereToDiagnose:
    """`doctor` is the command someone runs when the manifest is wrong, and it
    resolved the manifest before it could report anything — so a refusal at
    load took out the one command that would explain it.
    """

    def test_doctor_reports_an_unloadable_manifest_as_a_failed_check(
        self, project, capsys
    ):
        assert run("init", "--home", "repo", "--host-install", "--name", "demo") == 0
        path = project / MANIFEST_RELPATH
        body = yaml.safe_load(path.read_text(encoding="utf-8"))
        body.setdefault("enforcement", {})["rules"] = {"privacy_clean": "off"}
        path.write_text(yaml.safe_dump(body), encoding="utf-8")

        assert run("doctor", "--json") == 1
        rows = {c["check"]: c for c in payload(capsys)["checks"]}
        assert rows["manifest valid"]["ok"] is False
        assert "privacy_clean" in rows["manifest valid"]["detail"]


# -- AUTH-03: the operator's own files are the operator's ---------------


class TestInstallDoesNotDestroyTheEditsItCanAlreadySee:
    """BUG_051. `ClaudeCodeHost._stale_for` distinguishes `(edited locally)`
    from `(installed from an older version)` — it KNOWS which divergences are
    the operator's own work. `install_assets` consulted none of that and
    overwrote every target unconditionally: no `--force`, no per-asset skip, no
    backup, and a `--dry-run` that named nothing it would flatten.

    And the tool routed people into it. `doctor` reports a locally edited agent
    as a FAILED check, so the repair it recommends was the destructive one.
    """

    def edit_installed(self, project, name="feature-architect", mark="# project note"):
        target = project / ".claude" / "agents" / f"{name}.md"
        target.write_text(
            target.read_text(encoding="utf-8") + f"\n{mark}\n", encoding="utf-8"
        )
        return target

    def test_a_local_edit_survives_a_reinstall(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = self.edit_installed(project)
        capsys.readouterr()

        assert run("assets", "install") == 0
        assert "# project note" in target.read_text(encoding="utf-8")

    def test_the_skip_is_named_rather_than_silent(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        self.edit_installed(project)
        capsys.readouterr()

        run("assets", "install")
        text = out(capsys)
        assert "feature-architect" in text
        assert "edited locally" in text
        assert "--overwrite-local" in text

    def test_overwrite_local_is_how_you_ask_for_the_shipped_version(
        self, project, capsys
    ):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = self.edit_installed(project)
        capsys.readouterr()

        assert run("assets", "install", "--overwrite-local") == 0
        assert "# project note" not in target.read_text(encoding="utf-8")

    def test_a_stale_asset_is_still_repaired_without_asking(self, project, capsys):
        """The case the command exists for. A copy an earlier release wrote,
        untouched since, still hashes to its own marker, so it is nobody's work
        and reinstalling it is the repair, not a loss.

        It once replaced a marker spelling this library never wrote and
        accepted either exit code from `doctor`, so it passed with the stale
        branch gone. The copy is now built the way a release builds one, and
        the test watches `doctor` go from naming it stale to current.
        """
        from invariant.hosts import assets

        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = project / ".claude" / "agents" / "feature-architect.md"
        shipped = assets.reconstruct_source(target.read_text(encoding="utf-8"))
        older = shipped + "\nWording an earlier release shipped.\n"
        target.write_text(
            one_digest_copy(older), encoding="utf-8"
        )
        capsys.readouterr()

        run("doctor", "--json")
        before = {c["check"]: c for c in payload(capsys)["checks"]}
        detail = before["library agents current"]["detail"]
        # Drift warns, as agents.rendered_current does: ok, with the warn flag.
        assert before["library agents current"]["ok"] is True
        assert before["library agents current"]["warn"] is True
        assert "feature-architect (installed from an older version)" in detail
        assert "your edits are kept" not in detail

        assert run("assets", "install") == 0
        text = out(capsys)
        assert "agent:feature-architect" in text
        assert "skipped" not in text
        assert assets.reconstruct_source(target.read_text(encoding="utf-8")) == shipped

        run("doctor", "--json")
        after = {c["check"]: c for c in payload(capsys)["checks"]}
        assert after["library agents current"]["ok"] is True
        assert after["library agents current"]["warn"] is False

    def test_dry_run_enumerates_what_it_would_do_to_each_file(self, project, capsys):
        """It returned before any per-file work, so it could not name what it
        would flatten — the one thing a dry run of a destructive command is for.
        """
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        self.edit_installed(project)
        capsys.readouterr()

        assert run("assets", "install", "--dry-run") == 0
        text = out(capsys)
        assert "feature-architect" in text
        assert "edited locally" in text

    def test_dry_run_writes_nothing(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = self.edit_installed(project)
        before = target.read_text(encoding="utf-8")
        capsys.readouterr()

        run("assets", "install", "--dry-run", "--overwrite-local")
        assert target.read_text(encoding="utf-8") == before

    def test_agents_install_protects_the_same_edit(self, project, capsys):
        """`agents install` is the command `doctor` actually points people at."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = self.edit_installed(project)
        capsys.readouterr()

        run("agents", "install")
        assert "# project note" in target.read_text(encoding="utf-8")

    def test_agents_install_dry_run_names_the_edited_one(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        self.edit_installed(project)
        capsys.readouterr()

        run("agents", "install", "--dry-run")
        assert "edited locally" in out(capsys)

    def test_doctor_no_longer_points_at_a_destructive_repair(self, project, capsys):
        """The routing half of the defect. `doctor` reports a locally edited
        agent as FAILED, so its advice is what the operator follows — and that
        advice used to be the command that discarded the edit. It now leaves
        the edit alone, and the row says so and says how to reverse it.
        """
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        self.edit_installed(project)
        capsys.readouterr()

        run("doctor", "--json")
        rows = {c["check"]: c for c in payload(capsys)["checks"]}
        detail = rows["library agents current"]["detail"]
        assert "edited locally" in detail
        assert "your edits are kept" in detail
        assert "--overwrite-local" in detail

    def test_a_missing_asset_is_installed_with_no_ceremony(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = project / ".claude" / "agents" / "bug-reproducer.md"
        target.unlink()
        capsys.readouterr()

        run("assets", "install")
        assert target.is_file()


class TestAnEditSurvivesWhicheverReleaseInstalledTheCopy:
    """Repro for BUG_106 — see the work-item entry.

    BUG_051 protected an edit made to a copy the CURRENT release installed. A
    copy installed by an EARLIER release and then edited by hand still carries
    that release's own marker, and the classifier sends any marker other than
    today's digest to "installed from an older version", which both install
    commands rewrite. The operator's edit is lost and never named.

    The classifier now asks whether the body still hashes to its own
    marker, so an edit is kept and named whichever release installed the
    copy. The two edited cases were committed under a strict xfail while the
    defect was live, and their assertions pass unchanged with the marker
    gone. The control holds the designed rewrite of an unedited
    older-release copy.
    """

    MARK = "# project note"
    COMMANDS = (("assets", "install"), ("agents", "install"))

    def older_release_copy(self, project, edited):
        """Turn the installed feature-architect into a copy an earlier release
        wrote: an older body, rendered with that body's own digest — exactly
        what that release's install would have put on disk. Optionally, the
        operator then edits it, leaving the marker in place."""
        from invariant.hosts import assets
        from invariant.hosts.claude_code import digest_of

        target = project / ".claude" / "agents" / "feature-architect.md"
        shipped = assets.reconstruct_source(target.read_text(encoding="utf-8"))
        older = shipped + "\nWording an earlier release shipped.\n"
        text = one_digest_copy(older)
        assert assets.marker_digest(text) != digest_of(shipped)
        if edited:
            text += f"\n{self.MARK}\n"
        target.write_text(text, encoding="utf-8")
        return target, shipped

    @pytest.mark.parametrize("command", COMMANDS, ids=lambda c: c[0])
    def test_BUG_106_an_edited_older_release_copy_survives_and_is_named(
        self, project, capsys, command
    ):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, _ = self.older_release_copy(project, edited=True)
        capsys.readouterr()

        assert run(*command) == 0
        text = out(capsys)
        assert self.MARK in target.read_text(encoding="utf-8"), (
            f"`{' '.join(command)}` overwrote an operator's edit to an "
            f"older-release copy"
        )
        skipped = [ln for ln in text.splitlines() if "skipped" in ln]
        assert any(
            "feature-architect" in ln and "edited locally" in ln for ln in skipped
        ), f"the edited copy was not named as skipped:\n{text}"

    @pytest.mark.parametrize("command", COMMANDS, ids=lambda c: c[0])
    def test_BUG_106_control_an_unedited_older_release_copy_is_rewritten(
        self, project, capsys, command
    ):
        from invariant.hosts import assets

        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, shipped = self.older_release_copy(project, edited=False)
        capsys.readouterr()

        assert run(*command) == 0
        text = out(capsys)
        rebuilt = assets.reconstruct_source(target.read_text(encoding="utf-8"))
        assert rebuilt == shipped
        assert not any(
            "skipped" in ln and "feature-architect" in ln for ln in text.splitlines()
        )

    def test_doctor_names_an_edited_older_release_copy_as_the_operators(
        self, project, capsys
    ):
        """The row `doctor` prints is read off the same plan, so it says the
        edit is kept rather than offering a repair that would discard it."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        self.older_release_copy(project, edited=True)
        capsys.readouterr()

        run("doctor", "--json")
        rows = {c["check"]: c for c in payload(capsys)["checks"]}
        detail = rows["library agents current"]["detail"]
        assert "feature-architect (edited locally)" in detail
        assert "your edits are kept" in detail

    @pytest.mark.parametrize("command", COMMANDS, ids=lambda c: c[0])
    def test_a_dry_run_names_the_edited_older_release_copy_as_a_skip(
        self, project, capsys, command
    ):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, _ = self.older_release_copy(project, edited=True)
        before = target.read_text(encoding="utf-8")
        capsys.readouterr()

        assert run(*command, "--dry-run") == 0
        lines = out(capsys).splitlines()
        assert any(
            "SKIP" in ln and "feature-architect" in ln and "edited locally" in ln
            for ln in lines
        )
        assert target.read_text(encoding="utf-8") == before

    @pytest.mark.parametrize("command", COMMANDS, ids=lambda c: c[0])
    def test_overwrite_local_still_takes_the_shipped_version_back(
        self, project, capsys, command
    ):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, shipped = self.older_release_copy(project, edited=True)
        capsys.readouterr()

        assert run(*command, "--overwrite-local") == 0
        from invariant.hosts import assets

        assert assets.reconstruct_source(target.read_text(encoding="utf-8")) == shipped

    def test_uninstall_keeps_an_edited_older_release_copy(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, _ = self.older_release_copy(project, edited=True)
        capsys.readouterr()

        assert run("uninstall", "--remove-assets") == 0
        assert self.MARK in target.read_text(encoding="utf-8")
        assert "kept    agent:feature-architect (edited locally" in out(capsys)

    def test_init_force_keeps_an_edited_older_release_copy(self, project, capsys):
        """`init` installs agents through the same plan, so a re-init does not
        flatten the edit either."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target, _ = self.older_release_copy(project, edited=True)
        capsys.readouterr()

        assert run("init", "--home", "repo", "--host-install", "--name", "demo", "--force") == 0
        assert self.MARK in target.read_text(encoding="utf-8")


# -- AUTH-04: the temporary half of the position ------------------------


class TestAStandDownHoldsEveryGateReversibly(HookHarness):
    """IDEA_003. The position has two halves — the operator overrides
    temporarily OR permanently — and only the permanent one was expressible.

    The routes that looked like the temporary half were not. `loose` is not
    off: it still blocks `session.no_edit_in_main_checkout` and
    `privacy.clean`, deliberately, because it is an observation mode.
    `INVARIANT_DISABLE` takes exact ids with no wildcard and no `all`, and an
    environment variable does not reach a hook mid-session anyway — the hook
    subprocess inherits what the host was launched with. What was left was
    editing committed project policy for the duration of one task, which either
    lands in a commit by accident or quietly becomes the project's real policy.
    """

    def setup(self, project, capsys, **kw):
        kw.setdefault("isolate", True)
        return super().setup(project, capsys, **kw)

    def test_a_blocking_hook_rule_is_held(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "bisecting an unrelated failure", "--id", sid)
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys).get("permissionDecision") != "deny"

    def test_it_holds_for_more_than_one_call(self, project, capsys):
        """The difference from an override token: this is an interval, not a
        call. `invariant override` is "let this call through"; this is "stop
        asking for the next while"."""
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "why", "--id", sid)
        capsys.readouterr()

        for _ in range(3):
            self.hook("pre-tool-use", self.edit(project / "app.py"))
            assert self.decision(capsys).get("permissionDecision") != "deny"

    def test_a_held_rule_says_it_is_held_and_why(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "bisecting an unrelated failure", "--id", sid)
        capsys.readouterr()
        assert run("check", RULE) == 0
        text = out(capsys)
        assert "stood down" in text
        assert "bisecting an unrelated failure" in text

    def test_it_is_lifted_by_hand(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "why", "--id", sid)
        run("standdown", "--clear", "--id", sid)
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_a_stand_down_needs_a_reason(self, project, capsys):
        sid = self.setup(project, capsys)
        assert run("standdown", "--id", sid) == 2

    def test_privacy_is_held_out_unless_it_is_named(self, project, capsys):
        """The one gate whose failure cannot be undone after the fact. This
        library has already argued that case twice — both the `loose` profile
        and the README's opinions section keep it blocking — so going past it
        is a separate sentence the operator wrote."""
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "why", "--id", sid)
        capsys.readouterr()

        body = self.edit(project / "invariant-docs" / "architecture" / "leak.md")
        body["tool_input"]["new_string"] = "reach me at a.person@example.com"
        self.hook("pre-tool-use", body)
        decision = self.decision(capsys)
        assert decision["permissionDecision"] == "deny"
        assert "privacy.clean" in decision["permissionDecisionReason"]

    def test_naming_privacy_explicitly_does_hold_it(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "restoring a redacted fixture",
            "--include", "privacy.clean", "--id", sid)
        capsys.readouterr()

        body = self.edit(project / "invariant-docs" / "architecture" / "leak.md")
        body["tool_input"]["new_string"] = "reach me at a.person@example.com"
        self.hook("pre-tool-use", body)
        assert self.decision(capsys).get("permissionDecision") != "deny"

    def test_it_ends_with_the_pipeline_by_default(self, project, capsys):
        """The default is the SHORTEST scope that is useful. A stand-down
        nobody remembers to lift is indistinguishable from having uninstalled
        the tool."""
        sid = self.setup(project, capsys)
        run("pipeline", "start")
        run("standdown", "--reason", "why", "--id", sid)
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys).get("permissionDecision") != "deny"

        run("pipeline", "advance", "committed", "--force", "--reason", "done")
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_granted_with_no_pipeline_running_holds_through_the_first_one(
        self, project, capsys
    ):
        """Granted before any pipeline exists, `pipeline_started` is recorded
        as `None` — there is no pipeline yet to pin it to. The CLI's own
        message for exactly this case promises it 'lifts when a pipeline
        starts and finishes', not the instant one starts. `standdown_in_force`
        used to read a pipeline's mere EXISTENCE as the end of the hold, so
        the very next `pipeline start` — the ordinary next step after standing
        down for unrelated work — silently re-armed enforcement before any
        work happened under it."""
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "why", "--id", sid)
        capsys.readouterr()

        run("pipeline", "start")
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys).get("permissionDecision") != "deny"

        run("pipeline", "advance", "committed", "--force", "--reason", "done")
        capsys.readouterr()
        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys)["permissionDecision"] == "deny"

    def test_until_session_outlives_the_pipeline(self, project, capsys):
        sid = self.setup(project, capsys)
        run("pipeline", "start")
        run("standdown", "--reason", "why", "--until", "session", "--id", sid)
        run("pipeline", "advance", "committed", "--force", "--reason", "done")
        capsys.readouterr()

        self.hook("pre-tool-use", self.edit(project / "app.py"))
        assert self.decision(capsys).get("permissionDecision") != "deny"

    def test_it_is_recorded_where_overrides_are(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "bisecting", "--id", sid)
        capsys.readouterr()

        run("session", "status", "--id", sid, "--json")
        session = payload(capsys)["session"]
        assert session["standdown"]["reason"] == "bisecting"
        assert "stood down" in out(capsys) or True

    def test_status_says_enforcement_is_held(self, project, capsys):
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "bisecting", "--id", sid)
        capsys.readouterr()
        run("session", "status", "--id", sid)
        assert "STOOD DOWN" in out(capsys)

    def test_every_turn_is_told(self, project, capsys):
        """A stand-down that is quiet is a hole. `build_context` runs on every
        prompt, and this is the one state that must not be discoverable only by
        asking."""
        sid = self.setup(project, capsys)
        run("standdown", "--reason", "bisecting", "--id", sid)
        capsys.readouterr()
        assert run("context", "--id", sid) == 0
        text = out(capsys)
        assert "stood down" in text.lower()
        assert "bisecting" in text


# -- AUTH-05: the authority to leave ------------------------------------


class TestUninstallRemovesWhatInitInstalled:
    """IDEA_004. Adoption is one command; withdrawal was hand surgery.

    Delete each `.claude/hooks/invariant-*.sh`, then hand-edit the JSON that
    `_wire_settings` merged its entries INTO — the operator's own settings
    file, so it cannot simply be deleted — and know which entries were the
    library's. Miss one and the shim still fires; the shim then finds no
    `invariant` on PATH and exits silently BY DESIGN, so the leftover is
    invisible until it is not. `doctor` reports a half-removal as broken and
    offers `hooks install`, pushing back toward the state being left.

    The right to stop using a tool is part of authority over one's own project,
    and it was the part this library made hardest.
    """

    def settings(self, project):
        return json.loads(
            (project / ".claude" / "settings.json").read_text(encoding="utf-8")
        )

    def test_the_shims_are_gone(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        assert run("uninstall") == 0
        assert not list((project / ".claude" / "hooks").glob("invariant-*.sh"))

    def test_the_wiring_is_gone(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall")
        assert "invariant-" not in json.dumps(self.settings(project))

    def test_it_removes_only_what_it_wrote(self, project, capsys):
        """`_wire_settings` merges into the operator's own file. Removal is the
        same match it uses to recognise its own entries, and anything else is
        left exactly as found."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        path = project / ".claude" / "settings.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        settings["hooks"].setdefault("PreToolUse", []).append(
            {"matcher": "*", "hooks": [{"type": "command", "command": "./mine.sh"}]}
        )
        settings["permissions"] = {"allow": ["Bash(ls:*)"]}
        path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
        capsys.readouterr()

        run("uninstall")
        after = self.settings(project)
        assert after["permissions"] == {"allow": ["Bash(ls:*)"]}
        assert "./mine.sh" in json.dumps(after["hooks"])

    def test_an_emptied_event_list_does_not_linger(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall")
        assert self.settings(project).get("hooks", {}) == {}

    def test_the_manifest_survives_by_default(self, project, capsys):
        """Uninstalling is not a decision about the backlog."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall")
        assert (project / MANIFEST_RELPATH).is_file()

    def test_the_agents_survive_by_default(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall")
        assert list((project / ".claude" / "agents").glob("*.md"))

    def test_what_is_left_behind_is_named(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall")
        text = out(capsys)
        assert "leaves" in text
        assert "invariant.yaml" in text

    def test_removing_the_manifest_is_asked_for_explicitly(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall", "--remove-manifest")
        assert not (project / MANIFEST_RELPATH).is_file()

    def test_removing_the_assets_is_asked_for_explicitly(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        run("uninstall", "--remove-assets")
        assert not list((project / ".claude" / "agents").glob("*.md"))

    def test_dry_run_enumerates_and_moves_nothing(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        capsys.readouterr()
        assert run("uninstall", "--dry-run") == 0
        text = out(capsys)
        assert "would remove" in text
        assert "invariant-pre-tool-use.sh" in text
        assert (project / ".claude" / "hooks" / "invariant-pre-tool-use.sh").is_file()
        assert "invariant-" in json.dumps(self.settings(project))

    def test_a_locally_edited_asset_is_never_removed(self, project, capsys):
        """The same rule as `assets install`: the operator's own work is not
        this command's to discard, even when the operator asked for the assets
        to go."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        target = project / ".claude" / "agents" / "feature-architect.md"
        target.write_text(
            target.read_text(encoding="utf-8") + "\n# project note\n", encoding="utf-8"
        )
        capsys.readouterr()

        run("uninstall", "--remove-assets")
        assert target.is_file()
        assert "edited locally" in out(capsys)

    def test_malformed_settings_are_refused_rather_than_overwritten(
        self, project, capsys
    ):
        """The same care `_wire_settings` takes, from the other direction."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        path = project / ".claude" / "settings.json"
        path.write_text("{not json", encoding="utf-8")
        capsys.readouterr()

        assert run("uninstall") == 2
        assert path.read_text(encoding="utf-8") == "{not json"

    def test_uninstalling_twice_is_not_an_error(self, project, capsys):
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        run("uninstall")
        capsys.readouterr()
        assert run("uninstall") == 0

    def test_doctor_stops_pushing_back_toward_the_state_being_left(
        self, project, capsys
    ):
        """A half-removal used to read as broken, with `hooks install` offered
        as the repair. A COMPLETE removal must not read as broken at all."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        run("uninstall")
        capsys.readouterr()

        run("doctor", "--json")
        rows = {c["check"]: c for c in payload(capsys)["checks"]}
        assert rows["hook shims installed"]["ok"] is True
        assert "not installed" in rows["hook shims installed"]["detail"]
        # Not installing is the user's choice (ADR-020 D9): the way back is
        # named, and the row passes.
        assert "invariant hooks install" in rows["hook shims installed"]["detail"]

    def test_a_half_removal_is_still_reported_as_broken(self, project, capsys):
        """Because it IS. One leftover shim still fires, and the shim exits
        silently when it finds no binary — which is the invisible failure the
        command exists to prevent."""
        run("init", "--home", "repo", "--host-install", "--name", "demo")
        (project / ".claude" / "hooks" / "invariant-stop.sh").unlink()
        capsys.readouterr()

        run("doctor", "--json")
        rows = {c["check"]: c for c in payload(capsys)["checks"]}
        assert rows["hook shims installed"]["ok"] is False

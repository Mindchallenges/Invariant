"""ADR-045 increment 8: the two checks a question has, and the window only its
user closes.

``questions.filed`` refuses the host's own question tool where the page can show
a question whole; ``questions.settled`` keeps a session from landing past a
question of its own. ``session.no_window_close`` refuses an agent's shell call
that would close a session's window (I7). What a host and a page say is handed in.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_questiondraft import question

from invariant.core.dialogs import Asked
from invariant.core.kills import closes_a_session
from invariant.core.machines import load_machine
from invariant.core.manifest import MANIFEST_RELPATH, Level, Manifest
from invariant.core.questions import (
    ANSWERED,
    OPEN,
    PUT_OFF,
    READ,
    TAKEN_BACK,
    YOU,
    Talk,
)
from invariant.core.questionstore import question_store
from invariant.core.rules import (
    QuestionTool,
    RuleContext,
    evaluate,
    evaluate_event,
    filed_here,
    get_rule,
    question_tool_of,
)

FILED, SETTLED, CLOSED = "questions.filed", "questions.settled", "session.no_window_close"
TOOL = "AskTheUser"


def manifest(root, profile="standard") -> Manifest:
    body = {"version": 1, "project": {"name": "Billing"}, "enforcement": {"profile": profile},
            "paths": {"state": "state"}}
    return Manifest.from_raw(body, root=root, path=root / MANIFEST_RELPATH, env={})


@pytest.mark.parametrize("profile", ["loose", "standard", "strict"])
@pytest.mark.parametrize(("rule", "events"), [
    (FILED, ("pre-tool-use",)), (SETTLED, ()), (CLOSED, ("pre-tool-use",))])
def test_each_stops_the_work_in_every_profile(tmp_path, profile, rule, events):
    assert manifest(tmp_path, profile).rule_level(rule) is Level.BLOCK
    assert get_rule(rule).events == events


# -- the host's own question tool ----------------------------------------------------------


class TestFiled:
    def asked(self, tmp_path, tool=TOOL, reaches=True, own=TOOL):
        looked = []

        def page():
            looked.append(1)
            return reaches

        ctx = RuleContext(
            manifest=manifest(tmp_path), cwd=tmp_path,
            session={"id": "s-1"},
            question_tool=question_tool_of(SimpleNamespace(question_tool=own), page),
            payload={"tool_name": tool, "tool_input": {"questions": []}})
        (found,) = [v for v in evaluate_event("pre-tool-use", ctx) if v.rule_id == FILED]
        return found, looked

    def test_a_bare_question_is_refused_and_told_what_to_do(self, tmp_path):
        found, _ = self.asked(tmp_path)
        assert found.blocks
        assert found.verdict.fixes[0].startswith("invariant ask file ")

    def test_where_nobody_is_reached_another_way_the_hosts_tool_works(self, tmp_path):
        found, _ = self.asked(tmp_path, reaches=False)
        assert found.verdict.skipped

    def test_another_call_does_not_even_look_for_a_page(self, tmp_path):
        found, looked = self.asked(tmp_path, tool="Bash")
        assert found.verdict.skipped and looked == []

    @pytest.mark.parametrize("host", [
        None, SimpleNamespace(), SimpleNamespace(question_tool=None),
        SimpleNamespace(question_tool="")])
    def test_a_host_with_no_such_tool_has_nothing_to_refuse(self, tmp_path, host):
        assert question_tool_of(host, lambda: True) is None
        ctx = RuleContext(manifest=manifest(tmp_path), cwd=tmp_path,
                          payload={"tool_name": TOOL, "tool_input": {}})
        (found,) = evaluate([FILED], ctx)
        assert found.verdict.skipped

    def test_the_fact_is_the_name_and_a_look_at_the_page(self):
        found = question_tool_of(SimpleNamespace(question_tool=TOOL), lambda: True)
        assert found == QuestionTool(TOOL, found.reaches) and found.reaches()


def opens(verdict) -> bool:
    return verdict.ok and not verdict.skipped


class TestADialogOfAFiledQuestion:
    """DEC_ADR_045_B236B: what was filed passes, while it is open and can be closed."""

    def told(self, tmp_path, *, reaches=True, closes=True, asks=None, where="both",
             session="s-1", ambiguous=(), elsewhere=False, **held):
        home = manifest(tmp_path)
        home.data.setdefault("oracle", {})["questions"] = {"where": where}
        one = question(project=str(home.state_root), session="s-1", **held)
        question_store().create(one, {})
        asked = Asked(one.question, tuple(c.title for c in one.choices), one.many)
        ctx = RuleContext(
            manifest=home, cwd=tmp_path, session={"id": session} if session else None,
            ambiguous=list(ambiguous),
            question_tool=QuestionTool(TOOL, lambda: reaches, lambda _given: asks or (asked,),
                                       lambda: closes, lambda _one: elsewhere),
            payload={"tool_name": TOOL, "tool_input": {"questions": []}})
        (found,) = [v for v in evaluate_event("pre-tool-use", ctx) if v.rule_id == FILED]
        return found.verdict, one.id

    def test_what_was_filed_opens(self, tmp_path):
        assert opens(self.told(tmp_path)[0])

    @pytest.mark.parametrize("how", [
        {"state": ANSWERED}, {"state": PUT_OFF}, {"talk": (Talk(YOU, "Why?", 1.0),)},
        {"where": "oracle"}, {"closes": False}])
    def test_what_may_not_open_names_the_way_on(self, tmp_path, how):
        verdict, made = self.told(tmp_path, **how)
        assert not verdict.ok and not verdict.skipped
        assert f"invariant ask wait {made}" in verdict.fixes[0]

    @pytest.mark.parametrize("how", [{"where": "oracle"}, {"closes": False}, {}])
    def test_where_no_alert_reaches_the_user_it_opens(self, tmp_path, how):
        assert opens(self.told(tmp_path, reaches=False, **how)[0])

    @pytest.mark.parametrize("reaches", [True, False])
    def test_what_another_conversation_asks_now_is_not_asked_twice(self, tmp_path, reaches):
        verdict, made = self.told(tmp_path, reaches=reaches, elsewhere=True)
        assert not verdict.ok and "another conversation" in verdict.message
        assert f"invariant ask wait {made}" in verdict.fixes[0]

    def test_what_another_task_filed_is_not_this_ones(self, tmp_path):
        verdict, _ = self.told(tmp_path, session="s-2")
        assert verdict.fixes[0].startswith("invariant ask file ")

    def test_without_a_task_nothing_can_be_filed_so_the_window_asks(self, tmp_path):
        assert self.told(tmp_path, session=None)[0].skipped
        verdict, _ = self.told(tmp_path / "two", session=None, ambiguous=[{"id": "s-1"}],
                               id="1" * 12)
        assert not verdict.skipped                      # one of them can be named

    def test_the_project_is_looked_up_once_however_many_questions_there_are(
            self, tmp_path, monkeypatch):
        """It is a call of git, and every question on this Mac is looked at."""
        looks, real = [], Manifest.state_root.fget
        monkeypatch.setattr(Manifest, "state_root",
                            property(lambda self: looks.append(1) or real(self)))
        ctx = RuleContext(manifest=manifest(tmp_path), cwd=tmp_path, session={"id": "s-1"})
        root = str(real(ctx.manifest))
        many = [question(id=f"{n:012x}", project=root if n % 2 else "/other", session="s-1")
                for n in range(40)]
        assert len(filed_here(ctx, many)) == 20 and looks == [1]

    def test_other_words_are_sent_to_the_filed_ones(self, tmp_path):
        verdict, made = self.told(tmp_path, asks=(Asked("Something else?", ("A", "B")),))
        assert f"invariant ask show {made}" in " ".join(verdict.fixes)


# -- the landing ---------------------------------------------------------------------------


@pytest.fixture
def landing(tmp_path):
    """The check over a session's questions, each put with its state."""

    def judge(*states, session="s-1", project=None, **more):
        found = manifest(tmp_path)
        for number, state in enumerate(states):
            question_store().create(replace(
                question(), id=f"{number:012x}", project=project or str(found.state_root),
                session=session, state=state, question=f"Question {number}?", **more), {})
        ctx = RuleContext(manifest=found, cwd=tmp_path, session={"id": "s-1"})
        return evaluate([SETTLED], ctx)[0].verdict

    return judge


class TestSettled:
    @pytest.mark.parametrize("state", [OPEN, PUT_OFF, ANSWERED])
    def test_an_open_or_unread_one_stops_the_landing(self, landing, state):
        found = landing(READ, state)
        assert not found.ok
        assert "1 question" in found.message
        assert "Question 1?" in found.detail and "Question 0?" not in found.detail
        assert found.fixes[0] == "invariant ask wait 000000000001"

    def test_read_and_taken_back_ones_let_it_land_and_the_latter_is_told(self, landing):
        found = landing(READ, TAKEN_BACK, reason="It was already ruled")
        assert found.ok and not found.skipped
        assert "Question 1?" in found.detail and "It was already ruled" in found.detail
        assert "Question 0?" not in found.detail

    def test_a_session_that_asked_nothing_is_not_held(self, landing):
        assert landing().skipped

    def test_anothers_questions_hold_nobody_else(self, landing):
        assert landing(OPEN, session="s-2").skipped

    def test_nor_do_another_projects_of_the_same_session_id(self, landing):
        assert landing(OPEN, project="/work/website").skipped

    def test_a_record_that_cannot_be_read_is_named_and_holds_nobody(self, landing):
        landing(READ)
        spoiled = question_store().root / "ffffffffffff" / "question.json"
        spoiled.parent.mkdir()
        spoiled.write_text("{", encoding="utf-8")
        found = landing()
        assert found.ok and "ffffffffffff" in found.detail

    def test_a_store_that_cannot_be_read_stops_it(self, landing):
        root = question_store().root
        root.parent.mkdir(parents=True, exist_ok=True)
        root.write_text("not a folder", encoding="utf-8")
        found = landing()
        assert not found.ok and "could not be read" in found.message

    def test_with_no_session_nothing_is_asked(self, tmp_path):
        (found,) = evaluate([SETTLED], RuleContext(manifest=manifest(tmp_path), cwd=tmp_path))
        assert found.verdict.skipped

    def test_it_is_asked_before_the_merge(self, tmp_path):
        assert SETTLED in load_machine("session").states["merged"].entry_gates


# -- a session's window --------------------------------------------------------------------


CLOSE = "invariant oracle close-host --session 1a2b3c4d"


class TestTheWindowIsTheUsers:
    @pytest.mark.parametrize("command", [
        CLOSE, "invariant oracle close-host --session=1a2b3c4d", "invariant --json oracle close-host --sess x",
        "/opt/bin/invariant oracle close-host --session x", "cd /tmp && " + CLOSE,
        "nohup " + CLOSE + " &", f"sh -c '{CLOSE}'", f'echo "$({CLOSE})"',
        "uv run invariant oracle close-host --session x",
        "python3 -m invariant.cli.main oracle close-host --session x"])
    def test_an_agents_call_that_would_close_it_is_found(self, command):
        assert closes_a_session(command)

    @pytest.mark.parametrize("command", [
        "invariant oracle close-host h-1 --pid 4 --start x", "invariant oracle status",
        f"echo '{CLOSE}'", f"git commit -m '{CLOSE}'", "grep -r close-host --session src", CLOSE[10:],
        "", "invariant session show --session x", "invariant oracle close-host '", "sh run.sh"])
    def test_another_call_is_not(self, command):
        assert closes_a_session(command) is None

    def judged(self, tmp_path, tool_input):
        ctx = RuleContext(manifest=manifest(tmp_path), cwd=tmp_path,
                          payload={"tool_name": "Bash", "tool_input": tool_input})
        (found,) = [v for v in evaluate_event("pre-tool-use", ctx) if v.rule_id == CLOSED]
        return found

    def test_it_is_refused_with_no_session(self, tmp_path):
        found = self.judged(tmp_path, {"command": CLOSE})
        assert found.blocks and CLOSE in found.verdict.message

    def test_another_command_and_another_tool_pass(self, tmp_path):
        assert self.judged(tmp_path, {"command": "ls"}).verdict.ok
        assert self.judged(tmp_path, {"file_path": "a.py"}).verdict.skipped


# -- the agents are told ---------------------------------------------------------------------


def test_every_agent_is_told_how_to_ask_in_the_same_words():
    from importlib.resources import files

    folder = files("invariant") / "data" / "agents"
    blocks = {}
    for path in folder.iterdir():
        if path.name.endswith(".md"):
            text = path.read_text(encoding="utf-8")
            assert text.count("## Asking the user\n") == 1, path.name
            blocks[path.name] = text.split("## Asking the user\n")[1].split("\n---\n")[0].strip()
    assert len(blocks) == 5
    curator = blocks.pop("backlog-curator.md")
    (block,) = set(blocks.values())
    assert curator.startswith(block)
    assert "invariant ask file" in block and "never with your host's\nquestion tool alone" in block
    for verb in ("wait", "reply", "answered"):
        assert f"invariant ask {verb} <id>" in block

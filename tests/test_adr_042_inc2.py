"""ADR-042 increment 2 (BUG_192): the bind reads its own line, and a busy window is kept.

D7 (``hosts/claude_code``): the bind after ``session start`` or ``session
resume`` reads the JSON document, else only the last line that is the
command's own result; a refused bind is told to the window.

D8 (``core/manifest``): the shipped prompts say that an existing session is
resumed, which binds the window.

D9 (``cli/session_next``, ``cli/main``): when the bind wait runs out on a busy
successor window, the hand-over tells it to bind and waits once more, and,
still unbound, leaves it running with its entry failed "unbound, needs
attention"; only an idle window is closed and launched again. Every hand is a
recorder: nothing is launched, typed or signalled.
"""

from __future__ import annotations

import pytest
from test_adr_038_inc1 import (  # noqa: F401 - project is a fixture
    FakeHands,
    _order,
    _parts,
    _run,
    _sessions,
    project,
)
from test_host_claude_code import FakeCtx

from invariant.cli import host_close, session_next
from invariant.cli import main as cli_main
from invariant.cli.session_next import (
    ATTENTION_REASON,
    UNBOUND_REASON,
    CliHandOverHands,
)
from invariant.core.errors import InvariantError
from invariant.core.manifest import DEFAULT_CHAIN_PROMPT, DEFAULT_REPRODUCE_PROMPT
from invariant.hosts import claude_code as host_module
from invariant.hosts.claude_code import ClaudeCodeHost

# -- D7: the bind reads its own line -------------------------------------------------

DECOY = ("diff --git a/docs/queue.json b/docs/queue.json\n"
         '+      "ref": "chore: retire session handoff (queue-and-end)",\n')


class TestTheBindReadsItsOwnLine:
    @pytest.mark.parametrize("output, expected", [
        (DECOY + "session 24ef5e6a (fix-it-Q3) registered\n  next: isolate", "24ef5e6a"),
        ("session 24ef5e6a (fix-it) resumed — 1/3 deliverables done", "24ef5e6a"),
        ("session aaaa1111 (one) registered\nsession bbbb2222 (two) registered\n",
         "bbbb2222"),
        ('{"session": {"id": "ff00aa11", "name": "x"}}', "ff00aa11"),
        (DECOY, None),
        ("plan for session ab12cd34 (add-widget) - 2/5 done", None),
        ("  session ab12cd34 (x) registered", None),
        ("command failed", None),
    ], ids=["decoy-first", "resumed", "last-of-two", "json", "decoy-only",
            "plan-header", "indented", "nothing"])
    def test_only_the_commands_result_line_is_read(self, output, expected):
        assert host_module._bind_claimed_session_id(output) == expected

    def _post(self, tmp_path, ctx, response):
        host = ClaudeCodeHost(tmp_path)
        return host._post_tool_use(
            {"tool_name": "Bash",
             "tool_input": {"command": "git diff docs/queue.json && invariant session start x"},
             "tool_response": response},
            ctx)

    def test_a_decoy_before_the_start_line_binds_the_real_session(self, tmp_path):
        ctx = FakeCtx()
        self._post(tmp_path, ctx, DECOY + "session 24ef5e6a (x) registered\n")
        assert ctx.sessions.adopted == [("24ef5e6a", "host-1111")]

    def test_a_refused_bind_is_told_to_the_window(self, tmp_path):
        ctx = FakeCtx()
        ctx.sessions.raises = InvariantError("session 24ef5e6a is bound to another window")
        response = self._post(tmp_path, ctx, "session 24ef5e6a (x) registered\n")
        told = response["hookSpecificOutput"]["additionalContext"]
        assert response["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
        assert "was not bound to session 24ef5e6a" in told
        assert "bound to another window" in told
        assert "invariant session resume 24ef5e6a" in told

    def test_a_bind_that_holds_says_nothing(self, tmp_path):
        assert self._post(tmp_path, FakeCtx(), "session 24ef5e6a (x) registered\n") == {}


# -- D8: the prompts say how to carry on an existing session ----------------------------


class TestThePromptsResume:
    @pytest.mark.parametrize("prompt", [DEFAULT_CHAIN_PROMPT, DEFAULT_REPRODUCE_PROMPT])
    def test_each_still_opens_with_the_start_and_says_resume(self, prompt):
        assert prompt.startswith("First run invariant session start ")
        assert "already exists, run invariant session resume <its name> instead" in prompt
        assert "\n" not in prompt


# -- D9: a busy window is kept -------------------------------------------------------


class TestBusyWindow:
    @pytest.mark.parametrize("record, says", [
        (None, None),
        ({}, None),
        ({"prompts": 0, "turn": None, "waiting": None, "background": None}, None),
        ({"waiting": {"kind": "question"}, "prompts": 1}, "waiting on the person (question)"),
        ({"turn": "running", "prompts": 1}, "a turn is running"),
        ({"background": {"t1": {}}, "turn": "ended"}, "background work"),
        ({"prompts": 2, "turn": "ended"}, "has prompted and run"),
        ({"prompts": True}, None),
    ])
    def test_the_record_says_whether_it_is_busy(self, record, says):
        found = session_next.busy_window(record)
        assert (found is None) if says is None else (says in found)


class BusyHands(FakeHands):
    """FakeHands whose successor's window is busy, and which records the nudge."""

    def __init__(self, busy="a turn is running", **kwargs):
        super().__init__(**kwargs)
        self.is_busy = busy

    def busy(self, opened):
        self.calls.append(("busy", opened["pid"]))
        return self.is_busy

    def nudge(self, order, candidate, opened):
        self.calls.append(("nudge", opened["pid"]))


class TestTheHandOverKeepsABusyWindow:
    def test_a_busy_unbound_window_is_told_waited_for_then_left_running(self):
        hands = BusyHands(binds=[])
        result, clock = _run(hands, bind_wait=30, poll=5)
        kinds = hands.kinds()
        assert "close" not in kinds and kinds.count("launch") == 1
        assert ("nudge", 77) in hands.calls
        told = kinds.index("nudge")
        assert "bound" in kinds[:told] and "bound" in kinds[told:]  # waited before and after
        assert ("fail", "IDEA_1", ATTENTION_REASON) in hands.calls
        assert result.outcome == "unbound" and ("record", "unbound") in hands.calls
        assert clock["now"] >= 60  # the wait, then the wait once more
        assert "left running" in result.lines[0]

    def test_bound_after_the_nudge_it_goes_on(self):
        binds = [None] * 7 + ["s2"]
        hands = BusyHands(binds=binds)
        result, _ = _run(hands, bind_wait=30, poll=5)
        assert result.session == "s2" and result.outcome == "ended"
        assert "nudge" in hands.kinds() and "close" not in hands.kinds()

    def test_an_idle_window_is_closed_and_launched_again(self):
        hands = BusyHands(busy=None, binds=[],
                          launches=[{"name": "a", "pid": 77}, {"name": "b", "pid": 78}])
        result, _ = _run(hands, bind_wait=10, poll=5)
        assert [c for c in hands.calls if c[0] == "close"] == [("close", 77), ("close", 78)]
        assert "nudge" not in hands.kinds()
        assert ("fail", "IDEA_1", UNBOUND_REASON) in hands.calls
        assert result.outcome == "unbound"

    def test_a_retry_that_is_busy_is_kept(self):
        class Second(BusyHands):
            def busy(self, opened):
                self.calls.append(("busy", opened["pid"]))
                return None if opened["pid"] == 77 else "a turn is running"

        hands = Second(binds=[], launches=[{"name": "a", "pid": 77}, {"name": "b", "pid": 78}])
        _run(hands, bind_wait=10, poll=5)
        assert [c for c in hands.calls if c[0] == "close"] == [("close", 77)]
        assert ("nudge", 78) in hands.calls
        assert ("fail", "IDEA_1", ATTENTION_REASON) in hands.calls


class TestTheRealHandsJudgeTheWindow:
    def _hands(self, activity=None, alive=True, host="h-new", typed=None, notices=None,
               facts=(None, "ttys002")):
        parts, _step, _queue = _parts(typed=typed, notices=notices, facts=facts,
                                      host_of=lambda pid: host)
        parts.alive = lambda pid: alive
        parts.activity = activity or (lambda host_id: None)
        return CliHandOverHands(parts), parts

    def test_busy_reads_the_successors_attention_record(self):
        seen = []

        def activity(host_id):
            seen.append(host_id)
            return {"turn": "running", "prompts": 1}

        hands, _ = self._hands(activity=activity)
        assert hands.busy({"pid": 7}) == "a turn is running" and seen == ["h-new"]

    def test_no_process_no_host_or_no_record_is_idle(self):
        assert self._hands(alive=False)[0].busy({"pid": 7}) is None
        assert self._hands(host=None)[0].busy({"pid": 7}) is None
        assert self._hands()[0].busy({"pid": 7}) is None
        assert self._hands()[0].busy({"pid": None}) is None

    def test_an_unreadable_record_is_a_doubt_and_keeps_the_window(self):
        def broken(host_id):
            raise OSError("unreadable")

        assert "cannot be read" in self._hands(activity=broken)[0].busy({"pid": 7})

    def test_the_nudge_is_typed_into_the_successors_tab(self):
        typed, notices = [], []
        hands, _ = self._hands(activity=lambda h: {"turn": "ended", "prompts": 1},
                                   typed=typed, notices=notices)
        hands.nudge(_order(), _candidate(), {"name": "demo-IDEA_1", "pid": 7})
        assert len(typed) == 1 and typed[0][0] == "ttys002"
        assert "invariant session resume <its name>" in typed[0][1]
        assert "not bound" in typed[0][1]
        assert any("told demo-IDEA_1" in line for line in notices)

    @pytest.mark.parametrize("kind", ["permission", "question"])
    def test_a_window_on_a_prompt_is_not_typed_into(self, kind):
        typed, notices = [], []
        hands, _ = self._hands(activity=lambda h: {"waiting": {"kind": kind}},
                                   typed=typed, notices=notices)
        hands.nudge(_order(), _candidate(), {"name": "demo-IDEA_1", "pid": 7})
        assert typed == []
        assert any(f"waits on a {kind}" in line for line in notices)

    def test_a_tab_that_cannot_be_found_is_said(self):
        typed, notices = [], []
        hands, parts = self._hands(typed=typed, notices=notices, facts=(None, None))
        hands.nudge(_order(), _candidate(), {"name": "demo-IDEA_1", "pid": 7})
        assert typed == [] and any("tab cannot be found" in s for s in parts.said)
        assert len(notices) == 1 and "could not be told" in notices[0]

    @pytest.mark.parametrize("why", ["it runs in Terminal, so nothing was typed into it", ""])
    def test_the_user_is_told_it_was_told_only_once_the_line_was_typed(self, why):
        """BUG_198: the typer refuses what may show a dialog, and every Terminal window."""
        notices = []
        hands, parts = self._hands(notices=notices)
        parts.type = lambda tty, line: ("no_draft", why)
        hands.nudge(_order(), _candidate(), {"name": "demo-IDEA_1", "pid": 7})
        [said] = notices
        assert "told demo-IDEA_1" not in said and "could not be told" in said
        assert (why or "no_draft") in said
        assert "invariant session resume <its name>" in said and "invariant session start" in said

    def test_what_is_recorded_does_not_say_that_the_window_was_told(self):
        assert "told" not in ATTENTION_REASON and "left running" in ATTENTION_REASON

    def test_the_composition_root_reads_the_projects_attention_records(self, project,  # noqa: F811
                                                                      monkeypatch):
        read = []
        seams = host_close.WindowSeams(host=None, attention=lambda h: read.append(h) or {})
        monkeypatch.setattr(host_close, "window_seams", lambda root: seams)
        sid = _sessions(project).start("work").id
        hands, _ = cli_main._hand_over_hands(_order(root=str(project), session_id=sid))
        assert hands.parts.activity("h-9") == {} and read == ["h-9"]


def _candidate():
    from invariant.oracle.chain import Candidate

    return Candidate("queue", "IDEA_1", entry="Q1")

"""Repro for BUG_166 -- see the work-item entry (invariant item show BUG_166).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure marker; the assertion must then pass unchanged.

Observed live: background work that had finished or been stopped stayed in
the session's attention ledger: (a) a background agent whose completion
notice reached the main turn while that turn was running a tool call
(Claude Code absorbs it mid-turn, so no prompt event fires); (b) a background
shell command the main turn stopped with TaskStop. The final landing stamped
both, read ``ongoing``, and the window did not end itself.

Asserted: the entry's expected behaviour -- "A finished or stopped background
task leaves the ledger however its completion reaches the host (a notice
absorbed mid-turn, a TaskStop of a shell command), so a final landing is
judged only on live work and the window ends." The contract it rests on
(docs/architecture/oracle.rst, ``oracle/attention``): ``background`` is "the
ledger of work the main turn started in the background and has not heard
finish"; ADR-031 D5 (oracle.rst, "Finished sessions end their own window"):
``ongoing`` means "other work at or after the landing".

The host's life is driven through the real hook command (``invariant hook``)
in the order Claude Code delivers it, every payload carrying the
``transcript_path`` Claude Code sends; the transcript is written as Claude
Code writes it (shapes copied from a real transcript, ids and text
placeholders): the person's prompt, an Agent and a Bash command launched in
the background, the agent's completion absorbed mid-turn (a queue-operation
``absorbed_mid_turn`` and a ``queued_command`` attachment, no hook), then a
TaskStop of the command (its PostToolUse does fire). The landing is then
stamped by the teardown's own reader (``_landing_attention``) and judged by
the landing closer (``watch_landing``) over a fake idle ``claude``.

The test asserts the symptom -- what the ledger holds and the landing's
outcome -- not the suspected cause (that only prompt-time events close an
entry), and not any particular way of learning of the completion.
"""

from __future__ import annotations

import json

from test_oracle_attention import (  # noqa: F401 - governed is a fixture
    AGENT_ID,
    HOST,
    SHELL_ID,
    governed,
    hook,
    launched_agent,
    launched_shell,
    sidecar,
)

from invariant.cli import main as cli_main
from invariant.cli.host_close import LandingOrder, LandingSeams, watch_landing
from invariant.cli.main import Context
from invariant.hosts import claude_code_launch as launch
from invariant.oracle.closehost import HostSeams

PID = 4242
START = "process-start-1"
TTY = "ttys004"
AGENT_TOOL_USE = "toolu_01AgentLaunch"
SHELL_TOOL_USE = "toolu_01ShellLaunch"
STOP_TOOL_USE = "toolu_01TaskStop"

ABSORBED_NOTICE = (
    "<task-notification>\n"
    f"<task-id>{AGENT_ID}</task-id>\n"
    f"<tool-use-id>{AGENT_TOOL_USE}</tool-use-id>\n"
    f"<output-file>tasks/{AGENT_ID}.output</output-file>\n"
    "<status>completed</status>\n"
    '<summary>Agent "Review it" completed</summary>\n'
    "<note>A task-notification fires each time this agent stops with no live "
    "background children of its own.</note>\n"
    "</task-notification>"
)

TASK_STOP_RESPONSE = {
    "message": f"Successfully stopped task: {SHELL_ID} (make test)",
    "task_id": SHELL_ID,
    "task_type": "local_bash",
    "command": "make test",
}


def _append(transcript, *rows):
    with transcript.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


def _tool_use(tool_id, name, tool_input):
    return {"type": "assistant", "sessionId": HOST, "message": {
        "role": "assistant",
        "content": [{"type": "tool_use", "id": tool_id, "name": name, "input": tool_input}]}}


def _tool_result(tool_id, text, result):
    return {"type": "user", "sessionId": HOST, "toolUseResult": result, "message": {
        "role": "user",
        "content": [{"tool_use_id": tool_id, "type": "tool_result", "content": text}]}}


class _Window:
    """A live, idle ``claude`` whose attention record is the one on disk."""

    def __init__(self, project, landing):
        self.project = project
        self.landing = landing
        self.now = 0.0
        self.terminated: list[int] = []

    def attention(self, host_id):
        path = sidecar(self.project, host_id)
        return json.loads(path.read_text()) if path.exists() else None

    def sleep(self, seconds):
        self.now += seconds

    def terminate(self, pid):
        self.terminated.append(pid)

    def seams(self) -> LandingSeams:
        host = HostSeams(
            records=lambda: [launch.HostProcessRecord(session_id=HOST, pid=PID, start=START,
                                                      status="idle")],
            facts=lambda pid: launch.ProcessFacts(is_host=True, start=START, tty=TTY),
            alive=lambda pid: not self.terminated,
            terminate=self.terminate,
            in_terminal=lambda pid: True,
            close_tab=lambda tty: ("closed_tab", ""),
            sleep=self.sleep,
            monotonic=lambda: self.now,
        )
        return LandingSeams(host=host, landing=lambda: self.landing,
                            attention=self.attention, write=lambda outcome: None,
                            wall=lambda: 1_800_000_000.0 + self.now)


def test_BUG_166_finished_and_stopped_background_work_leaves_the_ledger_so_the_landing_ends(
    governed,  # noqa: F811
    tmp_path,
):
    transcript = tmp_path / f"{HOST}.jsonl"
    transcript.write_text("", encoding="utf-8")
    base = {"session_id": HOST, "transcript_path": str(transcript)}

    # The person asks; the main turn starts an agent and a command in the background.
    hook("user-prompt-submit", {**base, "prompt": "review it and run the tests"})
    _append(transcript,
            _tool_use(AGENT_TOOL_USE, "Agent", launched_agent()["tool_input"]),
            _tool_result(AGENT_TOOL_USE, "Async agent launched successfully.",
                         launched_agent()["tool_response"]))
    hook("post-tool-use", {**base, **launched_agent()})
    _append(transcript,
            _tool_use(SHELL_TOOL_USE, "Bash", launched_shell()["tool_input"]),
            _tool_result(SHELL_TOOL_USE, f"Running in the background (ID: {SHELL_ID}).",
                         launched_shell()["tool_response"]))
    hook("post-tool-use", {**base, **launched_shell()})
    opened = json.loads(sidecar(governed).read_text())
    assert sorted(opened["background"]) == sorted([AGENT_ID, SHELL_ID])

    # (a) The agent completes while the turn is running a tool call: Claude Code
    # absorbs the notice mid-turn and writes it to the transcript; no hook fires.
    _append(transcript,
            {"type": "queue-operation", "operation": "enqueue", "sessionId": HOST,
             "content": ABSORBED_NOTICE},
            {"type": "queue-operation", "operation": "remove", "sessionId": HOST,
             "content": ABSORBED_NOTICE, "reason": "absorbed_mid_turn"},
            {"type": "attachment", "isSidechain": False, "attachment": {
                "type": "queued_command", "prompt": ABSORBED_NOTICE,
                "commandMode": "task-notification",
                "origin": {"kind": "task-notification", "producer": "session-task"}}})

    # (b) The main turn stops the background command with TaskStop.
    stop_call = {"tool_name": "TaskStop", "tool_input": {"task_id": SHELL_ID},
                 "tool_response": TASK_STOP_RESPONSE}
    _append(transcript,
            _tool_use(STOP_TOOL_USE, "TaskStop", stop_call["tool_input"]),
            _tool_result(STOP_TOOL_USE, json.dumps(TASK_STOP_RESPONSE), TASK_STOP_RESPONSE))
    hook("post-tool-use", {**base, **stop_call})

    # The final landing: the teardown stamps the record, the turn ends, the closer judges.
    prompts, background, _pid = cli_main._landing_attention(Context(cwd=governed), HOST)
    hook("stop", base)
    landing = {"host": HOST, "prompts": prompts,
               "background": list(background) if background is not None else None,
               "carrier": {"kind": "main"}, "exit": "scheduled", "wait": 600,
               "outcome": None}
    order = LandingOrder(pid=PID, session_id="s1", state_root=str(tmp_path),
                         prompts=prompts, wait=600)
    window = _Window(governed, landing)
    outcome, lines = watch_landing(order, window.seams())

    held = sorted(json.loads(sidecar(governed).read_text())["background"] or {})
    assert (held, sorted(background or ()), outcome) == ([], [], "ended"), (
        "finished and stopped background work stays in the attention ledger and "
        f"the final landing does not end the window: ledger={held!r}, "
        f"stamp={list(background or ())!r}, outcome={outcome!r} ({'; '.join(lines)})"
    )

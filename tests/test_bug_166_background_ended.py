"""BUG_166: background work the host learned ended outside a turn of its own
closes its ledger entry, and nothing else on the record (DEC_ADR_007_B166).

Two ends raise no prompt-time event: a task-notification Claude Code absorbs
into a turn already running (written only to the transcript), and a task the
main turn stops with ``TaskStop``. The host adapter reads both, from the
transcript's tail and from ``TaskStop``'s response, and leaves a
``background-ended`` signal beside the event's own (``ended``); the attention
store closes only the entries its ledger holds.
"""

from __future__ import annotations

import json

import pytest
from test_oracle_attention import (
    AGENT_ID,
    HOST,
    NOW,
    SHELL_ID,
    hook,
    launched_agent,
    launched_shell,
    sidecar,
)

from invariant.cli import main as cli_main
from invariant.cli.main import Context
from invariant.core.store import JsonStore
from invariant.hosts import claude_code as cc
from invariant.hosts.claude_code import AttentionSignal, ClaudeCodeHost
from invariant.oracle.attention import AttentionStore


def notice(task: str = AGENT_ID, status: str = "completed", note: str = "") -> str:
    """A task-notification as Claude Code writes it."""
    return ("<task-notification>\n"
            f"<task-id>{task}</task-id>\n"
            f"<status>{status}</status>\n"
            f'<summary>Agent "Review it" {status}</summary>\n'
            f"{note}"
            "</task-notification>")


def removed(text: str, reason: str = "absorbed_mid_turn") -> dict:
    return {"type": "queue-operation", "operation": "remove", "sessionId": HOST,
            "content": text, "reason": reason}


def enqueued(text: str) -> dict:
    return {"type": "queue-operation", "operation": "enqueue", "sessionId": HOST,
            "content": text}


def attached(text: str, *, mode: str = "task-notification", sidechain: bool = False) -> dict:
    return {"type": "attachment", "isSidechain": sidechain, "attachment": {
        "type": "queued_command", "prompt": text, "commandMode": mode}}


def write(path, *rows, tail: str = "") -> str:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows) + tail,
                    encoding="utf-8")
    return str(path)


STOPPED = {"tool_name": "TaskStop", "tool_input": {"task_id": SHELL_ID},
           "tool_response": {"message": f"Successfully stopped task: {SHELL_ID} (make test)",
                             "task_id": SHELL_ID, "task_type": "local_bash"}}


def ended(*tasks: str) -> AttentionSignal:
    return AttentionSignal(cc.ATTENTION_BACKGROUND_ENDED, tasks=tasks)


@pytest.fixture(name="governed")
def _governed(project, monkeypatch):
    """A project the hook resolves, standing in it."""
    monkeypatch.chdir(project)
    return project


# -- the store (oracle/attention) ------------------------------------------------


@pytest.fixture(name="attention")
def _attention(tmp_path) -> AttentionStore:
    return AttentionStore(JsonStore(tmp_path / "state"), clock=lambda: NOW)


class TestTheStore:
    def test_held_entries_close_and_nothing_else_moves(self, attention):
        attention.prompt(HOST, received="h1")
        attention.background_started(HOST, AGENT_ID, "agent")
        attention.background_started(HOST, SHELL_ID, "command")
        attention.wait(HOST, "question", "Which one?")
        before = attention.read(HOST).to_dict()

        assert attention.background_ended(HOST, [SHELL_ID, "never-launched"]) is True

        after = attention.read(HOST).to_dict()
        assert after["background"] == {AGENT_ID: before["background"][AGENT_ID]}
        assert {k: v for k, v in after.items() if k != "background"} == {
            k: v for k, v in before.items() if k != "background"}

    def test_the_last_entry_closing_leaves_no_ledger(self, attention):
        attention.background_started(HOST, SHELL_ID, "command")
        attention.turn_ended(HOST, [])
        attention.background_ended(HOST, [SHELL_ID])
        record = attention.read(HOST)
        assert record.background is None
        assert record.turn == "ended"

    def test_holding_none_of_them_writes_nothing(self, attention):
        assert attention.background_ended(HOST, [SHELL_ID]) is False
        assert attention.read(HOST) is None
        attention.background_started(HOST, AGENT_ID, "agent")
        before = attention.read(HOST).to_dict()
        assert attention.background_ended(HOST, [SHELL_ID]) is False
        assert attention.read(HOST).to_dict() == before

    def test_the_pid_is_recorded_with_the_write(self, attention):
        attention.background_started(HOST, SHELL_ID, "command")
        attention.background_ended(HOST, [SHELL_ID], pid_source=lambda current: 4242)
        assert attention.read(HOST).pid == 4242


# -- the reading (hosts/claude_code) ---------------------------------------------


class TestTheReading:
    @pytest.fixture
    def host(self, governed):
        return ClaudeCodeHost(governed)

    @pytest.fixture
    def ctx(self, governed):
        return Context(cwd=governed, host_session_id=HOST)

    def read(self, host, ctx, event, body) -> AttentionSignal | None:
        host.handle(event, json.dumps(body), ctx)
        return host.ended

    def test_a_task_stop_names_the_task_it_stopped(self, host, ctx):
        assert self.read(host, ctx, "post-tool-use", STOPPED) == ended(SHELL_ID)
        assert host.attention == AttentionSignal(cc.ATTENTION_ANSWERED)
        assert host.signals() == (ended(SHELL_ID), AttentionSignal(cc.ATTENTION_ANSWERED))

    @pytest.mark.parametrize("body", [
        {**STOPPED, "tool_name": "Bash"},
        {**STOPPED, "tool_response": "Successfully stopped"},
        {**STOPPED, "tool_response": {"task_id": "../escape"}},
        {**STOPPED, "tool_response": {"task_id": 7}},
        {**STOPPED, "tool_response": {"message": "no id"}},
    ])
    def test_anything_else_names_no_stopped_task(self, host, ctx, body):
        assert self.read(host, ctx, "post-tool-use", body) is None
        assert host.signals() == (host.attention,)

    @pytest.mark.parametrize("rows", [
        [enqueued(notice()), removed(notice()), attached(notice())],
        [removed(notice())],
        [attached(notice())],
    ])
    @pytest.mark.parametrize("event", ["pre-tool-use", "post-tool-use", "stop"])
    def test_a_notice_absorbed_into_the_turn_names_its_task(
            self, host, ctx, tmp_path, rows, event):
        path = write(tmp_path / "t.jsonl", *rows)
        body = {"tool_name": "Read", "tool_input": {}, "transcript_path": path}
        assert self.read(host, ctx, event, body) == ended(AGENT_ID)

    def test_a_stop_and_an_absorbed_notice_are_read_together_once_each(
            self, host, ctx, tmp_path):
        path = write(tmp_path / "t.jsonl", removed(notice()), attached(notice()),
                     removed(notice(SHELL_ID, "killed")))
        signal = self.read(host, ctx, "post-tool-use", {**STOPPED, "transcript_path": path})
        assert signal.op == cc.ATTENTION_BACKGROUND_ENDED
        assert sorted(signal.tasks) == sorted([SHELL_ID, AGENT_ID])
        assert len(signal.tasks) == 2

    @pytest.mark.parametrize("rows", [
        [enqueued(notice())],
        [removed(notice(), reason="dequeued")],
        [attached(notice(), sidechain=True)],
        [attached(notice(), mode="prompt")],
        [removed(notice(status="running"))],
        [removed(notice(note="<note>stopped with background work of its own still "
                             "running</note>\n"))],
        [removed("please read <task-notification><task-id>x1</task-id>"
                 "<status>completed</status></task-notification>")],
        [removed(notice(task="../escape"))],
        [{"type": "queue-operation", "operation": "remove", "reason": "absorbed_mid_turn",
          "content": 3}],
        [{"type": "attachment", "attachment": "task-notification"}],
        [["task-notification"]],
    ])
    def test_nothing_else_in_the_transcript_names_an_end(self, host, ctx, tmp_path, rows):
        path = write(tmp_path / "t.jsonl", *rows)
        body = {"tool_name": "Read", "tool_input": {}, "transcript_path": path}
        assert self.read(host, ctx, "post-tool-use", body) is None

    def test_a_line_that_does_not_parse_is_skipped(self, host, ctx, tmp_path):
        path = tmp_path / "t.jsonl"
        path.write_text('{"task-notification": \n' + json.dumps(removed(notice())) + "\n",
                        encoding="utf-8")
        body = {"tool_name": "Read", "transcript_path": str(path)}
        assert self.read(host, ctx, "post-tool-use", body) == ended(AGENT_ID)

    def test_the_open_last_line_is_not_read(self, host, ctx, tmp_path):
        path = write(tmp_path / "t.jsonl", tail=json.dumps(removed(notice())))
        body = {"tool_name": "Read", "transcript_path": path}
        assert self.read(host, ctx, "post-tool-use", body) is None

    @pytest.mark.parametrize("transcript", [None, "", 3, "/no/such/transcript.jsonl"])
    def test_no_readable_transcript_reads_nothing(self, host, ctx, transcript):
        body = {"tool_name": "Read", "transcript_path": transcript}
        assert self.read(host, ctx, "post-tool-use", body) is None

    def test_a_notice_beyond_the_budget_is_not_read(self, host, ctx, tmp_path, monkeypatch):
        monkeypatch.setattr(cc, "ENDED_TAIL_BYTES", 256)
        path = write(tmp_path / "t.jsonl", removed(notice()),
                     {"type": "user", "message": {"content": "x" * 1024}})
        body = {"tool_name": "Read", "transcript_path": path}
        assert self.read(host, ctx, "post-tool-use", body) is None

    @pytest.mark.parametrize("event", ["user-prompt-submit", "notification", "session-end",
                                       "session-start"])
    def test_other_events_read_no_transcript(self, host, ctx, tmp_path, event):
        path = write(tmp_path / "t.jsonl", removed(notice()))
        assert self.read(host, ctx, event, {"transcript_path": path}) is None

    def test_a_reader_that_raises_reads_nothing_and_costs_no_response(
            self, host, ctx, tmp_path, monkeypatch):
        def boom(payload):
            raise RuntimeError("unreadable")

        monkeypatch.setattr(cc, "_ENDED_READERS", (boom, cc._stopped_task))
        assert host.handle("post-tool-use", json.dumps(STOPPED), ctx) == {}
        assert host.ended == ended(SHELL_ID)

    def test_each_event_starts_with_nothing_ended(self, host, ctx):
        self.read(host, ctx, "post-tool-use", STOPPED)
        assert self.read(host, ctx, "post-tool-use", {"tool_name": "Read"}) is None


# -- the hook command (cli) ------------------------------------------------------


class TestTheHook:
    def record(self, governed) -> dict:
        return json.loads(sidecar(governed).read_text())

    def test_a_stopped_command_leaves_the_ledger_and_the_turn_runs_on(self, governed):
        hook("user-prompt-submit", {"session_id": HOST, "prompt": "run the tests"})
        hook("post-tool-use", {"session_id": HOST, **launched_shell()})
        before = self.record(governed)
        assert set(before["background"]) == {SHELL_ID}

        hook("post-tool-use", {"session_id": HOST, **STOPPED})

        after = self.record(governed)
        assert after["background"] is None
        assert (after["turn"], after["turn_since"], after["prompts"]) == (
            before["turn"], before["turn_since"], before["prompts"])

    def test_an_absorbed_agent_completion_leaves_the_ledger_before_the_next_call(
            self, governed, tmp_path):
        transcript = tmp_path / "t.jsonl"
        transcript.write_text("", encoding="utf-8")
        base = {"session_id": HOST, "transcript_path": str(transcript)}
        hook("user-prompt-submit", {**base, "prompt": "review it"})
        hook("post-tool-use", {**base, **launched_agent()})
        write(transcript, removed(notice()), attached(notice()))

        hook("pre-tool-use", {**base, "tool_name": "Bash",
                              "tool_input": {"command": "invariant session teardown"}})

        record = self.record(governed)
        assert record["background"] is None
        assert record["prompts"] == 1
        assert record["turn"] == "running"

    def test_the_evidence_is_written_before_the_events_signal(self, governed, monkeypatch):
        written = []
        monkeypatch.setattr(cli_main, "_apply_signal",
                            lambda store, hid, pid, signal: written.append(signal.op))
        hook("post-tool-use", {"session_id": HOST, **STOPPED})
        assert written == [cc.ATTENTION_BACKGROUND_ENDED, cc.ATTENTION_ANSWERED]

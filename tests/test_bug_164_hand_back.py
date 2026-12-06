"""BUG_164: a background agent's hand-back closes its ledger entry and is not
the person's prompt, when the ledger holds its sender (DEC_ADR_007_B164).

Claude Code delivers a finished background subagent's report as a user prompt
that, as the hook receives it, starts with an
``<agent-message from="<agent id>">`` element whose text starts
"[Subagent hand-back]" (BUG_167, DEC_ADR_007_B167: the sentence the
transcript renders before it never reaches the hook, so a prompt that starts
with it is the person's). The host adapter reads that form and says
``handed-back`` with the sender; it cannot see the ledger, so the attention
store judges the sender against it: held, the entry closes and nothing is
counted; not held, it is the person's prompt.

The last class drives a final landing carried by a background compliance
reviewer through the real hooks, then the landing closer's judging logic with
every host effect faked, and expects the window to end.
"""

from __future__ import annotations

import json

import pytest
from test_adr_031_inc1 import AGENT_ID as REVIEWER
from test_adr_031_inc1 import HOST as LANDING_HOST
from test_adr_031_inc1 import chain_current, merged
from test_adr_031_inc1 import closer as landing_closer  # noqa: F401 - a fixture
from test_adr_031_inc1 import hook as landing_hook
from test_adr_031_inc1 import repo as landed_repo  # noqa: F401 - a fixture
from test_oracle_attention import AGENT_ID, HOST, NOW, hook, launched_agent, sidecar

from invariant.cli import host_close
from invariant.cli import main as cli_main
from invariant.cli.main import Context
from invariant.core.store import JsonStore
from invariant.hosts import claude_code as cc
from invariant.hosts import claude_code_launch as launch
from invariant.hosts.claude_code import AttentionSignal, ClaudeCodeHost
from invariant.hosts.claude_code_talk import prompt_digest
from invariant.oracle.attention import AttentionStore
from invariant.oracle.closehost import HostSeams

OTHER_SESSION = "c9d8e7f6a5b4c3d2e"


@pytest.fixture(name="governed")
def _governed(project, monkeypatch):
    """A project the hook resolves, standing in it."""
    monkeypatch.chdir(project)
    return project


@pytest.fixture(name="attention")
def _attention(tmp_path) -> AttentionStore:
    return AttentionStore(JsonStore(tmp_path / "state"), clock=lambda: NOW)


def on_disk(attention: AttentionStore) -> dict:
    return attention.read(HOST).to_dict()


RENDERED_PREAMBLE = "Another Claude session sent a message:\n"


def hand_back(sender: str = AGENT_ID, *, body: str = "[Subagent hand-back] The report "
              "follows:\n  VERDICT: DONE", lead: str = "") -> str:
    """The prompt the hook receives when a background agent hands back: the
    enqueued text, the agent-message element first (BUG_167)."""
    return f'{lead}<agent-message from="{sender}">\n{body}\n</agent-message>'


# -- the reading (hosts/claude_code) ---------------------------------------------------


class TestTheReading:
    @pytest.fixture
    def host(self, governed):
        return ClaudeCodeHost(governed)

    @pytest.fixture
    def ctx(self, governed):
        return Context(cwd=governed, host_session_id=HOST)

    def signal(self, host, ctx, prompt) -> AttentionSignal | None:
        host.handle("user-prompt-submit", json.dumps({"prompt": prompt}), ctx)
        return host.attention

    def prompt(self, prompt) -> AttentionSignal:
        return AttentionSignal(cc.ATTENTION_PROMPT, received=prompt_digest(prompt))

    @pytest.mark.parametrize("sender", [AGENT_ID, OTHER_SESSION])
    def test_the_form_names_its_sender_whoever_it_is(self, host, ctx, sender):
        """The adapter cannot see the ledger: it says who handed back, no more."""
        prompt = hand_back(sender)
        assert self.signal(host, ctx, prompt) == AttentionSignal(
            cc.ATTENTION_HANDED_BACK, tasks=(sender,), received=prompt_digest(prompt))

    def test_leading_whitespace_is_still_the_form(self, host, ctx):
        prompt = hand_back(lead="\n  ")
        assert self.signal(host, ctx, prompt).op == cc.ATTENTION_HANDED_BACK

    @pytest.mark.parametrize("prompt", [
        "please look at this:\n" + hand_back(),
        ("I saw " + hand_back() + " earlier"),
    ])
    def test_the_form_mid_prompt_is_the_person_speaking(self, host, ctx, prompt):
        assert self.signal(host, ctx, prompt) == self.prompt(prompt)

    @pytest.mark.parametrize("prompt", [
        hand_back(""),
        hand_back("../etc"),
        hand_back("x" * 200),
        hand_back('a1" extra="b'),
        "<agent-message>\n[Subagent hand-back] r\n</agent-message>",
        "[Subagent hand-back] r",
    ])
    def test_a_missing_or_malformed_id_is_the_person_speaking(self, host, ctx, prompt):
        assert self.signal(host, ctx, prompt) == self.prompt(prompt)

    def test_the_transcripts_rendered_form_is_the_person_speaking(self, host, ctx):
        """The sentence the transcript renders never reaches the hook (BUG_167),
        so a prompt that starts with it was typed or pasted by the person."""
        prompt = RENDERED_PREAMBLE + hand_back()
        assert self.signal(host, ctx, prompt) == self.prompt(prompt)

    def test_an_agent_message_that_is_not_a_hand_back_is_the_person_speaking(
        self, host, ctx
    ):
        """An agent's message that is not its final report is not its end."""
        prompt = hand_back(body="a progress note")
        assert self.signal(host, ctx, prompt) == self.prompt(prompt)

    def test_the_task_notification_is_still_read_first(self, host, ctx):
        from test_oracle_attention import notification

        assert self.signal(host, ctx, notification()) == AttentionSignal(
            cc.ATTENTION_BACKGROUND_DONE, tasks=(AGENT_ID,))

    def test_a_reader_that_raises_falls_through_to_a_prompt(self, host, ctx, monkeypatch):
        def boom(payload):
            raise RuntimeError("x")

        monkeypatch.setattr(cc, "_PROMPT_READERS", (boom,))
        assert self.signal(host, ctx, hand_back()) == self.prompt(hand_back())

    def test_the_response_does_not_depend_on_the_signal(self, host, ctx):
        plain = host.handle("user-prompt-submit", json.dumps({"prompt": "hi"}), ctx)
        told = host.handle("user-prompt-submit", json.dumps({"prompt": hand_back()}), ctx)
        assert told == plain


# -- the judgement (oracle/attention) --------------------------------------------------


class TestTheJudgement:
    def test_a_held_sender_closes_and_is_not_a_prompt(self, attention):
        attention.prompt(HOST, received="h1")
        attention.background_started(HOST, AGENT_ID, "agent")
        attention.background_started(HOST, OTHER_SESSION, "agent")
        attention.turn_ended(HOST, [])
        attention.refused(HOST, ["pipeline.complete"])
        attention.wait(HOST, "idle", "waiting for your input")
        attention.handed_back(HOST, AGENT_ID, received="h2")
        doc = on_disk(attention)
        assert list(doc["background"]) == [OTHER_SESSION]
        assert doc["prompts"] == 1
        assert doc["received"]["hash"] == "h1"
        assert (doc["turn"], doc["turn_since"], doc["waiting"]) == ("running", NOW, None)
        assert doc["blocked"]["rules"] == ["pipeline.complete"]

    def test_the_last_held_sender_leaves_no_ledger(self, attention):
        attention.background_started(HOST, AGENT_ID, "agent")
        attention.handed_back(HOST, AGENT_ID)
        assert on_disk(attention)["background"] is None

    def test_an_unknown_sender_is_the_persons_prompt_and_closes_nothing(self, attention):
        attention.prompt(HOST)
        attention.background_started(HOST, AGENT_ID, "agent")
        attention.refused(HOST, ["pipeline.complete"])
        attention.handed_back(HOST, OTHER_SESSION, received="h2")
        doc = on_disk(attention)
        assert list(doc["background"]) == [AGENT_ID]
        assert doc["prompts"] == 2 and doc["prompted"] == NOW
        assert doc["received"] == {"kind": "message", "hash": "h2", "at": NOW}
        assert doc["blocked"] is None

    def test_no_record_yet_is_an_unknown_sender(self, attention):
        attention.handed_back(HOST, AGENT_ID, pid_source=lambda current: 4242)
        doc = on_disk(attention)
        assert doc["prompts"] == 1 and doc["pid"] == 4242


# -- the hooks, end to end -------------------------------------------------------------


class TestTheHooks:
    def start(self, governed) -> dict:
        base = {"session_id": HOST}
        hook("user-prompt-submit", {**base, "prompt": "review this in the background"})
        hook("post-tool-use", {**base, **launched_agent()})
        hook("stop", base)
        return base

    def test_a_held_sender_closes_and_is_not_counted(self, governed):
        base = self.start(governed)
        hook("user-prompt-submit", {**base, "prompt": hand_back()})
        doc = json.loads(sidecar(governed).read_text())
        assert (doc["background"], doc["prompts"], doc["turn"]) == (None, 1, "running")

    def test_an_unknown_sender_is_counted_and_closes_nothing(self, governed):
        base = self.start(governed)
        hook("user-prompt-submit", {**base, "prompt": hand_back(OTHER_SESSION)})
        doc = json.loads(sidecar(governed).read_text())
        assert (list(doc["background"]), doc["prompts"]) == ([AGENT_ID], 2)

    @pytest.mark.parametrize("prompt", [
        "see: " + hand_back(), hand_back("../x"), RENDERED_PREAMBLE + hand_back()])
    def test_a_mention_or_a_malformed_id_is_counted(self, governed, prompt):
        base = self.start(governed)
        hook("user-prompt-submit", {**base, "prompt": prompt})
        doc = json.loads(sidecar(governed).read_text())
        assert (list(doc["background"]), doc["prompts"]) == ([AGENT_ID], 2)

    def test_a_failing_write_leaves_the_response_byte_identical(self, governed, monkeypatch):
        base = {"session_id": HOST}
        told = {**base, "prompt": hand_back()}
        healthy = hook("user-prompt-submit", told)

        def boom(*args, **kwargs):
            raise OSError("disk full")

        monkeypatch.setattr(AttentionStore, "handed_back", boom)
        assert hook("user-prompt-submit", told) == healthy


class TestTheSignalWrites:
    def test_every_signal_the_host_names_has_one_write(self):
        ops = {value for name, value in vars(cc).items()
               if name.startswith("ATTENTION_") and isinstance(value, str)}
        assert set(cli_main._signal_writes()) == ops

    def test_an_op_with_no_write_writes_nothing(self, tmp_path):
        records = AttentionStore(JsonStore(tmp_path))
        cli_main._apply_signal(records, HOST, None, AttentionSignal("unheard-of"))
        assert records.read(HOST) is None


# -- a landing carried by a background reviewer ends its window (ADR-031 D5) -----------


class Window:
    """The landed window's host facts, faked, over the real records.

    Each of the closer's sleeps is a moment of the host's life: ``moments``
    maps a sleep's number to what the host does then, through its real hooks.
    """

    def __init__(self, moments):
        self.moments = moments
        self.now = 0.0
        self.sleeps = 0
        self.status = "idle"
        self.alive = True
        self.terminated: list[int] = []
        self.closed: list[str] = []
        self.facts = launch.ProcessFacts(is_host=True, start="2026-11-26T10:00:00",
                                         tty="ttys009")

    def records(self):
        return [launch.HostProcessRecord(session_id=LANDING_HOST, pid=4242,
                                         start="2026-11-26T10:00:00", status=self.status)]

    def sleep(self, seconds):
        self.sleeps += 1
        self.now += seconds
        moment = self.moments.get(self.sleeps)
        if moment is not None:
            moment(self)

    def terminate(self, pid):
        self.terminated.append(pid)
        self.alive = False

    def close_tab(self, tty):
        self.closed.append(tty)
        return ("closed_tab", "")

    def seams(self) -> HostSeams:
        return HostSeams(records=self.records, facts=lambda pid: self.facts,
                         alive=lambda pid: self.alive, terminate=self.terminate,
                         in_terminal=lambda pid: True, close_tab=self.close_tab,
                         sleep=self.sleep, monotonic=lambda: self.now)


class TestALandingByABackgroundReviewer:
    def test_it_ends_its_window(
        self,
        landed_repo,  # noqa: F811
        monkeypatch,
        capsys,
        landing_closer,  # noqa: F811
    ):
        repo, closer = landed_repo, landing_closer
        base = {"session_id": LANDING_HOST}
        sid = merged(repo, monkeypatch)
        chain_current(repo, sid)

        # The person's prompt; the main turn launches the reviewer and stops.
        landing_hook("user-prompt-submit", {**base, "prompt": "review and land it"})
        landing_hook("post-tool-use", {**base, **launched_agent(
            tool_response={"isAsync": True, "status": "async_launched",
                           "agentId": REVIEWER, "description": "Review"})})
        landing_hook("stop", base)

        # The reviewer's shell call runs the teardown; its PostToolUse writes the carrier.
        command = f"cd {repo} && invariant session teardown --id {sid}"
        assert cli_main.main(["session", "teardown", "--id", sid]) == 0
        out = capsys.readouterr().out
        landing_hook("post-tool-use", {
            **base, "agent_id": REVIEWER, "agent_type": "compliance-reviewer",
            "tool_name": "Bash", "tool_input": {"command": command},
            "tool_response": {"stdout": out, "stderr": "", "interrupted": False}})
        landing = Context(cwd=repo).sessions.get(sid).final_landing
        assert landing["exit"] == "scheduled"
        assert (landing["background"], landing["carrier"]) == (
            [REVIEWER], {"kind": "task", "id": REVIEWER})
        order = closer["closer"].orders[0]

        def hands_back(window):
            landing_hook("user-prompt-submit", {**base, "prompt": hand_back(REVIEWER)})
            window.status = "busy"

        def relays_and_stops(window):
            landing_hook("stop", base)
            window.status = "idle"

        # The reviewer hands back and the main turn relays its report while the
        # hand-over waits for its successor (ADR-038 D2). Since ADR-031 D15 the
        # end waits on neither: it ends the window unless the person typed, and
        # the hand-back is not the person's prompt (BUG_164).
        window = Window({})
        hands_back(window)
        relays_and_stops(window)
        monkeypatch.setattr(host_close, "claude_code_seams", window.seams)
        from invariant.core.manifest import Manifest

        seams = host_close.window_seams(Manifest.locate(repo).state_root)
        outcome, lines = host_close.end_landed_window(order.pid, order.host, order.prompts,
                                                      seams)

        assert outcome == "ended", lines
        assert window.terminated == [4242] and window.closed == ["ttys009"]
        assert order.end is True and order.final is True

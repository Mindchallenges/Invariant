"""BUG_202, the guard: ``session.no_machine_wide_kill`` (DEC_ADR_042_D13).

The rule and the hook that delivers it. The commands are strings in a
payload: nothing is run, listed or signalled.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from invariant.core.manifest import MANIFEST_RELPATH, Level, Manifest
from invariant.core.rules import RuleContext, evaluate_event, get_rule

RULE = "session.no_machine_wide_kill"

#: What the agent ran on 2026-12-22, its user id aside.
INCIDENT = "pkill -f 'cat$' -U 501"


def manifest(root: Path, profile: str = "standard") -> Manifest:
    body = {"version": 1, "project": {"name": "demo"}, "enforcement": {"profile": profile}}
    return Manifest.from_raw(body, root=root, path=root / MANIFEST_RELPATH, env={})


def judged(root: Path, tool_input: dict, tool: str = "Bash"):
    """This rule's answer at the event, or ``None`` where it is not asked."""
    ctx = RuleContext(manifest=manifest(root), cwd=root,
                      payload={"tool_name": tool, "tool_input": tool_input})
    return next((v for v in evaluate_event("pre-tool-use", ctx) if v.rule_id == RULE), None)


@pytest.mark.parametrize("profile", ["loose", "standard", "strict"])
def test_it_blocks_in_every_profile_at_pre_tool_use(tmp_path, profile):
    assert manifest(tmp_path, profile).rule_level(RULE) is Level.BLOCK
    assert get_rule(RULE).events == ("pre-tool-use",)


def test_the_incident_is_refused_with_no_session(tmp_path):
    found = judged(tmp_path, {"command": INCIDENT})
    assert found is not None and found.blocks
    said = found.render()
    assert "'cat$', '-U' or '501'" in said
    assert "other sessions' windows" in said
    assert "echo $! >" in said and "pkill -P <pid>" in said
    assert "pgrep -fl" in said
    assert "the user is asked first" in said


@pytest.mark.parametrize("command", ["kill 123", "pgrep -f server", "git commit -m 'no pkill -f'"])
def test_a_kill_by_pid_a_listing_and_a_quoted_word_pass(tmp_path, command):
    found = judged(tmp_path, {"command": command})
    assert found is not None and found.verdict.ok and not found.verdict.skipped


@pytest.mark.parametrize("tool_input", [{}, {"command": ""}, {"command": ["pkill", "x"]},
                                        {"file_path": "pkill x"}])
def test_a_call_with_no_shell_command_is_not_judged(tmp_path, tool_input):
    found = judged(tmp_path, tool_input, tool="Edit")
    assert found is not None and found.verdict.skipped


def test_a_shell_call_of_any_tools_name_is_judged(tmp_path):
    """The rule reads the normalised command, never which tool a host calls its shell."""
    assert judged(tmp_path, {"command": "killall node"}, tool="shell").blocks


class TestTheHook:
    """The same through the host's own ``pre-tool-use``, as a session meets it."""

    @pytest.fixture
    def hook(self, tmp_path, monkeypatch):
        from invariant.cli.main import Context
        from invariant.hosts.claude_code import ClaudeCodeHost

        for name in ("INVARIANT_SESSION_ID", "INVARIANT_HOST_SESSION_ID", "INVARIANT_DISABLE"):
            monkeypatch.delenv(name, raising=False)
        path = tmp_path / MANIFEST_RELPATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("version: 1\nproject: {name: demo}\n", encoding="utf-8")

        def fire(command: str) -> dict:
            payload = {"session_id": "host-bug-202", "tool_name": "Bash",
                       "tool_input": {"command": command}}
            out = ClaudeCodeHost(tmp_path).handle(
                "pre-tool-use", json.dumps(payload),
                Context(cwd=tmp_path, host_session_id="host-bug-202"))
            return out.get("hookSpecificOutput") or {}

        return fire

    @pytest.mark.parametrize("command", [INCIDENT, "killall node", "kill $(pgrep -f server)"])
    def test_a_machine_wide_kill_is_denied(self, hook, command):
        answer = hook(command)
        assert answer.get("permissionDecision") == "deny"
        assert RULE in answer["permissionDecisionReason"]

    @pytest.mark.parametrize("command", ["kill 123", "pkill -P 123", "echo 'pkill node'"])
    def test_a_bounded_one_and_a_word_are_not(self, hook, command):
        assert "permissionDecision" not in hook(command)

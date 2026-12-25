"""ADR-045 increment 8: Claude Code says which tool is its own question tool, and
the hook refuses a call of it where a filed question can be shown."""

from __future__ import annotations

from test_oracle_scan import make_project, put_session

from invariant.cli.main import Context
from invariant.core.rules import question_tool_of
from invariant.hosts.claude_code import ClaudeCodeHost

ASKED = {"tool_name": "AskUserQuestion", "tool_input": {"questions": []}}


def decision(tmp_path, monkeypatch, shown: bool) -> dict:
    manifest = make_project(tmp_path, "Billing")
    put_session(manifest, id="s-1", name="ask", state="working", worktree=str(manifest.root))
    monkeypatch.chdir(manifest.root)
    ctx = Context(session_id="s-1")
    built = ctx.rule_context

    def with_the_page(payload=None, extra=None):
        found = built(payload=payload, extra=extra)
        found.question_tool = question_tool_of(ClaudeCodeHost, lambda: shown)
        return found

    monkeypatch.setattr(ctx, "rule_context", with_the_page)
    answer = ClaudeCodeHost(manifest.root, manifest=manifest)._pre_tool_use(dict(ASKED), ctx)
    return answer.get("hookSpecificOutput", {})


def test_the_tool_is_named():
    assert question_tool_of(ClaudeCodeHost, lambda: True).name == "AskUserQuestion"


def test_a_bare_question_is_refused_where_the_page_shows_one(tmp_path, monkeypatch):
    said = decision(tmp_path, monkeypatch, shown=True)
    assert said["permissionDecision"] == "deny"
    assert "invariant ask file" in said["permissionDecisionReason"]


def test_and_works_as_before_where_none_does(tmp_path, monkeypatch):
    assert decision(tmp_path, monkeypatch, shown=False).get("permissionDecision") != "deny"

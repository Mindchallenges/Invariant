"""ADR-045 increment 8: a prompt's context names the questions its session waits on."""

from __future__ import annotations

from dataclasses import replace

from test_oracle_scan import make_project, put_session
from test_questiondraft import question

from invariant.cli.main import Context
from invariant.core.questionstore import question_store
from invariant.hosts.claude_code import build_context


def test_a_prompt_names_what_is_open_and_what_is_answered_and_unread(tmp_path, monkeypatch):
    manifest = make_project(tmp_path, "Billing")
    put_session(manifest, id="s-1", name="one", state="working", worktree=str(manifest.root))
    monkeypatch.chdir(manifest.root)
    ctx = Context(session_id="s-1")
    assert "invariant ask wait" not in build_context(ctx)
    mine = replace(question(), project=str(manifest.state_root), session="s-1")
    question_store().create(mine, {})
    question_store().create(replace(mine, id="fedcba987654", session="s-2"), {})
    said = build_context(ctx)
    assert "is not answered yet: run invariant ask wait 0123456789ab" in said
    assert "fedcba987654" not in said
    question_store().change(mine.id, lambda one: replace(one, state="answered"))
    assert "is answered and you have not read it" in build_context(ctx)

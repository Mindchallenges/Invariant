"""Repro for BUG_173 — see the work-item entry (docs/backlog/BUG_173).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure marker; the assertion must then pass unchanged.

Observed (2026-11-29, still on main 2026-12-04): after a store project's
``store migrate --to repo`` move lands, ``git status --porcelain`` in the
project reads `` M invariant-docs/plan.rst``. Four tests in
tests/test_adr_014_migrate_to_repo.py fail on that one line.

Asserted, from the entry's Expected: "A completed store to repo move leaves
the working tree clean". The contract is docs/architecture/cli.rst,
``store migrate`` --to repo: the move "moves everything back", and
``session merge``'s landing renders the plan page again "as it stands once
the branch is merged"; nothing in either contract leaves an uncommitted
change behind.

The test asserts the symptom -- the working tree the person sees after the
move -- not the suspected cause (which render writes the page, and whether
it should commit it or skip it).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_adr_014_migrate import (
    commit_all,
    git,
    land,
    migrate,
    new_repo,
    run,
    run_json,
    walk,
)


@pytest.fixture(autouse=True)
def _git_identity(monkeypatch):
    """Commits the command makes in the store and the worktree need an author."""
    for key, value in (
        ("GIT_AUTHOR_NAME", "T"),
        ("GIT_AUTHOR_EMAIL", "t@example.invalid"),
        ("GIT_COMMITTER_NAME", "T"),
        ("GIT_COMMITTER_EMAIL", "t@example.invalid"),
    ):
        monkeypatch.setenv(key, value)


def test_BUG_173_a_completed_move_to_repo_leaves_the_working_tree_clean(
    tmp_path, monkeypatch, capsys
):
    repo = new_repo(tmp_path / "project")
    monkeypatch.chdir(repo)
    code, text = run(capsys, "init", "--home", "repo")
    assert code == 0, text
    commit_all(repo, "invariant init")
    assert git(repo, "status", "--porcelain") == ""

    # Into a store, landed.
    code, out = migrate(capsys)
    assert code == 0, out
    land(capsys, out["session"]["id"])

    # And back: walked in the move's worktree, merged from the main checkout.
    code, back = run_json(capsys, "store", "migrate", "--to", "repo")
    assert code == 0, back
    sid, worktree = back["session"]["id"], Path(back["worktree"])
    monkeypatch.chdir(worktree)
    walk(capsys, sid)
    monkeypatch.chdir(repo)
    code, text = run(capsys, "session", "merge", "--id", sid)
    assert code == 0, text

    # The symptom: the completed move leaves the working tree dirty.
    assert git(repo, "status", "--porcelain") == ""

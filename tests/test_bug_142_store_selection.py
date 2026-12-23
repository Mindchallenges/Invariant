"""BUG_142's fix: guideline selection reads the store files changed since the
session started (DEC_ADR_014_B142, user ruling 2026-11-21).

The reproducer (``tests/test_bug_142_repro.py``) proves an uncommitted work
item is selected; these pin the rest of the decision: the started sha the
store leg records, a committed store change, the fallback for a session that
recorded no sha, and an unreadable store giving no file filter.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from test_adr_014_docs_lock import run_json
from test_docs_onboarding import (  # noqa: F401 - fixtures are used by name
    SRC,
    git,
    init_store,
    interactive,
    run,
    toy,
    unrelated,
)

from invariant.core.manifest import Manifest
from invariant.core.rules import (
    RuleContext,
    _ChangedSet,
    _selection_scope,
    _store_since_start,
    _store_started_at,
    turn_guidelines,
)
from invariant.domains.session import Session, SessionDomain

SID = "bbbb2222"
RULE = "docs.items-carry-no-design"
#: The page the first bug goes to, in the folder a new project's backlog is.
BACKLOG = f"{SRC}/backlog/BUG_001.rst"

ITEM = """
.. bug:: A widget breaks on save
   :id: BUG_001
   :status: filed

   **Symptom:** saving a widget breaks it.
"""


def commit_all(root, like, message: str = "set up") -> None:
    """Commit everything in ``root`` under the toy repository's identity."""
    for key in ("user.email", "user.name"):
        git(root, "config", key, git(like, "config", key).strip())
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


@pytest.fixture
def started(unrelated, capsys, interactive):  # noqa: F811
    """A store project set up by ``init``, everything committed, a session
    started; returns the manifest."""
    interactive("not_now")
    code, text = init_store(capsys)
    assert code == 0, text
    manifest = Manifest.locate(unrelated)
    commit_all(manifest.store.root, unrelated)
    commit_all(unrelated, unrelated)
    code, text = run(capsys, "session", "start", "fix", "--id", SID)
    assert code == 0, text
    return manifest


def store_leg(manifest) -> dict:
    record = SessionDomain(manifest).require(SID)
    return next(leg for leg in record.legs if leg.get("kind") == "store")


def select(capsys) -> dict:
    code, out = run_json(
        capsys, "guidelines", "show", "--phase", "review", "--touched", "--id", SID
    )
    assert code == 0, out
    return out


def file_item(manifest) -> None:
    with (manifest.store.root / BACKLOG).open("a", encoding="utf-8") as handle:
        handle.write(ITEM)


def set_started(manifest, sha: str | None) -> None:
    domain = SessionDomain(manifest)
    record = domain.require(SID)
    for leg in record.legs:
        if leg.get("kind") == "store":
            if sha is None:
                leg.pop("started_at_sha", None)
            else:
                leg["started_at_sha"] = sha
    domain._save(record)


def test_the_store_leg_records_the_stores_head_at_start(started):
    head = git(started.store.root, "rev-parse", "HEAD")
    leg = store_leg(started)
    assert leg["started_at_sha"] == head
    assert leg["lock_spans"] == []


def test_a_committed_work_item_is_selected(started, capsys):
    file_item(started)
    commit_all(started.store.root, started.root, "file BUG_001")
    out = select(capsys)
    assert BACKLOG in out["files"], out
    assert RULE in out["rules"], out


def test_nothing_changed_in_the_store_selects_nothing_there(started, capsys):
    (started.root / "alpha" / "mod.py").write_text("x = 2\n", encoding="utf-8")
    out = select(capsys)
    assert out["files"] == ["alpha/mod.py"], out
    assert RULE not in out["rules"], out


def test_a_session_with_no_started_sha_reads_only_the_uncommitted_store(
    started, capsys
):
    set_started(started, None)
    file_item(started)
    commit_all(started.store.root, started.root, "file BUG_001")
    (started.root / "alpha" / "mod.py").write_text("x = 2\n", encoding="utf-8")
    out = select(capsys)
    # Committed before the fix reached the session: the store's history is
    # never read as the session's.
    assert BACKLOG not in out["files"], out
    assert RULE not in out["rules"], out
    file_item(started)
    out = select(capsys)
    assert BACKLOG in out["files"], out
    assert RULE in out["rules"], out


def test_an_unreadable_store_history_leaves_no_file_filter(started, capsys):
    set_started(started, "0" * 40)
    (started.root / "alpha" / "mod.py").write_text("x = 2\n", encoding="utf-8")
    out = select(capsys)
    assert out["files"] == [], out
    assert RULE in out["rules"], out


def test_the_turn_index_says_an_unreadable_store_leaves_the_scope_unknown(
    started, capsys
):
    set_started(started, "0" * 40)
    run(capsys, "pipeline", "start", "--task", "fix", "--id", SID)
    session = SessionDomain(started).require(SID).to_dict()
    ctx = RuleContext(
        manifest=started, cwd=started.root, session=session,
        pipeline={"state": "fixing", "methodology": "bugfix"},
    )
    index = turn_guidelines(started, lambda: ctx)
    assert index is not None and index.problem is None, index
    assert index.scope_unknown
    assert index.files == ()


def test_an_in_repo_session_records_no_store_leg(tmp_path):
    session = Session(id="cccc3333", name="x-cccc3333", base="main")
    domain = SimpleNamespace(manifest=SimpleNamespace(store=None))
    SessionDomain._record_store_start(domain, session)
    assert session.legs == []


def test_a_store_with_no_commit_records_no_started_sha(tmp_path):
    root = tmp_path / "store"
    root.mkdir()
    git(root, "init", "-q")
    session = Session(id="dddd4444", name="x-dddd4444", base="main")
    manifest = SimpleNamespace(store=SimpleNamespace(root=root))
    domain = SimpleNamespace(manifest=manifest)
    domain._store_leg = lambda record: SessionDomain._store_leg(domain, record)
    SessionDomain._record_store_start(domain, session)
    assert session.legs == []


def test_an_unreadable_repository_leg_with_nothing_to_show_is_no_filter(started):
    session = SessionDomain(started).require(SID).to_dict()
    ctx = RuleContext(manifest=started, cwd=started.root, session=session)
    unread = _ChangedSet(paths=(), answerable=False, base="")
    assert _selection_scope(ctx, unread) == ((), True)


def test_an_in_repo_project_has_no_store_part():
    ctx = SimpleNamespace(manifest=SimpleNamespace(store=None), session=None)
    found = _store_since_start(ctx)
    assert found.paths == () and found.answerable


def test_a_session_with_no_store_leg_has_no_started_sha():
    assert _store_started_at(None) == ""
    assert _store_started_at({"legs": [{"kind": "repo"}, "junk"]}) == ""

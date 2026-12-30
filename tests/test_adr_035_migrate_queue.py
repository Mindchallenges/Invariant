"""ADR-035 increments 3 and 4: ``store migrate --to store --records queue``
(D10, D11) and the carry at its merge (D7, D10).

A toy in-repo project, written by ``invariant init --home repo`` with a
committed queue, moves its queue alone into a data store. The plan comes
first and refuses, naming each reason, with nothing written. The store leg
lands at once: a store with no remote whose ``invariant.yaml`` lists the
repository with an empty block, its privacy hooks installed and the file
committed, the user level linked. The repository leg is a commit on a parked
chore-lane session that carries exactly the key, the two deletions and the
index line. Until the merge the main checkout still reads its own queue.

Increment 4: ``session merge`` carries the queue under the queue's lock, the
history from the base and the working bytes, checks the copy, discards the
main checkout's working changes and fast-forwards. A failure at steps 1 to 4
puts the store back and refuses the merge naming the step; a retry after a
failed fast-forward carries again over an equal copy; a writer that waited out
the landing writes in the store.

Every host and path here is synthetic; INVARIANT_HOME is the suite's
temporary home (conftest).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import queue as queue_record
from invariant.core import storemigrate
from invariant.core.home import invariant_home, user_config_path
from invariant.core.manifest import Manifest
from invariant.core.queue import Entry, Queue, queue_path, write_queue

TOY = "host.example/team/toy"
QUEUE = "docs/queue.json"
PAGE = "invariant-docs/plan.rst"
INDEX = "invariant-docs/index.rst"
OWN = ".claude/invariant.yaml"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def run(capsys, *argv) -> tuple[int, str]:
    capsys.readouterr()
    code = main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def run_json(capsys, *argv) -> tuple[int, dict]:
    code, text = run(capsys, *argv, "--json")
    try:
        return code, json.loads(text)
    except json.JSONDecodeError:
        raise AssertionError(text) from None


@pytest.fixture(autouse=True)
def _git_identity(monkeypatch):
    for key, value in (
        ("GIT_AUTHOR_NAME", "T"),
        ("GIT_AUTHOR_EMAIL", "t@example.invalid"),
        ("GIT_COMMITTER_NAME", "T"),
        ("GIT_COMMITTER_EMAIL", "t@example.invalid"),
    ):
        monkeypatch.setenv(key, value)


def new_repo(root: Path, origin: str | None = f"https://{TOY}.git") -> Path:
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / "app.py").write_text("def f():\n    return 1\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    if origin:
        git(root, "remote", "add", "origin", origin)
    return root


def commit_all(repo: Path, message: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


def a_queue() -> Queue:
    return Queue(
        entries=[Entry(id="Q1", ref="label one", state="queued")], next=2,
    )


@pytest.fixture
def toy(tmp_path, monkeypatch, capsys) -> Path:
    """A toy in-repo project with its starter docs, plan page and a queue,
    all committed."""
    repo = new_repo(tmp_path / "toy")
    monkeypatch.chdir(repo)
    code, text = run(capsys, "init", "--home", "repo")
    assert code == 0, text
    write_queue(repo / QUEUE, a_queue())
    commit_all(repo, "invariant init, and a queue")
    return repo


def snapshot(repo: Path) -> dict:
    """Everything a refusal must leave as it was."""
    user = user_config_path()
    stores = invariant_home() / "stores"
    state = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    sessions = state / "invariant" / "state" / "sessions"
    return {
        "head": git(repo, "rev-parse", "HEAD"),
        "status": git(repo, "status", "--porcelain"),
        "branches": git(repo, "branch", "--list"),
        "user": user.read_text() if user.is_file() else None,
        "stores": sorted(p.name for p in stores.iterdir()) if stores.is_dir() else [],
        "sessions": sorted(p.name for p in sessions.iterdir()) if sessions.is_dir() else [],
        "marker": (state / "invariant" / "state" / storemigrate.MARKER).exists(),
    }


def migrate(capsys, *extra) -> tuple[int, dict]:
    return run_json(capsys, "store", "migrate", "--to", "store", "--records", "queue", *extra)


def refused(capsys, repo: Path, *extra, records: str = "queue") -> str:
    before = snapshot(repo)
    code, text = run(capsys, "store", "migrate", "--to", "store", "--records", records, *extra)
    assert code == 2, text
    assert "nothing was written" in text, text
    assert snapshot(repo) == before
    return text


def a_store(path: Path, body: dict, *, comment: str = "") -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    (path / "invariant.yaml").write_text(comment + yaml.safe_dump(body), encoding="utf-8")
    commit_all(path, "a store")
    return path


def link(store: Path) -> None:
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump({"version": 1, "repos": {TOY: {"store": str(store)}}}), encoding="utf-8"
    )


def changed_in(repo: Path, sha: str) -> dict[str, str]:
    out = git(repo, "show", "--format=", "--name-status", sha)
    return {line.split("\t")[1]: line.split("\t")[0] for line in out.splitlines()}


def diff_lines(repo: Path, sha: str, rel: str) -> list[str]:
    out = git(repo, "show", "--format=", "--unified=0", sha, "--", rel)
    return [
        line for line in out.splitlines()
        if line[:1] in "+-" and not line.startswith(("+++", "---"))
    ]


# -- the move -----------------------------------------------------------------


def test_the_move_writes_the_store_leg_and_commits_the_repository_leg(toy, capsys):
    before_queue = (toy / QUEUE).read_text()
    code, out = migrate(capsys)
    assert code == 0, out
    store = Path(out["store"])
    assert store == (invariant_home() / "stores" / "toy").resolve()
    assert out["created"] is True and out["remote"] is False

    # The store: no remote, the identity listed with {}, hooks, committed.
    assert git(store, "remote") == ""
    body = yaml.safe_load((store / "invariant.yaml").read_text())
    assert body == {"version": 1, "store": {"repos": {TOY: {}}}}
    assert git(store, "status", "--porcelain") == ""
    assert git(store, "ls-files").splitlines() == ["invariant.yaml"]
    assert len(git(store, "log", "--format=%H").splitlines()) == 1
    hooks = Path(git(store, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    for name in ("pre-commit", "commit-msg"):
        assert (hooks / "invariant" / "hooks" / name).is_file(), name
    user = yaml.safe_load(user_config_path().read_text())
    assert Path(user["repos"][TOY]["store"]).expanduser().resolve() == store
    assert not (store / QUEUE).exists()

    # The repository leg: exactly the key, the deletions and the index line.
    worktree = Path(out["worktree"])
    sha = out["repo_commit"]
    assert git(worktree, "rev-parse", "HEAD") == sha
    assert git(worktree, "rev-parse", "HEAD~1") == git(toy, "rev-parse", "HEAD")
    assert changed_in(worktree, sha) == {OWN: "M", QUEUE: "D", PAGE: "D", INDEX: "M"}
    assert diff_lines(worktree, sha, OWN) == ["+records:", "+  queue: store"]
    assert diff_lines(worktree, sha, INDEX) == ["-   plan"]
    assert out["deleted"] == [QUEUE, PAGE]
    assert out["index"] == INDEX and out["index_named"] is None
    session = json.loads(
        (Path(git(toy, "rev-parse", "--path-format=absolute", "--git-common-dir"))
         / "invariant" / "state" / "sessions" / f"{out['session']['id']}.json").read_text()
    )
    assert session["migrate"]["records"] == ["queue"]
    assert session["state"] == "isolated" and session["host_ended"] is True
    assert out["landing"]["store"] == git(store, "rev-parse", "HEAD")

    # Until the merge, the main checkout still reads its own queue.
    assert git(toy, "status", "--porcelain") == ""
    main_manifest = Manifest.locate(toy)
    assert main_manifest.get("records.queue") == "repo"
    assert queue_path(main_manifest) == toy / QUEUE
    assert (toy / QUEUE).read_text() == before_queue
    code, text = run(capsys, "queue", "list")
    assert code == 0 and "Q1" in text, text

    # The session's worktree reads the data store already.
    wt_manifest = Manifest.locate(worktree)
    assert wt_manifest.get("records.queue") == "store"
    assert wt_manifest.data_store is not None
    assert Path(wt_manifest.data_store.root).resolve() == store


def test_the_repository_leg_keeps_each_edited_file_s_trailing_bytes(toy, capsys):
    """ADR-035 increment 5: the move's index edit once dropped the docs index's
    last newline, because the plan read the file stripped. An index with a
    toctree after ``plan`` and an own level whose ``records`` block is not the
    file's end keep every byte outside the edited lines."""
    index = toy / INDEX
    index.write_text(
        index.read_text() + "\n.. toctree::\n   :caption: Audits\n\n   audit\n",
        encoding="utf-8",
    )
    own = toy / OWN
    own.write_text(own.read_text() + "records:\n  backlog: repo\n\n", encoding="utf-8")
    commit_all(toy, "an audits toctree, and a records block")
    code, out = migrate(capsys)
    assert code == 0, out
    worktree, sha = Path(out["worktree"]), out["repo_commit"]
    shown = subprocess.run(
        ["git", "show", f"{sha}:{INDEX}"], cwd=worktree, check=True, capture_output=True
    ).stdout
    assert shown.endswith(b"   audit\n"), shown[-40:]
    assert b"   plan\n" not in shown
    shown = subprocess.run(
        ["git", "show", f"{sha}:{OWN}"], cwd=worktree, check=True, capture_output=True
    ).stdout
    assert shown.endswith(b"records:\n  queue: store\n  backlog: repo\n\n"), shown[-60:]
    assert diff_lines(worktree, sha, OWN) == ["+  queue: store"]


def test_a_head_blob_that_is_not_text_reads_as_unreadable(toy):
    (toy / OWN).write_bytes(b"\xff\xfe not text\n")
    commit_all(toy, "an own level that is not text")
    assert storemigrate._text_at(toy, "HEAD", OWN) is None
    assert storemigrate._text_at(toy, "HEAD", "no/such/file") is None


def test_the_output_says_the_queue_lives_on_this_machine_only(toy, capsys):
    code, text = run(capsys, "store", "migrate", "--to", "store", "--records", "queue")
    assert code == 0, text
    assert "THIS MACHINE ONLY" in text
    assert "session resume" in text and "carries the queue" in text
    assert "increment 4" not in text
    assert "session <" not in text and "session (" not in text


def test_working_changes_to_the_queue_and_page_are_not_refused(toy, capsys):
    queue = a_queue()
    queue.entries.append(Entry(id="Q2", ref="label two", state="queued"))
    queue.next = 3
    write_queue(toy / QUEUE, queue)
    (toy / PAGE).write_text((toy / PAGE).read_text() + "\n", encoding="utf-8")
    code, out = migrate(capsys)
    assert code == 0, out
    assert "Q2" in (toy / QUEUE).read_text()
    assert sorted(git(toy, "status", "--porcelain").split()) == sorted(
        ["M", QUEUE, "M", PAGE]
    )


def test_a_dry_run_prints_the_plan_and_writes_nothing(toy, capsys):
    before = snapshot(toy)
    code, text = run(
        capsys, "store", "migrate", "--to", "store", "--records", "queue", "--dry-run"
    )
    assert code == 0, text
    assert "nothing was written" in text and "would" in text
    assert QUEUE in text and PAGE in text and INDEX in text
    assert snapshot(toy) == before
    code, out = migrate(capsys, "--dry-run")
    assert code == 0, out
    assert out["dry_run"] is True and out["session"] is None
    assert snapshot(toy) == before


def test_a_second_run_where_the_queue_is_already_in_a_data_store_exits_0(
    toy, tmp_path, capsys
):
    store = a_store(tmp_path / "data", {"version": 1, "store": {"repos": {TOY: {}}}})
    link(store)
    own = toy / OWN
    own.write_text(own.read_text() + "records:\n  queue: store\n", encoding="utf-8")
    commit_all(toy, "the queue in a data store")
    before = snapshot(toy)
    code, out = migrate(capsys)
    assert code == 0, out
    assert out["already"] is True and Path(out["store"]).resolve() == store.resolve()
    code, text = run(capsys, "store", "migrate", "--to", "store", "--records", "queue")
    assert code == 0 and "already in a data store" in text, text
    assert snapshot(toy) == before

    user_config_path().unlink()
    code, text = run(capsys, "store", "migrate", "--to", "store", "--records", "queue")
    assert code == 0 and "not on this machine" in text, text


def test_an_existing_store_gains_the_empty_block(toy, tmp_path, capsys):
    store = a_store(
        tmp_path / "shared", {"version": 1, "store": {"repos": {"host.example/x/y": {}}}}
    )
    code, out = migrate(capsys, "--store", str(store))
    assert code == 0, out
    assert out["created"] is False
    body = yaml.safe_load((store / "invariant.yaml").read_text())
    assert body["store"]["repos"] == {"host.example/x/y": {}, TOY: {}}
    assert git(store, "status", "--porcelain") == ""
    assert len(git(store, "log", "--format=%H").splitlines()) == 2


def test_a_linked_store_listing_the_identity_empty_is_written_nothing(toy, tmp_path, capsys):
    store = a_store(tmp_path / "ready", {"version": 1, "store": {"repos": {TOY: {}}}})
    link(store)
    head = git(store, "rev-parse", "HEAD")
    code, out = migrate(capsys)
    assert code == 0, out
    assert Path(out["store"]) == store.resolve() and out["store_commit"] is None
    assert git(store, "rev-parse", "HEAD") == head


def test_a_store_with_a_remote_is_not_said_to_be_this_machine_only(toy, tmp_path, capsys):
    store = a_store(tmp_path / "remoted", {"version": 1, "store": {"repos": {TOY: {}}}})
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(store, "remote", "add", "origin", str(remote))
    git(store, "push", "-q", "-u", "origin", "main")
    code, text = run(
        capsys, "store", "migrate", "--to", "store", "--records", "queue", "--store", str(store)
    )
    assert code == 0, text
    assert "THIS MACHINE ONLY" not in text and str(remote) in text


def test_an_index_listing_the_page_otherwise_is_named_not_edited(toy, capsys):
    index = toy / INDEX
    index.write_text(index.read_text().replace("   plan\n", "   ./plan\n"), encoding="utf-8")
    commit_all(toy, "the index spells plan its own way")
    code, out = migrate(capsys)
    assert code == 0, out
    assert out["index"] is None and out["index_named"] == INDEX
    assert changed_in(Path(out["worktree"]), out["repo_commit"]) == {
        OWN: "M", QUEUE: "D", PAGE: "D"
    }


def test_a_project_without_a_sphinx_page_deletes_the_queue_alone(tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "plain")
    (repo / ".claude").mkdir()
    (repo / OWN).write_text("version: 1\nproject:\n  name: plain\n", encoding="utf-8")
    write_queue(repo / QUEUE, a_queue())
    commit_all(repo, "a plain project")
    monkeypatch.chdir(repo)
    code, out = migrate(capsys)
    assert code == 0, out
    assert out["deleted"] == [QUEUE] and out["index"] is None
    assert changed_in(Path(out["worktree"]), out["repo_commit"]) == {OWN: "M", QUEUE: "D"}


def test_a_project_without_an_identity_gets_a_local_one(tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "local", origin=None)
    (repo / ".claude").mkdir()
    (repo / OWN).write_text("version: 1\n", encoding="utf-8")
    write_queue(repo / QUEUE, a_queue())
    commit_all(repo, "local")
    monkeypatch.chdir(repo)
    code, out = migrate(capsys)
    assert code == 0, out
    local = git(repo, "config", "--local", "invariant.id")
    assert out["identity"] == local
    body = yaml.safe_load((Path(out["store"]) / "invariant.yaml").read_text())
    assert body["store"]["repos"] == {local: {}}


# -- until the merge ------------------------------------------------------------


def test_a_second_run_while_the_move_is_under_way_is_refused(toy, capsys):
    code, out = migrate(capsys)
    assert code == 0, out
    text = refused(capsys, toy)
    assert "already moving this project" in text and out["session"]["id"] in text


def test_the_pending_data_store_is_no_second_home(toy, capsys):
    code, out = migrate(capsys)
    assert code == 0, out
    assert cli_main._second_home(Manifest.locate(toy)) is None


# -- the refusals -----------------------------------------------------------------


def test_refused_below_the_top_level(toy, monkeypatch, capsys):
    (toy / "pkg").mkdir()
    monkeypatch.chdir(toy / "pkg")
    assert "top level" in refused(capsys, toy)


def test_refused_outside_a_project(tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "bare")
    monkeypatch.chdir(repo)
    assert "no project" in refused(capsys, repo)


def test_refused_from_a_linked_worktree(toy, tmp_path, monkeypatch, capsys):
    worktree = tmp_path / "wt"
    git(toy, "worktree", "add", "-q", str(worktree), "-b", "elsewhere")
    monkeypatch.chdir(worktree)
    assert "main checkout" in refused(capsys, toy)


def test_refused_for_a_record_outside_the_table(toy, capsys):
    text = refused(capsys, toy, records="docs")
    assert "DATA_STORE_RECORDS" in text and "docs" in text


def test_refused_with_the_own_level_changed_or_not_committed(toy, tmp_path, monkeypatch,
                                                             capsys):
    own = toy / OWN
    own.write_text(own.read_text() + "\n# mine\n", encoding="utf-8")
    text = refused(capsys, toy)
    assert OWN in text and "uncommitted" in text

    fresh = new_repo(tmp_path / "fresh", "https://host.example/team/fresh.git")
    (fresh / ".claude").mkdir()
    (fresh / OWN).write_text("version: 1\n", encoding="utf-8")
    write_queue(fresh / QUEUE, a_queue())
    git(fresh, "add", QUEUE)
    git(fresh, "commit", "-qm", "the queue alone")
    monkeypatch.chdir(fresh)
    assert "not committed" in refused(capsys, fresh)


def test_refused_with_the_queue_file_absent(toy, capsys):
    git(toy, "rm", "-q", QUEUE)
    git(toy, "commit", "-qm", "no queue")
    assert "is absent" in refused(capsys, toy)


def test_refused_with_a_flow_style_records_block(toy, capsys):
    own = toy / OWN
    own.write_text(own.read_text() + "records: {backlog: repo}\n", encoding="utf-8")
    commit_all(toy, "flow records")
    text = refused(capsys, toy)
    assert "line edit" in text and "queue: store" in text


def test_refused_into_a_store_listing_the_repository_with_settings(toy, tmp_path, capsys):
    store = a_store(
        tmp_path / "home",
        {"version": 1, "store": {"repos": {TOY: {"records": {"docs": "store"}}}}},
    )
    text = refused(capsys, toy, "--store", str(store))
    assert "with settings" in text and "records" in text


def test_refused_into_a_home_store(toy, tmp_path, capsys):
    named = a_store(
        tmp_path / "named",
        {"version": 1, "project": {"name": "x"}, "store": {"repos": {TOY: {}}}},
    )
    text = refused(capsys, toy, "--store", str(named))
    assert "home store" in text and "names a project" in text
    other = a_store(
        tmp_path / "other",
        {"version": 1, "store": {"repos": {"host.example/x/y": {"paths": {"docs": "d"}}}}},
    )
    text = refused(capsys, toy, "--store", str(other))
    assert "home store" in text and "host.example/x/y" in text


def test_refused_when_linked_to_another_store(toy, tmp_path, capsys):
    mine = a_store(tmp_path / "mine", {"version": 1, "store": {"repos": {TOY: {}}}})
    link(mine)
    other = tmp_path / "elsewhere"
    text = refused(capsys, toy, "--store", str(other))
    assert "already linked" in text and str(mine.resolve()) in text


def test_refused_when_the_default_store_already_lists_the_repository(toy, capsys):
    a_store(invariant_home() / "stores" / "toy", {"version": 1, "store": {"repos": {TOY: {}}}})
    text = refused(capsys, toy)
    assert "store link" in text and "--store" in text


def test_refused_into_a_store_whose_file_holds_comments_or_changes(toy, tmp_path, capsys):
    store = a_store(
        tmp_path / "commented",
        {"version": 1, "store": {"repos": {"host.example/x/y": {}}}},
        comment="# ours\n",
    )
    assert "comment" in refused(capsys, toy, "--store", str(store))
    dirty = a_store(
        tmp_path / "dirty", {"version": 1, "store": {"repos": {"host.example/x/y": {}}}}
    )
    (dirty / "invariant.yaml").write_text(
        (dirty / "invariant.yaml").read_text() + "\n", encoding="utf-8"
    )
    assert "uncommitted" in refused(capsys, toy, "--store", str(dirty))


def test_refused_into_a_folder_that_is_no_store(toy, tmp_path, capsys):
    junk = tmp_path / "junk"
    junk.mkdir()
    (junk / "file.txt").write_text("x\n", encoding="utf-8")
    assert "no store" in refused(capsys, toy, "--store", str(junk))


def test_refused_while_the_store_is_behind_its_remote(toy, tmp_path, capsys):
    store = a_store(tmp_path / "synced", {"version": 1, "store": {"repos": {TOY: {}}}})
    remote = tmp_path / "remote.git"
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(store, "remote", "add", "origin", str(remote))
    git(store, "push", "-q", "-u", "origin", "main")
    colleague = tmp_path / "colleague"
    git(tmp_path, "clone", "-q", str(remote), str(colleague))
    (colleague / "note.txt").write_text("theirs\n", encoding="utf-8")
    commit_all(colleague, "theirs")
    git(colleague, "push", "-q", "origin", "main")
    text = refused(capsys, toy, "--store", str(store))
    assert "behind" in text and "invariant store pull" in text


def test_refused_over_an_unmarked_plan_page_in_the_store(toy, tmp_path, capsys):
    store = a_store(tmp_path / "paged", {"version": 1, "store": {"repos": {TOY: {}}}})
    (store / "docs").mkdir()
    (store / "docs/plan.rst").write_text("Mine\n====\n", encoding="utf-8")
    commit_all(store, "a page by hand")
    assert "managed marker" in refused(capsys, toy, "--store", str(store))


def test_a_marked_plan_page_in_the_store_is_accepted(toy, tmp_path, capsys):
    store = a_store(tmp_path / "paged", {"version": 1, "store": {"repos": {TOY: {}}}})
    (store / "docs").mkdir()
    (store / "docs/plan.rst").write_text((toy / PAGE).read_text(), encoding="utf-8")
    commit_all(store, "a rendered page")
    code, out = migrate(capsys, "--store", str(store))
    assert code == 0, out


def test_refused_in_a_store_project_naming_idea_053(tmp_path, monkeypatch, capsys):
    repo = new_repo(tmp_path / "linked", "https://host.example/team/linked.git")
    monkeypatch.chdir(repo)
    code, text = run(capsys, "store", "init")
    assert code == 0, text
    text = refused(capsys, repo)
    assert "IDEA_053" in text and "already in store linked" in text


def test_the_reverse_move_and_a_whole_move_dry_run_are_refused(toy, capsys):
    before = snapshot(toy)
    code, text = run(capsys, "store", "migrate", "--to", "repo", "--records", "queue")
    assert code == 2, text
    assert "DEC_ADR_035_D17" in text and "IDEA_080" in text and "nothing was written" in text
    code, text = run(capsys, "store", "migrate", "--to", "store", "--dry-run")
    assert code == 2, text
    assert "--dry-run" in text and "--records queue" in text
    assert snapshot(toy) == before


# -- the pieces -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("version: 1\n", "version: 1\nrecords:\n  queue: store\n"),
        ("version: 1", "version: 1\nrecords:\n  queue: store\n"),
        ("", "records:\n  queue: store\n"),
        (
            "version: 1\nrecords:\n  backlog: repo\nitems: {}\n",
            "version: 1\nrecords:\n  queue: store\n  backlog: repo\nitems: {}\n",
        ),
        (
            "records:  # where\n    queue: repo  # was\n    docs: repo\n",
            "records:  # where\n    queue: store\n    docs: repo\n",
        ),
        ("records:\nversion: 1\n", "records:\n  queue: store\nversion: 1\n"),
    ],
)
def test_with_record_location_edits_one_line(text, expected):
    assert storemigrate.with_record_location(text, "queue", "store") == expected


@pytest.mark.parametrize(
    "text",
    ["records: {backlog: repo}\n", "- a list\n", "records: repo\n", "a: [\n",
     "records:\n  backlog: repo\nrecords:\n  docs: repo\n"],
)
def test_with_record_location_refuses_what_a_line_edit_cannot_do(text):
    assert storemigrate.with_record_location(text, "queue", "store") is None


def test_without_starter_plan_takes_the_line_or_its_toctree():
    shared = ".. toctree::\n   :maxdepth: 2\n\n   overview\n   plan\n"
    assert storemigrate.without_starter_plan(shared) == (
        ".. toctree::\n   :maxdepth: 2\n\n   overview\n"
    )
    alone = (
        "Title\n=====\n\n.. toctree::\n   :caption: Plan\n\n   plan\n\n"
        ".. toctree::\n   :caption: Audits\n\n   audit\n"
    )
    assert storemigrate.without_starter_plan(alone) == (
        "Title\n=====\n\n.. toctree::\n   :caption: Audits\n\n   audit\n"
    )
    last = "Title\n=====\n\n.. toctree::\n\n   plan\n"
    assert storemigrate.without_starter_plan(last) == "Title\n=====\n"
    assert storemigrate.without_starter_plan(".. toctree::\n\n   ./plan\n") is None
    assert storemigrate.without_starter_plan("Title\n=====\n\n   plan\n") is None


def test_lists_plan_reads_any_spelling():
    assert storemigrate.lists_plan(".. toctree::\n\n   ./plan\n")
    assert storemigrate.lists_plan("See :doc:`the plan </plan>`.\n")
    assert not storemigrate.lists_plan(".. toctree::\n\n   planning\n")


def test_the_plan_names_the_store_page_beside_the_queue(toy):
    plan = storemigrate.plan_queue_to_store(Manifest.locate(toy), toy, ["queue"])
    assert isinstance(plan, storemigrate.QueueToStorePlan)
    assert plan.store_page == "docs/plan.rst"
    assert plan.paths == sorted([OWN, QUEUE, PAGE, INDEX])
    plan.queue_rel = "queue.json"
    assert plan.store_page == queue_record.PLAN_PAGE


def test_an_untracked_plan_page_is_not_deleted(toy, capsys):
    git(toy, "rm", "-q", "--cached", PAGE)
    (toy / ".git/info/exclude").write_text(PAGE + "\n", encoding="utf-8")
    git(toy, "commit", "-qm", "the page untracked")
    code, out = migrate(capsys)
    assert code == 0, out
    assert out["deleted"] == [QUEUE]
    assert PAGE not in changed_in(Path(out["worktree"]), out["repo_commit"])


def test_a_move_that_stops_part_way_names_what_it_did(toy, capsys, monkeypatch):
    from invariant.core.errors import StateError

    def refuse(plan, worktree):
        raise StateError("git refused the commit")

    monkeypatch.setattr(storemigrate, "remove_queue_from_repo", refuse)
    code, text = run(capsys, "store", "migrate", "--to", "store", "--records", "queue")
    assert code != 0, text
    assert "git refused the commit" in text and "stopped part way" in text
    assert "created the data store" in text and "registered the parked session" in text


# -- the carry at the merge (increment 4) ----------------------------------------

STORE_PAGE = "docs/plan.rst"


def state_root(repo: Path) -> Path:
    common = Path(git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    return common / "invariant" / "state"


def session_record(repo: Path, sid: str) -> dict:
    return json.loads((state_root(repo) / "sessions" / f"{sid}.json").read_text())


def reviewed(capsys, sid: str) -> None:
    for state in ("working", "reviewed"):
        code, text = run(
            capsys, "session", "transition", state, "--id", sid,
            "--force", "--reason", "test fixture",
        )
        assert code == 0, text


def merge(capsys, sid: str) -> tuple[int, str]:
    return run(capsys, "session", "merge", "--id", sid, "--force")


def rich_queue() -> Queue:
    """A queue with every part the carry must keep: states, next, mirrored and
    keys this build does not know, at the top and on an entry."""
    queue = queue_record.parse(
        {
            "version": 1,
            "next": 9,
            "mirrored": ["IDEA_1"],
            "a_later_key": {"kept": True},
            "entries": [
                {"id": "Q1", "ref": "label one", "state": "done"},
                {"id": "Q2", "ref": "label two", "state": "queued", "later": [1, 2]},
                {"id": "Q3", "ref": "label three", "state": "failed", "reason": "r"},
            ],
        }
    )
    return queue


def subjects(repo: Path, *paths: str) -> list[str]:
    return git(repo, "log", "--format=%s", "--", *paths).splitlines()


@pytest.fixture
def moving(toy, capsys):
    """The toy with committed and working queue changes, its move started and
    its session reviewed: ``(repo, out)``."""
    queue = a_queue()
    queue.entries.append(Entry(id="Q2", ref="label two", state="queued"))
    queue.next = 3
    write_queue(toy / QUEUE, queue)
    commit_all(toy, "Queue: add Q2")
    code, out = migrate(capsys)
    assert code == 0, out
    # The chain goes on writing the main checkout's queue until the merge.
    write_queue(toy / QUEUE, rich_queue())
    (toy / PAGE).write_text((toy / PAGE).read_text() + "\n", encoding="utf-8")
    reviewed(capsys, out["session"]["id"])
    return toy, out


def test_the_merge_carries_the_queue_into_the_store(moving, capsys):
    toy, out = moving
    store = Path(out["store"])
    sid = out["session"]["id"]
    working = queue_record.read_queue(toy / QUEUE)
    raw = json.loads((toy / QUEUE).read_text())
    code, text = merge(capsys, sid)
    assert code == 0, text
    assert "carried the queue into data store" in text, text
    assert "the queue resolves from data store" in text, text

    # The store's queue is the main checkout's working queue, every part of it.
    carried = queue_record.read_queue(store / QUEUE)
    assert queue_record.queue_digest(carried) == queue_record.queue_digest(working)
    assert [(e.id, e.state) for e in carried.entries] == [
        (e.id, e.state) for e in working.entries
    ]
    assert carried.next == 9 and carried.mirrored == ["IDEA_1"]
    stored = json.loads((store / QUEUE).read_text())
    assert stored["a_later_key"] == raw["a_later_key"] == {"kept": True}
    assert stored["entries"][1]["later"] == [1, 2]

    # The original commits, then the working bytes, in the store's history.
    history = subjects(store, QUEUE)
    assert "Queue: add Q2" in history and "invariant init, and a queue" in history
    assert history[0] == "Queue: carried over at the move"
    assert git(store, "status", "--porcelain") == ""

    # The main checkout is clean and reads the store.
    assert git(toy, "status", "--porcelain") == ""
    assert not (toy / QUEUE).exists() and not (toy / PAGE).exists()
    manifest = Manifest.locate(toy)
    assert manifest.get("records.queue") == "store"
    assert queue_path(manifest) == store / QUEUE
    assert not (state_root(toy) / storemigrate.MARKER).exists()
    assert session_record(toy, sid)["migrate"]["finished"] is not None

    # The landing's page render ran in the store and was committed there.
    assert (store / STORE_PAGE).is_file()
    assert subjects(store, STORE_PAGE)[0] == "Queue: render"


def test_the_page_is_carried_only_where_the_store_keeps_it():
    """The page's history is carried only where it lies beside the queue, the
    store's page (D8); elsewhere the landing's render writes the store's."""
    assert storemigrate.carry_rels(QUEUE, [QUEUE, STORE_PAGE]) == [QUEUE, STORE_PAGE]
    assert storemigrate.carry_rels(QUEUE, [QUEUE, PAGE]) == [QUEUE]
    assert storemigrate.carry_rels(QUEUE, [QUEUE]) == [QUEUE]


def _failing(monkeypatch, step: int, toy: Path):
    """Make step ``step`` of the carry fail after it has written what it writes."""
    from invariant.core.errors import StateError

    if step == 1:
        real = storemigrate.transfer

        def transfer(*args, **kwargs):
            real(*args, **kwargs)
            raise StateError("injected at step 1")

        monkeypatch.setattr(storemigrate, "transfer", transfer)
    elif step == 2:
        monkeypatch.setattr(
            storemigrate, "commit_paths", lambda root, paths, message: "injected at step 2"
        )
    elif step == 3:
        monkeypatch.setattr(
            storemigrate, "queue_differences", lambda carried, working: ["injected at step 3"]
        )
    else:
        def discard(top, base, rels):
            # git stops part way: the queue's working change is gone, then it fails.
            subprocess.run(["git", "checkout", base, "--", rels[0]], cwd=top, check=True)
            raise StateError("injected at step 4")

        monkeypatch.setattr(storemigrate, "_discard", discard)


@pytest.mark.parametrize("step", [1, 2, 3, 4])
def test_a_failure_at_a_step_puts_the_store_back_and_refuses(moving, capsys, monkeypatch, step):
    toy, out = moving
    store = Path(out["store"])
    sid = out["session"]["id"]
    store_head = git(store, "rev-parse", "HEAD")
    head = git(toy, "rev-parse", "HEAD")
    working = (toy / QUEUE).read_bytes()
    page = (toy / PAGE).read_bytes()
    with monkeypatch.context() as patch:
        _failing(patch, step, toy)
        code, text = merge(capsys, sid)
    assert code == 2, text
    assert f"refused at step {step} of the queue's carry" in text, text
    assert f"injected at step {step}" in text and "nothing was merged" in text, text

    # The store is where it was: branch, index and the two files.
    assert git(store, "rev-parse", "HEAD") == store_head
    assert git(store, "status", "--porcelain") == ""
    assert not (store / QUEUE).exists()
    # The main checkout is where it was, its working bytes included.
    assert git(toy, "rev-parse", "HEAD") == head
    assert (toy / QUEUE).read_bytes() == working and (toy / PAGE).read_bytes() == page
    record = session_record(toy, sid)
    assert record["state"] == "reviewed"
    assert not (record.get("landing") or {}).get("failed")
    assert "carried" not in storemigrate.read_marker(state_root(toy))

    # Left to session merge again, which now carries.
    code, text = merge(capsys, sid)
    assert code == 0, text
    assert queue_record.read_queue(store / QUEUE).next == 9
    assert git(toy, "status", "--porcelain") == ""


def test_a_retry_after_a_failed_fast_forward_carries_over_an_equal_copy(moving, capsys):
    toy, out = moving
    store = Path(out["store"])
    sid = out["session"]["id"]
    worktree = Path(out["worktree"])
    # The base moves on, so the fast-forward (step 5) fails.
    (toy / "app.py").write_text("def f():\n    return 2\n", encoding="utf-8")
    git(toy, "add", "app.py")
    git(toy, "commit", "-qm", "the base moves on")
    code, text = merge(capsys, sid)
    assert code != 0, text
    assert "git merge --ff-only" in text, text
    carried = storemigrate.read_marker(state_root(toy))["carried"]
    assert carried["store"] == git(store, "rev-parse", "HEAD")
    # The working bytes step 4 discarded are back: the chain reads them still.
    assert queue_record.read_queue(toy / QUEUE).next == 9
    assert sorted(git(toy, "status", "--porcelain").split()) == sorted(
        ["M", QUEUE, "M", PAGE]
    )
    before = subjects(store)

    # The chain writes again; a Queue: commit lands on the base meanwhile.
    queue = rich_queue()
    queue.entries.append(Entry(id="Q9", ref="label nine", state="queued"))
    queue.next = 10
    write_queue(toy / QUEUE, queue)
    commit_all(toy, "Queue: add Q9")
    queue.entries[1].state = "started"
    write_queue(toy / QUEUE, queue)

    # The rebase keeps the deletion (D10, Rebases).
    rebase = subprocess.run(
        ["git", "rebase", "main"], cwd=worktree, capture_output=True, check=False
    )
    if rebase.returncode != 0:
        git(worktree, "rm", "-q", "--ignore-unmatch", QUEUE, PAGE)
        subprocess.run(
            ["git", "-c", "core.editor=true", "rebase", "--continue"],
            cwd=worktree, check=True, capture_output=True,
        )
    code, text = merge(capsys, sid)
    assert code == 0, text
    after = subjects(store)
    added = after[: len(after) - len(before)]
    assert "Queue: add Q9" in added
    assert after.count("Queue: add Q2") == 1 and after.count("Queue: add Q9") == 1
    stored = queue_record.read_queue(store / QUEUE)
    assert queue_record.queue_digest(stored) == queue_record.queue_digest(queue)
    assert git(toy, "status", "--porcelain") == ""


def test_a_carry_over_an_equal_copy_adds_no_commit(moving, capsys):
    toy, out = moving
    store = Path(out["store"])
    rels = [QUEUE, PAGE]
    first = storemigrate.carry_queue(toy, "main", store, QUEUE, rels)
    assert first.commits >= 2 and first.wrote == [QUEUE]
    assert git(toy, "status", "--porcelain") == ""
    # A failed fast-forward puts the working bytes back in the main checkout.
    storemigrate.restore_working(toy, first)
    assert queue_record.read_queue(toy / QUEUE).next == 9
    head = git(store, "rev-parse", "HEAD")
    again = storemigrate.carry_queue(
        toy, "main", store, QUEUE, rels, since=(first.base, first.store)
    )
    assert again.commits == 0 and again.wrote == []
    assert git(store, "rev-parse", "HEAD") == head
    # Since commits no longer on their branches: the whole history again.
    whole = storemigrate.carry_queue(toy, "main", store, QUEUE, rels, since=("0" * 40, head))
    assert whole.commits == first.commits


def test_step_1_refuses_off_the_base_and_over_a_dirty_store_copy(moving, capsys):
    toy, out = moving
    store = Path(out["store"])
    with pytest.raises(storemigrate.CarryRefused) as off:
        storemigrate.carry_queue(toy, "elsewhere", store, QUEUE, [QUEUE])
    assert off.value.step == 1 and "elsewhere" in str(off.value)
    (store / "docs").mkdir(exist_ok=True)
    (store / QUEUE).write_text("{}", encoding="utf-8")
    with pytest.raises(storemigrate.CarryRefused) as dirty:
        storemigrate.carry_queue(toy, "main", store, QUEUE, [QUEUE])
    assert dirty.value.step == 1 and "uncommitted" in str(dirty.value)
    assert (store / QUEUE).read_text() == "{}"


def test_step_2_refuses_a_queue_missing_from_the_working_tree(moving):
    toy, out = moving
    store = Path(out["store"])
    head = git(store, "rev-parse", "HEAD")
    (toy / QUEUE).unlink()
    with pytest.raises(storemigrate.CarryRefused) as missing:
        storemigrate.carry_queue(toy, "main", store, QUEUE, [QUEUE, PAGE])
    assert missing.value.step == 2 and QUEUE in str(missing.value)
    assert git(store, "rev-parse", "HEAD") == head


def test_queue_differences_names_each_part(tmp_path):
    base = {"version": 1, "next": 3, "mirrored": ["IDEA_1"], "dismissed": ["IDEA_2"], "x": 1,
            "entries": [{"id": "Q1", "ref": "a", "state": "queued", "y": 2}]}
    one, two = tmp_path / "one.json", tmp_path / "two.json"
    one.write_text(json.dumps(base), encoding="utf-8")
    two.write_text(json.dumps(base), encoding="utf-8")
    assert storemigrate.queue_differences(one, two) == []
    other = json.loads(json.dumps(base))
    other.update(next=4, mirrored=[], dismissed=[], x=2)
    other["entries"][0].update(state="done", y=3)
    two.write_text(json.dumps(other), encoding="utf-8")
    found = " ".join(storemigrate.queue_differences(one, two))
    for part in ("queue_digest", "ids and states", "next", "mirrored", "dismissed differs", "unknown keys",
                 "Q1"):
        assert part in found, part
    two.write_text("not json", encoding="utf-8")
    assert "cannot be read" in " ".join(storemigrate.queue_differences(one, two))


def test_a_records_move_the_marker_does_not_name_is_refused(moving, capsys):
    toy, out = moving
    head = git(toy, "rev-parse", "HEAD")
    (state_root(toy) / storemigrate.MARKER).unlink()
    code, text = merge(capsys, out["session"]["id"])
    assert code == 2, text
    assert "marker" in text and "nothing was merged" in text, text
    assert git(toy, "rev-parse", "HEAD") == head and (toy / QUEUE).is_file()


def test_a_writer_waiting_on_the_lock_writes_the_new_home(moving, capsys, monkeypatch):
    """D7: a writer built before the move, waiting out the carry, writes and
    commits in the store once the lock is released."""
    import threading
    import time

    toy, out = moving
    store = Path(out["store"])
    writer = cli_main._queue_of(Manifest.locate(toy))
    assert writer.path == toy / QUEUE
    done: dict = {}

    def write() -> None:
        try:
            done["entry"] = writer.add("label late")
        except Exception as exc:  # noqa: BLE001 - reported by the assertion below
            done["error"] = exc

    real = storemigrate.carry_queue
    thread = threading.Thread(target=write)

    def carry(*args, **kwargs):
        thread.start()
        time.sleep(0.3)  # the writer is now waiting on the lock the merge holds
        assert "entry" not in done and "error" not in done
        return real(*args, **kwargs)

    monkeypatch.setattr(storemigrate, "carry_queue", carry)
    code, text = merge(capsys, out["session"]["id"])
    thread.join(timeout=30)
    assert code == 0, text
    assert "error" not in done, done.get("error")
    stored = queue_record.read_queue(store / QUEUE)
    assert stored.find(done["entry"].id).ref == "label late"
    assert subjects(store, QUEUE)[0] == f"Queue: add {done['entry'].id}"
    assert not (toy / QUEUE).exists()
    assert git(toy, "status", "--porcelain") == ""


def test_the_queue_home_keeps_its_pair_where_the_project_no_longer_resolves(toy):
    manifest = Manifest.locate(toy)
    domain = cli_main._queue_of(manifest)
    fresh, _committer = domain.home()
    assert fresh is not manifest and fresh.get("records.queue") == "repo"
    (toy / OWN).unlink()
    kept, _committer = domain.home()
    assert kept is manifest


def test_step_1_refuses_a_store_with_no_commit_a_bad_base_or_a_queue_not_moved(
    moving, tmp_path
):
    toy, out = moving
    store = Path(out["store"])
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "-q", "-b", "main")
    with pytest.raises(storemigrate.CarryRefused) as bare:
        storemigrate.carry_queue(toy, "main", empty, QUEUE, [QUEUE])
    assert bare.value.step == 1 and "no commit" in str(bare.value)
    with pytest.raises(storemigrate.CarryRefused) as other:
        storemigrate.carry_queue(toy, "main", store, QUEUE, [PAGE])
    assert other.value.step == 1 and "not the queue file" in str(other.value)


def test_an_undo_that_fails_is_named_with_the_reset_to_run(moving, monkeypatch):
    toy, out = moving
    store = Path(out["store"])
    pre = git(store, "rev-parse", "HEAD")
    monkeypatch.setattr(storemigrate, "queue_differences", lambda a, b: ["injected"])
    monkeypatch.setattr(storemigrate.git, "reset_soft", lambda cwd, rev: (False, "no"))
    with pytest.raises(storemigrate.CarryRefused) as refused_carry:
        storemigrate.carry_queue(toy, "main", store, QUEUE, [QUEUE, PAGE])
    assert refused_carry.value.step == 3
    assert f"git reset --hard {pre}" in str(refused_carry.value)


def test_a_marker_that_cannot_be_written_is_said_and_the_merge_goes_on(
    moving, capsys, monkeypatch
):
    _toy, out = moving

    def unwritable(state_root, data):
        raise OSError("read-only")

    monkeypatch.setattr(storemigrate, "write_marker", unwritable)
    code, text = merge(capsys, out["session"]["id"])
    assert code == 0, text
    assert "not recorded on the marker" in text and "read-only" in text, text

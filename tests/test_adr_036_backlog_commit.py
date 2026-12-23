"""ADR-036 increment 1: a backlog write in the main checkout is committed as it is made.

With ``items.commit_on_write`` on, each item write made in the main checkout
(``item new``, ``transition``, ``set``, ``residue``) commits the items store's
changed paths alone, under ``locks/items.lock``, as ``Backlog: <verb> <id>``,
and leaves ``git status`` empty. A refused commit never fails the write. A
session worktree's writes, the switch off, and every builder that injects no
committer (the sweep's included) commit nothing. Every host and path here is
synthetic, and INVARIANT_HOME is the suite's temporary home (conftest).
"""

from __future__ import annotations

import re
import subprocess
from contextlib import contextmanager
from pathlib import Path

import pytest
import yaml

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import git as core_git
from invariant.core import items as core_items
from invariant.core import stores as core_stores
from invariant.core.errors import ManifestError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.domains import queue as queue_domain
from invariant.domains import recordcommit
from invariant.domains.workitem import WorkItemDomain
from invariant.oracle.scan import ScanCache

ORIGIN = "https://host.example/team/widgets.git"
MESSAGE = re.compile(r"^Backlog: (new|transition|set|residue) [A-Z]+_\d+( [a-z_]+)?$")
#: The items store init writes: a folder of pages (ADR-047 D7), and one of them.
BACKLOG = "invariant-docs/backlog"
PAGE = f"{BACKLOG}/index.rst"
AGENTS = Path(__file__).resolve().parents[1] / "src" / "invariant" / "data" / "agents"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def porcelain(cwd: Path) -> str:
    return git(cwd, "status", "--porcelain", "--untracked-files=all")


def subjects(cwd: Path) -> list[str]:
    return git(cwd, "log", "--format=%s").splitlines()


def run(capsys, *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


def resolve(raw: dict, root: Path, store_root: Path | None = None) -> Manifest:
    return Manifest.from_raw(raw, root=root, path=root / "m.yaml", env={},
                             store_root=store_root)


@pytest.fixture(autouse=True)
def _quiet_oracle(monkeypatch):
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_HANDOFF", raising=False)


def _set_items(root: Path, **items) -> None:
    path = root / MANIFEST_RELPATH
    body = yaml.safe_load(path.read_text(encoding="utf-8"))
    body.setdefault("items", {}).update(items)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """An in-repo project as init writes it (a sphinx_needs backlog), the switch
    on, committed."""
    root = tmp_path / "widgets"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    git(root, "remote", "add", "origin", ORIGIN)
    monkeypatch.chdir(root)
    assert main(["init", "--home", "repo", "--name", "widgets"]) == 0
    _set_items(root, commit_on_write=True)
    assert (root / PAGE).is_file()
    git(root, "add", "-A")
    git(root, "commit", "-qm", "manifest")
    return root


class Recorder:
    """A committer that records what it was handed, in order with the guard."""

    def __init__(self, events: list, answer: str | None = None, boom: bool = False):
        self.events = events
        self.answer = answer
        self.boom = boom

    def commit(self, paths, message):
        self.events.append(("commit", [Path(p) for p in paths], message))
        if self.boom:
            raise RuntimeError("the committer broke")
        return self.answer


def guard_of(events: list):
    @contextmanager
    def guard():
        events.append("lock")
        yield
        events.append("unlock")

    return guard


# -- the shared seam ------------------------------------------------------


class TestTheSharedSeam:
    def test_the_queue_takes_the_one_protocol_and_null_object(self):
        assert queue_domain.NoCommit is recordcommit.NoCommit
        assert queue_domain.RecordCommitter is recordcommit.RecordCommitter

    def test_the_null_object_commits_nothing(self):
        assert recordcommit.NoCommit().commit([Path("x")], "Backlog: new IDEA_1") is None
        assert isinstance(recordcommit.NoCommit(), recordcommit.RecordCommitter)


# -- core/items -----------------------------------------------------------


class TestStorePaths:
    def test_a_file_backend_writes_its_file(self, tmp_path):
        manifest = resolve({"items": {"backend": "json", "path": "b.json"}}, tmp_path)
        assert core_items.backend_for(manifest).store_paths() == [
            (tmp_path / "b.json").resolve()
        ]

    def test_the_markdown_backend_writes_its_directory(self, tmp_path):
        manifest = resolve({"items": {"backend": "markdown", "path": "b"}}, tmp_path)
        assert core_items.backend_for(manifest).store_paths() == [(tmp_path / "b").resolve()]

    def test_the_none_backend_writes_nothing(self, tmp_path):
        manifest = resolve({"items": {"backend": "none"}}, tmp_path)
        assert core_items.backend_for(manifest).store_paths() == []


class TestCommitsOnWrite:
    def test_off_by_default(self, repo):
        _set_items(repo, commit_on_write=False)
        assert core_items.commits_on_write(Manifest.locate(repo)) is False

    def test_on_in_the_main_checkout(self, repo):
        assert core_items.commits_on_write(Manifest.locate(repo)) is True

    def test_never_in_a_session_worktree(self, repo, tmp_path):
        tree = tmp_path / "tree"
        git(repo, "worktree", "add", "-q", "-b", "session/x", str(tree))
        assert core_items.commits_on_write(Manifest.locate(tree)) is False

    def test_never_with_no_backend(self, repo):
        manifest = Manifest.locate(repo)
        manifest.data["items"]["backend"] = "none"
        assert core_items.commits_on_write(manifest) is False

    def test_never_outside_a_git_repository(self, tmp_path):
        manifest = resolve({"items": {"commit_on_write": True}}, tmp_path)
        assert core_items.commits_on_write(manifest) is False


# -- core/manifest: the switch's refusals ---------------------------------


class TestTheSwitchAtLoad:
    def test_false_by_default(self, tmp_path):
        assert resolve({}, tmp_path).get("items.commit_on_write") is False

    def test_a_value_that_is_no_boolean_is_refused(self, tmp_path):
        with pytest.raises(ManifestError, match="items.commit_on_write"):
            resolve({"items": {"commit_on_write": "yes"}}, tmp_path)

    def test_refused_with_an_unexempt_backlog(self, tmp_path):
        with pytest.raises(ManifestError, match="items.exempt") as caught:
            resolve({"items": {"commit_on_write": True, "exempt": False}}, tmp_path)
        assert "items.commit_on_write" in str(caught.value)

    def test_refused_with_the_backlog_in_a_store(self, tmp_path):
        with pytest.raises(ManifestError, match="records.backlog") as caught:
            resolve({"records": {"backlog": "store"}, "items": {"commit_on_write": True}},
                    tmp_path, tmp_path / "store")
        assert "items.commit_on_write" in str(caught.value)

    def test_false_with_the_backlog_in_a_store_loads(self, tmp_path):
        resolve({"records": {"backlog": "store"}, "items": {"commit_on_write": False}},
                tmp_path, tmp_path / "store")


# -- core/git.commit_changed ----------------------------------------------


class TestCommitChanged:
    def test_commits_only_the_changed_paths_it_is_handed(self, repo):
        (repo / PAGE).write_text("a\n", encoding="utf-8")
        (repo / "other.txt").write_text("staged\n", encoding="utf-8")
        git(repo, "add", "other.txt")
        assert core_git.commit_changed(repo, [BACKLOG], "Backlog: new IDEA_1") is None
        assert subjects(repo)[0] == "Backlog: new IDEA_1"
        assert git(repo, "show", "--name-only", "--format=", "HEAD") == PAGE
        assert porcelain(repo) == "A  other.txt"

    def test_nothing_changed_is_no_commit(self, repo):
        before = subjects(repo)
        assert core_git.commit_changed(repo, [BACKLOG], "Backlog: set IDEA_1") is None
        assert subjects(repo) == before

    def test_no_paths_is_no_commit(self, repo):
        assert core_git.commit_changed(repo, [], "Backlog: set IDEA_1") is None

    def test_git_that_cannot_answer_is_a_reason(self, tmp_path):
        said = core_git.commit_changed(tmp_path, ["x"], "Backlog: set IDEA_1")
        assert said and "nothing was committed" in said

    def test_a_refusal_is_a_reason_never_raised(self, repo):
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho refused by the hook >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        (repo / PAGE).write_text("a\n", encoding="utf-8")
        said = core_git.commit_changed(repo, [BACKLOG], "Backlog: new IDEA_1")
        assert said and "refused by the hook" in said

    def test_the_store_writer_still_refuses_a_path_outside_it(self, tmp_path):
        said = core_stores.commit_paths(tmp_path / "store", [tmp_path / "x"], "Queue: add Q1")
        assert said and "outside the store" in said


class TestCheckoutCommitter:
    def test_a_path_outside_the_project_is_a_reason_never_committed(self, repo, tmp_path):
        committer = cli_main.CheckoutCommitter(repo)
        before = subjects(repo)
        said = committer.commit([tmp_path / "elsewhere.txt"], "Backlog: set IDEA_1")
        assert said and "outside the project" in said
        assert subjects(repo) == before

    def test_a_path_inside_the_project_is_committed(self, repo):
        (repo / PAGE).write_text("a\n", encoding="utf-8")
        assert cli_main.CheckoutCommitter(repo).commit([repo / BACKLOG], "Backlog: new IDEA_1") is None
        assert subjects(repo)[0] == "Backlog: new IDEA_1"


# -- domains/workitem: the committer and the guard -------------------------


class TestTheDomainsWrites:
    def _domain(self, repo, events, **kwargs):
        return WorkItemDomain(Manifest.locate(repo), committer=Recorder(events, **kwargs),
                              guard=guard_of(events))

    def test_each_write_commits_its_store_under_the_guard(self, repo):
        events: list = []
        items = self._domain(repo, events)
        item = items.new("idea", "A thing")
        items.transition(item.id, "accepted", reason="ruled")
        items.set_fields(item.id, [("set", "priority", "high")], reason="why")
        items.add_residue(item.id, "owed")
        items.clear_residue(item.id, "owed")
        commits = [e for e in events if e != "lock" and e != "unlock"]
        assert [c[2] for c in commits] == [
            f"Backlog: new {item.id}",
            f"Backlog: transition {item.id} accepted",
            f"Backlog: set {item.id}",
            f"Backlog: residue {item.id}",
            f"Backlog: residue {item.id}",
        ]
        assert all(MESSAGE.match(c[2]) for c in commits)
        assert all(c[1] == [(repo / BACKLOG).resolve()] for c in commits)
        assert events[:3] == ["lock", commits[0], "unlock"]
        assert events.count("lock") == 5 and items.notes == []

    def test_a_committers_reason_is_noted_and_the_write_kept(self, repo):
        events: list = []
        items = self._domain(repo, events, answer="git is busy")
        item = items.new("idea", "A thing")
        assert items.notes == ["backlog not committed: git is busy"]
        assert items.get(item.id).title == "A thing"

    def test_a_committer_that_raises_is_noted_never_raised(self, repo):
        events: list = []
        items = self._domain(repo, events, boom=True)
        item = items.new("idea", "A thing")
        assert items.notes == ["backlog not committed: the committer broke"]
        assert items.get(item.id).status == "proposed"
        assert events[-1] == "unlock"

    def test_nothing_injected_commits_nothing(self, repo):
        """Every builder but the CLI's item commands (the sweep, the queue,
        the oracle) injects nothing, so the sweep's filings stay for its own
        commit even with the switch on (D5)."""
        items = WorkItemDomain(Manifest.locate(repo))
        item = items.new("bug", "A finding")
        assert items.notes == []
        assert porcelain(repo) == f"?? {BACKLOG}/{item.id}.rst"


# -- the CLI, end to end --------------------------------------------------


class TestTheItemCommands:
    def test_every_write_leaves_the_main_checkout_clean(self, repo, capsys):
        code, out, _ = run(capsys, "item", "new", "idea", "--title", "A thing")
        assert code == 0
        item = out.split()[0]
        assert porcelain(repo) == ""
        assert subjects(repo)[0] == f"Backlog: new {item}"
        assert run(capsys, "item", "transition", item, "accepted", "--reason", "ruled")[0] == 0
        assert run(capsys, "item", "set", item, "--field", "priority=high",
                   "--reason", "why")[0] == 0
        assert run(capsys, "item", "residue", item, "--add", "owed")[0] == 0
        assert run(capsys, "item", "residue", item, "--clear", "owed")[0] == 0
        assert porcelain(repo) == ""
        assert subjects(repo)[:4] == [
            f"Backlog: residue {item}",
            f"Backlog: residue {item}",
            f"Backlog: set {item}",
            f"Backlog: transition {item} accepted",
        ]
        lock = Manifest.locate(repo).state_root / "locks" / "items.lock"
        assert lock.exists()

    def test_another_staged_path_stays_staged(self, repo, capsys):
        (repo / "other.txt").write_text("staged\n", encoding="utf-8")
        git(repo, "add", "other.txt")
        assert run(capsys, "item", "new", "idea", "--title", "A thing")[0] == 0
        assert porcelain(repo) == "A  other.txt"
        assert "other.txt" not in git(repo, "show", "--name-only", "--format=", "HEAD")

    def test_the_switch_off_commits_nothing(self, repo, capsys):
        _set_items(repo, commit_on_write=False)
        git(repo, "commit", "-qam", "off")
        before = subjects(repo)
        assert run(capsys, "item", "new", "idea", "--title", "A thing")[0] == 0
        assert subjects(repo) == before
        assert BACKLOG in porcelain(repo)

    def test_a_worktrees_write_stays_on_its_branch(self, repo, tmp_path, capsys, monkeypatch):
        tree = tmp_path / "tree"
        git(repo, "worktree", "add", "-q", "-b", "session/x", str(tree))
        monkeypatch.chdir(tree)
        before = subjects(tree)
        assert run(capsys, "item", "new", "idea", "--title", "A thing")[0] == 0
        assert subjects(tree) == before
        assert BACKLOG in porcelain(tree)
        assert porcelain(repo) == ""

    def test_a_refused_commit_never_fails_the_write(self, repo, capsys):
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\necho refused by the hook >&2\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        code, out, err = run(capsys, "item", "new", "idea", "--title", "A thing")
        assert code == 0
        assert "backlog not committed" in err and "refused by the hook" in err
        assert BACKLOG in porcelain(repo)
        hook.unlink()
        item = out.split()[0]
        assert run(capsys, "item", "residue", item, "--add", "owed")[0] == 0
        assert porcelain(repo) == ""

    def test_clearing_residue_prints_its_note(self, repo, capsys):
        code, out, _ = run(capsys, "item", "new", "idea", "--title", "A thing")
        item = out.split()[0]
        assert run(capsys, "item", "residue", item, "--add", "owed")[0] == 0
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        code, _, err = run(capsys, "item", "residue", item, "--clear", "owed")
        assert code == 0 and "backlog not committed" in err


# -- the agents -----------------------------------------------------------


class TestTheAgents:
    def test_the_curator_commits_only_what_an_item_command_left(self):
        text = (AGENTS / "backlog-curator.md").read_text(encoding="utf-8")
        assert "items.commit_on_write" in text

    def test_the_reviewers_sync_makes_no_backlog_commit(self):
        text = (AGENTS / "compliance-reviewer.md").read_text(encoding="utf-8")
        assert "items.commit_on_write" in text

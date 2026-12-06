"""ADR-035 increment 2: a queue in an in-repo project's data store (D3, D6 to D8, D12).

Each queue write, the chain's included, is committed in the data store's main
checkout under the queue's lock, the plan page beside the queue file with its
linked items plain text, and the repository is left clean. A commit that
fails never fails the edit. A home store's queue is not committed. A clone
with no store reads the queue as unavailable: every reader refuses, naming the
link. Every host and path here is synthetic, and INVARIANT_HOME is the suite's
temporary home (conftest).
"""

from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import queue as queue_record
from invariant.core import stores as stores_module
from invariant.core.errors import UsageError
from invariant.core.home import invariant_home, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import RuleContext, get_rule
from invariant.core.store import JsonStore
from invariant.domains import queue as queue_domain
from invariant.domains.queue import QueueDomain
from invariant.oracle.scan import ScanCache

ORIGIN = "https://host.example/team/widgets.git"
IDENTITY = "host.example/team/widgets"
MESSAGE = re.compile(r"^Queue: [a-z-]+( Q\d+(, Q\d+)*)?( [a-z]+)?$")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "t@example.invalid")
    git(path, "config", "user.name", "T")
    git(path, "remote", "add", "origin", ORIGIN)
    return path


def make_store(path: Path) -> Path:
    path.mkdir(parents=True)
    body = {"version": 1, "store": {"repos": {IDENTITY: {}}}}
    (path / "invariant.yaml").write_text(yaml.safe_dump(body), encoding="utf-8")
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "t@example.invalid")
    git(path, "config", "user.name", "T")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "store")
    return path


def link(store: Path) -> None:
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"version": 1, "repos": {IDENTITY: {"store": str(store)}}}
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


def subjects(store: Path) -> list[str]:
    return git(store, "log", "--format=%s").splitlines()


def committed(store: Path) -> set[str]:
    return set(git(store, "show", "--name-only", "--format=", "HEAD").splitlines())


def porcelain(cwd: Path) -> str:
    return git(cwd, "status", "--porcelain", "--untracked-files=all")


def run(capsys, *argv: str) -> tuple[int, str, str]:
    capsys.readouterr()
    code = main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


@pytest.fixture(autouse=True)
def _quiet_oracle(monkeypatch):
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """An in-repo project, its own level committed."""
    root = make_repo(tmp_path / "widgets")
    monkeypatch.chdir(root)
    assert main(["init", "--home", "repo", "--name", "widgets"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "manifest")
    return root


def queue_in_store(repo: Path) -> None:
    path = repo / MANIFEST_RELPATH
    body = yaml.safe_load(path.read_text(encoding="utf-8"))
    body.setdefault("records", {})["queue"] = "store"
    path.write_text(yaml.safe_dump(body), encoding="utf-8")
    git(repo, "commit", "-qam", "queue in a data store")


@pytest.fixture
def linked(tmp_path, repo):
    """The project's queue in a data store linked from the user level."""
    store = make_store(tmp_path / "stores" / "widgets")
    link(store)
    queue_in_store(repo)
    return repo, store


@pytest.fixture
def unlinked(repo):
    """The project names a data store this machine has no link for."""
    queue_in_store(repo)
    return repo


# -- the writer ------------------------------------------------------------------------


class TestCommitPaths:
    def test_it_commits_exactly_the_paths_handed_in(self, tmp_path):
        store = make_store(tmp_path / "s")
        (store / "docs").mkdir()
        (store / "docs" / "queue.json").write_text("{}\n", encoding="utf-8")
        (store / "other.txt").write_text("not mine\n", encoding="utf-8")
        assert stores_module.commit_paths(
            store, [store / "docs" / "queue.json"], "Queue: add Q1") is None
        assert subjects(store)[0] == "Queue: add Q1"
        assert committed(store) == {"docs/queue.json"}
        assert porcelain(store) == "?? other.txt"

    def test_nothing_changed_is_no_commit(self, tmp_path):
        store = make_store(tmp_path / "s")
        assert stores_module.commit_paths(store, ["invariant.yaml"], "Queue: x") is None
        assert subjects(store) == ["store"]

    def test_a_path_outside_the_store_is_refused_as_a_value(self, tmp_path):
        store = make_store(tmp_path / "s")
        said = stores_module.commit_paths(store, [tmp_path / "elsewhere"], "Queue: x")
        assert said is not None and "outside" in said
        assert stores_module.commit_paths(store, [], "Queue: x") is None

    def test_git_unable_to_answer_is_a_reason(self, tmp_path, monkeypatch):
        store = make_store(tmp_path / "s")
        monkeypatch.setattr(stores_module.git, "changed_under", lambda cwd, paths: None)
        said = stores_module.commit_paths(store, ["invariant.yaml"], "Queue: x")
        assert said is not None and "could not say" in said

    def test_a_refusing_hook_is_a_reason_not_a_raise(self, tmp_path):
        store = make_store(tmp_path / "s")
        refuse_commits(store)
        (store / "invariant.yaml").write_text("version: 1\n", encoding="utf-8")
        said = stores_module.commit_paths(store, ["invariant.yaml"], "Queue: x")
        assert said is not None and "refused by the test hook" in said
        assert subjects(store) == ["store"]


def refuse_commits(store: Path) -> Path:
    hook = store / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'refused by the test hook' >&2\nexit 1\n",
                    encoding="utf-8")
    hook.chmod(0o755)
    return hook


# -- the seam --------------------------------------------------------------------------


class TestTheSeam:
    def test_the_null_object_commits_nothing_and_says_nothing(self):
        assert queue_domain.NoCommit().commit([Path("x")], "Queue: add Q1") is None
        assert isinstance(queue_domain.NoCommit(), queue_domain.RecordCommitter)

    def test_the_default_is_the_null_object(self, linked):
        repo, store = linked
        manifest = Manifest.locate(repo)
        QueueDomain(manifest, JsonStore(manifest.state_root)).add("by hand")
        assert subjects(store) == ["store"]

    def test_the_cli_injects_the_store_committer_for_a_data_store_only(self, linked):
        repo, _store = linked
        assert isinstance(cli_main._queue_committer(Manifest.locate(repo)),
                          cli_main.StoreRecordCommitter)
        home = SimpleNamespace(store=SimpleNamespace(root=repo), data_store=None)
        assert isinstance(cli_main._queue_committer(home), queue_domain.NoCommit)
        plain = SimpleNamespace(store=None, data_store=None)
        assert isinstance(cli_main._queue_committer(plain), queue_domain.NoCommit)

    def test_a_committer_that_raises_never_fails_the_edit(self, linked):
        repo, _store = linked
        manifest = Manifest.locate(repo)

        class Raising:
            def commit(self, paths, message):
                raise OSError("disk gone")

        domain = QueueDomain(manifest, JsonStore(manifest.state_root), committer=Raising())
        entry = domain.add("still added")
        assert domain.list().find(entry.id).ref == "still added"
        assert any("queue not committed" in n and "disk gone" in n for n in domain.notes)


# -- every write commits in the store --------------------------------------------------


class TestQueueAdd:
    def test_it_commits_the_queue_and_the_page_in_the_store(self, linked, capsys):
        repo, store = linked
        code, _out, err = run(capsys, "queue", "add", "widget work")
        assert code == 0, err
        assert subjects(store)[0] == "Queue: add Q1"
        assert committed(store) == {"docs/queue.json", "docs/plan.rst"}
        assert porcelain(store) == ""
        assert porcelain(repo) == ""
        assert not (repo / "docs" / "queue.json").exists()
        queue = json.loads((store / "docs" / "queue.json").read_text(encoding="utf-8"))
        assert [e["ref"] for e in queue["entries"]] == ["widget work"]

    def test_the_message_is_one_line_with_no_time_path_or_brief(self, linked, capsys):
        repo, store = linked
        assert run(capsys, "queue", "add", "first", "--brief", "secret brief words")[0] == 0
        assert run(capsys, "queue", "add", "second")[0] == 0
        assert run(capsys, "queue", "move", "Q2", "--to", "1")[0] == 0
        assert run(capsys, "queue", "done", "Q1", "--reason", "ruled done")[0] == 0
        assert run(capsys, "queue", "remove", "Q2")[0] == 0
        said = subjects(store)
        assert said[:5] == ["Queue: remove Q2", "Queue: done Q1", "Queue: move Q2",
                            "Queue: add Q2", "Queue: add Q1"]
        bodies = git(store, "log", "-5", "--format=%B").strip().splitlines()
        assert [line for line in bodies if line] == said[:5]
        assert all(MESSAGE.match(line) for line in said[:5]), said
        assert "secret" not in git(store, "log", "--format=%B")
        assert porcelain(repo) == "" and porcelain(store) == ""

    def test_render_commits_once_and_then_finds_it_current(self, linked, capsys):
        _repo, store = linked
        code, out, _err = run(capsys, "queue", "render")
        assert code == 0 and "docs/plan.rst" in out
        assert subjects(store)[0] == "Queue: render"
        assert committed(store) == {"docs/plan.rst"}
        code, out, _err = run(capsys, "queue", "render")
        assert code == 0 and "current" in out
        assert subjects(store).count("Queue: render") == 1

    def test_the_landing_re_render_commits_in_the_store(self, linked):
        repo, store = linked
        lines = cli_main._plan_page_lines(cli_main.Context(cwd=repo))
        assert lines == ["plan page docs/plan.rst: new"]
        assert subjects(store)[0] == "Queue: render"


class TestTheChain:
    def test_a_chain_hand_write_is_committed_the_same_way(self, linked, monkeypatch):
        from invariant.oracle.usage import PlanUsage

        repo, store = linked
        monkeypatch.setattr(cli_main, "_oracle_plan_usage", lambda index: lambda: PlanUsage(
            weekly=10.0, weekly_resets_at=None, five_hour=1.0, five_hour_resets_at=None,
            read_at=time.time()))
        assert main(["oracle", "projects", "add", str(repo)]) == 0
        index = cli_main._project_index()
        key = index.match(str(repo)).key
        hands = cli_main._real_chain_hands(index)
        assert hands.begin(key, None, "chained work") == "Q1"
        assert subjects(store)[0] == "Queue: begin Q1"
        hands.mark(key, "Q1", "started", "abcd1234")
        assert subjects(store)[0] == "Queue: mark Q1 started"
        hands.fail(key, "Q1", "it broke", None, True)
        assert subjects(store)[0] == "Queue: fail Q1, Q2"
        assert committed(store) == {"docs/queue.json", "docs/plan.rst"}
        assert porcelain(repo) == "" and porcelain(store) == ""

    def test_the_mirror_commits_what_it_added(self, linked, capsys):
        repo, store = linked
        assert main(["item", "new", "bug", "--title", "Mirrored", "--json"]) == 0
        item = json.loads(capsys.readouterr().out)["id"]
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "item")
        assert run(capsys, "queue", "mirror")[0] == 0
        assert subjects(store)[0] == "Queue: mirror Q1"
        assert item in (store / "docs" / "queue.json").read_text(encoding="utf-8")
        assert run(capsys, "queue", "mirror")[0] == 0
        assert subjects(store).count("Queue: mirror Q1") == 1


class TestARefusedCommit:
    def test_a_hook_refusal_leaves_the_edit_made_and_noted(self, linked, capsys):
        repo, store = linked
        hook = refuse_commits(store)
        code, _out, err = run(capsys, "queue", "add", "kept anyway")
        assert code == 0
        assert "queue not committed" in err and "refused by the test hook" in err
        assert subjects(store) == ["store"]
        queue = json.loads((store / "docs" / "queue.json").read_text(encoding="utf-8"))
        assert [e["ref"] for e in queue["entries"]] == ["kept anyway"]
        hook.unlink()
        assert run(capsys, "queue", "add", "and the next")[0] == 0
        assert subjects(store)[0] == "Queue: add Q2"
        assert porcelain(store) == "" and porcelain(repo) == ""

    def test_no_verify_is_never_passed(self, linked, monkeypatch):
        repo, _store = linked
        seen: list[list[str]] = []
        real = stores_module.git._run

        def recording(args, cwd):
            seen.append(list(args))
            return real(args, cwd)

        monkeypatch.setattr(stores_module.git, "_run", recording)
        manifest = Manifest.locate(repo)
        domain = QueueDomain(manifest, JsonStore(manifest.state_root),
                             committer=cli_main.StoreRecordCommitter(manifest.data_store.root))
        domain.add("screened")
        commits = [a for a in seen if a and a[0] == "commit"]
        assert commits and not any("--no-verify" in a or "-n" in a for a in commits)


class TestAHomeStore:
    def test_a_home_store_queue_is_not_committed(self, tmp_path, monkeypatch, capsys):
        root = make_repo(tmp_path / "widgets")
        (root / "app.py").write_text("x = 1\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "init")
        monkeypatch.chdir(root)
        assert main(["init", "--home", "store", "--name", "widgets"]) == 0
        manifest = Manifest.locate(root)
        assert manifest.store is not None and manifest.data_store is None
        store = Path(manifest.store.root)
        git(store, "config", "user.email", "t@example.invalid")
        git(store, "config", "user.name", "T")
        git(store, "add", "-A")
        git(store, "commit", "-qm", "home store", "--no-verify")
        before = subjects(store)
        assert run(capsys, "queue", "add", "home work")[0] == 0
        assert subjects(store) == before
        assert "docs/queue.json" in porcelain(store)
        assert str(invariant_home()) in str(store)


# -- the page --------------------------------------------------------------------------


class TestThePage:
    def test_beside_the_queue_file_with_no_docs_project_asked(self, linked):
        repo, store = linked
        manifest = Manifest.locate(repo)
        page, why = queue_record.plan_page(manifest)
        assert why is None
        assert page == store.resolve() / "docs" / "plan.rst"
        assert queue_record.in_data_store(manifest)
        markdown = SimpleNamespace(
            get=lambda k, d=None: "markdown" if k == "docs.format" else manifest.get(k, d),
            root=manifest.root, data_store=manifest.data_store, store=None,
            unavailable_records={})
        assert queue_record.plan_page(markdown)[0] == page

    def test_the_linked_item_is_plain_text(self, linked, capsys):
        _repo, store = linked
        assert main(["item", "new", "idea", "--title", "Linked", "--json"]) == 0
        item = json.loads(capsys.readouterr().out)["id"]
        assert run(capsys, "queue", "add", item)[0] == 0
        text = (store / "docs" / "plan.rst").read_text(encoding="utf-8")
        assert ":need:" not in text
        assert item.replace("_", r"\_") in text

    def test_plan_current_reads_the_store_page(self, linked, capsys):
        repo, store = linked
        assert run(capsys, "queue", "add", "judged")[0] == 0
        rule = get_rule("docs.plan_current")
        verdict = rule.fn(RuleContext(manifest=Manifest.locate(repo), cwd=repo))
        assert verdict.ok and not verdict.skipped, verdict.message
        page = store / "docs" / "plan.rst"
        page.write_text(page.read_text(encoding="utf-8") + "x\n", encoding="utf-8")
        verdict = rule.fn(RuleContext(manifest=Manifest.locate(repo), cwd=repo))
        assert not verdict.ok and "by hand" in verdict.message


# -- unavailable -----------------------------------------------------------------------


QUEUE_COMMANDS = [
    ["queue", "add", "x"],
    ["queue", "list"],
    ["queue", "remove", "Q1"],
    ["queue", "done", "Q1", "--reason", "ruled"],
    ["queue", "move", "Q1", "--to", "1"],
    ["queue", "increment", "Q1", "--clear"],
    ["queue", "wait-on", "Q1", "--clear"],
    ["queue", "link", "Q1", "--clear"],
    ["queue", "mirror"],
    ["queue", "render"],
]


class TestUnavailable:
    @pytest.mark.parametrize("argv", QUEUE_COMMANDS, ids=lambda a: a[1])
    def test_every_queue_command_exits_2_naming_the_link(self, unlinked, capsys, argv):
        code, out, err = run(capsys, *argv)
        assert code == 2
        said = out + err
        assert "queue not on this machine" in said
        assert "invariant store link" in said
        assert not (unlinked / "docs" / "queue.json").exists()

    def test_queue_path_refuses_rather_than_fall_back(self, unlinked):
        manifest = Manifest.locate(unlinked)
        with pytest.raises(queue_record.QueueUnavailable) as caught:
            queue_record.queue_path(manifest)
        assert isinstance(caught.value, UsageError)
        assert queue_record.unavailable(manifest)

    def test_the_chain_hands_refuse(self, unlinked):
        assert main(["oracle", "projects", "add", str(unlinked)]) == 0
        index = cli_main._project_index()
        key = index.match(str(unlinked)).key
        hands = cli_main._real_chain_hands(index)
        with pytest.raises(UsageError, match="queue not on this machine"):
            hands.begin(key, None, "anything")

    def test_plan_current_is_na_naming_why(self, unlinked):
        ctx = RuleContext(manifest=Manifest.locate(unlinked), cwd=unlinked)
        verdict = get_rule("docs.plan_current").fn(ctx)
        assert verdict.skipped and "queue not on this machine" in verdict.message

    def test_the_queue_readers_among_the_gates_are_na_too(self, unlinked):
        ctx = RuleContext(manifest=Manifest.locate(unlinked), cwd=unlinked,
                          session={"id": "abcd1234"})
        verdict = get_rule("session.brief_accounted").fn(ctx)
        assert verdict.skipped and "queue not on this machine" in verdict.message

    def test_the_landing_says_so_and_does_not_fail(self, unlinked):
        lines = cli_main._plan_page_lines(cli_main.Context(cwd=unlinked))
        assert len(lines) == 1 and "queue not on this machine" in lines[0]

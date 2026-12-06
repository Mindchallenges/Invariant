"""ADR-035 increment 1: an in-repo project's data store (D4, D5, D12).

An in-repo project may keep its queue in a store while its configuration
stays in the repository. Its manifest says ``records.queue: store``; the
store is found through the user level by the repository's identity; the
store must list the identity with an empty block; nothing of the store is
layered. A clone without the store loads, naming the queue unavailable.
Every host and path here is synthetic, and INVARIANT_HOME is the suite's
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
from invariant.core import manifest as manifest_module
from invariant.core import stores as stores_module
from invariant.core.errors import ManifestError
from invariant.core.home import load_user_config, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.stores import StoreLink, find_store

ORIGIN = "https://host.example/team/widgets.git"
IDENTITY = "host.example/team/widgets"
REPO_LABEL = f"repo:{MANIFEST_RELPATH.as_posix()}"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def make_repo(path: Path, origin: str | None = ORIGIN) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "t@example.invalid")
    git(path, "config", "user.name", "T")
    (path / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "init")
    if origin:
        git(path, "remote", "add", "origin", origin)
    return path


def make_store(path: Path, repos: dict | None = None, *, repo: bool = False, **body) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    data = {"version": 1, **body}
    data.setdefault("store", {})["repos"] = repos if repos is not None else {IDENTITY: {}}
    (path / "invariant.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")
    if repo:
        git(path, "init", "-q", "-b", "main")
        git(path, "config", "user.email", "t@example.invalid")
        git(path, "config", "user.name", "T")
        git(path, "add", "-A")
        git(path, "commit", "-qm", "store")
    return path


def link_in_user_config(identity: str, store: Path) -> None:
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"version": 1, "repos": {identity: {"store": str(store)}}}
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


def write_manifest(repo: Path, body: dict) -> Path:
    path = repo / MANIFEST_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")
    return path


QUEUE_IN_STORE = {"version": 1, "project": {"name": "widgets"}, "records": {"queue": "store"}}


@pytest.fixture
def repo(tmp_path):
    return make_repo(tmp_path / "widgets")


@pytest.fixture
def linked(tmp_path, repo):
    """An in-repo project with its queue in a data store linked from the user level."""
    store = make_store(tmp_path / "stores" / "widgets", repo=True)
    link_in_user_config(IDENTITY, store)
    write_manifest(repo, QUEUE_IN_STORE)
    return repo, store


class TestTheTable:
    def test_the_queue_alone_with_its_decision(self):
        assert manifest_module.DATA_STORE_RECORDS == {"queue": "DEC_ADR_035_D4"}


class TestNoDataStoreNamed:
    def test_resolves_as_before_without_a_lookup(self, repo, monkeypatch):
        write_manifest(repo, {"version": 1, "project": {"name": "widgets"}})

        def refuse(*_args, **_kwargs):  # pragma: no cover - the assertion is that it never runs
            raise AssertionError("find_store asked for a project naming no data store")

        monkeypatch.setattr(manifest_module, "find_store", refuse)
        m = Manifest.locate(repo)
        assert m.store is None
        assert m.data_store is None
        assert m.store_root is None
        assert m.unavailable_records == {}
        assert m.get("paths.queue") == "docs/queue.json"

    def test_a_repo_queue_does_no_lookup_either(self, repo, monkeypatch):
        write_manifest(repo, {"version": 1, "records": {"queue": "repo"}})
        monkeypatch.setattr(
            manifest_module, "find_store",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("asked")),
        )
        assert Manifest.locate(repo).data_store is None


class TestALinkedDataStore:
    def test_the_queue_path_joins_onto_the_store(self, linked):
        repo, store = linked
        m = Manifest.locate(repo)
        assert m.store is None
        assert isinstance(m.data_store, StoreLink)
        assert m.data_store.root == store.resolve()
        assert m.data_store.key == IDENTITY
        assert m.store_root == store.resolve()
        assert m.get("paths.queue") == str(store.resolve() / "docs" / "queue.json")
        assert m.unavailable_records == {}

    def test_the_project_level_is_still_the_repository(self, linked):
        repo, _store = linked
        m = Manifest.locate(repo)
        assert m.source_of("records.queue") == REPO_LABEL
        assert m.location.kind == "repo"
        assert m.path == repo / MANIFEST_RELPATH
        assert "sync" not in m.data

    def test_no_level_is_layered_from_the_store(self, tmp_path, repo):
        store = make_store(
            tmp_path / "stores" / "widgets",
            project={"name": "from-the-store", "ecosystems": ["python"]},
            methodology={"gates": {"coverage_min": 12}},
        )
        link_in_user_config(IDENTITY, store)
        write_manifest(repo, {"version": 1, "records": {"queue": "store"}})
        m = Manifest.locate(repo)
        assert m.get("project.name") != "from-the-store"
        assert m.get("methodology.gates.coverage_min") != 12
        assert not any(label.startswith("store:") for label, _level in m.levels)

    def test_a_queue_path_climbing_out_is_refused(self, linked):
        repo, _store = linked
        write_manifest(
            repo, {**QUEUE_IN_STORE, "paths": {"queue": "../elsewhere/queue.json"}}
        )
        with pytest.raises(ManifestError, match="paths.queue"):
            Manifest.locate(repo)

    def test_linked_by_local_id_is_found(self, tmp_path):
        repo = make_repo(tmp_path / "solo", origin=None)
        git(repo, "config", "invariant.id", "local:solo-1234")
        store = make_store(tmp_path / "stores" / "solo", repos={"local:solo-1234": {}})
        link_in_user_config("local:solo-1234", store)
        write_manifest(repo, QUEUE_IN_STORE)
        m = Manifest.locate(repo)
        assert m.data_store is not None and m.data_store.key == "local:solo-1234"


class TestRefusedAtLoad:
    @pytest.mark.parametrize("record", ["backlog", "docs", "guidelines", "memory"])
    def test_a_record_outside_the_table(self, linked, record):
        repo, _store = linked
        write_manifest(repo, {"version": 1, "records": {"queue": "store", record: "store"}})
        with pytest.raises(ManifestError) as caught:
            Manifest.locate(repo)
        text = str(caught.value)
        assert f"records.{record}" in text
        assert "DATA_STORE_RECORDS" in text
        assert "ADR-035" in text
        assert "store migrate --to store" in text

    def test_the_backlog_alone_with_no_link(self, repo):
        write_manifest(repo, {"version": 1, "records": {"backlog": "store"}})
        with pytest.raises(ManifestError) as caught:
            Manifest.locate(repo)
        assert "DATA_STORE_RECORDS" in str(caught.value)
        assert "has no store" in str(caught.value)

    def test_a_non_empty_block(self, tmp_path, repo):
        store = make_store(
            tmp_path / "stores" / "widgets",
            repos={IDENTITY: {"project": {"name": "x"}, "paths": {"queue": "q.json"}}},
        )
        link_in_user_config(IDENTITY, store)
        write_manifest(repo, QUEUE_IN_STORE)
        with pytest.raises(ManifestError) as caught:
            Manifest.locate(repo)
        text = str(caught.value)
        assert "paths" in text and "project" in text
        assert "{}" in text
        assert caught.value.project_root == repo.resolve()

    def test_a_store_not_listing_the_identity(self, tmp_path, repo):
        store = make_store(tmp_path / "stores" / "other", repos={"host.example/x/y": {}})
        link_in_user_config(IDENTITY, store)
        write_manifest(repo, QUEUE_IN_STORE)
        with pytest.raises(ManifestError, match="does not list this repository"):
            Manifest.locate(repo)

    def test_a_folder_that_is_no_store(self, tmp_path, repo):
        folder = tmp_path / "stores" / "empty"
        folder.mkdir(parents=True)
        link_in_user_config(IDENTITY, folder)
        write_manifest(repo, QUEUE_IN_STORE)
        with pytest.raises(ManifestError, match="so it is no store"):
            Manifest.locate(repo)

    def test_a_pointer_alone_keeps_its_refusal(self, repo):
        (repo / ".invariant.yaml").write_text(
            yaml.safe_dump({"version": 1, "records": {"queue": "store"}}), encoding="utf-8"
        )
        with pytest.raises(ManifestError, match="has no store"):
            Manifest.locate(repo)

    def test_from_raw_with_no_lookup_refuses_a_store_queue(self, tmp_path):
        with pytest.raises(ManifestError, match="has no store"):
            Manifest.from_raw(
                {"records": {"queue": "store"}}, root=tmp_path,
                path=tmp_path / MANIFEST_RELPATH, env={},
            )


class TestNotOnThisMachine:
    def test_no_link_loads_with_the_queue_unavailable(self, repo):
        write_manifest(repo, QUEUE_IN_STORE)
        m = Manifest.locate(repo)
        assert m.data_store is None
        assert m.store is None
        assert m.store_root is None
        reason = m.unavailable_records["queue"]
        assert "invariant store link <path>" in reason
        assert IDENTITY in reason
        assert m.get("paths.queue") == "docs/queue.json"

    def test_an_absent_folder_loads_with_the_queue_unavailable(self, tmp_path, repo):
        link_in_user_config(IDENTITY, tmp_path / "stores" / "gone")
        write_manifest(repo, QUEUE_IN_STORE)
        m = Manifest.locate(repo)
        assert m.data_store is None
        reason = m.unavailable_records["queue"]
        assert "does not exist" in reason
        assert "invariant store link <path>" in reason

    def test_an_unavailable_queue_path_is_still_store_relative(self, repo):
        write_manifest(repo, {**QUEUE_IN_STORE, "paths": {"queue": "/abs/queue.json"}})
        with pytest.raises(ManifestError, match="paths.queue"):
            Manifest.locate(repo)

    def test_a_manifest_that_is_not_yaml_is_refused(self, repo):
        (repo / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (repo / MANIFEST_RELPATH).write_text("records: [unclosed\n", encoding="utf-8")
        with pytest.raises(ManifestError, match="not valid YAML"):
            Manifest.locate(repo)

    def test_a_repository_with_no_identity(self, tmp_path):
        repo = make_repo(tmp_path / "anon", origin=None)
        write_manifest(repo, QUEUE_IN_STORE)
        m = Manifest.locate(repo)
        assert "no identity" in m.unavailable_records["queue"]
        assert "invariant store link <path>" in m.unavailable_records["queue"]


class TestStoreAbsent:
    def test_is_a_manifest_error_naming_store_clone(self, tmp_path, repo):
        link_in_user_config(IDENTITY, tmp_path / "nowhere")
        from invariant.core.identity import repo_identity

        with pytest.raises(stores_module.StoreAbsent) as caught:
            find_store(repo, repo_identity(repo), None, load_user_config())
        assert isinstance(caught.value, ManifestError)
        assert "store clone" in str(caught.value)


class TestConfigShow:
    def test_the_label_and_the_data_store_line(self, linked, capsys, monkeypatch):
        repo, store = linked
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["config", "show", "--provenance"]) == 0
        lines = capsys.readouterr().out.splitlines()
        row = next(ln for ln in lines if ln.strip().startswith("records.queue "))
        assert f"[{REPO_LABEL}]" in row
        line = next(ln for ln in lines if ln.startswith("data store:"))
        assert str(store.resolve()) in line
        assert IDENTITY in line

    def test_json_carries_the_data_store(self, linked, capsys, monkeypatch):
        repo, store = linked
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["config", "show", "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["data_store"] == str(store.resolve())
        assert payload["unavailable_records"] == {}

    def test_unavailable_is_said(self, repo, capsys, monkeypatch):
        write_manifest(repo, QUEUE_IN_STORE)
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["config", "show"]) == 0
        line = next(
            ln for ln in capsys.readouterr().out.splitlines() if ln.startswith("data store:")
        )
        assert "not on this machine" in line
        assert "invariant store link <path>" in line

    def test_no_data_store_no_line(self, repo, capsys, monkeypatch):
        write_manifest(repo, {"version": 1})
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["config", "show", "--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["data_store"] is None
        main(["config", "show"])
        assert "data store:" not in capsys.readouterr().out


class TestDoctorRow:
    def test_none_when_no_data_store_is_named(self, repo):
        write_manifest(repo, {"version": 1})
        assert cli_main.data_store_row(Manifest.locate(repo)) is None

    def test_unavailable_warns_naming_the_link(self, repo):
        write_manifest(repo, QUEUE_IN_STORE)
        label, ok, detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert label == "data store"
        assert ok and warns
        assert "invariant store link <path>" in detail
        assert "queue" in detail

    def test_found_without_hooks_warns(self, linked):
        repo, store = linked
        _label, ok, detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert ok and warns
        assert str(store.resolve()) in detail
        assert IDENTITY in detail
        assert f"invariant store link {store.resolve()}" in detail
        assert "this machine only" in detail

    def test_linked_through_the_command_is_clean(self, linked, capsys, monkeypatch):
        repo, store = linked
        monkeypatch.chdir(repo)
        assert main(["store", "link", str(store)]) == 0
        _label, ok, detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert ok and not warns, detail
        assert "hooks installed" in detail
        assert "queue path clean" in detail
        assert "no remote" in detail

    def test_an_uncommitted_queue_path_warns(self, linked, monkeypatch):
        repo, store = linked
        monkeypatch.chdir(repo)
        assert main(["store", "link", str(store)]) == 0
        (store / "docs").mkdir()
        (store / "docs" / "queue.json").write_text("{}\n", encoding="utf-8")
        _label, ok, detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert ok and warns
        assert "docs/queue.json" in detail
        assert "uncommitted" in detail

    def test_with_a_remote_it_does_not_say_one_machine(self, linked, monkeypatch):
        repo, store = linked
        monkeypatch.chdir(repo)
        assert main(["store", "link", str(store)]) == 0
        git(store, "remote", "add", "origin", "https://host.example/team/store.git")
        _label, ok, detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert ok and not warns
        assert "this machine only" not in detail

    def test_a_store_git_cannot_read_warns(self, tmp_path, repo):
        store = make_store(tmp_path / "stores" / "widgets")  # not a git repository
        link_in_user_config(IDENTITY, store)
        write_manifest(repo, QUEUE_IN_STORE)
        _label, ok, _detail, warns = cli_main.data_store_row(Manifest.locate(repo))
        assert ok and warns

    def test_doctor_prints_the_row(self, repo, capsys, monkeypatch):
        write_manifest(repo, QUEUE_IN_STORE)
        monkeypatch.chdir(repo)
        capsys.readouterr()
        main(["doctor"])
        out = capsys.readouterr().out
        line = next(ln for ln in out.splitlines() if "data store" in ln)
        assert "invariant store link <path>" in line


class TestStoreLink:
    def test_accepted_in_an_in_repo_project_with_a_data_store(self, tmp_path, repo,
                                                              monkeypatch):
        store = make_store(tmp_path / "stores" / "widgets", repo=True)
        write_manifest(repo, QUEUE_IN_STORE)
        monkeypatch.chdir(repo)
        assert Manifest.locate(repo).data_store is None
        assert main(["store", "link", str(store)]) == 0
        assert Manifest.locate(repo).data_store.root == store.resolve()

    def test_refused_in_an_in_repo_project_with_none(self, tmp_path, repo, capsys,
                                                     monkeypatch):
        store = make_store(tmp_path / "stores" / "widgets", repo=True)
        write_manifest(repo, {"version": 1})
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["store", "link", str(store)]) == 2
        err = capsys.readouterr().err
        assert "in-repo project" in err
        assert "store migrate --to store" in err
        assert "not built yet" not in err

    def test_init_stays_refused_with_a_data_store(self, repo, capsys, monkeypatch):
        write_manifest(repo, QUEUE_IN_STORE)
        monkeypatch.chdir(repo)
        capsys.readouterr()
        assert main(["store", "init"]) == 2
        assert "in-repo project" in capsys.readouterr().err

    def test_a_manifest_that_is_no_mapping_is_refused(self, tmp_path, repo, capsys,
                                                      monkeypatch):
        (repo / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (repo / MANIFEST_RELPATH).write_text("- a list\n", encoding="utf-8")
        monkeypatch.chdir(repo)
        assert main(["store", "link", str(tmp_path)]) == 2

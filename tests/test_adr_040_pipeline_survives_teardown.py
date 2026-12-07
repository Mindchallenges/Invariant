"""ADR-040 increment 3, D8: a pipeline record survives teardown in every records mode.

D8 reads the Recent reviews feed from the landed pipelines' evidence, and
leaves it to the increment's design to check that the record is still there
once the session is torn down. ``records.*`` places a project's committed
records (``repo``, ``store``, ``local``; ADR-014 D1, ADR-035 D4); none of them
places runtime state. ``pipelines/<id>.json`` lives under the state root
(``Manifest.state_root``: the repository's git common directory unless
``paths.state`` says otherwise), and teardown removes the worktree, the
branch and the registry entry and nothing under ``pipelines/``.

Each case below builds a project in one records mode, runs a session through
isolate, a pipeline with one recorded verdict, a merge and a teardown, and
reads the verdict back from a freshly located manifest. Every host and path is
synthetic; INVARIANT_HOME is the suite's temporary home (conftest).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml

from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

ORIGIN = "https://host.example/team/widgets.git"
IDENTITY = "host.example/team/widgets"

#: Every record a store may hold, in a store; the wiring records local.
_STORE_HOME = {"docs": "store", "backlog": "store", "guidelines": "store",
               "memory": "store", "reports": "store", "sweeps": "store",
               "queue": "store", "hooks": "local", "agents": "local"}

_VERDICT = {"rule": "solid.open-closed", "status": "pass", "note": "kept as it was",
            "citations": [{"path": "app.py", "lines": [1, 1]}], "tests": [],
            "na_condition": None}


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "t@example.invalid")
    git(path, "config", "user.name", "T")
    (path / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(path, "add", "-A")
    git(path, "commit", "-qm", "init")
    git(path, "remote", "add", "origin", ORIGIN)
    return path


def make_store(path: Path, block: dict) -> Path:
    path.mkdir(parents=True)
    body = {"version": 1, "project": {"name": "widgets"}, "store": {"repos": {IDENTITY: block}}}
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
    path.write_text(yaml.safe_dump({"version": 1, "repos": {IDENTITY: {"store": str(store)}}}),
                    encoding="utf-8")


def in_repo(repo: Path, records: dict | None) -> None:
    body: dict = {"version": 1, "project": {"name": "widgets"}}
    if records:
        body["records"] = records
    path = repo / MANIFEST_RELPATH
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "manifest")


def project(mode: str, tmp_path: Path) -> Manifest:
    """A project in ``mode``: its records as the mode places them."""
    repo = make_repo(tmp_path / "widgets")
    if mode == "repo":
        in_repo(repo, None)
    elif mode == "local":
        in_repo(repo, {"hooks": "local", "agents": "local"})
    elif mode == "data-store":
        link(make_store(tmp_path / "stores" / "widgets", {}))
        in_repo(repo, {"queue": "store"})
    else:
        link(make_store(tmp_path / "stores" / "widgets", {"records": _STORE_HOME}))
    return Manifest.locate(repo)


_EXPECTED = {
    "repo": {"docs": "repo", "queue": "repo", "hooks": "repo", "agents": "repo"},
    "local": {"docs": "repo", "queue": "repo", "hooks": "local", "agents": "local"},
    "data-store": {"docs": "repo", "queue": "store", "hooks": "repo", "agents": "repo"},
    "store-home": {"docs": "store", "queue": "store", "hooks": "local", "agents": "local"},
}


@pytest.mark.parametrize("mode", list(_EXPECTED))
def test_the_pipeline_record_outlives_the_teardown(mode, tmp_path):
    m = project(mode, tmp_path)
    for record, location in _EXPECTED[mode].items():
        assert m.get(f"records.{record}") == location, record
    sessions = SessionDomain(m)
    session = sessions.start("survive")
    sessions.isolate(session.id, execute=True)
    session = sessions.get(session.id)
    pipelines = PipelineDomain(m)
    pipelines.start(session.id, task="one change")
    pipelines.record_verdicts(session.id, [{**_VERDICT, "state": "designing"}])
    git(m.root, "merge", "--ff-only", session.branch)
    session.state = "merged"
    sessions._save(session)

    sessions.teardown(session.id)

    assert not Path(session.worktree).exists()
    assert session.branch not in git(m.root, "branch", "--format=%(refname:short)").split()
    record = m.state_root / "pipelines" / f"{session.id}.json"
    assert record.is_file()
    common = Path(git(m.root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    assert m.state_root == (common / "invariant" / "state").resolve()
    again = Manifest.locate(m.root)
    assert again.state_root == m.state_root
    kept = PipelineDomain(again).current(session.id)
    assert [v["rule"] for v in kept.evidence["verdicts"]] == ["solid.open-closed"]
    assert SessionDomain(again).get(session.id).state == "torn_down"

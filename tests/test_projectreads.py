"""``oracle/projectreads``: what the readers of a look ask of a project, once in it and anew in the
next, and that none of them is older than the read it is for (DEC_ADR_050_D3, D9)."""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest
import yaml

from invariant.cli import main as cli
from invariant.cli import task_wiring
from invariant.core import onelook
from invariant.core.errors import InvariantError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.queue import Entry, Queue, write_queue
from invariant.domains.session import Session
from invariant.oracle import projectreads
from invariant.oracle.chainview import ChainReader

ITEMS = """Ideas
=====

.. idea:: {title}
   :id: IDEA_1
   :status: captured

   What it is.
"""


def git(root, *argv):
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def shop(tmp_path):
    root = (tmp_path / "shop").resolve()
    (root / "docs").mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    (root / MANIFEST_RELPATH).parent.mkdir()
    settings(root)
    (root / "docs" / "ideas.rst").write_text(ITEMS.format(title="One"))
    git(root, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
    return root


def settings(root, **more):
    (root / MANIFEST_RELPATH).write_text(yaml.safe_dump({
        "version": 1, "project": {"name": "shop"},
        "items": {"backend": "sphinx_needs", "path": "docs/ideas.rst"}, **more}))


def test_each_is_asked_once_in_a_look_and_anew_in_the_next(shop, monkeypatch):
    located, locate = [], Manifest.locate.__func__
    monkeypatch.setattr(Manifest, "locate", classmethod(
        lambda cls, *a, **k: located.append(1) or locate(cls, *a, **k)))
    root = str(shop)
    with onelook.look():
        for _ in range(3):
            assert projectreads.settings_of(root).get("project.name") == "shop"
            assert [one.title for one in projectreads.backlog_of(root).items] == ["One"]
            assert projectreads.backlog_of(root).standings["IDEA_1"][1] == "captured"
            assert projectreads.queue_of(root).parent.is_relative_to(shop)
    assert len(located) == 1
    (shop / "docs" / "ideas.rst").write_text(ITEMS.format(title="Two"))
    settings(shop, paths={"queue": "elsewhere/queue.json"})
    with onelook.look():
        assert [one.title for one in projectreads.backlog_of(root).items] == ["Two"]
        assert projectreads.queue_of(root) == shop / "elsewhere" / "queue.json"


def test_what_cannot_be_read_raises_each_time(tmp_path):
    with onelook.look():
        for _ in range(2):
            with pytest.raises(InvariantError, match="no .claude/invariant.yaml"):
                projectreads.settings_of(str(tmp_path / "nowhere"))


def document(root):
    return {"projects": [{"project": {"key": "K", "name": "shop", "root": str(root)}, "rows": []}]}


class TestTheChain:
    """``chainview`` kept five answers for a minute each; now each read has them as they are."""

    def reader(self, tmp_path, **more):
        return ChainReader(tmp_path, usage=lambda: None,
                           ledger=lambda home: {"projects": {"K": {"proposed": {"backlog:IDEA_1": {}}}}}, **more)

    def test_a_title_the_settings_and_the_queues_place_are_as_the_files_say(self, shop, tmp_path):
        reader = self.reader(tmp_path)
        queue = Queue(entries=[Entry("Q1", "a label", waits_on=["Q2"]), Entry("Q2", "IDEA_1", state="failed")])
        for title, folder in (("One", "a"), ("Two", "b")):
            (shop / "docs" / "ideas.rst").write_text(ITEMS.format(title=title))
            settings(shop, paths={"queue": f"{folder}/queue.json"})
            (shop / folder).mkdir()
            write_queue(shop / folder / "queue.json", queue if folder == "b" else Queue())
            found = reader.read(document(shop))["projects"]["K"]
            assert found["error"] is None
            assert len(found["entries"]) == (2 if folder == "b" else 0)
            if folder == "a":
                assert [one["title"] for one in found["proposals"]] == ["One"]

    def test_how_many_began_today_is_counted_for_the_day_it_is(self, tmp_path):
        asked = []
        reader = self.reader(tmp_path, sessions=lambda root, now: asked.append(now) or len(asked),
                             queues=lambda root: Queue(), clock=lambda: 1000.0 + len(asked))
        counts = [reader.read(document("/x"))["projects"]["K"]["sessions_today"] for _ in range(3)]
        assert counts == [1, 2, 3]


def test_todays_count_reads_a_record_once_and_a_new_one_at_once(shop, monkeypatch):
    from invariant.core.kept import KeptStores
    from invariant.core.store import JsonStore

    store, now = JsonStore(Manifest.locate(shop).state_root), time.time()
    for n in range(3):
        store.write(f"sessions/s{n}.json", Session(id=f"s{n}", name=f"s{n}", created=now).to_dict())
    records = KeptStores(clock=lambda: time.time() + 60)
    assert cli._sessions_started_at(str(shop), now, records) == 3
    monkeypatch.setattr("json.load", lambda handle: pytest.fail(f"opened again: {handle.name}"))
    assert cli._sessions_started_at(str(shop), now, records) == 3
    assert cli._sessions_started_at(str(shop), now + 2 * 86_400, records) == 0
    monkeypatch.undo()
    store.write("sessions/new.json", Session(id="new", name="new", created=now).to_dict())
    assert cli._sessions_started_at(str(shop), now, records) == 4


def test_what_never_landed_is_what_git_says_now(shop):
    (shop / "loose.txt").write_text("x")
    asked = task_wiring.never_landed
    with onelook.look():
        task_wiring.ask_ahead([str(shop)])
        before = asked(str(shop))
        (shop / "more.txt").write_text("x")
        assert asked(str(shop)) == before                # one look, one answer
    with onelook.look():
        assert asked(str(shop)) == before + 1
    assert asked(str(shop.parent)) is None               # no repository


def test_a_page_of_the_backlog_is_taken_apart_once_for_as_long_as_it_says_the_same(shop, monkeypatch):
    from invariant.core import items

    taken, scan = [], items._scan
    monkeypatch.setattr(items, "_scan", lambda lines: taken.append(1) or scan(lines))
    monkeypatch.setattr(items, "_ON_A_PAGE", items._keeper())
    store = items.SphinxNeedsBackend(shop / "docs" / "ideas.rst")
    first = store.load_all()
    first[0].fields["mine"] = "changed"
    assert store.load_all()[0].fields == {} and len(taken) == 1
    os.utime(shop / "docs" / "ideas.rst")                # touched, and the same text
    assert store.load_all()[0].title == "One" and len(taken) == 1
    (shop / "docs" / "ideas.rst").write_text(ITEMS.format(title="Two"))
    assert store.load_all()[0].title == "Two" and len(taken) == 2


def test_every_file_a_project_is_resolved_from_is_opened_each_time(shop, monkeypatch, tmp_path):
    """No copy of a resolved project is kept, so none of its files has to be named (D7)."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("INVARIANT_HOME", str(home))
    assert projectreads.settings_of(str(shop)).get("oracle.chain.stall_after") != 9
    (home / "config.yaml").write_text("version: 1\ndefaults: {oracle: {chain: {stall_after: 9}}}\n")
    assert projectreads.settings_of(str(shop)).get("oracle.chain.stall_after") == 9
    assert Path(projectreads.settings_of(str(shop)).root) == shop


def test_a_sign_offs_project_is_told_by_the_identity_it_has_now(shop):
    """Which project a command names is looked up each time, not once for as long as the page runs."""
    from types import SimpleNamespace

    from invariant.cli import signoff_wiring
    from invariant.core.identity import repo_identity

    named = signoff_wiring._names(lambda: [SimpleNamespace(root=str(shop), name="Shop")])
    keys = []
    for remote in ("a/shop", "b/other"):
        git(shop, "config", "remote.origin.url", f"https://example.invalid/{remote}.git")
        keys.append(repo_identity(shop).key)
        assert named(keys[-1]) == "Shop"
    assert keys[0] != keys[1] and named(keys[0]) is None

"""``pipeline start`` holds a session to the route of the queue entry it was started for
(ADR-045 I26C): ``QueueDomain.lane_for``, asked by the command.

The project goes by ``tdd``. ``chore`` has fewer checkpoints than that, and ``docs`` fewer than
``chore``.
"""

from __future__ import annotations

import json

import pytest
from test_idea_087_signed_model_entries import (
    project,  # noqa: F401 - a fixture used by name
)

from invariant.cli.main import main
from invariant.cli.signed_entries import own_route
from invariant.core import queue as record
from invariant.core.manifest import Manifest
from invariant.core.store import JsonStore
from invariant.domains.workitem import WorkItemDomain


@pytest.fixture
def started(project, capsys):  # noqa: F811
    """A session the queue started for an entry of the route given, and what starting its
    pipeline came to."""
    def begun(route: str | None = "chore", name: str = "work-Q1", ref: str = "work",
              **fields) -> dict:
        manifest = Manifest.locate(project)
        with record.editing(lambda: record.queue_path(manifest),
                            JsonStore(manifest.state_root)) as queue:
            entry = queue.add(ref, added_by="user", state="started", methodology=route,
                              confirmed={"by": "Ada"} if route else None)
            for key, value in fields.items():
                setattr(entry, key, value)
        capsys.readouterr()
        assert main(["session", "start", name, "--json"]) == 0
        return json.loads(capsys.readouterr().out)["session"]

    return begun


def start(capsys, *argv) -> tuple[int, str]:
    capsys.readouterr()
    code = main(["pipeline", "start", *argv])
    said = capsys.readouterr()
    return code, said.out + said.err


def test_named_none_it_is_the_entrys(started, capsys):
    started()
    code, said = start(capsys)
    assert code == 0 and "pipeline chore started" in said and "own route" not in said


def test_the_same_one_is_nothing_to_speak_of(started, capsys):
    started()
    code, said = start(capsys, "--methodology", "chore")
    assert code == 0 and "own route" not in said


def test_one_with_no_fewer_checkpoints_is_taken_and_said(started, capsys):
    started()
    code, said = start(capsys, "--methodology", "tdd")
    assert code == 0 and "pipeline tdd started" in said
    assert "this task's own route was chore" in said


def test_one_with_fewer_is_refused_and_nothing_is_started(started, project, capsys):  # noqa: F811
    started()
    code, said = start(capsys, "--methodology", "docs")
    fewer = own_route(Manifest.locate(project)).fewer("docs", than="chore")
    assert code == 1 and fewer > 1
    assert ("Your user chose another route for this task, and this one leaves out "
            f"{fewer} of its checkpoints.") in said
    assert start(capsys)[0] == 0                              # nothing stood in its way


def test_one_nobody_knows_is_refused_as_ever(started, capsys):
    started()
    code, said = start(capsys, "--methodology", "nothing-of-the-kind")
    assert code == 2 and "nothing-of-the-kind" in said and "Your user" not in said


def test_the_window_that_goes_on_with_it_is_held_to_it_too(started, project, capsys):  # noqa: F811
    session = started(name="another-name")["id"]
    assert start(capsys, "--methodology", "docs")[0] == 0      # nobody knows whose it is
    capsys.readouterr()
    manifest = Manifest.locate(project)
    with record.editing(lambda: record.queue_path(manifest),
                        JsonStore(manifest.state_root)) as queue:
        queue.mark("Q1", "done", session=session)
    from invariant.cli.main import _queue_of

    assert _queue_of(manifest).lane_for(session, "another-name", None).lane == "chore"


@pytest.mark.parametrize("how", [
    {"route": None}, {"confirmed": None}, {"confirmed": {"by": "Ada", "of": "Q9"}},
    {"state": "queued"}, {"methodology": "gone"}])
def test_with_no_route_that_holds_everything_is_as_ever(started, capsys, how):
    started(**how)
    code, said = start(capsys, "--methodology", "none")
    assert code == 0 and "pipeline none started" in said and "own route" not in said


def test_and_named_none_it_is_the_projects_own(started, capsys):
    started(confirmed=None)
    assert "pipeline tdd started" in start(capsys)[1]


def test_a_bug_that_is_proven_first_has_its_own_for_that(started, project, capsys):  # noqa: F811
    assert main(["item", "new", "bug", "--title", "It is slow"]) == 0
    (bug,) = [i.id for i in WorkItemDomain(Manifest.locate(project)).list()]
    started(name=f"reproduce-{bug}-Q1", ref=bug)
    code, said = start(capsys, "--methodology", "docs")
    assert code == 0 and "own route" not in said


def test_a_route_only_this_worktree_knows_is_none_with_as_many(started, project, capsys,  # noqa: F811
                                                               monkeypatch):
    """It would be a way round: what is not landed is measured as one nobody knows."""
    started()
    monkeypatch.setattr("invariant.domains.queue.pipeline_ids", lambda manifest: ["mine"])
    code, said = start(capsys, "--methodology", "mine")
    assert code == 1 and "leaves out" in said


def test_a_queue_that_cannot_be_read_changes_nothing(started, project, capsys):  # noqa: F811
    started()
    record.queue_path(Manifest.locate(project)).write_text("not json")
    code, said = start(capsys, "--methodology", "docs")
    assert code == 0 and "pipeline docs started" in said

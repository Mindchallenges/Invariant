"""Where the app's document comes from (DEC_ADR_050_D2): the watcher's own look while that will
do, else a scan."""

from __future__ import annotations

import json
import os

import pytest

from invariant.oracle.lastlook import LastLook
from invariant.oracle.watcher import SNAPSHOT_FILE, SNAPSHOT_VERSION

NOW, BUILD = 1_000_000.0, "a1b2"


class Home:
    def __init__(self, path) -> None:
        self.path, self.now, self.scans, self.scanned = path, NOW, 0, {"projects": []}
        self.last = LastLook(path, self.scan, build=BUILD, clock=lambda: self.now)

    def scan(self):
        self.scans += 1
        return self.scanned

    def watched(self, age=2.0, *, raw=None, **more) -> dict:
        """The watcher looked ``age`` seconds ago."""
        body = {"version": SNAPSHOT_VERSION, "now": self.now - age, "build": {"digest": BUILD},
                "projects": [], "interval": 5.0, **more}
        file = self.path / SNAPSHOT_FILE
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(body) if raw is None else raw)
        self.stamp = getattr(self, "stamp", 0) + 1
        os.utime(file, ns=(self.stamp, self.stamp))
        return body


@pytest.fixture
def home(tmp_path):
    return Home(tmp_path)


def test_what_the_watcher_saw_is_taken_with_the_time_its_scan_began(home):
    body = home.watched(4.0)
    look = home.last.take(0.0)
    assert (look.document, look.at, home.scans) == (body, NOW - 4.0, 0)


@pytest.mark.parametrize("why, watched", [
    ("another build", {"build": {"digest": "other"}}), ("no build", {"build": None}),
    ("another version", {"version": 9}), ("no time", {"now": "x"}), ("no projects", {"projects": None}),
    ("too old", {"age": 31.0}), ("from the future", {"age": -5.0}), ("half of it", {"raw": '{"now": 1'}),
    ("no object", {"raw": "[]"})])
def test_what_will_not_do_is_scanned(home, why, watched):
    home.watched(**watched)
    assert home.last.take(0.0).at == NOW and home.scans == 1, why


def test_with_no_watcher_it_scans_and_the_look_is_as_old_as_its_beginning(home):
    def slow():
        home.now += 7
        return {"projects": []}

    home.last = LastLook(home.path, slow, build=BUILD, clock=lambda: home.now)
    assert home.last.take(0.0).at == NOW
    assert not home.last.due(home.now - 4.9) and home.last.due(home.now - 5)


def test_what_began_before_something_was_done_will_not_do(home):
    home.watched(4.0)
    assert home.last.take(NOW - 4.0).at == NOW and home.scans == 1
    assert home.last.take(NOW - 4.1).at == NOW - 4.0 and home.scans == 1


def test_it_scans_once_for_itself_where_the_watcher_did_so_far(home):
    home.last.prepare()
    assert home.scans == 0                             # without a watcher its own scan is the first
    home.watched()
    home.last.prepare()
    assert home.scans == 1


def test_it_is_due_once_the_watcher_has_looked_again(home):
    home.watched(4.0)
    look = home.last.take(0.0)
    home.now += 3
    assert not home.last.due(look.at)
    home.watched(1.0)
    assert home.last.due(look.at)
    # It stopped: from then on the web agent scans for itself.
    home.now += 40
    assert home.last.due(look.at)


def test_the_file_is_read_again_only_when_it_changed(home, monkeypatch):
    home.watched()
    first = home.last.take(0.0)
    monkeypatch.setattr(json, "loads", lambda text: pytest.fail("it was read again"))
    assert home.last.take(0.0) is first and not home.last.due(first.at)


def row(state="working", **more) -> dict:
    return {"kind": "session", "session_id": "s1", "state": state, "heartbeat": 5.0,
            "pipeline": {"state": "green", "transitions": 3, "written_ns": 7}, "gates": None, **more}


def projects(*rows) -> list:
    return [{"project": {"key": "/k"}, "rows": list(rows)}]


@pytest.mark.parametrize("now, stale", [
    (row(), False), (row("reviewed"), True), (row(pipeline={"state": "red"}), True)])
def test_a_scan_takes_over_what_the_watcher_knows_of_the_checkpoints(home, now, stale):
    """The first scan after something was done has asked none yet (``gates.GateCache``)."""
    known = {"owed": [{"rule_id": "x"}], "stale": False}
    home.watched(4.0, projects=projects(row(gates=known)))
    home.scanned = {"projects": projects(now), "home": "h"}
    look = home.last.take(NOW)
    (found,) = look.document["projects"][0]["rows"]
    assert found["gates"] == {**known, "stale": stale} and look.document["home"] == "h"
    assert now["gates"] is None                         # what was scanned is not written into


def test_what_the_scan_knows_itself_stands(home):
    mine = {"owed": [], "stale": False}
    home.watched(4.0, projects=projects(row(gates={"owed": [1], "stale": False}), row(session_id=None)))
    home.scanned = {"projects": projects(row(gates=mine), row(session_id="s2"), row(session_id=None))}
    rows = home.last.take(NOW).document["projects"][0]["rows"]
    assert [one["gates"] for one in rows] == [mine, None, None]

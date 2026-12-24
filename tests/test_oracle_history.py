"""When each start of the chain ended, kept beyond the ledger's cap (ADR-045 D3, I5)."""

from __future__ import annotations

import hashlib
import json
import stat

import pytest

from invariant.oracle.history import Ended, History

KEY = "/work/billing/.git"
START = {"id": "C12", "entry": "Q7", "ref": "BUG_7", "session": "a1b2c3d4", "at_epoch": 100.0}


@pytest.fixture
def said():
    return []


@pytest.fixture
def history(tmp_path, said):
    return History(tmp_path / "home", log=said.append)


def test_an_end_is_one_line_in_the_projects_own_file(history, tmp_path):
    history.note(KEY, START, "done", 400.0)
    name = hashlib.sha256(KEY.encode()).hexdigest()[:16]
    path = tmp_path / "home" / "oracle" / "history" / f"{name}.jsonl"
    assert path == history.path(KEY)
    text = path.read_text()
    assert text.count("\n") == 1 and text.endswith("\n")
    assert json.loads(text) == {
        "v": 1, "project": KEY, "start": "C12", "entry": "Q7", "ref": "BUG_7",
        "session": "a1b2c3d4", "started": 100.0, "ended": 400.0, "how": "done"}
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700


def test_it_is_read_back(history):
    history.note(KEY, START, "done", 400.0)
    ended = Ended(KEY, "C12", "Q7", "BUG_7", "a1b2c3d4", 100.0, 400.0, "done")
    assert history.read(KEY) == (ended,) and history.of(KEY) == {"Q7": ended}


def test_a_project_without_one_has_no_ends(history):
    assert history.read(KEY) == () and history.of(KEY) == {}


def test_an_end_told_twice_counts_once_and_the_last_word_stands(history):
    history.note(KEY, START, "failed", 400.0)
    history.note(KEY, {**START, "id": "C13", "entry": "Q8"}, "done", 450.0)
    history.note(KEY, START, "done", 500.0)
    assert [(e.start, e.how) for e in history.read(KEY)] == [("C13", "done"), ("C12", "done")]


def test_an_entry_started_again_has_its_newest_end(history):
    history.note(KEY, {**START, "id": "C14"}, "done", 900.0)
    history.note(KEY, START, "yielded", 400.0)
    assert history.of(KEY)["Q7"].start == "C14"


@pytest.mark.parametrize("torn", ['{"v": 1, "project": "/wo', "\xff\xfe", "[]", "{}", '{"v": 1}'])
def test_a_line_that_cannot_be_read_is_passed_over(history, torn):
    history.note(KEY, START, "done", 400.0)
    with history.path(KEY).open("ab") as handle:
        handle.write(torn.encode("latin-1"))
    assert [e.start for e in history.read(KEY)] == ["C12"]
    # What comes after a torn end begins a line of its own.
    history.note(KEY, {**START, "id": "C13", "entry": "Q8"}, "done", 450.0)
    assert [e.start for e in history.read(KEY)] == ["C12", "C13"]


@pytest.mark.parametrize("change", [
    {"v": 2}, {"project": "/elsewhere"}, {"start": None}, {"ended": "now"}, {"ended": True}])
def test_what_is_not_this_projects_end_is_passed_over(history, change):
    history.note(KEY, START, "done", 400.0)
    line = {**json.loads(history.path(KEY).read_text()), "start": "C99", **change}
    with history.path(KEY).open("a") as handle:
        handle.write(json.dumps(line) + "\n")
    assert [e.start for e in history.read(KEY)] == ["C12"]


def test_a_start_whose_beginning_is_not_known_says_so(history):
    history.note(KEY, {"id": "C1", "entry": None}, "let_go", 400.0)
    (ended,) = history.read(KEY)
    assert (ended.started, ended.entry, ended.session) == (None, None, None)
    assert history.of(KEY) == {}


def test_a_file_that_cannot_be_written_is_said_and_stops_nothing(history, said, tmp_path):
    (tmp_path / "home").mkdir()
    (tmp_path / "home" / "oracle").write_text("in the way")
    history.note(KEY, START, "done", 400.0)
    assert len(said) == 1 and "when C12 ended was not kept" in said[0]
    assert history.read(KEY) == ()


def test_a_link_in_its_place_is_not_followed(history, said, tmp_path):
    history.note(KEY, START, "done", 400.0)
    elsewhere = tmp_path / "elsewhere"
    history.path(KEY).rename(elsewhere)
    history.path(KEY).symlink_to(elsewhere)
    before = elsewhere.read_text()
    history.note(KEY, {**START, "id": "C13"}, "done", 450.0)
    assert elsewhere.read_text() == before and len(said) == 1

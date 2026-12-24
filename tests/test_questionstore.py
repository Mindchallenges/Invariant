"""ADR-045 increment 8: where questions are kept, and that two answers leave one.

``core/questionstore`` over a real directory: owner-only, written whole or not
at all, one lock a question (DEC_ADR_045_D18, DEC_ADR_045_I8). The last tests
give one question its answers from several real processes at the same moment.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import textwrap
import time
from dataclasses import replace
from pathlib import Path

import pytest

import invariant
from invariant.core import questions as q
from invariant.core import questionstore
from invariant.core.errors import LockTimeout, StateError
from invariant.core.home import invariant_home
from invariant.core.questionstore import NoSuchQuestion, QuestionStore, question_store

ID = "0123456789ab"
TEXT = b"What was tried\n"
SHA = "a" * 64


def _question(id=ID, **fields) -> q.Question:
    return q.Question(id=id, project="/work/billing", project_name="Billing", session="s-1",
                      question="How should it be drawn?", filed=100.0,
                      choices=(q.Choice("Smaller", "More fit."), q.Choice("Larger", "Two fit.")),
                      **fields)


@pytest.fixture
def store(tmp_path) -> QuestionStore:
    return QuestionStore(tmp_path / "home" / "questions")


def _modes(root: Path) -> dict[str, int]:
    return {str(p.relative_to(root.parent)): stat.S_IMODE(p.stat().st_mode)
            for p in [root, *root.rglob("*")]}


def test_it_is_under_the_invariant_home():
    assert question_store().root == invariant_home() / "questions"
    assert question_store({"INVARIANT_HOME": "/kept"}).root == Path("/kept/questions")


def test_everything_it_writes_is_its_owners_alone(store):
    before = os.umask(0)
    try:
        store.create(_question(), {SHA: ("text", TEXT)})
        store.change(ID, lambda one: replace(one, state=q.PUT_OFF))
        store.change(ID, lambda one: replace(one, about="x"), files={"b" * 64: ("png", b"p")})
    finally:
        os.umask(before)
    modes = _modes(store.root)
    assert len(modes) == 8
    for name, mode in modes.items():
        assert mode == (0o600 if "." in Path(name).name else 0o700), name


def test_a_directory_somebody_opened_is_closed_again(store):
    store.create(_question(), {})
    store.root.chmod(0o755)
    store.change(ID, lambda one: replace(one, about="The line."))
    assert stat.S_IMODE(store.root.stat().st_mode) == 0o700


def test_a_question_comes_back_with_its_files(store):
    made = _question()
    store.create(made, {SHA: ("text", TEXT)})
    assert store.get(ID) == made
    assert store.file(ID, SHA) == ("text", TEXT)
    assert store.file_path(ID, SHA).name == f"{SHA}.txt"
    photo = {"c" * 64: ("jpeg", b"photo")}
    store.change(ID, lambda one: replace(one, about="With a photo."), files=photo)
    assert store.file(ID, "c" * 64) == ("jpeg", b"photo")
    assert store.file(ID, "d" * 64) is None


@pytest.mark.parametrize("bad", ["", "x", "../signing", "0123456789AB", "0123456789abc", None, 3,
                                 "0123456789ab\n"])
def test_an_id_that_is_none_reaches_no_file(store, bad):
    store.create(_question(), {SHA: ("text", TEXT)})
    assert store.file(ID, bad) is None and store.file_path(ID, bad) is None
    assert store.file(bad, SHA) is None
    with pytest.raises(NoSuchQuestion):
        store.get(bad)
    with pytest.raises(NoSuchQuestion):
        store.change(bad, lambda one: one)


def test_a_question_that_cannot_be_written_whole_is_not_there(store, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("no space left")

    store.create(_question(), {})
    other = "ba9876543210"
    with monkeypatch.context() as patched:
        patched.setattr(questionstore.os, "rename", broken)
        with pytest.raises(StateError, match="no space left"):
            store.create(_question(other), {SHA: ("text", TEXT)})
    assert store.shelf().questions == (_question(),)
    assert sorted(p.name for p in store.root.iterdir()) == [ID, "locks"]
    with monkeypatch.context() as patched:
        patched.setattr("invariant.core.store.os.replace", broken)
        with pytest.raises(StateError):
            store.change(ID, lambda one: replace(one, about="Lost."))
    assert store.get(ID).about == ""
    with monkeypatch.context() as patched:
        patched.setattr(questionstore, "_settle", broken)
        with pytest.raises(StateError, match="no space left"):
            store.change(ID, lambda one: replace(one, about="Not surely kept."))


def test_an_id_is_used_once(store):
    store.create(_question(), {})
    with pytest.raises(StateError):
        store.create(_question(about="Another."), {})
    assert store.get(ID).about == ""


def test_a_change_that_is_refused_writes_nothing(store):
    store.create(_question(), {})
    before = (store.root / ID / "question.json").stat().st_mtime_ns

    def refused(_one):
        raise q.NotNow("It is answered already.")

    with pytest.raises(q.NotNow):
        store.change(ID, refused)
    assert store.change(ID, lambda _one: None, files={SHA: ("text", TEXT)}) is None
    assert store.file(ID, SHA) is None
    assert (store.root / ID / "question.json").stat().st_mtime_ns == before


def test_one_question_that_is_held_holds_no_other(store, monkeypatch):
    monkeypatch.setattr(questionstore, "LOCK_SECONDS", 0.2)
    other = "ba9876543210"
    store.create(_question(), {})
    store.create(_question(other), {})
    with store.lock(ID):
        assert store.change(other, lambda one: replace(one, about="x")).about == "x"
        with pytest.raises(LockTimeout):
            store.change(ID, lambda one: one)


def test_the_shelf_is_in_the_order_of_filing_and_names_what_cannot_be_read(store):
    ids = ["0123456789ab", "aaaaaaaaaaaa", "bbbbbbbbbbbb", "cccccccccccc"]
    for id_, filed in zip(ids, (3.0, 1.0, 2.0, 4.0), strict=True):
        store.create(replace(_question(id_), filed=filed), {})
    (store.root / ids[2] / "question.json").write_text("{", encoding="utf-8")
    (store.root / ids[3] / "question.json").write_text("[]", encoding="utf-8")
    (store.root / "notes").mkdir()
    shelf = store.shelf()
    assert [one.id for one in shelf.questions] == [ids[1], ids[0]]
    assert shelf.unreadable == (ids[2], ids[3])
    with pytest.raises(StateError):
        store.get(ids[2])


def test_those_filed_together_stand_in_their_places(store):
    for id_, place in (("a" * 12, "10 of 12"), ("b" * 12, "2 of 12"), ("c" * 12, "")):
        store.create(_question(id_, place=place), {})
    assert [one.place for one in store.shelf().questions] == ["", "2 of 12", "10 of 12"]


def test_no_home_is_an_empty_shelf_and_reading_makes_none(store):
    assert store.shelf().questions == () and store.shelf().unreadable == ()
    assert not store.root.exists()


def test_a_question_goes_with_everything_attached(store):
    store.create(_question(), {SHA: ("text", TEXT)})
    store.remove(ID)
    assert [p.name for p in store.root.rglob("*")] == ["locks"]
    store.remove(ID)
    with pytest.raises(NoSuchQuestion):
        store.get(ID)


def test_what_a_killed_filing_left_is_swept_once_it_is_old(store):
    store.create(_question(), {})
    left = store.root / ".new-ba9876543210"
    left.mkdir()
    (left / "question.json").write_text("{", encoding="utf-8")
    store.sweep()
    assert left.exists()
    os.utime(left, (1, 1))
    store.sweep()
    assert not left.exists() and store.get(ID) == _question()


def test_that_a_phone_has_it_open_is_noted_and_forgotten(store):
    store.create(_question(), {})
    assert store.looked(ID) is None
    store.look(ID, 100.0)
    note = store.root / "open" / f"{ID}.json"
    assert store.looked(ID) == 100.0 and json.loads(note.read_text()) == {"at": 100.0}
    assert stat.S_IMODE(note.stat().st_mode) == 0o600
    assert stat.S_IMODE(note.parent.stat().st_mode) == 0o700
    before = note.stat().st_mtime_ns
    store.look(ID, 110.0)                                # read every few seconds, noted seldom
    assert store.looked(ID) == 100.0 and note.stat().st_mtime_ns == before
    store.look(ID, 125.0)
    assert store.looked(ID) == 125.0
    assert store.shelf().questions == (_question(),)
    store.sweep()
    assert note.exists()
    os.utime(note, (1, 1))
    store.sweep()
    assert not note.exists()
    store.look(ID, 200.0)
    store.remove(ID)
    assert not note.exists()


@pytest.mark.parametrize("content", ["{", "[]", '{"at": "now"}'])
def test_a_note_nobody_can_read_is_none(store, content):
    store.create(_question(), {})
    store.look(ID, 100.0)
    (store.root / "open" / f"{ID}.json").write_text(content, encoding="utf-8")
    assert store.looked(ID) is None
    store.look(ID, 101.0)
    assert store.looked(ID) == 101.0


# -- several processes at one moment -------------------------------------------------------

_RACER = textwrap.dedent("""
    import json, sys, time
    from pathlib import Path
    from invariant.core.questions import Answer, taken
    from invariant.core.questionstore import QuestionStore

    root, gate, number, ids = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
    store, told = QuestionStore(Path(root)), []
    Path(f"{gate}.ready.{number}").touch()
    while not gate.exists():
        time.sleep(0.002)
    for one in ids:
        first = []
        def answer(question):
            made = taken(question, Answer("oracle", time.time(), (1 + number % 2,),
                                          f"from {number}"), after=0)
            first.append(made is not None)
            return made
        store.change(one, answer)
        told.append(first[0])
    print(json.dumps(told))
""")


def race(script: str, tmp_path: Path, args: list[list[str]]) -> list[str]:
    """Each of ``args`` in a process of its own, all let go at one moment;
    what each printed."""
    gate = tmp_path / "gate"
    env = {**os.environ, "PYTHONPATH": str(Path(invariant.__file__).parents[1])}
    running = [subprocess.Popen(
        [sys.executable, "-c", script, *(str(gate) if one == "GATE" else one for one in each)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env) for each in args]
    try:
        deadline = time.monotonic() + 240
        while len(list(tmp_path.glob("gate.ready.*"))) < len(args):
            assert time.monotonic() < deadline, "the processes did not come up"
            assert all(one.poll() is None for one in running), [
                one.communicate() for one in running if one.poll() is not None]
            time.sleep(0.02)
        gate.touch()
        said = [one.communicate(timeout=240) for one in running]
    finally:
        for one in running:
            if one.poll() is None:
                one.kill()
                one.wait()
    assert [one.returncode for one in running] == [0] * len(running), said
    return [out for out, _err in said]


def test_answers_of_several_processes_at_one_moment_leave_exactly_one(store, tmp_path):
    ids = [f"{number:012x}" for number in range(1, 7)]
    for id_ in ids:
        store.create(_question(id_), {})
    said = race(_RACER, tmp_path, [[str(store.root), "GATE", str(number), *ids]
                                   for number in range(4)])
    won = [json.loads(out) for out in said]
    for place, id_ in enumerate(ids):
        winners = [number for number in range(4) if won[number][place]]
        kept = store.get(id_)
        assert len(winners) == 1 and len(kept.answers) == 1
        assert kept.answers[0].words == f"from {winners[0]}"
        assert kept.state == q.ANSWERED

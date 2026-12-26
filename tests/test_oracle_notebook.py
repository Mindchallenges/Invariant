"""The notes in their file (ADR-045 I24B): kept first, handed over by a thread of their own, and
what becomes of one whose sorting ends without it. Two programs write the file, so nothing one of
them writes may be lost to the other.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from note_sorters import StandIn

from invariant.core.errors import StateError
from invariant.core.queue import DONE, FAILED, QUEUED, STARTED
from invariant.oracle.documents.notebook import (
    FILE,
    KEPT_DAYS,
    LOOK_SECONDS,
    OVER_SECONDS,
    BeingSorted,
    HasItem,
    Notebook,
)

DAY = 86400.0


class Desk:
    """A notebook with a line in memory and a clock that is set."""

    def __init__(self, home: Path) -> None:
        self.home = home
        self.at = 1000.0
        self.line = StandIn()
        self.over: dict[str, bool | None] = {}
        self.asked_over = 0
        self.book = self.again()

    def again(self) -> Notebook:
        """The same file as another start of the program has it."""
        return Notebook(self.home, self.line, over=self._over, clock=lambda: self.at)

    def _over(self, project: str, item: str) -> bool | None:
        self.asked_over += 1
        return self.over.get(item)

    @property
    def file(self) -> Path:
        return self.home / FILE

    def keep(self, words="The date is wrong.", once=None, project="shop"):
        self.at += 1
        return self.book.keep(
            once or f"o{self.at}", project=project, page="index", need=None, place="top",
            heading="Billing", quote="What we send.", words=words, device="d1")

    def ends(self, how, project="shop"):
        """The task that sorts the notes ends as ``how``, and the notebook looks at it."""
        self.book.look()
        entry = next(e for e, state in self.line.entries[project].items()
                     if state in (QUEUED, STARTED))
        if how is None:
            self.line.takes_off(project, entry)
        else:
            self.line.goes(project, entry, how)
        self.book.look()
        return entry

    def tasks(self, project="shop"):
        return len(self.line.entries.get(project, {}))


@pytest.fixture
def desk(tmp_path):
    return Desk(tmp_path / "home")


# -- the file ------------------------------------------------------------------------------------


class TestTheFile:
    def test_a_note_is_there_before_anybody_is_asked_to_sort_it(self, desk):
        note = desk.keep()
        assert desk.again().get(note.id) == note and note.asked is None
        assert desk.line.entries == {}

    def test_the_owner_alone_can_read_it(self, desk):
        desk.keep()
        assert desk.file.stat().st_mode & 0o777 == 0o600
        assert desk.file.parent.stat().st_mode & 0o777 == 0o700

    def test_the_same_sending_twice_is_one_note(self, desk):
        first = desk.keep(once="a")
        assert desk.keep(once="a").id == first.id
        assert len(desk.book.notes()) == 1

    def test_a_second_sending_with_other_words_has_those(self, desk):
        first = desk.keep("The date is wrong.", once="a")
        second = desk.keep("The date and the sum are wrong.", once="a")
        assert second.id == first.id
        assert [note.words for note in desk.book.notes()] == ["The date and the sum are wrong."]

    def test_nothing_is_written_where_there_is_nothing(self, desk):
        desk.book.look()
        assert desk.book.notes() == () and not desk.home.exists()

    def test_two_programs_at_once_lose_nothing(self, desk):
        """One of them is another process, as the command is."""
        desk.keep()
        program = (
            "import sys; from pathlib import Path\n"
            "from invariant.oracle.documents.notebook import Notebook\n"
            "book = Notebook(Path(sys.argv[1]))\n"
            "for n in range(25):\n"
            "    book.keep(f'{sys.argv[2]}-{n}', project='shop', page='index', need=None,\n"
            "              place=None, heading='h', quote='', words=str(n), device='d')\n")
        others = [subprocess.Popen([sys.executable, "-c", program, str(desk.home), name])
                  for name in ("one", "two")]
        for number in range(25):
            desk.keep(str(number), once=f"here-{number}")
            desk.book.look()
        assert [other.wait(timeout=60) for other in others] == [0, 0]
        assert len(desk.book.notes()) == 76
        assert len({note.id for note in desk.book.notes()}) == 76

    def test_an_answer_of_the_command_and_a_note_of_the_page_both_stay(self, desk):
        first = desk.keep()
        Notebook(desk.home).became(first.id, "IDEA_1", False)
        second = desk.keep()
        assert desk.book.get(first.id).item == "IDEA_1" and desk.book.get(second.id)

    @pytest.mark.parametrize("text", [
        "not json", '{"format": 9, "notes": []}', '{"notes": 3}', "[]",
        '{"format": 1, "notes": [{"words": "my-secret-words"}]}'])
    def test_what_nobody_understands_is_neither_read_nor_written_over(self, desk, text):
        desk.file.parent.mkdir(parents=True)
        desk.file.write_text(text)
        for call in (desk.book.notes, desk.keep, lambda: desk.book.unsorted("shop")):
            with pytest.raises(StateError) as refused:
                call()
            assert "my-secret-words" not in str(refused.value)
        assert desk.file.read_text() == text

    def test_what_a_newer_program_keeps_of_a_note_stays(self, desk):
        note = desk.keep()
        raw = json.loads(desk.file.read_text())
        raw["notes"][0]["colour"] = "red"
        desk.file.write_text(json.dumps(raw))
        desk.book.change(note.id, "Other words.")
        (kept,) = json.loads(desk.file.read_text())["notes"]
        assert (kept["colour"], kept["words"]) == ("red", "Other words.")


# -- handing over --------------------------------------------------------------------------------


class TestHandingOver:
    def test_one_task_sorts_all_notes_of_a_project(self, desk):
        for project in ("shop", "shop", "web"):
            desk.keep(project=project)
        desk.book.look()
        assert (desk.tasks("shop"), desk.tasks("web")) == (1, 1)
        assert {note.asked for note in desk.book.of("shop")} == {"Q1"}

    def test_unsorted_are_the_projects_own_oldest_first(self, desk):
        notes = [desk.keep(project=project) for project in ("shop", "web", "shop", "shop")]
        desk.book.became(notes[2].id, "IDEA_1", False)
        assert [note.id for note in desk.book.unsorted("shop")] == [notes[0].id, notes[3].id]

    def test_a_line_that_cannot_be_written_is_tried_again(self, desk):
        note, desk.line.shut = desk.keep(), True
        desk.book.look()
        since = desk.book.get(note.id).held
        desk.at += LOOK_SECONDS
        desk.book.look()
        assert since is not None and desk.book.get(note.id).held == since
        desk.line.shut = False
        desk.book.look()
        found = desk.book.get(note.id)
        assert (found.held, found.asked) == (None, "Q1")

    def test_what_was_left_out_is_asked_for_once_more_and_then_stopped(self, desk):
        note = desk.keep()
        desk.ends(DONE)
        found = desk.book.get(note.id)
        assert (found.asked, found.rounds, found.stopped) == ("Q2", 1, None)
        desk.ends(DONE)
        assert desk.book.get(note.id).stopped == "twice"
        for _ in range(3):
            desk.book.look()
        assert desk.tasks() == 2

    @pytest.mark.parametrize("how, stopped", [(FAILED, "failed"), (None, "off")])
    def test_a_task_that_failed_or_was_taken_off_is_not_put_back(self, desk, how, stopped):
        note = desk.keep()
        desk.ends(how)
        desk.book.look()
        assert desk.book.get(note.id).stopped == stopped
        assert QUEUED not in desk.line.entries["shop"].values()

    def test_the_next_note_takes_the_stopped_ones_along(self, desk):
        first = desk.keep()
        desk.ends(None)
        second = desk.keep()
        desk.book.look()
        found = desk.book.get(first.id)
        assert found.asked == desk.book.get(second.id).asked == "Q2"
        assert (found.stopped, found.ended, found.rounds) == (None, None, 0)

    def test_notes_nobody_can_sort_go_round_no_further_by_themselves(self, desk):
        desk.keep()
        desk.ends(DONE)
        desk.keep()
        for _ in range(8):
            if QUEUED in desk.line.entries["shop"].values():
                desk.ends(DONE)
            desk.book.look()
        assert [note.stopped for note in desk.book.notes()] == ["twice", "twice"]
        assert desk.tasks() == 3

    def test_try_again_takes_every_stopped_one(self, desk):
        first, second = desk.keep(), desk.keep()
        desk.ends(FAILED)
        assert desk.book.again(first.id).stopped is None
        desk.book.look()
        assert {desk.book.get(one.id).asked for one in (first, second)} == {"Q2"}

    def test_try_again_of_one_that_waits_or_is_gone_changes_nothing(self, desk):
        note = desk.keep()
        desk.book.look()
        assert desk.book.again(note.id) == desk.book.get(note.id)
        assert desk.book.again("nobody") is None

    def test_one_project_that_cannot_be_asked_holds_up_no_other(self, desk, capsys):
        class Partly(StandIn):
            def hand(self, project):
                if project == "gone":
                    raise StateError("no such project")
                return super().hand(project)

        desk.line = Partly()
        desk.book = desk.again()
        gone, there = desk.keep(project="gone"), desk.keep(project="shop")
        desk.book.look()
        assert desk.book.get(gone.id).held and desk.book.get(there.id).asked == "Q1"

    def test_a_line_that_cannot_be_read_leaves_what_waits_as_it_is(self, desk, monkeypatch):
        note = desk.keep()
        desk.book.look()
        monkeypatch.setattr(desk.line, "stands", _down)
        desk.book.look()
        assert desk.book.get(note.id).stopped is None and desk.book.get(note.id).asked == "Q1"
        assert desk.book.change(note.id, "Other words.").words == "Other words."


def _down(*_):
    raise OSError("the line is down")


# -- what the user does --------------------------------------------------------------------------


class TestChangingOne:
    def test_a_note_that_waits_has_other_words_and_the_same_task(self, desk):
        note = desk.keep()
        desk.book.look()
        assert desk.book.change(note.id, "Other words.").asked == "Q1"
        desk.book.take_back(note.id)
        assert desk.book.notes() == ()

    def test_not_while_an_agent_sorts_it(self, desk):
        note = desk.keep()
        desk.book.look()
        desk.line.goes("shop", "Q1", STARTED)
        with pytest.raises(BeingSorted) as refused:
            desk.book.change(note.id, "Other words.")
        assert not refused.value.back
        with pytest.raises(BeingSorted) as refused:
            desk.book.take_back(note.id)
        assert refused.value.back and desk.book.get(note.id).words == note.words

    def test_not_once_it_has_an_item(self, desk):
        note = desk.keep()
        desk.book.became(note.id, "IDEA_1", False)
        for call in (lambda: desk.book.change(note.id, "x"), lambda: desk.book.take_back(note.id)):
            with pytest.raises(HasItem):
                call()

    @pytest.mark.parametrize("stop", ["nothing", "failed"])
    def test_other_words_are_sorted_anew(self, desk, stop):
        note = desk.keep()
        if stop == "nothing":
            desk.ends(DONE)
            desk.book.nothing(note.id, "It says so.")
        else:
            desk.ends(FAILED)
        found = desk.book.change(note.id, "Other words.")
        assert (found.asked, found.nothing, found.stopped, found.ended) == (None,) * 4
        desk.book.look()
        assert desk.book.get(note.id).asked is not None

    def test_one_that_is_gone(self, desk):
        assert desk.book.change("nobody", "x") is None
        desk.book.take_back("nobody")


class TestWhatCameOfIt:
    def test_an_item_ends_every_trouble(self, desk):
        note = desk.keep()
        desk.ends(FAILED)
        desk.book.became(note.id, "IDEA_1", True)
        found = desk.book.get(note.id)
        assert (found.item, found.covered, found.stopped, found.ended) == ("IDEA_1", True, None, None)
        assert found.sorted and desk.book.unsorted("shop") == []

    def test_the_same_answer_twice_changes_nothing_and_another_is_refused(self, desk):
        note = desk.keep()
        desk.book.nothing(note.id, "It says so.")
        before = desk.file.read_text()
        desk.at += 5
        desk.book.nothing(note.id, "It says so.")
        assert desk.file.read_text() == before
        for call in (lambda: desk.book.nothing(note.id, "Else."),
                     lambda: desk.book.became(note.id, "IDEA_1", False),
                     lambda: desk.book.became("nobody", "IDEA_1", False)):
            with pytest.raises(StateError):
                call()
        assert desk.file.read_text() == before


# -- letting go ----------------------------------------------------------------------------------


class TestLettingGo:
    def later(self, desk, days):
        desk.at += days * DAY
        desk.book.look()

    def test_a_note_goes_ninety_days_after_its_item_is_over_and_not_before(self, desk):
        note = desk.keep()
        desk.book.became(note.id, "IDEA_1", False)
        self.later(desk, 400)
        assert desk.book.get(note.id).ended is None
        desk.over["IDEA_1"] = True
        self.later(desk, 1)
        self.later(desk, KEPT_DAYS - 1)
        assert desk.book.get(note.id)
        self.later(desk, 2)
        assert desk.book.get(note.id) is None

    def test_an_item_that_is_opened_again_keeps_its_note(self, desk):
        note = desk.keep()
        desk.book.became(note.id, "IDEA_1", False)
        for over in (True, False, None):
            desk.over["IDEA_1"] = over
            self.later(desk, 1)
        assert desk.book.get(note.id).ended is None

    @pytest.mark.parametrize("stop", ["nothing", "off"])
    def test_one_with_no_item_goes_too(self, desk, stop):
        note = desk.keep()
        if stop == "off":
            desk.ends(None)
        else:
            desk.book.nothing(note.id, "It says so.")
        self.later(desk, KEPT_DAYS - 1)
        assert desk.book.get(note.id)
        self.later(desk, 2)
        assert desk.book.notes() == ()

    def test_the_machine_is_read_for_it_once_an_hour(self, desk):
        desk.book.became(desk.keep().id, "IDEA_1", False)
        for _ in range(5):
            desk.at += LOOK_SECONDS
            desk.book.look()
        assert desk.asked_over == 1
        desk.at += OVER_SECONDS
        desk.book.look()
        assert desk.asked_over == 2


# -- the thread ----------------------------------------------------------------------------------


class Watched(StandIn):
    """A line that says when it was asked for a task."""

    def __init__(self) -> None:
        super().__init__()
        self.handed = threading.Event()
        self.fails = False

    def hand(self, project):
        if self.fails:
            self.handed.set()
            raise RuntimeError("something nobody thought of")
        entry = super().hand(project)
        self.handed.set()
        return entry


class TestItsOwnThread:
    @pytest.fixture
    def watched(self, desk):
        desk.line = Watched()
        desk.book = desk.again()
        yield desk
        desk.book.close()

    def test_a_note_is_handed_over_at_once_and_not_at_the_next_look(self, watched):
        watched.book.start(every=3600)
        note = watched.keep()
        assert watched.line.handed.wait(10)
        watched.book.close()
        assert watched.book.get(note.id).asked == "Q1"

    def test_one_that_waited_for_the_start_is_handed_over_then(self, watched):
        watched.keep()
        watched.book.start(every=3600)
        assert watched.line.handed.wait(10)

    def test_a_look_that_fails_is_said_and_the_next_one_comes(self, watched, capsys):
        watched.line.fails = True
        watched.book.start(every=3600)
        watched.keep()
        assert watched.line.handed.wait(10)
        watched.line.handed.clear()
        watched.line.fails = False
        watched.keep()
        assert watched.line.handed.wait(10)

    def test_it_can_be_ended_though_it_never_began(self, watched):
        watched.book.close()

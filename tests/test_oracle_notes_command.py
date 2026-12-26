"""``invariant oracle notes`` (ADR-045 I24B): which notes are not sorted, and what came of one.

The commands over ports in memory: what each refuses it refuses before anything is written.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from invariant.cli.commands.oracle.notes import Ports, notes_command
from invariant.core.errors import GateFailure, UsageError
from invariant.oracle.documents.notebook import KeptNote


def note(name: str = "a1", **more) -> KeptNote:
    return KeptNote(**{
        "id": name, "once": name, "project": "shop", "page": "functions/billing", "need": None,
        "place": None, "heading": "The due date", "quote": "", "words": "This is wrong.",
        "at": 1.0, "device": "phone", **more})


class Desk:
    """A project's notes and items, and what was written."""

    def __init__(self, *notes: KeptNote, items=("IDEA_5",)) -> None:
        self.notes = {one.id: one for one in notes}
        self.items = items
        self.marks: dict[str, str] = {}
        self.written: list[tuple] = []
        self.where = {"entry": "Q390", "before": 4, "why": None}
        self.document: dict = {}
        self.text = ""

    def ports(self) -> Ports:
        return Ports(
            project={"key": "shop", "name": "Shop", "root": "/shop"},
            unsorted=lambda: [n for n in self.notes.values() if not n.sorted],
            note=self.notes.get, marked=self.marks.get, has_item=lambda item: item in self.items,
            vetted=self.vetted, became=lambda *what: self.written.append(what),
            nothing=lambda *what: self.written.append(what), placed=self.placed,
            emit=self.emit, refuse=UsageError)

    def vetted(self, why: str) -> str:
        if "@" in why:
            raise GateFailure("private")
        return why.strip()

    def placed(self, item: str) -> dict:
        self.asked = item
        return self.where

    def emit(self, args, document, text) -> int:
        self.document, self.text = document, text
        return 0

    def list(self) -> int:
        return notes_command(SimpleNamespace(notes_action="list"), self.ports())

    def sorted(self, name: str, item=None, covered_by=None, nothing=None) -> int:
        return notes_command(SimpleNamespace(notes_action="sorted", note=name, item=item,
                                             covered_by=covered_by, nothing=nothing), self.ports())


# -- which are not sorted -----------------------------------------------------------------------


class TestTheList:
    def test_none_is_an_answer_too(self):
        desk = Desk(note(item="IDEA_5"))
        assert desk.list() == 0
        assert desk.document == {"project": {"key": "shop", "name": "Shop", "root": "/shop"},
                                 "notes": []}
        assert desk.text == "No note of Shop is left to sort."

    def test_each_with_all_an_agent_needs(self):
        desk = Desk(note("a1", quote="Due in 30 days.", words="Wrong.\nIt is 14.",
                         need="DEC_9", place="due-date"), note("b2"))
        desk.marks["b2"] = "IDEA_5"
        assert desk.list() == 0 and desk.written == []
        first, second = desk.document["notes"]
        assert first == {"id": "a1", "words": "Wrong.\nIt is 14.", "quote": "Due in 30 days.",
                         "heading": "The due date", "page": "functions/billing", "need": "DEC_9",
                         "place": "due-date", "found": None}
        assert second["found"] == "IDEA_5"
        assert desk.text.splitlines() == [
            "2 notes of Shop to sort, the oldest first:", "",
            "a1  The due date (functions/billing, need DEC_9, place due-date)",
            "  about: Due in 30 days.", "  | Wrong.", "  | It is 14.", "",
            "b2  The due date (functions/billing)", "  | This is wrong.",
            "  filed already as IDEA_5: say so with --item IDEA_5"]

    def test_one_is_one(self):
        desk = Desk(note())
        desk.list()
        assert desk.text.startswith("1 note of Shop to sort")


# -- what came of one ---------------------------------------------------------------------------


class TestWhatCameOfOne:
    def test_an_item_that_was_filed_gets_its_place(self):
        desk = Desk(note())
        assert desk.sorted("a1", item="IDEA_5") == 0
        assert desk.written == [("a1", "IDEA_5", False)] and desk.asked == "IDEA_5"
        assert desk.document == {"note": "a1", "item": "IDEA_5", "covered": False,
                                 "nothing": None, "placed": desk.where}
        assert desk.text == "a1: IDEA_5 came of it. Q390, 4 before it"

    def test_one_that_was_there(self):
        desk = Desk(note())
        desk.where = {"entry": None, "before": None, "why": "it was taken off the line"}
        assert desk.sorted("a1", covered_by="IDEA_5") == 0
        assert desk.written == [("a1", "IDEA_5", True)] and desk.document["covered"] is True
        assert desk.text == ("a1: IDEA_5 covers it. It is not on the line: it was taken off the "
                             "line")

    def test_none_and_why(self):
        desk = Desk(note())
        assert desk.sorted("a1", nothing=" It says so already. ") == 0
        assert desk.written == [("a1", "It says so already.")]
        assert desk.document == {"note": "a1", "item": None, "covered": False,
                                 "nothing": "It says so already.", "placed": None}
        assert desk.text == "a1: no item came of it. It says so already."

    @pytest.mark.parametrize("kept, answer", [
        ({"item": "IDEA_5"}, {"item": "IDEA_5"}),
        ({"item": "GONE_1", "covered": True}, {"covered_by": "GONE_1"}),
        ({"nothing": "No."}, {"nothing": "No."})])
    def test_the_same_answer_twice_changes_nothing(self, kept, answer):
        desk = Desk(note(**kept))
        assert desk.sorted("a1", **answer) == 0
        assert desk.written == [] and desk.document["note"] == "a1"
        assert (desk.document["placed"] is None) == ("nothing" in answer)


class TestWhatIsRefused:
    def refused(self, desk: Desk, kind=UsageError, **answer) -> str:
        with pytest.raises(kind) as why:
            desk.sorted("a1", **answer)
        assert desk.written == [] and desk.document == {} and not hasattr(desk, "asked")
        return str(why.value)

    def test_a_note_there_is_not(self):
        assert "taken back" in self.refused(Desk(), item="IDEA_5")

    @pytest.mark.parametrize("name", ["IDEA_6", ""])
    @pytest.mark.parametrize("how", ["item", "covered_by"])
    def test_an_item_there_is_not(self, how, name):
        assert "no item" in self.refused(Desk(note()), **{how: name})

    def test_private_text_in_the_reason(self):
        self.refused(Desk(note()), GateFailure, nothing="Ask @somebody")

    @pytest.mark.parametrize("kept, says", [
        ({"item": "IDEA_5"}, "IDEA_5 came of it"),
        ({"item": "IDEA_5", "covered": True}, "IDEA_5 covers it"),
        ({"nothing": "No."}, "no item came of it, 'No.'")])
    @pytest.mark.parametrize("answer", [{"item": "IDEA_6"}, {"nothing": "Other."}])
    def test_another_answer(self, kept, says, answer):
        assert says in self.refused(Desk(note(**kept), items=("IDEA_5", "IDEA_6")), **answer)

    def test_the_same_item_said_another_way_is_another_answer(self):
        self.refused(Desk(note(item="IDEA_5")), covered_by="IDEA_5")

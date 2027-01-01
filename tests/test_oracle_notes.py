"""The routes of the notes (ADR-045 I24B): every row of the page's tables, what is refused and
what that leaves on the disk, the card, and a note that goes to an agent.

Every answer goes through ``AppFront`` and is held to its schema. The line is one in memory, the
conversations are a recorder's: nothing of this Mac is read, written or typed into.
"""

from __future__ import annotations

import json
import threading
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_docs_routes as docs
from app_words import in_the_source_of, old_words
from note_sorters import StandIn
from notes_page import (
    MINUTE,
    NEEDS,
    NOON,
    PAGE,
    PAGES,
    ROWS,
    SECRET,
    SENT,
    SORTING,
    TARGET,
    NoteMac,
    _sorting,
    record,
    send,
    stands,
)
from tasks_page import TaskMac
from test_oracle_reads import BILLING, entry, start
from test_oracle_talk import PHONE, RecordedLook

from invariant.cli.commands.oracle.notes import Ports, notes_command
from invariant.core.errors import StateError
from invariant.core.plainwords import plain
from invariant.core.queue import DONE, FAILED, QUEUED, STARTED
from invariant.core.space import GB, Space
from invariant.oracle import slots, talk, talkwords
from invariant.oracle.contract import documents as contract
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.contract.sessions import Sent
from invariant.oracle.contract.shared import Opens
from invariant.oracle.documents import notes, said
from invariant.oracle.documents.feature import Course, Together
from invariant.oracle.documents.notebook import FILE

AGAIN = "Record them again: PYTHONPATH=src:tests python -m notes_page"
TYPES = {"states": contract.Note, "pages": contract.Notes, "kept": contract.NoteKept, "sent": Sent,
         "behind": contract.TasksBehind}


@pytest.fixture
def mac(tmp_path):
    return NoteMac(tmp_path / "mac")


# -- the tables of the page ----------------------------------------------------------------------


@pytest.mark.parametrize("name", ROWS)
def test_each_row_of_the_table_says_and_offers_what_the_page_has(tmp_path, name):
    row = ROWS[name]
    _, answer = stands(tmp_path, name)
    (note,) = answer["notes"]
    assert note["says"] == row.says and plain(note["says"])
    assert (tuple(note["may"]), note["tone"], note["open"]) == (row.may, row.tone, row.open)
    assert note["opens"] == (None if row.opens is None else {
        "kind": "screen", "to": "project",
        "query": {"project": BILLING, "stop": f"{BILLING}|stop:{row.opens}"}})
    assert (note["words"], note["heading"], note["place"]) == ("This is too long.", "Part 1", "s1")


@pytest.mark.parametrize("name", ROWS)
def test_no_button_is_there_that_is_refused_and_none_is_missing(tmp_path, name):
    """What ``may`` names can be done, and changing is refused where it is not named."""
    mac, answer = stands(tmp_path, name)
    (note,) = answer["notes"]
    if "change" in note["may"]:
        assert mac.change(note["id"], "change", "Other words.")["note"]["words"] == "Other words."
    else:
        assert mac.change(note["id"], "change", "Other words.", status=409)
        assert mac.change(note["id"], "take_back", status=409)
        assert mac.note()["words"] == note["words"]
        return
    assert mac.change(note["id"], "take_back") == {"note": None, "refused": None, "marks": []}
    assert mac.notes()["notes"] == []


def test_the_recorded_answers_are_the_engines(tmp_path):
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    now = record(tmp_path)
    assert set(kept) == set(now) == set(TYPES), AGAIN
    for kind, answers in now.items():
        assert set(kept[kind]) == set(answers), f"{kind}: {AGAIN}"
        for name, answer in answers.items():
            assert kept[kind][name] == answer, f"{kind}, {name}: {AGAIN}"
            assert to_json(read(TYPES[kind], answer)) == answer


def test_a_sorting_the_user_started_anew_is_what_the_note_waits_for(tmp_path):
    """The line has a way to try it again too: then nothing says any more that nobody does."""
    mac, _ = stands(tmp_path, "failed")
    assert list(mac.library.contribution().cards(mac.reads()))
    mac.entries.append(entry("Q95", ref=SORTING, state=QUEUED))
    assert mac.note()["says"] == ROWS["soon"].says
    assert not list(mac.library.contribution().cards(mac.reads()))


def test_what_may_want_something_is_first_then_what_is_open_then_what_is_over(tmp_path):
    several = json.loads(TARGET.read_text(encoding="utf-8"))["pages"]["several"]["notes"]
    assert [note["words"] for note in several] == [
        "The first one.", "The second one.", "The third one."]


def test_the_newest_is_first_among_alike_ones(mac):
    for number in range(3):
        mac.at = NOON + number * MINUTE
        mac.keep(str(number), once=f"o{number}")
    assert [note["words"] for note in mac.notes()["notes"]] == ["2", "1", "0"]


@pytest.mark.parametrize("sent, stands_at", [
    ({"place": "s1", "heading": "Part 9"}, "s1"), ({"place": "no", "heading": "Part 2"}, "s2"),
    ({"place": None, "heading": "Part 2"}, "s2"), ({"place": "no", "heading": "Part 9"}, None),
    ({"place": "DEC_1", "need": "DEC_1", "heading": "One token"}, "DEC_1")])
def test_where_a_note_stands(mac, sent, stands_at):
    assert mac.keep(**sent)["note"]["place"] == stands_at


def test_a_note_is_found_by_its_heading_once_its_place_is_gone(mac, tmp_path):
    assert mac.keep(heading="Part 2")["note"]["place"] == "s1"
    page = PAGES[PAGE]
    mac.land("c2", pages={**PAGES, PAGE: (page[0], page[1].replace("id='s1'", "id='new'"), page[2])},
             needs=NEEDS, touched={})
    assert mac.note()["place"] == "s2"


@pytest.mark.parametrize("does", ["change", "try"])
@pytest.mark.parametrize("name", [name for name, row in ROWS.items() if "try" in row.may])
def test_one_that_was_stopped_is_sorted_after_all(tmp_path, name, does):
    """Its words may be why nobody could sort it, so other words have it sorted too."""
    mac, answer = stands(tmp_path, name)
    note = answer["notes"][0]["id"]
    assert mac.change(note, does, "Other words." if does == "change" else None)["note"][
        "says"] == ROWS["kept"].says
    mac.book.look()
    kept = mac.book.get(note)
    assert kept.stopped is None and mac.sorter.stands(BILLING, kept.asked) == QUEUED


# -- the first line of the page ------------------------------------------------------------------


_NOT_YET = "A note here is not sorted yet. Until you try again, it stays as it is."
_NEEDS = "The task that sorts a note here needs you. Until you look at it, the note waits."
#: What the first line is where a note asks something of the user, by the note's state.
CALLS = {"failed": _NOT_YET, "twice": _NOT_YET, "sorting_calls": _NEEDS, "sorting_lost": _NEEDS}


class TestTheFirstLine:
    @pytest.mark.parametrize("name", ROWS)
    def test_it_is_so_in_every_state_of_a_note(self, tmp_path, name):
        mac, answer = stands(tmp_path, name)
        assert answer["asked"] == CALLS.get(name, said.PAGE_ASKED) and plain(answer["asked"])
        page = mac.ask("/documents/page", project=BILLING, page=PAGE)
        assert page["asked"] == answer["asked"], "the page begins with what its notes say"
        assert mac.ask("/documents/page", project=BILLING, page="index")["asked"] == said.PAGE_ASKED

    def test_several_are_counted_whatever_stopped_them(self, mac):
        for number in range(3):
            mac.keep(f"{number}", once=f"o{number}")
        for note, why in zip(mac.book.of(BILLING), ("failed", "twice", "off"), strict=True):
            mac.book._each(BILLING, lambda one, note=note, why=why: replace(
                one, asked="Q1", stopped=why, ended=NOON) if one.id == note.id else one)
        assert mac.notes()["asked"] == (
            "2 notes here are not sorted yet. Until you try again, they stay as they are.")

    def test_two_that_are_being_sorted(self, mac):
        note = mac.keep()["note"]["id"]
        mac.keep("Another.", once="b")
        ROWS["sorting_calls"].does(mac, note)
        assert mac.notes()["asked"] == (
            "The task that sorts 2 notes here needs you. Until you look at it, they wait.")

    def test_where_the_notes_cannot_be_read_the_page_is_there_all_the_same(self, mac, capsys):
        mac.keep()
        (mac.home / FILE).write_text("broken")
        assert mac.ask("/documents/page", project=BILLING, page=PAGE)["asked"] == said.PAGE_ASKED


# -- the page ------------------------------------------------------------------------------------


class TestThePage:
    def test_nothing_there_and_nothing_to_read(self, mac):
        assert mac.notes()["notes"] == []
        assert mac.notes(404, page="nowhere") == said.NO_PAGE
        assert mac.notes(404, project="elsewhere") == said.NOT_REGISTERED

    def test_a_project_whose_documents_are_not_there(self, tmp_path):
        mac = NoteMac(tmp_path / "none", landed=False)
        assert mac.notes(404) == said.NO_PAGE
        assert mac.library.landed(BILLING) is None and mac.library.landed("elsewhere") is None

    def test_notes_that_cannot_be_read(self, mac, capsys):
        mac.keep()
        (mac.home / FILE).write_text("broken")
        assert mac.notes(503) == "Your notes cannot be read now. None of them is lost."
        assert mac.keep(once="b", status=503) == said.NOTE_NOT_KEPT
        assert list(mac.library.contribution().cards(mac.reads())) == []

    def test_only_this_pages_and_this_projects(self, mac):
        mac.keep()
        mac.keep(once="b", page="index", place="top", heading="Billing")
        assert len(mac.notes()["notes"]) == len(mac.notes(page="index")["notes"]) == 1

    def test_a_machine_that_cannot_be_read_hides_no_note(self, mac, capsys):
        mac.keep()
        mac.book.look()
        mac.fails = True
        assert mac.note()["says"] == "Waits to be sorted."

    @pytest.mark.parametrize("course, says", [
        (Course(True, False, True, True),
         ". It starts by itself once nothing is left to start on the line."),
        (Course(True, False, True, False), ". It goes on the line when you put it there."),
        (Course(True, False, False, True), (", once you start that on the line. It starts by itself "
                                            "once nothing is left to start on the line.")),
        (Course(True, False, False, False), (", once you start that on the line. It goes on the line "
                                             "when you put it there.")),
        (Course(True, True, False, True), (", once you start that on the line, and gives it a place "
                                           "on the line by how important it is.")),
        (Course(True, True, False, False), (", once you start that on the line, and gives it a place "
                                            "on the line by how important it is. It starts when you "
                                            "start it.")),
        (Course(True, True, True, False), (" and gives it a place on the line by how important it is. "
                                           "It starts when you start it.")),
        (Course(True, True, True, True), " and gives it a place on the line by how important it is."),
        (None, ".")])
    def test_what_becomes_of_a_note_is_said_before_it_is_left(self, mac, course, says):
        mac.course = course
        begins = ("It becomes an item in Billing’s backlog, with a link back to this section. "
                  "An agent sorts it first")
        assert mac.notes()["becomes"] == begins + says
        mac.state = {"paused": {"by": "user"}}
        paused = " The line is paused, so this waits until you resume it."
        assert mac.notes()["becomes"] == begins + says + (
            paused if course is not None and course.starts else "")

    def test_a_project_with_no_backlog(self, mac):
        mac.course = Course(False, True, True, True)
        found = mac.notes()
        assert found["becomes"] is None and found["why_not"] == (
            "Billing has no backlog, so a note cannot be kept for it. While a task is under way "
            "there, you can send one to its agent.")
        mac.works()
        no = "Billing has no backlog, so a note cannot be kept for it."
        assert mac.notes()["why_not"] == no and mac.keep(status=409) == no
        mac.talks.rows[0]["hosts"][0]["tty"] = None
        found = mac.notes()
        assert (found["why_not"], found["why_no_agent"]) == (no, said.NO_AGENT)


# -- keeping one ---------------------------------------------------------------------------------


class TestKeepingOne:
    def test_it_is_kept_and_nobody_waited_for_the_line(self, mac):
        kept = mac.keep()
        assert kept["refused"] is None and kept["note"]["says"] == ROWS["kept"].says
        assert mac.sorter.entries == {} and mac.home.joinpath(FILE).is_file()
        assert mac.book.get(kept["note"]["id"]).device == PHONE.id

    def test_a_second_tap_is_the_same_note(self, mac):
        assert mac.keep()["note"]["id"] == mac.keep()["note"]["id"]
        assert len(mac.notes()["notes"]) == 1

    def test_private_text_is_in_no_file_and_its_words_come_back(self, mac):
        kept = mac.keep(f"The word is {SECRET}, change it.")
        assert kept == {"note": None, "marks": [SECRET], "refused": said.NOTE_PRIVATE}
        assert SECRET not in mac.everything_kept() and mac.notes()["notes"] == []
        assert mac.keep("The word is no secret.")["note"]
        note = mac.note()["id"]
        assert mac.change(note, "change", f"It is {SECRET}.")["marks"] == [SECRET]
        assert SECRET not in mac.everything_kept()
        assert mac.note()["words"] == "The word is no secret."

    def test_private_text_around_the_words_is_left_out(self, mac):
        """Nobody could change it on the sheet: it is the document's."""
        note = mac.keep(quote=f"It is {SECRET}.", heading=SECRET, need=SECRET, place=SECRET)["note"]
        assert (note["quote"], note["heading"], note["place"]) == ("", "Access", "access")
        assert SECRET not in mac.everything_kept()
        assert mac.note()["says"] == f"{ROWS['kept'].says} {said.LEFT_OUT}" and plain(said.LEFT_OUT)

    #: The page where the documents themselves have the private text: its title, a section's
    #: heading with the address made of it, an address alone, and a need's id.
    PRIVATE = (f"<section id='top'><h1>The {SECRET}</h1><section id='{SECRET}'><h2>Part 1</h2></section>"
               "<section id='s2'><h2>Part 2</h2>" + docs.need("DEC_1") + docs.need(SECRET)
               + "</section></section>")

    @pytest.mark.parametrize("sent, kept", [
        # the title, for the page as a whole
        ({"place": "top", "heading": f"The {SECRET}"}, ("This page", None, None)),
        # a heading, on a page whose title has it too
        ({"place": SECRET, "heading": f"On {SECRET}"}, ("This page", None, None)),
        # an address that has it in other letters is made of the heading all the same
        ({"place": "s2", "heading": f"On {SECRET}"}, ("This page", None, None)),
        # an address alone
        ({"place": SECRET, "heading": "Part 1"}, ("Part 1", None, None)),
        # a need whose title has it: its id is not made of that
        ({"place": "DEC_1", "need": "DEC_1", "heading": SECRET}, ("This page", "DEC_1", "DEC_1")),
        # the id of a need
        ({"place": SECRET, "need": SECRET, "heading": "Part 2"}, ("Part 2", None, None)),
        # the sentence
        ({"place": "s2", "heading": "Part 2", "quote": f"It is {SECRET}."}, ("Part 2", None, "s2"))])
    def test_no_field_of_a_note_has_what_the_page_has_of_it(self, mac, sent, kept):
        """Nor does what the agent is given to read."""
        mac.land("c2", pages={**PAGES, PAGE: (f"The {SECRET}", self.PRIVATE, "Design")},
                 needs=[*NEEDS, {**NEEDS[0], "id": SECRET}], touched={})
        note = mac.keep(**sent)["note"]
        assert note["says"].endswith(said.LEFT_OUT)
        (held,) = mac.book.unsorted(BILLING)
        assert (held.heading, held.need, held.place) == kept
        assert SECRET not in mac.home.joinpath(FILE).read_text("utf-8")
        printed = []
        notes_command(SimpleNamespace(notes_action="list"), Ports(
            project={"key": BILLING, "name": "Billing", "root": "/billing"},
            unsorted=lambda: mac.book.unsorted(BILLING), marked=lambda note: None,
            emit=lambda args, document, text: printed.extend((json.dumps(document), text)) or 0,
            **dict.fromkeys(("note", "has_item", "vetted", "became", "nothing", "placed", "refuse"))))
        assert len(printed) == 2 and SECRET not in "".join(printed)

    def test_a_note_without_the_title_stands_at_the_page_as_a_whole(self, mac):
        """What it is called instead is no heading that is gone."""
        body = PAGES[PAGE][1]
        mac.land("c2", pages={**PAGES, PAGE: (SECRET, body, "Design")}, needs=NEEDS, touched={})
        note = mac.keep(place="access", heading=SECRET)["note"]
        assert (note["heading"], note["place"]) == ("This page", "access") and plain(note["heading"])

    def test_an_address_that_is_dropped_is_found_by_its_heading(self, mac):
        body = PAGES[PAGE][1].replace("id='s1'", f"id='{SECRET}' class='s'")
        mac.land("c2", pages={**PAGES, PAGE: ("Access", body, "Design")}, needs=NEEDS, touched={})
        assert mac.keep(place=SECRET, heading="Part 2")["note"]["place"] == "s2"

    @pytest.mark.parametrize("sent", [{"quote": f"It is {SECRET}."}, {"heading": SECRET}])
    def test_and_the_user_is_told_until_it_is_sorted(self, mac, sent):
        note = mac.keep(**sent)["note"]
        assert note["says"].endswith("Private text in that section was left out of it.")
        assert mac.change(note["id"], "change", "Other words.")["note"]["says"].endswith(
            said.LEFT_OUT)
        mac.book.nothing(note["id"], "It says so already.")
        assert said.LEFT_OUT not in mac.note()["says"]

    def test_where_nobody_can_tell_whether_it_is_private_nothing_is_kept(self, mac, capsys):
        mac.unscanned = True
        assert mac.keep(status=503) == (
            "The Mac cannot keep notes now. Nothing was kept, and what you typed is still here.")
        assert not mac.home.joinpath(FILE).exists()

    @pytest.mark.parametrize("sent, status, says", [
        ({"words": "  \n"}, 400, said.NOTE_EMPTY), ({"words": "x" * 2001}, 400, said.NOTE_LONG),
        ({"project": "elsewhere"}, 404, said.NOT_REGISTERED),
        ({"page": "nowhere"}, 404, said.NO_PAGE),
        ({"once": SECRET + " and more"}, 400, said.NOTE_NOT_KEPT)])
    def test_what_is_not_kept(self, mac, sent, status, says):
        assert mac.keep(status=status, **sent) == says
        assert not mac.home.joinpath(FILE).exists()

    def test_the_most_there_can_be(self, mac):
        note = mac.keep("ü" * 2000, quote="q" * 900)["note"]
        assert len(note["words"]) == 2000 and len(note["quote"]) == 300
        assert mac.keep("x" * 17000, once="b", status=413)

    def test_a_folder_that_cannot_be_written(self, mac, monkeypatch, capsys):
        def full(*_):
            raise StateError("the disk is full")
        monkeypatch.setattr(mac.book._store, "write", full)
        assert mac.keep(status=503) == said.NOTE_NOT_KEPT

    def test_a_newer_edition_that_comes_meanwhile_costs_no_note(self, mac, monkeypatch):
        """The question is asked once more, and it is one note."""
        from invariant.oracle.documents.kept import Gone

        real, asked = mac.library._notes._moment, []

        def moment(named):
            asked.append(1)
            if len(asked) == 1:
                raise Gone("moved")
            return real(named)

        monkeypatch.setattr(mac.library._notes, "_moment", moment)
        assert mac.keep()["note"] and len(mac.notes()["notes"]) == 1


class TestChangingOne:
    def begun(self, mac):
        note = mac.keep()["note"]["id"]
        mac.book.look()
        mac.sorter.goes(BILLING, "Q1", STARTED)
        return note

    def test_not_while_an_agent_sorts_it(self, mac):
        note = self.begun(mac)
        assert mac.change(note, "change", "x", status=409) == (
            "An agent is sorting it now, so it cannot be changed. Leave another note.")
        assert mac.change(note, "take_back", status=409) == (
            "An agent is sorting it now, so it cannot be taken back.")

    def test_sending_it_again_with_other_words_by_then(self, mac):
        """The answer never came, an agent has begun, and the words were changed meanwhile."""
        self.begun(mac)
        assert mac.keep()["note"]["words"] == "This is too long."
        assert mac.keep("Something else.", status=409) == said.NOTE_NOT_CHANGED

    @pytest.mark.parametrize("does, says", [
        ("take_back", "The Mac cannot write notes now. Nothing was changed."),
        ("try", "The Mac cannot write notes now. Nothing was changed."),
        ("change", said.NOTE_NOT_KEPT)])
    def test_where_the_notes_cannot_be_written(self, tmp_path, monkeypatch, capsys, does, says):
        """Only where something was typed is anything said of what was typed."""
        mac, answer = stands(tmp_path, "failed")

        def full(*_):
            raise StateError("the disk is full")
        monkeypatch.setattr(mac.book._store, "write", full)
        note, words = answer["notes"][0]["id"], "Other." if does == "change" else None
        assert mac.change(note, does, words, status=503) == says and plain(says)

    def test_one_that_is_gone_or_whose_project_is(self, mac):
        assert mac.change("nobody", "change", "x", status=404) == said.NOTE_GONE
        assert mac.change("nobody", "try", status=404) == said.NOTE_GONE
        assert mac.change("nobody", "take_back")["note"] is None
        note = mac.keep()["note"]["id"]
        del mac.registered[0]
        assert mac.change(note, "try", status=404) == said.NOT_REGISTERED

    def test_one_that_is_taken_back_on_another_device_meanwhile(self, mac, monkeypatch):
        note = mac.keep()["note"]["id"]
        monkeypatch.setattr(mac.book, "change", lambda *_: None)
        assert mac.change(note, "change", "x", status=404) == said.NOTE_GONE

    def test_empty_words_are_no_change(self, mac):
        note = mac.keep()["note"]["id"]
        assert mac.change(note, "change", " ", status=400) == said.NOTE_EMPTY

    def test_a_note_of_a_page_that_is_gone_can_be_tried_again(self, mac):
        note = mac.keep()["note"]["id"]
        mac.land("c2", pages={"index": PAGES["index"]}, needs=[], touched={})
        assert mac.change(note, "try")["note"]["place"] is None


# -- the card ------------------------------------------------------------------------------------


class TestTheCard:
    def card(self, mac):
        return next(iter(mac.library.contribution().cards(mac.reads())), None)

    def ends(self, mac, how, times=1, words=("One.",)):
        for number, one in enumerate(words):
            mac.keep(one, once=f"o{number}")
        for number in range(times):
            mac.book.look()
            mac.sorter.goes(BILLING, f"Q{number + 1}", how)
            mac.entries.append(entry(f"Q{number + 1}", ref=SORTING, state=how))
            mac.book.look()

    def test_one_note_whose_sorting_failed(self, mac):
        self.ends(mac, FAILED)
        card = self.card(mac)
        assert (card.kind, card.says, card.still, card.since) == (
            "problem", "A note for Billing is not sorted yet.",
            "The task for it did not finish. Until you try again, it stays as it is.", NOON)
        assert card.action.words == "Look at it" and card.action.opens == Opens(
            "screen", "page", {"project": BILLING, "page": PAGE, "place": "s1"})
        assert plain(card.says) and slots.arranged([card]) == (card,)

    def test_several_are_one_card(self, mac):
        self.ends(mac, FAILED, words=("One.", "Two."))
        (card,) = mac.library.contribution().cards(mac.reads())
        assert (card.says, card.still) == (
            "2 notes for Billing are not sorted yet.",
            "The task for them did not finish. Until you try again, they stay as they are.")

    def test_one_left_out_twice_says_that(self, mac):
        self.ends(mac, DONE, times=2)
        assert self.card(mac).still == (
            "Two tasks ended without it. Until you try again, it stays as it is.")

    @pytest.mark.parametrize("name", [n for n in ROWS if n not in ("failed", "twice")])
    def test_no_other_state_calls(self, tmp_path, name):
        mac, _ = stands(tmp_path, name)
        assert self.card(mac) is None

    def test_a_page_that_is_gone_leads_to_the_task_and_that_gone_to_words(self, mac):
        self.ends(mac, FAILED)
        mac.land("c2", pages={"index": PAGES["index"]}, needs=[], touched={})
        assert self.card(mac).action.opens == Opens(
            "screen", "project", {"project": BILLING, "stop": f"{BILLING}|stop:Q1"})
        mac.entries = []
        card = self.card(mac)
        assert card.action is None and card.where == (
            "Its page is not there any more. Leave the note again on another one.")

    def test_a_section_that_is_gone_leads_to_the_page(self, mac):
        self.ends(mac, FAILED)
        mac.land("c2", pages={**PAGES, PAGE: ("Access", "<section id='a'><h1>Access</h1></section>",
                                              "Design")}, needs=[], touched={})
        assert self.card(mac).action.opens.query == {"project": BILLING, "page": PAGE}

    def test_documents_that_are_replaced_just_now(self, mac, monkeypatch):
        from invariant.oracle.documents.kept import Gone

        self.ends(mac, FAILED)
        monkeypatch.setattr(mac.library._notes, "_landed", lambda key: (_ for _ in ()).throw(Gone("x")))
        assert self.card(mac).action.opens.to == "project"


# -- to an agent ---------------------------------------------------------------------------------


class TestToAnAgent:
    TEXT = ("A note on “Part 1” in the document “Access” (design/tokens.rst), about “A token lasts "
            "a day.”:\n\nMake it an hour.")

    def test_who_can_be_written_to(self, mac):
        assert (mac.notes()["agents"], mac.notes()["why_no_agent"]) == ([], None)
        mac.works("s1", "Round the sums")
        mac.works("s2", "Print the letters", tty=None)
        assert mac.notes()["agents"] == [{"session": "s1", "title": "Round the sums"}]
        mac.talks.rows[0]["hosts"][0]["alive"] = False
        found = mac.notes()
        assert (found["agents"], found["why_no_agent"]) == (
            [], "The agent cannot be written to now. Look at its conversation.")

    def test_the_one_that_changes_this_page_is_first(self, mac):
        mac.works("s1", "Round the sums")
        mac.works("s2", "Print the letters")
        mac.touches["s2"] = {"design/tokens.rst"}
        assert [one["session"] for one in mac.notes()["agents"]] == ["s2", "s1"]
        assert [one["session"] for one in mac.notes(page="index")["agents"]] == ["s1", "s2"]

    def test_the_task_that_sorts_the_notes_is_none_of_them(self, mac):
        """It works on no document, and nobody could take back what it was told."""
        mac.works("s9", "Sort your notes")
        mac.entries = [entry("Q1", ref=SORTING, state=STARTED, session="s9")]
        mac.starts = [start("Q1", "s9", ref=SORTING)]
        assert (mac.notes()["agents"], mac.notes()["why_no_agent"]) == ([], None)
        assert mac.tell("s9", status=409)
        mac.works("s1", "Round the sums")
        assert [one["session"] for one in mac.notes()["agents"]] == ["s1"]

    def test_one_whose_work_has_landed_is_not_under_way(self, mac):
        mac.works()
        mac.talks.rows[0]["signals"] = [{"kind": "teardown_pending", "cause": "", "alert": False,
                                         "severity": "low", "detail": "", "key": "k"}]
        assert (mac.notes()["agents"], mac.notes()["why_no_agent"]) == ([], None)
        assert mac.tell(status=409) == said.AGENT_GONE

    def test_it_reaches_the_agent_once_and_nothing_of_it_is_kept(self, mac):
        mac.works()
        first, second = mac.tell(), mac.tell()
        assert first["id"] == second["id"] and first["text"] == self.TEXT
        assert (first["says"], first["back"], first["tone"]) == ("Sending", "Undo", "plain")
        (told,) = mac.notes()["told"]
        assert (told["place"], told["heading"], told["sent"]["text"]) == ("s1", "Part 1", None)
        mac.talks.sleep(6)
        mac.talks.sender.tick()
        assert [text for _, _, text in mac.talks.talk.typed] == [self.TEXT]
        assert mac.notes()["notes"] == [] and "Make it an hour" not in mac.everything_kept()
        assert "Make it an hour" not in json.dumps(mac.talks.lines)

    def test_with_no_sentence_it_says_only_where(self, mac):
        mac.works()
        assert mac.tell(quote="")["text"] == (
            "A note on “Part 1” in the document “Access” (design/tokens.rst):\n\nMake it an hour.")

    def test_it_is_undone(self, mac):
        mac.works()
        sent = mac.tell()
        assert mac.tap("/notes/untell", {"id": sent["id"]})["says"] == "Taken back. Nothing was sent."
        assert mac.notes()["told"] == []
        mac.talks.sleep(6)
        mac.talks.sender.tick()
        assert mac.talks.talk.typed == []
        assert mac.tap("/notes/untell", {"id": sent["id"]}, 404) == "This is not here any more."
        assert mac.tell(once="another")["says"] == "Sending"

    def test_one_that_was_undone_is_not_sent_by_a_late_second_tap(self, mac):
        mac.works()
        mac.tap("/notes/untell", {"id": mac.tell()["id"]})
        assert mac.tell(status=409) == said.not_sent("nonce")

    def test_it_is_too_late_to_take_back(self, mac):
        mac.works()
        sent = mac.tell()
        mac.talks.sleep(6)
        mac.talks.sender.tick()
        assert mac.tap("/notes/untell", {"id": sent["id"]}, 409) == (
            "It is on its way already and cannot be taken back.")

    def test_a_message_of_the_conversation_is_not_the_notes(self, mac):
        assert mac.tap("/notes/untell", {"id": "somebody-elses"}, 404) == said.not_sent("unknown")

    def test_someone_who_types_on_the_mac(self, mac):
        mac.works()
        mac.talks.talk.looks = [RecordedLook(digest="a", empty=False)] * 400
        mac.tell()
        mac.talks.sleep(6)
        mac.talks.sender.tick()
        (told,) = mac.notes()["told"]
        assert told["sent"]["says"] == "Not sent: someone is typing on the Mac."
        assert told["sent"]["again"] and told["sent"]["tone"] == "bad"
        mac.talks.sleep(talk.FINISHED_SHOWN + 1)
        assert mac.notes()["told"] == []

    @pytest.mark.parametrize("sent, status, says", [
        ({"words": " "}, 400, "There is nothing written yet. Nothing was sent."),
        ({"words": "x" * 2001}, 400, "A note holds at most 2000 letters. Nothing was sent."),
        ({"project": "elsewhere"}, 404, said.NOT_REGISTERED), ({"page": "nowhere"}, 404, said.NO_PAGE),
        ({"session": "s7"}, 409, "This task is not under way any more. Nothing was sent."),
        ({"words": "a\tb"}, 400, "A message holds letters and new lines only. Nothing was sent.")])
    def test_what_is_not_sent(self, mac, sent, status, says):
        mac.works()
        assert mac.tell(status=status, **sent) == says
        assert mac.talks.sender._sends == {} and mac.notes()["told"] == []

    def test_one_that_cannot_be_written_to_any_more(self, mac):
        mac.works(tty=None)
        assert mac.tell(status=409) == said.NO_AGENT

    def test_a_mac_that_cannot_be_read(self, mac, capsys):
        mac.works()
        object.__setattr__(mac.lent, "document", lambda: (_ for _ in ()).throw(OSError("down")))
        assert mac.tell(status=503) == "The Mac cannot be read now. Try again in a moment."
        assert mac.notes()["why_no_agent"] == said.NO_AGENT

    def test_another_device_is_not_told_of_it(self, mac):
        mac.works()
        mac.tell()
        assert mac.library._notes._sendings("other", BILLING, PAGE, mac.library._notes._page(
            BILLING, PAGE)) == ()

    def test_only_the_last_ones_are_remembered(self, mac, monkeypatch):
        monkeypatch.setattr(notes, "_TOLD_MOST", 2)
        mac.works()
        for number in range(4):
            mac.tell(once=f"t{number}")
        assert len(mac.library._notes._told) == 2


class TestWhatBecameOfAMessage:
    @pytest.mark.parametrize("state, reason", [
        *SENT.values(), (talk.DUE, None), (talk.DROPPED, talk.WHY_RING), (talk.REFUSED, None),
        *((talk.REFUSED, why) for why in said._NOT_SENT), (talk.REFUSED, "nobody knows")])
    def test_it_is_said_as_in_the_conversation(self, state, reason):
        one = send(state, reason)
        assert said.sent(one, "x") == talkwords.sent(one, True, "x")

    @pytest.mark.parametrize("reason", [*said._REFUSED, *said._NOT_SENT])
    def test_and_so_is_why_nothing_was_sent(self, reason):
        assert said.not_sent(reason) == talkwords.refused(reason)

    def test_every_reason_the_talker_has_for_a_message_is_known(self):
        others = {talk.WHY_ENDED, talk.WHY_ASKING, talk.WHY_ANSWERED, talk.WHY_ANSWER,
                  talk.WHY_PROMPT, talk.WHY_SETTINGS}
        assert set(talkwords._NOT_SENT) - others == set(said._NOT_SENT)


# -- the words -----------------------------------------------------------------------------------


@pytest.mark.parametrize("module", [notes, said])
def test_the_apps_own_words(module):
    assert old_words(in_the_source_of(module)) == []


# -- in the library ------------------------------------------------------------------------------


class TestInTheLibrary:
    def test_the_tasks_behind_a_page_answer_through_it(self, mac):
        """The library asks once more where a newer edition took the place of the one read."""
        from invariant.oracle.reads import OPEN_ITEM, Item

        mac.items = {"IDEA_7": Item("Tokens last an hour", OPEN_ITEM, ("DEC_1",))}
        mac.entries = [entry("Q1", ref="IDEA_7")]
        found = mac.ask("/documents/tasks", project=BILLING, page=PAGE)
        assert [(task["title"], task["says"]) for task in found["tasks"]] == [
            ("Tokens last an hour", "On the line.")]
        reads = mac.reads()
        (action,) = mac.library.contribution().actions(reads.projects[0].tasks[0], reads)
        assert action.opens.query == {"project": BILLING, "page": PAGE, "place": "DEC_1"}

    def test_the_row_stands_on_a_tasks_own_screen(self, mac, tmp_path):
        """The library's own steps, beside those the screen has of the task."""
        there = TaskMac(tmp_path / "task", entries=[entry(
            "Q1", session="s1", state="started", increment="DEC_1#1")])
        assert "Read its design" not in [step.title for step in there.look().more]
        there.features.append(mac.library.contribution())
        (row,) = [step for step in there.look().more if step.title == "Read its design"]
        assert row.says == "The page in the Library it is built from."
        assert row.action.opens == Opens("screen", "page", {
            "project": BILLING, "page": PAGE, "place": "DEC_1"})

    def test_whether_an_items_work_is_over(self, mac):
        from invariant.oracle.reads import CLOSED, DELIVERED, OPEN_ITEM, Item

        mac.items = {name: Item(name, name) for name in (OPEN_ITEM, DELIVERED, CLOSED)}
        over = mac.library._over(mac.lent)
        assert [over(BILLING, name) for name in (OPEN_ITEM, DELIVERED, CLOSED, "gone")] == [
            False, True, True, None]
        assert over("elsewhere", OPEN_ITEM) is None

    def test_the_notes_are_not_packed_and_the_tasks_are(self, mac):
        packs = {(e.route.method, e.route.path): (e.packs, e.cap) for e in mac.library.group().endpoints}
        assert packs["GET", "/documents/tasks"] == (True, None)
        for route in (("GET", "/notes"), ("POST", "/notes"), ("POST", "/notes/change"),
                      ("POST", "/notes/tell"), ("POST", "/notes/untell")):
            assert packs[route] == (False, 16 << 10)

    def test_without_what_the_notes_need_the_library_has_its_documents_alone(self, tmp_path):
        library = docs.Mac(tmp_path).library
        found = library.contribution()
        assert found.cards is found.actions is found.steps is None
        assert found.background is library._builds
        assert not [e for e in library.group().endpoints if "notes" in e.route.path]

    def test_a_build_of_half_an_hour_delays_no_note(self, mac):
        """Each has a thread of its own, begun and ended together."""
        building, done, handed = threading.Event(), threading.Event(), threading.Event()

        class Builder:
            def start(self):
                self.thread = threading.Thread(target=self.build, daemon=True)
                self.thread.start()

            def build(self):
                building.set()
                done.wait(30)

            def close(self):
                done.set()
                self.thread.join(10)

        class Line(StandIn):
            def hand(self, project):
                entry = super().hand(project)
                handed.set()
                return entry

        mac.book._sorter = Line()
        both = Together(Builder(), mac.book)
        assert isinstance(mac.library.contribution().background, Together)
        both.start()
        try:
            assert building.wait(10)
            mac.keep()
            assert handed.wait(10) and not done.is_set()
        finally:
            both.close()
        assert mac.book.of(BILLING)[0].asked == "Q1"

    def test_one_that_fails_keeps_none_of_the_others_from_its_turn(self):
        told = []

        class Work:
            def __init__(self, name, fails=False):
                self.name, self.fails = name, fails

            def start(self):
                told.append(f"{self.name} begins")
                if self.fails:
                    raise OSError(self.name)

            def close(self):
                told.append(f"{self.name} ends")
                if self.fails:
                    raise OSError(self.name)

        both = Together(Work("a", fails=True), Work("b"))
        for call in (both.start, both.close):
            with pytest.raises(OSError, match="a"):
                call()
        assert told == ["a begins", "b begins", "b ends", "a ends"]


@pytest.mark.parametrize("gb, says", [
    (44, "Nothing starts on the line now; the line says why."), (50, "That starts by itself soon."),
    (None, "That starts by itself soon.")])
def test_a_note_that_waits_for_space_is_promised_no_start(mac, gb, says):
    """The line is held for want of space before the chain has written that down."""
    _sorting(space=Space(None if gb is None else gb * GB))(mac, mac.keep()["note"]["id"])
    assert mac.note()["says"] == f"Waits to be sorted. {says}"

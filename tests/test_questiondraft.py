"""ADR-045 increment 8: when what an agent wrote is a whole question.

``core/questiondraft``: the parts of a question, every way one can be missing
or wrong, what is attached told by its content, the record made of it, and
what a reply may add (DEC_ADR_045_D19, DEC_ADR_045_I8). The made-up question
here is the one the other tests of questions file.
"""

from __future__ import annotations

import hashlib
import struct
import zlib
from dataclasses import replace

import pytest

from invariant.core import questiondraft as d
from invariant.core import questions as q
from invariant.core.questiondraft import Draft, build, lacking, loaded, unread, wanted
from invariant.core.questions import Asker, Question

BILLING = Asker(project="/work/billing", project_name="Billing", session="s-1",
                session_name="Draw the lines", host="window-1")


def png(width=2, height=1) -> bytes:
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(
            ">I", zlib.crc32(kind + data))

    rows = (b"\0" + bytes(width)) * height
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


FILES = {"shots/small.png": png(), "notes.md": b"# What was tried\n",
         "architecture/panel": b"Tokens\n======\n"}


def parts(**changes):
    """A whole question; ``None`` takes a part away."""
    whole = {
        "question": "How should the finished tasks be drawn?",
        "about": "The page draws each project as a line of tasks.",
        "why_now": "The line is built next. The history goes on without it.",
        "choices": [
            {"title": "Smaller", "leads_to": "More of them fit on a phone.", "picture": "small"},
            {"title": "As large as the others", "leads_to": "Easier to tap, and only two fit.",
             "signature": True}],
        "recommends": {"choice": 1, "why": "You look for what comes, not for what is done."},
        "many": False, "language": "en",
        "attached": [
            {"name": "small", "file": "shots/small.png", "caption": "Finished tasks drawn smaller"},
            {"name": "notes", "file": "notes.md", "caption": "What was tried"},
            {"name": "page", "page": "architecture/panel", "section": "Tokens",
             "caption": "The colours"}],
    }
    whole.update(changes)
    return {key: value for key, value in whole.items() if value is not None}


def draft(raw=None, files=None, **changes) -> Draft:
    raw = parts(**changes) if raw is None else raw
    held = FILES if files is None else files
    return Draft(raw, tuple(
        loaded(want, held[want.source]) if want.source in held
        else unread(want, "it is not there") for want in wanted(raw)))


def question(**changes) -> Question:
    made = build(draft(), id="0123456789ab", asker=BILLING, filed=100.0)
    return replace(made, **changes)


def lacks(**changes) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for lack in lacking(draft(**changes)):
        assert lack.says and lack.would_do
        found.setdefault(lack.part, []).append(lack.says)
    return found


OPEN = {"helps": "A name of one or two words.", "example": "Line map"}
CHOICE = {"title": "Bigger", "leads_to": "Fewer fit."}


# -- a whole question -----------------------------------------------------------------


def test_a_whole_question_lacks_nothing_and_is_built_with_everything_attached():
    whole = draft()
    assert lacking(whole) == ()
    made = build(whole, id="0123456789ab", asker=BILLING, filed=100.0, batch="b", place="1 of 3")
    assert made.state == q.OPEN and made.filed == 100.0 and made.place == "1 of 3"
    assert (made.project_name, made.session, made.host) == ("Billing", "s-1", "window-1")
    assert [c.title for c in made.choices] == ["Smaller", "As large as the others"]
    assert [c.signature for c in made.choices] == [False, True]
    assert made.recommends.choice == 1 and made.recommends.answer is None
    small, notes, page = made.attached
    assert (small.kind, small.type, small.width, small.height) == ("picture", "png", 2, 1)
    assert (notes.kind, notes.type) == ("text", "text")
    assert (page.kind, page.page, page.section) == ("page", "architecture/panel", "Tokens")
    assert set(d.files_of(whole)) == {a.file for a in made.attached}
    assert notes.file == hashlib.sha256(FILES["notes.md"]).hexdigest()


def test_an_open_question_has_a_proposed_answer_in_place_of_choices():
    whole = draft(choices=None, open=OPEN, attached=None,
                  recommends={"answer": "Line map", "why": "It says what it shows."})
    assert lacking(whole) == ()
    made = build(whole, id="0123456789ab", asker=BILLING, filed=1.0)
    assert made.open.example == "Line map" and made.recommends.answer == "Line map"
    assert made.choices == () and made.recommends.choice is None


def test_many_and_language_may_be_left_out():
    made = build(draft(many=None, language=None), id="0123456789ab", asker=BILLING, filed=1.0)
    assert lacks(many=None, language=None) == {}
    assert made.many is False and made.language == "en"


# -- each part, wrong in each way --------------------------------------------------------


@pytest.mark.parametrize(("changes", "part", "says"), [
    ({"question": None}, "question", "is empty"),
    ({"question": "  "}, "question", "is empty"),
    ({"question": "One\nand two?"}, "question", "more than one line"),
    ({"question": 3}, "question", "is not text"),
    ({"about": None}, "about", "is empty"),
    ({"about": ["a"]}, "about", "is not text"),
    ({"why_now": ""}, "why_now", "is empty"),
    ({"choices": None}, "choices", "neither choices nor an open question"),
    ({"choices": "Smaller"}, "choices", "is not a list"),
    ({"choices": [CHOICE]}, "choices", "only one"),
    ({"choices": []}, "choices", "there is none"),
    ({"choices": [CHOICE, "Smaller"]}, "choices", "choice 2 is not"),
    ({"choices": [CHOICE, {"title": "Smaller"}]}, "choices", "choice 2: leads_to is empty"),
    ({"choices": [CHOICE, {"leads_to": "More fit."}]}, "choices", "choice 2: title is empty"),
    ({"choices": [CHOICE, {"title": "bigger. ", "leads_to": "None fits."}]}, "choices",
     "choices 1 and 2 say the same"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "fewer  fit"}]}, "choices",
     "choices 1 and 2 say the same"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "More fit.", "picture": "gone"}]},
     "choices", "choice 2: its picture 'gone' is not attached"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "More fit.", "picture": "notes"}]},
     "choices", "choice 2: 'notes' is not a picture"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "More fit.", "signature": "yes"}]},
     "choices", "choice 2: signature"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "More fit.", "cost": "low"}]},
     "choices", "choice 2: 'cost' is no part"),
    ({"open": OPEN}, "open", "both choices and an open question"),
    ({"choices": None, "open": "words"}, "open", "is not"),
    ({"choices": None, "open": {"helps": "A name."}}, "open", "example is empty"),
    ({"choices": None, "open": {"example": "Line map"}}, "open", "helps is empty"),
    ({"choices": None, "open": {**OPEN, "hint": "x"}}, "open", "'hint' is no part"),
    ({"recommends": None}, "recommends", "is missing"),
    ({"recommends": "Smaller"}, "recommends", "is not"),
    ({"recommends": {"why": "It is better."}}, "recommends", "names no choice"),
    ({"recommends": {"choice": 3, "why": "It is better."}}, "recommends", "there is no choice 3"),
    ({"recommends": {"choice": True, "why": "It is better."}}, "recommends", "names no choice"),
    ({"recommends": {"choice": "Smaller", "why": "It is better."}}, "recommends",
     "names no choice"),
    ({"recommends": {"choice": 1}}, "recommends", "why is empty"),
    ({"recommends": {"choice": 1, "why": "Good.", "answer": "x"}}, "recommends",
     "'answer' belongs to an open question"),
    ({"choices": None, "open": OPEN, "recommends": {"why": "Good."}}, "recommends",
     "answer is empty"),
    ({"choices": None, "open": OPEN, "recommends": {"choice": 1, "answer": "A", "why": "Good."}},
     "recommends", "'choice' belongs to a question with choices"),
    ({"many": "yes"}, "many", "is not yes or no"),
    ({"language": False}, "language", "is not a language"),
    ({"language": "English"}, "language", "is not a language"),
    ({"attached": {"small": "x"}}, "attached", "is not a list"),
    ({"attached": [None]}, "attached", "attachment 1 is not"),
    ({"urgency": "high"}, "other keys", "'urgency'"),
])
def test_each_part_that_is_missing_or_wrong_is_named(changes, part, says):
    found = lacks(**changes)
    assert any(says in one for one in found.get(part, [])), found


@pytest.mark.parametrize(("entry", "says"), [
    ({"file": "notes.md", "caption": "Tried"}, "name is empty"),
    ({"name": "n", "file": "notes.md"}, "caption is empty"),
    ({"name": "n", "caption": "Tried"}, "neither a file nor a page"),
    ({"name": "n", "caption": "Tried", "file": "notes.md", "page": "architecture/panel"},
     "both a file and a page"),
    ({"name": "n", "caption": "Tried", "file": "gone.md"}, "cannot be read: it is not there"),
    ({"name": "n", "caption": "Tried", "file": "notes.md", "section": "Tokens"},
     "a section belongs to a page"),
    ({"name": "n", "caption": "Tried", "file": "notes.md", "alt": "x"}, "'alt' is no part"),
    ({"name": "n", "caption": "Tried", "file": 3}, "file is not text"),
])
def test_each_thing_attached_is_named_when_it_is_wrong(entry, says):
    choices = [CHOICE, {"title": "Smaller", "leads_to": "More fit."}]
    found = lacks(attached=[entry], choices=choices)["attached"]
    assert any(says in one and one.startswith("attachment 1") for one in found), found


def _attached(data: bytes, **files):
    raw = parts(choices=[CHOICE, {"title": "Smaller", "leads_to": "More fit."}],
                attached=[{"name": "n", "file": "n", "caption": "Tried"}])
    return [lack.says for lack in lacking(draft(raw, {"n": data}))]


@pytest.mark.parametrize(("data", "says"), [
    (b"%PDF-1.7 x", "a PDF"),
    (b"<?xml version='1.0'?>\n<!-- x -->\n<svg xmlns='x'/>", "a drawing or a web page"),
    (b"\xef\xbb\xbf <!DOCTYPE html><p>", "a drawing or a web page"),
    (b"<html>", "a drawing or a web page"),
    (b"\x00\x01\x02", "neither a picture nor a text"),
    (b"\xff\xfe\xfd", "neither a picture nor a text"),
    (b"", "it is empty"),
    (png()[:-9], "not whole"),
    (b"a" * 200_001, "too long"),
])
def test_what_is_attached_is_told_by_its_content(data, says):
    found = _attached(data)
    assert len(found) == 1 and says in found[0], found


def test_a_text_that_only_speaks_of_markup_is_a_text():
    assert _attached(b"diff --git a/x b/x\n+<svg>\n") == []
    assert _attached("Größer".encode()) == []


def test_a_name_is_given_once_and_there_is_a_most_of_everything(monkeypatch):
    entry = {"name": "small", "file": "shots/small.png", "caption": "Smaller"}
    assert any("'small' is the name of two" in one for one in lacks(attached=[entry, entry])[
        "attached"])
    many = [{**entry, "name": f"n{i}"} for i in range(11)]
    assert any("11" in one and "ten" in one for one in lacks(attached=many)["attached"])
    monkeypatch.setattr(d, "MOST_BYTES", 50)
    assert any("too much together" in one for one in lacks()["attached"])


@pytest.mark.parametrize(("changes", "part"), [
    ({"question": "Shall `git push` go on?"}, "question"),
    ({"about": "See IDEA_057 for it."}, "about"),
    ({"why_now": "The build of web.py waits."}, "why_now"),
    ({"choices": [CHOICE, {"title": "Use --force", "leads_to": "It is done."}]}, "choices"),
    ({"choices": [CHOICE, {"title": "Smaller", "leads_to": "As /etc/hosts says."}]}, "choices"),
    ({"choices": None, "open": {"helps": "See https://example.org/a.", "example": "A"}}, "open"),
    ({"choices": None, "open": {"helps": "A name.", "example": "keep_days"}}, "open"),
    ({"recommends": {"choice": 1, "why": "As 9cc56a8d did."}}, "recommends"),
    ({"attached": [{"name": "small", "file": "shots/small.png", "caption": "small.png"}]},
     "attached"),
])
def test_every_text_is_held_to_plain_words(changes, part):
    assert any("holds the" in one for one in lacks(**changes)[part])


def _would_do(**changes) -> str:
    return " ".join(lack.would_do for lack in lacking(draft(**changes)) if "holds" in lack.says)


def test_a_reference_is_told_what_would_do_for_it():
    assert "say it by its caption: “Finished tasks drawn smaller”" in _would_do(
        about="See shots/small.png for it.")
    assert "say it by its caption: “Finished tasks drawn smaller”" in _would_do(
        about="See small.png for it.")
    assert "say it by its caption: “The colours”" in _would_do(
        about="See docs/architecture/panel.rst for it.")
    assert "attach it" in _would_do(about="See other.png for it.")
    assert "a link is no attachment" in _would_do(about="See https://example.org/a for it.")
    assert "what it is in words" in _would_do(about="See IDEA_057 for it.")
    assert "what it does in words" in _would_do(about="Run `make all` for it.")


def test_all_that_is_wrong_is_named_at_once_in_the_order_of_the_parts():
    found = lacking(Draft({"about": "See a.png.", "extra": 1}, ()))
    assert [lack.part for lack in found] == [
        "question", "about", "why_now", "choices", "recommends", "other keys"]
    assert len(lacking(Draft({}, ()))) == 5


def test_what_cannot_even_be_shown_bars_the_question():
    def barred(**changes):
        return {lack.part for lack in lacking(draft(**changes)) if lack.bars}

    assert barred(question=None) == {"question"}
    assert barred(choices=[CHOICE, "x"]) == {"choices"}
    assert barred(about=None, recommends=None) == set()


def test_a_question_shown_with_a_mark_keeps_what_it_lacks_and_leaves_out_what_is_not_there():
    marked = draft(about=None, recommends={"choice": 9, "why": "Good."}, many="x", language=1,
                   choices=[{**CHOICE, "picture": "gone"}, {"title": "Smaller"}],
                   attached=[{"name": "n", "file": "gone.md", "caption": "Tried"}, 3])
    made = build(marked, id="0123456789ab", asker=BILLING, filed=1.0, lacks=lacking(marked))
    assert made.about == "" and made.recommends is None and made.attached == ()
    assert made.choices[0].picture is None and made.choices[1].leads_to == ""
    assert made.many is False and made.language == "en"
    assert {one["part"] for one in made.lacks} == {
        "about", "choices", "recommends", "many", "language", "attached"}


@pytest.mark.parametrize("document", [None, [], {}, {"questions": []}, {"questions": "x"},
                                      {"questions": [3]}, {"question": "x"},
                                      {"questions": [{}], "note": "x"}])
def test_a_file_that_holds_no_questions_is_refused(document):
    with pytest.raises(d.NotAQuestion):
        d.entries(document)


def test_a_file_holds_one_question_or_several():
    assert d.entries({"questions": [parts(), parts()]}) == (parts(), parts())


# -- what a reply adds -------------------------------------------------------------------


def test_a_draft_of_what_is_filed_is_whole_again():
    """What a reply adds is judged with the rest of the question around it."""
    again = d.draft_of(question())
    assert lacking(again) == ()
    more = d.added(question(), {"choices": [{"title": "None at all", "leads_to": "It is empty."}]},
                   ())
    assert lacking(more) == ()
    doubled = d.added(question(), {"choices": [{"title": "Smaller", "leads_to": "Again."}]}, ())
    assert [lack.part for lack in lacking(doubled)] == ["choices"]


def test_a_reply_answers_and_may_add_but_is_held_to_the_same_words():
    def said(more, held=()):
        return [(lack.part, lack.says) for lack in d.lacking_reply(question(), more, held)]

    assert said({"words": "Because more of them fit. You decide."}) == []
    assert said({"words": "Yes.", "choices": [{"title": "None", "leads_to": "It is empty."}]}) == []
    assert said({}) == [("words", "is empty")]
    assert said({"words": "See a.png."}) == [("words", "holds the file a.png")]
    assert said({"words": "Yes.", "question": "Other?"}) == [
        ("words", "'question' is no part of it")]
    assert said({"words": "Yes.", "choices": "None"})[0][0] == "choices"
    want = d.Wanted(1, "big", "Drawn large", "big.png", None, None)
    more = {"words": "See it drawn large.",
            "attached": [{"name": "big", "file": "big.png", "caption": "Drawn large"}]}
    assert said(more, (loaded(want, png(3, 3)),)) == []
    assert said(more, (unread(want, "it is not there"),)) == [
        ("attached", "attachment 4: cannot be read: it is not there")]


def test_a_reply_is_not_blamed_for_what_the_question_lacked():
    marked = draft(about=None)
    thin = build(marked, id="0123456789ab", asker=BILLING, filed=1.0, lacks=lacking(marked))
    assert d.lacking_reply(thin, {"words": "Because."}, ()) == ()

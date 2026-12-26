"""The types the Library speaks in, the user's notes and the tasks behind a page among them
(ADR-045 I24B): field by field, whose the routes are, and that what was there before is as it
was, so that an app built before reads every answer it knows.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from invariant.oracle.contract import FEATURES, __main__, sessions, shared
from invariant.oracle.contract import documents as contract
from invariant.oracle.contract.check import Mismatch
from invariant.oracle.contract.core import document, read, schema_of, to_json

TYPES = [
    (contract.NoteItem, "id title"),
    (contract.Note, "id place heading quote words at says tone may opens item open"),
    (contract.NoteAgent, "session title"),
    (contract.Told, "place heading sent"),
    (contract.Notes, "asked becomes why_not most most_quoted notes agents why_no_agent told"),
    (contract.NoteSent, "once project page need place heading quote words"),
    (contract.NoteChanged, "id do words"),
    (contract.NoteKept, "note refused marks"),
    (contract.NoteTold, "once session project page place heading quote words"),
    (contract.NoteUntold, "id"),
    (contract.TaskBehind, "key title says opens"),
    (contract.TasksBehind, "tasks shown more"),
]
#: What its file had before the notes came, and its digest then.
BEFORE = (
    "BlockChange", "BlockRead", "Book", "BookPages", "Books", "Detail", "Draft", "Entry", "Folded",
    "Fresh", "Hit", "HitRow", "Hits", "Leaf", "Looked", "NeedLink", "NeedLinks", "NeedRead",
    "NodeRead", "PageRead", "PartRead", "Piece", "View", "ViewGroup", "ViewPart", "ViewSubject")
AS_THEY_WERE = "76c983eb60be000a9c3de077aa8a4770cfe381dc7cc9f8e94208e91242f782d2"


def _definition(kind) -> dict:
    return schema_of(kind)["$defs"][kind.__name__]


@pytest.mark.parametrize("kind, fields", TYPES, ids=[k.__name__ for k, _ in TYPES])
def test_each_type_has_its_fields(kind, fields):
    said = _definition(kind)
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


def test_what_can_be_done_with_a_note():
    assert _definition(contract.Note)["properties"]["may"]["items"]["enum"] == [
        "change", "take_back", "try"]
    assert _definition(contract.NoteChanged)["properties"]["do"]["enum"] == [
        "change", "take_back", "try"]
    assert _definition(contract.Note)["properties"]["tone"]["enum"] == ["plain", "warn"]


def test_its_routes():
    shown = document(contract.FEATURE)
    assert contract.FEATURE in FEATURES and shown["x-owner"] == "oracle-documents"
    assert [(r["method"], r["path"].removeprefix("/api/v1")) for r in shown["x-routes"]] == [
        ("GET", "/documents"), ("GET", "/documents/book"), ("GET", "/documents/page"),
        ("GET", "/documents/part"), ("GET", "/documents/picture"), ("GET", "/documents/search"),
        ("GET", "/documents/view"), ("POST", "/documents/looked"),
        ("GET", "/documents/tasks"), ("GET", "/notes"), ("POST", "/notes"),
        ("POST", "/notes/change"), ("POST", "/notes/tell"), ("POST", "/notes/untell")]


def test_every_older_definition_is_as_it_was():
    kept = json.loads((__main__.DEFAULT / "documents.schema.json").read_text(encoding="utf-8"))
    said = json.dumps({name: kept["$defs"][name] for name in BEFORE}, sort_keys=True)
    assert hashlib.sha256(said.encode()).hexdigest() == AS_THEY_WERE
    assert set(kept["$defs"]) - set(BEFORE) == {
        *(kind.__name__ for kind, _ in TYPES), "Sent", "Opens"}


def test_the_files_the_app_reads_are_of_today():
    assert __main__.stale(__main__.DEFAULT) == []


def test_what_is_sent_to_an_agent_is_told_of_as_in_its_conversation():
    assert contract.Sent is sessions.Sent and contract.Opens is shared.Opens
    assert contract.POST_NOTE_TELL.answer is contract.POST_NOTE_UNTELL.answer is sessions.Sent


@pytest.mark.parametrize("change", [
    {"id": "a", "do": "change", "words": "The other date."},
    {"id": "a", "do": "take_back", "words": None}, {"id": "a", "do": "try", "words": None}])
def test_a_change_carries_words_where_it_changes_them(change):
    assert to_json(read(contract.NoteChanged, change)) == change


@pytest.mark.parametrize("change", [
    {"id": "a", "do": "change", "words": None}, {"id": "a", "do": "try", "words": "x"},
    {"id": "a", "do": "file", "words": None}])
def test_and_none_where_it_does_not(change):
    with pytest.raises((ValueError, Mismatch)):
        read(contract.NoteChanged, change)


def test_how_long_a_note_may_be():
    assert (contract.WORDS_MOST, contract.QUOTE_MOST) == (2000, 300)

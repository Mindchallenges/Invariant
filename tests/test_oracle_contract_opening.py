"""The contract of a conversation opened by hand (ADR-045 I26D): field by field, whose its
routes are, and that what the host draws of a change takes a plan of one as it is."""

from __future__ import annotations

import pytest

from invariant.oracle.contract import opening, sessions, shared
from invariant.oracle.contract.check import Mismatch
from invariant.oracle.contract.core import BASE, document, read, schema_of, to_json

PLANNED = "turn refused where was becomes locked says warning steps signing"
WANTED = {"project": "/billing", "name": "Look at the slow report",
          "words": "Why is it so slow?\nStart with the sums.", "model": "opus"}


@pytest.mark.parametrize("kind, fields", [
    (opening.NewTalk, "says project name tint unread model_says models most most_name"),
    (opening.Opening, "project name words model"),
    (opening.OpeningPlan, f"{PLANNED} name checked marks technical"),
    (opening.Opened, "change conversation waits"),
], ids=lambda value: getattr(value, "__name__", ""))
def test_each_type_has_the_records_fields(kind, fields):
    said = schema_of(kind)["$defs"][kind.__name__]
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


def test_its_routes_are_those_of_the_tasks_and_conversations():
    shown = document(sessions.FEATURE)
    mine = [(r["method"], r["path"].removeprefix(BASE)) for r in shown["x-routes"]
            if "/conversation/new" in r["path"]]
    assert shown["x-owner"] == "oracle-sessions"
    assert mine == [("GET", "/conversation/new"), ("POST", "/conversation/new/plan"),
                    ("POST", "/conversation/new/open"), ("GET", "/conversation/new/opened"),
                    ("POST", "/conversation/new/sign"), ("POST", "/conversation/new/decline")]


def test_every_answer_after_the_yes_is_how_it_stands():
    after = [route for route in opening.ROUTES if route.answer is opening.Opened]
    assert [route.path.rpartition("/")[2] for route in after] == [
        "open", "opened", "sign", "decline"]


def test_a_plan_of_one_is_a_plan_wherever_one_is_taken():
    """The host's passkey step draws it, and follows it, as any other."""
    assert issubclass(opening.OpeningPlan, shared.Planned)


def test_a_first_message_keeps_its_lines_and_all_but_the_project_can_be_left_out():
    sent = read(opening.Opening, WANTED)
    assert sent.words == "Why is it so slow?\nStart with the sums." and to_json(sent) == WANTED
    nothing = {"project": "/billing", "name": None, "words": None, "model": None}
    assert to_json(read(opening.Opening, nothing)) == nothing


@pytest.mark.parametrize("wrong", [{"project": None}, {"words": 3}, {"effort": "high"}])
def test_what_none_can_be(wrong):
    with pytest.raises(Mismatch):
        read(opening.Opening, {**WANTED, **wrong})

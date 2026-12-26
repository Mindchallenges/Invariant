"""The contract of a task that is added (ADR-045 I26C): field by field, whose its routes
are, and that what the host draws of a change takes a plan of one as it is."""

from __future__ import annotations

import pytest

from invariant.oracle.contract import adding, lines, shared
from invariant.oracle.contract.check import Mismatch
from invariant.oracle.contract.core import BASE, document, read, schema_of, to_json

PLANNED = "turn refused where was becomes locked says warning steps signing"
WANTED = {"project": "/billing", "words": "Send the invoice again.\nTo Ada.", "place": "next",
          "after": None, "route": None, "model": "opus", "effort": None}


@pytest.mark.parametrize("kind, fields", [
    (adding.AfterTask, "key title"),
    (adding.TaskPick, "value says more short locked warning"),
    (adding.TaskPicks, "says picks"),
    (adding.Adding, ("says projects project unread then next ahead after route model effort "
                     "most")),
    (adding.NewTask, "project words place after route model effort"),
    (adding.AddingPlan, f"{PLANNED} title marks"),
    (adding.Added, "change stop off"),
    (shared.ProjectName, "key name tint unread"),
    (shared.RunTurn, "turn"),
    (shared.RunSignature, "request key_id authenticator_data client_data_json signature"),
], ids=lambda value: getattr(value, "__name__", ""))
def test_each_type_has_the_records_fields(kind, fields):
    said = schema_of(kind)["$defs"][kind.__name__]
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


def test_its_routes_are_the_lines():
    shown = document(lines.FEATURE)
    mine = [(r["method"], r["path"].removeprefix(BASE)) for r in shown["x-routes"]
            if "/adding" in r["path"]]
    assert shown["x-owner"] == "oracle-queues"
    assert mine == [("GET", "/adding"), ("POST", "/adding/plan"), ("POST", "/adding/apply"),
                    ("GET", "/adding/added"), ("POST", "/adding/sign"),
                    ("POST", "/adding/decline")]


def test_every_answer_after_the_yes_is_how_it_stands():
    after = [route for route in adding.ROUTES if route.answer is adding.Added]
    assert [route.path for route in after] == [
        "/adding/apply", "/adding/added", "/adding/sign", "/adding/decline"]


def test_a_plan_of_a_task_is_a_plan_wherever_one_is_taken():
    """The host's passkey step draws it, and follows it, as any other."""
    assert issubclass(adding.AddingPlan, shared.Planned)


def test_words_keep_their_lines_on_the_way():
    sent = read(adding.NewTask, WANTED)
    assert sent.words == "Send the invoice again.\nTo Ada." and to_json(sent) == WANTED


@pytest.mark.parametrize("wrong", [{"place": "first"}, {"words": None}, {"project": None}])
def test_what_no_task_can_be(wrong):
    with pytest.raises(Mismatch):
        read(adding.NewTask, {**WANTED, **wrong})


def test_the_hosts_own_file_has_none_of_them():
    """What more than one feature sends is in each one's own file, and the host draws none."""
    named = set(document(shared.FEATURE)["$defs"])
    assert not named & {"RunTurn", "RunSignature", "ProjectName"}

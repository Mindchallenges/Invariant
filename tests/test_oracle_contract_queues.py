"""The types the lines, the actions and the questions speak in (ADR-045 I5, I7, I9).

Each table of the record is written here once more, field by field, so that a
field added, renamed or lost is seen before an app reads it. The three are not
in the package's list yet: their schema files come with the routes.
"""

from __future__ import annotations

import pytest

from invariant.oracle.contract import FEATURES, actions, lines, questions, shared
from invariant.oracle.contract.core import document, read, schema_of, to_json

STOPS = "asks reopening stuck running quiet offer never held waits ready failed finished"
CARDS = ("signature question permission input stuck finished docs lost circle not_started go_ahead loosened later "
         "space loop never problem")
QUESTION = ("id project name tint asked question asks about why_now choices open many attached "
            "talk place following lacks state later put_off answer taken_back speaking technical "
            "turn")

TYPES = [
    (shared.Opens, "kind to query"),
    (shared.Detail, "name value"),
    (shared.Action, "id words confirm opens note"),
    (shared.Card, "key kind project name tint says still since action where session holds"),
    (shared.Count, "id says opens under"),
    (lines.Stop, "key kind count title says opens"),
    (lines.End, "count says at"),
    (lines.Line, "project name tint says tone totals past now next earlier later rests unread"),
    (lines.Suggested, "project name tint says under opens"),
    (lines.Lines, "nothing waits suggested lines resting counts"),
    (lines.Project, "line asked parts waits suggested actions technical"),
    (lines.Stops, "stops end"),
    (lines.StopSheet, "key kind project name tint title stands means actions facts technical opens suggestion"),
    (lines.Suggestion, "text by waiting names later dismissing"),
    (lines.PutOffFor, "words day confirm"),
    (lines.Dismissing, "says names all one then"),
    (lines.SuggestionRow, "key title under"),
    (lines.Suggestions, "project name tint title says rows away put_off"),
    (actions.Confirm, "key title sentence place ends run refused nonce expires technical"),
    (actions.Act, "key nonce"),
    (actions.Job, "id state ok headline line why output over"),
    (questions.Answering, "choices words files spoken turn"),
    (questions.Asking, "words turn"),
    (questions.Later, "when turn"),
    (questions.Kept, "file type width height"),
    (questions.Heard, "id state text choices words says yes why"),
    (questions.Choice, "number title leads_to picture why signs"),
    (questions.OpenAnswer, "helps example answer why"),
    (questions.Attached, "file kind caption width height page section"),
    (questions.Said, "by words at"),
    (questions.Reminder, "when words"),
    (questions.Answered, "choices words files where at until got"),
    (questions.Speaking, "can why_not language"),
    (questions.Question, QUESTION),
]


def _definition(kind) -> dict:
    return schema_of(kind)["$defs"][kind.__name__]


@pytest.mark.parametrize("kind, fields", TYPES, ids=[k.__name__ for k, _ in TYPES])
def test_each_type_has_the_records_fields(kind, fields):
    said = _definition(kind)
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


@pytest.mark.parametrize("kind, field, choices", [
    (shared.Opens, "kind", "screen today stop"),
    (lines.Stop, "kind", STOPS),
    (lines.StopSheet, "kind", STOPS),
    (lines.Line, "tone", "plain warn bad"),
    (shared.Card, "kind", CARDS),
    (actions.Job, "state", "running done"),
    (questions.Attached, "kind", "picture text page"),
    (questions.Said, "by", "you agent"),
    (questions.Later, "when", "hour evening tomorrow now"),
    (questions.Heard, "state", "working done nothing"),
    (questions.Question, "state", "open put_off answered read taken_back"),
])
def test_the_choices_are_the_records(kind, field, choices):
    assert _definition(kind)["properties"][field]["enum"] == choices.split()


@pytest.mark.parametrize("module, owner, routes", [
    (lines, "oracle-queues", [("GET", "/lines"), ("GET", "/line"), ("GET", "/stops"),
                              ("GET", "/stop"), ("GET", "/suggestions"), ("GET", "/budget"), ("GET", "/adding"),
                              ("POST", "/adding/plan"), ("POST", "/adding/apply"),
                              ("GET", "/adding/added"), ("POST", "/adding/sign"),
                              ("POST", "/adding/decline")]),
    (actions, None, [("GET", "/confirm"), ("POST", "/act"), ("GET", "/job")]),
    (questions, "oracle-questions", [
        ("GET", "/questions/<id>"),
        ("GET", "/questions/<id>/files/<file>"), ("POST", "/questions/<id>/answer"),
        ("POST", "/questions/<id>/ask-back"), ("POST", "/questions/<id>/later"),
        ("POST", "/questions/<id>/files"), ("POST", "/questions/<id>/speech"),
        ("GET", "/questions/<id>/speech/<heard>")]),
])
def test_each_features_routes(module, owner, routes):
    shown = document(module.FEATURE)
    assert shown["x-owner"] == owner
    assert [(r["method"], r["path"]) for r in shown["x-routes"]] == [
        (method, "/api/v1" + path) for method, path in routes]
    ends = {r["path"]: r for r in shown["x-routes"]}
    if module is questions:
        assert ends["/api/v1/questions/<id>/files/<file>"]["answer"] == {"bytes": True}
        assert ends["/api/v1/questions/<id>/files"]["request"] == {"bytes": True}


def test_they_are_declared_with_the_rest():
    assert {m.FEATURE.id for m in (lines, actions, questions)} <= {f.id for f in FEATURES}


def test_a_fold_of_cards_goes_out_and_comes_back():
    opens = shared.Opens("stop", "a|stop:Q1", {})
    card = shared.Card("a|stop:Q1", "never", "a", "Billing", 0, "It can never start.", None, 3.0,
                       shared.Action("choose", "Choose what to do", None, opens, None),
                       None, None, ())
    fold = shared.Card("oracle|fold:never", "never", None, None, None, "1 more", None, None, None,
                       None, None, (card,))
    assert read(shared.Card, to_json(fold)) == fold


@pytest.mark.parametrize("confirm, opens", [
    (None, None), ("a|chain:pause", shared.Opens("screen", "", {}))])
def test_an_action_asks_first_or_only_shows(confirm, opens):
    with pytest.raises(ValueError, match="one of confirm and opens"):
        shared.Action("pause", "Pause", confirm, opens, None)

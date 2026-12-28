"""The types of the inspections, the leftovers and the week's budget (ADR-045 I26B), written
here once more field by field, so that one added, renamed or lost is seen before an app reads it."""

from __future__ import annotations

import pytest

from invariant.oracle.contract import (
    FEATURES,
    budget,
    leftovers,
    lines,
    reviews,
    sessions,
)
from invariant.oracle.contract.core import document, read, schema_of, to_json
from invariant.oracle.contract.shared import Opens

LANDING = ("landing project name tint title at says passes counts groups sends most notes "
           "technical")
LEFTOVERS = ("says unread shown closed more_closed landed more_landed conversations more_conversations folders more_folders how "
             "technical")
BUDGET = ("stands says used share limit stops begins goes last line action then hours read reads "
          "counts setting")
TYPES = [
    (reviews.WorthALook, "landing project name tint title at why more"),
    (reviews.LandingRow, "landing project name tint title at says"),
    (reviews.ClearDays, "title says landings"),
    (reviews.Inspections, "says worth shown more clear notes kept technical"),
    (reviews.Finding, "rule title stands says found by before back why_not technical"),
    (reviews.Findings, "id title shown more findings"),
    (reviews.Landing, LANDING),
    (leftovers.LeftTask, "key project name tint title says opens action"),
    (leftovers.LeftConversation, "key project name tint title says last opens action"),
    (leftovers.LeftFolder, "key project name tint title says"),
    (leftovers.Leftovers, LEFTOVERS),
    (budget.Hours, "used share says"),
    (budget.Goes, "first rest"),
    (budget.Budget, BUDGET),
]


def _definition(kind) -> dict:
    return schema_of(kind)["$defs"][kind.__name__]


@pytest.mark.parametrize("kind, fields", TYPES, ids=[k.__name__ for k, _ in TYPES])
def test_each_type_has_the_records_fields(kind, fields):
    said = _definition(kind)
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


@pytest.mark.parametrize("kind, field, choices", [
    (reviews.Finding, "stands", "fail pass na back"),
    (reviews.Findings, "id", "fail pass na"),
    (budget.Budget, "stands", "normal reached ahead unread")])
def test_the_choices_are_the_records(kind, field, choices):
    assert _definition(kind)["properties"][field]["enum"] == choices.split()


def test_the_inspections_are_a_feature_of_their_own():
    assert reviews.FEATURE in FEATURES
    shown = document(reviews.FEATURE)
    assert shown["x-owner"] == "oracle-reviews"
    assert [(r["method"], r["path"]) for r in shown["x-routes"]] == [
        ("GET", "/api/v1/inspections"), ("GET", "/api/v1/landing")]


@pytest.mark.parametrize("feature, route", [
    (sessions.FEATURE, leftovers.GET_LEFTOVERS), (lines.FEATURE, budget.GET_BUDGET)])
def test_the_two_others_are_part_of_the_feature_whose_file_they_stand_in(feature, route):
    assert route in feature.routes
    assert not hasattr(leftovers, "FEATURE") and not hasattr(budget, "FEATURE")


FINDING = {"rule": "r", "title": "Each part has one job", "stands": "pass", "says": None,
           "found": "It has one.", "by": "An agent inspected it.", "before": None,
           "back": "a|review:overturn:s1:r", "why_not": None, "technical": []}


def test_a_finding_can_be_sent_back_or_says_why_not():
    assert to_json(read(reviews.Finding, FINDING)) == FINDING
    refused = {**FINDING, "stands": "back", "back": None, "why_not": "It was sent back."}
    assert read(reviews.Finding, refused).back is None
    for wrong in ({**FINDING, "back": None}, {**FINDING, "why_not": "x"}):
        with pytest.raises(ValueError):
            read(reviews.Finding, wrong)


def test_the_budget_goes_out_and_comes_back_with_and_without_a_reading():
    nothing = budget.Budget(
        "unread", "It cannot be read.", None, None, 80.0, "80 %", None, None, "It was never read.",
        "invariant hooks statusline", None, "Look at it on the Mac.", None, None, None,
        "It counts everything.", None)
    known = budget.Budget(
        "reached", "It is used.", 83.0, "83 %", 80.0, "80 %", "On Monday.",
        budget.Goes("The tasks under way go on.", "What you start by hand still starts."), None,
        None, None, None, budget.Hours(12.0, "12 %", "A second limit."), 3.0, "It counts for a while.",
        "It counts everything.", Opens("screen", "settings", {"project": "a"}))
    for one in (nothing, known):
        assert read(budget.Budget, to_json(one)) == one

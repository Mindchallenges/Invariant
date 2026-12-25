"""What several features say of a change and of the ways past what stops the
work (ADR-045 I13): field by field, what a way may not be, and that the types
that came from the settings are the settings' still.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace

import pytest

from invariant.oracle.contract import FEATURES, __main__, settings, shared
from invariant.oracle.contract.core import document, read, schema_of, to_json

#: The settings' types that moved, as its file had them on the day before.
MOVED = ("PlannedStep", "SigningOffer", "Planned", "SettingAsk", "ChangedStep", "Change")
AS_THEY_WERE = "576440f5e45ecbb7c3b2388fa59f875622b74ab901dca86993e52da5fe0940ff"

FIX = shared.Way(
    "fix", "Fix the cause", "The agent fixes it. You sign nothing.", True, False,
    "The agent changes the work until the rule holds.", None, "This change.", "Nothing.",
    "In the change itself.", "Nothing to undo.", "The rule keeps its meaning.",
    "It takes more time.", None, None, "The agent goes on and fixes it. You sign nothing.")
FILE = replace(
    FIX, id="file", title="Give this file a standing pass", recommended=False,
    when="Right when the rule does not fit what this file is for.",
    follows=shared.Follows(False, "Stays until somebody takes it out.", None))
FORCE = replace(
    FILE, id="force", title="Pass every checkpoint, this once", at_mac=True, line="invariant ...")


@pytest.mark.parametrize("kind, fields", [
    (shared.Follows, "permanent says adds"),
    (shared.Way, ("id title when recommended at_mac does follows reach skips recorded undo good "
                  "cost note line then")),
    (shared.Withheld, "title why"),
    (shared.Ways, "open withheld"),
], ids=lambda value: getattr(value, "__name__", ""))
def test_each_type_has_the_records_fields(kind, fields):
    said = schema_of(kind)["$defs"][kind.__name__]
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


def test_the_ways_go_out_and_come_back():
    ways = shared.Ways((FIX, FILE, FORCE), (shared.Withheld("This line", "It has no line."),))
    assert read(shared.Ways, json.loads(json.dumps(to_json(ways)))) == ways


@pytest.mark.parametrize("wrong", [{"line": "invariant ..."}, {"at_mac": True}])
def test_a_line_is_there_where_a_way_is_only_at_the_mac(wrong):
    with pytest.raises(ValueError, match="has a line where it is only at the Mac"):
        replace(FILE, **wrong)


def test_the_fix_alone_is_recommended():
    with pytest.raises(ValueError, match="nothing follows a fix"):
        replace(FILE, recommended=True)
    with pytest.raises(ValueError, match="one way at most is recommended"):
        shared.Ways((FIX, replace(FIX, id="again")), ())


def test_the_settings_speak_in_the_types_they_had():
    kept = json.loads((__main__.DEFAULT / "settings.schema.json").read_text(encoding="utf-8"))
    said = json.dumps({name: kept["$defs"][name] for name in MOVED}, sort_keys=True,
                      ensure_ascii=False)
    assert hashlib.sha256(said.encode()).hexdigest() == AS_THEY_WERE
    assert (settings.Planned, settings.Change) == (shared.Planned, shared.Change)


def test_the_host_has_them_as_a_file_with_no_route():
    """Its own parts draw them, whichever features there are."""
    assert shared.FEATURE in FEATURES
    shown = document(shared.FEATURE)
    assert (shown["x-owner"], shown["x-routes"]) == (None, [])
    assert set(shown["$defs"]) == {
        "Follows", "Way", "Withheld", "Ways", "Action", "Opens", *MOVED}

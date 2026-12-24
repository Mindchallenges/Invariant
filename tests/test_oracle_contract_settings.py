"""The types the settings speak in (ADR-045 I17, I18), field by field, so that a
field added, renamed or lost is seen before an app reads it. The answers the
app's tests read are held to them here; that they are the engine's of today is
``test_oracle_settings_recorded``'s to say.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from invariant.core import settings as catalogue
from invariant.core.settings_catalogue import LOCKS
from invariant.oracle.contract import FEATURES, settings
from invariant.oracle.contract.core import document, read, schema_of, to_json

RECORDED = json.loads(
    (Path(__file__).parents[1] / "oracle-app/src/plugins/settings/tests/recorded.json")
    .read_text(encoding="utf-8"))

SETTING = ("project name key title says value typed by choices unit source allowed fixed "
           "everywhere lock technical")

TYPES = [
    (settings.SettingsProject, "key name tint unread"),
    (settings.SettingRow, "key name value others lock mac first opens"),
    (settings.SettingsGroup, "id title more rows"),
    (settings.Settings, "asked projects project lock unread groups"),
    (settings.SettingChoice, "value says now locked"),
    (settings.Setting, SETTING),
    (settings.Planning, "project key value everywhere"),
    (settings.PlannedStep, "name refused"),
    (settings.SigningOffer, "can why_not line"),
    (settings.Planned, "turn refused where was becomes locked says warning steps signing"),
    (settings.Applying, "turn"),
    (settings.SettingAsk, "request challenge keys rp_id"),
    (settings.ChangedStep, "name ok why"),
    (settings.Change, "turn state ask says holds steps"),
    (settings.SettingSignature, "request key_id authenticator_data client_data_json signature"),
    (settings.Declining, "turn"),
]


def _definition(kind) -> dict:
    return schema_of(kind)["$defs"][kind.__name__]


@pytest.mark.parametrize("kind, fields", TYPES, ids=[k.__name__ for k, _ in TYPES])
def test_each_type_has_its_fields(kind, fields):
    said = _definition(kind)
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


@pytest.mark.parametrize("kind, field, choices", [
    (settings.SettingRow, "lock", "free looser always none"),
    (settings.Setting, "lock", "free looser always none"),
    (settings.Setting, "by", "choices several number hours entries mapping text nothing"),
    (settings.Change, "state", "working asks done not_done"),
])
def test_the_choices(kind, field, choices):
    assert _definition(kind)["properties"][field]["enum"] == choices.split()


def test_its_routes():
    shown = document(settings.FEATURE)
    assert shown["x-owner"] == "oracle-settings"
    assert [(r["method"], r["path"].removeprefix("/api/v1")) for r in shown["x-routes"]] == [
        ("GET", "/settings"), ("GET", "/setting"), ("POST", "/settings/plan"),
        ("POST", "/settings/apply"), ("GET", "/settings/change"), ("POST", "/settings/sign"),
        ("POST", "/settings/decline")]
    assert settings.FEATURE in FEATURES


def test_a_lock_is_one_the_catalogue_knows():
    assert set(_definition(settings.SettingRow)["properties"]["lock"]["enum"]) == set(LOCKS)


#: Which type each recorded answer is of.
OF = {"lists": settings.Settings, "settings": settings.Setting, "plans": settings.Planned,
      "changes": settings.Change}


@pytest.mark.parametrize("part, name", [
    (part, name) for part in OF for name in RECORDED[part]])
def test_a_recorded_answer_is_one(part, name):
    answer = RECORDED[part][name]
    assert to_json(read(OF[part], answer)) == answer


def test_the_recorded_rows_are_the_catalogues():
    for answer in RECORDED["lists"].values():
        for group in answer["groups"]:
            for row in group["rows"]:
                if not row["key"].startswith("door."):
                    assert row["opens"] is None
                    assert catalogue.find(row["key"]).entry.lock == row["lock"]

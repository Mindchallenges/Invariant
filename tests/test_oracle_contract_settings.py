"""The types the settings speak in (ADR-045 I17, I18, I18B, I19B), field by field, so that a
field added, renamed or lost is seen before an app reads it. The answers the
app's tests read are held to them here; that they are the engine's of today is
``test_oracle_settings_recorded``'s to say.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from invariant.core import settings as catalogue
from invariant.core.settings_catalogue import LOCKS
from invariant.oracle.contract import (
    FEATURES,
    __main__,
    alerts,
    devices,
    rulebook,
    settings,
    shared,
    taskmodel,
)
from invariant.oracle.contract.core import document, read, schema_of, to_json

RECORDED = json.loads(
    (Path(__file__).parents[1] / "oracle-app/src/plugins/settings/tests/recorded.json")
    .read_text(encoding="utf-8"))

SETTING = ("project name key title says value typed by choices unit source allowed fixed "
           "everywhere lock technical")

TYPES = [
    (shared.SettingsProject, "key name tint unread"),
    (settings.SettingRow, "key name value others lock mac first opens"),
    (settings.SettingsGroup, "id title more rows"),
    (settings.Settings, "asked projects project lock unread groups"),
    (settings.SettingChoice, "value says now locked"),
    (settings.Setting, SETTING),
    (settings.Planning, "project key value everywhere"),
    (shared.PlannedStep, "name refused"),
    (shared.SigningOffer, "can why_not line"),
    (shared.Planned, "turn refused where was becomes locked says warning steps signing"),
    (settings.Applying, "turn"),
    (shared.SettingAsk, "request challenge keys rp_id"),
    (shared.ChangedStep, "name ok why"),
    (shared.Change, "turn state ask says holds steps"),
    (settings.SettingSignature, "request key_id authenticator_data client_data_json signature"),
    (settings.Declining, "turn"),
    (shared.WorkChoice, "value says more now locked"),
    (taskmodel.TaskModel,
     "stop project name tint title more joined says models efforts fixed technical"),
    (taskmodel.TaskModelPlanning, "stop model effort"),
    (alerts.Alerts, "on can why_not key says"),
    (alerts.Subscription, "endpoint p256dh auth"),
    (alerts.AlertsOff, "endpoint"),
    (rulebook.RuleRow, "id title says"),
    (rulebook.RuleTopic, "id title says rules"),
    (rulebook.RuleHold, "level says more now why_not"),
    (rulebook.RuleAdding, "holds warning why_not"),
    (rulebook.Rulebook, "asked projects project unread changed topics adding technical"),
    (rulebook.RulePass, "path says"),
    (rulebook.RuleAct, "id title says about warning why_not"),
    (rulebook.Rule, ("id project name tint topic title says asks facts passes acts holds places "
                     "one_line technical")),
    (rulebook.FoundLine, "at text mark"),
    (rulebook.FoundLines, "says lines"),
    (rulebook.RulePlanning, "project act rule path mark level title asks places reason"),
    (rulebook.RulePlanned, ("turn refused where was becomes locked says warning steps signing "
                            "title lines")),
    (devices.TrustedDevice, "id name here says leaves"),
    (devices.StandingPermission, "id line project says"),
    (devices.Devices, "asked devices permissions unlisted signing signers technical"),
    (devices.DevicePlanning, "act device"),
    (devices.DeviceCode, "state link code ends says"),
    (devices.CodeStopping, "turn"),
    (devices.PermissionAsked, "permission nonce"),
    (devices.PermissionBack, "id nonce"),
]
#: What its file had before a task's model and the alerts came, and its digest then.
BEFORE = (
    "Applying", "Change", "ChangedStep", "Declining", "Detail", "Opens", "Planned",
    "PlannedStep", "Planning", "Setting", "SettingAsk", "SettingChoice", "SettingRow",
    "SettingSignature", "Settings", "SettingsGroup", "SettingsProject", "SigningOffer",
)
AS_THEY_WERE = "fbee80a3606bfc353068182e341ef3c4f4c3295d7b987da4cbb13a28f3c2c4a3"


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
    (rulebook.RuleHold, "level", "blocker warn off"),
    (rulebook.RuleAct, "id", "pass hold words remove"),
    (rulebook.RulePlanning, "act", "pass hold words remove add"),
    (devices.DevicePlanning, "act", "trust remove"),
    (devices.DeviceCode, "state", "open used over"),
])
def test_the_choices(kind, field, choices):
    assert _definition(kind)["properties"][field]["enum"] == choices.split()


def test_its_routes():
    shown = document(settings.FEATURE)
    assert shown["x-owner"] == "oracle-settings"
    assert [(r["method"], r["path"].removeprefix("/api/v1")) for r in shown["x-routes"]] == [
        ("GET", "/settings"), ("GET", "/setting"), ("POST", "/settings/plan"),
        ("POST", "/settings/apply"), ("GET", "/settings/change"), ("POST", "/settings/sign"),
        ("POST", "/settings/decline"),
        ("GET", "/settings/task"), ("POST", "/settings/task/plan"),
        ("GET", "/alerts"), ("POST", "/alerts"), ("POST", "/alerts/off"), ("POST", "/alerts/test"),
        ("GET", "/rulebook"), ("GET", "/rulebook/rule"), ("GET", "/rulebook/lines"),
        ("POST", "/rulebook/plan"),
        ("GET", "/devices"), ("POST", "/devices/plan"), ("GET", "/devices/code"),
        ("POST", "/devices/code/stop"), ("GET", "/devices/permission"),
        ("POST", "/devices/permission/remove")]
    assert settings.FEATURE in FEATURES


def test_it_is_the_features_one_file():
    """The app has one file of types a plug-in: a second feature of the same owner would
    write its own over it."""
    assert [f.id for f in FEATURES if f.owner == "oracle-settings"] == ["settings"]
    assert not any(hasattr(module, "FEATURE") 
                   for module in (taskmodel, alerts, rulebook, devices))


def test_every_older_definition_is_as_it_was():
    kept = json.loads((__main__.DEFAULT / "settings.schema.json").read_text(encoding="utf-8"))
    # A project's button is the house rules' too now, which its text says and nothing else.
    button = kept["$defs"]["SettingsProject"]
    button["description"] = button["description"].replace(
        "its settings, or its house rules, cannot", "its settings cannot")
    said = json.dumps({name: kept["$defs"][name] for name in BEFORE}, sort_keys=True,
                      ensure_ascii=False)
    assert hashlib.sha256(said.encode()).hexdigest() == AS_THEY_WERE
    assert set(kept["$defs"]) - set(BEFORE) == {
        "WorkChoice", "TaskModel", "TaskModelPlanning", "Alerts", "Subscription", "AlertsOff",
        "RuleRow", "RuleTopic", "RuleHold", "RuleAdding", "Rulebook", "RulePass", "RuleAct", "Rule",
        "FoundLine", "FoundLines", "RulePlanning", "RulePlanned", "TrustedDevice",
        "StandingPermission", "Devices", "DevicePlanning", "DeviceCode", "CodeStopping",
        "PermissionAsked", "PermissionBack"}


def test_what_two_subjects_say_is_shared_and_what_one_says_is_its_own():
    assert settings.SettingsProject is shared.SettingsProject is rulebook.SettingsProject
    assert "house rules" in shared.SettingsProject.__doc__
    assert not hasattr(shared, "SettingChoice")


def test_a_planned_ruling_is_a_plan_wherever_one_is_taken():
    """The app follows it as it follows a setting's (Liskov): every field of the one is in
    the other, as it is there."""
    plain, ruling = (_definition(kind)["properties"] for kind in (
        shared.Planned, rulebook.RulePlanned))
    assert issubclass(rulebook.RulePlanned, shared.Planned)
    assert {name: ruling[name] for name in plain} == plain


def test_no_answer_says_the_alerts_a_second_time():
    """``/alerts`` has them, so a page of the devices cannot say otherwise."""
    assert "Alerts" not in schema_of(devices.Devices)["$defs"]


def test_a_lock_is_one_the_catalogue_knows():
    assert set(_definition(settings.SettingRow)["properties"]["lock"]["enum"]) == set(LOCKS)


#: Which type each recorded answer is of.
OF = {"lists": settings.Settings, "settings": settings.Setting, "plans": settings.Planned,
      "changes": settings.Change, "tasks": taskmodel.TaskModel, "alerts": alerts.Alerts,
      "rulebooks": rulebook.Rulebook, "rules": rulebook.Rule, "found": rulebook.FoundLines,
      "ruled": rulebook.RulePlanned, "devices": devices.Devices, "codes": devices.DeviceCode,
      "permissions": devices.PermissionAsked}


def test_an_answer_of_every_kind_is_recorded():
    assert set(OF) == set(RECORDED)


@pytest.mark.parametrize("part, name", [
    (part, name) for part in OF for name in RECORDED.get(part, ())])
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

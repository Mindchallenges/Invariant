"""The types a sign-off and who can sign speak in (ADR-045 I13), field by field, so
that one added, renamed or lost is seen before the app reads it."""

from __future__ import annotations

import pytest

from invariant.oracle.contract import FEATURES, signing
from invariant.oracle.contract.core import document, schema_of

SIGNOFF = ("id project name tint state title says since ends does follows recorded more who reason "
           "warning signs lines signing ask others said technical")
TYPES = [
    (signing.Signoff, SIGNOFF),
    (signing.Answered, "over title says facts note way"),
    (signing.Signature, "request key_id authenticator_data client_data_json signature"),
    (signing.Declining, "request note way"),
    (signing.Signers, "says here waiting keys technical"),
    (signing.Here, "can why_not has"),
    (signing.NewKey, "pending name device at ask line"),
    (signing.SigningKey, "signer name devices here added last"),
    (signing.Making, "challenge_id challenge rp_id user_id expires"),
    (signing.Made, "challenge_id name attestation_object client_data_json"),
    (signing.Refusing, "pending"),
    (signing.Removing, "signer"),
    (signing.Stopping, "turn"),
]


@pytest.mark.parametrize("kind, fields", TYPES, ids=[k.__name__ for k, _ in TYPES])
def test_each_type_has_its_fields(kind, fields):
    said = schema_of(kind)["$defs"][kind.__name__]
    assert said["required"] == fields.split()
    assert said["description"] and said["additionalProperties"] is False


def test_how_a_request_can_stand():
    said = schema_of(signing.Signoff)["$defs"]["Signoff"]["properties"]["state"]
    assert said["enum"] == ["open", "signed", "declined", "ended"]


def test_its_routes():
    shown = document(signing.FEATURE)
    assert signing.FEATURE in FEATURES and shown["x-owner"] == "oracle-signing"
    assert [(r["method"], r["path"].removeprefix("/api/v1/signing")) for r in shown["x-routes"]] == [
        ("GET", "/request"), ("POST", "/sign"), ("POST", "/decline"), ("GET", "/signers"),
        ("POST", "/signers/begin"), ("POST", "/signers/add"), ("POST", "/signers/approve"),
        ("POST", "/signers/refuse"), ("POST", "/signers/remove"), ("GET", "/signers/removal"),
        ("POST", "/signers/removal/sign"), ("POST", "/signers/removal/stop")]

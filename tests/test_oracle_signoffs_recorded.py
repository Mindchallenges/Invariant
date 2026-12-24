"""The recorded answers of the app's sign-offs are the engine's of today, and each is
what its route says it is (ADR-045 I13)."""

from __future__ import annotations

import json

import pytest
from signoffs_recorded import TARGET, record

from invariant.oracle.contract import signing
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.contract.shared import Change

AGAIN = ("the sign-offs' answers have changed. Record them again: "
         "PYTHONPATH=src:tests python -m signoffs_recorded")
OF = {"requests": signing.Signoff, "signers": signing.Signers, "changes": Change}


def test_the_recorded_answers_are_the_engines(tmp_path):
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    for part, answers in record(tmp_path).items():
        assert set(kept[part]) == set(answers), AGAIN
        for name, answer in answers.items():
            assert kept[part][name] == answer, f"{part} {name}: {AGAIN}"


@pytest.mark.parametrize("part", OF)
def test_each_is_one_the_app_can_read(part):
    for answer in json.loads(TARGET.read_text(encoding="utf-8"))[part].values():
        assert to_json(read(OF[part], answer)) == answer

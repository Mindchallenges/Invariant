"""The answers the app's tests of the settings read are the engine's of today
(ADR-045 I18)."""

from __future__ import annotations

import json

from settings_recorded import TARGET, record

AGAIN = ("the settings' answers have changed. Record them again: "
         "PYTHONPATH=src:tests python -m settings_recorded")


def test_the_recorded_answers_are_the_engines(tmp_path):
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    for part, answers in record(tmp_path).items():
        assert set(kept[part]) == set(answers), AGAIN
        for name, answer in answers.items():
            assert kept[part][name] == answer, f"{part} {name}: {AGAIN}"

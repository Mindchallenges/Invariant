"""The recorded answers of the app's tasks and conversations, and of what outlived its task, are
the engine's of today, and each is what its route says it is (ADR-045 I14, I15, I26B)."""

from __future__ import annotations

import json

from tasks_recorded import TARGET, record

from invariant.oracle.contract.core import read, to_json
from invariant.oracle.contract.leftovers import Leftovers
from invariant.oracle.contract.sessions import Asked, Conversation, Sent
from invariant.oracle.contract.tasks import Task

#: What each part of the file is an answer of.
TYPES = {"tasks": Task, "conversations": Conversation, "sends": Sent, "sheets": Asked,
         "leftovers": Leftovers}
AGAIN = ("the tasks' answers have changed. Record them again: "
         "PYTHONPATH=src:tests python -m tasks_recorded")


def test_the_recorded_answers_are_the_engines(tmp_path):
    kept = json.loads(TARGET.read_text(encoding="utf-8"))
    now = record(tmp_path)
    assert set(kept) == set(now) == set(TYPES), AGAIN
    for kind, answers in now.items():
        assert set(kept[kind]) == set(answers), f"{kind}: {AGAIN}"
        for name, answer in answers.items():
            assert kept[kind][name] == answer, f"{kind}, {name}: {AGAIN}"


def test_each_is_one_the_app_can_read():
    for kind, answers in json.loads(TARGET.read_text(encoding="utf-8")).items():
        for answer in answers.values():
            assert to_json(read(TYPES[kind], answer)) == answer

"""ADR-047 D1: the levels of the documentation template, as data a project may replace."""

from __future__ import annotations

import pytest

from invariant.core import levels
from invariant.core.levels import DEFAULT_LEVELS, level_of, level_problems, parse_levels


class FakeManifest:
    def __init__(self, raw):
        self.raw = raw

    def get(self, key, default=None):
        assert key == "docs.levels"
        return self.raw


class TestTheEight:
    def test_the_levels_in_order_with_their_folders(self):
        assert [(l.id, l.folder) for l in DEFAULT_LEVELS] == [
            ("system", "system"),
            ("subsystem", "subsystems"),
            ("component", "components"),
            ("domain", "domains"),
            ("function", "functions"),
            ("interface", "interfaces"),
            ("hardware", "hardware"),
            ("deployment", "deployment"),
        ]

    def test_only_the_system_level_is_required(self):
        assert [l.id for l in DEFAULT_LEVELS if l.required] == ["system"]

    def test_each_says_its_question_its_type_and_its_drawing(self):
        for level in DEFAULT_LEVELS:
            assert level.title and level.question.endswith("?")
            assert level.type and level.drawing

    def test_null_means_the_eight(self):
        assert levels.levels_of(FakeManifest(None)) == DEFAULT_LEVELS


class TestAProjectsOwn:
    def test_a_list_replaces_them_whole_and_borrows_what_it_leaves_out(self):
        own = parse_levels([
            {"id": "system", "folder": "overview"},
            {"id": "safety", "folder": "safety", "question": "What must never happen?"},
        ])
        assert [l.id for l in own] == ["system", "safety"]
        assert own[0].folder == "overview"
        assert own[0].question == DEFAULT_LEVELS[0].question
        assert own[0].required is True
        assert own[1].title == "Safety"
        assert own[1].type is None
        assert own[1].required is False

    def test_a_required_level_may_be_named(self):
        own = parse_levels([{"id": "component", "folder": "parts", "required": True}])
        assert own[0].required is True

    @pytest.mark.parametrize("raw, said", [
        ("system", "must be a list"),
        ([], "names no level"),
        ([{"folder": "system"}], "id"),
        ([{"id": "system"}], "folder"),
        ([{"id": "a", "folder": "x"}, {"id": "a", "folder": "y"}], "'a' is given twice"),
        ([{"id": "a", "folder": "x"}, {"id": "b", "folder": "x"}], "folder 'x' is used twice"),
        ([{"id": "a", "folder": "x/y"}], "one plain folder name"),
        ([{"id": "a", "folder": ".."}], "one plain folder name"),
        ([{"id": "a", "folder": "index"}], "one plain folder name"),
        ([{"id": "a", "folder": "x", "colour": "red"}], "colour"),
        ([{"id": "a", "folder": "x", "required": "yes"}], "required"),
        ([{"id": "a", "folder": "x", "title": ""}], "title"),
        (["system"], "must be a mapping"),
    ])
    def test_a_bad_list_is_refused_by_name(self, raw, said):
        assert any(said in problem for problem in level_problems(raw))

    def test_a_good_list_has_no_problem(self):
        assert level_problems([{"id": "system", "folder": "system"}]) == []


class TestWhereAPageLies:
    @pytest.mark.parametrize("rel, found", [
        ("system/index.rst", "system"),
        ("functions/queue/chain-step.rst", "function"),
        ("components/core/rules.rst", "component"),
        ("overview.rst", None),
        ("index.rst", None),
        ("systems/index.rst", None),
        ("system", None),
    ])
    def test_by_its_first_folder(self, rel, found):
        level = level_of(DEFAULT_LEVELS, rel)
        assert (level.id if level else None) == found

    def test_by_id(self):
        assert levels.by_id(DEFAULT_LEVELS, "hardware").folder == "hardware"
        assert levels.by_id(DEFAULT_LEVELS, "nothing") is None

"""ADR-047 D1 and D2: the settings `docs.levels` and `docs.pages.max_lines`, and
the need types the levels bring. A value this build cannot read is refused at
load by name, at every config level but the pointer, and the seven new types are
elements after `comp`, which stays the role's first."""

from __future__ import annotations

import json

import pytest
import yaml

from invariant.cli.main import main
from invariant.core import levels, needs, pages
from invariant.core.errors import ManifestError
from invariant.core.home import user_config_path
from invariant.core.manifest import ASSESS_CHECKS, MANIFEST_RELPATH, Level, Manifest
from invariant.core.stores import read_pointer

OWN = [
    {"id": "system", "folder": "overview"},
    {"id": "safety", "folder": "safety", "question": "What must never happen?"},
]
BOTH = {"levels": OWN, "pages": {"max_lines": 80}}


def load(tmp_path, docs=None, **extra) -> Manifest:
    raw = {**extra, **({} if docs is None else {"docs": docs})}
    return Manifest.from_raw(raw, root=tmp_path, path=tmp_path / "m.yaml", env={})


class TestDefaults:
    def test_the_eight_levels_and_500_lines(self, tmp_path):
        manifest = load(tmp_path)
        assert manifest.get("docs.levels") is None
        assert manifest.get("docs.pages") == {"max_lines": 500}
        assert levels.levels_of(manifest) == levels.DEFAULT_LEVELS
        assert pages.limit_of(manifest) == 500

    def test_the_assessment_checks_both_by_default(self, tmp_path):
        assert ASSESS_CHECKS == ("sections", "areas", "links", "size", "levels")
        assert load(tmp_path).get("docs.assess.checks") == list(ASSESS_CHECKS)


class TestLevels:
    def test_a_list_is_read_as_the_projects_levels(self, tmp_path):
        own = levels.levels_of(load(tmp_path, {"levels": OWN}))
        assert [(level.id, level.folder) for level in own] == [
            ("system", "overview"), ("safety", "safety"),
        ]

    @pytest.mark.parametrize("raw, said", [
        ([], "names no level"),
        ("system", "must be a list"),
        ({"system": "system"}, "must be a list"),
        ([{"id": "a", "folder": "x"}, {"id": "a", "folder": "y"}], "'a' is given twice"),
        ([{"id": "a", "folder": "x/y"}], "one plain folder name"),
        ([{"id": "a", "folder": "x", "colour": "red"}], "colour"),
    ])
    def test_a_list_it_cannot_read_is_refused_naming_the_setting(self, tmp_path, raw, said):
        with pytest.raises(ManifestError) as exc:
            load(tmp_path, {"levels": raw})
        assert str(exc.value).startswith("docs.levels: ")
        assert said in str(exc.value)

    def test_every_problem_is_named_at_once(self, tmp_path):
        with pytest.raises(ManifestError) as exc:
            load(tmp_path, {"levels": [{"id": "a", "folder": "x/y"}, {"folder": "z"}]})
        assert "one plain folder name" in str(exc.value) and "one plain word" in str(exc.value)


class TestPages:
    @pytest.mark.parametrize("limit", [1, 80, 100_000])
    def test_a_whole_number_is_the_limit(self, tmp_path, limit):
        manifest = load(tmp_path, {"pages": {"max_lines": limit}})
        assert pages.limit_of(manifest) == limit

    def test_null_is_no_limit(self, tmp_path):
        assert pages.limit_of(load(tmp_path, {"pages": {"max_lines": None}})) is None

    @pytest.mark.parametrize("limit", [0, -5, True, False, 2.5, "500", [500]])
    def test_any_other_value_is_refused_naming_it(self, tmp_path, limit):
        with pytest.raises(ManifestError) as exc:
            load(tmp_path, {"pages": {"max_lines": limit}})
        assert f"docs.pages.max_lines is {limit!r}" in str(exc.value)
        assert "null" in str(exc.value)

    def test_an_unknown_key_is_refused(self, tmp_path):
        with pytest.raises(ManifestError, match=r"docs\.pages\.max_words"):
            load(tmp_path, {"pages": {"max_words": 500}})

    @pytest.mark.parametrize("raw", [None, 500, ["max_lines"]])
    def test_it_must_be_a_mapping(self, tmp_path, raw):
        with pytest.raises(ManifestError, match=r"docs\.pages must be a mapping"):
            load(tmp_path, {"pages": raw})


class TestEveryConfigLevel:
    """The two settings travel as their neighbours do (ADR-014 D3)."""

    def test_the_users_defaults(self, tmp_path):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"defaults": {"docs": BOTH}}), encoding="utf-8")
        written = tmp_path / MANIFEST_RELPATH
        written.parent.mkdir(parents=True)
        written.write_text("version: 1\n", encoding="utf-8")
        manifest = Manifest.locate(tmp_path)
        assert pages.limit_of(manifest) == 80
        assert [level.id for level in levels.levels_of(manifest)] == ["system", "safety"]
        for key in ("docs.levels", "docs.pages.max_lines"):
            assert manifest.source_of(key).startswith("user:"), key

    def test_the_stores_level_and_the_repo_over_it(self, tmp_path):
        manifest = Manifest.from_raw(
            {"docs": {"pages": {"max_lines": 120}}},
            root=tmp_path, path=tmp_path / MANIFEST_RELPATH, env={},
            below=[("store:shared", {"docs": BOTH})],
        )
        assert manifest.source_of("docs.levels") == "store:shared"
        assert pages.limit_of(manifest) == 120
        assert manifest.source_of("docs.pages.max_lines") == f"repo:{MANIFEST_RELPATH}"

    def test_a_pointer_refuses_them(self, tmp_path):
        (tmp_path / ".invariant.yaml").write_text(
            yaml.safe_dump({"version": 1, "docs": BOTH}), encoding="utf-8"
        )
        with pytest.raises(ManifestError, match="'docs'"):
            read_pointer(tmp_path)

    def test_config_show_lists_both(self, tmp_path, monkeypatch, capsys):
        written = tmp_path / MANIFEST_RELPATH
        written.parent.mkdir(parents=True)
        written.write_text("version: 1\n", encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        assert main(["config", "show", "--provenance"]) == 0
        shown = capsys.readouterr().out
        assert "docs.levels" in shown and "docs.pages.max_lines" in shown
        assert main(["--json", "config", "show"]) == 0
        docs = json.loads(capsys.readouterr().out)["config"]["docs"]
        assert docs["levels"] is None and docs["pages"] == {"max_lines": 500}


class TestTheRulesLevels:
    @pytest.mark.parametrize("rule", ["docs.page_size", "docs.page_level"])
    @pytest.mark.parametrize("profile, level", [
        ("loose", Level.WARN), ("standard", Level.BLOCK), ("strict", Level.BLOCK),
    ])
    def test_both_block_in_standard_and_strict_and_warn_in_loose(
        self, tmp_path, rule, profile, level
    ):
        manifest = load(tmp_path, enforcement={"profile": profile})
        assert manifest.rule_level(rule) is level
        assert manifest.source_of(f"enforcement.rules.{rule}") == f"profile:{profile}"

    @pytest.mark.parametrize("rule", ["docs.page_size", "docs.page_level"])
    def test_a_project_lowers_one_with_a_recorded_ruling(self, tmp_path, rule):
        """As any built-in rule (ADR-021 D6): without one the loosening is named."""
        (loosening,) = load(tmp_path, enforcement={"rules": {rule: "warn"}}).unruled
        assert loosening.key == rule


class TestNeedTypes:
    def test_the_seven_new_ones_follow_the_baseline_as_elements(self):
        added = needs.default_types()[7:]
        assert [(kind.directive, kind.prefix) for kind in added] == [
            ("sys", "SYS_"), ("sub", "SUB_"), ("dom", "DOM_"), ("func", "FUNC_"),
            ("iface", "IF_"), ("hw", "HW_"), ("node", "NODE_"),
        ]
        assert {kind.role for kind in added} == {"element"}

    def test_comp_stays_the_first_element(self):
        assert needs.type_of_role(needs.default_types(), "element").directive == "comp"

    def test_every_default_level_has_a_default_type(self):
        elements = needs.directives_of(needs.default_types(), ("element",))
        assert {level.type for level in levels.DEFAULT_LEVELS} == elements

    def test_they_pass_the_check_a_written_list_is_held_to(self):
        raw = [kind.to_dict() for kind in needs.default_types("ACME_")]
        assert needs.type_problems(raw, "ACME_") == []

    def test_a_projects_own_list_still_replaces_them_whole(self, tmp_path):
        raw = [kind.to_dict() for kind in needs.default_types()[:7]]
        types = needs.types_of(load(tmp_path, {"needs": {"types": raw}}))
        assert [kind.directive for kind in types] == [
            "req", "dec", "comp", "ui", "rule", "idea", "bug",
        ]

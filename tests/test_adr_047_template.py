"""ADR-047 D4 (rulings 1, 2 and 5): what a new project's documents start with.

The starter writes the way in, the system's page and, for the source areas it
finds, the components' index with a page each: a level is there only with a page
on it, so the other six are not. The three headings the assessment asks for are
on those pages. Each level has a pattern a page of it is written from. The
backlog is a folder from the start, whose index and list of finished items build
strictly before there is an item. ``conf.py`` has the look, a type for every
level in its colour, and reads the items' fields from a page or a folder.
"""

from __future__ import annotations

import os
import re
import runpy
import shutil
from pathlib import Path

import pytest
import test_adr_018_starter as starter_tests
import yaml
from test_adr_018_starter import SRC, run

from invariant.core import pages as core_pages
from invariant.core.docformat import RstReader, rst_directives
from invariant.core.levels import DEFAULT_LEVELS, Level, parse_levels
from invariant.core.manifest import Manifest, glob_matches
from invariant.core.needs import default_types, id_stem
from invariant.domains import docs, doctheme

REPO = Path(__file__).resolve().parents[1]
PLACEHOLDERS = {"heading", "directive", "id", "title", "question", "level"}
AREAS = [{"path": "pkg/alpha"}, {"path": "pkg/beta"}]

toy_python = starter_tests.toy_python


def starter(root: Path, *, areas=AREAS, project: str = "toy", **extra) -> docs.Starter:
    """The starter of a project whose source areas are ``areas``."""
    settings = {
        "assess": {
            "areas": {"from": "declared", "declared": areas}, **extra.pop("assess", {})
        },
        **extra,
    }
    body = {"version": 1, "project": {"name": "t", "ecosystems": ["generic"]}, "docs": settings}
    manifest = Manifest.from_raw(body, root=root, path=root / "m.yaml", env={})
    return docs.plan_starter(manifest, project=project, base=root, docs=f"{SRC}/architecture")


def architecture(found: docs.Starter) -> dict[str, str]:
    """Its architecture pages, by their path under ``paths.docs``."""
    home = "architecture/"
    return {n.removeprefix(home): text for n, text in found.files if n.startswith(home)}


def needs_of(text: str) -> list[tuple[str, str, str]]:
    return [
        (need.name, need.argument, need.options["id"])
        for need in rst_directives(text) if "id" in need.options
    ]


def headings(text: str) -> list[str]:
    return [heading.text for heading in RstReader().headings(text)]


def listed(text: str) -> list[str]:
    return [link.target for link in RstReader().links(text)
            if link.document and ":doc:" not in text.splitlines()[link.line - 1]]


# -- the pages of a new project ---------------------------------------------------------


class TestTheArchitecturePages:
    def test_a_page_per_area_and_no_level_without_a_page(self, tmp_path):
        assert list(architecture(starter(tmp_path))) == [
            "index.rst", "system/index.rst",
            "components/index.rst", "components/alpha.rst", "components/beta.rst",
        ]

    def test_the_way_in_names_only_the_levels_that_have_pages(self, tmp_path):
        page = architecture(starter(tmp_path))["index.rst"]
        assert headings(page) == ["toy architecture"]
        for level in DEFAULT_LEVELS:
            row = f"   * - {level.title}\n     - ``{level.folder}/``\n     - {level.question}\n"
            assert (row in page) == (level.id in ("system", "component"))
        assert listed(page) == ["system/index", "components/index"]

    def test_a_level_gets_its_row_in_the_order_of_the_levels(self, tmp_path):
        page = architecture(starter(tmp_path))["index.rst"]
        some = [DEFAULT_LEVELS[n] for n in (7, 4, 1)]
        text = docs.with_level_rows(page, DEFAULT_LEVELS, some)
        folders = [line.strip() for line in text.splitlines() if line.startswith("     - ``")]
        assert folders == [
            "- ``system/``", "- ``subsystems/``", "- ``components/``", "- ``functions/``",
            "- ``deployment/``",
        ]
        assert text.count("\n\n.. toctree::") == 1
        assert docs.with_level_rows(text, DEFAULT_LEVELS, some) == text

    def test_a_way_in_the_project_wrote_anew_is_left_alone(self):
        own = "Our own way in\n==============\n\nWords.\n"
        assert docs.with_level_rows(own, DEFAULT_LEVELS, DEFAULT_LEVELS) == own

    def test_the_system_page_has_one_need_the_layers_and_the_checklist(self, tmp_path):
        page = architecture(starter(tmp_path))["system/index.rst"]
        assert headings(page) == ["System", "Layers", "Compliance checklist"]
        assert needs_of(page) == [("sys", "toy", "SYS_TOY")]
        assert '       COMP_ALPHA["alpha"]:::component\n' in page
        assert "**Dependency rule:**" in page and "docs.read_architecture" in page
        assert 'invariant docs page new component "<name>"' in page

    def test_the_components_index_holds_the_heading_and_lists_the_pages(self, tmp_path):
        page = architecture(starter(tmp_path))["components/index.rst"]
        assert headings(page) == ["Components", "Component responsibilities"]
        assert listed(page) == ["alpha", "beta"]
        assert "``comp`` need" in page

    def test_an_areas_page_is_its_levels_pattern_and_names_the_area(self, tmp_path):
        page = architecture(starter(tmp_path))["components/alpha.rst"]
        assert needs_of(page) == [("comp", "alpha", "COMP_ALPHA")]
        assert "   :id: COMP_ALPHA\n\n   The ``pkg/alpha`` source area.\n\n   **Owns:**" in page
        pattern = docs.level_pattern(DEFAULT_LEVELS[2])
        assert headings(page)[1:] == headings(pattern.replace("{{heading}}", "x\n="))[1:]

    def test_no_area_leaves_the_components_out_and_the_system_page_says_so(self, tmp_path):
        pages = architecture(starter(tmp_path, areas=[]))
        assert list(pages) == ["index.rst", "system/index.rst"]
        page = pages["system/index.rst"]
        assert headings(page) == [
            "System", "Layers", "Component responsibilities", "Compliance checklist",
        ]
        assert "No source area was found" in page and 'PROJECT["toy"]:::system' in page
        assert listed(pages["index.rst"]) == ["system/index"]

    def test_no_page_is_near_the_limit(self, tmp_path):
        for name, text in architecture(starter(tmp_path)).items():
            assert core_pages.length(text) < 100, name

    def test_every_placeholder_is_filled(self, tmp_path):
        for areas in (AREAS, []):
            for name, text in starter(tmp_path, areas=areas).files:
                assert not re.search(r"\{\{\w+\}\}", text), name

    def test_a_further_required_section_is_on_the_system_page(self, tmp_path):
        found = starter(tmp_path, assess={"sections": ["Layers", "Data flows"]})
        assert headings(architecture(found)["system/index.rst"])[-1] == "Data flows"

    def test_two_areas_of_one_name_get_two_pages(self, tmp_path):
        areas = [{"path": "a/core"}, {"path": "b/core"}, {"path": "b/other"}]
        pages = architecture(starter(tmp_path, areas=areas))
        assert listed(pages["components/index.rst"]) == ["a-core", "b-core", "other"]
        assert needs_of(pages["components/a-core.rst"])[0][2] == "COMP_A_CORE"

    def test_an_area_never_takes_the_folders_index(self, tmp_path):
        areas = [{"path": "index"}, {"path": "pkg/index"}, {"path": "x_1"}, {"path": "x-1"}]
        pages = architecture(starter(tmp_path, areas=areas))
        names = listed(pages["components/index.rst"])
        assert names == ["index-2", "pkg-index", "x-1", "x-1-2"]
        assert [needs_of(pages[f"components/{name}.rst"])[0][2] for name in names] == [
            "COMP_INDEX", "COMP_PKG_INDEX", "COMP_X_1", "COMP_X_1_2",
        ]
        assert headings(pages["components/index.rst"])[0] == "Components"
        assert len(pages) == 7

    def test_a_label_with_a_quote_keeps_its_drawing_whole(self, tmp_path):
        page = architecture(starter(tmp_path, areas=[], project='a "b"'))["system/index.rst"]
        assert 'PROJECT["a #quot;b#quot;"]:::system' in page


class TestAProjectWithLevelsOfItsOwn:
    def pages(self, tmp_path, levels, **more) -> dict[str, str]:
        return architecture(starter(tmp_path, levels=levels, **more))

    def test_its_folders_titles_and_questions_are_used(self, tmp_path):
        pages = self.pages(tmp_path, [
            {"id": "system", "folder": "whole", "title": "The whole"},
            {"id": "component", "folder": "parts", "title": "Parts", "question": "Whose job?"},
            {"id": "safety", "folder": "safety"},
        ])
        assert list(pages) == [
            "index.rst", "whole/index.rst", "parts/index.rst", "parts/alpha.rst", "parts/beta.rst",
        ]
        assert listed(pages["index.rst"]) == ["whole/index", "parts/index"]
        assert "Safety" not in pages["index.rst"], "a level without a page is left out"
        assert headings(pages["whole/index.rst"])[0] == "The whole"
        assert "\nWhose job?\n" in pages["parts/index.rst"]

    def test_with_no_level_of_components_the_needs_stay_on_the_first_required_page(
        self, tmp_path
    ):
        pages = self.pages(tmp_path, [
            {"id": "notes", "folder": "notes"},
            {"id": "map", "folder": "map", "required": True},
        ])
        assert list(pages) == ["index.rst", "map/index.rst"]
        page = pages["map/index.rst"]
        assert needs_of(page) == [
            ("comp", "toy", "COMP_TOY"), ("comp", "alpha", "COMP_ALPHA"),
            ("comp", "beta", "COMP_BETA"),
        ]
        assert "docs page new" not in page and "Component responsibilities" in headings(page)

    def test_a_project_with_components_alone_has_one_page_for_all(self, tmp_path):
        pages = self.pages(tmp_path, [{"id": "component", "folder": "components"}])
        assert list(pages) == ["index.rst", "components/index.rst"]
        assert len(needs_of(pages["components/index.rst"])) == 3

    def test_the_system_never_takes_an_areas_id(self, tmp_path):
        """A project whose types have none for the system uses its first element
        type for both (D1), and an area may have the project's name."""
        types = [
            {"directive": d, "prefix": p, "role": r}
            for d, p, r in (
                ("req", "REQ_", "requirement"), ("dec", "DEC_", "decision"),
                ("part", "PART_", "element"), ("ui", "UI_", "ui"), ("rule", "RULE_", "rule"),
                ("idea", "IDEA_", "idea"), ("bug", "BUG_", "bug"),
            )
        ]
        pages = architecture(starter(tmp_path, areas=[{"path": "toy"}], needs={"types": types}))
        assert needs_of(pages["system/index.rst"]) == [("part", "toy", "PART_TOY_SYSTEM")]
        assert needs_of(pages["components/toy.rst"]) == [("part", "toy", "PART_TOY")]


# -- the patterns -----------------------------------------------------------------------------


def filled(level: Level, title: str = "One thing") -> str:
    kind = docs.level_type(level, default_types())
    values = {
        "heading": f"{title}\n{'=' * len(title)}", "directive": kind.directive,
        "id": kind.prefix + id_stem(title), "title": title, "question": level.question,
        "level": level.id,
    }
    text = docs.level_pattern(level)
    for name, value in values.items():
        text = text.replace("{{" + name + "}}", value)
    return text


class TestThePatterns:
    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_a_page_of_a_level(self, level):
        pattern = docs.level_pattern(level)
        assert set(re.findall(r"\{\{(\w+)\}\}", pattern)) <= PLACEHOLDERS
        text = filled(level)
        assert "{{" not in text and core_pages.length(text) <= 60
        ((directive, title, need),) = needs_of(text)
        assert (directive, title) == (level.type, "One thing") and need.endswith("_ONE_THING")
        assert 2 <= len(headings(text)) <= 3
        assert text.count(".. mermaid::") == 1
        assert level.question in text

    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_its_drawing_has_the_levels_class_and_only_ones_the_theme_colours(self, level):
        text = docs.level_pattern(level)
        used = set(re.findall(r":::([\w-]+)", text)) | {
            name for name in re.findall(r"^ +class [\w, ]+ ([\w-]+)$", text, re.MULTILINE)
        }
        sheet = dict(doctheme.theme_files())["static/invariant.css"].decode("utf-8")
        assert level.id in used
        for name in used:
            assert re.search(rf":is\(\.node, \.cluster\):is\([^)]*\.{name}\b", sheet), name
        assert "#" not in text and "classDef" not in text, "a drawing names no colour"

    def test_the_drawing_is_the_kind_the_level_names(self):
        drawn = {
            level.id: docs.level_pattern(level).split(".. mermaid::\n\n   ")[1]
            for level in DEFAULT_LEVELS
        }
        assert drawn["domain"].startswith("stateDiagram-v2")
        for name in set(drawn) - {"domain"}:
            assert drawn[name].startswith("flowchart"), name
        for name in ("subsystem", "deployment"):
            assert "subgraph" in drawn[name], name

    @pytest.mark.parametrize("name", ["safety", "index", "page"])
    def test_a_level_a_project_invented_gets_the_plain_page(self, name):
        (level,) = parse_levels([{"id": name, "folder": "x"}])
        text = docs.level_pattern(level)
        assert "What a reader has to know" in text and "mermaid" not in text
        assert needs_of(filled(level)) == [("comp", "One thing", "COMP_ONE_THING")]

    def test_a_renamed_level_keeps_its_own_pattern(self):
        (level,) = parse_levels([{"id": "domain", "folder": "things"}])
        assert docs.level_pattern(level) == docs.level_pattern(DEFAULT_LEVELS[3])

    def test_the_index_says_the_question_and_lists(self):
        text = docs.index_pattern()
        assert set(re.findall(r"\{\{(\w+)\}\}", text)) == {"heading", "question", "entries"}
        page = text.replace("{{heading}}", "Domains\n=======").replace(
            "{{question}}", "What does it keep track of?").replace("{{entries}}", "   order")
        assert listed(page) == ["order"]

    def test_a_levels_type_is_its_own_or_the_first_element(self):
        types = default_types()
        assert docs.level_type(DEFAULT_LEVELS[3], types).directive == "dom"
        baseline = [kind for kind in types if kind.directive in ("req", "dec", "comp", "ui")]
        assert docs.level_type(DEFAULT_LEVELS[3], baseline).directive == "comp"


# -- the backlog ----------------------------------------------------------------------------------


class TestTheBacklog:
    def test_a_new_project_has_a_folder(self, tmp_path):
        found = starter(tmp_path)
        assert found.settings["items"] == {"backend": "sphinx_needs", "path": f"{SRC}/backlog"}
        names = [name for name, _text in found.files if name.startswith("backlog")]
        assert names == ["backlog/index.rst", "backlog/finished.rst"]
        assert "backlog/index" in listed(dict(found.files)["index.rst"])

    def test_the_index_lists_the_pages_by_a_pattern_and_what_is_open(self, tmp_path):
        page = dict(starter(tmp_path).files)["backlog/index.rst"]
        assert ".. toctree::\n   :maxdepth: 1\n   :glob:\n\n   *\n" in page
        (table,) = [d for d in rst_directives(page) if d.name == "needtable"]
        status = table.options["filter"].split("status not in ")[1]
        # A fixed bug is not open, though it has not ended either.
        assert set(yaml.safe_load(status)) == {
            "closed", "done", "dropped", "fixed", "not_reproducible", "verified", "wont_fix",
        }
        finished = dict(starter(tmp_path).files)["backlog/finished.rst"]
        assert f"status in {status}" in finished

    def test_the_judged_rule_watches_every_page_of_the_folder(self, tmp_path):
        found = starter(tmp_path)
        rules = {r["id"]: r for r in yaml.safe_load(found.ruleset[1])["rules"]}
        (glob,) = rules["docs.items-carry-no-design"]["applies_to"]
        assert glob == f"{SRC}/backlog/**"
        assert glob_matches(f"{SRC}/backlog/BUG_001.rst", glob)
        assert not glob_matches(f"{SRC}/backlog.rst", glob)

    @pytest.mark.parametrize(("path", "said"), [
        ("docs/backlog.rst", "docs/backlog.rst"), ("docs/backlog", "docs/backlog/**"),
        ("docs/backlog/", "docs/backlog/**"), ("items.json", "items.json"),
    ])
    def test_a_page_is_watched_as_itself(self, tmp_path, path, said):
        body = {"version": 1, "project": {"name": "t", "ecosystems": ["generic"]}}
        manifest = Manifest.from_raw(body, root=tmp_path, path=tmp_path / "m.yaml", env={})
        assert f"      - {said}\n" in docs.default_ruleset(manifest, path)


# -- conf.py --------------------------------------------------------------------------------------


ITEM = """\
Bugs from BUG_001
=================

.. bug:: It breaks
   :id: BUG_001
   :status: filed
   :residue: a leg that is
      still owed
   :severity: high

   :body: a field list of the text

.. idea:: Say so
   :id: IDEA_001
   :tier: T1
"""


class TestConf:
    @pytest.fixture
    def written(self, tmp_path):
        docs.write_starter(starter(tmp_path))
        return tmp_path / SRC

    def conf(self, srcdir: Path) -> dict:
        return runpy.run_path(str(srcdir / "conf.py"))

    def test_it_has_the_look_and_the_theme_is_there(self, written):
        conf = written / "conf.py"
        assert doctheme.missing_conf_lines(conf, docs.conf_extensions(conf)) == ()
        assert doctheme.theme_state(written).current
        assert "\n".join(doctheme.conf_lines()) in (written / "conf.py").read_text(encoding="utf-8")
        conf = self.conf(written)
        assert conf["html_title"] == "toy" and "_theme" in conf["exclude_patterns"]

    def test_the_starter_names_every_file_it_writes(self, tmp_path):
        found = starter(tmp_path)
        assert not (tmp_path / SRC).exists(), "a plan writes nothing"
        done = docs.write_starter(found)
        there = sorted(p for p in tmp_path.rglob("*") if p.is_file())
        assert sorted(done) == sorted(found.paths()) == there

    def test_every_level_has_its_type_in_its_colour(self, written):
        types = {t["directive"]: t for t in self.conf(written)["needs_types"]}
        assert set(types) == {kind.directive for kind in default_types()}
        for kind in default_types():
            look = doctheme.need_look(kind, DEFAULT_LEVELS)
            assert types[kind.directive] == {
                "directive": kind.directive, "title": look.title, "prefix": kind.prefix,
                "color": look.colour, "style": look.shape,
            }
        for level in DEFAULT_LEVELS:
            assert level.type in types

    def test_the_fields_of_the_items_are_read_from_every_page_of_the_folder(self, written):
        declared = set(self.conf(written)["needs_fields"])
        assert declared == {"design_link"}, "the lists' own options are no fields"
        (written / "backlog" / "BUG_001.rst").write_text(ITEM, encoding="utf-8")
        (written / "backlog" / "BUG_050.rst").write_text(
            ".. bug:: B\n   :id: BUG_050\n   :found_in: v1", encoding="utf-8")
        assert set(self.conf(written)["needs_fields"]) - declared == {
            "residue", "severity", "tier", "found_in",
        }

    def test_a_backlog_of_one_page_reads_as_before(self, written):
        conf = written / "conf.py"
        text = conf.read_text(encoding="utf-8")
        assert '_ITEM_FILES = ["backlog"]' in text
        conf.write_text(
            text.replace('["backlog"]', '["backlog.rst", "gone.rst"]'), encoding="utf-8")
        assert set(self.conf(written)["needs_fields"]) == {"design_link"}
        (written / "backlog.rst").write_text(ITEM, encoding="utf-8")
        assert {"severity", "tier"} <= set(self.conf(written)["needs_fields"])


def test_this_repositorys_conf_has_the_types_and_reads_both_forms(tmp_path):
    conf = runpy.run_path(str(REPO / "docs" / "conf.py"))
    assert [(t["directive"], t["prefix"], t["color"], t["style"]) for t in conf["needs_types"]] == [
        (kind.directive, kind.prefix, look.colour, look.shape)
        for kind in default_types()
        for look in [doctheme.need_look(kind, DEFAULT_LEVELS)]
    ]
    shutil.copy(REPO / "docs" / "conf.py", tmp_path / "conf.py")
    (tmp_path / "backlog").mkdir()
    (tmp_path / "backlog" / "BUG_001.rst").write_text(ITEM, encoding="utf-8")
    assert {"severity", "tier"} <= set(runpy.run_path(str(tmp_path / "conf.py"))["needs_fields"])


# -- through init ---------------------------------------------------------------------------------


class TestThroughInit:
    INIT = ("init", "--home", "repo", "--host-install", "--ecosystem", "python", "--name", "toy")

    def test_the_assessment_finds_no_gap_in_a_fresh_project(self, toy_python, capsys):
        run(capsys, *self.INIT)
        found = docs.assess(Manifest.locate(toy_python))
        assert [gap.render() for gap in found.gaps] == []
        assert {area.name for area in found.areas} == {"alpha", "beta"}

    def test_items_are_filed_beside_the_list_of_finished_ones(self, toy_python, capsys):
        run(capsys, *self.INIT)
        for kind in ("bug", "idea", "bug"):
            code, text = run(capsys, "item", "new", kind, "--title", f"A {kind}")
            assert code == 0, text
        folder = toy_python / SRC / "backlog"
        assert sorted(page.name for page in folder.iterdir()) == [
            "BUG_001.rst", "IDEA_001.rst", "finished.rst", "index.rst",
        ]
        assert ".. bug:: A bug" in (folder / "BUG_001.rst").read_text(encoding="utf-8")


@pytest.mark.skipif(
    not os.environ.get("INVARIANT_TEST_SPHINX_BUILD") or shutil.which("uv") is None,
    reason="set INVARIANT_TEST_SPHINX_BUILD (and have uv) to build the starter with a page of "
    "every level strictly",
)
class TestEveryLevelBuildsStrictly:
    def test_a_page_of_every_level_and_an_item(self, toy_python, capsys, monkeypatch):
        """The starter as it is builds in ``TestTheStarterBuildsStrictly``; here
        every pattern is on a page of it, and the backlog holds two items."""
        build = starter_tests.TestTheStarterBuildsStrictly()
        build.init_and_build(toy_python, capsys, monkeypatch, "--ecosystem", "python")
        home = toy_python / SRC / "architecture"
        names = []
        for level in DEFAULT_LEVELS:
            folder = home / level.folder
            folder.mkdir(exist_ok=True)
            (folder / "one-thing.rst").write_text(filled(level), encoding="utf-8")
            names.append(f"   {level.folder}/one-thing")
        index = home / "index.rst"
        text = index.read_text(encoding="utf-8") + "\n".join(names) + "\n"
        index.write_text(text, encoding="utf-8")
        (toy_python / SRC / "backlog" / "BUG_001.rst").write_text(ITEM, encoding="utf-8")
        code, text = run(capsys, "--json", "docs", "build")
        record = yaml.safe_load(text)
        assert code == 0 and record["passed"], record

"""The agents are told where a thing goes (ADR-047 D10, with D2, D4 and D7).

The templates carry the documentation template's rules. The design agent reads
the index and the pages of the levels a change touches, writes each piece on
the page of its level through ``docs page new``, describes what is and never
how it came to be, and cuts a page before it is full. The reviewer and the
judge name text that stands on the wrong level. The curator and the reproducer
name pages, not "the overview", and the curator leaves the pages of a backlog
folder to ``invariant item``. Each still says what a project with no level
folders yet reads. The guide's page tells a person the same: every level with
its question, the limit, and commands that exist.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from test_agent_bodies import NAMES, commands_in, problem_with, section, source_text

from invariant.core import pagemoves
from invariant.core.agents import parse
from invariant.core.levels import DEFAULT_LEVELS, level_problems
from invariant.core.pages import DEFAULT_LIMIT, LIMIT_SETTING, length

REPO = Path(__file__).resolve().parents[1]
GUIDE = REPO / "docs" / "guide"
DOCUMENTATION = GUIDE / "documentation.md"

PAGE_NEW = 'invariant docs page new <level> "<title>" [--in <group>]'
MOVE = "invariant docs move <plan.yaml>"
SPLIT = "invariant docs decision split <ADR-nnn>"
CHECKS = "invariant check docs.page_size docs.page_level"

#: The levels a piece of a design goes to. The system and its subsystems are
#: read for anything that crosses layers.
PIECES = ("component", "function", "domain", "interface", "hardware", "deployment")

#: What a project with no level folders yet reads, as before.
BEFORE = ("overview doc", "service-layer doc", "data-flows doc", "data-model doc")
NO_LEVELS = "no level folders yet"

#: An old page such as the guide's plan takes apart.
OVERVIEW = """\
Architecture overview
=====================

A weather station measures the weather and shows it on a page.

Layers
------

The page asks the store, and the store asks nobody.

Component responsibilities
--------------------------

.. comp:: Reading store
   :id: COMP_STORE

   Keeps the readings.

.. comp:: Reading page
   :id: COMP_PAGE

   Shows them.

How a reading is shown
----------------------

The page asks the store for the last one.
"""


def flat(text):
    return " ".join(text.split())


def said(name, section_id):
    return flat(section(name, section_id))


class TestTheArchitectReads:
    def test_it_starts_at_the_index_and_reads_only_the_levels_it_touches(self):
        text = said("feature-architect", "phase-1")
        assert "Start at the architecture index" in text
        assert "read the pages of the levels the change touches, not every page" in text
        assert "`docs.levels`" in text

    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_it_names_each_level_folder(self, level):
        assert f"`{level.folder}`" in said("feature-architect", "phase-1")

    def test_what_crosses_layers_reads_the_system_and_subsystem_pages(self):
        text = said("feature-architect", "phase-1")
        crossing = text[text.index("Anything that crosses layers"):]
        assert "the system and subsystem pages" in crossing[:120]

    def test_an_old_address_is_no_read(self):
        """A signpost describes nothing, so the gate does not count one."""
        assert "signpost and counts as no read" in said("feature-architect", "phase-1")

    def test_a_project_with_no_level_folders_reads_as_before(self):
        text = said("feature-architect", "phase-1")
        assert NO_LEVELS in text
        for doc in (*BEFORE, "UI/view-hierarchy doc"):
            assert doc in text, doc


class TestTheArchitectWrites:
    def test_each_piece_goes_on_the_page_of_its_level(self):
        text = said("feature-architect", "phase-2")
        assert "Each piece goes on the page of its level" in text
        for level in PIECES:
            assert f"{level} page" in text, level
        assert PAGE_NEW in commands_in(section("feature-architect", "phase-2"))
        assert NO_LEVELS in text

    @pytest.mark.parametrize("phase", ["phase-2", "phase-7"])
    def test_a_page_says_what_is_and_is_never_a_diary(self, phase):
        assert "never as a diary" in said("feature-architect", phase)

    def test_what_a_step_built_belongs_in_the_decision_record(self):
        text = said("feature-architect", "phase-2")
        assert '"Built in increment 3" belongs in the decision record' in text

    def test_a_page_is_cut_before_it_is_full(self):
        text = said("feature-architect", "phase-2")
        assert LIMIT_SETTING in text and "docs.page_size" in text
        named = commands_in(section("feature-architect", "phase-2"))
        assert MOVE in named and SPLIT in named
        assert "keeps its address and lists what left it" in text
        assert "cut it before it is full" in said("feature-architect", "phase-7")

    def test_the_docs_phase_names_the_page_each_change_goes_on(self):
        text = said("feature-architect", "phase-7")
        for level in ("component", "function", "domain", "interface"):
            assert f"{level} page" in text, level
        for doc in ("data-flows doc", "data-model doc"):
            assert doc in text, doc

    def test_its_report_names_the_documents_by_level(self):
        text = section("feature-architect", "phase-9")
        read = text[text.index("DOCS READ"):text.index("\nDESIGN\n")]
        assert "<paths.docs>/index" in read
        assert "<paths.docs>/components/" in read and "<paths.docs>/interfaces/" in read
        changed = text[text.index("Design docs"):text.index("\nDECISIONS:")]
        assert "<paths.docs>/components/" in changed


class TestTheReviewer:
    def test_it_asks_the_engine_for_the_length_and_the_place(self):
        assert CHECKS in commands_in(section("compliance-reviewer", "phase-2"))

    def test_it_names_what_clears_each_rule(self):
        text = said("compliance-reviewer", "phase-2")
        for command in ("docs move", "docs decision split", "docs page new"):
            assert f"`invariant {command}`" in text, command

    def test_it_knows_when_the_two_rules_start(self):
        """Ruling 9: not before the project's own pages are sorted by level."""
        text = said("compliance-reviewer", "phase-2")
        assert "Both start once the project's pages are sorted by level" in text

    def test_the_limit_and_the_rules_are_the_users(self):
        text = said("compliance-reviewer", "phase-2")
        assert "Never raise the limit and never lower either rule" in text
        assert "that is the user's ruling" in text

    def test_it_looks_for_what_no_rule_sees(self):
        text = said("compliance-reviewer", "phase-2")
        for finding in ("Text on the wrong level", "A page that became a diary",
                        "A page near the limit"):
            assert finding in text, finding

    def test_moved_text_is_no_diary(self):
        """D4: moved text keeps its words until somebody changes that page."""
        assert "only moved keeps its words and is no finding" in said(
            "compliance-reviewer", "phase-2")

    def test_the_doc_fill_writes_on_the_page_of_the_level(self):
        text = said("compliance-reviewer", "phase-3")
        assert "the page of its level" in text
        named = commands_in(section("compliance-reviewer", "phase-3"))
        assert MOVE in named and SPLIT in named


class TestTheJudge:
    def test_a_documents_rule_is_cited_on_the_page_of_its_level(self):
        text = said("guideline-judge", "phase-2")
        assert "the page of the level the text belongs on" in text
        assert "`docs.design-before-code`" in text
        for level in ("component", "function", "domain", "interface"):
            assert f"{level} page" in text, level

    def test_text_on_the_wrong_level_is_named(self):
        text = said("guideline-judge", "phase-2")
        assert "name the page it belongs on" in text


class TestTheCurator:
    def test_the_pages_of_a_backlog_folder_are_the_engines(self):
        text = said("backlog-curator", "intro")
        assert "folder of pages" in text
        assert "never edit or place an item by page or section" in text
        assert "only through `invariant item`" in text

    def test_a_note_in_a_folder_is_kept_by_a_command(self):
        """No command edits a body, so a note goes where one writes it."""
        assert "in the transition's `--reason`" in said("backlog-curator", "intro")
        named = commands_in(section("backlog-curator", "intro"))
        assert 'invariant item residue <ID> --add "<note>"' in named

    def test_a_folder_keeps_its_groupings_as_fields(self):
        assert "In a folder of pages they are fields alone" in said("backlog-curator", "phase-6")

    def test_it_reads_the_index_then_the_page_of_the_subject(self):
        text = said("backlog-curator", "phase-1")
        assert "The architecture index" in text
        for level in ("system", "component", "function", "domain", "interface"):
            assert f"{level} page" in text or f"the {level} and" in text, level

    def test_it_links_the_page_or_need_of_the_level(self):
        assert "Link the page or need of the item's own level" in said(
            "backlog-curator", "phase-5")


class TestTheReproducer:
    @pytest.mark.parametrize("level", ["component", "domain", "function"])
    def test_the_owner_of_an_area_is_a_page_of_its_level(self, level):
        assert f"its {level} page" in said("bug-reproducer", "phase-1")


class TestEveryTemplate:
    @pytest.mark.parametrize("name", NAMES)
    def test_the_overview_is_named_only_for_a_project_with_no_levels(self, name):
        for part in parse(source_text(name), name).sections:
            text = flat(part.text)
            if "overview" in text:
                assert NO_LEVELS in text, (name, part.id)

    @pytest.mark.parametrize("name", NAMES)
    def test_no_template_gives_the_limit_as_a_number(self, name):
        """The limit is the project's setting; a number here would go stale."""
        assert f"{DEFAULT_LIMIT} lines" not in source_text(name)


@pytest.fixture
def text():
    return DOCUMENTATION.read_text(encoding="utf-8")


class TestTheGuide:
    def test_the_page_is_in_the_toctree_and_the_list(self):
        index = (GUIDE / "index.md").read_text(encoding="utf-8")
        toctree = index[index.index("```{toctree}"):]
        assert "\ndocumentation\n" in toctree[:toctree.index("```", 3)]
        assert "(documentation.md)" in index

    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_it_gives_each_level_its_folder_and_question(self, text, level):
        assert f"`{level.folder}`" in text
        assert level.question in flat(text)

    def test_it_gives_the_limit_its_setting_and_when_it_starts(self, text):
        assert f"{DEFAULT_LIMIT} lines" in flat(text)
        assert LIMIT_SETTING in text
        assert "start once every level your project requires has a page" in flat(text)

    @pytest.mark.parametrize("command", [
        "docs page new", "docs move", "docs decision split", "docs theme",
        "item migrate --to sphinx_needs --path", "docs assess",
    ])
    def test_it_names_each_command(self, text, command):
        assert f"invariant {command}" in text

    def test_every_command_it_names_exists(self, text):
        from invariant.cli.main import build_parser

        parser = build_parser()
        named = commands_in(text)
        assert named
        assert [c for c in named if problem_with(parser, c) is not None] == []

    def yaml_block(self, text, begins):
        blocks = re.findall(r"```yaml\n(.*?)```", text, re.DOTALL)
        return yaml.safe_load(next(b for b in blocks if b.startswith(begins)))

    def test_its_plan_places_every_line_of_such_a_page(self, text):
        raw = self.yaml_block(text, "version:")
        assert pagemoves.plan_problems(raw) == []
        plan, sources = pagemoves.parse_plan(raw), {"overview": OVERVIEW}
        made, problems = pagemoves.expand(plan, sources, {"comp"})
        assert problems == ()
        assert [page.name for page in made] == [
            "system/index", "components/reading-store", "components/reading-page",
            "functions/show-a-reading",
        ]
        assert pagemoves.cut(made, plan.drop, sources, {"comp"}).problems == ()

    def test_its_levels_load(self, text):
        levels = self.yaml_block(text, "docs:")["docs"]["levels"]
        assert level_problems(levels) == []

    def test_it_is_short_itself(self, text):
        assert length(text) <= 250


@pytest.mark.parametrize("path", [*sorted(GUIDE.glob("*.md")), REPO / "README.md"],
                         ids=lambda path: path.name)
class TestEveryPageAPersonReads:
    def test_none_sends_the_reader_to_a_page_that_is_gone(self, path):
        """The starter has no overview any more, and old pages become signposts."""
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"overview\.(md|rst)", text)
        assert "docs/architecture/manifest.md" not in text

    def test_none_is_over_the_limit(self, path):
        """No command cuts a Markdown page, so this says it early."""
        assert length(path.read_text(encoding="utf-8")) <= DEFAULT_LIMIT

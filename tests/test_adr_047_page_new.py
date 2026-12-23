"""ADR-047 D4: one command adds a page to the documentation, from its level's
pattern, and lists it.

The page holds one need of the level's type and is reached from the first page
of the docs project: the command writes the index of a level or a group with
its first page, and names it in the one over it. Whatever cannot be is refused
with nothing written.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from invariant.core import levels, pages
from invariant.core.docformat import RstReader, rst_directives
from invariant.core.errors import UsageError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.needs import default_types
from invariant.domains import docpages

EIGHT = [level.id for level in levels.DEFAULT_LEVELS]


def body(**docs) -> dict:
    return {
        "version": 1,
        "project": {"name": "Weather station", "ecosystems": ["python"]},
        "paths": {"docs": "docs/architecture"},
        "docs": {"format": "sphinx", "needs": {"state": "migrating"}, **docs},
        "items": {"backend": "sphinx_needs", "path": "docs/backlog.rst"},
    }


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def toy(tmp_path):
    root = tmp_path / "toy"
    write(root, MANIFEST_RELPATH, yaml.safe_dump(body()))
    write(root, "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(root, "docs/index.rst", "Toy\n===\n\n.. toctree::\n\n   guide\n")
    write(root, "docs/guide.rst", "Guide\n=====\n")
    (root / "docs/architecture").mkdir()
    return root


def new(root: Path, *args, **more):
    return docpages.new_page(Manifest.locate(root), *args, **more)


def text(root: Path, rel: str) -> str:
    return (root / "docs" / rel).read_text(encoding="utf-8")


def entries(root: Path, rel: str) -> list[str]:
    return [link.target for link in RstReader().links(text(root, rel)) if link.document]


def files_of(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*")) if path.is_file()}


class TestThePage:
    @pytest.mark.parametrize("level_id", EIGHT)
    def test_each_level_has_a_pattern_and_its_own_need_type(self, toy, level_id):
        level = levels.by_id(levels.DEFAULT_LEVELS, level_id)
        kind = next(kind for kind in default_types() if kind.directive == level.type)
        changes = new(toy, level_id, "Show a reading")
        page = text(toy, f"architecture/{level.folder}/show-a-reading.rst")
        assert changes.need_id == f"{kind.prefix}SHOW_A_READING"
        assert page.startswith("Show a reading\n==============\n") and "{{" not in page
        (need,) = [found for found in rst_directives(page) if found.name == kind.directive]
        assert need.argument == "Show a reading" and need.options["id"] == changes.need_id
        assert level.question in page

    def test_a_level_whose_type_the_project_does_not_declare(self, toy):
        types = [{"directive": kind.directive, "prefix": kind.prefix, "role": kind.role}
                 for kind in default_types() if kind.directive not in {"func", "comp", "sys"}]
        types.append({"directive": "part", "prefix": "PART_", "role": "element"})
        types.sort(key=lambda kind: kind["directive"] != "part")
        write(toy, MANIFEST_RELPATH, yaml.safe_dump(
            body(needs={"state": "migrating", "types": types})))
        assert new(toy, "function", "Show a reading").need_id == "PART_SHOW_A_READING"

    @pytest.mark.parametrize("title, name, need_id", [
        ("``core/levels``", "levels", "COMP_CORE_LEVELS"),
        ("Open in Terminal (ADR-042)", "open-in-terminal-adr-042", "COMP_OPEN_IN_TERMINAL_ADR_042"),
        ("  Reading store ", "reading-store", "COMP_READING_STORE"),
    ])
    def test_the_name_and_the_id_come_from_the_title(self, toy, title, name, need_id):
        changes = new(toy, "component", title)
        assert (toy / f"docs/architecture/components/{name}.rst").is_file()
        assert changes.need_id == need_id

    def test_a_level_the_project_invented(self, toy):
        write(toy, MANIFEST_RELPATH, yaml.safe_dump(body(levels=[
            {"id": "system", "folder": "system"},
            {"id": "safety", "folder": "safety", "question": "What must never happen?"}])))
        assert new(toy, "safety", "Frost").need_id == "COMP_FROST"
        assert "What must never happen?" in text(toy, "architecture/safety/frost.rst")


class TestItIsListed:
    def test_the_first_page_brings_every_index_over_it(self, toy):
        changes = new(toy, "function", "Show a reading", group="readings/daily")
        assert [(file.rel, file.kind) for file in changes.written] == [
            ("docs/architecture/functions/readings/daily/show-a-reading.rst", "page"),
            ("docs/architecture/functions/readings/daily/index.rst", "index"),
            ("docs/architecture/functions/readings/index.rst", "index"),
            ("docs/architecture/functions/index.rst", "index"),
            ("docs/architecture/index.rst", "index"),
            ("docs/index.rst", "index"),
        ]
        assert entries(toy, "index.rst") == ["guide", "architecture/index"]
        assert entries(toy, "architecture/index.rst") == ["functions/index"]
        assert entries(toy, "architecture/functions/index.rst") == ["readings/index"]
        assert entries(toy, "architecture/functions/readings/index.rst") == ["daily/index"]
        assert entries(toy, "architecture/functions/readings/daily/index.rst") == ["show-a-reading"]
        assert "Weather station" in text(toy, "architecture/index.rst")

    def test_the_next_ones_are_added_and_the_levels_keep_their_order(self, toy):
        for level, title in (("function", "One"), ("function", "Two"), ("system", "It"),
                             ("component", "Store")):
            new(toy, level, title)
        assert entries(toy, "architecture/functions/index.rst") == ["one", "two"]
        assert entries(toy, "architecture/index.rst") == [
            "system/index", "components/index", "functions/index"]
        assert entries(toy, "index.rst").count("architecture/index") == 1

    def test_an_index_somebody_wrote_keeps_its_words(self, toy):
        mine = "Functions\n=========\n\nOur words.\n\n.. toctree::\n   :caption: Ours\n\n   old\n"
        write(toy, "docs/architecture/functions/index.rst", mine)
        new(toy, "function", "New")
        assert text(toy, "architecture/functions/index.rst") == mine + "   new\n"

    def test_what_is_owed_is_the_build(self, toy):
        assert new(toy, "system", "It").owed == ("invariant docs build",)


class TestWhatIsRefused:
    def refused(self, root, *args, **more):
        before = files_of(root)
        with pytest.raises(UsageError) as caught:
            new(root, *args, **more)
        assert files_of(root) == before
        return str(caught.value)

    def test_a_level_the_project_does_not_have(self, toy):
        said = self.refused(toy, "module", "One")
        assert "no level 'module'" in said and "system, subsystem, component" in said

    @pytest.mark.parametrize("title", ["", "  ", "Two\nlines", "Index", "設計", "-"])
    def test_a_title_that_names_nothing(self, toy, title):
        self.refused(toy, "component", title)

    @pytest.mark.parametrize("group", ["", "/abs", "../up", "a//b", "a b", "queue/index", "x.y"])
    def test_a_group_that_is_no_folder_of_the_level(self, toy, group):
        assert "--in names a folder" in self.refused(toy, "component", "One", group=group)

    def test_a_page_that_is_there_in_either_format(self, toy):
        write(toy, "docs/architecture/components/one.md", "# One\n")
        assert "docs/architecture/components/one.md is there already" in self.refused(
            toy, "component", "One")

    def test_an_id_that_any_page_of_the_docs_project_holds(self, toy):
        write(toy, "docs/decisions/ADR-001-x.rst",
              "X\n=\n\n- .. comp:: One\n     :id: COMP_ONE\n")
        assert "COMP_ONE is a need on docs/decisions/ADR-001-x.rst already" in self.refused(
            toy, "component", "One")

    def test_an_id_that_is_only_shown_or_linked_is_free(self, toy):
        write(toy, "docs/guide.rst", (
            "Guide\n=====\n\nSee :need:`COMP_ONE`::\n\n   .. comp:: One\n      :id: COMP_ONE\n"))
        assert new(toy, "component", "One").need_id == "COMP_ONE"

    def test_a_dry_run_says_the_same_and_writes_nothing(self, toy):
        before = files_of(toy)
        dry = new(toy, "component", "One", dry_run=True)
        assert files_of(toy) == before
        real = new(toy, "component", "One")
        assert dry.dry_run and dry.written == real.written and len(real.written) == 4
        assert real.longest.lines == pages.length(real.longest.path.read_text())

    def test_whoever_admits_is_asked_first(self, toy):
        def admit(paths):
            raise UsageError(f"{len(paths)} paths are locked")

        assert "4 paths are locked" in self.refused(toy, "component", "One", admit=admit)

    def test_a_project_without_a_docs_project(self, toy):
        (toy / "docs/conf.py").unlink()
        assert "no docs project" in self.refused(toy, "component", "One")

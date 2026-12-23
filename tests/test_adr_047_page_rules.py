# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-047 D2: `docs.page_size` and `docs.page_level`, which stand at the entry
of every landing. A page of the docs project has at most the limit's lines, or is
no longer than it was at the base, or holds one decision or item alone, or is
invariant's own; anything else fails and names what cuts it. A new architecture
page lies on a level. Both start in a project only with its own split (ruling 9):
once each required level has a page. Each way past and each way to fail, in the
repository and in a store. And a signpost (D6), which describes nothing,
satisfies neither `docs.read_architecture` nor `docs.updated`."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml
from test_adr_014_docs_lock import (  # noqa: F401 - fixtures are used by name
    two,
)
from test_adr_014_docs_lock_host import (  # noqa: F401 - fixtures are used by name
    hosts,
)
from test_adr_014_per_leg_gates import (
    change_source,
    ctx_for,
    gate,
    lock,
    read_doc,
    unlock,
    write_doc,
)
from test_adr_014_per_leg_gates import commit as commit_store

from invariant.core import guidelines, needs, pagecheck
from invariant.core.machines import load_pipeline_machine
from invariant.core.manifest import MANIFEST_RELPATH, Level, Manifest
from invariant.core.pages import Moved, render_signpost
from invariant.core.rules import (
    RuleContext,
    design_snapshot,
    evaluate,
    get_rule,
    is_architecture_doc,
)

SIZE, LEVEL = "docs.page_size", "docs.page_level"
LIMIT = 10


def page(lines: int, title: str = "A page") -> str:
    """An rST page of exactly ``lines`` lines."""
    head = [title, "=" * len(title), ""]
    return "\n".join([*head, *(f"Line {n}." for n in range(lines - len(head)))]) + "\n"


def one_need(directive: str, need: str, lines: int) -> str:
    """A page of ``lines`` lines holding one need and nothing beside it."""
    head = [need, "=" * len(need), "", f".. {directive}:: One thing", f"   :id: {need}", ""]
    return "\n".join([*head, *(f"   Line {n}." for n in range(lines - len(head)))]) + "\n"


def signpost(title: str = "Overview") -> str:
    """What `docs move` leaves at an old address."""
    moved = (Moved("Layers", ("/architecture/system/index",)),)
    return render_signpost(title, moved, why="Split by level.")


def git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str = "change") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


def settings(root: Path, *, docs: dict | None = None, **extra) -> None:
    body = {
        "version": 1,
        "project": {"name": "toy", "ecosystems": ["python"]},
        "docs": {"format": "sphinx", "pages": {"max_lines": LIMIT}, **(docs or {})},
        "items": {"backend": "sphinx_needs", "path": "docs/backlog.rst"},
        **extra,
    }
    write(root, MANIFEST_RELPATH.as_posix(), yaml.safe_dump(body))


def new_main(tmp_path: Path) -> Path:
    main = tmp_path / "main"
    main.mkdir()
    git(main, "init", "-q", "-b", "master")
    git(main, "config", "user.email", "test@example.invalid")
    git(main, "config", "user.name", "Test")
    return main


def project(tmp_path: Path, *, split: bool) -> Path:
    """The worktree of a session on a docs project at docs/ with a long
    overview, a short page, a long record and a long backlog: before its split,
    or after it, with the level pages in place and those pages not yet cut."""
    main = new_main(tmp_path)
    settings(main)
    if split:
        write(main, "docs/architecture/index.rst", page(5))
        write(main, "docs/architecture/system/index.rst", page(5))
    write(main, "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(main, "docs/index.rst", page(4))
    write(main, "docs/architecture/overview.rst", page(30, "Overview"))
    write(main, "docs/architecture/short.rst", page(8, "Short"))
    write(main, "docs/decisions/ADR-001-a-choice.rst", page(30, "ADR-001"))
    write(main, "docs/backlog.rst", page(30, "Backlog"))
    write(main, "docs/guide/start.md", "# Start\n" * 30)
    write(main, "README.md", "# Toy\n" * 30)
    write(main, "pkg/mod.py", "x = 1\n")
    commit(main, "init")
    git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "session/one")
    return tmp_path / "wt"


@pytest.fixture
def toy(tmp_path):
    return project(tmp_path, split=True)


@pytest.fixture
def unsplit(tmp_path):
    return project(tmp_path, split=False)


def ctx(wt: Path, *, cwd: Path | None = None, **session) -> RuleContext:
    """The context a landing sees: the session standing in its own worktree."""
    record = {"worktree": str(wt), "base": "master", "branch": "session/one", **session}
    cwd = cwd or wt
    return RuleContext(manifest=Manifest.locate(cwd), cwd=cwd, session=record)


def judged(wt: Path, rule: str = SIZE, **kwargs):
    (result,) = evaluate([rule], ctx(wt, **kwargs))
    return result


def passed(verdict) -> bool:
    return verdict.ok and not verdict.skipped


# -- docs.page_size: the ways past ---------------------------------------------


class TestWaysPastTheLimit:
    def test_a_page_with_at_most_the_limits_lines(self, toy):
        write(toy, "docs/architecture/new.rst", page(LIMIT))
        write(toy, "docs/architecture/short.rst", page(9, "Short"))
        commit(toy)
        verdict = judged(toy).verdict
        assert passed(verdict)
        assert "2 page(s) read against the limit of 10 lines" in verdict.message

    @pytest.mark.parametrize("lines", [29, 30])
    def test_a_long_page_that_did_not_grow(self, toy, lines):
        write(toy, "docs/architecture/overview.rst", page(lines, "Overvieu"))
        write(toy, "docs/architecture/short.rst", page(9, "Short"))
        commit(toy)
        verdict = judged(toy).verdict
        assert passed(verdict)
        assert "2 page(s) read" in verdict.message
        assert (
            f"passed only because it did not grow: docs/architecture/overview.rst "
            f"({lines} lines, 30 before)" in verdict.message
        )
        assert "short.rst" not in verdict.message

    @pytest.mark.parametrize("directive, need", [
        ("dec", "DEC_ADR_002_D1"), ("idea", "IDEA_007"), ("bug", "BUG_007"),
    ])
    def test_one_decision_or_one_item_alone(self, toy, directive, need):
        write(toy, "docs/decisions/ADR-002/D1.rst", one_need(directive, need, 40))
        commit(toy)
        verdict = judged(toy).verdict
        assert passed(verdict)
        assert "docs/decisions/ADR-002/D1.rst (one decision or item alone)" in verdict.detail

    @pytest.mark.parametrize("rel, fmt", [("docs/rules.rst", "sphinx"),
                                          ("docs/architecture/rules.md", "markdown")])
    def test_a_page_invariant_writes_itself(self, toy, rel, fmt):
        write(toy, rel, guidelines.managed_text(page(40, "Rules"), fmt))
        commit(toy)
        verdict = judged(toy).verdict
        assert passed(verdict)
        assert f"{rel} (written by invariant)" in verdict.detail


# -- docs.page_size: the ways to fail it ---------------------------------------


class TestWaysToFailIt:
    def test_a_new_page_over_it(self, toy):
        write(toy, "docs/architecture/new.rst", page(11))
        commit(toy)
        verdict = judged(toy).verdict
        assert not verdict.ok
        assert "docs/architecture/new.rst (11 lines, new)" in verdict.message
        assert "10 lines" in verdict.message

    def test_a_page_that_passes_it_now(self, toy):
        write(toy, "docs/architecture/short.rst", page(12, "Short"))
        commit(toy)
        verdict = judged(toy).verdict
        assert not verdict.ok
        assert "docs/architecture/short.rst (12 lines, 8 before)" in verdict.message

    def test_a_long_page_one_line_longer(self, toy):
        write(toy, "docs/architecture/overview.rst", page(31, "Overview"))
        commit(toy)
        verdict = judged(toy).verdict
        assert not verdict.ok
        assert "docs/architecture/overview.rst (31 lines, 30 before)" in verdict.message
        assert "never longer" in verdict.detail

    def test_a_long_page_at_a_new_address_is_new_there(self, toy):
        git(toy, "mv", "docs/architecture/overview.rst", "docs/architecture/moved.rst")
        commit(toy)
        verdict = judged(toy).verdict
        assert not verdict.ok
        assert "docs/architecture/moved.rst (30 lines, new)" in verdict.message

    def test_a_decision_with_something_beside_it(self, toy):
        text = one_need("dec", "DEC_ADR_002_D1", 40) + "\nA sentence beside it.\n"
        write(toy, "docs/decisions/ADR-002/D1.rst", text)
        commit(toy)
        assert "docs/decisions/ADR-002/D1.rst (42 lines, new)" in judged(toy).verdict.message

    def test_an_element_alone_is_neither_a_decision_nor_an_item(self, toy):
        write(toy, "docs/architecture/one.rst", one_need("comp", "COMP_ONE", 40))
        commit(toy)
        assert not judged(toy).verdict.ok

    def test_markdown_is_measured_too(self, toy):
        write(toy, "docs/guide/start.md", "# Start\n" * 31)
        commit(toy)
        assert "docs/guide/start.md (31 lines, 30 before)" in judged(toy).verdict.message

    def test_each_is_named_and_a_long_one_that_shrank_is_not(self, toy):
        write(toy, "docs/architecture/overview.rst", page(20, "Overview"))
        write(toy, "docs/architecture/a.rst", page(11))
        write(toy, "docs/architecture/b.rst", page(12))
        commit(toy)
        verdict = judged(toy).verdict
        assert verdict.message.startswith("2 page(s)")
        assert "a.rst" in verdict.message and "b.rst" in verdict.message
        assert "overview.rst" not in verdict.message

    def test_the_default_limit_is_500_lines(self, toy):
        settings(toy, docs={"pages": {}})
        write(toy, "docs/architecture/fits.rst", page(500))
        commit(toy)
        assert passed(judged(toy).verdict)
        write(toy, "docs/architecture/over.rst", page(501))
        commit(toy)
        assert "docs/architecture/over.rst (501 lines, new)" in judged(toy).verdict.message


class TestWhatCutsIt:
    """Each kind of page names its own way (D4, D6, D7)."""

    def fixes(self, toy, rel: str, text: str) -> tuple[str, ...]:
        write(toy, rel, text)
        commit(toy)
        verdict = judged(toy).verdict
        assert not verdict.ok
        return verdict.fixes

    def test_an_architecture_page(self, toy):
        fixes = "\n".join(self.fixes(toy, "docs/architecture/overview.rst", page(31)))
        assert "invariant docs move <plan.yaml>" in fixes
        assert 'invariant docs page new <level> "<title>"' in fixes
        assert "decision split" not in fixes

    @pytest.mark.parametrize("rel", [
        "docs/decisions/ADR-001-a-choice.rst", "docs/decisions/ADR-001/D4.rst",
    ])
    def test_a_decision_record_or_a_page_of_its_folder(self, toy, rel):
        assert self.fixes(toy, rel, page(31)) == ("invariant docs decision split ADR-001",)

    def test_each_record_once(self, toy):
        write(toy, "docs/decisions/ADR-002-another.rst", page(11))
        write(toy, "docs/decisions/ADR-001/D4.rst", page(11))
        assert self.fixes(toy, "docs/decisions/ADR-001-a-choice.rst", page(31)) == (
            "invariant docs decision split ADR-001", "invariant docs decision split ADR-002",
        )

    def test_the_backlogs_one_page(self, toy):
        assert self.fixes(toy, "docs/backlog.rst", page(31)) == (
            "invariant item migrate --to sphinx_needs --path <folder>",
        )

    def test_a_page_of_the_backlogs_folder(self, toy):
        settings(toy, items={"backend": "sphinx_needs", "path": "docs/items"})
        (fix,) = self.fixes(toy, "docs/items/BUG_001.rst", page(31))
        assert "invariant item set" in fix and "docs/items/BUG_001.rst" in fix

    @pytest.mark.parametrize("rel", [
        "docs/guide/start.md", "docs/architecture/notes.md", "docs/decisions/index.rst",
        "docs/ui.rst",
    ])
    def test_a_page_no_command_cuts_is_cut_by_hand(self, toy, rel):
        assert self.fixes(toy, rel, "# Start\n" * 31) == (
            f"cut {rel} by hand: put a part of it on a page of its own",
        )

    def test_every_page_is_named_however_many(self, toy):
        for n in range(8):
            write(toy, f"docs/guide/g{n}.md", "# G\n" * 11)
        commit(toy)
        verdict = judged(toy).verdict
        for n in range(8):
            assert f"docs/guide/g{n}.md (11 lines, new)" in verdict.message + verdict.detail


# -- docs.page_size: what it leaves alone ----------------------------------------


class TestWhatItIsNotAskedAbout:
    def test_no_limit(self, toy):
        settings(toy, docs={"pages": {"max_lines": None}})
        write(toy, "docs/architecture/new.rst", page(900))
        commit(toy)
        verdict = judged(toy).verdict
        assert verdict.skipped and "docs.pages.max_lines is null" in verdict.message

    def test_nothing_changed(self, toy):
        verdict = judged(toy).verdict
        assert verdict.skipped and "nothing changed" in verdict.message

    def test_no_page_is_touched(self, toy):
        write(toy, "pkg/mod.py", "x = 2\n")
        write(toy, "README.md", "# Toy\n" * 90)
        write(toy, "docs/architecture/map.svg", "<svg/>\n" * 90)
        commit(toy)
        verdict = judged(toy).verdict
        assert verdict.skipped and "no page under docs/" in verdict.message

    def test_a_page_the_change_removes(self, toy):
        git(toy, "rm", "-q", "docs/architecture/overview.rst")
        commit(toy)
        assert judged(toy).verdict.skipped


class TestWithNoDocsProject:
    """The architecture pages stand in for the docs project."""

    @pytest.fixture
    def plain(self, tmp_path):
        main = new_main(tmp_path)
        settings(main, docs={"format": "markdown"}, items={"path": "docs/backlog"})
        write(main, "docs/architecture/overview.md", "# Overview\n" * 30)
        write(main, "docs/architecture/system/index.md", "# System\n")
        commit(main, "init")
        git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "session/one")
        return tmp_path / "wt"

    def test_an_architecture_page_is_held_and_another_is_not(self, plain):
        write(plain, "docs/notes.md", "# Notes\n" * 90)
        commit(plain)
        verdict = judged(plain).verdict
        assert verdict.skipped and "no page under docs/architecture/" in verdict.message
        write(plain, "docs/architecture/overview.md", "# Overview\n" * 31)
        commit(plain)
        assert "docs/architecture/overview.md (31 lines, 30 before)" in (
            judged(plain).verdict.message
        )


class TestAnUnansweredQuestionIsNoPass:
    def test_a_changed_set_nobody_can_establish(self, toy):
        verdict = judged(toy, base="").verdict
        assert not verdict.ok and "could not be established" in verdict.message
        assert not judged(toy, LEVEL, base="").verdict.ok

    def test_a_base_that_cannot_be_read(self, toy):
        write(toy, "docs/architecture/overview.rst", page(30, "Overview"))
        verdict = judged(toy, base="gone", files=["docs/architecture/overview.rst"]).verdict
        assert not verdict.ok
        assert "docs/architecture/overview.rst" in verdict.message
        assert "cannot be told" in verdict.message
        # A page within the limit never needs its base.
        assert passed(judged(toy, base="gone", files=["docs/architecture/short.rst"]).verdict)


class TestHowHard:
    @pytest.mark.parametrize("profile, level, blocks", [
        ("loose", Level.WARN, False), ("standard", Level.BLOCK, True),
        ("strict", Level.BLOCK, True),
    ])
    @pytest.mark.parametrize("rule", [SIZE, LEVEL])
    def test_loose_only_warns(self, toy, rule, profile, level, blocks):
        settings(toy, enforcement={"profile": profile})
        write(toy, "docs/architecture/new.rst", page(11))
        commit(toy)
        result = judged(toy, rule)
        assert not result.verdict.ok
        assert (result.level, result.blocks) == (level, blocks)

    @pytest.mark.parametrize("lane", ["tdd", "bugfix", "spec-first", "chore", "docs"])
    def test_both_stand_beside_the_update_gate_at_every_landing(self, toy, lane):
        machine = load_pipeline_machine(Manifest.locate(toy), lane)
        (landing,) = machine.states_with_role("landing")
        entry = list(machine.state(landing).entry_gates)
        at = entry.index("docs.updated")
        assert entry[at + 1:at + 3] == [SIZE, LEVEL]

    def test_the_landing_reads_the_sessions_tree_from_the_main_checkout(self, toy, tmp_path):
        write(toy, "docs/architecture/new.rst", page(11))
        commit(toy)
        verdict = judged(toy, cwd=tmp_path / "main").verdict
        assert "docs/architecture/new.rst (11 lines, new)" in verdict.message


# -- when both start ----------------------------------------------------------------


class TestTheyStartWithTheProjectsOwnSplit:
    """Ruling 9: until a project has its level pages, nobody is stopped there."""

    def test_a_huge_backlog_lands_a_longer_one_until_then(self, unsplit, tmp_path):
        """The limit as shipped, and a backlog of 65,000 lines that every filed
        item makes longer."""
        main = tmp_path / "main"
        settings(main, docs={"pages": {}})
        write(main, "docs/backlog.rst", page(65_000, "Backlog"))
        commit(main, "a long history")
        git(unsplit, "merge", "-q", "--ff-only", "master")
        write(unsplit, "docs/backlog.rst", page(65_040, "Backlog"))
        commit(unsplit)
        result = judged(unsplit)
        assert result.verdict.skipped and not result.blocks
        for said in ("1 touched page(s) over the limit of 500 lines",
                     "The stop starts once the project has its level pages",
                     "docs/architecture/ has no page in system yet", "invariant docs assess"):
            assert said in result.verdict.message, said

        write(unsplit, "docs/architecture/system/index.rst", page(5))
        commit(unsplit)
        result = judged(unsplit)
        assert result.blocks
        assert "docs/backlog.rst (65040 lines, 65000 before)" in result.verdict.message

    TWO = ({"id": "system", "folder": "system"},
           {"id": "component", "folder": "parts", "required": True})
    NONE = ({"id": "part", "folder": "parts"}, {"id": "flow", "folder": "flows"})

    @pytest.mark.parametrize("levels, on, started, waits", [
        ((), (), False, "has no page in system yet"),
        # A folder that happens to be called components is no split.
        ((), ("components/a.rst",), False, "has no page in system yet"),
        ((), ("system/a.rst",), True, None),
        (TWO, ("system/a.rst",), False, "has no page in parts yet"),
        (TWO, ("system/a.rst", "parts/b.md"), True, None),
        (NONE, (), False, "has no page on any level yet"),
        (NONE, ("flows/b.rst",), True, None),
    ])
    def test_both_at_once_when_each_required_level_has_a_page(
        self, unsplit, levels, on, started, waits
    ):
        settings(unsplit, docs={"levels": list(levels) or None})
        write(unsplit, "docs/architecture/long.rst", page(11))
        (unsplit / "docs/architecture/system").mkdir()  # an empty folder is no level
        for rel in on:
            write(unsplit, f"docs/architecture/{rel}", page(5))
        commit(unsplit)
        for rule in (SIZE, LEVEL):
            verdict = judged(unsplit, rule).verdict
            if started:
                assert not verdict.ok and "docs/architecture/long.rst" in verdict.message, rule
            else:
                assert verdict.skipped and waits in verdict.message, rule

    def test_only_what_the_limit_would_hold_is_counted(self, unsplit):
        write(unsplit, "docs/architecture/overview.rst", page(29, "Overview"))
        write(unsplit, "docs/architecture/short.rst", page(9, "Short"))
        write(unsplit, "docs/decisions/ADR-002/D1.rst", one_need("dec", "DEC_ADR_002_D1", 40))
        write(unsplit, "docs/rules.rst", guidelines.managed_text(page(40), "sphinx"))
        commit(unsplit)
        assert judged(unsplit).verdict.message.startswith("1 touched page(s) over the limit")

    @pytest.mark.parametrize("rule", [SIZE, LEVEL])
    def test_a_change_nobody_can_establish_stops_nobody_either(self, unsplit, rule):
        assert judged(unsplit, rule, base="").verdict.skipped
        named = ["docs/architecture/overview.rst"]
        assert judged(unsplit, rule, base="gone", files=named).verdict.skipped

    @pytest.mark.parametrize("rule", [SIZE, LEVEL])
    def test_a_project_with_no_docs_project_waits_too(self, tmp_path, rule):
        main = new_main(tmp_path)
        settings(main, docs={"format": "markdown"})
        write(main, "docs/architecture/overview.md", "# Overview\n" * 30)
        commit(main, "init")
        git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "session/one")
        write(tmp_path / "wt", "docs/architecture/overview.md", "# Overview\n" * 31)
        write(tmp_path / "wt", "docs/architecture/new.md", "# New\n" * 31)
        commit(tmp_path / "wt")
        assert judged(tmp_path / "wt", rule).verdict.skipped


# -- docs.page_level ---------------------------------------------------------------


class TestPageLevel:
    @pytest.mark.parametrize("rel", [
        "docs/architecture/components/rules.rst",
        "docs/architecture/functions/queue/chain.rst",
        "docs/architecture/system/notes.md",
    ])
    def test_a_new_page_on_a_level(self, toy, rel):
        write(toy, rel, page(5))
        commit(toy)
        verdict = judged(toy, LEVEL).verdict
        assert passed(verdict) and "1 architecture page(s)" in verdict.message

    @pytest.mark.parametrize("rel", [
        "docs/architecture/notes.rst",
        "docs/architecture/misc/notes.rst",
        "docs/architecture/misc/index.rst",
    ])
    def test_a_new_page_on_none_fails_naming_it_and_the_folders(self, toy, rel):
        write(toy, rel, page(5))
        write(toy, "docs/architecture/domains/session.rst", page(5))
        commit(toy)
        verdict = judged(toy, LEVEL).verdict
        assert not verdict.ok
        assert rel in verdict.message and "session.rst" not in verdict.message
        for folder in ("system", "subsystems", "components", "domains", "functions",
                       "interfaces", "hardware", "deployment"):
            assert folder in verdict.detail, folder
        assert 'invariant docs page new <level> "<title>"' in verdict.fixes

    def test_a_page_that_was_there_before_is_left_alone(self, toy):
        write(toy, "docs/architecture/overview.rst", page(29, "Overview"))
        commit(toy)
        assert passed(judged(toy, LEVEL).verdict)

    def test_the_index_a_signpost_and_a_generated_page_need_no_level(self, unsplit):
        write(unsplit, "docs/architecture/system/index.rst", page(5))
        write(unsplit, "docs/architecture/index.rst", page(5))
        write(unsplit, "docs/architecture/old.rst", signpost("Old"))
        write(unsplit, "docs/architecture/checklist/layers.rst",
              guidelines.managed_text(page(5), "sphinx"))
        commit(unsplit)
        verdict = judged(unsplit, LEVEL).verdict
        assert passed(verdict) and "4 architecture page(s)" in verdict.message

    def test_a_projects_own_levels_are_the_ones_it_is_held_to(self, toy):
        settings(toy, docs={"levels": [{"id": "system", "folder": "whole"},
                                       {"id": "safety", "folder": "safety"}]})
        write(toy, "docs/architecture/whole/index.rst", page(5))
        write(toy, "docs/architecture/safety/limits.rst", page(5))
        commit(toy)
        assert passed(judged(toy, LEVEL).verdict)
        write(toy, "docs/architecture/components/rules.rst", page(5))
        commit(toy)
        verdict = judged(toy, LEVEL).verdict
        assert "docs/architecture/components/rules.rst" in verdict.message
        assert "whole, safety" in verdict.detail

    def test_what_is_no_architecture_page_is_not_asked(self, toy):
        write(toy, "docs/guide/more.md", "# More\n")
        write(toy, "docs/decisions/ADR-002-b.rst", page(5))
        commit(toy)
        verdict = judged(toy, LEVEL).verdict
        assert verdict.skipped and "no architecture page" in verdict.message

    def test_records_and_items_beside_the_levels_in_one_folder(self, toy):
        """A docs project whose architecture folder is the project itself."""
        settings(toy, paths={"docs": "docs"}, items={
            "backend": "sphinx_needs", "path": "docs/items"})
        write(toy, "docs/system/index.rst", page(5))
        write(toy, "docs/decisions/ADR-002-b.rst", page(5))
        write(toy, "docs/items/BUG_001.rst", page(5))
        commit(toy)
        assert passed(judged(toy, LEVEL).verdict)
        write(toy, "docs/notes.rst", page(5))
        commit(toy)
        assert "docs/notes.rst" in judged(toy, LEVEL).verdict.message

    def test_nothing_changed(self, toy):
        assert judged(toy, LEVEL).verdict.skipped

    def test_a_base_that_cannot_be_read_is_no_pass(self, toy):
        write(toy, "docs/architecture/notes.rst", page(5))
        verdict = judged(
            toy, LEVEL, base="gone", files=["docs/architecture/notes.rst"]
        ).verdict
        assert not verdict.ok and "cannot be told" in verdict.message


# -- in a store ----------------------------------------------------------------------


class TestInAStore:
    """The change and the base are read there, as `docs.updated` reads them:
    the docs-lock spans say what changed and where each began."""

    LONG, SYSTEM = "docs/architecture/overview.rst", "docs/architecture/system/index.rst"

    @pytest.fixture
    def shelf(self, hosts, capsys):
        """The store's docs after their split, with a long overview not yet
        cut, under a limit of ten lines."""
        config = hosts.store / "invariant.yaml"
        body = yaml.safe_load(config.read_text(encoding="utf-8"))
        for entry in body["store"]["repos"].values():
            entry["docs"]["pages"] = {"max_lines": LIMIT}
        config.write_text(yaml.safe_dump(body), encoding="utf-8")
        write_doc(hosts.store, self.LONG, page(30, "Overview"))
        write_doc(hosts.store, self.SYSTEM, page(5))
        commit_store(hosts.store)
        hosts.taken = lambda: lock(hosts, capsys, "architecture")
        hosts.freed = lambda: unlock(hosts, capsys)
        return hosts

    def judged(self, shelf, rule: str = SIZE):
        return get_rule(rule).fn(ctx_for(shelf.widgets))

    def change(self, shelf, rel: str, text: str) -> None:
        write_doc(shelf.store, rel, text)
        commit_store(shelf.store)

    def test_no_span_is_nothing_changed(self, shelf):
        write(shelf.widgets, "docs/architecture/in-the-repo.md", "# x\n" * 90)
        for rule in (SIZE, LEVEL):
            verdict = self.judged(shelf, rule)
            assert verdict.skipped and "store leg" in verdict.message, rule

    def test_the_ways_past(self, shelf):
        shelf.taken()
        self.change(shelf, self.LONG, page(29, "Overview"))
        self.change(shelf, "docs/architecture/new.rst", page(LIMIT))
        verdict = self.judged(shelf)
        assert passed(verdict)
        assert "2 page(s) read" in verdict.message
        assert "docs/architecture/overview.rst (29 lines, 30 before)" in verdict.message

    def test_a_page_that_grew_and_a_new_one_fail(self, shelf):
        shelf.taken()
        self.change(shelf, self.LONG, page(31, "Overview"))
        self.change(shelf, "docs/architecture/new.rst", page(11))
        verdict = self.judged(shelf)
        assert not verdict.ok
        assert "docs/architecture/overview.rst (31 lines, 30 before)" in verdict.message
        assert "docs/architecture/new.rst (11 lines, new)" in verdict.message

    def test_what_a_held_unit_carries_uncommitted_is_read_as_it_stands(self, shelf):
        shelf.taken()
        write_doc(shelf.store, self.LONG, page(31, "Overview"))
        assert not self.judged(shelf).ok

    def test_taking_the_lock_again_forgets_no_growth(self, shelf):
        shelf.taken()
        self.change(shelf, self.LONG, page(40, "Overview"))
        shelf.freed()
        shelf.taken()
        self.change(shelf, self.LONG, page(39, "Overview"))
        assert "(39 lines, 30 before)" in self.judged(shelf).message

    def test_what_another_session_cut_in_between_stays_cut(self, shelf):
        shelf.taken()
        self.change(shelf, self.LONG, page(29, "Overview"))
        shelf.freed()
        self.change(shelf, self.LONG, page(12, "Overview"))
        shelf.taken()
        self.change(shelf, self.LONG, page(14, "Overview"))
        assert "(14 lines, 12 before)" in self.judged(shelf).message

    def test_a_new_page_lies_on_a_level(self, shelf):
        shelf.taken()
        self.change(shelf, "docs/architecture/notes.rst", page(5))
        self.change(shelf, self.LONG, page(20, "Overview"))
        verdict = self.judged(shelf, LEVEL)
        assert not verdict.ok and "docs/architecture/notes.rst" in verdict.message
        assert self.LONG not in verdict.message

    def test_neither_starts_before_the_stores_own_split(self, shelf):
        (shelf.store / self.SYSTEM).unlink()
        commit_store(shelf.store)
        assert all(self.judged(shelf, rule).skipped for rule in (SIZE, LEVEL))
        shelf.taken()
        self.change(shelf, self.LONG, page(31, "Overview"))
        self.change(shelf, "docs/architecture/notes.rst", page(5))
        size, level = (self.judged(shelf, rule) for rule in (SIZE, LEVEL))
        assert size.skipped and size.message.startswith("1 touched page(s) over the limit")
        assert level.skipped and "docs/architecture/ has no page in system yet" in level.message
        self.change(shelf, self.SYSTEM, page(5))
        assert not self.judged(shelf).ok and not self.judged(shelf, LEVEL).ok

    @pytest.mark.parametrize("rule", [SIZE, LEVEL])
    def test_a_store_leg_that_cannot_be_read_fails(self, shelf, rule):
        shelf.taken()
        self.change(shelf, self.LONG, page(31, "Overview"))
        context = ctx_for(shelf.widgets)
        for leg in context.session["legs"]:
            for span in leg.get("lock_spans") or []:
                span["acquired_at_sha"] = "0" * 40
        verdict = get_rule(rule).fn(context)
        assert not verdict.ok and not verdict.skipped
        assert verdict.message.startswith("the store leg's changes could not be read")


# -- where each kind of page lives -----------------------------------------------------


class TestWhereAPageLives:
    def test_by_its_folder(self, toy):
        settings(toy, items={"backend": "sphinx_needs", "path": "docs/backlog.rst",
                             "closed_path": "docs/closed"})
        manifest = Manifest.locate(toy)
        homes = pagecheck.homes_of(manifest, manifest.path_for("docs"))
        docs = (toy / "docs").resolve()
        assert homes.root == docs
        for rel, kind, record in (
            ("architecture/overview.rst", pagecheck.ARCHITECTURE, None),
            ("decisions/ADR-001-a-choice.rst", pagecheck.RECORD, "ADR-001"),
            ("decisions/ADR-001/D4.rst", pagecheck.RECORD, "ADR-001"),
            ("decisions/index.rst", pagecheck.OTHER, None),
            ("backlog.rst", pagecheck.BACKLOG, None),
            ("closed/BUG_001.rst", pagecheck.ITEMS, None),
            ("guide/start.md", pagecheck.OTHER, None),
        ):
            assert (homes.kind(docs / rel), homes.record(docs / rel)) == (kind, record), rel

    def test_with_no_docs_project_the_architecture_folder_is_all_there_is(self, tmp_path):
        settings(tmp_path, docs={"format": "markdown"})
        manifest = Manifest.locate(tmp_path)
        homes = pagecheck.homes_of(manifest, manifest.path_for("docs"))
        assert homes.srcdir is None and homes.root == manifest.path_for("docs")

    def test_items_kept_elsewhere_than_the_docs_are_not_among_its_pages(self, hosts):
        manifest = Manifest.locate(hosts.widgets)
        assert manifest.get("records.backlog") != manifest.get("records.docs")
        homes = pagecheck.homes_of(manifest, manifest.path_for("docs"))
        assert homes.items == () and homes.root == (hosts.store / "docs").resolve()

    def test_the_tree_leaves_out_hidden_folders_and_build_output(self, tmp_path):
        for rel in ("a.rst", "b/c.rst", ".venv/x.rst", "_build/y.rst", "b/.draft/z.rst"):
            write(tmp_path, rel, "x\n")
        root = tmp_path.resolve()
        found = [path.relative_to(root).as_posix() for path in needs.tree_files(root)]
        assert found == ["a.rst", "b/c.rst"]
        assert needs.in_tree(root, root / "b" / "c.rst")
        for rel in (".venv/x.rst", "b/.draft/z.rst", "_build/y.rst"):
            assert not needs.in_tree(root, root / rel), rel
        assert not needs.in_tree(root / "b", root / "a.rst")


# -- a signpost and the older docs gates -------------------------------------------------


class TestASignpostDescribesNothing:
    READ, UPDATED = "docs.read_architecture", "docs.updated"
    OLD, NEW = "docs/architecture/overview.rst", "docs/architecture/system/index.rst"

    @pytest.fixture
    def moved(self, toy, tmp_path):
        """A project whose overview is a signpost already, at the base."""
        main = tmp_path / "main"
        write(main, self.OLD, signpost())
        write(main, self.NEW, page(8))
        commit(main, "split")
        git(toy, "merge", "-q", "--ff-only", "master")
        return toy

    def reading(self, wt: Path, *rels: str):
        context = ctx(wt)
        context.pipeline = {"evidence": {"docs_read": [str(wt / rel) for rel in rels]}}
        return get_rule(self.READ).fn(context)

    def test_reading_one_is_no_reading_of_the_architecture(self, moved):
        assert not self.reading(moved, self.OLD).ok
        both = self.reading(moved, self.OLD, self.NEW)
        assert both.ok and "1 architecture doc(s) read" in both.message

    def test_a_page_this_change_made_one_was_still_read(self, toy):
        write(toy, self.OLD, signpost())
        write(toy, self.NEW, page(8))
        commit(toy)
        assert self.reading(toy, self.OLD).ok

    def test_the_recording_side_says_the_same(self, moved):
        manifest = Manifest.locate(moved)
        assert not is_architecture_doc(manifest, moved, moved / self.OLD)
        assert is_architecture_doc(manifest, moved, moved / self.NEW)

    def test_changing_one_alone_updates_nothing(self, moved):
        write(moved, "pkg/mod.py", "x = 2\n")
        write(moved, self.OLD, signpost() + "- one more: :doc:`/architecture/system/index`\n")
        commit(moved)
        assert not judged(moved, self.UPDATED).verdict.ok
        assert design_snapshot(ctx(moved))["docs"] == []
        write(moved, self.NEW, page(9))
        commit(moved)
        verdict = judged(moved, self.UPDATED).verdict
        assert verdict.ok and "1 doc file(s)" in verdict.message
        assert [doc["path"] for doc in design_snapshot(ctx(moved))["docs"]] == [self.NEW]

    def test_in_a_store_too(self, hosts):
        write_doc(hosts.store, self.OLD, signpost())
        commit_store(hosts.store)
        change_source(hosts.widgets)
        read_doc(hosts, hosts.overview)
        assert not gate(hosts.widgets, self.READ).ok
        write_doc(hosts.store, self.OLD, signpost("Overview, moved"))
        commit_store(hosts.store)
        assert not gate(hosts.widgets, self.UPDATED).ok
        read_doc(hosts, hosts.store / "docs/architecture/cli.rst")
        assert gate(hosts.widgets, self.READ).ok
        write_doc(hosts.store, "docs/architecture/cli.rst", page(5))
        commit_store(hosts.store)
        assert gate(hosts.widgets, self.UPDATED).ok

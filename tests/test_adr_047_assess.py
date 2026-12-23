"""ADR-047 D3: the assessment names every page over the limit (`size`) and every
page and folder that does not fit the levels (`levels`). It is read-only, it is
the same twice over an unchanged tree, and it is how a project that has not been
split hears of it without being stopped."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
import yaml
from test_adr_047_page_rules import (
    LIMIT,
    commit,
    git,
    new_main,
    one_need,
    page,
    settings,
    write,
)

from invariant.cli.main import main
from invariant.core import guidelines
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.pages import Moved, render_signpost
from invariant.core.rules import RuleContext, get_rule
from invariant.domains.docs import Assessment, Gap, assess, plan_deliverables

DOCS = "docs/architecture"


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """A docs project at docs/ in the template's shape, with nothing to name."""
    root = new_main(tmp_path)
    settings(root)
    write(root, "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(root, "docs/index.rst", page(4))
    write(root, f"{DOCS}/index.rst", page(5))
    write(root, f"{DOCS}/system/index.rst", page(8))
    commit(root, "init")
    monkeypatch.chdir(root)
    return root


def read(root: Path, only: tuple[str, ...] = ("size", "levels")) -> Assessment:
    manifest = Manifest.locate(root)
    manifest.data["docs"]["assess"]["checks"] = list(only)
    return assess(manifest)


def found(root: Path, check: str) -> list[str]:
    return [gap.render() for gap in read(root).by_check(check)]


class TestSize:
    def test_none_too_long(self, toy):
        assert found(toy, "size") == []

    def test_every_page_of_the_docs_project_the_longest_first(self, toy):
        write(toy, f"{DOCS}/components/a.rst", page(12))
        write(toy, "docs/backlog.rst", page(40))
        write(toy, "docs/guide/b.md", "# B\n" * 12)
        write(toy, "docs/guide/fits.md", "# F\n" * LIMIT)
        write(toy, "README.md", "# Toy\n" * 90)
        assert found(toy, "size") == [
            "docs/backlog.rst: 40 lines, the limit is 10",
            f"{DOCS}/components/a.rst: 12 lines, the limit is 10",
            "docs/guide/b.md: 12 lines, the limit is 10",
        ]

    def test_before_a_projects_own_split_too(self, toy):
        """Ruling 9 holds back the stop, never the report: this is where a
        project hears of its long pages."""
        git(toy, "rm", "-rq", f"{DOCS}/system")
        write(toy, "docs/backlog.rst", page(40))
        assert found(toy, "size") == ["docs/backlog.rst: 40 lines, the limit is 10"]
        (gap,) = read(toy).by_check("levels")
        assert "not in use yet" in gap.detail

    def test_what_may_be_any_length_is_not_named(self, toy):
        write(toy, "docs/decisions/ADR-001/D1.rst", one_need("dec", "DEC_ADR_001_D1", 40))
        write(toy, "docs/rules.rst", guidelines.managed_text(page(40), "sphinx"))
        assert found(toy, "size") == []

    def test_what_is_no_page_of_the_project_is_not_read(self, toy):
        for rel in ("docs/.venv/lib/x.rst", "docs/_build/y.rst", f"{DOCS}/map.svg"):
            write(toy, rel, page(40))
        assert found(toy, "size") == []

    def test_no_limit_names_none(self, toy):
        write(toy, f"{DOCS}/system/long.rst", page(40))
        settings(toy, docs={"pages": {"max_lines": None}})
        assert found(toy, "size") == []

    def test_with_no_docs_project_the_architecture_pages(self, toy):
        (toy / "docs/conf.py").unlink()
        write(toy, "docs/backlog.rst", page(40))
        write(toy, f"{DOCS}/system/long.rst", page(40))
        assert found(toy, "size") == [f"{DOCS}/system/long.rst: 40 lines, the limit is 10"]


class TestLevels:
    def test_the_template_in_use(self, toy):
        assert found(toy, "levels") == []

    def test_no_level_folder_is_one_line(self, toy):
        git(toy, "rm", "-rq", f"{DOCS}/system", f"{DOCS}/index.rst")
        write(toy, f"{DOCS}/overview.rst", page(5))
        write(toy, f"{DOCS}/more.rst", page(5))
        (gap,) = read(toy).by_check("levels")
        assert gap.subject == DOCS
        assert "no level folder" in gap.detail and "not in use yet" in gap.detail

    def test_no_docs_at_all_is_that_line_too(self, toy):
        git(toy, "rm", "-rq", DOCS)
        (gap,) = read(toy).by_check("levels")
        assert "not in use yet" in gap.detail

    def test_a_required_level_with_no_page(self, toy):
        git(toy, "rm", "-q", f"{DOCS}/system/index.rst")
        write(toy, f"{DOCS}/components/index.rst", page(5))
        assert found(toy, "levels") == [
            f"{DOCS}/system/: the System level is required and has no page",
        ]

    def test_a_page_on_no_level(self, toy):
        write(toy, f"{DOCS}/overview.rst", page(5))
        write(toy, f"{DOCS}/misc/notes.md", "# Notes\n")
        assert found(toy, "levels") == [
            f"{DOCS}/misc/notes.md: lies on no level",
            f"{DOCS}/overview.rst: lies on no level",
        ]

    def test_a_signpost_is_known(self, toy):
        write(toy, f"{DOCS}/overview.rst", render_signpost(
            "Overview", (Moved("Layers", ("/architecture/system/index",)),), why="Split."))
        assert found(toy, "levels") == []

    def test_a_level_folder_with_no_index(self, toy):
        write(toy, f"{DOCS}/functions/queue/index.rst", page(5))
        assert found(toy, "levels") == [f"{DOCS}/functions/: has pages and no index page"]

    def test_everything_at_once_in_one_order(self, toy):
        settings(toy, docs={"levels": [
            {"id": "system", "folder": "system"},
            {"id": "component", "folder": "parts", "required": True},
            {"id": "interface", "folder": "interfaces"},
        ]})
        write(toy, f"{DOCS}/interfaces/cli.rst", page(5))
        write(toy, f"{DOCS}/components/a.rst", page(5))
        assert found(toy, "levels") == [
            f"{DOCS}/parts/: the Components level is required and has no page",
            f"{DOCS}/components/a.rst: lies on no level",
            f"{DOCS}/interfaces/: has pages and no index page",
        ]

    def test_records_and_items_in_the_architecture_folder_are_none_of_its_pages(self, toy):
        settings(toy, paths={"docs": "docs"}, items={
            "backend": "sphinx_needs", "path": "docs/backlog.rst"})
        git(toy, "rm", "-rq", DOCS)
        write(toy, "docs/system/index.rst", page(5))
        write(toy, "docs/decisions/ADR-001-a.rst", page(5))
        write(toy, "docs/backlog.rst", page(5))
        write(toy, "docs/rules.rst", guidelines.managed_text(page(5), "sphinx"))
        assert found(toy, "levels") == []


class TestDeterministicAndDigested:
    def test_two_runs_agree_byte_for_byte(self, toy):
        write(toy, f"{DOCS}/overview.rst", page(20))
        write(toy, "docs/backlog.rst", page(20))
        first, second = read(toy), read(toy)
        assert first.render() == second.render() and first.digest == second.digest

    @pytest.mark.parametrize("rel", ["docs/backlog.rst", f"{DOCS}/system/new.md"])
    def test_a_page_either_check_reads_moves_the_digest(self, toy, rel):
        before = read(toy).digest
        write(toy, rel, page(6))
        assert read(toy).digest != before

    def test_so_do_the_limit_and_the_levels(self, toy):
        seen = {read(toy).digest}
        settings(toy, docs={"pages": {"max_lines": 9}})
        seen.add(read(toy).digest)
        settings(toy, docs={"levels": [{"id": "system", "folder": "system"}]})
        seen.add(read(toy).digest)
        assert len(seen) == 3

    def test_a_check_that_is_off_reads_nothing(self, toy):
        before = read(toy, only=("sections",))
        write(toy, "docs/backlog.rst", page(40))
        after = read(toy, only=("sections",))
        assert after.digest == before.digest
        assert "size: off" in after.render() and "levels: off" in after.render()


class TestWhatIsShown:
    @pytest.fixture
    def crowded(self, toy):
        for n in range(5):
            write(toy, f"{DOCS}/page-{n}.rst", page(20 - n))
        return toy

    def test_the_command_lists_all(self, crowded, capsys):
        assert main(["docs", "assess"]) == 0
        text = capsys.readouterr().out
        assert "size: 5 gap(s)" in text and "levels: 5 gap(s)" in text
        for n in range(5):
            assert f"{DOCS}/page-{n}.rst: {20 - n} lines, the limit is 10" in text
            assert f"{DOCS}/page-{n}.rst: lies on no level" in text
        assert main(["--json", "docs", "assess"]) == 0
        checks = json.loads(capsys.readouterr().out)["checks"]
        assert checks["size"][0] == {
            "subject": f"{DOCS}/page-0.rst", "detail": "20 lines, the limit is 10",
        }

    def test_the_health_row_names_three_of_each_and_counts_the_rest(self, crowded):
        verdict = get_rule("docs.assessment").fn(
            RuleContext(manifest=Manifest.locate(crowded), cwd=crowded)
        )
        size, levels = (
            part for part in verdict.detail.split("; ") if part.startswith(("size", "levels"))
        )
        for named in (size, levels):
            assert [n for n in range(5) if f"page-{n}.rst" in named] == [0, 1, 2]
            assert named.endswith("and 2 more")

    def test_three_or_fewer_are_all_named(self, toy):
        write(toy, "docs/backlog.rst", page(12))
        assert read(toy).row_detail() == "size: docs/backlog.rst: 12 lines, the limit is 10"

    def test_the_other_checks_still_name_every_gap(self):
        gaps = tuple(Gap("areas", f"pkg/{n}") for n in range(5))
        row = replace(_assessment(gaps), checks=("areas",)).row_detail()
        assert row == "areas: pkg/0, pkg/1, pkg/2, pkg/3, pkg/4"

    def test_the_plan_is_none_of_theirs(self):
        gaps = (Gap("size", "docs/a.rst", "20 lines, the limit is 10"),
                Gap("levels", DOCS, "holds no level folder"))
        assert plan_deliverables(_assessment(gaps)) == []


class TestWhatTheOnboardingAsksAbout:
    """`init` and `configure` offer to have missing documents written. A page
    that is too long or lies on no level is moved, so neither asks then."""

    @pytest.mark.parametrize("check, asked", [
        ("sections", True), ("areas", True), ("links", True), ("size", False), ("levels", False),
    ])
    def test_only_a_gap_that_writing_closes(self, check, asked):
        assert _assessment((Gap(check, "x"),)).to_write() is asked

    def test_one_such_gap_among_others_is_enough(self):
        gaps = (Gap("size", "x"), Gap("areas", "y"), Gap("levels", "z"))
        assert _assessment(gaps).to_write()
        assert not _assessment(()).to_write()


def _assessment(gaps: tuple[Gap, ...]) -> Assessment:
    return Assessment(
        location=DOCS, format="sphinx", present=True, documents=1, checks=("size", "levels"),
        off=(), areas=(), gaps=gaps, digest="0" * 12,
    )


class TestOtherFormats:
    def test_a_markdown_project_is_measured_and_sorted_alike(self, tmp_path):
        settings(tmp_path, docs={"format": "markdown"})
        write(tmp_path, f"{DOCS}/system/index.md", "# System\n")
        write(tmp_path, f"{DOCS}/long.md", "# Long\n" * 11)
        assert found(tmp_path, "size") == [f"{DOCS}/long.md: 11 lines, the limit is 10"]
        assert found(tmp_path, "levels") == [f"{DOCS}/long.md: lies on no level"]

    def test_a_format_with_no_reader_is_not_assessable(self, tmp_path):
        settings(tmp_path, docs={"format": "asciidoc"})
        write(tmp_path, f"{DOCS}/index.adoc", "= Long\n" * 40)
        for check in ("size", "levels"):
            assert found(tmp_path, check) == ["not assessable: no reader for asciidoc"], check


class TestInAStore:
    def test_the_stores_pages_are_read_and_spelled_from_it(self, tmp_path):
        store, repo = tmp_path / "store", tmp_path / "repo"
        write(store, f"{DOCS}/system/index.rst", page(5))
        write(store, "docs/conf.py", "extensions = ['sphinx_needs']\n")
        write(store, "docs/backlog.rst", page(40))
        write(repo, "docs/backlog.rst", page(90))
        manifest = Manifest.from_raw(
            {"records": {"docs": "store"}, "docs": {
                "format": "sphinx", "pages": {"max_lines": LIMIT},
                "assess": {"checks": ["size", "levels"]}}},
            root=repo, path=repo / MANIFEST_RELPATH, env={}, store_root=store,
        )
        gaps = [gap.render() for gap in assess(manifest).gaps]
        assert gaps == ["docs/backlog.rst: 40 lines, the limit is 10"]


def test_the_shipped_settings_name_them(tmp_path):
    """The default checks of a project that writes nothing (D3: on by default)."""
    path = tmp_path / MANIFEST_RELPATH
    path.parent.mkdir(parents=True)
    path.write_text(yaml.safe_dump({"version": 1}), encoding="utf-8")
    write(tmp_path, f"{DOCS}/overview.md", "# Overview\n" * 501)
    assessment = assess(Manifest.locate(tmp_path))
    assert assessment.checks[-2:] == ("size", "levels")
    assert [gap.render() for gap in assessment.by_check("size")] == [
        f"{DOCS}/overview.md: 501 lines, the limit is 500"
    ]

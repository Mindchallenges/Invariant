"""ADR-047 D8: the pages invariant writes keep to the limit by themselves.

`guidelines render` writes the checklist, the rules as needs and the patterns.
Where one would be longer than `docs.pages.max_lines` it becomes an index at
the same address and a page per section in a folder of its name, a section
still too long going on over the next page. A page within the limit is
written as it always was. Every page is managed, checked before anything is
written and judged by `guidelines.generated_current`, a part that no section
is on any more included; and a file render did not write is never touched.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import write_manifest
from test_adr_018_rules_rst import docs_project
from test_cli import out, payload, run
from test_guidelines_domain import RULESET_REL, write

from invariant.core import guidelines, pages
from invariant.core.guidelines import GeneratedPage
from invariant.core.rules import (
    RenderRefused,
    RuleContext,
    all_rules,
    evaluate,
    plan_render,
)
from invariant.domains.guidelines import GuidelinesDomain

REGISTERED = frozenset(spec.id for spec in all_rules())
#: The shipped catalogue, which alone is longer than one page may be.
CATALOGUE = Path(guidelines.__file__).parents[1] / "data/scaffold/guidelines/patterns.yaml"
CATALOGUE_REL = "docs/guidelines/patterns.yaml"
LIMIT = 60
GATE = "guidelines.generated_current"
#: Two rules, sixteen, none.
COUNTS = {"layers": 2, "style": 16, "empty": 0}


def rule(section: str, number: int, *, more: str = "") -> str:
    return f"""\
  - id: {section}.rule-{number:02d}
    section: {section}
    title: Rule {number} of {section}
    statement: Say it once.
    severity: warn
    phases: [review]
    applies_to: ["**"]
    check: {{kind: judgement, evidence: citation, scope: diff}}
{more}"""


def ruleset_text(counts=None, *, catalogue: bool = False, change=lambda text: text) -> str:
    counts = COUNTS if counts is None else counts
    sections = "".join(f"  - id: {name}\n    title: {name.capitalize()}\n" for name in counts)
    rules = "".join(rule(name, n) for name, many in counts.items() for n in range(1, many + 1))
    named = "catalogue: patterns.yaml\n" if catalogue else ""
    return change(f"version: 2\n{named}sections:\n{sections}rules:\n{rules}")


def parse(text: str) -> guidelines.Ruleset:
    return guidelines.parse(text, registered=REGISTERED)


def rule_pages(text: str | None = None, limit: int | None = LIMIT, **kwargs):
    return guidelines.rule_pages(
        parse(text or ruleset_text()), source=RULESET_REL, limit=limit, **kwargs
    )


def catalogue() -> guidelines.Catalogue:
    raw = CATALOGUE.read_bytes()
    parsed = guidelines.parse(
        ruleset_text(catalogue=True), registered=REGISTERED, location=RULESET_REL,
        read=lambda rel: raw if rel == CATALOGUE_REL else None,
    )
    return parsed.catalogue


def needs(text: str) -> dict[str, str]:
    """Each rule need of a page by its id: every line of it."""
    lines = text.splitlines()
    return {n.id: "\n".join(lines[n.start:n.end]) for n in pages.need_blocks(text, {"rule"})}


def by_path(found) -> dict[str, str]:
    assert len({page.path for page in found}) == len(found), "a page is written twice"
    return {page.path: page.text for page in found}


# -- what the pages are ---------------------------------------------------------------


class TestAPageWithinTheLimit:
    def test_it_is_the_one_page_it_always_was(self):
        ruleset = parse(ruleset_text())
        assert guidelines.rule_pages(ruleset, source=RULESET_REL, limit=500) == (
            GeneratedPage("rules.rst", guidelines.render_rule_needs(ruleset, source=RULESET_REL)),
        )
        assert guidelines.checklist_pages(ruleset, "sphinx", source=RULESET_REL, limit=500) == (
            GeneratedPage(
                "checklist.rst",
                guidelines.render_checklist(ruleset, "sphinx", source=RULESET_REL),
            ),
        )
        assert guidelines.pattern_pages(catalogue(), source=CATALOGUE_REL, limit=5000) == (
            GeneratedPage(
                "patterns.rst", guidelines.render_patterns(catalogue(), source=CATALOGUE_REL)
            ),
        )

    def test_the_last_line_that_fits_and_the_first_that_does_not(self):
        (whole,) = rule_pages(limit=None)
        assert len(rule_pages(limit=pages.length(whole.text))) == 1
        assert len(rule_pages(limit=pages.length(whole.text) - 1)) > 1

    def test_no_limit_cuts_nothing(self):
        assert [p.path for p in rule_pages(limit=None)] == ["rules.rst"]
        assert [
            p.path for p in guidelines.pattern_pages(catalogue(), source=CATALOGUE_REL, limit=None)
        ] == ["patterns.rst"]

    def test_a_page_with_no_rules_yet_stays_one(self):
        for found in (
            guidelines.rule_pages(None, source=None, limit=1),
            guidelines.checklist_pages(None, "sphinx", source=None, limit=1),
            guidelines.pattern_pages(None, source=None, limit=1),
        ):
            assert len(found) == 1

    def test_a_markdown_checklist_is_one_file_whatever_its_length(self):
        ruleset = parse(ruleset_text())
        assert guidelines.checklist_pages(ruleset, "markdown", source=RULESET_REL, limit=1) == (
            GeneratedPage(
                "checklist.md",
                guidelines.render_checklist(ruleset, "markdown", source=RULESET_REL),
            ),
        )


class TestAPageOverTheLimit:
    def test_a_page_per_section_and_a_long_section_on_several(self):
        found = by_path(rule_pages())
        assert list(found) == [
            "rules.rst", "rules/layers.rst", "rules/style.rst", "rules/style-2.rst",
            "rules/style-3.rst", "rules/style-4.rst",
        ]
        assert all(pages.length(text) <= LIMIT for text in found.values())

    def test_every_need_is_there_once_with_the_same_text(self):
        (whole,) = rule_pages(limit=None)
        parts = rule_pages()[1:]
        found = [entry for part in parts for entry in needs(part.text).items()]
        assert found == list(needs(whole.text).items())
        assert len(found) == sum(COUNTS.values())

    def test_every_page_is_managed_and_says_where_it_comes_from(self):
        for page in rule_pages():
            assert guidelines.managed_state(page.text, page.text, "sphinx") == "current"
            assert RULESET_REL in page.text
            assert "invariant guidelines render" in page.text
            assert "Do not edit this file" in page.text

    def test_the_index_counts_each_section_and_leads_to_every_page(self):
        index, *parts = rule_pages()
        assert "- :doc:`rules/layers`: 2 rules" in index.text
        assert (
            "- :doc:`rules/style`: 16 rules, continued on :doc:`page 2 <rules/style-2>`, "
            ":doc:`page 3 <rules/style-3>`, :doc:`page 4 <rules/style-4>`"
        ) in index.text
        toctree = index.text[index.text.index(".. toctree::"):]
        entries = [line.strip() for line in toctree.splitlines()[3:] if line.strip()]
        assert entries == [part.path.removesuffix(".rst") for part in parts]
        assert not needs(index.text)

    def test_a_section_with_no_rules_is_named_and_has_no_page(self):
        index, *parts = rule_pages()
        assert "- Empty: no rules" in index.text
        assert "rules/empty.rst" not in by_path(parts)

    def test_one_rule_changed_changes_its_page_and_the_index(self):
        """The ruleset's digest is on the index alone, so two tasks that
        change rules of two sections meet in one line."""
        changed = ruleset_text(change=lambda t: t.replace("Rule 1 of style", "A new title"))
        before, after = by_path(rule_pages()), by_path(rule_pages(changed))
        assert [path for path in after if after[path] != before[path]] == [
            "rules.rst", "rules/style.rst",
        ]
        digest = parse(changed).digest
        assert [path for path, text in after.items() if digest in text] == ["rules.rst"]

    def test_the_rule_type_is_the_projects_on_every_page(self):
        text = "".join(p.text for p in rule_pages(directive="guide", prefix="GL_"))
        assert text.count(".. guide:: ") == sum(COUNTS.values())
        assert ":id: GL_STYLE_RULE_16" in text and ".. rule::" not in text

    def test_the_checklist_lies_under_its_own_name(self):
        ruleset = parse(ruleset_text())
        found = by_path(guidelines.checklist_pages(
            ruleset, "sphinx", source=RULESET_REL, limit=LIMIT, page="house-rules.rst"
        ))
        assert list(found)[:3] == [
            "house-rules.rst", "house-rules/layers.rst", "house-rules/style.rst",
        ]
        whole = guidelines.render_checklist(ruleset, "sphinx", source=RULESET_REL)
        titled = re.compile(r"^(\S+: Rule .*)\n~+$", re.MULTILINE)
        parts = "".join(text for path, text in found.items() if "/" in path)
        assert titled.findall(parts) == titled.findall(whole)
        assert len(titled.findall(whole)) == sum(COUNTS.values())

    def test_a_rule_longer_than_a_page_stands_alone(self):
        long = "    exceptions:\n" + "".join(
            f"      - {{path: a{n}, reason: r}}\n" for n in range(LIMIT)
        )
        text = ruleset_text({"style": 3}, change=lambda t: t.replace(
            rule("style", 2), rule("style", 2, more=long)
        ))
        found = rule_pages(text)[1:]
        assert [list(needs(page.text)) for page in found] == [
            ["RULE_STYLE_RULE_01"], ["RULE_STYLE_RULE_02"], ["RULE_STYLE_RULE_03"],
        ]
        assert pages.length(found[1].text) > LIMIT

    def test_section_ids_that_would_share_a_file_name_do_not(self):
        names = ("a.b", "A b", "index", "../up", "...")
        text = (
            "version: 1\nsections:\n"
            + "".join(f"  - {{id: {name!r}, title: T}}\n" for name in names)
            + "rules:\n"
        )
        for number, section in enumerate(names):
            text += rule("x", number).replace("section: x", f"section: {section!r}")
        found = by_path(rule_pages(text, limit=20))
        assert list(found) == [
            "rules.rst", "rules/a-b.rst", "rules/a-b-2.rst", "rules/index-2.rst", "rules/up.rst",
            "rules/section.rst",
        ]


class TestThePatterns:
    def test_a_page_per_family_with_each_label_once(self):
        whole = guidelines.render_patterns(catalogue(), source=CATALOGUE_REL)
        found = by_path(guidelines.pattern_pages(catalogue(), source=CATALOGUE_REL, limit=300))
        assert list(found) == ["patterns.rst", *(
            f"patterns/{family}.rst" for family in guidelines.PATTERN_FAMILIES
        )]
        labels = [label for text in found.values() for label in pages.labels(text)]
        assert labels == list(pages.labels(whole))
        assert sorted(labels) == sorted(p.id for p in catalogue().patterns)

    def test_the_index_names_every_pattern_by_its_id(self):
        """`patterns.rst#<id>` in a design or in the code still leads to it."""
        index = guidelines.pattern_pages(catalogue(), source=CATALOGUE_REL, limit=300)[0].text
        for entry in catalogue().patterns:
            assert f"``{entry.id}``: :ref:`{entry.id}`" in index
        assert "- :doc:`patterns/creational`: 5 patterns" in index


class TestThePluginMap:
    TEXT = ruleset_text({"layers": 30}, change=lambda t: t.replace("version: 2", "version: 3")) + (
        "plugins:\n  map:\n    - {id: one, title: One, root: app/one, paths: ['app/one/**'],"
        " entry: ['app/one/api.py']}\n"
    )

    def test_it_has_a_page_beside_the_sections(self):
        ruleset = guidelines.parse(self.TEXT, registered=REGISTERED, engines={"imports"})
        index, *parts = guidelines.rule_pages(ruleset, source=RULESET_REL, limit=80)
        found = by_path(parts)
        assert "Removal proof" in found["rules/plugin-map.rst"]
        assert "- :doc:`rules/plugin-map`: 1 plug-in" in index.text
        whole = guidelines.render_rule_needs(ruleset, source=RULESET_REL).splitlines()
        body = found["rules/plugin-map.rst"].splitlines()[7:]
        assert "\n".join(body) in "\n".join(whole)


# -- what render does with them --------------------------------------------------------


def manifest_body(limit=LIMIT, **extra) -> dict:
    return {
        "version": 1,
        "project": {"name": "demo", "ecosystems": ["python"]},
        "guidelines": {"ruleset": RULESET_REL, "checklist": "docs/checklist.rst"},
        "docs": {"format": "sphinx", "pages": {"max_lines": limit}},
        **extra,
    }


@pytest.fixture
def tree(tmp_path) -> Path:
    write(tmp_path, RULESET_REL, ruleset_text(catalogue=True))
    write(tmp_path, CATALOGUE_REL, CATALOGUE.read_text(encoding="utf-8"))
    docs_project(tmp_path)
    return tmp_path


@pytest.fixture
def at(make_manifest, tree):
    """What render does and the drift gate says in one tree, under a manifest
    with the given blocks."""

    class At:
        def context(self, **body) -> RuleContext:
            return RuleContext(manifest=make_manifest(manifest_body(**body)), cwd=tree)

        def render(self, *, dry_run=False, admit=None, **body):
            return GuidelinesDomain(self.context(**body), admit=admit).render(dry_run=dry_run)

        def verdict(self, **body):
            (result,) = evaluate([GATE], self.context(**body))
            return result.verdict

    return At()


def written(root: Path) -> set[str]:
    docs = root / "docs"
    return {
        path.relative_to(root).as_posix() for path in docs.rglob("*.rst")
        if path.is_file()
    }


def edit(root: Path, rel: str, text: str = "\nA hand edit.\n") -> None:
    path = root / rel
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


STYLE_4 = "docs/rules/style-4.rst"
#: The pages a render of the rules above writes and :func:`shorter` empties.
EMPTIED = ["docs/checklist/style-4.rst", STYLE_4]


def shorter(root: Path) -> None:
    """The ruleset loses four rules, a page of the rules and of the checklist."""
    write(root, RULESET_REL, ruleset_text({**COUNTS, "style": 12}, catalogue=True))


class TestRender:
    def test_it_writes_every_page_and_the_gate_passes(self, at, tree):
        result = at.render()
        assert result.rules_relpath == "docs/rules.rst" and result.rules_status == "new"
        assert result.relpath == "docs/checklist.rst"
        parts = {part.relpath for part in result.parts}
        assert written(tree) == parts | {
            "docs/rules.rst", "docs/checklist.rst", "docs/patterns.rst",
        }
        assert {"docs/rules/style-2.rst", "docs/checklist/layers.rst",
                "docs/patterns/domain.rst"} <= parts
        assert {part.of for part in result.parts} == {
            "docs/rules.rst", "docs/checklist.rst", "docs/patterns.rst",
        }
        assert {part.status for part in result.parts} == {"new"}
        verdict = at.verdict()
        assert verdict.ok, verdict.message
        assert f"{len(written(tree))} generated output(s) current" in verdict.message
        assert {part.status for part in at.render().parts} == {"current"}

    def test_a_dry_run_writes_nothing(self, at, tree):
        before = written(tree)
        result = at.render(dry_run=True)
        assert result.parts and written(tree) == before

    def test_the_default_limit_is_the_projects(self, at, tree):
        at.render(limit=500)
        assert written(tree) == {
            "docs/rules.rst", "docs/checklist.rst", "docs/patterns.rst",
            *(f"docs/patterns/{family}.rst" for family in guidelines.PATTERN_FAMILIES),
        }

    def test_with_no_limit_nothing_is_cut(self, at, tree):
        assert at.render(limit=None).parts == ()
        assert written(tree) == {"docs/rules.rst", "docs/checklist.rst", "docs/patterns.rst"}

    def test_an_old_whole_page_becomes_the_index(self, at, tree):
        at.render(limit=None)
        assert "docs/rules.rst is stale" in at.verdict().message
        result = at.render()
        assert result.rules_status == "stale"
        assert at.verdict().ok


class TestWhatAnEarlierRenderLeft:
    def test_a_part_no_rule_is_on_is_removed_and_named(self, at, tree):
        at.render()
        shorter(tree)
        assert f"{STYLE_4} is left over" in at.verdict().message
        dry = at.render(dry_run=True)
        assert (tree / STYLE_4).is_file()
        done = at.render()
        for result in (dry, done):
            assert [p.relpath for p in result.parts if p.status == "removed"] == EMPTIED
        assert not (tree / STYLE_4).exists()
        assert at.verdict().ok

    def test_it_is_admitted_as_a_write_like_every_page(self, at, tree):
        """In a store the docs lock says who may change what: a page removed is
        a change too, and is asked for before the first one is made."""
        at.render()
        shorter(tree)
        asked: list[Path] = []

        def refuse(paths) -> None:
            asked.extend(paths)
            raise PermissionError

        with pytest.raises(PermissionError):
            at.render(admit=refuse)
        spelled = {path.relative_to(tree).as_posix() for path in asked}
        assert spelled == written(tree)
        assert (tree / STYLE_4).is_file()

    def test_a_page_that_fits_again_takes_its_parts_back(self, at, tree):
        at.render()
        verdict = at.verdict(limit=None)
        assert re.search(r"docs/rules/\S+ and 2 more are left over", verdict.message)
        assert verdict.fixes == ("invariant guidelines render",)
        at.render(limit=None)
        assert written(tree) == {"docs/rules.rst", "docs/checklist.rst", "docs/patterns.rst"}
        assert not (tree / "docs/rules").exists()
        assert at.verdict(limit=None).ok

    def test_one_edited_by_hand_is_kept_and_named(self, at, tree):
        at.render()
        edit(tree, STYLE_4)
        shorter(tree)
        verdict = at.verdict()
        assert f"{STYLE_4} is left over" in verdict.message and "by hand" in verdict.message
        result = at.render()
        assert [p.relpath for p in result.parts if p.status == "kept"] == [STYLE_4]
        assert "A hand edit." in (tree / STYLE_4).read_text(encoding="utf-8")
        verdict = at.verdict()
        assert not verdict.ok and STYLE_4 in verdict.message
        assert any(STYLE_4 in fix and "delete" in fix for fix in verdict.fixes)

    def test_a_file_render_did_not_write_is_never_touched(self, at, tree):
        write(tree, "docs/rules/ours.rst", "Our own\n=======\n")
        write(tree, "docs/rules/plan.rst", guidelines.managed_text("Plan\n====\n", "sphinx"))
        at.render()
        assert at.verdict().ok
        at.render(limit=None)
        assert {"docs/rules/ours.rst", "docs/rules/plan.rst"} <= written(tree)
        assert at.verdict(limit=None).ok

    def test_a_checklist_kept_in_the_rules_folder_is_not_a_leftover(self, at, tree):
        body = {"guidelines": {"ruleset": RULESET_REL, "checklist": "docs/rules/all.rst"}}
        at.render(**body)
        assert (tree / "docs/rules/all.rst").is_file()
        assert at.verdict(**body).ok
        at.render(limit=None, **body)
        assert (tree / "docs/rules/all.rst").is_file()


class TestTheGate:
    @pytest.mark.parametrize("rel", [
        "docs/rules.rst", "docs/rules/layers.rst", "docs/rules/style-3.rst",
        "docs/checklist/style.rst", "docs/patterns/domain.rst",
    ])
    def test_a_hand_edit_in_any_page_is_caught_and_replaced(self, at, tree, rel):
        at.render()
        edit(tree, rel)
        verdict = at.verdict()
        assert not verdict.ok and f"{rel} was edited by hand" in verdict.message
        assert "1 generated guidelines output(s) not current" in verdict.message
        assert "move the edit into the ruleset" in verdict.fixes[0]
        at.render()
        assert at.verdict().ok
        assert "A hand edit." not in (tree / rel).read_text(encoding="utf-8")

    def test_a_missing_part_is_named(self, at, tree):
        at.render()
        (tree / "docs/rules/layers.rst").unlink()
        verdict = at.verdict()
        assert not verdict.ok and "docs/rules/layers.rst is missing" in verdict.message
        assert verdict.fixes == ("invariant guidelines render",)

    def test_many_pages_of_one_kind_are_counted_not_listed(self, at, tree):
        message = at.verdict().message
        assert "docs/rules.rst is missing" in message
        assert message.count(".rst") < 20
        assert re.search(r"and \d+ more", message)
        count = len(at.render(dry_run=True).parts) + 3
        assert message.startswith(f"{count} generated guidelines output(s) not current")

    def test_design_home_never_refuses_a_page_render_writes(self, at, tree):
        """Whatever the project refuses as a home for design, only the command
        writes these, so the hook has nothing to say of them."""
        at.render()
        refusing = {"docs": {
            "format": "sphinx", "pages": {"max_lines": LIMIT},
            "needs": {"refused_paths": ["docs/**"]},
        }}

        def judged(rel: str):
            ctx = at.context(**refusing)
            ctx = RuleContext(
                manifest=ctx.manifest, cwd=tree,
                payload={"tool_name": "Write",
                         "tool_input": {"file_path": str(tree / rel), "content": "x"}},
            )
            (result,) = evaluate(["docs.design_home"], ctx)
            return result.verdict

        for rel in written(tree):
            assert judged(rel).skipped, rel
        assert not judged("docs/rules/by-hand.rst").ok


class TestRefusals:
    """Every page is checked before the first is written."""

    def refused(self, at, tree, **body) -> str:
        before = written(tree)
        with pytest.raises(RenderRefused) as caught:
            at.render(**body)
        assert written(tree) == before
        return str(caught.value)

    def test_a_part_exempt_from_isolation(self, at, tree):
        said = self.refused(at, tree, session={"exempt_paths": ["docs/rules/layers.rst"]})
        assert "the rules page docs/rules/layers.rst is exempt from session isolation" in said

    def test_a_part_with_a_privacy_finding(self, at, tree):
        write(tree, RULESET_REL, ruleset_text(change=lambda t: t.replace(
            "Rule 12 of style", "Ask TICKET-4242 first"
        )))
        allow = [{"paths": ["docs/checklist*"], "reason": "r"}]
        said = self.refused(
            at, tree, privacy={"extra": ["TICKET-[0-9]+"], "allow": allow}
        )
        assert "docs/rules/style-3.rst:" in said and "TICKET-4242" not in said

    def test_a_part_that_stays_as_it_is_is_not_asked_about(self, at, tree, monkeypatch):
        """Each question costs git calls, and a landing asks for every page."""
        at.render()
        asked: list[str] = []

        def exempt(_ctx, _tree, path) -> bool:
            asked.append(path.relative_to(tree).as_posix())
            return False

        monkeypatch.setattr("invariant.core.rules._policy_exempt", exempt)
        edit(tree, "docs/rules/layers.rst")
        assert not at.verdict().ok
        assert asked == [
            "docs/checklist.rst", "docs/rules.rst", "docs/rules/layers.rst", "docs/patterns.rst",
        ]

    def test_somebody_elses_file_where_a_part_goes(self, at, tree):
        write(tree, "docs/patterns/domain.rst", "Our domain\n==========\n")
        said = self.refused(at, tree)
        assert "docs/patterns/domain.rst exists and has no invariant-managed marker" in said


class TestTheCommand:
    @pytest.fixture(autouse=True)
    def _inside(self, project, monkeypatch):
        monkeypatch.chdir(project)

    @pytest.fixture
    def configured(self, project) -> Path:
        write_manifest(project, manifest_body())
        write(project, RULESET_REL, ruleset_text(catalogue=True))
        write(project, CATALOGUE_REL, CATALOGUE.read_text(encoding="utf-8"))
        docs_project(project)
        return project

    def test_json_names_every_part(self, configured, capsys):
        assert run("--json", "guidelines", "render") == 0
        doc = payload(capsys)
        assert doc["path"] == "docs/checklist.rst"
        assert doc["rules"] == {"path": "docs/rules.rst", "status": "new", "written": True}
        assert {"path": "docs/rules/layers.rst", "of": "docs/rules.rst", "status": "new"} in (
            doc["parts"]
        )
        assert len(doc["parts"]) == len(written(configured)) - 3

    def test_the_text_counts_the_parts_and_names_what_needs_a_look(self, configured, capsys):
        run("guidelines", "render")
        text = out(capsys)
        assert "wrote 5 pages in docs/rules/: 5 new" in text
        assert "docs/rules/layers.rst" not in text
        edit(configured, "docs/rules/layers.rst")
        edit(configured, STYLE_4)
        edit(configured, "docs/checklist/style.rst")
        shorter(configured)
        run("guidelines", "render", "--dry-run")
        text = out(capsys)
        assert "would write docs/rules/layers.rst: its hand edits were replaced" in text
        assert f"would keep {STYLE_4}" in text
        run("guidelines", "render")
        text = out(capsys)
        assert f"kept {STYLE_4}: no rule or pattern is on it any more" in text
        assert re.search(r"removed docs/checklist/style-\d.rst", text)

    def test_doctor_names_a_part_that_drifted(self, configured, capsys):
        run("guidelines", "render")
        edit(configured, "docs/rules/layers.rst")
        capsys.readouterr()
        run("doctor")
        row = next(line for line in out(capsys).splitlines() if "guidelines generated" in line)
        assert "docs/rules/layers.rst was edited by hand" in row


# -- this project --------------------------------------------------------------------------


def test_this_projects_own_rules_on_short_pages(monkeypatch):
    """The ruleset that made the limit necessary: no page over it, and the same
    rule needs, each with the same text, as on one page."""
    from invariant.core.manifest import Manifest

    root = Path(__file__).resolve().parents[1]
    context = RuleContext(manifest=Manifest.locate(root), cwd=root)
    monkeypatch.setattr(pages, "limit_of", lambda manifest: None)
    whole = {kind.pages[0].relpath: kind.pages[0].text for kind in plan_render(context).kinds}
    monkeypatch.setattr(pages, "limit_of", lambda manifest: 500)
    split = plan_render(context)
    assert max(pages.length(page.text) for kind in split.kinds for page in kind.pages) <= 500
    texts = {kind.pages[0].relpath: [p.text for p in kind.pages] for kind in split.kinds}
    assert {
        need: text for part in texts["docs/rules.rst"] for need, text in needs(part).items()
    } == needs(whole["docs/rules.rst"])
    labels = [label for part in texts["docs/patterns.rst"] for label in pages.labels(part)]
    assert labels == list(pages.labels(whole["docs/patterns.rst"]))

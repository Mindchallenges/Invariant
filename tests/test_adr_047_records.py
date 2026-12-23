"""ADR-047 D7: a decision record over the page limit becomes its page and a
folder beside it.

What always stays on the record's page is its need, the list of its decisions
and the table of its increments; the decisions leave, packed in order, then the
notes, the context and the rest, and the rulings last, until the page fits. A
record is still one record: its number, ids, labels and increments are found
where they were.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from test_adr_018_decisions import green_with, toy, with_index  # noqa: F401 - fixture
from test_adr_018_docs_build import build, commit, ctx, worktree

from invariant.core import moveproof, pagemoves, pages, recordcut
from invariant.core.docformat import RstReader, rst_increments
from invariant.core.errors import UsageError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import evaluate
from invariant.domains import docpages, docs

NAME = "decisions/ADR-012-the-record"
FOLDER = "decisions/ADR-012"
DECISION = frozenset({"dec"})


def dec(short: str, lines: int = 3, title: str = "A choice", record: str = "DEC_ADR_012") -> str:
    """A decision need ``lines`` lines of text long (its head is five more)."""
    body = "".join(f"   {short} says {n}.\n" for n in range(lines))
    return (f".. dec:: {title} {short}\n   :id: {record}_{short}\n   :status: accepted\n"
            f"   :part_of: {record}\n\n{body}")


def titled(title: str, mark: str = "-") -> str:
    return f"{title}\n{mark * len(title)}\n"


def prose(word: str, lines: int) -> str:
    return "".join(f"{word} line {n}.\n" for n in range(lines))


HEAD = (
    ".. _adr-012:\n\n" + titled("ADR-012 — The record", "=") + "\n"
    ".. dec:: The record\n   :id: DEC_ADR_012\n   :status: accepted\n   :implements: COMP_CORE\n\n"
    "   Accepted.\n"
)
TABLE = """\
+-----+------------------------+
| Inc | Builds                 |
+=====+========================+
| 1   | The first. **Built.**  |
+-----+------------------------+
| 2   | The second.            |
+-----+------------------------+
"""
#: A record with a part of every kind, and the places a cut gets wrong: a
#: ruling inside the context, a group of decisions under a small heading, text
#: before, between and after decisions, a decision and a note under the
#: increments' table.
RECORD = "\n".join([
    HEAD,
    titled("Context"), prose("Context", 6),
    titled("Rulings (the user)", "~"),
    ".. _adr-012-ruling-1:\n", "**Ruling 1 — first.** Words.\n",
    ".. _adr-012-ruling-2:\n", "**Ruling 2 — second.** See :ref:`one <adr-012-ruling-1>`.\n",
    ".. _adr-012-decisions:\n", titled("Decisions"),
    "The choices, each its own need.\n",
    dec("D1"), dec("D2"), "A word after D2.\n", dec("D3"),
    ".. invariant: allow-privacy\n", "Visual reference: a drawing.\n",
    titled("Decisions made later"), "They came later.\n", dec("D4"), dec("D5"),
    titled("Increments"), "The order is the table's.\n", TABLE,
    "A note under the table.\n", dec("I1"), "Why I1 was so.\n",
    titled("As built: the second (2026)", "~"), prose("Built", 8),
    titled("Consequences"), prose("Then", 4),
])


#: Limits at which the record's page, 141 lines uncut, keeps everything but
#: its decisions, then loses its notes, its context and the rest, its rulings.
ROOM, LESS, LITTLE, LEAST = 95, 80, 62, 52


def plan_of(text: str = RECORD, limit: int = LITTLE, **more):
    return recordcut.split_record(
        NAME, text, record="DEC_ADR_012", directives=DECISION, limit=limit, **more)


def made_of(text: str = RECORD, limit: int = LITTLE, **more) -> dict[str, str]:
    """The pages of a record that was cut and proved, by name in its folder;
    the record's own page is ``""``."""
    plan = plan_of(text, limit, **more)
    cut = pagemoves.cut(plan, (), {NAME: text}, DECISION)
    assert cut.problems == ()
    composed, problems = pagemoves.compose(cut, plan)
    assert problems == ()
    assert moveproof.proof(plan, (), {NAME: text}, composed, directives=DECISION,
                           limit=limit, alone=DECISION) == ()
    return {page.name.removeprefix(NAME).removeprefix(f"{FOLDER}/"): page.text
            for page in composed}


def heads(text: str) -> list[tuple[str, int]]:
    return [(section.title, section.depth) for section in pages.sections(text)]


class TestWhatStaysAndWhatLeaves:
    def test_with_room_only_the_decisions_leave(self):
        made = made_of(limit=ROOM)
        assert heads(made[""]) == [
            ("ADR-012 — The record", 0), ("Context", 1), ("Rulings (the user)", 2),
            ("Decisions", 1), ("Increments", 1), ("As built: the second (2026)", 2),
            ("Consequences", 1),
        ]
        assert [name for name in made if name] == ["D1", "I1"]

    def test_the_list_of_the_decisions_stands_under_their_heading(self):
        own = made_of(limit=ROOM)[""]
        start = own.index(".. _adr-012-decisions:")
        assert own[start:own.index("Increments\n")] == (
            ".. _adr-012-decisions:\n\nDecisions\n---------\n\n"
            "The choices, each its own need.\n\n"
            "- :need:`D1 <DEC_ADR_012_D1>`: A choice D1\n"
            "- :need:`D2 <DEC_ADR_012_D2>`: A choice D2\n"
            "- :need:`D3 <DEC_ADR_012_D3>`: A choice D3\n"
            "- :need:`D4 <DEC_ADR_012_D4>`: A choice D4\n"
            "- :need:`D5 <DEC_ADR_012_D5>`: A choice D5\n"
            "- :need:`I1 <DEC_ADR_012_I1>`: A choice I1\n\n"
            ".. toctree::\n   :maxdepth: 1\n\n   ADR-012/D1\n   ADR-012/I1\n\n"
            ".. invariant: allow-privacy\n\nVisual reference: a drawing.\n\n"
        )

    def test_a_small_heading_goes_with_the_first_of_its_group(self):
        decisions = made_of(limit=ROOM)["D1"]
        assert heads(decisions) == [("ADR-012: D1 to D5", 0), ("Decisions made later", 1)]
        assert "They came later.\n\n.. dec:: A choice D4" in decisions

    def test_text_between_two_decisions_goes_with_the_one_before_it(self):
        decisions = made_of(limit=ROOM)["D1"]
        assert "D2 says 2.\n\nA word after D2.\n\n.. dec:: A choice D3" in decisions

    def test_a_decision_whose_heading_stayed_never_stands_under_another(self):
        """I1 is under Increments, whose heading stays with its table: after
        "Decisions made later" on one page it would read as one of those."""
        made = made_of(limit=ROOM)
        assert "DEC_ADR_012_I1" in made["I1"] and heads(made["I1"]) == [("ADR-012: I1", 0)]

    def test_they_leave_in_order_until_the_page_fits(self):
        def left(limit):
            made = made_of(limit=limit)
            return {title for title, _depth in heads(made[""])[1:]}

        everything = {"Context", "Rulings (the user)", "Decisions", "Increments",
                      "As built: the second (2026)", "Consequences"}
        assert left(ROOM) == everything
        assert left(LESS) == everything - {"As built: the second (2026)"}
        assert left(LITTLE) == {"Rulings (the user)", "Decisions", "Increments"}
        assert left(LEAST) == {"Decisions", "Increments"}

    def test_the_notes_under_the_increments_leave_and_the_table_stays(self):
        made = made_of(limit=LESS)
        assert "A note under the table." in made["increments"]
        assert heads(made["increments"])[0] == (
            "ADR-012: Increments (continued) and As built: the second (2026)", 0)
        assert "The order is the table's.\n\n" + TABLE in made[""]

    def test_a_ruling_leaves_with_its_label(self):
        made = made_of(limit=LEAST)
        assert pages.labels(made["rulings-the-user"]) == ("adr-012-ruling-1", "adr-012-ruling-2")

    def test_the_title_and_the_need_stay_as_they_are(self):
        for limit in (ROOM, LEAST):
            assert made_of(limit=limit)[""].startswith(HEAD)


class TestThePages:
    def record(self, *parts: str) -> str:
        return "\n".join([HEAD, titled("Decisions"), *parts])

    def test_as_many_as_fit_and_one_that_is_too_long_alone(self):
        text = self.record(*(dec(f"D{n}", lines) for n, lines in
                             enumerate((10, 10, 40, 5, 5, 10), start=1)))
        made = made_of(text, limit=40)
        assert [name for name in made if name] == ["D1", "D3", "D4"]
        assert pages.length(made["D1"]) == 2 + 2 * 16 and pages.length(made["D3"]) == 48
        assert pages.holds_one(made["D3"], DECISION)
        assert "D6 says 9." in made["D4"]

    @pytest.mark.parametrize("shorts, said", [
        (("D4",), "D4"), (("D4", "D5"), "D4 and D5"), (("D5", "D6", "D7", "D8"), "D5 to D8"),
        (("D9", "B161", "I3"), "D9 to I3"),
    ])
    def test_a_title_says_the_record_and_what_is_on_the_page(self, shorts, said):
        made = made_of(self.record(*(dec(short) for short in shorts)), limit=45)
        name = shorts[0]
        assert heads(made[name])[0] == (f"ADR-012: {said}", 0)

    def test_a_long_section_is_cut_where_a_label_begins(self):
        rulings = [titled("Rulings"), "What the user said.\n"]
        for n in range(1, 7):
            rulings += [f".. _adr-012-ruling-{n}:\n", prose(f"Ruling {n}", 8), prose("More", 2)]
        text = "\n".join([HEAD, *rulings, titled("Decisions"), dec("D1", 20)])
        made = made_of(text, limit=45)
        assert [name for name in made if name] == ["rulings", "ruling-3", "ruling-6", "D1"]
        assert heads(made["rulings"])[0][0] == "ADR-012: Rulings (up to ruling 2)"
        assert heads(made["ruling-3"])[0][0] == "ADR-012: Rulings (from ruling 3)"
        assert "Rulings\n-------\n\nWhat the user said.\n" in made["rulings"]

    def test_a_long_section_without_labels_is_cut_at_its_blocks(self):
        blocks = [prose(f"Block {n}", 9) for n in range(6)]
        text = "\n".join([HEAD, titled("Context"), *blocks, titled("Decisions"), dec("D1", 20)])
        made = made_of(text, limit=45)
        assert [name for name in made if name] == ["context", "context-2", "D1"]
        assert heads(made["context"])[0][0] == "ADR-012: Context (first part)"
        assert heads(made["context-2"])[0][0] == "ADR-012: Context (continued)"

    def test_a_long_decision_under_a_heading_of_its_own_takes_it_as_the_title(self):
        text = self.record(dec("D1"), titled("As built: the first"), dec("I1", 60), "After it.\n")
        made = made_of(text, limit=45)
        assert heads(made["I1"]) == [("ADR-012: As built: the first", 0)]
        assert pages.holds_one(made["I1"], DECISION)
        assert "After it." in made["as-built-the-first"]

    def test_a_long_decision_after_words_of_its_section(self):
        text = self.record(titled("As built: the first"), "Some words.\n", dec("I1", 60))
        made = made_of(text, limit=45)
        assert "Some words." in made["as-built-the-first"]
        assert heads(made["I1"]) == [("ADR-012: I1", 0)]

    def test_what_is_nested_stays_nested_on_one_page(self):
        text = "\n".join([
            HEAD, titled("Context"), prose("Why", 12), titled("Run first", "~"), prose("Ran", 12),
            titled("Decisions"), dec("D1", 20)])
        made = made_of(text, limit=40)
        assert heads(made["context"]) == [("ADR-012: Context", 0), ("Run first", 1)]

    def test_a_record_that_has_no_heading_for_its_decisions(self):
        text = "\n".join([HEAD, titled("Context"), prose("Why", 3), titled("Choices"),
                          dec("D1", 20), dec("D2", 20), titled("After"), prose("Then", 3)])
        made = made_of(text, limit=45)
        assert [title for title, _depth in heads(made[""])] == [
            "ADR-012 — The record", "Context", "Decisions", "After"]
        assert heads(made["D1"]) == [("ADR-012: D1 and D2", 0), ("Choices", 1)] or (
            heads(made["D1"])[1] == ("Choices", 1))

    def test_a_record_that_has_no_decisions_but_itself(self):
        text = "\n".join([HEAD, titled("Context"), prose("Why", 30), titled("After"),
                          prose("Then", 30)])
        made = made_of(text, limit=45)
        assert heads(made[""])[-1] == ("The rest of this record", 1)
        assert "ADR-012/context" in made[""]

    def test_a_title_with_signs_in_it_is_text_on_the_record_page(self):
        text = self.record(dec("D1", 40, title="Every *.rst of ``core/x_`` and a_ or |b|"))
        own = made_of(text, limit=45)[""]
        assert (r": Every \*.rst of ``core/x_`` and a\_ or \|b\| D1") in own

    def test_names_that_are_taken_are_not_written_over(self):
        text = "\n".join([HEAD, titled("Context"), prose("Why", 40), titled("Decisions"),
                          dec("D1", 20)])
        assert "context-2" in made_of(text, limit=45, taken=["Context", "D7"])

    def test_the_table_stays_whatever_stands_before_it(self):
        text = "\n".join([HEAD, titled("Increments"), dec("I1", 20), "The order is the table's.\n",
                          TABLE, dec("I2", 20), "Why I2 was so.\n"])
        made = made_of(text, limit=50)
        assert "Increments\n----------\n\nThe order is the table's.\n\n" + TABLE in made[""]
        assert rst_increments(made[""]) and "Why I2 was so." in made[""]
        after = made_of(text.replace("Why I2 was so.\n", prose("Why", 30)), limit=50)
        assert "Why line 29." in after["increments"]

    def test_a_table_written_as_a_list(self):
        table = (".. list-table::\n   :header-rows: 1\n\n   * - Inc\n     - Builds\n"
                 "   * - 1\n     - The first.\n")
        text = "\n".join([HEAD, titled("Increments"), "+---+\n| x |\n+---+\n", table,
                          prose("After", 40)])
        made = made_of(text, limit=50)
        assert [row.id for row in rst_increments(made[""])] == ["1"]
        assert "After line 0." in made["increments"]

    def test_a_decision_among_the_rulings_leaves_with_them_and_is_listed(self):
        text = "\n".join([HEAD, titled("Rulings"), "Words.\n", dec("D1", 40), titled("Decisions"),
                          dec("D2", 10)])
        made = made_of(text, limit=48)
        assert ":need:`D1 <DEC_ADR_012_D1>`" in made[""] and "D1 says 1." in made["D1"]

    def test_a_heading_that_gives_no_name_or_the_folders_index(self):
        text = "\n".join([HEAD, titled("設計", "--"), prose("x", 40), titled("Index"), prose("y", 40),
                          titled("Decisions"), dec("D1", 5)])
        assert {"part", "index-2"} <= set(made_of(text, limit=45))

    def test_a_page_that_begins_with_a_blank_line(self):
        made = made_of("\n\n" + RECORD)
        assert made[""].startswith(HEAD)

    def test_a_page_that_is_no_record(self):
        with pytest.raises(LookupError, match="does not hold DEC_ADR_013 under its title"):
            recordcut.split_record(NAME, RECORD, record="DEC_ADR_013", directives=DECISION, limit=LITTLE)

    def test_it_can_be_cut_again_when_it_has_grown(self):
        """What is added on the record's page later leaves by the same way; the
        list and the pages from the first cut stay."""
        first = made_of(limit=LESS)
        grown = first[""].replace(
            ".. invariant: allow-privacy", "\n".join([dec("D6", 30), ".. invariant: allow-privacy"]))
        assert pages.length(grown) > LESS
        again = made_of(grown, limit=LESS, taken=[name for name in first if name])
        assert "D6" in again and not set(again) & (set(first) - {""})
        listed = [link.target for link in RstReader().links(again[""])
                  if link.target.startswith("ADR-012/")]
        assert listed[-1] == "ADR-012/D6" and "ADR-012/D1" in listed
        assert again[""].count(":need:`D1 <DEC_ADR_012_D1>`") == 1


# -- the files -------------------------------------------------------------------


LISTED = "Decisions\n=========\n\n.. toctree::\n   :maxdepth: 1\n\n   ADR-012-the-record\n   ADR-013-short\n"
SHORT = RECORD.replace("012", "013").split("Context\n")[0]


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "toy"
    body = {
        "version": 1, "project": {"name": "toy", "ecosystems": ["python"]},
        "docs": {"format": "sphinx", "needs": {"state": "migrating"}, "pages": {"max_lines": LITTLE}},
        "items": {"backend": "sphinx_needs", "path": "docs/backlog.rst"},
    }
    for rel, text in {
        MANIFEST_RELPATH: yaml.safe_dump(body),
        "docs/conf.py": "extensions = ['sphinx_needs']\n",
        "docs/index.rst": "Toy\n===\n",
        "docs/architecture/overview.rst": "Overview\n========\n",
        "docs/decisions/index.rst": LISTED,
        f"docs/{NAME}.rst": RECORD,
        "docs/decisions/ADR-013-short.rst": SHORT,
    }.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


def files_of(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*")) if path.is_file()}


def split(root: Path, *names: str, **more):
    return docpages.split_records(Manifest.locate(root), names, **more)


class TestTheCommand:
    def test_it_writes_the_record_and_its_folder_and_no_index(self, project):
        changes = split(project, "ADR-012")
        assert {file.rel: file.kind for file in changes.written} == {
            f"docs/{NAME}.rst": "record",
            **{f"docs/{FOLDER}/{name}.rst": "page" for name in made_of(limit=LITTLE) if name},
        }
        assert changes.owed == ("invariant docs build",)
        assert (project / "docs/decisions/index.rst").read_text(encoding="utf-8") == LISTED

    @pytest.mark.parametrize("name", ["ADR-012", "adr-12", "12"])
    def test_a_record_is_named_by_its_number(self, project, name):
        assert split(project, name, dry_run=True).written[0].rel == f"docs/{NAME}.rst"

    def test_all_are_those_over_the_limit(self, project):
        changes = split(project, everything=True, dry_run=True)
        assert [file.rel for file in changes.of("record")] == [f"docs/{NAME}.rst"]

    def test_all_with_none_too_long(self, project):
        split(project, everything=True)
        again = split(project, everything=True)
        assert again.written == () and again.owed == ()
        assert again.notes == ("no decision record is over the limit",)

    @pytest.mark.parametrize("names, more, said", [
        (("ADR-013",), {}, "nothing to cut"),
        (("ADR-099",), {}, "no such record page in docs/decisions"),
        (("the-record",), {}, "no such record page"),
        ((), {}, "name the records to cut"),
        (("ADR-012",), {"everything": True}, "name the records to cut"),
    ])
    def test_what_is_refused(self, project, names, more, said):
        before = files_of(project)
        with pytest.raises(UsageError, match=said):
            split(project, *names, **more)
        assert files_of(project) == before

    def test_a_project_without_a_limit(self, project):
        path = project / MANIFEST_RELPATH
        body = yaml.safe_load(path.read_text())
        body["docs"]["pages"]["max_lines"] = None
        path.write_text(yaml.safe_dump(body))
        with pytest.raises(UsageError, match="docs.pages.max_lines is null"):
            split(project, "ADR-012")

    def test_one_that_cannot_be_cut_stops_them_all(self, project):
        long = project / "docs/decisions/ADR-014-no-need.rst"
        long.write_text("No need\n=======\n\n" + prose("Text", 80), encoding="utf-8")
        before = files_of(project)
        with pytest.raises(UsageError, match="ADR-014-no-need holds no need of the record itself"):
            split(project, everything=True)
        assert files_of(project) == before

    def test_a_composer_that_is_wrong_writes_nothing(self, project, monkeypatch):
        real = pagemoves._Writer._linked
        monkeypatch.setattr(pagemoves._Writer, "_linked", lambda self, old, index: (
            real(self, old, index).replace("D3 says 1.", "D3 says one.")))
        before = files_of(project)
        with pytest.raises(UsageError, match="need DEC_ADR_012_D3 was changed"):
            split(project, "ADR-012")
        assert files_of(project) == before


class TestARecordIsStillOneRecord:
    def test_the_next_number_and_the_spent_ones_are_as_before(self, project):
        home = project / "docs/decisions"
        before = docs._spent_records(home, ["DEC_"])
        split(project, "ADR-012")
        assert docs._spent_records(home, ["DEC_"]) == before == {12, 13}
        assert docs._next_record(home, ["DEC_"]) == 14

    def test_its_increments_are_read_from_its_page_and_from_no_other(self, project):
        def increments(text):
            return [(row.id, row.built) for row in rst_increments(text)]

        page = project / f"docs/{NAME}.rst"
        assert increments(page.read_text(encoding="utf-8")) == [("1", True), ("2", False)]
        split(project, "ADR-012")
        assert increments(page.read_text(encoding="utf-8")) == [("1", True), ("2", False)]
        assert all(increments(path.read_text(encoding="utf-8")) == []
                   for path in (project / f"docs/{FOLDER}").glob("*.rst"))

    def test_every_id_and_label_is_there_once(self, project):
        def of(root):
            text = "".join(path.read_text(encoding="utf-8")
                           for path in sorted((root / "docs/decisions").rglob("*.rst")))
            return sorted(re.findall(r"^   :id: (\S+)", text, re.MULTILINE)), sorted(
                pages.labels(text))

        before = of(project)
        split(project, "ADR-012")
        assert of(project) == before


def test_the_gate_on_increments_reads_a_cut_record_as_before(toy, monkeypatch):  # noqa: F811
    """``docs.increments_carried`` (ADR-031 D20): the second increment is on
    neither the queue nor the backlog, and the gate still says so."""
    wt, fake = worktree(toy)
    with_index(wt, LISTED)
    path = wt / f"docs/{NAME}.rst"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(RECORD, encoding="utf-8")
    commit(wt, "ADR-012")
    green_with(fake, "DEC_ADR_012")
    build(wt)

    def gate():
        context = ctx(toy, wt)
        context.session["decisions"] = [{"n": 1, "id": "DEC_ADR_012_D1", "draft": None}]
        (result,) = evaluate(["docs.increments_carried"], context)
        return result.verdict

    before = gate()
    assert not before.ok and before.detail == "DEC_ADR_012#2"
    monkeypatch.setattr(pages, "limit_of", lambda manifest: LITTLE)
    split(wt, "ADR-012")
    after = gate()
    assert (after.ok, after.message, after.detail) == (before.ok, before.message, before.detail)

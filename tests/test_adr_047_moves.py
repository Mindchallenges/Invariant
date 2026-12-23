"""ADR-047 D6: what exists is moved by a command that proves nothing was lost.

A plan names pieces of old pages and the new pages they go to. These tests
hold the cut (every line goes to one page, the narrower piece first), the
composed pages (headings, links, everything else byte for byte), the proof (a
line, need, label or link that a wrong composer drops, doubles or changes is
named), and the files: pages, indexes, signposts and the rules that watched an
old page, all written or none.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest
import yaml

from invariant.core import moveproof, pagemoves, pages
from invariant.core.docformat import RstReader
from invariant.core.errors import UsageError
from invariant.core.guidelines import RulesetError, managed_text
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.pagemoves import Composed, Each, Page, Piece, Words
from invariant.domains import docpages

DIRECTIVES = frozenset({"comp", "dec", "sys"})

#: An old page with what makes a cut go wrong: labels and a comment over what
#: they belong to, a need inside a list, a heading with an overline, lines that
#: only look like headings, links written relative to the page.
OLD = """\
.. _overview:

.. a word for whoever edits this page

================
The old overview
================

What it is. See :doc:`other` and :doc:`the rules </rules>`.

Layers
------

The first paragraph of layers,
wrapped over two lines.

.. invariant: allow-privacy

**Built (ADR-001):** a note with a link that is wrapped, :doc:`the other
page <other>`.

.. mermaid::

   graph TD
       A --> B
   Not a heading
   -------------

**Built (ADR-002):** the last note.

- An item that holds a need:

  .. comp:: ``core/nested``
     :id: COMP_NESTED

     It stands inside a list.

- Another item.

.. _elements:

Elements
~~~~~~~~

.. comp:: ``core/one``
   :id: COMP_CORE_ONE
   :uses: COMP_CORE_TWO

   Owns one thing. See :doc:`other`.

.. _two:

.. comp:: ``core/two``
   :id: COMP_CORE_TWO

   Owns another::

      .. comp:: not one
         :id: COMP_NOT_ONE

Flows
-----

How it goes.

Deep
~~~~

Deeper.

Deeper still
^^^^^^^^^^^^

The deepest.

Elements
--------

A second heading of that name.
"""


def cut_of(plan, drop=(), text=OLD):
    return pagemoves.cut(plan, drop, {"old": text}, DIRECTIVES)


def section(title, **more):
    return Piece("old", section=title, **more)


def composed(plan, drop=(), text=OLD):
    """The new pages of a plan that has nothing wrong with it, by name."""
    cut = cut_of(plan, drop, text)
    assert cut.problems == ()
    made, problems = pagemoves.compose(cut, plan)
    assert problems == ()
    return {page.name: page for page in made}


def proved(plan, made, drop=(), text=OLD, **more):
    return moveproof.proof(plan, drop, {"old": text}, tuple(made), directives=DIRECTIVES, **more)


#: Every line of the old page placed, each kind of piece used.
PLAN = (
    Page("a/system/index", (section("The old overview"), section("Flows", whole=True))),
    Page("a/system/layers", (
        section("Layers", text="The first paragraph", until="**Built (ADR-001)"),
        section("Layers", text="**Built (ADR-002)"),
    )),
    Page("a/functions/first", (
        section("Layers", text="**Built (ADR-001)", until="**Built (ADR-002)"),
    ), title="The first step"),
    Page("a/components/one", (section("Elements"),), title="One"),
    Page("a/components/two", (Piece("old", need="COMP_CORE_TWO"), section("Elements", nth=2))),
)
DROP = (section("Layers"),)


RAW = {
    "version": 1,
    "pages": [
        {"page": "system/index", "title": "What it is", "pieces": [
            {"from": "overview", "section": "Layers", "nth": 2, "whole": True},
            {"from": "overview", "section": "Layers", "text": "One", "until": "Two"},
            {"from": "overview", "need": "COMP_A"},
        ]},
        {"page": "components/{name}", "needs": {"from": "overview", "ids": "COMP_*"}},
    ],
    "drop": [{"from": "overview", "section": "Elements"}],
    "indexes": {"functions/queue": {"title": "The queue", "says": "What runs next."}},
    "watch": {"overview": ["system/**"]},
}


class TestThePlanAsWritten:
    def test_it_is_read_from_the_docs_root(self):
        assert pagemoves.plan_problems(RAW) == []
        plan = pagemoves.parse_plan(RAW, "architecture")
        first, each = plan.pages
        assert first.name == "architecture/system/index" and first.title == "What it is"
        assert first.items == (
            Piece("architecture/overview", section="Layers", nth=2, whole=True),
            Piece("architecture/overview", section="Layers", text="One", until="Two"),
            Piece("architecture/overview", need="COMP_A"),
        )
        assert each == Each("architecture/components/{name}", "architecture/overview", ("COMP_*",))
        assert plan.sources() == ("architecture/overview",)
        assert plan.indexes["architecture/functions/queue"].says == "What runs next."
        assert plan.watch == {"architecture/overview": ("system/**",)}

    @pytest.mark.parametrize("change, said", [
        ({"version": 2}, "version must be 1"),
        ({"pages": []}, "pages must be a list"),
        ({"page": []}, "'page' is not one of"),
        ({"pages": ["x"]}, "must be a mapping"),
        ({"pages": [{"page": "a.rst", "pieces": [{"from": "x", "need": "A"}]}]}, "without its suffix"),
        ({"pages": [{"page": "../a", "pieces": [{"from": "x", "need": "A"}]}]}, "is no page"),
        ({"pages": [{"page": "/a", "pieces": [{"from": "x", "need": "A"}]}]}, "is no page"),
        ({"pages": [{"page": "a/{name}", "pieces": [{"from": "x", "need": "A"}]}]}, "{name} stands"),
        ({"pages": [{"page": "a", "needs": {"from": "x", "ids": "A"}}]}, "{name} stands"),
        ({"pages": [{"page": "a/{name}", "needs": {"from": "x"}}]}, "ids: <pattern of ids>"),
        ({"pages": [{"page": "a", "pieces": []}]}, "pieces must be a list"),
        ({"pages": [{"page": "a", "title": " ", "pieces": [{"from": "x", "need": "A"}]}]}, "title"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x"}]}]}, "a section or a need"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "need": "A", "section": "B"}]}]},
         "a section or a need"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "need": "A", "nth": 2}]}]},
         "by from and need alone"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "section": "B", "nth": 0}]}]}, "nth"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "section": "B", "until": "C"}]}]},
         "a run that text begins"),
        ({"pages": [{"page": "a", "pieces": [
            {"from": "x", "section": "B", "text": "C", "whole": True}]}]}, "never whole"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "section": "B", "whole": 1}]}]}, "whole"),
        ({"pages": [{"page": "a", "pieces": [{"from": "x", "sectoin": "B"}]}]}, "'sectoin'"),
        ({"drop": [{"from": "x", "need": "A"}]}, "from, section and nth alone"),
        ({"indexes": {"a": {"says": "x"}}}, "needs a title"),
        ({"watch": {"x": []}}, "list of globs"),
        ({"watch": {"x": ["../y"]}}, "list of globs"),
    ])
    def test_a_bad_one_is_refused_by_name(self, change, said):
        problems = pagemoves.plan_problems({**RAW, **change})
        assert any(said in problem for problem in problems), problems

    def test_what_is_no_plan_at_all(self):
        assert "a plan is a mapping" in pagemoves.plan_problems(["x"])[0]


class TestAPageForEachNeed:
    def expanded(self, *entries):
        return pagemoves.expand(pagemoves.Plan(tuple(entries)), {"old": OLD}, DIRECTIVES)

    def test_each_is_named_after_its_need_in_the_order_they_stand(self):
        made, problems = self.expanded(Each("a/core/{name}", "old", ("COMP_CORE_*",)))
        assert problems == ()
        assert [(page.name, page.items) for page in made] == [
            ("a/core/one", (Piece("old", need="COMP_CORE_ONE"),)),
            ("a/core/two", (Piece("old", need="COMP_CORE_TWO"),)),
        ]

    def test_a_need_named_by_its_id_is_left_out_of_the_pattern(self):
        made, problems = self.expanded(
            Page("a/special", (Piece("old", need="COMP_CORE_ONE"),)),
            Each("a/core/{name}", "old", ("COMP_*",)),
        )
        assert problems == ()
        assert [page.name for page in made] == ["a/special", "a/core/two"]

    def test_a_piece_may_name_several_by_a_pattern(self):
        made, _problems = self.expanded(Page("a/all", (Piece("old", need="COMP_CORE_*"),), "All"))
        assert [item.need for item in made[0].items] == ["COMP_CORE_ONE", "COMP_CORE_TWO"]

    def test_a_pattern_that_names_none_and_two_pages_of_one_name(self):
        _made, problems = self.expanded(
            Each("a/{name}", "old", ("REQ_*",)),
            Page("a/One", (section("Flows"),)), Page("a/one", (section("Layers"),)),
        )
        assert any("no need is left for REQ_*" in problem for problem in problems)
        assert any("named more than once" in problem for problem in problems)

    @pytest.mark.parametrize("title, name", [
        ("``core/rules``", "rules"),
        ("``cli/commands/configure``", "configure"),
        ("``cli/signed_verdicts`` (retired)", "signed-verdicts-retired"),
        ("core/rules", "rules"),
        ("``core/``", "core"),
        ("The ``tdd`` pipeline machine", "the-tdd-pipeline-machine"),
        ("Read/write split", "read-write-split"),
        # ``index`` is the page that lists the others, so the path stays on it.
        ("``oracle/index``", "oracle-index"),
        ("Über Größe", "uber-groe"),
    ])
    def test_the_name_a_title_gives(self, title, name):
        assert pagemoves.page_name(title) == name


class TestTheCut:
    def test_every_line_goes_to_one_page(self):
        cut = cut_of(PLAN, DROP)
        assert cut.problems == ()
        held = [owner is not None for owner in cut.owners["old"]]
        assert held == [bool(line.strip()) or held[n] for n, line in enumerate(OLD.splitlines())]

    def text_of(self, piece):
        """The lines one piece alone would get."""
        cut = cut_of((Page("x", (piece,), "X"),))
        lines = OLD.splitlines()
        return [[lines[n] for n in run] for run in cut.runs("old", (0, 0))]

    def test_a_section_is_its_own_text_and_whole_with_all_under_it(self):
        ((*_rest, last),) = self.text_of(section("Flows"))
        assert last == "How it goes."
        ((first, *_rest, last),) = self.text_of(section("Flows", whole=True))
        assert (first, last) == ("Flows", "The deepest.")

    def test_a_label_belongs_to_the_heading_or_the_need_under_it(self):
        assert self.text_of(section("Elements"))[0][0] == ".. _elements:"
        assert self.text_of(Piece("old", need="COMP_CORE_TWO"))[0][0] == ".. _two:"
        layers = self.text_of(section("Layers"))[0]
        assert ".. _elements:" not in layers and layers[-1] == "- Another item."

    def test_the_title_has_everything_above_it(self):
        assert self.text_of(section("The old overview"))[0][0] == ".. _overview:"

    def test_a_run_has_the_comment_over_its_first_block_and_ends_before_the_next(self):
        first = section("Layers", text="**Built (ADR-001)", until="**Built (ADR-002)")
        ((start, *_rest, last),) = self.text_of(first)
        assert (start, last) == (".. invariant: allow-privacy", "   -------------")
        before = section("Layers", text="The first paragraph", until="**Built (ADR-001)")
        assert self.text_of(before) == [
            ["The first paragraph of layers,", "wrapped over two lines."]
        ]

    def test_a_block_may_be_named_by_its_comment_or_over_a_line_end(self):
        named = section("Layers", text=".. invariant: allow", until="**Built (ADR-002)")
        assert self.text_of(named)[0][0] == ".. invariant: allow-privacy"
        wrapped = section("Layers", text="The first paragraph of layers, wrapped over", until="**Built")
        assert self.text_of(wrapped)[0][-1] == "wrapped over two lines."

    def test_the_second_heading_of_a_name(self):
        assert self.text_of(section("Elements", nth=2))[0][-1] == "A second heading of that name."

    def test_the_narrower_piece_has_the_line(self):
        plan = (
            Page("a/rest", (section("The old overview", whole=True),)),
            Page("a/one", (Piece("old", need="COMP_CORE_ONE"),)),
            Page("a/flows", (section("Flows", whole=True),)),
            Page("a/deep", (section("Deep"),)),
        )
        made = composed(plan)
        assert "COMP_CORE_ONE" not in made["a/rest"].text.replace(":uses:", "")
        assert "How it goes." not in made["a/rest"].text and "Deeper." not in made["a/flows"].text
        # What is under a heading that went elsewhere stays, one step up.
        assert [(s.title, s.depth) for s in pages.sections(made["a/flows"].text)] == [
            ("Flows", 0), ("Deeper still", 1),
        ]
        assert proved(plan, made.values()) == ()

    def test_a_table_with_blank_lines_is_one_block(self):
        text = "T\n=\n\n===  ===\nA    B\n===  ===\n1    2\n\n3    4\n===  ===\n\nAfter.\n"
        cut = pagemoves.cut(
            (Page("x", (Piece("old", section="T", text="After"),), "X"),
             Page("y", (Piece("old", section="T"),))), (), {"old": text}, DIRECTIVES,
        )
        assert cut.problems == ()
        # The second row begins no block, so nothing can be cut there.
        with_row = Piece("old", section="T", text="3    4")
        wrong = pagemoves.cut((Page("x", (with_row,), "X"),), (), {"old": text}, DIRECTIVES)
        assert "no block of its own text starts with" in wrong.problems[0]

    @pytest.mark.parametrize("piece, said", [
        (section("Nowhere"), 'no heading "Nowhere"'),
        (section("Elements", nth=3), '2 heading(s) "Elements"'),
        (section("Layers", text="Nothing"), 'starts with "Nothing"'),
        (section("Layers", text="**Built (ADR-002)", until="**Built (ADR-001)"), "after"),
        (Piece("old", need="COMP_NOWHERE"), "COMP_NOWHERE"),
        # A need inside a list goes with the list.
        (Piece("old", need="COMP_NESTED"), "inside a list"),
        # What a literal block shows is no need.
        (Piece("old", need="COMP_NOT_ONE"), "COMP_NOT_ONE"),
    ])
    def test_what_is_not_there_is_refused_by_name(self, piece, said):
        cut = cut_of((Page("x", (piece,), "X"),))
        assert len(cut.problems) == 1 and said in cut.problems[0]

    def test_lines_that_go_nowhere_are_named_the_first_ten_and_a_count(self):
        (problem,) = cut_of((Page("x", (section("Flows"),)),)).problems
        assert "line(s) go to no page:" in problem
        assert "    old:1: .. _overview:" in problem
        assert problem.count("\n    old:") == 10 and "    and " in problem

    def test_lines_that_go_to_two_pages_are_named(self):
        plan = (
            Page("x", (section("The old overview", whole=True),)),
            Page("y", (section("Layers", text="The first", until="**Built (ADR-002)"),), "Y"),
            Page("z", (section("Layers", text="**Built (ADR-001)"),), "Z"),
        )
        (problem,) = cut_of(plan).problems
        assert "line(s) are placed twice:" in problem and "**Built (ADR-001):**" in problem

    def test_the_same_piece_twice(self):
        plan = (Page("x", (section("The old overview", whole=True),)),
                Page("y", (section("Flows"),)), Page("z", (section("Flows"),)))
        assert any("placed twice" in problem for problem in cut_of(plan).problems)

    def test_a_heading_is_dropped_only_with_nothing_left_under_it(self):
        plan = (Page("x", (section("The old overview", whole=True),)),)
        (problem,) = cut_of(plan, (section("Flows"),)).problems
        assert "is dropped, but 1 line(s) still belong to it" in problem and "How it goes." in problem

    def test_a_label_is_not_dropped_with_its_heading(self):
        plan = (Page("x", (section("The old overview", whole=True),)),
                Page("y", (Piece("old", need="COMP_CORE_ONE"),)),
                Page("z", (Piece("old", need="COMP_CORE_TWO"),)))
        text = OLD.replace(".. _elements:\n", ".. _elements:\n.. _parts:\n")
        # In OLD nothing but the label is left under Elements once its needs are gone.
        (problem,) = cut_of(plan, (section("Elements"),), text).problems
        assert "2 line(s) still belong to it" in problem and ".. _elements:" in problem

    def test_a_piece_with_nothing_left(self):
        plan = (Page("x", (section("The old overview", whole=True),)),
                Page("y", (section("Layers", text="**Built (ADR-002)"),), "Y"),
                Page("z", (section("Layers", text="**Built (ADR-002)", until="- An item"),), "Z"),
                Page("w", (section("Layers", text="- An item"),), "W"))
        assert any("named more closely elsewhere" in problem for problem in cut_of(plan).problems)


class TestTheNewPages:
    def made(self):
        return composed(PLAN, DROP)

    def heads(self, name):
        return [(s.title, s.depth) for s in pages.sections(self.made()[name].text)]

    def test_the_first_heading_becomes_the_title_and_the_rest_go_under_it(self):
        assert self.heads("a/system/index") == [
            ("The old overview", 0), ("Flows", 1), ("Deep", 2), ("Deeper still", 3),
        ]
        lines = self.made()["a/system/index"].text.splitlines()
        under = [lines[lines.index(title) + 1] for title in
                 ("The old overview", "Flows", "Deep", "Deeper still")]
        assert under == ["=" * 16, "-" * 5, "~" * 4, "^" * 12]
        assert lines.count("=" * 16) == 1  # the overline is gone

    def test_what_stands_above_a_title_stays_above_it(self):
        assert self.made()["a/system/index"].text.startswith(
            ".. _overview:\n\n.. a word for whoever edits this page\n\nThe old overview\n===="
        )

    def test_a_title_may_replace_the_heading_and_a_need_or_a_run_brings_none(self):
        assert self.heads("a/components/one") == [("One", 0)]
        assert self.heads("a/functions/first") == [("The first step", 0)]
        # A run with no title is called as the section it is of, a need as itself.
        assert self.heads("a/system/layers") == [("Layers", 0)]
        assert self.heads("a/components/two") == [("``core/two``", 0), ("Elements", 1)]

    def test_everything_else_is_byte_for_byte(self):
        text = self.made()["a/functions/first"].text
        assert text == (
            "The first step\n==============\n\n.. invariant: allow-privacy\n\n"
            "**Built (ADR-001):** a note with a link that is wrapped, :doc:`the other\n"
            "page </other>`.\n\n.. mermaid::\n\n   graph TD\n       A --> B\n"
            "   Not a heading\n   -------------\n"
        )

    def test_a_link_is_written_from_the_root_and_every_other_stays(self):
        text = self.made()["a/system/index"].text
        assert ":doc:`/other`" in text and ":doc:`the rules </rules>`" in text

    def test_the_proof_finds_nothing(self):
        assert proved(PLAN, self.made().values(), DROP) == ()

    def test_a_wide_title_gets_a_wide_underline(self):
        text = "Überblick\n=========\n\nx\n\n設計\n----\n\ny\n"
        plan = (Page("x", (Piece("old", section="Überblick", whole=True),)),)
        assert "\n設計\n----\n" in composed(plan, text=text)["x"].text

    def test_a_page_that_needs_a_title_says_so(self):
        plan = (Page("x", (Words("words"), section("The old overview", whole=True))),)
        _made, problems = pagemoves.compose(cut_of(plan), plan)
        assert problems == ("x: say its title: its first piece has no heading to take",)

    def test_a_heading_below_the_fifth_level_needs_a_page(self):
        marks = "=-~^\"'"
        text = "".join(f"H{n}\n{mark * 4}\n\ntext {n}\n\n" for n, mark in enumerate(marks))
        plan = (Page("x", (Piece("old", section="H0", whole=True),)),)
        _made, (problem,) = pagemoves.compose(cut_of(plan, text=text), plan)
        assert '"H5"' in problem and "5 is the most" in problem

    def test_a_setting_of_the_page_stands_at_the_top_or_is_refused(self):
        text = ":tocdepth: 2\n\nT\n=\n\nx\n\nS\n-\n\ny\n"
        first = (Page("x", (Piece("old", section="T"), Piece("old", section="S"))),)
        assert composed(first, text=text)["x"].text.startswith(":tocdepth: 2\n\nT\n=\n")
        later = (Page("x", (Piece("old", section="S"), Piece("old", section="T"))),)
        _made, (problem,) = pagemoves.compose(cut_of(later, text=text), later)
        assert "old:1 (:tocdepth: 2) is a setting of its page" in problem


class TestLinks:
    """What a page writes relative to itself names the same thing from the new."""

    def moved(self, line, old="a/old", new="a/deep/er/new"):
        text = f"T\n=\n\n{line}\n"
        plan = (Page(new, (Piece(old, section="T"),)),)
        cut = pagemoves.cut(plan, (), {old: text}, DIRECTIVES)
        (made,), problems = pagemoves.compose(cut, plan)
        if problems:
            return problems[0]
        assert moveproof.proof(plan, (), {old: text}, (made,), directives=DIRECTIVES) == ()
        return made.text.split("=\n\n", 1)[1].rstrip("\n")

    @pytest.mark.parametrize("line, expected", [
        (":doc:`x`", ":doc:`/a/x`"),
        (":doc:`../x` and :doc:`t <sub/y>`", ":doc:`/x` and :doc:`t </a/sub/y>`"),
        (":std:doc:`x`", ":std:doc:`/a/x`"),
        (":doc:`/x`", ":doc:`/x`"),
        (":doc:`x\n<x>`", ":doc:`x\n</a/x>`"),
        (":download:`f <../f.txt>`", ":download:`f </f.txt>`"),
        (":ref:`x` and :need:`DEC_X`", ":ref:`x` and :need:`DEC_X`"),
        ("``:doc:`x``` shown", "``:doc:`x``` shown"),
        (".. image:: img/a.png\n   :alt: x", ".. image:: ../../img/a.png\n   :alt: x"),
        (".. |logo| image:: a.png", ".. |logo| image:: ../../a.png"),
        (".. figure:: /img/a.png", ".. figure:: /img/a.png"),
        (".. include:: ../../LICENSE", ".. include:: ../../../../LICENSE"),
        (".. include:: <isonum.txt>", ".. include:: <isonum.txt>"),
        (".. literalinclude:: ../c.py\n   :lines: 1-2", ".. literalinclude:: ../../../c.py\n   :lines: 1-2"),
        ("`text <../g/x.html#y>`_", "`text <../../../g/x.html#y>`_"),
        ("`text <https://example.invalid/x>`_", "`text <https://example.invalid/x>`_"),
        (".. _g: ../g/x.html", ".. _g: ../../../g/x.html"),
        (".. code-block:: rst\n\n   :doc:`x`", ".. code-block:: rst\n\n   :doc:`x`"),
        (".. toctree::\n   :maxdepth: 1\n\n   x\n   Title <../y>\n   /z\n   self\n   p*",
         ".. toctree::\n   :maxdepth: 1\n\n   /a/x\n   Title </y>\n   /z\n   self\n   /a/p*"),
        (".. toctree::\n\n   https://example.invalid", ".. toctree::\n\n   https://example.invalid"),
    ])
    def test_each_kind(self, line, expected):
        assert self.moved(line) == expected

    def test_a_link_in_a_heading(self):
        text = "T\n=\n\nx\n\nSee :doc:`x`\n------------\n\ny\n"
        plan = (Page("n", (Piece("a/old", section="T", whole=True),)),)
        cut = pagemoves.cut(plan, (), {"a/old": text}, DIRECTIVES)
        made, _problems = pagemoves.compose(cut, plan)
        assert "See :doc:`/a/x`\n---------------\n" in made[0].text
        assert moveproof.proof(plan, (), {"a/old": text}, made, directives=DIRECTIVES) == ()

    @pytest.mark.parametrize("line, said", [
        ("+----------+\n| :doc:`x` |\n+----------+", "inside a table"),
        ("==========  ===\n:doc:`x`    y\n==========  ===", "inside a table"),
        ("`here <#there>`_", "a place on its own page"),
    ])
    def test_what_cannot_be_moved_is_refused_with_the_way_out(self, line, said):
        assert said in self.moved(line)

    def test_the_reader_agrees_on_every_link_of_the_old_page(self):
        """The rewriter finds links in the text itself; the format's reader is
        the other pair of eyes."""
        found = {link.target for link in pagemoves.relative_links(OLD)}
        read = {link.target for link in RstReader().links(OLD) if not link.target.startswith("/")}
        assert found == read == {"other"}


def drop_line(text):
    return text.replace("How it goes.\n", "", 1)


def double_line(text):
    return text.replace("How it goes.\n", "How it goes.\nHow it goes.\n", 1)


class TestTheProof:
    """The proof cuts the old pages itself, so a composer that is wrong in any
    way is found, whatever it says it did."""

    def after(self, name, change):
        made = composed(PLAN, DROP)
        made[name] = change(made[name])
        return proved(PLAN, made.values(), DROP)

    @pytest.mark.parametrize("name, change, said", [
        ("a/system/index", drop_line, "How it goes."),
        ("a/system/index", double_line, "a/system/index:"),
        ("a/system/index", lambda t: t.replace("How it goes.", "How it went."), "How it went."),
        ("a/system/index", lambda t: t.replace("Deep\n~~~~", "Deep\n----"), "the heading"),
        ("a/system/index", lambda t: t.replace("Flows\n-----", "Flow\n----"), '"Flow"'),
        ("a/system/index", lambda t: t.replace("Deeper still\n^^^^^^^^^^^^", "Deeper still\n^^^^^^^^"),
         'the underline of "Deeper still" is too short'),
        ("a/system/index", lambda t: t.replace("Deeper.\n", "Deeper. \n"), "a/system/index:"),
        ("a/system/index", lambda t: t.replace("Deeper.\n\n", "Deeper.\n"), "a/system/index:"),
        ("a/system/index", lambda t: t.replace(".. _overview:\n\n", ""), "overview"),
        ("a/system/index", lambda t: t + "\nOne more line.\n", "One more line."),
        ("a/system/index", lambda t: t.replace(":doc:`/other`", ":doc:`/another`"), "a/system/index:"),
        ("a/system/index", lambda t: t.replace("</rules>", "</rule>"), "a/system/index:"),
        ("a/components/one", lambda t: t.replace(":uses: COMP_CORE_TWO", ":uses: COMP_X"),
         "need COMP_CORE_ONE was changed"),
        ("a/components/one", lambda t: t.replace("   Owns one thing", "   Owns two things"),
         "need COMP_CORE_ONE was changed"),
        ("a/components/two", lambda t: t.replace(".. _two:\n\n", ""), "label two was lost"),
        ("a/components/two", lambda t: t.replace(".. _two:", ".. _too:"), "label two was lost"),
        ("a/system/layers", lambda t: t.replace("COMP_NESTED", "COMP_NEST"),
         "need COMP_NESTED was lost"),
    ])
    def test_a_line_left_out_doubled_or_changed(self, name, change, said):
        differences = self.after(name, lambda page: replace(page, text=change(page.text)))
        assert any(said in difference for difference in differences), differences

    def test_two_headings_of_one_name_each_with_a_label(self):
        text = ("T\n=\n\n.. _one:\n\nPart\n----\n\nx\n\n.. _two:\n\nPart\n----\n\ny\n")
        plan = (Page("a", (Piece("old", section="Part"),), title="The first part"),
                Page("b", (section("T"), section("Part", nth=2))))
        assert proved(plan, composed(plan, text=text).values(), text=text) == ()

    @pytest.mark.parametrize("change", [
        # A label that slid over the next block, and one that is there twice.
        lambda t: t.replace(".. _overview:\n\n", "").replace("What it is.", ".. _overview:\n\nWhat it is."),
        lambda t: t.replace("How it goes.", ".. _overview:\n\nHow it goes."),
    ])
    def test_a_label_over_something_else(self, change):
        differences = self.after("a/system/index", lambda page: replace(page, text=change(page.text)))
        assert any(d.startswith("label overview") for d in differences), differences

    def test_two_lines_that_changed_places(self):
        differences = self.after("a/system/layers", lambda page: replace(
            page, text=page.text.replace(
                "The first paragraph of layers,\nwrapped over two lines.",
                "wrapped over two lines.\nThe first paragraph of layers,")))
        assert len(differences) == 1 and "expected" in differences[0]

    def test_a_need_on_two_pages(self):
        made = composed(PLAN, DROP)
        extra = ".. comp:: ``core/two``\n   :id: COMP_CORE_TWO\n"
        made["a/system/layers"] = replace(
            made["a/system/layers"], text=made["a/system/layers"].text + "\n" + extra)
        differences = proved(PLAN, made.values(), DROP)
        assert any("COMP_CORE_TWO is there and was not" in d for d in differences)

    @pytest.mark.parametrize("claim", [
        {"old": "another"}, {"new": "/another"}, {"line": 0}, {"start": 0},
    ])
    def test_what_the_composer_claims_of_a_link_is_not_believed(self, claim):
        def lie(page):
            first, *rest = page.relinked
            return replace(page, relinked=(replace(first, **claim), *rest))

        assert self.after("a/functions/first", lie)

    @pytest.mark.parametrize("line, said", [
        ("See :doc:`x`.", "x still names a page beside the old one"),
        # Wrapped, only the text as a whole shows it.
        ("See :doc:`the other\npage <x>`.", "x still names a page beside the old one"),
        ("`text <x.html>`_", "its links lead elsewhere"),
    ])
    def test_a_link_the_composer_did_not_move(self, line, said):
        text = f"T\n=\n\n{line}\n"
        plan = (Page("b/new", (Piece("a/old", section="T"),)),)
        forgotten = (Composed("b/new", text),)
        differences = moveproof.proof(plan, (), {"a/old": text}, forgotten, directives=DIRECTIVES)
        assert any(said in difference for difference in differences), differences

    def test_a_link_that_still_names_the_same_is_left_alone(self):
        text = "T\n=\n\nSee :doc:`x` and :doc:`y </y>`.\n"
        plan = (Page("a/new", (Piece("a/old", section="T"),)),)
        cut = pagemoves.cut(plan, (), {"a/old": text}, DIRECTIVES)
        (made,), _problems = pagemoves.compose(cut, plan)
        assert made.text == text and made.relinked == ()

    def test_a_page_over_the_limit_unless_it_holds_one_decision_alone(self):
        text = "T\n=\n\n.. dec:: Long\n   :id: DEC_LONG\n\n" + "   more\n" * 30 + "\nBeside it.\n"
        together = (Page("x", (Piece("old", section="T"),)),)
        made = composed(together, text=text)
        (difference,) = proved(together, made.values(), text=text, limit=20, alone={"dec"})
        assert "x has 38 lines, and 20 is the most (docs.pages.max_lines)" in difference
        apart = (Page("x", (Piece("old", section="T"),)), Page("y", (Piece("old", need="DEC_LONG"),)))
        made = composed(apart, text=text)
        assert proved(apart, made.values(), text=text, limit=20, alone={"dec"}) == ()
        assert proved(apart, made.values(), text=text, limit=20) != ()

    def test_a_page_the_plan_does_not_name_or_that_is_missing(self):
        made = tuple(composed(PLAN, DROP).values())
        assert proved(PLAN, made[1:], DROP)[-1] == (
            "the new pages are not the ones the plan names")
        assert proved(PLAN, (*made, made[0]), DROP)

    def test_a_faulty_cut_cannot_hide(self, monkeypatch):
        """The cut and the proof read an old page each in its own way: marks
        that are lost by the first are missed by the second."""
        monkeypatch.setattr(pagemoves, "_stands", lambda lines, start, end: (
            [pagemoves.Stand(a, a, b) for a, b in pagemoves._blocks(lines, start, end)], None))
        cut = cut_of(PLAN, DROP)
        made, _problems = pagemoves.compose(cut, PLAN)
        assert cut.problems or proved(PLAN, made, DROP)


# -- the files -------------------------------------------------------------------


INDEX = """\
Toy
===

.. toctree::
   :caption: Guide

   guide/index

.. toctree::
   :maxdepth: 1

   architecture/overview
   architecture/other
   decisions/index
"""
OVERVIEW = OLD.replace("COMP_", "COMP_").replace("</rules>", "</guide/index>")
RULESET = """\
version: 1
sections:
  - {id: docs, title: Documents}
rules:
  - id: docs.page-is-plain
    section: docs
    title: The page is plain
    statement: Say it plainly.
    severity: warn
    phases: [review]
    applies_to:
      - docs/architecture/overview.rst
    check: {kind: judgement, evidence: citation, scope: diff}
    links:
      - docs/architecture/overview.rst
  - id: docs.everything
    section: docs
    title: Everything
    statement: All of it.
    severity: warn
    phases: [review]
    applies_to: ["docs/**"]
    check: {kind: judgement, evidence: citation, scope: diff}
"""
#: PLAN as a file says it: every line of overview.rst placed.
MOVE = {
    "version": 1,
    "pages": [
        {"page": "system/index", "pieces": [
            {"from": "overview", "section": "The old overview"},
            {"from": "overview", "section": "Flows", "whole": True}]},
        {"page": "system/layers", "pieces": [{"from": "overview", "section": "Layers"}]},
        {"page": "functions/queue/first", "title": "The first step", "pieces": [
            {"from": "overview", "section": "Layers", "text": "**Built (ADR-001)",
             "until": "**Built (ADR-002)"}]},
        {"page": "components/core/{name}", "needs": {"from": "overview", "ids": "COMP_CORE_*"}},
        {"page": "components/core/rest", "pieces": [
            {"from": "overview", "section": "Elements"},
            {"from": "overview", "section": "Elements", "nth": 2}]},
    ],
    "indexes": {"functions/queue": {"title": "The queue", "says": "What runs next."}},
    "watch": {"overview": ["system/**", "functions/**", "components/**"]},
}


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def body(**docs) -> dict:
    return {
        "version": 1,
        "project": {"name": "toy", "ecosystems": ["python"]},
        "paths": {"docs": "docs/architecture"},
        "docs": {"format": "sphinx", "needs": {"state": "migrating"}, **docs},
        "items": {"backend": "sphinx_needs", "path": "docs/backlog.rst"},
        "guidelines": {"ruleset": "docs/guidelines/ruleset.yaml"},
    }


@pytest.fixture
def toy(tmp_path):
    """A docs project whose architecture is one overview page, a rule that
    watches it and a page beside it that links to it."""
    root = tmp_path / "toy"
    write(root, MANIFEST_RELPATH, yaml.safe_dump(body()))
    write(root, "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(root, "docs/index.rst", INDEX)
    write(root, "docs/guide/index.rst", "Guide\n=====\n")
    write(root, "docs/decisions/index.rst", "Decisions\n=========\n")
    write(root, "docs/architecture/overview.rst", OVERVIEW)
    write(root, "docs/architecture/other.rst", "Other\n=====\n\nSee :doc:`overview`.\n")
    write(root, "docs/guidelines/ruleset.yaml", RULESET)
    return root


def files_of(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*")) if path.is_file()}


def move(root: Path, plan=MOVE, **more):
    return docpages.move_pages(Manifest.locate(root), plan, **more)


def text(root: Path, rel: str) -> str:
    return (root / "docs" / rel).read_text(encoding="utf-8")


class TestAMove:
    def test_it_writes_the_pages_their_indexes_the_signpost_and_the_ruleset(self, toy):
        changes = move(toy)
        assert {(file.rel, file.kind) for file in changes.written} == {
            ("docs/architecture/system/index.rst", "page"),
            ("docs/architecture/system/layers.rst", "page"),
            ("docs/architecture/functions/queue/first.rst", "page"),
            ("docs/architecture/components/core/one.rst", "page"),
            ("docs/architecture/components/core/two.rst", "page"),
            ("docs/architecture/components/core/rest.rst", "page"),
            ("docs/architecture/functions/queue/index.rst", "index"),
            ("docs/architecture/functions/index.rst", "index"),
            ("docs/architecture/components/core/index.rst", "index"),
            ("docs/architecture/components/index.rst", "index"),
            ("docs/architecture/index.rst", "index"),
            ("docs/index.rst", "index"),
            ("docs/architecture/overview.rst", "signpost"),
            ("docs/guidelines/ruleset.yaml", "ruleset"),
        }
        assert changes.owed == ("invariant guidelines render", "invariant docs build")
        assert changes.longest.rel == "docs/architecture/system/index.rst"
        assert all(file.lines == pages.length(file.path.read_text()) for file in changes.written)

    def test_the_text_is_on_the_new_pages(self, toy):
        move(toy)
        assert "How it goes." in text(toy, "architecture/system/index.rst")
        assert text(toy, "architecture/components/core/two.rst").startswith(
            "``core/two``\n============\n\n.. _two:\n\n.. comp:: ``core/two``\n")
        assert ":doc:`/architecture/other`" in text(toy, "architecture/components/core/one.rst")

    def test_the_levels_are_listed_in_their_order_and_the_pages_in_the_plans(self, toy):
        move(toy)
        entries = [link.target for link in RstReader().links(text(toy, "architecture/index.rst"))]
        assert entries == ["system/index", "components/index", "functions/index"]
        listed = [link.target for link in
                  RstReader().links(text(toy, "architecture/components/core/index.rst"))]
        assert listed == ["one", "two", "rest"]

    def test_a_level_says_its_question_and_a_group_what_the_plan_says(self, toy):
        move(toy)
        assert text(toy, "architecture/functions/index.rst").startswith(
            "Functions\n=========\n\nWhat does it do, from start to end, across the parts?\n")
        assert text(toy, "architecture/functions/queue/index.rst").startswith(
            "The queue\n=========\n\nWhat runs next.\n")
        # A group the plan does not name is called as its folder.
        assert text(toy, "architecture/components/core/index.rst").startswith("Core\n====\n")

    def test_the_components_index_is_the_templates(self, toy):
        """It holds the heading the assessment asks every project for."""
        from invariant.domains.docs import assess

        def missing():
            return {gap.subject for gap in assess(Manifest.locate(toy)).by_check("sections")}

        assert "Component responsibilities" in missing()
        move(toy)
        assert "Component responsibilities" not in missing()
        index = text(toy, "architecture/components/index.rst")
        assert "Its ``comp`` need says what it owns" in index
        assert index.endswith(".. toctree::\n   :maxdepth: 1\n\n   core/index\n")

    def test_an_index_that_is_a_page_of_the_plan_lists_its_folder_itself(self, toy):
        move(toy)
        index = text(toy, "architecture/system/index.rst")
        assert index.endswith("Pages below this one\n--------------------\n\n"
                              ".. toctree::\n   :maxdepth: 1\n\n   layers\n")

    def test_the_architectures_own_index_may_be_a_page_of_the_plan(self, toy):
        first, *rest = MOVE["pages"]
        title, flows = first["pieces"]
        move(toy, {**MOVE, "pages": [
            {"page": "index", "pieces": [title]}, {"page": "system/flows", "pieces": [flows]}, *rest,
        ], "watch": {"overview": ["index.rst", *MOVE["watch"]["overview"]]}})
        index = text(toy, "architecture/index.rst")
        assert pages.sections(index)[0].title == "The old overview"
        assert lists(toy, "architecture/index.rst")[-3:] == [
            "system/index", "components/index", "functions/index"]
        assert lists(toy, "architecture/system/index.rst") == ["flows", "layers"]

    def test_the_chapters_name_the_architecture_once_in_place_of_the_moved_page(self, toy):
        move(toy)
        index = text(toy, "index.rst")
        assert index == INDEX.replace("architecture/overview", "architecture/index")

    def test_nothing_is_listed_twice_whichever_list_names_it(self, toy):
        """BUG_120: every list of an index is looked at, not only the last."""
        write(toy, "docs/architecture/index.rst", (
            "Architecture\n============\n\n.. toctree::\n\n   functions/index\n   overview\n\n"
            ".. toctree::\n   :glob:\n\n   sys*/index\n\nThe end.\n"))
        write(toy, "docs/architecture/functions/index.rst", (
            "Functions\n=========\n\n.. toctree::\n\n   queue/index\n   old\n\n"
            ".. toctree::\n\n   other\n"))
        write(toy, "docs/architecture/functions/old.rst", "Old\n===\n")
        write(toy, "docs/architecture/functions/other.rst", "Other\n=====\n")
        move(toy)
        assert text(toy, "architecture/index.rst") == (
            "Architecture\n============\n\n.. toctree::\n\n   components/index\n"
            "   functions/index\n\n.. toctree::\n   :glob:\n\n   sys*/index\n\nThe end.\n")
        assert text(toy, "architecture/functions/index.rst").count("queue/index") == 1

    def test_a_new_index_lists_what_the_folder_held(self, toy):
        write(toy, "docs/architecture/components/core/levels.rst", "Levels\n======\n")
        write(toy, "docs/architecture/components/web/index.rst", "Web\n===\n")
        move(toy)
        assert "   rest\n   levels\n" in text(toy, "architecture/components/core/index.rst")
        assert "   core/index\n   web/index\n" in text(toy, "architecture/components/index.rst")

    def test_the_old_page_is_a_signpost_with_every_heading_an_anchor(self, toy):
        move(toy)
        signpost = text(toy, "architecture/overview.rst")
        assert pages.is_signpost(signpost) and signpost.startswith(":orphan:\n")
        assert "- _`Layers`: :doc:`/architecture/system/layers`,\n" in signpost
        assert "  :doc:`/architecture/functions/queue/first`\n" in signpost
        assert "- _`Deep`: :doc:`/architecture/system/index`\n" in signpost
        # The second heading of a name is no second anchor.
        assert signpost.count("_`Elements`") == 1 and signpost.count("- Elements: ") == 1

    def test_the_rule_that_watched_the_page_watches_its_text(self, toy):
        move(toy)
        rules = {rule["id"]: rule for rule in
                 yaml.safe_load(text(toy, "guidelines/ruleset.yaml"))["rules"]}
        new = ["docs/architecture/system/**", "docs/architecture/functions/**",
               "docs/architecture/components/**"]
        assert rules["docs.page-is-plain"]["applies_to"] == ["docs/architecture/overview.rst", *new]
        assert rules["docs.page-is-plain"]["links"] == ["docs/architecture/overview.rst", *new]
        assert rules["docs.everything"]["applies_to"] == ["docs/**"]

    def test_a_dry_run_proves_it_and_writes_nothing(self, toy):
        before = files_of(toy)
        changes = move(toy, dry_run=True, admit=lambda paths: pytest.fail("asked for a dry run"))
        assert changes.dry_run and len(changes.written) == 14
        assert files_of(toy) == before

    def test_whoever_admits_is_asked_with_every_path_before_the_first_is_written(self, toy):
        before, asked = files_of(toy), []

        def admit(paths):
            asked.extend(paths)
            raise UsageError("the lock is held")

        with pytest.raises(UsageError, match="the lock is held"):
            move(toy, admit=admit)
        assert files_of(toy) == before and len(asked) == 14

    def test_a_file_that_cannot_be_written_brings_back_the_others(self, toy, monkeypatch):
        before = files_of(toy)
        real = Path.write_bytes

        def full(self, data):
            if self.name == "overview.rst" and b"invariant-signpost" in data:
                raise OSError("no space left")
            return real(self, data)

        monkeypatch.setattr(Path, "write_bytes", full)
        with pytest.raises(UsageError, match="What was there before is back"):
            move(toy)
        assert files_of(toy) == before

    def test_the_root_first_page_that_is_not_rst_is_the_persons_to_list(self, toy):
        (toy / "docs/index.rst").rename(toy / "docs/index.md")
        changes = move(toy)
        assert changes.notes == (
            "docs/index.md is Markdown: list architecture/index in it yourself",
            "docs/index.md still lists architecture/overview, a signpost now: take it out yourself",
        )

    def test_an_architecture_at_the_root_of_the_docs(self, toy):
        write(toy, MANIFEST_RELPATH, yaml.safe_dump({
            **body(), "paths": {"docs": "docs"}}))
        write(toy, "docs/overview.rst", OVERVIEW)
        plan = {**MOVE, "watch": {}}
        write(toy, "docs/index.rst", "Toy\n===\n\n.. toctree::\n\n   overview\n   guide/index\n")
        move(toy, plan)
        assert text(toy, "index.rst") == (
            "Toy\n===\n\n.. toctree::\n\n   guide/index\n   system/index\n   components/index\n"
            "   functions/index\n")


#: One component page, listed by its folder, by the guide and by a pattern.
GAUGE = """\
Rain gauge
==========

.. _gauge:

.. comp:: Rain gauge
   :id: COMP_RAIN_GAUGE

   Owns the bucket.

How it counts
-------------

.. _tips:

A tip is a pulse.

When it freezes
---------------

It says so. See :ref:`the tips <tips>`.
"""


@pytest.fixture
def station(toy):
    write(toy, "docs/index.rst", INDEX.replace("architecture/overview", "architecture/index"))
    write(toy, "docs/architecture/index.rst",
          "Architecture\n============\n\n.. toctree::\n\n   components/index\n   overview\n")
    write(toy, "docs/architecture/components/index.rst", (
        "Components\n==========\n\nOur words.\n\n.. toctree::\n\n   display\n   rain-gauge\n"
        "   store\n"))
    for name in ("display", "store"):
        write(toy, f"docs/architecture/components/{name}.rst", f"{name}\n{'=' * len(name)}\n")
    write(toy, "docs/architecture/components/rain-gauge.rst", GAUGE)
    write(toy, "docs/guide/index.rst", (
        "Guide\n=====\n\n.. toctree::\n\n   /architecture/components/rain-gauge\n\n"
        "See :doc:`/architecture/components/rain-gauge`.\n"))
    return toy


FROM = "components/rain-gauge"


def one_page(*pages_of) -> dict:
    return {"version": 1, "pages": [
        {"page": name, "pieces": list(pieces)} for name, *pieces in pages_of]}


def lists(root: Path, rel: str) -> list[str]:
    return [link.target for link in RstReader().links(text(root, rel)) if link.document]


class TestASignpostIsNoPartOfTheChapters:
    INTO_ITS_FOLDER = one_page(
        ("components/rain-gauge/index", {"from": FROM, "section": "Rain gauge"}),
        ("components/rain-gauge/counting", {"from": FROM, "section": "How it counts"}),
        ("components/rain-gauge/frost", {"from": FROM, "section": "When it freezes"}),
    )

    def test_the_new_page_takes_its_place_and_no_other_list_names_it(self, station):
        move(station, self.INTO_ITS_FOLDER)
        assert lists(station, "architecture/components/index.rst") == [
            "display", "rain-gauge/index", "store"]
        assert lists(station, "architecture/components/rain-gauge/index.rst") == [
            "counting", "frost"]
        guide = text(station, "guide/index.rst")
        assert "toctree" not in guide and "See :doc:`/architecture/components/rain-gauge`." in guide
        assert pages.is_signpost(text(station, "architecture/components/rain-gauge.rst"))

    def test_text_that_left_the_folder_leaves_its_list(self, station):
        move(station, one_page(("functions/rain", {
            "from": FROM, "section": "Rain gauge", "whole": True})))
        assert lists(station, "architecture/components/index.rst") == ["display", "store"]
        assert lists(station, "architecture/functions/index.rst") == ["rain"]

    def test_a_list_on_a_page_that_moved_too(self, station):
        """Two old pages of which one listed the other: the list goes with its
        text and does not name the signpost."""
        write(station, "docs/architecture/components/display.rst", (
            "Display\n=======\n\n.. toctree::\n\n   rain-gauge\n   store\n"))
        move(station, one_page(
            ("functions/show", {"from": "components/display", "section": "Display"}),
            ("functions/rain", {"from": FROM, "section": "Rain gauge", "whole": True})))
        assert text(station, "architecture/functions/show.rst") == (
            "Display\n=======\n\n.. toctree::\n\n   /architecture/components/store\n")

    def test_a_list_that_no_command_can_change_is_said(self, station):
        write(station, "docs/architecture/components/index.rst",
              "Components\n==========\n\n.. toctree::\n   :glob:\n\n   *\n")
        write(station, "docs/guide/more.md",
              "# More\n\n```{toctree}\n../architecture/components/rain-gauge\n```\n")
        changes = move(station, self.INTO_ITS_FOLDER)
        assert changes.notes == tuple(
            f"docs/{page} still lists architecture/components/rain-gauge, a signpost now: take it "
            f"out yourself" for page in ("architecture/components/index.rst", "guide/more.md"))

    def test_a_page_invariant_writes_is_left_alone(self, station):
        own = managed_text(
            "Rules\n=====\n\n.. toctree::\n\n   architecture/components/rain-gauge\n", "sphinx")
        write(station, "docs/rules.rst", own)
        move(station, self.INTO_ITS_FOLDER)
        assert text(station, "rules.rst") == own


class TestAPageThatStays:
    """A plan that has an old page among the new ones moves part of its text:
    the page keeps its address and says where the rest is."""

    CUT = one_page(
        (FROM, {"from": FROM, "section": "Rain gauge", "whole": True}),
        ("components/rain-gauge-frost", {"from": FROM, "section": "When it freezes"}),
    )

    def test_it_keeps_its_place_and_names_what_left(self, station):
        changes = move(station, self.CUT)
        page = text(station, f"architecture/{FROM}.rst")
        assert page == GAUGE.split("When it freezes")[0] + (
            "On pages of their own\n---------------------\n\n"
            "- _`When it freezes`: :doc:`/architecture/components/rain-gauge-frost`\n")
        assert text(station, "architecture/components/rain-gauge-frost.rst") == (
            "When it freezes\n===============\n\nIt says so. See :ref:`the tips <tips>`.\n")
        assert {file.rel: file.kind for file in changes.written} == {
            "docs/architecture/components/rain-gauge.rst": "page",
            "docs/architecture/components/rain-gauge-frost.rst": "page",
            "docs/architecture/components/index.rst": "index",
        }
        assert lists(station, "architecture/components/index.rst") == [
            "display", "rain-gauge", "rain-gauge-frost", "store"]
        assert "/architecture/components/rain-gauge\n" in text(station, "guide/index.rst")

    def test_an_index_that_stays_lists_the_new_page_in_its_own_list(self, station):
        write(station, "docs/architecture/components/index.rst", (
            "Components\n==========\n\n.. toctree::\n\n   rain-gauge\n\n"
            "Who may call whom\n-----------------\n\nNobody.\n"))
        move(station, one_page(
            ("components/index", {"from": "components/index", "section": "Components"}),
            ("components/calls", {"from": "components/index", "section": "Who may call whom"})))
        assert text(station, "architecture/components/index.rst") == (
            "Components\n==========\n\n.. toctree::\n\n   rain-gauge\n   calls\n\n"
            "On pages of their own\n---------------------\n\n"
            "- _`Who may call whom`: :doc:`/architecture/components/calls`\n")

    def test_its_own_list_may_not_make_it_too_long(self, station):
        write(station, "docs/architecture/components/index.rst", (
            "Components\n==========\n\n.. toctree::\n\n   rain-gauge\n\nOne\n---\n\nx\n\n"
            "Two\n---\n\ny\n"))
        write(station, MANIFEST_RELPATH, yaml.safe_dump(body(pages={"max_lines": 16})))
        cut = one_page(
            ("components/index", {"from": "components/index", "section": "Components"},
             {"from": "components/index", "section": "One"}),
            ("components/two", {"from": "components/index", "section": "Two"}))
        before = files_of(station)
        with pytest.raises(UsageError, match="has 17 lines with the pages it lists, and 16"):
            move(station, cut)
        assert files_of(station) == before

    def test_a_page_on_no_level_may_stay_there(self, toy):
        move(toy, {"version": 1, "pages": [
            {"page": "overview", "pieces": [
                {"from": "overview", "section": "The old overview", "whole": True}]},
            {"page": "functions/flows", "pieces": [
                {"from": "overview", "section": "Flows", "whole": True}]},
        ], "watch": {"overview": ["functions/**"]}})
        overview = text(toy, "architecture/overview.rst")
        assert not pages.is_signpost(overview) and "- _`Deep`: :doc:" in overview
        assert lists(toy, "index.rst") == [
            "guide/index", "architecture/overview", "architecture/other", "decisions/index",
            "architecture/index"]

    def test_an_index_that_leads_somewhere_does_not_become_a_signpost(self, station):
        before = files_of(station)
        for source, to in (("components/index", "components/words"), ("index", "system/words")):
            with pytest.raises(UsageError, match="leads into its folder: name it as a page"):
                move(station, one_page((to, {"from": source, "section": (
                    "Components" if "/" in source else "Architecture")})))
        assert files_of(station) == before

    def test_with_the_pointers_it_must_still_fit(self, station):
        assert pages.length(GAUGE) == 21
        write(station, MANIFEST_RELPATH, yaml.safe_dump(body(pages={"max_lines": 20})))
        with pytest.raises(UsageError, match="rain-gauge has 21 lines, and 20 is the most"):
            move(station, self.CUT)


class TestLineEnds:
    def test_windows_line_ends_are_kept(self, toy):
        crlf = OVERVIEW.replace("\n", "\r\n")
        write(toy, "docs/architecture/overview.rst", crlf)
        move(toy)
        new = (toy / "docs/architecture/system/index.rst").read_bytes()
        assert b"How it goes.\r\n" in new and new.count(b"\n") == new.count(b"\r\n")
        signpost = (toy / "docs/architecture/overview.rst").read_bytes()
        assert signpost.count(b"\n") == signpost.count(b"\r\n")
        # A file of another kind keeps its own.
        assert b"\r\n" not in (toy / "docs/index.rst").read_bytes()

    @pytest.mark.parametrize("old, new, said", [
        ("How it goes.\n", "How it goes.\r\n", "some lines the Windows way"),
        ("How it goes.\n", "How it\x0cgoes.\n", "holds a line break that is no new line"),
        ("How it goes.\n", "How it\rgoes.\n", "holds a line break that is no new line"),
        ("How it goes.\n", "How it goes.\x85\n", "holds a line break that is no new line"),
    ])
    def test_a_page_that_could_not_be_put_together_again_is_refused(self, toy, old, new, said):
        write(toy, "docs/architecture/overview.rst", OVERVIEW.replace(old, new))
        before = files_of(toy)
        with pytest.raises(UsageError, match=said):
            move(toy)
        assert files_of(toy) == before


def changed(**more):
    """MOVE with some of it different."""
    return {**MOVE, **more}


class TestNothingIsWrittenOnARefusal:
    """Every way a move is refused leaves each file as it was."""

    def refused(self, root, plan=MOVE):
        before = files_of(root)
        with pytest.raises(UsageError) as caught:
            move(root, plan)
        assert files_of(root) == before
        assert "Nothing was written" in str(caught.value)
        return str(caught.value)

    @pytest.mark.parametrize("plan, said", [
        (["x"], "a plan is a mapping"),
        (changed(pages=MOVE["pages"][:-1]), "line(s) go to no page"),
        (changed(pages=[*MOVE["pages"], {"page": "system/flows", "pieces": [
            {"from": "overview", "section": "Flows"}]},
            {"page": "system/flow", "pieces": [{"from": "overview", "section": "Flows"}]}]),
         "line(s) are placed twice"),
        (changed(pages=[*MOVE["pages"], {"page": "notes/x", "pieces": [
            {"from": "overview", "section": "Deep"}]}]), "notes/x lies on no level"),
        (changed(pages=[*MOVE["pages"], {"page": "system/x", "pieces": [
            {"from": "nowhere", "section": "Deep"}]}]), "there is no such page"),
        (changed(indexes={"functions/other": {"title": "Other"}}), "no page of the plan lies in"),
        (changed(indexes={"system": {"title": "The system"}}), "is a page of the plan itself"),
        (changed(watch={}), "docs.page-is-plain names architecture/overview in applies_to"),
        (changed(watch={"overview": ["system/**", "functions/**"]}),
         "its watch misses docs/architecture/components/core/rest.rst, docs/"),
        (changed(watch={"overview": ["system/**", "functions/**", "components/**", "sytsem/**"]}),
         "docs/architecture/sytsem/** is no page that got text"),
    ])
    def test_a_plan_that_does_not_hold(self, toy, plan, said):
        assert said in self.refused(toy, plan)

    def test_a_page_that_is_there(self, toy):
        write(toy, "docs/architecture/system/layers.md", "# There\n")
        assert "docs/architecture/system/layers.md is there already" in self.refused(toy)

    def test_a_signpost_a_generated_page_and_a_markdown_one(self, toy):
        move(toy)
        assert "is a signpost: its text was moved already" in self.refused(toy)
        write(toy, "docs/architecture/overview.rst", managed_text("X\n=\n", "sphinx"))
        assert "is written by invariant" in self.refused(toy)
        (toy / "docs/architecture/overview.rst").rename(toy / "docs/architecture/overview.md")
        assert "is Markdown" in self.refused(toy)

    def test_a_page_over_the_projects_own_limit(self, toy):
        write(toy, MANIFEST_RELPATH, yaml.safe_dump(body(pages={"max_lines": 25})))
        said = self.refused(toy)
        assert "architecture/system/index has" in said and "25 is the most" in said

    @pytest.mark.parametrize("sabotage", [drop_line, double_line])
    def test_a_composer_that_is_wrong(self, toy, monkeypatch, sabotage):
        real = pagemoves.compose

        def wrong(cut, plan):
            made, problems = real(cut, plan)
            return tuple(replace(page, text=sabotage(page.text)) for page in made), problems

        monkeypatch.setattr(pagemoves, "compose", wrong)
        assert "the new pages are not the old ones moved" in self.refused(toy)

    def test_a_ruleset_that_cannot_be_read_or_edited_in_place(self, toy):
        write(toy, "docs/guidelines/ruleset.yaml", "rules: [")
        assert "docs/guidelines/ruleset.yaml cannot be read" in self.refused(toy)
        shared = RULESET.replace(
            "    applies_to:\n      - docs/architecture/overview.rst\n",
            "    applies_to: &them [docs/architecture/overview.rst]\n").replace(
            "    applies_to: [\"docs/**\"]\n", "    applies_to: *them\n")
        write(toy, "docs/guidelines/ruleset.yaml", shared)
        before = files_of(toy)
        with pytest.raises(RulesetError):
            move(toy)
        assert files_of(toy) == before

    def test_a_ruleset_keeps_its_line_ends(self, toy):
        write(toy, "docs/guidelines/ruleset.yaml", RULESET.replace("\n", "\r\n"))
        move(toy)
        data = (toy / "docs/guidelines/ruleset.yaml").read_bytes()
        assert b"docs/architecture/system/**" in data and data.count(b"\n") == data.count(b"\r\n")

    def test_a_rule_that_only_links_to_the_page_needs_no_whole_cover(self, toy):
        """A link is a page to read, not one that is judged: the plan says
        which of the new ones are worth it."""
        write(toy, "docs/guidelines/ruleset.yaml", RULESET.replace(
            "    applies_to:\n      - docs/architecture/overview.rst\n",
            "    applies_to: [\"src/**\"]\n"))
        move(toy, changed(watch={"overview": ["system/layers.rst"]}))
        rules = yaml.safe_load(text(toy, "guidelines/ruleset.yaml"))["rules"]
        assert rules[0]["applies_to"] == ["src/**"]
        assert rules[0]["links"] == [
            "docs/architecture/overview.rst", "docs/architecture/system/layers.rst"]


class TestWhereAHeadingsTextIs:
    @pytest.mark.parametrize("names, folded", [
        (["a/x"], ("a/x",)),
        (["a/x", "a/y", "b/z"], ("a/x", "a/y", "b/z")),
        (["a/c/w", "a/c/x", "a/c/y", "a/c/z"], ("a/c/index",)),
        (["a/c/w", "a/c/x", "a/c/y", "a/s/one"], ("a/c/index", "a/s/one")),
        (["a/c/w", "a/d/x", "a/e/y", "a/f/z"], ("a/index",)),
        (["a/c/p/w", "a/c/p/x", "a/c/q/y", "a/c/q/z", "a/s/one", "a/t/two"],
         ("a/c/index", "a/s/one", "a/t/two")),
    ])
    def test_at_most_three_pages_the_rest_folded_into_their_index(self, names, folded):
        assert docpages._fold(names) == folded


class TestLists:
    def test_the_first_list_of_an_index_that_has_none(self):
        assert docpages._listed("T\n=\n", "a/index", ["a/x", "b/y"]) == (
            "T\n=\n\n.. toctree::\n   :maxdepth: 1\n\n   x\n   /b/y\n")

    def test_after_the_one_before_it_or_before_the_one_after_it(self):
        text = "T\n=\n\n.. toctree::\n\n    b\n    d\n"
        assert docpages._listed(text, "index", ["a", "b", "c", "d", "e"]) == (
            "T\n=\n\n.. toctree::\n\n    a\n    b\n    c\n    d\n    e\n")

    def test_a_list_with_nothing_but_options(self):
        assert docpages._listed("T\n=\n\n.. toctree::\n   :hidden:\n", "index", ["a"]) == (
            "T\n=\n\n.. toctree::\n   :hidden:\n\n   a\n")

    def test_a_list_left_empty_goes(self):
        text = "T\n=\n\n.. toctree::\n   :caption: Old\n\n   a\n   b\n\nMore.\n"
        gone = {"a": None, "b": None}
        assert docpages._unlisted(text, "index", gone) == "T\n=\n\nMore.\n"
        assert docpages._unlisted(text, "index", {"a": "c", "b": "c"}) == (
            "T\n=\n\n.. toctree::\n   :caption: Old\n\n   c\n\nMore.\n")
        assert docpages._unlisted(text, "index", {"x": None}) is text

    @pytest.mark.parametrize("pattern, name, named", [
        ("a/*", "a/x", True), ("a/*", "a/b/x", False), ("a/**", "a/b/x", True),
        ("a/?", "a/x", True), ("a", "a", False),
    ])
    def test_a_pattern_stops_at_a_folder(self, pattern, name, named):
        assert docpages._globs(pattern, name) is named

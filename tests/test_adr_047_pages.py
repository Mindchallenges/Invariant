"""ADR-047 D2, D6, D7: a page as text - its length, its sections, its needs, how
pieces are packed into pages, and the signpost an old page becomes."""

from __future__ import annotations

import pytest

from invariant.core import pages

PAGE = """\
.. _top:

A page
======

Its first words.

First
-----

Own text of first.

Under first
~~~~~~~~~~~

Deeper.

Second
------

.. comp:: ``core/one``
   :id: COMP_CORE_ONE

   Owns one thing.

   .. mermaid::

      graph TD
          A --> B

.. comp:: ``core/two``
   :id: COMP_CORE_TWO

   Owns another.

After the needs.
"""


class TestLength:
    @pytest.mark.parametrize("text, n", [("", 0), ("a", 1), ("a\n", 1), ("a\n\nb\n", 3)])
    def test_in_lines_as_an_editor_counts(self, text, n):
        assert pages.length(text) == n


class TestSections:
    def test_titles_depths_and_ranges(self):
        found = pages.sections(PAGE)
        assert [(s.title, s.depth) for s in found] == [
            ("A page", 0), ("First", 1), ("Under first", 2), ("Second", 1),
        ]
        lines = PAGE.splitlines()
        first = found[1]
        assert lines[first.start] == "First"
        assert lines[first.body - 1].startswith("---")
        assert lines[first.own_end] == "Under first"
        assert lines[first.end] == "Second"
        assert found[0].end == len(lines) and found[3].end == len(lines)

    def test_an_overline_belongs_to_its_section(self):
        text = "====\nTop\n====\n\nx\n\nSub\n===\n\ny\n"
        top, sub = pages.sections(text)
        assert (top.start, top.depth, sub.depth) == (0, 0, 1)

    def test_a_title_inside_a_drawing_or_a_literal_is_none(self):
        text = "Top\n===\n\n::\n\n   Not\n   ---\n\n.. mermaid::\n\n   Nor\n   ---\n"
        assert [s.title for s in pages.sections(text)] == ["Top"]


class TestNeeds:
    def test_the_blocks_at_the_left_edge_with_their_ends(self):
        one, two = pages.need_blocks(PAGE, {"comp"})
        lines = PAGE.splitlines()
        assert (one.id, two.id) == ("COMP_CORE_ONE", "COMP_CORE_TWO")
        assert one.title == "``core/one``"
        assert lines[one.end - 1].strip() == "A --> B"
        assert lines[two.end - 1].strip() == "Owns another."

    def test_another_directive_is_not_one(self):
        assert pages.need_blocks(PAGE, {"dec"}) == ()

    def test_labels(self):
        assert pages.labels(PAGE) == ("top",)


class TestOneNeedAlone:
    ALONE = (
        ".. _x:\n\n.. a comment\n\nADR-001, D4\n===========\n\n"
        ".. dec:: Long\n   :id: DEC_ADR_001_D4\n\n   Text.\n"
    )

    def test_one_decision_and_nothing_else(self):
        assert pages.holds_one(self.ALONE, {"dec"})

    def test_a_page_marked_orphan_still_does(self):
        assert pages.holds_one(":orphan:\n\n" + self.ALONE, {"dec"})

    @pytest.mark.parametrize("more", [
        "\nA sentence beside it.\n",
        "\n.. dec:: Another\n   :id: DEC_ADR_001_D5\n",
        "\nA heading\n---------\n",
    ])
    def test_anything_beside_it_ends_that(self, more):
        assert not pages.holds_one(self.ALONE + more, {"dec"})

    def test_a_need_of_another_kind_does_not_count(self):
        assert not pages.holds_one(self.ALONE, {"comp"})

    def test_a_page_with_no_need(self):
        assert not pages.holds_one("Top\n===\n\ntext\n", {"dec"})


class TestPacking:
    @pytest.mark.parametrize("sizes, limit, overhead, expected", [
        ([], 10, 0, []),
        ([3, 3, 3], 10, 0, [(0, 3)]),
        ([4, 4, 4], 10, 0, [(0, 2), (2, 3)]),
        ([4, 4, 4], 10, 3, [(0, 1), (1, 2), (2, 3)]),
        ([2, 50, 2, 2], 10, 0, [(0, 1), (1, 2), (2, 4)]),
        ([50], 10, 0, [(0, 1)]),
        ([10, 10], 10, 0, [(0, 1), (1, 2)]),
    ])
    def test_in_order_as_many_as_fit_and_a_long_one_alone(self, sizes, limit, overhead, expected):
        assert pages.pack(sizes, limit, overhead) == expected

    def test_every_piece_is_on_one_page_and_in_order(self):
        sizes = [7, 1, 9, 30, 2, 2, 2, 2, 11, 1]
        packed = pages.pack(sizes, 12, 2)
        assert [i for a, b in packed for i in range(a, b)] == list(range(len(sizes)))
        for a, b in packed:
            assert sum(sizes[a:b]) + 2 <= 12 or b - a == 1


class TestSignposts:
    MOVED = (
        pages.Moved("The overview", ("/architecture/system/index",), 0),
        pages.Moved("Layers", ("/architecture/system/layers", "/architecture/subsystems/engine"), 1),
        pages.Moved("Elements", ("/architecture/components/a",), 2),
        pages.Moved("Elements", ("/architecture/components/b",), 2),
    )

    def test_it_is_known_again(self):
        text = pages.render_signpost("The overview", self.MOVED, why="Split by level.")
        assert pages.is_signpost(text)
        assert not pages.is_signpost(PAGE)

    def test_it_is_outside_the_chapters_and_names_every_heading_once_as_an_anchor(self):
        text = pages.render_signpost("The overview", self.MOVED, why="Split by level.")
        assert text.startswith(":orphan:\n")
        assert "Split by level." in text
        assert "- _`Layers`: :doc:`/architecture/system/layers`," in text
        assert text.count("_`Elements`") == 1
        assert text.count("Elements") == 2
        assert ":doc:`/architecture/components/b`" in text

    def test_the_pages_it_points_to_can_be_read_back(self):
        text = pages.render_signpost("The overview", self.MOVED, why="Split by level.")
        assert pages.signpost_targets(text) == {
            "/architecture/system/index", "/architecture/system/layers",
            "/architecture/subsystems/engine", "/architecture/components/a",
            "/architecture/components/b",
        }

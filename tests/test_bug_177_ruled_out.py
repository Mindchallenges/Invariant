"""BUG_177 (DEC_ADR_031_B177): a row a ruling put out of scope is not an increment.

``core/docformat.rst_increments`` marks a row whose id is not an increment
number and whose text cites a ruling as ruled out; ``docs.increments_carried``
owes such a row to nothing, and its list of increments carried by nothing --
the list a backfill queues from -- never names one.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_adr_018_decisions import green_with, toy, with_index  # noqa: F401 - fixture
from test_adr_018_docs_build import build, commit, ctx, worktree, write

from invariant.core.docformat import rst_increments
from invariant.core.rules import evaluate

DECISIONS = Path(__file__).resolve().parent.parent / "docs" / "decisions"


def _page(rows: str) -> str:
    return ("Increments\n----------\n\n.. list-table::\n   :header-rows: 1\n\n"
            "   * - Inc\n     - Builds\n" + rows)


def _row(inc: str, text: str) -> str:
    return f"   * - {inc}\n     - {text}\n"


class TestRuledOut:
    def test_a_later_row_citing_a_ruling_in_prose_is_ruled_out(self):
        (row,) = rst_increments(_page(_row("Later", "More legs (ruling 6).")))
        assert row.ruled_out and row.id == "Later"

    def test_a_fast_follow_row_citing_a_ruling_ref_is_ruled_out(self):
        (row,) = rst_increments(_page(_row("Fast follow",
                                           "Bisect (:ref:`ruling 3 <adr-001-ruling-3>`).")))
        assert row.ruled_out

    def test_a_later_row_citing_no_ruling_is_an_increment(self):
        (row,) = rst_increments(_page(_row("Later", "More legs, some day.")))
        assert not row.ruled_out

    def test_a_numbered_row_citing_a_ruling_in_prose_stays_an_increment(self):
        (row,) = rst_increments(_page(_row("2b", "Out of scope by ruling 4.")))
        assert not row.ruled_out

    def test_a_word_containing_ruling_is_no_citation(self):
        (row,) = rst_increments(_page(_row("Later", "Overruling nothing.")))
        assert not row.ruled_out

    @pytest.mark.parametrize("record, inc", [("ADR-010-", "Fast follow"), ("ADR-014-", "Later")])
    def test_the_real_rows_are_ruled_out(self, record, inc):
        (page,) = DECISIONS.glob(f"{record}*.rst")
        rows = {r.id: r for r in rst_increments(page.read_text(encoding="utf-8"))}
        assert rows[inc].ruled_out and not rows[inc].built

    def test_every_real_unnumbered_row_is_ruled_out(self):
        for page in sorted(DECISIONS.glob("*.rst")):
            for row in rst_increments(page.read_text(encoding="utf-8")):
                if not row.id[:1].isdigit():
                    assert row.ruled_out or row.built, (page.name, row.id)


RECORD = """\
.. _adr-001:

ADR-001 — A record
==================

.. dec:: A record
   :id: DEC_ADR_001
   :status: accepted
   :implements: COMP_CORE

   Accepted.

Increments
----------

.. list-table::
   :header-rows: 1

   * - Inc
     - Builds
   * - 1
     - The first.{one}
   * - Later
     - {later}
"""


def _verdict(toy, one="", later="More legs (ruling 6)."):  # noqa: F811
    wt, fake = worktree(toy)
    with_index(wt, "Decisions\n=========\n\n.. toctree::\n\n   ADR-001-a-record\n")
    write(wt, "docs/decisions/ADR-001-a-record.rst", RECORD.format(one=one, later=later))
    commit(wt, "ADR-001")
    green_with(fake, "DEC_ADR_001")
    build(wt)
    context = ctx(toy, wt)
    context.session["decisions"] = [{"n": 1, "id": "DEC_ADR_001_D1", "draft": None}]
    (result,) = evaluate(["docs.increments_carried"], context)
    return result


class TestTheRule:
    def test_the_backfill_list_names_the_increment_and_not_the_ruled_out_row(self, toy):  # noqa: F811
        result = _verdict(toy)
        assert result.blocks
        assert "DEC_ADR_001#1" in result.verdict.detail
        assert "Later" not in result.verdict.detail

    def test_a_ruled_out_row_passes_and_is_counted_aside(self, toy):  # noqa: F811
        result = _verdict(toy, one=" **Built.**")
        assert result.verdict.ok
        assert "1 row(s) ruled out" in result.verdict.message

    def test_an_unnumbered_row_citing_no_ruling_is_named(self, toy):  # noqa: F811
        result = _verdict(toy, one=" **Built.**", later="More legs, some day.")
        assert result.blocks
        assert "DEC_ADR_001#Later (not an increment number, citing no ruling)" \
            in result.verdict.detail

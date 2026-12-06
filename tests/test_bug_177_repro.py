"""Repro for BUG_177 -- see the work-item entry (invariant item show BUG_177).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure marker; the assertion must then pass unchanged.

Observed: an accepted decision record whose ``Increments`` table ends in a
row a ruling put out of scope -- ADR-010's "Fast follow" ("out of v1 by
ruling") and ADR-014's "Later" ("Not built here", ruling 6) -- makes
``docs.increments_carried`` block a session that declares or changes the
record, unless that row is queued. The BUG_172 backfill queued both (Q223,
Q224); the user removed them, and the gate then fails on the two rows.

Asserted: the symptom -- the landing gate's verdict for a record whose only
unbuilt rows are ruled out of scope, with nothing on the queue or backlog --
not the suspected cause (``rst_increments`` returning those rows, or the
rule having no category for a deferred row). The expected behaviour is the
entry's: such a row is not an increment that must be carried. The two rows
are copied verbatim from the real ADR-010 and ADR-014 pages; the record is
otherwise the toy record ``tests/test_adr_031_inc7.py`` uses.
"""

from __future__ import annotations

from test_adr_018_decisions import green_with, toy, with_index  # noqa: F401 - fixture
from test_adr_018_docs_build import build, commit, ctx, worktree, write

from invariant.core.rules import evaluate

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

+-------------+--------------------------------------+---------------------------+
| Increment   | Builds                               | Proof                     |
+=============+======================================+===========================+
| 1           | The first. **Built.**                | a test                    |
+-------------+--------------------------------------+---------------------------+
| Fast follow | Automatic bisect of a new red to its | —                         |
|             | commit (out of v1 by ruling).        |                           |
+-------------+--------------------------------------+---------------------------+
| Later       | More than one repo leg per           | Not built here. D5's list |
|             | session (ruling 6).                  | and D6's per-leg landing  |
|             |                                      | are the seams.            |
+-------------+--------------------------------------+---------------------------+
"""


def test_BUG_177_rows_ruled_out_of_scope_are_not_demanded_on_the_queue(toy):  # noqa: F811
    wt, fake = worktree(toy)
    with_index(wt, "Decisions\n=========\n\n.. toctree::\n\n   ADR-001-a-record\n")
    write(wt, "docs/decisions/ADR-001-a-record.rst", RECORD)
    commit(wt, "ADR-001")
    green_with(fake, "DEC_ADR_001")
    build(wt)
    context = ctx(toy, wt)
    context.session["decisions"] = [{"n": 1, "id": "DEC_ADR_001_D1", "draft": None}]

    (result,) = evaluate(["docs.increments_carried"], context)

    # Nothing is queued and nothing is on the backlog: the one real increment
    # is built, and the other two rows were put out of scope by a ruling.
    assert not result.blocks, result.verdict.detail
    assert result.verdict.ok, (result.verdict.message, result.verdict.detail)

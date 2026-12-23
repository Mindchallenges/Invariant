ADR-027: Rulings (from ruling 25)
=================================

.. _adr-027-ruling-25:

**Ruling 25 — a loop through a carried-by link is a cycle, refused and
flagged (2026-12-11).** Amends ruling 22 and D63, D64 and D67 for BUG_194.
In a consuming project's queue an entry waited on an entry that was later
closed done with the rest of its brief carried by a third, and that third
entry waited on the first. Under D64 a done entry with carriers counts as
finished only when its carriers are, so the two waited on each other, and the
cycle check, which walked only ``waits_on``, neither refused the write that
closed the loop nor reported the loop once it stood; every entry behind it
was held for good. The user's rulings of 2026-12-10 and 2026-12-11, given in
the session that fixes it, the first of them read with :ref:`ADR-038 ruling
14 <adr-038-ruling-14>`:

- **Only a cycle stops the chain, and a cycle counts carried-by links as
  edges.** A done entry whose reason names carriers waits through them
  (D63, D64), so the loop "Q1 → Q2 carried by Q3 → Q1" is a cycle as
  "Q1 → Q3 → Q1" is.
- **A write that closes a loop is refused**, writing nothing, naming the
  loop and the edge to drop: ``queue wait-on``, ``queue add --waits-on``,
  ``session brief left --carried-by`` and the teardown that closes an entry
  carried by others.
- **A loop already on a queue is found, not only a new one.** ``queue list``
  and the oracle show it as an error on each entry in it.

Settled by inference and stated (:need:`DEC_ADR_027_D79` to
:need:`DEC_ADR_027_D81`): a failed entry's newest retry is a link too, since
the wait follows it (D64); a loop holds only when two or more of its links are
waits, since a wait that comes back to its own entry through carriers alone is
met (D64: "it carries the rest itself"); the teardown's refusal is the merge
gate ``session.brief_accounted``, which asks the same judgement the brief
asked; a ``queue add --retry-of`` whose retry would close a loop is refused as
``--waits-on`` is; the oracle's step says a loop once, in one notice, and the
phone draws a Needs-you card per loop from the existing chain card, past
three in a project folded into one counted card (ADR-043 guideline 4).

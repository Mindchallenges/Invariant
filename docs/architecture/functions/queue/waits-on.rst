An entry waits on what it names
===============================

The queue's order is no longer the only dependency the chain honours. An
entry may name the entries and work items it waits on (``waits_on``), and the
chain passes it over until each is finished
(:ref:`ruling 22 <adr-027-ruling-22>`, :need:`DEC_ADR_027_D63` to
:need:`DEC_ADR_027_D71`).

+------------------+---------------------------------------+---------------------------+
| Module           | Owns                                  | Never does                |
+==================+=======================================+===========================+
| ``core/queue``   | ``waits_on``; ``Wait``; ``waits``,    | Read a backlog or a       |
|                  | ``waiting``, ``item_standings``,      | machine itself; write     |
|                  | ``expand_waits``, ``waiters``,        | anything but the record   |
|                  | ``carried_reason``, ``carriers_of``;  |                           |
|                  | since ruling 25 the links and loops:  |                           |
|                  | ``Link``, ``Loop``, ``loop_through``, |                           |
|                  | ``loops``, ``held_by``,               |                           |
|                  | ``drop_command``, ``needs_of``, and   |                           |
|                  | ``carrier_problems``' loop            |                           |
+------------------+---------------------------------------+---------------------------+
| ``domains/queue``| the checks at ``add`` and             | Read the oracle's ledger  |
|                  | ``wait_on``, a loop among them;       |                           |
|                  | ``remove``'s refusal; the mirror's    |                           |
|                  | keep; ``fail``'s retry carrying       |                           |
|                  | waits; ``strand``                     |                           |
+------------------+---------------------------------------+---------------------------+
| ``chain``        | ``walk``, the one rank walk of        | Write anything            |
|                  | ``decide``, ``successor`` and         |                           |
|                  | ``by_hand``: passing a waiting entry  |                           |
|                  | over, saying each skip, a dependency  |                           |
|                  | out of rank, the ``held`` verdict;    |                           |
|                  | ``waiting`` and ``stranded``;         |                           |
|                  | ``read_inputs``' item standings       |                           |
+------------------+---------------------------------------+---------------------------+
| ``chainstep``    | ``ChainHands.strand`` for each        | Write a project's record  |
|                  | stranded entry, one notice; one       |                           |
|                  | notice per loop that holds the chain  |                           |
+------------------+---------------------------------------+---------------------------+
| ``chainview``    | each entry's unmet ``waits_on`` and   | Write anything            |
|                  | its loop; the project's loops; no     |                           |
|                  | Remove on an entry another waits on;  |                           |
|                  | of a suggestion, who waits for it     |                           |
+------------------+---------------------------------------+---------------------------+

.. mermaid::

   flowchart TD
       E[a queued entry with waits_on] --> D{each dependency}
       D -->|entry done, nothing left| M[met]
       D -->|entry queued or started| P[pending]
       D -->|entry failed| R{a retry minted after it}
       R -->|yes| D
       R -->|no| N[never: failed with no retry left]
       D -->|entry done, carriers named| C[each carrier, followed]
       C --> D
       D -->|entry gone| N2[never: removed]
       D -->|item in a delivered state| M
       D -->|item open| P
       D -->|item closed otherwise, or none| N3[never]
       M --> S{all met?}
       P --> L{in a loop, or waits into one?}
       L -->|yes| H[held: nothing below it starts; one notice, a card]
       L -->|no| O{only lower queued entries can meet it?}
       O -->|yes| U[the first runnable of them starts out of rank, said]
       O -->|no: outside work| W[passed over and said; the next entry runs]
       S -->|yes| G[starts like any entry, under the limits]
       N --> X[marked failed with its reason: one notice]
       N2 --> X
       N3 --> X

**What finishes a dependency** (:need:`DEC_ADR_027_D64`,
:need:`DEC_ADR_027_D66`). An entry is finished when it is ``done`` with
nothing left; a failed one is followed to the newest retry of the same work
minted after it, and a done one whose session left a remainder to its
carriers, read from the done reason whose form ``core/queue`` owns. A work
item is finished in a state its machine marks ``delivered`` (an idea's
``done``; a bug's ``fixed``, ``verified``, ``closed``), or the states
``oracle.chain.delivered_states`` names. ``read_inputs`` reads every item's
standing once (``core/queue.item_standings``), and ``decide`` judges each
queued entry against it with ``core/queue.waiting``, pure.

**Passed over, not a barrier** (:need:`DEC_ADR_027_D63`). A waiting entry is
skipped as a propose entry is, so the first queued entry behind it that waits
on nothing runs; with every queued entry waiting, the backlog fallback is
consulted. Waiting is silent: ``oracle next`` names it in its reasons and
``oracle chain status`` lists it, and no notice is sent. Once the last
dependency is finished the entry is the head again and starts on the next
tick under the usual limits.

**A loop holds the chain** (:ref:`ruling 25 <adr-027-ruling-25>`,
:ref:`ADR-038 ruling 14 <adr-038-ruling-14>`, :need:`DEC_ADR_027_D79`,
:need:`DEC_ADR_038_D11` to :need:`DEC_ADR_038_D14`). A wait follows a done
entry to its carriers and a failed one to its retry, so those are links of
the dependency graph as ``waits_on`` is: "Q1 → Q2 carried by Q3 → Q1" is a
cycle. A loop holds when two or more of its links are waits (a wait that
comes back to its own entry through carriers alone is met). ``chain.walk``,
the one walk in rank that ``decide``, ``successor`` and ``by_hand`` share,
replaces "passed over" for a waiting entry with three answers. In a loop, or
waiting into one: the verdict is ``held`` and nothing below it is chosen;
the hand-over keeps its window as for any withheld start, the step says the
hold in one notice per loop, and the phone shows a Needs-you card naming the
entries, the loop and the edge to drop. It is not a pause: once the queue is
mended the next decision chooses the head. Waiting only on lower queued
entries: the first runnable of them starts out of rank (``core/queue.needs_of``),
and the verdict says for whom. Waiting on outside work (a started entry, an
open item): passed over as before. Every entry above the chosen one is said
with why it was skipped, in the verdict's reasons and, as ``note``, at the
end of the successor's first prompt; ``session start`` for an entry the walk
would not choose warns.

**Can never finish** (:need:`DEC_ADR_027_D78`, superseding
:need:`DEC_ADR_027_D65`). A dependency that is failed with no retry left,
removed, or an item closed in a state that does not deliver it, strands its
entry: ``decide`` names it in ``stranded``, the step has the hands' ``strand``
mark it ``failed`` with the reason, and says so in one notice. The chain is
not paused, and a work item the entry names stays on the backlog.

**Written once, checked first** (:need:`DEC_ADR_027_D67`,
:need:`DEC_ADR_027_D68`). ``queue add --waits-on`` and ``queue wait-on``
refuse an unknown entry, an item that does not exist, a label, the entry
itself, a cycle and a dependency already stranded, writing nothing; a range
is stored expanded and an entry whose ref is a work item as the item. An
entry a queued entry waits on is not removed, by hand, from the phone or by
the mirror. A suggestion can be dismissed all the same (:need:`DEC_ADR_045_B287`): what waits for it is let go in
the same edit. Ruling 9's retry carries the waits of the work it retries.
Since :ref:`ruling 25 <adr-027-ruling-25>` (:need:`DEC_ADR_027_D80`,
:need:`DEC_ADR_027_D81`) the cycle is ``core/queue.loop_through`` over every
link, a ``queue add --retry-of`` whose retry closes a loop is refused too,
and ``carrier_problems`` refuses a carrier that closes one, so ``session
brief left --carried-by`` and the merge gate ``session.brief_accounted``
refuse it; each refusal names the loop and the wait to drop. A loop already
on the queue is flagged on each entry in it by ``queue list`` and the phone.

Tasks side by side (accepted, not built)
========================================

One task at a time stays the normal way. For a batch the user switches on, the chain would
start every entry that waits on nothing and whose declared parts no running task holds, up
to a limit, while the Mac has room (:need:`DEC_ADR_046_D4` to :need:`DEC_ADR_046_D7`). What
changes on this page's ground:

- **The ledger** follows a list of starts, each bound, reopened, settled and failed on its
  own; a project with no batch has a list of one (:need:`DEC_ADR_046_D8`).
- **The choice** is ``oracle/batch``'s, beside ``chain.successor``: it walks the queue in
  its order and says of each entry passed over why (:need:`DEC_ADR_046_D5`).
- **What an entry changes** is said when it is queued, or later with ``invariant queue parts``.
  This much is built (:need:`DEC_ADR_046_I3`); nothing acts on it yet.
- **An entry that has not said its files** keeps its place: it looks first and says them, then
  is kept or put back. One that cannot say runs by itself, at its place
  (:need:`DEC_ADR_046_D5`, :need:`DEC_ADR_046_D22`). Saying them is built, starting the look is not
  (:doc:`look-first`).
- **A file two of them need** is changed by the first for both. This is built
  (:doc:`/architecture/functions/a-file-two-tasks-need`); only a batch brings it into play.
- **A place none of them can take** is filled from the backlog while some of them work
  (:need:`DEC_ADR_046_D22`).
- **A finished session** fills its own place, the step the others, one start a minute and
  each after a look at the Mac's load and memory (:need:`DEC_ADR_046_D7`,
  :need:`DEC_ADR_046_D19`). The look is built, ``hosts/machine`` with ``core/room``; nothing asks
  it yet.
- **Heavy runs** wait for each other, in a batch or not. This is built
  (:doc:`/architecture/functions/heavy-runs`).
- **Landings** go one after the other, in a batch or not. This is built
  (:doc:`/architecture/functions/one-landing-at-a-time`).
- **A session that asks or is stuck** keeps its place and its parts, and the others go on
  (:need:`DEC_ADR_046_D6`).
- **The present page** draws its card once per running task and gets no switch; that comes
  with the new app (:need:`DEC_ADR_046_D21`).

.. mermaid::

   sequenceDiagram
       actor U as You
       participant L as The ledger
       participant S as The step
       participant A as Task A
       participant B as Task B
       U->>L: switch on: these entries, up to 4
       S->>L: reserve the first that can run
       S->>A: open its window
       S->>L: a minute later, the next one whose parts are free
       S->>B: open its window
       A->>L: landed, settle my entry, what next?
       L-->>A: the next entry, or nothing while others run
       A->>A: starts it, or just ends
       B->>L: landed, the last one: the batch is over

Tasks side by side for a batch (ADR-046, accepted, not built)
-------------------------------------------------------------

:need:`DEC_ADR_046` lets a project's queue run several entries at once for a batch the
user switches on. ``core/parts``, ``core/numbers``, ``core/heavyturn``, ``core/room``, ``hosts/machine``,
``core/landingturn``, ``domains/landing``, ``core/sharing``, ``domains/sharing``, ``domains/telling``,
``domains/patches`` and ``domains/looks`` are built. It would add ``oracle/batch`` (Frameworks & Drivers). The drawing, the arrows and the
patterns are in :need:`DEC_ADR_046_D20`. The increment that builds a module adds its
component here.

What tasks side by side would keep (ADR-046, accepted, not built)
-----------------------------------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - File
     - Holds
   * - ``oracle/chain.json``, in the oracle home
     - ``batch``, and the last ten in ``batches`` (:need:`DEC_ADR_046_D4`); its lists are
       built (above)
   * - ``numbers.json`` in the project's state root (a store record's in its store)
     - the last number given of each kind (:need:`DEC_ADR_046_D11`, built)
   * - ``sharing.json`` and ``sharing/<id>.patch`` in the state root
     - who holds which file, who lands after whom, and the patches between tasks
       (:need:`DEC_ADR_046_D13` to :need:`DEC_ADR_046_D15`, built)
   * - ``landing.json`` in the state root
     - whose turn it is to land, and the line (:need:`DEC_ADR_046_D16`, built)
   * - ``heavy-turn/`` in invariant's folder on this machine
     - the one heavy run and who waits (:need:`DEC_ADR_046_D18`, built)

All are machine-local and never committed. A queue entry has ``parts`` and ``looked``
(:need:`DEC_ADR_046_D2`, built). ``isolated`` has the entry gate ``session.parts_declared``, which
holds only a task that has yet to say which files it changes (:need:`DEC_ADR_046_D22`, built).

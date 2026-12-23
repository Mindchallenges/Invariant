A task that says its files first
================================

.. func:: A task that says its files first
   :id: FUNC_LOOK_FIRST
   :decided_by: DEC_ADR_046_D22, DEC_ADR_046_I7

   In a batch, a task that has not said which files it changes looks first, at its place on the queue. It
   says them once, and is kept, put back or runs by itself.

``invariant session parts`` and what holds a looking session back are built. What starts a look in its
turn is not (:doc:`side-by-side`).

.. mermaid::

   flowchart TD
       START(["The task's own session, in its own window. No worktree, no plan, no change yet"])
       SAYS["invariant session parts, once"]
       ABOVE{"Does a look above it still have to answer?"}
       WAIT["Waits; run again after its minutes. After 15 minutes the one above is late and not waited for"]
       KNOWN{"Did it name its files?"}
       FREE{"Is each of them free?"}
       KEEP(["Keep: it holds them, makes its worktree and builds"])
       BACK(["Put back: its files are kept for it, the session ends, its entry is queued at its place"])
       WORKS{"Does another task of the queue work?"}
       ALONE(["By itself: it goes on, and says its files when it knows them"])
       START --> SAYS --> ABOVE
       ABOVE -- yes --> WAIT --> ABOVE
       ABOVE -- no --> KNOWN
       KNOWN -- yes --> FREE
       KNOWN -- "no: --unknown" --> WORKS
       FREE -- yes --> KEEP
       FREE -- "no: which, and whose" --> BACK
       WORKS -- no --> ALONE
       WORKS -- yes --> BACK

- **Free** is a part that no running task holds, that no session has changed, and that is not kept for
  an entry above it. While an entry above runs by itself, or waits to, nothing is free.
- **The queue's order decides,** not who answers first: of two that name one free file the upper one is
  kept. One that looks but asks, is stuck, or has lost its window is not waited for.
- **Nothing is changed before the answer.** ``session.parts_declared`` is asked before ``session
  isolate`` makes a worktree, and an edit without one is refused as ever.
- **Put back** is a yield (:need:`DEC_ADR_027_D73`): the session did nothing, so its entry is queued
  again where it stands, with its parts. The next time it starts without a look.
- **Said once.** A second time is refused, but for a task that runs by itself. That one takes what is
  free and is told to ask for the rest (:doc:`/architecture/functions/a-file-two-tasks-need`).
- **Outside a batch** the command writes the parts on the session's entry and holds nothing.

**The same write.** The entry on the queue and the holding in ``sharing.json`` are written under both
locks, the entry first. A process that dies in between leaves parts on the entry, which hold nothing, and
a look that is still open.

The parts: :doc:`/architecture/components/domains/looks`,
:doc:`/architecture/components/core/sharing`,
:doc:`/architecture/components/cli/session-parts`.

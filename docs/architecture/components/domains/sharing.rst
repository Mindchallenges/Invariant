``domains/sharing``
===================

.. comp:: ``domains/sharing``
   :id: COMP_DOMAINS_SHARING
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D13, DEC_ADR_046_D15, DEC_ADR_046_I7
   :uses: COMP_CORE_SHARING, COMP_CORE_QUEUE, COMP_CORE_PARTS, COMP_CORE_GIT, COMP_CORE_STORE, COMP_DOMAINS_TELLING, COMP_DOMAINS_LANDING, COMP_DOMAINS_SESSION

   **Owns:** ``sharing.json`` as a file: its lock, every write of it, and what each caller gets of it.
   The guard's look with the note of a first change; what a start, a tick of the step and the end of a
   batch write; which session took up which entry; when a side is told, and the note that it was; whom a
   session lands after.

   **Never does:** judge (``core/sharing``); word what a side is told (``domains/telling``); make or put in a patch (``domains/patches``); answer a look
   (``domains/looks``); write the queue or a session; know a host.

- A *Mediator* (``patterns.rst#gof.mediator``): two tasks never speak to each other, each speaks to it.
- **One route to a write,** ``changing``: the lock, the record settled, the change, the save if something
  changed. Nothing runs in it but reads of the session records. No other lock is taken in it.
- **With no batch** every method answers from the absence of the file and writes nothing.
- **The step's hand.** The command line gives the chain step a function from a project to this domain, or
  to nothing where no batch is on; ``oracle/chainstep`` declares what it asks of it
  (``SharedFiles``, and ``TypedLine`` for a line to type). ``switch_on``, ``keep`` and ``close`` are for the increment that starts a batch.
- **Handed in** (``patterns.rst#enterprise.dependency-injection``): the session domain, the project's
  common files, what a host can say of a window, the clock, and how long to wait for the lock. A session
  that asked the user counts as waiting until its window is at work again. A hook
  waits as briefly as for a session's record.

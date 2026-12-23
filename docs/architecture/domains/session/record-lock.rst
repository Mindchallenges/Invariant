The session record's lock
=========================

.. dom:: The session record's lock
   :id: DOM_SESSION_RECORD_LOCK

   What keeps one session's record whole while several processes write it.
   ``domains/session`` keeps it, with the lock ``core/store`` names and holds.

One session is many writers: parallel hooks, the commands an agent and a person
run, and the detached hand-over. So every read-modify-write of
``sessions/<sid>.json`` holds the record's lock across its load and its save
(BUG_108, :need:`DEC_ADR_046_B108`), as every one of the pipeline record's does
(:doc:`/architecture/domains/pipeline/record`). There is one route, ``_changing``: it
takes the lock, reads the record, hands it over to be changed, and saves it if
it did change. ``start`` is the one other writer, since it has no record to read:
it looks again under the lock that the id is still free. Nothing outside
``domains/session`` writes the record, and a test scans for a writer that does.
Reads take no lock, because a write is atomic.

.. mermaid::

   sequenceDiagram
       participant W as a writer
       participant R as sessions/SID.json
       participant L as locks/sessions/SID.lock
       opt it has something slow to ask
           W->>R: read, no lock (seen)
           W->>W: gates, git, usage, privacy, the docs lease
       end
       W->>L: take, at most the caller's wait
       W->>R: read again
       alt what it was decided on still holds
           W->>R: change, save
       else it does not
           W->>W: decide again, or say so and write nothing
       end
       W->>L: release
       W->>W: the registry, and the docs units a landing frees (their spans: a second round, never a failure)

Rules
-----

- **What decides is read under the lock too,** not only what is written. A
  refusal, a spent grant, a claimed note, the first edit, a final landing with
  nothing open: each is asked of the record as the lock shows it, so of two
  writers that both wanted the last one, one gets it and the other is told.
- **Nothing slow runs under it.** Gates, the project's steps, git, a usage
  reading, the privacy check of a note, the docs lease and every wait come before
  the lock or after it. It is held for one load, one change and one save.
- **A write that changes nothing writes nothing,** and where a hook calls it on
  most tool calls it asks a plain read first and takes no lock at all
  (``consume_override`` with no grant held, ``docs_access`` with no span to open or
  close, an edit that is not the first, a landing already written).
- **A transition judges first and commits only what it judged.** ``_advance``
  reads the record, asks the edge and the gates, takes the lock, reads again, and
  walks the edge only if the record is the one it judged. Anything else sends the
  whole decision round again, at most ``ADVANCE_ATTEMPTS`` (5) times, and then it
  is refused with nothing written. ``teardown`` is the exception: its gates were
  asked before the worktree was removed and cannot be asked again, so there only
  the edge is asked anew, and whether a deliverable is open is read under the lock.
- **The docs units are freed after the save, not before it.** Landing, teardown
  and abandoning free them, so a transition that is sent round or refused has
  freed nothing.
- **What the docs lease did to a session is kept by the lease until the session's
  record has it.** The lease is one record and the session's another, so one of
  the two writes comes second, after a step that is done. The write that closes a
  span therefore leaves a note in the lease record (``owed``,
  :doc:`/architecture/system/where-things-are-kept`), and
  the session's record is then brought level: the notes are entered, a unit the
  lease holds gets its span, and the notes are struck out. A note entered twice
  changes nothing. If the session's record is busy, or the process dies in between,
  the note waits: the session's next docs command or governed tool call enters it,
  and so does the next docs command of any other session of the store, for one that
  has ended. So no span stays open for good, and no finished step is called failed.
- **One lock at a time.** No writer holds this lock while it takes another: the
  registry, the docs lease, the pipeline's, or another session's (a takeover writes
  the previous holder's record under that record's own lock, after its own).

When the lock cannot be had
---------------------------

The waits are the pipeline record's: a command
waits the store's 10 seconds, a hook ``HOOK_LOCK_SECONDS`` (2 seconds), set through
``Context`` for both domains. The lock is held for milliseconds, so this is a
process that stopped while holding it. One rule holds for every command: a step
that is done is never reported as failed, and one that is reported as failed can
be run again or names the command that finishes it. A signed grant is the one that
costs more: its signature is spent by then, so it is signed again.

+-----------------------------+-----------------------+----------------------+
| Writer                      | Who calls it          | On a timeout         |
+=============================+=======================+======================+
| a command's first write     | A command             | Exit 3 and the       |
|                             |                       | store's message; the |
|                             |                       | record is untouched; |
|                             |                       | run it again         |
+-----------------------------+-----------------------+----------------------+
| the first write after git   | ``session merge``,    | The same. Run again, |
| has moved                   | ``session push``,     | the command finds    |
|                             | ``session teardown``  | git already there    |
|                             |                       | and records it.      |
|                             |                       | ``record_push``      |
|                             |                       | writes the state and |
|                             |                       | the count in one     |
|                             |                       | save                 |
+-----------------------------+-----------------------+----------------------+
| ``isolate``                 | ``session isolate``   | The same, after the  |
|                             |                       | worktree and branch  |
|                             |                       | it had just made are |
|                             |                       | taken back           |
+-----------------------------+-----------------------+----------------------+
| the spans, after a          | ``session merge``,    | The command          |
| transition is saved or the  | ``teardown``,         | succeeds. The lease  |
| lease has changed           | ``transition``,       | keeps what it owes   |
|                             | ``docs lock``,        | the record, and a    |
|                             | ``docs unlock``       | ``docs`` command     |
|                             |                       | says so              |
+-----------------------------+-----------------------+----------------------+
| the registry's line, the    | The same commands,    | The command          |
| note of a store pull, the   | ``start``,            | succeeds. The line,  |
| date a move was finished    | ``resume``            | note or date is left |
|                             |                       | as it was            |
+-----------------------------+-----------------------+----------------------+
| the spending of a guideline | ``pipeline advance``, | The advance stands.  |
| grant                       | after the advance     | The grant is still   |
|                             |                       | held, and the        |
|                             |                       | command says so and  |
|                             |                       | how to withdraw it   |
+-----------------------------+-----------------------+----------------------+
| the abandoning of a yielded | ``oracle chain        | Exit 3, naming the   |
| session                     | yield``, after the    | command that         |
|                             | start was yielded     | abandons it          |
+-----------------------------+-----------------------+----------------------+
| ``adopt_host_session``      | Hook, after ``session | The window is told   |
|                             | start`` or ``resume`` | it is not bound, and |
|                             |                       | with which command   |
|                             |                       | to bind it           |
+-----------------------------+-----------------------+----------------------+
| ``adopt_host_session``,     | Hook, after an edit   | Absorbed. The next   |
| ``advance_on_edit``         |                       | edit asks again      |
+-----------------------------+-----------------------+----------------------+
| ``consume_override``        | Hook, where a rule    | The grant is not     |
|                             | stops a call          | spent, so the        |
|                             |                       | verdict stands and   |
|                             |                       | the call is refused  |
|                             |                       | as without a grant;  |
|                             |                       | the grant is there   |
|                             |                       | for the next call    |
+-----------------------------+-----------------------+----------------------+
| ``docs_access``             | Hook, in a store      | Absorbed. The unit   |
|                             | project               | is held; its span    |
|                             |                       | opens at the next    |
|                             |                       | governed call        |
+-----------------------------+-----------------------+----------------------+
| ``claim_handoff``,          | Hook                  | Absorbed. The note   |
| ``record_landing_carrier``, |                       | goes on being        |
| ``end_host_session``        |                       | offered, the carrier |
|                             |                       | stays unknown, the   |
|                             |                       | session still reads  |
|                             |                       | as bound             |
+-----------------------------+-----------------------+----------------------+
| ``record_landing_outcome``  | The hand-over         | Said in its log; the |
|                             |                       | outcome stays open   |
+-----------------------------+-----------------------+----------------------+

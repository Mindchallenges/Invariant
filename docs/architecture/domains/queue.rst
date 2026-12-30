The queue
=========

Not an FSM (:need:`ADR-027 <DEC_ADR_027>` D2, :need:`DEC_ADR_027_D10`). The
queue is a committed record, so it holds no clock time; ``domains/queue``
writes it through ``core/queue`` and the oracle only reads it (D9).

.. code:: json

   {"version": 1, "next": 4,
    "entries": [{"id": "Q2", "ref": "IDEA_057", "added_by": "user",
                 "state": "queued", "brief": "<the next session's first prompt>"},
                {"id": "Q3", "ref": "ADR-027 inc 2", "added_by": "fff0573d",
                 "state": "started", "session": "<the session it started>"},
                {"id": "Q4", "ref": "BUG_9", "added_by": "<session>", "state": "queued",
                 "mode": "propose"},
                {"id": "Q6", "ref": "triage Q5", "added_by": "oracle", "state": "queued",
                 "triage_of": "Q5", "brief": "<the triage prompt, filled>"},
                {"id": "Q7", "ref": "IDEA_8", "added_by": "oracle", "state": "queued",
                 "retry_of": "Q5"},
                {"id": "Q8", "ref": "ADR-029 inc 1", "added_by": "user", "state": "queued",
                 "serves": "IDEA_60"},
                {"id": "Q9", "ref": "BUG_12", "added_by": "backlog", "state": "queued",
                 "blind": 1},
                {"id": "Q10", "ref": "<a follow-up label>", "added_by": "<session>",
                 "state": "queued", "rank": {"tier": 2, "priority": "high"},
                 "placed": "rank", "serves": "IDEA_8"},
                {"id": "Q11", "ref": "<the session's name>", "added_by": "<session>",
                 "state": "done", "resumes": "<session id>",
                 "brief": "<the continuation prompt>"},
                {"id": "Q12", "ref": "IDEA_87", "added_by": "<session>",
                 "state": "queued", "model": "<the host's model text>",
                 "effort": "<one of the host's levels>",
                 "signed": {"by": "<signer>", "request": "<request id>",
                            "record": {"id": "sr-<request id>", "...": "ADR-037 D5's record"}}},
                {"id": "Q13", "ref": "BUG_14", "added_by": "<session>", "state": "queued",
                 "parts": ["src/app/store.py", "src/app/reports/", "thing:simulator"]},
                {"id": "Q14", "ref": "<a label>", "added_by": "user", "state": "queued",
                 "looked": "<why nobody can say what it changes>"},
                {"id": "Q15", "ref": "Sort your notes", "added_by": "oracle",
                 "state": "queued", "parts": ["thing:notes"],
                 "brief": "<the first prompt of a sorting>"},
                {"id": "Q16", "ref": "IDEA_9", "added_by": "backlog", "state": "queued",
                 "placed": "hand"},
                {"id": "Q17", "ref": "Send the invoice again", "added_by": "user",
                 "state": "queued", "words": true, "brief": "<the user's own words>",
                 "methodology": "chore", "confirmed": {"by": "<the user's name>"}},
                {"id": "Q18", "ref": "Warn before a rate changes", "added_by": "<session>",
                 "state": "queued", "mode": "propose", "put_off": "2027-01-07"}],
    "mirrored": ["BUG_12"], "dismissed": ["IDEA_11"]}

``triage_of`` and ``retry_of`` are written no more since ADR-038 increment 1
(ruling 5, :need:`DEC_ADR_038_D3`) and read on the entries already there;
``invariant queue prune --triage`` removes the triage ones. ``resumes``
(ADR-038 D5) marks a session's continuation, a launch vehicle the hand-over
adds at the head and marks done once the resumed session is bound to its new
window. ``model`` and ``effort`` name what the entry's window runs on, each unset
for the project's own, and ``signed`` is the user's signature on both
(:need:`DEC_ADR_037_D23`, :need:`DEC_ADR_045_I18B`): the signer, the request
and the full signed record, which the launch verifies. It is there for a model at or
above the user's minimum model, and for whatever was signed because it is bigger than
the project's own.

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Order is position**            | The list is the queue; ``move``  |
|                                  | and ``add --at`` place an entry, |
|                                  | counting from 1.                 |
+----------------------------------+----------------------------------+
| **Ids are never reused**         | ``next`` mints ``Q<n>`` and only |
|                                  | grows (a file whose entries name |
|                                  | a higher number raises it), so a |
|                                  | removed entry's id never names   |
|                                  | another piece of work.           |
+----------------------------------+----------------------------------+
| **One open entry per ref**       | A ``ref`` a ``queued`` or        |
|                                  | ``started`` entry holds is       |
|                                  | refused, so one piece of work is |
|                                  | not started twice.               |
+----------------------------------+----------------------------------+
| **States**                       | ``queued``, ``started`` (with    |
|                                  | ``session``), ``done``,          |
|                                  | ``failed`` (with ``reason``);    |
|                                  | only ``queued`` is the head.     |
|                                  | Increment 1 wrote ``queued``     |
|                                  | only; the chain step writes the  |
|                                  | rest, through the CLI.           |
+----------------------------------+----------------------------------+
| **An entry's own mode**          | ``mode: propose`` is offered and |
|                                  | never started on its own; the    |
|                                  | first entry of no mode behind it |
|                                  | runs. ``triage_of`` names the    |
|                                  | failed entry a triage looks at,  |
|                                  | ``retry_of`` the first entry of  |
|                                  | the work a retry tries again     |
|                                  | (ADR-027 ruling 9). All three    |
|                                  | are left out while unset, and an |
|                                  | older build keeps them, BUG_061. |
+----------------------------------+----------------------------------+
| **The backlog mirror**           | An entry ``added_by: backlog``   |
| (increment 5)                    | was written by                   |
|                                  | ``domains/queue.mirror``         |
|                                  | (:need:`DEC_ADR_027_D44`);       |
|                                  | ``mirrored`` names the items it  |
|                                  | added in their current open      |
|                                  | spell, so one the user removed   |
|                                  | stays off. ``serves`` names the  |
|                                  | item an entry serves, which the  |
|                                  | mirror then skips; ``blind``     |
|                                  | counts the reproduce-first runs  |
|                                  | that recorded nothing. All are   |
|                                  | left out while unset.            |
+----------------------------------+----------------------------------+
| **An entry's increment**         | ``increment`` names the decision |
| (ADR-031 increment 7)            | record's increment the entry     |
|                                  | carries, ``<record id>#<inc>``   |
|                                  | (:need:`DEC_ADR_031_D20`), which |
|                                  | ``docs.increments_carried``      |
|                                  | reads. Left out while unset.     |
+----------------------------------+----------------------------------+
| **A session's entry by rank**    | ``queue add`` from a session,    |
| (ADR-031 increment 3)            | with no ``--at``, goes before    |
|                                  | the first queued ranked entry    |
|                                  | (``added_by: backlog``, or       |
|                                  | ``placed: rank``) that ranks     |
|                                  | after it, else at the end, and   |
|                                  | is marked ``placed: rank``;      |
|                                  | ``rank`` keeps the tier and      |
|                                  | priority it was placed by. The   |
|                                  | mirror ranks around it. A label  |
|                                  | compares by priority and tier    |
|                                  | only and a newcomer goes behind  |
|                                  | on a tie (:need:`DEC_ADR_031_I3`)|
+----------------------------------+----------------------------------+
| **An entry moved up by hand**    | ``queue move`` marks it          |
| (ADR-045 increment 24)           | ``placed: hand``, and no new     |
|                                  | item is put before it. One moved |
|                                  | down loses the mark: it is       |
|                                  | ranked as before                 |
|                                  | (:need:`DEC_ADR_045_I24B`).      |
+----------------------------------+----------------------------------+
| **The sorting of notes**         | One open entry a project, its    |
| (ADR-045 increment 24)           | ``ref`` "Sort your notes", added |
|                                  | by the oracle before the first   |
|                                  | queued entry                     |
|                                  | (:need:`DEC_ADR_045_I24B`).      |
+----------------------------------+----------------------------------+
| **An entry's model** (ADR-037    | ``model`` is the host's own text |
| increment 7)                     | for the model the entry's window |
|                                  | runs on; unset, the window takes |
|                                  | ``host.window_model``. At or     |
|                                  | above the user's minimum model   |
|                                  | it is written only with          |
|                                  | ``signed`` (the signer, the      |
|                                  | request and the signed record),  |
|                                  | and a launch uses it             |
|                                  | only when that record verifies   |
|                                  | for this entry and no other      |
|                                  | carries it                       |
|                                  | (:need:`DEC_ADR_037_D26`). Both  |
|                                  | are left out while unset, and an |
|                                  | older build keeps them, BUG_061. |
+----------------------------------+----------------------------------+
| **An entry's effort** (ADR-045   | ``effort`` is one of the host's  |
| increment 18)                    | own levels; unset, the window    |
|                                  | takes ``host.window_effort``. No |
|                                  | line asks for a signature on it  |
|                                  | alone, but the oracle has what   |
|                                  | is bigger than the project's own |
|                                  | signed. An entry that carries a  |
|                                  | signature is held to it, below   |
|                                  | the line too: its model and its  |
|                                  | effort must be the signed ones.  |
|                                  | Where that does not hold, or the |
|                                  | host does not know the effort,   |
|                                  | both are the project's and one   |
|                                  | notice for each window opened    |
|                                  | says why                         |
|                                  | (:need:`DEC_ADR_045_I18B`).      |
+----------------------------------+----------------------------------+
| **An entry's route** (ADR-045    | ``methodology`` is the route its |
| increment 26)                    | pipeline runs on, one the        |
|                                  | project can load; unset, it is   |
|                                  | ``methodology.pipeline``. One    |
|                                  | with fewer checkpoints than that |
|                                  | is there only with the user's    |
|                                  | yes: ``signed``, whose record    |
|                                  | then names the route, or         |
|                                  | ``confirmed: {"by"}``, a yes     |
|                                  | typed at the Mac. A retry's and  |
|                                  | a continuation's ``confirmed``   |
|                                  | also has ``of``, the entry whose |
|                                  | yes it is, and holds while that  |
|                                  | one's does. Where none holds the |
|                                  | task takes the project's own,    |
|                                  | and a notice says why. Left out  |
|                                  | while unset; an older build      |
|                                  | keeps them, BUG_061              |
|                                  | (:need:`DEC_ADR_045_I26C`).      |
+----------------------------------+----------------------------------+
| **The user's own words**         | ``words: true`` says that the    |
| (ADR-045 increment 26)           | ``brief`` is what the user typed,|
|                                  | line breaks and all. The first   |
|                                  | prompt is then the project's     |
|                                  | own, which tells the agent to    |
|                                  | begin as a task, with these      |
|                                  | words after it. Lists show their |
|                                  | first line                       |
|                                  | (:need:`DEC_ADR_045_I26C`).      |
+----------------------------------+----------------------------------+
| **What an entry changes**        | ``parts`` lists what the work    |
| (ADR-046 increment 3)            | changes, as whoever queued it    |
|                                  | said; ``looked`` says why nobody |
|                                  | can. An entry has one of the     |
|                                  | two, or neither: nothing was     |
|                                  | said yet. Nothing acts on them   |
|                                  | before a batch does. Left out    |
|                                  | while unset; an older build      |
|                                  | keeps them, BUG_061              |
|                                  | (:need:`DEC_ADR_046_D2`).        |
+----------------------------------+----------------------------------+
| **A suggestion put off**         | ``put_off`` is the day it is     |
|                                  | counted again, as the user       |
|                                  | picked it, or ``open`` where it  |
|                                  | is put off until they look for   |
|                                  | it. It is no clock time: it says |
|                                  | nothing of when anything         |
|                                  | happened. It changes only how    |
|                                  | the entry is shown, never what   |
|                                  | starts, and goes when the entry  |
|                                  | is taken or started. Left out    |
|                                  | while unset; an older build      |
|                                  | keeps it, BUG_061                |
|                                  | (:need:`DEC_ADR_045_B287`).      |
+----------------------------------+----------------------------------+
| **Dismissed, not forgotten**     | A dismissed suggestion's work    |
|                                  | item is kept in ``dismissed``    |
|                                  | while it is open: neither the    |
|                                  | mirror nor the backlog's         |
|                                  | fallback takes it up. Adding it  |
|                                  | by its name takes it out. Left   |
|                                  | out while empty; an older build  |
|                                  | keeps it, BUG_061                |
|                                  | (:need:`DEC_ADR_045_B287`).      |
+----------------------------------+----------------------------------+
| **One queue per project**        | A repository queue is the main   |
|                                  | checkout's, whatever worktree    |
|                                  | writes it; it is the one the     |
|                                  | oracle reads.                    |
+----------------------------------+----------------------------------+
| **Locked, atomic, read whole**   | An edit holds the state root's   |
|                                  | ``locks/queue.lock`` and         |
|                                  | replaces the file atomically. A  |
|                                  | file that does not parse is      |
|                                  | refused naming what is wrong,    |
|                                  | never read in part. Unknown keys |
|                                  | survive (BUG_061).               |
+----------------------------------+----------------------------------+
| **Its home, asked under the      | Where the queue lives and what   |
| lock** (ADR-035 D7, increment 4) | commits its writes are asked     |
|                                  | once the lock is held, from the  |
|                                  | project as it stands then, not   |
|                                  | as the writer found it when it   |
|                                  | started: a writer that waited    |
|                                  | out a queue move's landing       |
|                                  | writes, and commits, in the new  |
|                                  | home.                            |
+----------------------------------+----------------------------------+

A queue move's landing
----------------------

``store migrate --to store --records queue`` (:need:`DEC_ADR_035_D10`)
starts a parked session whose branch sets ``records.queue: store`` and
deletes the queue file and the plan page. Until it lands the chain keeps
writing the main checkout's queue, so at the merge the store must receive
the queue as the main checkout holds it at that moment, history and working
bytes both, with no write falling in between. ``session merge`` therefore
carries the queue under ``locks/queue.lock``, the same lock every edit takes
(:need:`DEC_ADR_035_I4`):

.. mermaid::

   sequenceDiagram
       participant M as session merge
       participant L as locks/queue.lock
       participant R as main checkout
       participant S as data store
       participant W as a waiting writer
       M->>L: take (after the gates, before git runs)
       W-->>L: waits
       M->>S: 1. carry the history of the queue (and the page beside it) from the base
       M->>S: 2. write the working bytes where they differ, commit "Queue: carried over at the move"
       M->>S: 3. check digest, ids and states, next, mirrored, unknown keys
       M->>R: 4. discard the working changes to the two files
       M->>R: 5. fast-forward the base (the manifest now names the store)
       M->>L: 6. release
       L-->>W: taken: the home is asked now, the store's
       W->>S: write and commit there
       M->>S: the landing's page render, committed there

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **The move's session alone**     | The session's ``migrate`` names  |
|                                  | ``records`` and the marker names |
|                                  | the session with them. A records |
|                                  | move the marker does not name is |
|                                  | refused before git runs: the     |
|                                  | carry would not know where the   |
|                                  | move stands. ``--force`` passes  |
|                                  | gates, never the carry.          |
+----------------------------------+----------------------------------+
| **Undone, not half-done**        | A failure at steps 1 to 4 moves  |
|                                  | the store's branch, and its copy |
|                                  | of the two files, back to the    |
|                                  | commit before step 1, refuses    |
|                                  | the merge naming the step, and   |
|                                  | records no failed merge: the     |
|                                  | session stays where it was, for  |
|                                  | ``session merge`` again. Step 4  |
|                                  | stopping part way puts back the  |
|                                  | working bytes it held.           |
+----------------------------------+----------------------------------+
| **Idempotent**                   | The marker records how far the   |
|                                  | carry went (``carried``: the     |
|                                  | base's and the store's commits). |
|                                  | A failure at step 5 is any       |
|                                  | merge's, and the working bytes   |
|                                  | step 4 discarded go back into    |
|                                  | the main checkout, which the     |
|                                  | chain still reads; the next      |
|                                  | attempt                          |
|                                  | carries only the base's commits  |
|                                  | since, over an equal copy, so it |
|                                  | adds no commit where nothing     |
|                                  | changed.                         |
+----------------------------------+----------------------------------+
| **One home at a time**           | Nothing reads the store's copy   |
|                                  | until the fast-forward makes the |
|                                  | manifest name the store, and the |
|                                  | main checkout's copy is gone     |
|                                  | from then on; the lock spans the |
|                                  | switch, so no write lands in     |
|                                  | the old home after the carry.    |
+----------------------------------+----------------------------------+

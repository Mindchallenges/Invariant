The chain step
==============

**Amended by ADR-038 increment 2** (:need:`DEC_ADR_038_D7`): the step no
longer starts anything, fails a start on a timer, pauses on a report or nudges
a stall; "The oracle only keeps the queue" below says what it does now. What
follows is the step as ADR-027 built it, for reading the ledgers it left.

Every ``oracle watch`` tick, after the alerts, runs the chain step: it
follows the start it made in each project, decides what runs next and acts on
it. ``--no-chain`` opts a watcher out; each project's ``oracle.chain``
settings are the switch (:need:`DEC_ADR_027_D13`). A failed start is triaged,
not paused (:ref:`ruling 9 <adr-027-ruling-9>`); a work-free session set
aside yields its entry back to the queue, which is no failure
(:ref:`ruling 23 <adr-027-ruling-23>`).

+------------------+---------------------------------------+---------------------------+
| Module           | Owns                                  | Never does                |
+==================+=======================================+===========================+
| ``chainstep``    | ``ChainStep.step`` (follow, the       | Write a project's record; |
|                  | report pause, decide, reserve,        | open a window itself;     |
|                  | launch, triage), ``start_now``, the   | import ``hosts/``;        |
|                  | ledger ``oracle/chain.json``          | replace a ledger it       |
|                  | (``pause``, ``resume``, ``status``,   | cannot read               |
|                  | ``limits``), ``ChainHands``; the      |                           |
|                  | yield (``yield_start``) and a user's  |                           |
|                  | done (``drop_done``), ruling 23       |                           |
+------------------+---------------------------------------+---------------------------+
| ``chain``        | ``decide`` with the caps, the resume  | Read a clock; start       |
|                  | time and ``proposals``;               | anything                  |
|                  | ``read_inputs``, ``session_end``,     |                           |
|                  | ``work_free``, ``render_prompt``,     |                           |
|                  | ``label_for``, ``by_hand``            |                           |
|                  | (``on_failure`` until ADR-038)        |                           |
+------------------+---------------------------------------+---------------------------+
| CLI              | ``_chain_hands`` (a seam):            | Decide anything the step  |
|                  | ``start`` is ``_start_prepare`` and   | decides                   |
|                  | ``_start_launch``; ``begin``,         |                           |
|                  | ``mark``, ``fail`` are                |                           |
|                  | ``domains/queue``'s; ``oracle chain`` |                           |
|                  | status, pause, resume, start          |                           |
+------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant W as watcher tick
       participant S as chainstep
       participant L as oracle/chain.json (locks/chain.lock)
       participant C as oracle/chain
       participant H as ChainHands (the CLI)
       W->>S: step(assess document, now), after the alerts
       S->>L: lock, read (unreadable: do nothing, say so once)
       loop each project the tick read
           S->>S: follow the current start: bind, done, or failed
           Note over S,H: failed: H.fail marks it and one notice says why (ADR-038 ruling 5: no triage, no retry, no pause)
           Note over S,H: yielded (abandoned work-free): H.requeue puts the same entry back at its place; no triage
           S->>S: a blocked or needs-user report after the last resume: pause
           Note over S: paused, a start to follow, a live session or window: nothing more
           S->>C: read_inputs(root), decide(..., caps, resumed)
           S->>H: start auto: begin(entry) marks it started; reserve the slot
           S->>S: propose, or a cap that holds: one notice
       end
       S->>L: write, unlock
       S->>H: start(key, label, prompt, entry): start-session's launch on the entry's model, outside the lock
       S->>L: lock: running (name, pid), or failed and triaged
       S->>S: deliver the owed notices

**Following a start** (:need:`DEC_ADR_027_D15`). The start is bound to the
session row whose host was launched with its name, or has the pid the launch
returned. Once that session has ended, ``chain.session_end`` reads its record
through an inert store: torn down with no deliverable open is ``done``, and the
entry is marked so.

**The brief** (ADR-031 increment 7, :need:`DEC_ADR_031_D17`,
:need:`DEC_ADR_031_D18`). Every session a started entry names records its
account before its merge (``session brief met``, or ``session brief left
"<line>" --carried-by <id>...``; ``session.brief_accounted`` holds the merge
until it does). ``session_end`` reads it beside the plan: ``met``, or
``left`` naming carriers, is ``done``, and a ``left`` entry is marked done
with the reason "the rest is carried by ..."; no account, or ``left`` with no
carrier, is ``partial``. A partial end marks the entry failed and queues its
triage at the head with no retry, and the landed window is followed as a
done one's is. A reproduce-first start is routed by its item either way.

.. mermaid::

   flowchart LR
       END["session torn down, no deliverable open"] --> BRIEF{"brief"}
       BRIEF -- "met" --> DONE["entry done"]
       BRIEF -- "left, carried by Qn / ITEM" --> DONER["entry done, reason names the carriers"]
       BRIEF -- "none, or left with no carrier" --> PART["partial: entry failed, triage at the head, no retry"]

+------------------------------------------------+----------------------------------+
| A chained start fails when                     | Its reason on the entry          |
+================================================+==================================+
| the launch raises (no successor, one outside   | the launch failed (the launcher's|
| the main checkout, not macOS, no ``claude``)   | words stay in the ledger)        |
+------------------------------------------------+----------------------------------+
| the reservation's process is gone, or it is    | the launch was interrupted       |
| older than 120 s                               |                                  |
+------------------------------------------------+----------------------------------+
| no session is bound 10 minutes after the       | no invariant session was bound   |
| window appeared, and no host of the window was | 10 minutes after the window      |
| seen alive in that time (a window seen alive   | appeared                         |
| is followed unbound until it binds or closes,  |                                  |
| BUG_163)                                       |                                  |
+------------------------------------------------+----------------------------------+
| every host of the session (or the unbound      | the window closed without a      |
| window) is seen not alive, no other Claude     | teardown or a report             |
| window lives in the project, for 60 s; unknown |                                  |
| liveness never counts, a ``done`` report waits |                                  |
+------------------------------------------------+----------------------------------+
| the session ended torn down with a deliverable | the session was torn down with   |
| open, abandoned after it did work (a worktree, | deliverables open / abandoned /  |
| a branch, a plan or a file), or its record is  | cannot be found                  |
| gone                                           |                                  |
+------------------------------------------------+----------------------------------+
| the session ended torn down with no account of | the session landed part of its   |
| its brief, or a remainder nothing carries      | brief and nothing carries the    |
| (``partial``; triage, no retry)                | rest                             |
+------------------------------------------------+----------------------------------+

**Not a failure** (:ref:`ruling 23 <adr-027-ruling-23>`,
:need:`DEC_ADR_027_D73`). A session abandoned while still registered, with no
worktree, branch, plan or file (``chain.work_free``, read from the record
alone), yields. Its entry goes back ``queued`` at its own place
through ``ChainHands.requeue``, its ``retry_of``, ``triage_of`` and
``waits_on`` kept; nothing is marked failed, no triage is queued and no retry
is spent, a triage that yields pauses nothing, and the session is released.
The ledger's start records ``yielded`` (the daily cap still counts it), and
one quiet notice says the entry is back on the queue. A work-free session
whose window closed without its abandon is still "the window closed without
a teardown or a report".

.. mermaid::

   flowchart LR
       AB["session abandoned"] --> WF{"abandoned from registered, no worktree, branch, plan or files?"}
       WF -- "yes" --> Y["yielded: the entry back at its place, queued; no triage, no retry"]
       WF -- "no" --> F["failed: ruling 9's triage and one retry"]

**Ruling 9, withdrawn by ADR-038 ruling 5** (:need:`DEC_ADR_038_D3`,
:need:`DEC_ADR_038_I1`). Since ADR-038 increment 1 a failure marks the entry
``failed`` with its reason through ``ChainHands.fail``, sends one notice and
does nothing more: no triage, no retry, and no pause, since only the user
pauses (:ref:`ADR-038 ruling 8 <adr-038-ruling-8>`). The triage entries already on a
queue are removed by the user's ``invariant queue prune --triage``. What
follows is how ruling 9 worked until then, for reading the entries it left.

**Ruling 9** (:need:`DEC_ADR_027_D18`, :need:`DEC_ADR_027_D23`). A failure
marked the entry ``failed`` and, through ``ChainHands.fail``, queued in one
locked edit a retry of the same work at the head (``retry_of``; none when the
failed entry was already a retry) and the triage ``triage Qn`` in front of it
(``triage_of``), whose brief is ``oracle.chain.triage_prompt``. The triage
session files and reproduces the bug and judges: a severe bug's fix goes on
the queue as a proposal (``queue add --propose``) and the retry comes off; an
unsafe project gets ``session report --outcome needs-user``, which pauses;
otherwise the retry runs. A triage that fails pauses the chain, and so does a
triage the recorder cannot queue. The brief names only the failed entry, not
its retry's id (:need:`DEC_ADR_027_D77`): the retry is found from it when it
is needed (``core/queue.live_retry``), so ``queue remove --retry-of Qn``
takes it off after any edit of the queue, and ``queue add <ref> --retry-of
Qn`` puts one back with its link.

**What stops the chain:** since ADR-038 increment 2 only ``oracle chain
pause``, the user's (:ref:`ruling 8 <adr-038-ruling-8>`); a ``blocked`` or
``needs-user`` report raises the ``stuck`` status instead. Until then: a
``blocked`` or ``needs-user`` report made after
the last resume (the pause outlives the session), a failed triage, ``oracle
chain pause``, and nothing left to start. ``oracle chain resume`` lifts a
pause and retries nothing (:need:`DEC_ADR_027_D17`).

**The limits** (:need:`DEC_ADR_027_D16`). Since ADR-038 increment 2 the
step applies none of them: ``session next`` does (:need:`DEC_ADR_038_D4`).
A day's starts, counted by the
machine's local calendar day, against ``oracle.chain.daily_cap``; the
projects with a start to follow against the user config's
``chain.machine_cap``. Either turns an ``auto`` start into a ``wait``, said
once per cap and day. Since ADR-038 increment 1 both are off unless set
(:need:`DEC_ADR_038_D4`, :ref:`ruling 13 <adr-038-ruling-13>`): a null cap
holds nothing. A proposal is never held, and neither is ``oracle chain
start``.

**Proposals.** Only the user makes one (:need:`DEC_ADR_027_D78`): a backlog
item under ``oracle.chain.backlog: propose``, a start under
``oracle.chain.queue: propose``, and every queued entry of its own
``propose`` mode (``queue add --propose``, :need:`DEC_ADR_027_D20`) is said once, naming ``invariant
oracle chain start <project> [--entry Qn]``, unless it is put off (:need:`DEC_ADR_045_B287`). The first entry of no mode behind
a proposed one runs meanwhile.

**The start.** The window is ``oracle start-session``'s own, named
``<project>-<ref>`` (the ref cut to 40 characters), its first prompt the
entry's brief or ``oracle.chain.prompt`` (:need:`DEC_ADR_027_D19`). A backlog
start is recorded as an entry of its own (``added_by: oracle``). The window
binds only once it has run ``invariant session start`` itself, so each shipped
default (the start, triage and reproduce prompts) opens by telling it to run
``invariant session start`` (``{ref}-{entry}``, ``triage-{entry}``,
``reproduce-{ref}-{entry}``), ``session isolate --execute`` and ``session plan
add`` before the work (BUG_158, :need:`DEC_ADR_027_D62`). A brief, or a
project's own template, is sent as written: the engine adds no step to it, so
it carries the same step if its window is to bind from the start. One that is the
user's own words (``words``, :need:`DEC_ADR_045_I26C`) is the exception: the
project's prompt comes first, then the route that was picked for it, which the launch
puts in once it has seen that its yes holds, then the words as they were typed (:doc:`/architecture/functions/oracle-app/a-task-is-added`). A window
that has not bound is not failed for that while it is seen alive (BUG_163,
:need:`DEC_ADR_027_D72`): the first tick that sees one of its hosts alive
records ``seen_alive_epoch``, and the 10-minute bind timeout fails only a start
whose window was never seen alive in that time. A live unbound window, a brief
that interviews the user first for instance, is followed until it runs the
session start and binds, or closes; once closed it fails as "the window closed
without a teardown or a report", and its triage reads what the window left and
takes the retry off when the work is done. While open it holds the project's
one start slot, as any open Claude window there does.

**The ledger** (:need:`DEC_ADR_027_D14`) is described in
:doc:`state_model.md </architecture/state_model>`, "The chain ledger". One
that cannot be read halts the chain until it is mended; it is never replaced.

**Notices** (:need:`DEC_ADR_027_D21`) go through the watcher's notifier and
stay owed in the ledger until one is delivered.

The seams are ``_chain_hands`` and, under it, start-session's:
``_oracle_names_in_use``, ``_handoff_launcher`` and ``_handoff_successor``,
which the suite replaces, so a chained start in a test opens no window and
fails, and is triaged.

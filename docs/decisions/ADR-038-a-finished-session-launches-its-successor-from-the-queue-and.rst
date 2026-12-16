.. _adr-038:

ADR-038 — A finished session launches its successor from the queue and the oracle only manages the queue
========================================================================================================

.. dec:: A finished session launches its successor from the queue and the oracle only manages the queue
   :id: DEC_ADR_038
   :status: accepted
   :amends: DEC_ADR_027, DEC_ADR_031, DEC_ADR_005
   :affects: COMP_CLI_SESSION_NEXT, COMP_CLI_HOST_CLOSE, COMP_CMD_SESSION, COMP_CMD_QUEUE, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_DOMAINS_SESSION, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP

   - **Status:** Accepted (2026-12-03, :ref:`ruling 13 <adr-038-ruling-13>`).
     The rulings below are the user's, from a three-round interview the same
     day, in the session that builds this record. Increments 1 and 2 are
     built (:need:`DEC_ADR_038_I1`, :need:`DEC_ADR_038_I2`).
   - **Date:** 2026-12-03
   - **Backlog:** none; the user's ask in a hand-started session.
   - **Amends:** :ref:`ADR-027 <adr-027>` (the oracle decides and starts
     the next session): the oracle keeps the queue and stops starting
     successors; its caps, triage, retry and report pauses are withdrawn.
     :ref:`ADR-031 <adr-031>` (a finished session ends its own window): the
     window still ends itself, but only after it has seen its successor
     bound. :ref:`ADR-005 <adr-005>` (``session handoff``): its launch path
     is the one a finishing session uses again, now fed from the queue.
   - **Amended 2026-12-09 for BUG_191** by :need:`DEC_ADR_042_D10`: a
     failed entry is followed by the next runnable one, then the chain is
     left visibly idle.
   - **Amended 2026-12-09 for BUG_192** by :need:`DEC_ADR_042_D9`: a busy
     successor window that has not bound is told to bind and never ended.
   - **Amended 2026-12-09 for BUG_189** by :need:`DEC_ADR_042_D2`: once
     the successor is bound, the finished window's ``claude`` is ended for
     sure, SIGTERM then SIGKILL after ``oracle.chain.kill_after`` seconds.
   - **Amended 2026-12-11 for BUG_195** by :ref:`ruling 14
     <adr-038-ruling-14>` (:need:`DEC_ADR_038_D11` to
     :need:`DEC_ADR_038_D14`): an entry held by a loop above the one the
     hand-over would start stops the chain for the user; a wait only lower
     entries can meet starts that dependency out of rank; every skip is said.
   - **Amended 2026-12-22 for BUG_196** by :need:`DEC_ADR_038_D15` and
     :need:`DEC_ADR_038_D16`: the hand-over chooses over the queue as it
     will be once the finished session's own entry is settled.

Context
-------

ADR-027 gave the oracle the start of every next session: a finishing
session queued its successor and ended, and the watcher's chain step
launched the next entry once the project was free. ADR-031 made the
finished window end itself so the oracle saw the project free sooner.

In practice the oracle's launch is the step that fails. On 2026-12-03 the
invariant queue held Q244, Q250 and Q247 marked "the launch failed", each
with a triage entry at the head that failed the same way (Q251 to Q254),
and the chain had paused itself with "nobody is left to judge it". Dang's
chain was paused the same way. A launch made by a process that is not the
session's, after the session has gone, cannot be checked by anyone: when it
fails, the window that could have noticed is already closed.

The user asked (2026-12-03): "I want the orchestrator only manages the queue
itself and not execution of sessions. When I start the chain for a project,
one session should be started, and then these session should do its task
completely and till it's completely done and finished, and its work has been
delivered. Then it should ask the orchestrator, or check with the
orchestrator, or check the queue, and get the first item from the top of the
queue and run that as a next session, and then kills itself. ... the Claude
window should be closed, and the terminal as well has to be killed. But the
invariant session can stay alive if it needs to be managed on the next
session again for multi-session tasks. This is very important, that the
session must not close itself without confirming that the next session is
running. I want the queue to be able to run continuously."

Rulings
-------

.. _adr-038-ruling-1:

**Ruling 1 — the first start is the user's.** Starting the chain for a
project (``oracle chain start``, or the phone's button) launches one session,
the queue's top runnable entry. It is the only session the oracle launches on
the user's word.

.. _adr-038-ruling-2:

**Ruling 2 — the finished session launches its successor.** A session that
has landed completely (merged, torn down, its work delivered) takes the top
runnable entry from the queue and launches it as the next session.

.. _adr-038-ruling-3:

**Ruling 3 — it never closes before its successor is running.** "The session
must not close itself without confirming that the next session is running."
Running means the successor's window is open and its invariant session is
started and bound to its host. Only then does the finished session close its
Claude window and its terminal.

.. _adr-038-ruling-4:

**Ruling 4 — a successor that does not come up.** When the successor is not
bound within the wait (10 minutes), the finished session closes that window
and launches once more. If the second launch is not bound either, it marks
the entry failed with the reason, keeps its own window open and notifies the
user. No triage session is queued.

.. _adr-038-ruling-5:

**Ruling 5 — automatic triage is removed.** A failure no longer queues a
triage entry or a retry. It is marked failed with its reason and the user is
notified. The failed triage entries already on the queues are cleaned off.

.. _adr-038-ruling-6:

**Ruling 6 — a multi-session task continues first.** When the session's
increment is committed but its invariant session still has open
deliverables, its successor is its own continuation: an entry resuming the
same invariant session goes to the head of the queue and is launched; the new
window resumes that session (``session resume``) in the same worktree. The
invariant session stays alive across windows; only the Claude window and its
terminal close.

.. _adr-038-ruling-7:

**Ruling 7 — the limits a launch respects.** The finished session launches
nothing while the user has the project's chain paused, or while the weekly
plan usage is at or over the cap (95 %). The daily cap, the machine-wide cap
and the active-hours window are off by default (amended by :ref:`ruling 13
<adr-038-ruling-13>`). Withheld for any reason, the entry stays queued and
the session stays open (ruling 9).

.. _adr-038-ruling-8:

**Ruling 8 — only the user pauses.** In the user's words: "chain will only go
on pause state if I pause it ... invariant cannot pause it by itself and if
the session reports that it's blocked or it needs me, it doesn't mean that
the [chain is] paused. ... the moment that the blocker is resolved the chain can
go ahead ... you can mark it as stuck but it's not paused and stuck is not a
state. It's a status to report." (Dictated; "stuck" was
transcribed "stock".) A ``blocked`` or ``needs-user`` report marks
the session stuck, a status shown to the user. The chain stays running and
waits on that session, which, once its blocker is resolved, finishes and
launches its successor as any other.

.. _adr-038-ruling-9:

**Ruling 9 — an empty queue keeps the window.** "Stay open and notify so I
can prompt if I need. The goal is always have one session open on the
project." A landed session that finds nothing runnable on the queue (or is
withheld by ruling 7) keeps its window open and notifies the user.

.. _adr-038-ruling-10:

**Ruling 10 — a window the user typed into asks first.** "If I write into
the window it should confirm with me before closing." When the person typed
into the window after its landing, the session launches and confirms its
successor as usual, then asks in the window before closing it.

.. _adr-038-ruling-11:

**Ruling 11 — the oracle checks health, and acts on nothing.** "Oracle
should watch and monitor decisions and if it detects that a session is stuck
or running for many hours, let's say four hours, then it should send a
message to that session and ask if the session is still doing something and
all running tasks are working and nothing is stuck, like a health check."
After four hours with no landing, the oracle sends the session one
health-check message. If it gets no answer, or the answer says the session
is stuck, it notifies the user, and the chain waits. The oracle closes,
retries and launches nothing on its own here.

.. _adr-038-ruling-12:

**Ruling 12 — a crashed window is resumed.** "Oracle launches but it will try
to resume the crashed Claude window." When a session's window is gone
without a landing and without a successor (a crash, Terminal quit, a
reboot), the oracle opens a window that resumes that same Claude
conversation in the same place, so the session carries on where it stopped.

.. _adr-038-ruling-13:

**Ruling 13 — the plan is approved; the old caps stay, off** (the user,
2026-12-03). Asked to approve this record's plan, the user chose "Approve,
build both here": increments 1 and 2 are built in the session that wrote
it. The user kept D3's user-run triage cleanup and D8's message to the
waiting window, and on the old caps: "User still can use the old caps, but
I want them to be off for me. I don't want them to block me." The daily
cap, the machine cap and the active hours remain settings a user may set;
unset, they are off.

.. _adr-038-ruling-14:

**Ruling 14 — a held head stops the chain, and every skip is said
(2026-12-11).** Amends ruling 2 and D4, and :ref:`ADR-027 ruling 22
<adr-027-ruling-22>`'s "passed over, not a barrier" (ADR-027 D63), for
BUG_195. In a consuming project the queue's ranked head was held for good by
a loop through a carried-by link (:ref:`ADR-027 ruling 25
<adr-027-ruling-25>`), and the hand-over started the first runnable entry
instead: a backlog-added entry at position 71, which the user had ruled for
after the release. It started silently, and its window was told nothing of
the ranked work above it. The user's rulings of 2026-12-10 and 2026-12-11,
from an interview in the session that fixes it:

- **R1. Only a cycle stops the chain.** A cycle counts carried-by links as
  edges. When an entry ranked above the one the hand-over or the chain would
  start sits in such a cycle, the chain stops for the user instead of
  starting a lower entry. An entry above it that waits on outside work (a
  running or started entry, an open work item) is still passed over, as
  ADR-027 D63 says, but the skip is stated (R4).
- **R2. A wait only lower entries can meet starts its dependency.** A held
  entry that waits only on entries ranked below it, with no cycle: the
  hand-over starts that dependency out of rank (the first runnable entry the
  held entry's waits need, followed transitively) and says why. It never
  starts an unrelated lower entry over it.
- **R3. The stop is a hold, not a pause** (ruling 8: only the user pauses).
  The hand-over starts nothing. The oracle shows a Needs-you card naming the
  blocked entries, the loop and the edge to drop, and a notice fires. Once
  the user fixes the queue (drops an edge, moves or removes an entry), the
  next tick or hand-over starts the head with no resume step.
- **R4. Every skip is said.** Whenever the hand-over starts anything but the
  first queued entry, it says which entries it skipped and why, in
  ``session next --dry-run`` and in the successor's brief. ``session start``
  for an entry that is not the first runnable one by rank warns the same way:
  a warning, not a refusal.

Settled by inference and stated (:need:`DEC_ADR_038_D11` to
:need:`DEC_ADR_038_D14`): an entry that waits *into* a loop it is not in is
held by it as one in it is, since its wait can never be met; a wait on both
lower entries and outside work is passed over and said (R1), not started out
of rank (R2 asks for lower entries only); a dependency only a start by hand
runs (a proposal, a mirrored entry under ``oracle.chain.backlog`` not
``auto``) is not runnable for R2, so its waiter is passed over and said;
``oracle chain start`` with no entry named (ruling 1, the user's start of
the chain) follows the same walk and refuses on a hold, naming it, while
``--entry`` still starts any entry by hand (ADR-027 D5); the phone's Start
on an idle chain offers what that start would take.

Decisions
---------

Decisions marked *design reading* fill in what the rulings left open; the
user may overrule any of them.

.. dec:: The successor launch is the CLI's, one verb, run detached after the final teardown
   :id: DEC_ADR_038_D1
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CMD_SESSION, COMP_CLI_HOST_CLOSE, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   A new verb, ``invariant session next``, does the whole hand-over: pick
   the entry, check the limits, launch, wait for the bind, retry once, then
   end its own host. The final ``session teardown`` (plan complete) no
   longer schedules the landing closer. It schedules ``session next`` in a
   detached process (the way ``DetachedCloser`` runs the closer today), so
   the wait outlives the agent's turn and the shell call's timeout. The
   verb can also be run by hand, or typed into the window by the oracle
   (D8). It owns ruling 2, ruling 3 and ruling 4.

   It is the CLI's because it joins hosts (the launch, the per-process
   record, the closer) with the queue domain and the oracle's ledger, and
   only the CLI may import the oracle (``layers.only-the-cli-imports-the-oracle``).
   The pure parts (choosing the entry, the outcome rules) live in
   ``oracle/chain`` (the existing ``_candidate`` and limits, minus the
   withdrawn caps) and are called from the CLI. Pattern: *Command* (one
   verb object per hand-over, run in place or detached) over *Template
   Method* steps.

   *Rejected:* waiting inside the teardown's own call. A bind can take
   minutes (the successor's first ``session start`` runs from its first
   prompt), longer than a shell call's limit, and a killed wait closes
   nothing and launches nothing.

.. dec:: Running means the successor's invariant session is bound
   :id: DEC_ADR_038_D2
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CMD_SESSION, COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   After the launch, ``session next`` polls until the successor is bound:
   the launched ``claude`` (its pid from the launch, or its ``--name``)
   has a per-process record whose host session id is bound to an invariant
   session in the project (``SessionDomain.by_host_session``), or, for a
   continuation (D5), the resumed session's ``host_session_id`` is the new
   window's. The wait is 10 minutes (``oracle.chain.bind_wait``, seconds,
   default 600). The window appearing, or a live ``claude`` process, is not
   enough (ruling 3).

.. dec:: One retry, then the finished window stays and says why
   :id: DEC_ADR_038_D3
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CMD_SESSION, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_ORACLE_NOTIFY

   A launch that raises, or a successor not bound within the wait, has its
   window closed (``end_then_close_tab``) and is launched once more. A second
   failure marks the entry ``failed`` with the reason, through
   ``QueueDomain.mark``, notifies the user, and types the reason into the
   finished window, which stays open (ruling 4). ``QueueDomain.fail`` stops
   queuing a triage and a retry; ``triage_of`` and ``retry_of`` stay
   readable on old entries and are no longer written (ruling 5).
   ``DEFAULT_TRIAGE_PROMPT`` and ``oracle.chain.triage_prompt`` are
   removed. *Design reading:* the existing failed triage entries (``triage
   Qn`` refs with ``triage_of`` set) are removed by a one-time
   ``invariant queue prune --triage`` the user runs per project, never
   automatically.

   *Amended by* :need:`DEC_ADR_042_D9` (BUG_192, 2026-12-09): a successor
   not bound in the wait whose window is busy is never closed or launched
   again: it is told to bind, waited for once more, then left running with
   its entry marked failed "unbound, needs attention" and the user notified.

.. dec:: What the verb launches, and what it withholds
   :id: DEC_ADR_038_D4
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAIN, COMP_CMD_SESSION, COMP_ORACLE_USAGE

   The entry is the first runnable one, chosen as today
   (``chain._candidate``: queued, not waiting on unfinished work, not a
   proposal; the backlog mirror's entries in their places). Before it,
   the checks: the project's chain is paused by the user, or the weekly
   usage hold is on (``oracle/usage.hold``, ``chain.weekly_usage_max``,
   ``oracle chain greenlight`` as today). Either withholds the launch
   (ruling 7). ``oracle.chain.daily_cap``, ``chain.machine_cap`` and
   ``oracle.chain.hours`` stay as settings, checked by ``session next`` the
   same way, but are off unless set: their defaults become none (no daily
   cap, no machine cap, always) (:ref:`ruling 13 <adr-038-ruling-13>`). An
   hours window set and closed withholds rather than proposes. Nothing
   runnable, or a withheld launch, keeps the window open with a notice and a
   line typed into it saying why (ruling 9). Every start is still recorded
   in the chain ledger's ``starts`` (by whom: ``session`` or ``user``).

   *Amended by* :need:`DEC_ADR_038_D15` (BUG_196, 2026-12-22): the entry is
   the first runnable one of the queue as the finished session's own start,
   settled, leaves it.

.. dec:: A session with open deliverables hands over to its own continuation
   :id: DEC_ADR_038_D5
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CMD_SESSION, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CORE_MANIFEST

   ``session next`` run while the bound invariant session still has open
   deliverables (the increment-committed resting state) puts a continuation
   entry at the head of the queue (``ref`` = the session's name, a new
   ``resumes`` field naming the session id) and launches it with a prompt
   that runs ``invariant session resume <name>`` and continues the plan.
   The invariant session, its worktree and its pipeline stay; only the
   window ends (ruling 6). Bound means the resumed session's host is the new
   window. A teardown with the plan open schedules nothing, as today: the
   continuation is asked for by running ``session next``.

   *Amended by* :need:`DEC_ADR_037_D25` (IDEA_087, 2026-12-06): the
   continuation takes the model of the entry that started or last continued
   the session; at or above the user's minimum model it files its own
   signing request before the start is claimed and waits, and a request not
   signed in the wait withholds the hand-over, naming the request.

.. dec:: The window ends only after the bind, and asks first if the person typed
   :id: DEC_ADR_038_D6
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CLI_HOST_CLOSE, COMP_HOSTS_TERMINAL_TABS, COMP_DOMAINS_SESSION

   Once the successor is bound, ``session next`` ends its own host the way
   the landing closer does (same pid, start and tty checks;
   ``end_then_close_tab``; the self-closing tab of ADR-031 D16 closes the
   terminal). The prompt count stamped at the landing stays the guard
   (ADR-031 ruling 4): when the person typed into the window since the
   landing, the closer instead types into the window that the successor is
   running and asks to close; the agent closes on the person's yes with
   ``invariant oracle close-host`` (ruling 10). The landing record's exit
   outcome records which happened. ``oracle.chain.end_window`` stays:
   ``off`` launches the successor and keeps every window; ``chained`` (the
   default) now counts a window chained when its session was started from a
   queue entry (the entry's ``session``), not by the oracle's ledger.

   *Amended by* :need:`DEC_ADR_042_D2` (BUG_189, 2026-12-09): the end is
   forced once every guard holds: one SIGTERM, then, after
   ``oracle.chain.kill_after`` seconds (10), SIGKILL to that one pid. A
   window the person typed into is still asked (:ref:`ADR-042 ruling 3
   <adr-042-ruling-3>`).

.. dec:: The oracle stops launching, pausing, triaging and nudging
   :id: DEC_ADR_038_D7
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_WATCHER, COMP_CMD_ORACLE, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   The watcher's chain step keeps the ledger, the backlog mirror, the
   user's pause and resume, the usage hold and greenlight, and the views.
   It drops: the automatic start on a free project, the reservation
   failures (UNBOUND, GONE, INTERRUPTED as triggers of triage), triage and
   retry (``chain.on_failure``), the report pause (``_report_pause``: a
   ``blocked`` or ``needs-user`` report now raises the ``stuck`` status on
   the session's row and its project, ruling 8), the "continue" stall nudge
   and its Retry, Continue and Close verbs (replaced by D9), the daily,
   machine and hours limits (D4 moves them to ``session next``, off by
   default), and the ruling-21 ask fallback. ``oracle chain
   start`` launches one session, the queue's top runnable entry, when the
   project has no live chained window; from then on sessions hand over
   (ruling 1). A pause is set only by ``oracle chain pause`` (the user).

.. dec:: Work queued while the chain idles is typed into the waiting window
   :id: DEC_ADR_038_D8
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_TALK, COMP_HOSTS_CLAUDE_CODE_TALK

   *Design reading*, stated to the user and open to overruling: a landed
   window kept open because nothing was runnable (D4) is the project's
   waiting window. When the queue gets a runnable entry and the chain is not
   paused, the oracle types into that window, once per entry: "The queue
   has <entry> <ref>. Run invariant session next." through the existing
   ``SessionTalk`` seam and the per-tab typist lock. The oracle launches
   nothing itself; the session does. With no waiting window, the user
   starts the chain (ruling 1).

.. dec:: The health check: one message after four hours, then a notice
   :id: DEC_ADR_038_D9
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_TALK, COMP_ORACLE_SIGNALS, COMP_ORACLE_NOTIFY

   A live session, chained or not, that has run ``oracle.chain.health_after``
   (default 4 h) since its window started, or since its last health check,
   without landing gets one message typed into its window (ruling 11):
   "Health check from the oracle: are you still making progress, and are
   all running tasks working? Reply with invariant session report
   --outcome working|stuck --note '<one line>'." A new outcome ``working``
   records the answer without stopping anything. ``stuck`` (and the
   existing ``blocked``, ``needs-user``) raise the ``stuck`` status. No
   report within ``oracle.chain.health_reply`` (default 15 min), or a
   ``stuck`` answer, notifies the user with the answer and the session's
   last activity. The chain waits; the oracle closes and retries nothing.
   The usage-limit diagnosis of ADR-027 ruling 11 stays: during a
   five-hour-limit stop, the check waits for the reset.

.. dec:: A crashed window is reopened on its own conversation
   :id: DEC_ADR_038_D10
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAINSTEP, COMP_CMD_ORACLE, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   When a chained session's window is gone with no final landing record
   and no successor started after it (every host process dead for
   ``GONE_SECONDS``), the oracle, through ``ChainHands``, opens a window in
   the session's worktree (else the main checkout) running ``claude
   --resume <host session id>`` with a first line telling it the window
   crashed and to carry on, under the model guard (ADR-030). It does this
   once per host session; if that window is gone again, it notifies the user
   and does nothing more (ruling 12). A pause withholds it.

Decisions made fixing BUG_195 (ruling 14)
-----------------------------------------

.. dec:: An entry held by a loop above the would-be start holds the hand-over
   :id: DEC_ADR_038_D11
   :status: accepted
   :part_of: DEC_ADR_038
   :amends: DEC_ADR_038_D4, DEC_ADR_027_D63
   :affects: COMP_ORACLE_CHAIN, COMP_CORE_QUEUE, COMP_CLI_SESSION_NEXT, COMP_CMD_ORACLE

   :ref:`Ruling 14 <adr-038-ruling-14>`, R1.

   - ``oracle/chain`` walks the queued entries in rank (``walk``), the one
     walk ``successor``, ``decide`` and ``by_hand`` share. A proposal, and a
     mirrored entry while ``oracle.chain.backlog`` is not ``auto``, is
     skipped as before (``by_hand`` takes both). A waiting entry that
     ``core/queue.held_by`` finds in a loop, or waiting into one, ends the
     walk: nothing below it is chosen.
   - The verdict is the new ``held``, carrying ``hold``: the held entry, the
     loop's entries and words, and the edge to drop with its command
     (:need:`DEC_ADR_027_D79`). Its last reason says all of it: "Q1 IDEA_1
     is held by a loop: Q1 → Q2 carried by Q3 → Q1; nothing below it starts
     until one wait in it is dropped: Q1's wait on Q2 (invariant queue
     wait-on Q1 --clear)".
   - A waiting entry whose wait is on outside work (a ``started`` entry, an
     open or unread work item) is passed over as D63 says, and said (D14).
   - ``oracle chain start`` with no ``--entry`` refuses on a hold (exit 2),
     naming it and ``--entry``; ``--entry`` starts any queued entry by hand.

.. dec:: A wait only lower entries can meet starts its dependency out of rank
   :id: DEC_ADR_038_D12
   :status: accepted
   :part_of: DEC_ADR_038
   :amends: DEC_ADR_038_D4, DEC_ADR_027_D63
   :affects: COMP_ORACLE_CHAIN, COMP_CORE_QUEUE, COMP_ORACLE_CHAINVIEW

   :ref:`Ruling 14 <adr-038-ruling-14>`, R2.

   - ``core/queue.needs_of`` follows a waiting entry's unmet waits through
     queued entries' own waits, done entries' carriers and failed entries'
     retries, and answers the queued entries that wait on nothing (in queue
     order) and the outside work it met (a ``started`` entry, a work item
     still open or not read).
   - No outside work and a runnable one among those entries: the walk
     chooses the first of them, out of rank, and the verdict carries
     ``out_of_rank`` (the entry it was started for). Its reason: "Q7 IDEA_7
     starts out of rank: Q1 IDEA_1, above it, waits on it". Outside work, or
     no runnable dependency: the waiting entry is passed over and said.
   - The phone's Start on an idle chain (ADR-042 D11) offers the same
     dependency for a waiting entry, and nothing below a loop.

.. dec:: The hold is not a pause: the window waits, one notice, a card, no resume step
   :id: DEC_ADR_038_D13
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CLI_SESSION_NEXT, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL

   :ref:`Ruling 14 <adr-038-ruling-14>`, R3.

   - A ``held`` verdict is a withheld hand-over (D4, ruling 9): the finished
     window stays open, one notice and one line typed into it say the hold,
     and the landing's outcome is ``withheld``, so it is the waiting window
     (D8). Nothing pauses and nothing is written to the queue.
   - The chain step, deciding an idle project, says a hold once per loop in
     one notice with a sound ("Q1 IDEA_1 is held by a loop ..."), kept in
     the ledger's ``loop_said`` until no loop holds the chain.
   - The phone draws one Needs-you card per loop (:need:`DEC_ADR_027_D81`),
     its note naming the entries, the loop and the edge to drop, and where
     to act; past three loops in a project the rest fold into one counted
     card opening its Chain screen (ADR-043 guideline 4, as ruling 6 folds
     proposals). While a loop holds the chain and nothing runs, the chain's
     status is "held by a loop": the Projects row's chain line says it, and
     the Chain screen's chip and first sentence name the held entry, the
     loop and the wait to drop, and say that nothing in the queue starts on
     its own until one is dropped; under any other status the line adds
     " · a loop holds it" and the screen adds that sentence. The phone judges
     the hold under the project's own ``oracle.chain`` settings, as the
     hand-over does.
   - Once the user drops an edge or moves or removes an entry, the step's
     next ``decide`` names the head and types the waiting window's line (D8),
     whose ``session next`` starts it; a hand-over run then starts it as
     well. There is no resume command.

.. dec:: Every skip is said: the reasons, the dry run, the successor's brief and session start
   :id: DEC_ADR_038_D14
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAIN, COMP_CLI_SESSION_NEXT, COMP_CMD_SESSION

   :ref:`Ruling 14 <adr-038-ruling-14>`, R4.

   - The walk keeps each queued entry above the chosen one it skipped, and
     why (``skipped``: a proposal, a mirrored entry under the backlog
     setting, a wait on outside work, a wait with no runnable dependency).
     Each is a reason ("Q1 IDEA_1 is skipped: it waits on Q9 (started)"), so
     ``session next --dry-run``, ``oracle next`` and the hand-over's lines
     show it.
   - A candidate started anywhere but the queue's first queued entry carries
     ``note``, one line of those reasons, and ``render_prompt`` ends the
     successor's first prompt with it: "Started out of rank: ...". A
     start by the user's ``oracle chain start`` carries the same note.
   - ``session start`` whose name ends in a queued entry's id (the chain
     prompt's ``{ref}-{entry}``), or names a queued entry's ref, warns below
     its first line when that entry is not the one the walk would choose,
     naming the one that is, or the hold. It never refuses.

Decisions made fixing BUG_196
-----------------------------

A hand-over judged the waits over the queue as it stood, in which the
finished session's own entry was still ``started``; the entry was settled
only in the claim, after the choice. An entry that waited only on the one
just finished was skipped ("it waits on Q1 (started)") and a lower one
started in its place.

.. dec:: The hand-over chooses over the queue as its own start, settled, leaves it
   :id: DEC_ADR_038_D15
   :status: accepted
   :part_of: DEC_ADR_038
   :amends: DEC_ADR_038_D4
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_CLI_SESSION_NEXT, COMP_CMD_SESSION

   *Design reading* of ruling 2: a session that has landed takes the top
   runnable entry, and its own entry is part of what has landed.

   - ``ChainStep.settled_inputs`` answers the project's inputs with the
     queue as it will be once the finished session's own chained start, the
     ledger's ``current``, is followed to its end. It runs the claim's own
     ``_session_ended`` (done, partial, failed, yielded, the
     reproduce-first verdict) over a copy of the ledger and a queue in
     memory. There is one set of rules, and the claim still applies it for
     real.
   - It is a projection: nothing is written, not the queue, not the ledger,
     no lock file, and no notice is owed. ``session next --dry-run`` and the
     real run both choose from it, so they give one answer by construction.
   - A hand-over that starts nothing (paused, held, nothing runnable, or
     refused because another start holds the project) leaves the ledger and
     the queue as they were, as before: the step's next tick follows the
     finished start to its end, and tells the waiting window (D8).
   - The entry's outcome is judged by the wait rules as they stand (ADR-027
     D63, D64). Done, an entry waiting only on it is runnable. Done with the
     rest carried, the wait follows the carriers. Partial or failed, the wait
     can never be met without a retry, so the waiter is skipped and said
     (D14), and the step strands it later. Yielded, or reproduced red, the
     finished entry is queued again and is itself the choice when it is the
     first runnable one, as the step would choose it.
   - Nothing is projected for a session that is still live (a continuation:
     its start is kept, D5), or that is not the ledger's ``current`` start,
     or when the ledger cannot be read (which withholds the hand-over as a
     pause).
   - The ledger is read before the queue, and both writers (the step and the
     claim) settle the entry before they drop the start from the ledger. So
     an entry the queue no longer has ``started`` was settled between the two
     reads, and the queue is taken as it stands. No lock is needed.
   - An entry that is queued again brings its own waits back, so
     ``chain.read_inputs`` reads the work items' standing when an *open*
     entry waits, not only a queued one.
   - *Rejected:* settling for real before the choice. The dry run may write
     nothing, so it would need a projection as well and the two could
     disagree, and a hold or a pause would no longer leave the queue
     untouched (D13).
   - ``oracle chain start`` is refused while the ledger follows a start, and
     the step follows before it decides, so neither chooses over an
     unsettled start. ``oracle next``, the phone's Chain screen and
     ``session start``'s warning read the queue as it stands and may name
     the lower entry until the step's next tick; they start nothing and are
     left as they are.

.. dec:: What a settled entry becomes is the queue record's own edit
   :id: DEC_ADR_038_D16
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_ORACLE_CHAINSTEP

   ``Queue.requeue`` and ``Queue.after_reproduce`` (with the second blind
   run's way off the queue) move from ``domains/queue`` to ``core/queue``,
   beside ``mark``: pure edits of the record. ``QueueDomain.requeue`` and
   ``QueueDomain.after_reproduce`` keep the lock, the render and the commit,
   and call them; the projection (D15) calls the same edits on a queue in
   memory. No new abstraction: the projection is the existing ``ChainHands``
   port with its queue writes made on that queue and its window's end left
   out.

Increments
----------

.. list-table::
   :header-rows: 1

   * - Increment
     - Builds
   * - 1
     - The hand-over: ``session next`` (D1 to D6), the teardown scheduling it,
       ``queue`` no longer writing triage or retry, ``queue prune --triage``,
       chained-ness by queue entry, the chain prompt and agent templates
       naming it. **Built** (:need:`DEC_ADR_038_I1`).
   * - 2
     - The oracle's side: D7 to D10, the ``working`` and ``stuck`` report
       outcomes, the withdrawn settings and their doctor note, the phone and
       TUI showing ``stuck`` and the waiting window, the architecture pages.
       **Built** (:need:`DEC_ADR_038_I2`).

.. dec:: ADR-038 increment 1 as built: session next, the teardown's hand-over, no triage, the caps off
   :id: DEC_ADR_038_I1
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_CMD_SESSION, COMP_CLI_SESSION_NEXT, COMP_CLI_HOST_CLOSE, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_CORE_MANIFEST, COMP_DOMAINS_SESSION, COMP_CMD_QUEUE, COMP_DATA_AGENTS

   The build settles what :need:`DEC_ADR_038_D1` to :need:`DEC_ADR_038_D6`
   left to it. Every item below is a *design reading*; none changes a ruling.

   - **Where it lives.** ``cli/session_next`` holds the hand-over:
     ``HandOver``, the *Command* (``patterns.rst#gof.command``) whose
     ``run`` is a *Template Method* (``patterns.rst#gof.template-method``)
     over its steps (choose, claim, launch, wait for the bind, retry once,
     end the window); ``HandOverOrder``, the *Value Object*
     (``patterns.rst#domain.value-object``) that travels as argv to the
     detached run; ``HandOverHands``, the role the command depends on, and
     ``CliHandOverHands``, its *Adapter* (``patterns.rst#gof.adapter``)
     over the queue domain, the chain ledger, ``oracle start-session``'s
     launch, the host's per-process records, the window closer, the typer
     and the notifier, injected by the composition root. The choice itself
     is pure, in ``oracle/chain.successor``.
   - **Detached by default.** ``invariant session next`` starts the
     hand-over detached and returns at once; ``--wait`` runs it in place.
     A final teardown starts it the same way, through the starter
     ``_handoff_closer`` gives (``DetachedCloser.hand_over``), which the
     suite replaces everywhere.
   - **A window to hand over from.** A final teardown starts the hand-over
     whenever the host kind's closer names the landing's own window as
     before (``host_to_end``: Claude Code's ``CLAUDE_PID``), whatever
     ``oracle.chain.end_window`` says; ``exit`` still says whether that
     window ends: ``scheduled`` ends it once the successor is bound, and
     ``kept_open``, ``off`` and ``not_chained`` launch and keep it. A
     teardown with no such window (no ``CLAUDE_PID``: one run from a
     terminal) starts nothing and its line names ``invariant session next``.
   - **Chained** (D6) is an entry of the project's queue whose ``session``
     is the session, in any state; a queue that cannot be read is not
     chained.
   - **The continuation's entry is a launch vehicle** (D5): the domain's
     ``add_continuation`` puts it at the head (``ref`` the session's name,
     ``resumes`` its id, added by the session), ``begin`` marks it started
     and the bind marks it ``done`` with "resumed in <window>"; the session's
     own entry, if any, stays with the session. Its prompt is
     ``DEFAULT_CONTINUE_PROMPT``. A live session with no deliverable open is
     refused: it lands first, and its teardown hands over.
   - **Bound** (D2): the successor's pid names a host session in the host's
     per-process records, and a live invariant session in the project other
     than the finished one is bound to it (``by_host_session``); for a
     continuation, the resumed session's host is that one. Polled every 5 s
     up to ``oracle.chain.bind_wait``; a successor whose process is gone ends
     the wait early. The entry is then marked ``started`` with that session.
   - **The ledger.** Under ``locks/chain.lock``, ``ChainStep.session_start``
     first follows the finished session's own chained start to its end by
     the tick's own rules (done, partial, failed, yielded), then reserves the
     successor with ``by: session``; another start already in the project
     withholds the hand-over. A continuation keeps the start it continues,
     its window fields renewed, and adds a ``starts`` row. The relaunch
     renews the same reservation; a second failure is the step's own
     ``_fail``.
   - **The outcome on the landing record.** Besides ``ended``, ``failed`` and
     ``unread``: ``withheld`` (nothing runnable, or a limit), ``unbound``
     (two launches not bound) and ``asked`` (the person typed; the window
     asks). The chain step keeps such a window and lets it hold nothing, as
     it keeps the user's. The landing's ``wait`` is ``end_window_wait`` or
     two bind waits and the close delay, whichever is longer, so the step
     does not fall back while the hand-over still waits.
   - **What the window is told.** Withheld, nothing runnable, unbound and
     asked each send one notice and type one line into the finished window,
     under the tab's typist lock; nothing is queued.
   - **No triage.** ``QueueDomain.fail`` only marks the entry failed with its
     reason; ``chain.on_failure``, ``ChainSettings.triage_prompt``,
     ``DEFAULT_TRIAGE_PROMPT`` and ``TRIAGE_PROMPT_FIELDS`` are gone; the
     step's failure marks, notifies and never pauses. ``triage_of`` and
     ``retry_of`` are read on old entries; ``queue add --retry-of`` stays a
     user's verb. A manifest still naming ``oracle.chain.triage_prompt`` is
     refused at load, naming ruling 5. ``queue prune --triage`` removes every
     entry with ``triage_of``, except one a queued entry waits on, which it
     names and keeps.
   - **The caps off** (D4, ruling 13). ``oracle.chain.daily_cap`` defaults to
     null (a whole number of at least 1 when set), ``chain.machine_cap``
     unset is no cap, ``oracle.chain.hours`` stays null; ``decide`` and
     ``successor`` skip a cap that is null, and ``successor`` withholds
     outside a set ``hours`` window.

.. dec:: ADR-038 increment 2 as built: the oracle keeps the queue, watches and says
   :id: DEC_ADR_038_I2
   :status: accepted
   :part_of: DEC_ADR_038
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_CHAIN, COMP_ORACLE_SIGNALS, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_CMD_ORACLE, COMP_CMD_SESSION, COMP_DOMAINS_SESSION, COMP_CORE_MANIFEST, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_DATA_AGENTS

   The build settles what :need:`DEC_ADR_038_D7` to :need:`DEC_ADR_038_D10`
   left to it. Every item below is a *design reading*; none changes a ruling.

   - **Where it lives.** No new module: ``oracle/chainstep`` keeps the step
     and loses the auto start, ``_report_pause``, the stall (``_stall``,
     ``stall_action``), ruling 21's ask (``consent``, ``landed_action``,
     the ask states) and the step's daily, machine and hours limits (its
     ``decide`` runs with ``daily_cap`` and ``hours`` off and no machine
     cap; ``session next`` keeps them, off unless set). The lines it types
     and the window it reopens are reserved under ``locks/chain.lock`` as
     ``_Line`` and ``_Reopen``, *Value Objects*
     (``patterns.rst#domain.value-object``), and acted on outside it, the
     step's existing reserve-then-act shape. ``ChainHands`` gains one
     optional role, ``resume``; the CLI's ``_chain_resumer`` is its
     *Adapter* (``patterns.rst#gof.adapter``) over ``_open_claude_window``,
     which with ``plan_launch`` takes ``resume`` and puts ``--resume <host
     session id>`` first on the line, under the window model and its
     forbidden list (ADR-030 D6).
   - **Stuck is a signal** (ruling 8). ``oracle/signals`` owns
     ``STUCK_REPORTS`` (``stuck``, ``blocked``, ``needs-user``) and raises
     the existing ``stuck`` signal with cause ``reported`` on a session row
     whose latest report is one of them, an alert (high), so the watcher
     notifies once per report and every surface that shows signals (the
     phone's row and card, the TUI's signals column) shows it. A later
     ``working`` or ``done`` report clears it. ``chain.decide`` names such a
     session in one at a time's reason and never answers ``paused`` for a
     report. ``chainview`` lists each project's stuck sessions from the
     rows' signals; ``panel`` draws one Needs-you card per stuck session,
     with no button. *Amended by* :need:`DEC_ADR_043_I6` (ADR-043 ruling 12,
     2026-12-15): the session's own card is that card, under Needs you, with
     Reply… where the page sends to its window; the chain draws no second
     card, and its line still counts the stuck sessions.
   - **Let go, not failed** (D7). The step fails no start on a timer. A start
     no launcher owns any more is let go: a ``launching`` reservation older
     than 120 s or whose launcher's process is gone, and an unbound window
     whose launcher's process is gone and which is gone 60 s or was never
     seen alive 10 minutes after it appeared. Its entry is queued again at
     its place (``ChainHands.requeue``), the start's outcome is ``let_go``,
     one quiet notice. While the launcher lives (``session next`` waiting
     for the bind), the step leaves the start to it. A session's end by its
     record (done, partial, yielded, failed) is followed as before.
   - **The landed window without the ask** (D7). ``ending`` and ``ongoing``
     stay; every other landing (no record, an exit not scheduled, the
     closer's ``unread`` or ``failed``, no end by ``wait`` + 120 s, an
     ``ongoing`` window whose record cannot be read) moves to ``kept`` with
     ``why: open`` and one notice that it stays open for the user. The
     ``oracle.chain.close_*`` settings are withdrawn: a manifest still naming
     one is refused at load with the withdrawal's words, as
     ``triage_prompt`` is, which is the note ``doctor`` and every command
     show. ``oracle chain consent``, ``close-window``, ``leave-open``,
     ``continue``, ``retry`` and ``close`` are gone from the parser, and the
     phone's keys for them no longer parse.
   - **The waiting window** (D8) is the newest kept window whose ``why`` is
     ``withheld`` and is not seen gone; ``kept`` now carries its ``tty`` and
     ``told``. The line is typed when the step's own ``decide`` names an
     ``auto`` start on an idle project, the chain is not paused and the
     weekly usage holds nothing, once per entry (a backlog candidate by its
     ref). ``oracle chain start`` is refused (exit 2) while one lives,
     naming it and ``invariant session next``.
   - **The health check** (D9) runs on every project the tick read, paused
     or not, for each session row whose current host is alive: from the
     host's ``started`` (else the tick), or the last check, after
     ``oracle.chain.health_after`` seconds (14400), read per project through
     ``chain.read_settings``. The answer is the session's latest report made
     after the ask: ``working`` (or ``done``) closes the check quietly;
     ``stuck``, ``blocked``, ``needs-user``, no report within
     ``oracle.chain.health_reply`` (900), no tab or a failed type notify the
     user with the answer and the last activity. A usage limit whose reset
     is ahead postpones the check to 60 s past it. ``health`` on the ledger
     keeps each live session's record and its last 20 checks; a session no
     longer live leaves.
   - **The crashed window** (D10) is a bound start's session row still live
     with every host seen not alive for 60 s, no other window open and no
     later start of another session. Its reopen cwd is the row's worktree
     unless stranded, else the project root; its first line names
     ``invariant session resume <session name>`` for a window that comes up
     unbound. Once per host session: the reopened host and, once seen, the
     new window's host join ``current.resumed_hosts``; gone again, or no host
     id, or no ``resume`` hand, is one notice (``crash_said``). A pause
     withholds it silently until the user resumes.
   - **The TUI** has no chain view: it shows ``stuck`` through the signals
     column it already draws; the waiting window is on the phone's Chain
     screen and Projects line.
   - **The agent template.** ``compliance-reviewer``'s instruction (6) says a
     ``needs-user`` or ``blocked`` report marks the session stuck and pauses
     nothing, and names the health check's ``working|stuck`` answer.

Consequences
------------

- A launch failure is seen by the window that made it, and that window stays
  until a successor runs or the user acts. The chain never pauses itself.
- With every window closing only after its successor binds, a project has
  at most one chained window at a time, except for the moments of the
  hand-over.
- ``session handoff`` stays deprecated; ``session next`` replaces it, fed
  from the queue instead of a note.

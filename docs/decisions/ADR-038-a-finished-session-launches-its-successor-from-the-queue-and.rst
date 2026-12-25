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
   - **Amended 2026-12-22 for BUG_201** by :ref:`ruling 15
     <adr-038-ruling-15>` (:need:`DEC_ADR_038_D17` to
     :need:`DEC_ADR_038_D22`): a followed job whose window is gone, however
     it ended, is reopened by the chain, more than once within a bound; what
     cannot be retrieved is reported stuck and said, never "running".
   - **Amended 2026-12-22** by :ref:`ruling 16 <adr-038-ruling-16>`
     (:need:`DEC_ADR_038_D21`): after ten quiet minutes the oracle starts the
     next work of an idle, unpaused chain itself. Rulings 1 and 11, and D7
     where it drops the automatic start, are amended by it.
   - **Amended 2026-12-23 for IDEA_098** by :need:`DEC_ADR_046` (accepted, not built):
     in a batch a finished session fills its own place and the oracle's step the
     others.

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
the user's word. *Amended by* :ref:`ruling 16 <adr-038-ruling-16>`: an
unpaused chain with nothing running is started by the oracle too.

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

.. _adr-038-ruling-15:

**Ruling 15 — the chain retrieves its unfinished job itself (2026-12-22).**
Extends :ref:`ruling 12 <adr-038-ruling-12>`, for BUG_201. In the user's
words: "The queue orchestrator must catch that the queue state is not paused
and there is nothing running, and must retrieve the unfinished job by
itself." On 2026-12-22 the windows of two projects' followed starts ended by
a signal; for about 100 minutes the chain said it was running, opened
nothing and told nobody. Rulings 5 and 8 and the user's rulings of
2026-11-26 (the chain never pauses itself) and 2026-12-09 (a busy or live
window is never ended) stand: retrieving ends no window, fails no entry,
queues no triage and pauses nothing.

*Design reading*, open to overruling: a job is what the chain started and
its session has not ended. Work that is only queued is not an unfinished
job; what the oracle does for it is ruling 16's. "Once per host session" was
:need:`DEC_ADR_038_D10`'s reading of ruling 12, whose words set no number;
:need:`DEC_ADR_038_D19` replaces it.

.. _adr-038-ruling-16:

**Ruling 16 — an idle chain starts its next work itself (2026-12-22).**
Amends :ref:`ruling 1 <adr-038-ruling-1>`, and ruling 11's "launches nothing
on its own". Asked what the oracle should do when the queue is not paused,
there is no unfinished job and nothing is running, but tasks are waiting, the
user chose: "Start the next task. After 10 quiet minutes it starts the first
task that is ready, so an unpaused queue never sits idle. This changes your 3
December ruling. Only pausing stops it."

*Design reading*, open to overruling: "only pausing stops it" is about who
stops the chain. What holds a hand-over still holds this start: a loop, a
wait, the weekly usage, a limit the user set, an open window; and a start that
does not come up is bounded as ruling 4 bounds it
(:need:`DEC_ADR_038_D21`).

Decisions
---------

Decisions marked *design reading* fill in what the rulings left open; the
user may overrule any of them.

- :need:`D1 <DEC_ADR_038_D1>`: The successor launch is the CLI's, one verb, run detached after the final teardown
- :need:`D2 <DEC_ADR_038_D2>`: Running means the successor's invariant session is bound
- :need:`D3 <DEC_ADR_038_D3>`: One retry, then the finished window stays and says why
- :need:`D4 <DEC_ADR_038_D4>`: What the verb launches, and what it withholds
- :need:`D5 <DEC_ADR_038_D5>`: A session with open deliverables hands over to its own continuation
- :need:`D6 <DEC_ADR_038_D6>`: The window ends only after the bind, and asks first if the person typed
- :need:`D7 <DEC_ADR_038_D7>`: The oracle stops launching, pausing, triaging and nudging
- :need:`D8 <DEC_ADR_038_D8>`: Work queued while the chain idles is typed into the waiting window
- :need:`D9 <DEC_ADR_038_D9>`: The health check: one message after four hours, then a notice
- :need:`D10 <DEC_ADR_038_D10>`: A crashed window is reopened on its own conversation
- :need:`D11 <DEC_ADR_038_D11>`: An entry held by a loop above the would-be start holds the hand-over
- :need:`D12 <DEC_ADR_038_D12>`: A wait only lower entries can meet starts its dependency out of rank
- :need:`D13 <DEC_ADR_038_D13>`: The hold is not a pause: the window waits, one notice, a card, no resume step
- :need:`D14 <DEC_ADR_038_D14>`: Every skip is said: the reasons, the dry run, the successor's brief and session start
- :need:`D15 <DEC_ADR_038_D15>`: The hand-over chooses over the queue as its own start, settled, leaves it
- :need:`D16 <DEC_ADR_038_D16>`: What a settled entry becomes is the queue record's own edit
- :need:`D17 <DEC_ADR_038_D17>`: Gone is a dead process, never the ended flag alone
- :need:`D18 <DEC_ADR_038_D18>`: Only a window that may hold the job withholds its reopen
- :need:`D19 <DEC_ADR_038_D19>`: Three tries, further apart each time, renewed by a window that lasted
- :need:`D20 <DEC_ADR_038_D20>`: An entry left started is settled by its session's record
- :need:`D21 <DEC_ADR_038_D21>`: An idle chain starts its next work itself after ten quiet minutes
- :need:`D22 <DEC_ADR_038_D22>`: Stuck is what the chain reports while its job has no window
- :need:`I1 <DEC_ADR_038_I1>`: ADR-038 increment 1 as built: session next, the teardown's hand-over, no triage, the caps off
- :need:`I2 <DEC_ADR_038_I2>`: ADR-038 increment 2 as built: the oracle keeps the queue, watches and says
- :need:`B198 <DEC_ADR_038_B198>`: BUG_198: the oracle types a line of its own only into an empty input line it has seen

.. toctree::
   :maxdepth: 1

   ADR-038/D1
   ADR-038/D18
   ADR-038/I1
   ADR-038/B198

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

Consequences
------------

- A launch failure is seen by the window that made it, and that window stays
  until a successor runs or the user acts. The chain never pauses itself.
- With every window closing only after its successor binds, a project has
  at most one chained window at a time, except for the moments of the
  hand-over.
- A window the user closes on an unfinished chained job comes back (ruling
  15). To keep it closed, pause the chain, or yield or abandon the session.
- ``session handoff`` stays deprecated; ``session next`` replaces it, fed
  from the queue instead of a note.

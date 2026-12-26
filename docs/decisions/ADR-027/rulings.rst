ADR-027: Rulings (up to ruling 24)
==================================

Rulings
-------

.. _adr-027-ruling-1:

**Ruling 1 — finished.** A session torn down with its plan complete counts as
finished; the scan sees it, with no new step. A ``session report`` command
covers the other endings (blocked, needs the user), and those stop the chain
for that project.

.. _adr-027-ruling-2:

**Ruling 2 — the plan.** Each project has an ordered queue of work that the
user and sessions add to. When it is empty, the oracle falls back to the
backlog ranking. The finishing session may suggest its successor, which goes
on the queue.

**Amended by** :ref:`ruling 18 <adr-027-ruling-18>`: the backlog is on the
queue too, mirrored there entry by entry, so the fallback is reached only for
work the mirror does not hold.

.. _adr-027-ruling-3:

**Ruling 3 — the queue's home.** A record in the project's records (the store
where the project has one, like the backlog), edited with ``invariant queue``
by the user or a session, and shown on the phone page, which can reorder and
remove entries.

.. _adr-027-ruling-4:

**Ruling 4 — autonomy.** A per-project setting: auto (start, then notify) or
propose (a phone card the user taps). The default is auto for queued work and
propose for work taken from the backlog fallback. Every start is recorded.

**Amended by** :ref:`ruling 19 <adr-027-ruling-19>`: the default for backlog
work is auto too, for every project, and an entry the mirror put on the queue
is backlog work (:ref:`ruling 18 <adr-027-ruling-18>`). **Amended by**
:ref:`ruling 20 <adr-027-ruling-20>`: a filed bug's start is a reproduction
first.

.. _adr-027-ruling-5:

**Ruling 5 — limits**, each changeable: one session at a time per project;
stop on failure; a daily cap of 20 oracle-started sessions per project; an
active-hours window, by default always; a machine-wide cap, loose, by default
10. The user added (2026-11-18): "when the weekly usage reached 95 or is above
95%, stop running new sessions automatically. Of course, sessions can be still
start manually through Oracle." When the weekly usage cannot be read, the
oracle holds and notifies, "but I should be able to reset and give it a
greenlight to go ahead".

.. _adr-027-ruling-6:

**Ruling 6 — stalls.** "If the session is not making progress for hours,
Oracle needs to check what it is doing", and tell a failure from a stop at the
five-hour limit. The oracle asks the stalled session to continue once (after
the limit resets, for a limit stop); if it is still stalled, it notifies, and
the user chooses Retry, Continue or Close from the phone. The fuse is 2 hours.

.. _adr-027-ruling-7:

**Ruling 7 — the old path.** Briefs stop telling agents to launch the next
session; a session puts its suggested successor on the queue and ends.
``oracle start-session`` and ``session handoff`` stay for the user and for
mid-task context resets, and their windows count toward the one-at-a-time
limit.

**Amended by** (built in increments 1 and 3, :need:`DEC_ADR_031_I1`, :need:`DEC_ADR_031_I3`) :ref:`ADR-031 ruling 1 <adr-031-ruling-1>` and :ref:`ruling 10
<adr-031-ruling-10>`: a session still puts its successor on the queue and
ends, and now its final landing ends its own window (:need:`DEC_ADR_031_D2`);
``session handoff`` is deprecated and named by no shipped text
(:need:`DEC_ADR_031_D11`).

.. _adr-027-ruling-8:

**Ruling 8 — phone notifications.** IDEA_013 (web push from the oracle's
page) folds into this record as a later increment. Until then, chain events
notify through the existing notifier.

.. _adr-027-ruling-9:

**Ruling 9 — failure triage (2026-11-18).** Amends ruling 5's "stop on
failure" and D6. The user rejected "a failure pauses the chain" and gave this
rule instead, answering the questions increment 2's design put:

- A chained start that fails (the launch fails or lands outside the main
  checkout, no session is bound 10 minutes after the window appeared, the
  window goes without a teardown or a report, the session is torn down with
  its plan open or abandoned, a reservation goes stale) does **not** pause the
  chain. Its entry is marked ``failed`` with the reason, and the oracle,
  through the CLI's recorder and never writing itself, queues a triage entry
  at the head: ref ``triage Qn``, with a brief that runs the triage. The
  triage starts as auto, under the usual limits.
- The triage session files the failure as a bug (backlog-curator) with the
  evidence, reproduces it (bug-reproducer), and judges whether carrying on
  with other sessions would harm the project. If the bug is severe, it queues
  the fix at the head as a **proposal**, an entry of its own mode that is
  never started automatically and waits for ``oracle chain start``; the chain
  keeps running other work meanwhile. If carrying on is not safe, the session
  reports ``needs-user``, which pauses the chain and notifies the user.
  Otherwise the failed entry gets **one** retry after the triage: it goes back
  on the queue right behind the triage. A second failure of the same work
  marks it failed and the chain moves on; that failure is triaged too, but
  not retried again.
- The chain stops and waits for the user only on a ``blocked`` or
  ``needs-user`` report (the report pause, which outlives the session until
  ``oracle chain resume``), or when nothing is left to start. There is no
  automatic "N failures in a row" breaker.
- ``oracle chain pause`` and ``resume`` stay: pause by hand, resume clears a
  pause. Resume retries nothing; the triage rule owns retries.

The other questions of the same design were answered the same day: a
proposal is a notice plus ``invariant oracle chain start`` (D16); the chain
step runs in every ``oracle watch``, ``--no-chain`` opting one out (D13);
the parent session reports a stop, never the subagents (D22); ``queue add``
and ``queue list`` take ``--project`` (D22); the first prompt and the triage
brief are templates (D19); the repository queue is committed by the
reviewer's memory/config sync (D22).

**Amended by** :ref:`ruling 23 <adr-027-ruling-23>`: a session abandoned
while still registered, work-free, is not a failure: its entry yields back to
its place (:need:`DEC_ADR_027_D73`), and the triage brief names only the
failed entry (:need:`DEC_ADR_027_D77`).

.. _adr-027-ruling-10:

**Ruling 10 — the usage source (2026-11-18).** Claude Code 2.1.291 writes no
usage file. Its status-line command gets JSON on stdin with
``rate_limits.five_hour`` and ``rate_limits.seven_day``, each with
``used_percentage`` and ``resets_at``. The source is an **opt-in** status
line: ``invariant hook statusline`` records each reading, host-neutral as a
``plan_usage`` fact (weekly and five-hour percentages, their reset times,
when it was read), in the oracle home, and prints a short line such as
"week 41% · 5h 12%". The user installs it with a command that refuses to
replace an existing ``statusLine`` in ``~/.claude/settings.json``; nothing
installs it automatically. Without it every reading is missing, so D5's rule
applies: a missing reading, or one older than 30 minutes, counts as over the
cap and holds auto-starts with one notice, until ``invariant oracle chain
greenlight`` lifts the unknown-reading hold until a fresh reading arrives. A
fresh reading at or over ``chain.weekly_usage_max`` (default 95, the user
config's top-level ``chain`` block, beside ``machine_cap``) holds again.
Under the weekly hold no auto-start and no proposal is made (D5). A manual
start (``oracle chain start``, start-session) is never refused. The Claude
Code JSON parsing belongs in ``hosts/claude_code*``. The oracle reads the
host-neutral fact through an injected seam: no oracle → hosts import, and
only the CLI imports the oracle.

.. _adr-027-ruling-11:

**Ruling 11 — stall scope (2026-11-18).** Every live session gets the new
``stalled`` signal (``oracle/signals``, dashboards and page). It is raised
after ``oracle.chain.stall_after`` (default 2 h) with no transcript activity,
commit or record change, while the session is not waiting on a permission
prompt or a question. Only a session the chain started (a chained start in
the ledger) gets the one "continue" typed in. A stalled hand-started session
gets a notice only. Diagnosis per D7: the last turn's end shows an error, the
five-hour limit (with reset time; the nudge waits until after the reset) or
no known cause. The nudge goes through a host seam, injected by the CLI.
Windows are Terminal.app tabs opened by ``do script``
(``hosts/claude_code_launch.py``; close-host already finds a tab by tty), so
typing "continue" into the host's tab is the mechanism. Where the tab cannot
be found, no nudge is sent and the user is notified. Once per stall,
recorded in the ledger.

.. _adr-027-ruling-12:

**Ruling 12 — after the nudge (2026-11-18).** Amends D7's "the chain stays
paused": a stall **never** pauses the chain. Still stalled one fuse after
the nudge means a notice ("still stalled after one nudge: Retry, Continue or
Close"). One at a time already holds the project while the window lives. The
three actions get CLI verbs now (the phone buttons are increment 3):

- **Continue:** type one more "continue" and re-arm the fuse.
- **Retry:** close the stuck window and put the same work back at the head of
  the queue, started fresh on the next tick. No triage session. A user's
  Retry is not ruling 9's "one retry".
- **Close:** close the window and mark the entry failed (reason: closed by
  the user after a stall). No triage. The chain goes on to the next queued
  work.
- If the user never answers and the window disappears anyway (Terminal
  quit, reboot), it is a normal failure: ruling 9's triage plus one retry,
  and the chain goes on.

Close and Retry reuse close-host's seams (IDEA_027 increment 6). The queue
writes go through ``ChainHands`` and ``domains/queue`` (D18): the oracle
writes no record.

**Amended by** :ref:`ruling 23 <adr-027-ruling-23>`: a fourth answer,
``oracle chain yield``, puts a work-free chained start back on the queue
whether or not it stalled (:need:`DEC_ADR_027_D74`).

.. _adr-027-ruling-13:

**Ruling 13 — a finished chained session stops holding its project
(2026-11-18).** Amends D5's one at a time. Increment 2b's design asked what
happens to the stuck invariant session after Close or Retry, since D5 held
every chained start while any live session exists. The user chose: a chained
session the chain has finished with (failed, closed by the user after a
stall, or retried) stops holding its project. It stays parked, its worktree
intact, for the user to land or abandon. The chain starts the next work
beside it on the next tick, and the ledger records which sessions it
released. A session started by hand still holds its project as before. One
rule for every ended chained start: it covers increment 2's window-gone
failure and the unanswered window that disappears too.

**Amended by** :ref:`ruling 21 <adr-027-ruling-21>`: a chained session that
finished well is released too, once it consented and the oracle closed its
window (:need:`DEC_ADR_027_D58`).

.. _adr-027-ruling-14:

**Ruling 14 — confirm everything (2026-11-18).** ADR-009 D2 stands unamended
for the chain: every chain action from the phone (move up, move down, remove,
start a proposal, pause, resume, greenlight, continue, retry, close) goes
through the confirm sheet with its command, nonce and expiry, the same as
every other action. Retry and Close end a window, so they use the
destructive sheet, the way close-host's does. The user picked this over a
one-tap option for reversible actions and over an edit mode with one Save.

.. _adr-027-ruling-15:

**Ruling 15 — cards plus a project Chain screen (2026-11-18).** Whatever
needs the user is a card under Needs you: a proposal (a queue propose entry,
a backlog proposal, an outside-hours proposal), a stall the nudge did not
clear or could not nudge (with Continue, Retry and Close), the weekly-usage
hold that needs a greenlight (an unknown reading; the "over" hold is shown
but offers no greenlight, since that is refused), and a paused chain
(Resume). Each row in the overview's Projects section gains a chain line
(for example "Chain: running Q4 · 3 queued", or paused, held, idle) and opens
a per-project Chain screen. That screen holds the queue (each entry with move
up, move down and remove), the proposals with Start, Pause or Resume, the
current chained start and its stall actions. It is a view inside the one
page, like the detail and leftovers screens.

.. _adr-027-ruling-16:

**Ruling 16 — the design system, no mockup round (2026-11-18).** Build from
the panel's existing tokens and components (cards, chips, list rows, pills,
bottom sheets, the back link, the type scale), and write every new screen,
component use, string and behaviour into
:doc:`oracle-panel.md </architecture/oracle-panel>` as the record. The user
reviews the result on the phone.

.. _adr-027-ruling-17:

**Ruling 17 — web push (2026-11-19).** The user's answers from increment 4's
interview, which settle ruling 8's later increment:

- **Dependency.** ``cryptography`` joins the ``oracle`` optional extra: not
  core, and not ``pywebpush``. Push works only where the extra is installed;
  without it the panel offers no push and says why.
- **Payload.** The same text the Mac banner shows: the title ``invariant:
  <project>``, the row's label (the subtitle) and the notice's one-line
  message. Never brief text, prompt text, transcript content or paths. End
  to end encrypted (RFC 8291 ``aes128gcm``), so the push service relays
  ciphertext only.
- **Scope.** Everything the Mac gets: every oracle alert and every chain
  notice, under the same rising-edge de-dup and owed-until-delivered ledgers.
  One notifier behind the seam, with no filter of its own.
- **The Mac banner.** Both, always. Fan out to the macOS notifier and every
  subscribed device; a failure on one channel neither delays nor blocks the
  other.

IDEA_013's acceptance holds beside it: a notification reaches the phone within
30 s and once per rising edge; push is opt-in and off by default; ``invariant
oracle notify-test`` exercises it; a failing push provider is reported in
``oracle watch``'s output and does not delay the other notifiers; and the
credential, the VAPID private key, stays out of the manifest, machine-local in
the oracle home like the device tokens.


.. _adr-027-ruling-18:

**Ruling 18 — the backlog on the queue (2026-11-20).** Amends rulings 2 and 4.
Every open backlog item is mirrored onto the queue automatically: an entry
when an item is filed; the open items of today added once, in backlog rank;
shown and reordered on the phone like any entry; removed when the item
closes. *Changed by* :ref:`ADR-045 ruling 46 <adr-045-ruling-46>`: the priority orders new items first, then the tier.
The user's answers of the same day:

- **What is mirrored.** A bug in ``fixed`` (non-terminal, awaiting its live
  check) is not. The mirrored states are configurable per project; the
  default is filed and reproduced bugs and proposed, accepted and in-progress
  ideas: open, and not fixed.
- **Link and skip.** A queue entry may name the item it serves (a free label
  ``ADR-029 inc 1`` serves ``IDEA_060``). The mirror skips an item a live
  (queued or started) entry serves. The backfill links today's ADR-increment
  entries to their items (Q10 to Q16, ``ADR-029 inc 1`` to ``inc 7``, serve
  ``IDEA_060``). An in-progress item with a live session is skipped too.
- **Where a new item goes.** A newly filed item's entry is inserted by
  backlog rank (tier, priority, natural id: :need:`DEC_ADR_027_D12`'s rank)
  among the mirrored entries; hand-queued entries keep their places. The
  backfill goes in rank order behind what is queued today.

.. _adr-027-ruling-19:

**Ruling 19 — backlog work starts on its own (2026-11-20).** Amends ruling 4.
invariant's ``oracle.chain.backlog`` becomes ``auto``, under the usual limits
(one at a time, the daily cap, the machine cap, the hours, the weekly usage
hold); a session that needs the user interviews them. The user's answer: the
shipped defaults turn on everywhere, mirroring on, ``oracle.chain.backlog``
auto and reproduce-first on, for every project; a project opts out in its
manifest.

.. _adr-027-ruling-20:

**Ruling 20 — a bug is reproduced first (2026-11-20).** Amends rulings 2 and
4. In the user's words: "We should only try to reproduce the bug and confirm
it's red when it reaches its priority and we want to work on it, so it has to
be reproduced and when it's confirmed red, then it should start right away to
fixing it." So a filed, unreproduced bug's entry, when its turn comes in
rank, starts a bug-reproducer session first, never at filing time:

- **RED-CONFIRMED:** the fix is queued at the head and starts right away
  (the next tick, under the usual limits).
- **ALREADY-FIXED or not reproducible:** the item is closed by that verdict
  (the agent's existing routing) and its entry leaves the queue.
- **DEVICE-ONLY:** the entry stays, as a propose-mode entry awaiting the
  user's live repro.
- **HARNESS-BLIND:** one more reproducer run, with the suggested harness, is
  queued; a second HARNESS-BLIND becomes a propose entry.
- Neither of the last two pauses the chain.

**Amended by** :ref:`ruling 24 <adr-027-ruling-24>`: a DEVICE-ONLY entry,
and a second HARNESS-BLIND, leave the queue; the bug stays on the backlog
(:need:`DEC_ADR_027_D78`).

.. _adr-027-ruling-21:

**Ruling 21 — a finished chained window is closed once its session consents
(2026-11-20).** Amends :ref:`ruling 13 <adr-027-ruling-13>`, D5 and D30 for
IDEA_062. Ruling 13 releases only a chained start that failed or that the user
closed or retried, so a session that finished well keeps its window, and the
window holds its project under one at a time. The user chose option 2 of
three: the oracle closes a finished chained window itself, but only after
asking the session in its own tab and getting its consent. In the user's
words: "Oracle can send a message and ask the session if the session is
finished and confirms that Oracle can close it, like exactly what I'm doing
with the sessions." The interview of the same day settled the rest:

- **Asking.** Once the chained session is finished (D1's teardown with its
  plan complete) and its window has been quiet for 5 minutes, the oracle
  types one line into the session's own tab, the route of D28's "continue":

  ``invariant oracle: this session has landed and the chain wants its window
  back. If you have nothing more to do, run: invariant oracle chain consent
  <project> --close   Otherwise run: invariant oracle chain consent <project>
  --not-yet --note "<why, one line>"   Answer only with that command.``

- **Answering.** The session answers by running that command, which records
  consent, or "not yet" with its note, in the chain ledger as an engine
  record. Consent is never read from transcript text.
- **On consent** the oracle closes the window through close-host's path
  (IDEA_027) and the chain starts the next work on the next tick.
- **On "not yet"** the note is kept and the oracle asks again 30 minutes
  later, three asks in all. After the third "not yet" it stops asking and
  sends the phone notice below, with the latest note.
- **On no answer**, 10 minutes after any ask with neither record made, or
  when the line could not be typed at all (no tab, a shell-only tab), one
  phone notice offers **Close** and **Leave open**, and no more asks are
  made. The oracle never closes a window silently.
- **Leave open** means the window holds its project, as D5 already says of
  any live Claude window: the oracle never asks it again, and the chain waits
  until the user closes it.
- **The user's window.** A window where the user has typed a turn since the
  teardown is the user's: it is never asked and never closed, it holds the
  project, and the user gets exactly one notice saying so.
- Every ask, answer, notice and close is in the chain ledger.

**Amended by** (built in increment 2, :need:`DEC_ADR_031_I2`) :ref:`ADR-031 ruling 2 <adr-031-ruling-2>` and :ref:`ruling 7
<adr-031-ruling-7>`: a chained session's final landing ends its own window,
and this ruling's ask, consent and notice are the fallback for a window that
did not end itself (:need:`DEC_ADR_031_D9`). The user's window, and one left
open, no longer hold the project (:need:`DEC_ADR_031_D7`).

.. _adr-027-ruling-22:

**Ruling 22 — a queue entry waits on what it names (2026-11-28).** Amends
rulings 2 and 9 and D2, D3, D10, D20, D29, D36 and D52 for IDEA_082. The
queue's order was the only dependency the chain honoured, and a brief's prose
precondition was invisible to it: Q150 started once the entry before it was
done, although the work it needed had not landed. The user's answers of
2026-11-28:

- **Finished means done, and the wait follows the work.** A dependency on an
  entry is met when that entry is ``done``. A ``failed`` entry with a live
  retry (``retry_of``) is followed to that retry; a ``done`` entry whose
  session left a remainder is followed to the carriers it named. A
  dependency that can never finish (failed with no retry left, removed, or a
  work item dropped, ``wont_fix`` or ``not_reproducible``) turns the waiting
  entry into a propose entry where it stands, with the reason and one notice;
  it is never started on its own, and the user can Start or Remove it. The
  chain goes on with other work: no pause (IDEA_078).
- **A work item's wait is its status.** It is met when the item reaches a
  state its machine marks with the ``delivered`` role: an idea's ``done``; a
  bug's ``fixed``, ``verified`` and ``closed``. A project overrides the
  states as it overrides ``mirror_states``. Naming an entry whose ref is a
  work item stores the item instead.
- **Refuse what cannot be meant.** An unknown entry id, a work-item id that
  names no item, and any cycle are refused, writing nothing, at ``queue
  add`` and at the edit verb. An already-finished dependency is accepted and
  the command says so. ``queue remove`` of an entry others wait on is
  refused, naming the waiters; the mirror never removes an entry someone
  waits on by its id.
- **Entry ids and work items only**, and the compliance-reviewer's ``THEN:``
  guidance tells a session to declare ``--waits-on`` when its successor
  needs work that has not landed.

Settled by inference and stated: a wait is not a barrier, so a waiting entry
is passed over and the first entry behind it that waits on nothing runs;
waiting is silent, and only "can never finish" notifies. Retries carry the
waits of the work they retry, a triage waits on nothing, and a start the user
asks for is never refused (D5). Waits are project-local.

**Amended by** :ref:`ruling 25 <adr-027-ruling-25>` (2026-12-11, BUG_194):
"any cycle" counts a done entry's carriers and a failed entry's retry as
links, as the wait follows them (:need:`DEC_ADR_027_D79`), and a loop already
on a queue is flagged (:need:`DEC_ADR_027_D81`); and by :ref:`ADR-038 ruling 14
<adr-038-ruling-14>`: an entry held by such a loop above what the chain would
start stops the chain for the user instead of being passed over
(:need:`DEC_ADR_038_D11`).

.. _adr-027-ruling-23:

**Ruling 23 — a work-free session yields, and the user can close an entry
(2026-11-28).** Amends rulings 9 and 12 and D15, D18, D19, D29 and D30 for
BUG_162. Every abandoned chained session counted as a failed run, so setting
aside a session that had only registered (to start other work first: one
chained session at a time) cost a failed mark, a triage at the head and the
entry's one retry; no command put a started entry back on the queue, and the
only way to close an entry by the user's ruling was a hand edit of the queue
file. The triage brief also baked in its retry's id, so a retry removed and
added again left the brief naming an entry that no longer existed. The user's
answers of 2026-11-28, all four the first option offered:

- **Work-free is read from the record alone.** A session is work-free when it
  was abandoned while still registered (the machine's initial state): no
  worktree was ever made, and it has no branch, no plan and no files.
- **A work-free abandon yields.** Its entry goes back on the queue at its own
  place, ``queued``, with no failed mark, no triage and no retry spent. And
  ``invariant oracle chain yield <project> [--to N]`` yields the project's
  chained start on purpose: it closes the window through close-host's path
  (the destructive confirm, as Retry), abandons the work-free session and puts
  the entry back at position N, else at its place. It is refused (exit 2) when
  the session did work, naming abandon or Close instead.
- **The user closes an entry done.** ``invariant queue done Qn --reason
  "<ruling>"`` marks a queued or started entry ``done`` by the user's ruling;
  a started one also drops the chain's current start and releases its
  session. No failed mark, no triage, no retry. Refused for an entry already
  done or failed.
- **The brief names only the failed entry.** The triage brief no longer
  carries the retry's id: the retry is found from the failed entry when it is
  needed. ``invariant queue remove --retry-of Qn`` removes the live retry of
  that work, refused when there is none; ``queue list`` shows "retry of Qn";
  the ``{retry}`` placeholder is retired, and a template naming it is refused
  at load, naming ``{entry}`` in its place. A retry taken off and added again
  keeps its link through ``queue add <ref> --retry-of Qn``.

Settled by inference and stated (:need:`DEC_ADR_027_D73` to
:need:`DEC_ADR_027_D77`): everything else stays a failure under ruling 9 (an
abandon after work, a teardown with the plan open, a missing record, the
window gone, the bind timeout, an interrupted reservation, a partial landing),
and a work-free session whose window closed without its abandon still fails
as gone (D72); a triage that yields is not a failed triage, so nothing pauses;
the yield is in the machine-local ledger only, and the daily cap still counts
the start; the phone gains no Yield or Done button in this ruling.

.. _adr-027-ruling-24:

**Ruling 24 — invariant writes no proposal (2026-12-02, 2026-12-04).**
Amends rulings 20 and 22 and D4, D51 and D65. In the user's words: "stop
putting proposals". Nothing in invariant makes a queue entry a proposal on its
own any more: work goes on the queue as a normal entry, or stays on the
backlog. The user's answers of 2026-12-04, each the first option offered:

- **The modes stay, the user's alone.** ``queue add --propose`` and the chain
  setting ``propose`` (``oracle.chain.queue``, ``oracle.chain.backlog``) stay
  as options the user sets by hand. No engine path, agent template or default
  brief writes either.
- **A wait that can never finish fails its entry.** The entry is marked
  ``failed`` with its reason, the user gets one notice, and the chain goes on;
  a work item it names stays on the backlog.
- **An owed or twice-blind reproduction leaves the queue.** The entry is taken
  off the queue and the bug stays on the backlog with its residue or attempts
  recorded; one notice says so.

Settled by inference and stated (:need:`DEC_ADR_027_D78`): outside an
``oracle.chain.hours`` window the user set, an ``auto`` start is withheld (a
``wait`` naming ``hours``), as :need:`DEC_ADR_038_D4` already reads, rather
than proposed. The triage prompt and the retry that copied a failed entry's
mode were withdrawn by :ref:`ADR-038 ruling 5 <adr-038-ruling-5>`, so nothing
of theirs is left to change. Nothing here pauses the chain
(:ref:`ADR-038 ruling 8 <adr-038-ruling-8>`).

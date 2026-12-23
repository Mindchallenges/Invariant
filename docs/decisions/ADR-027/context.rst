ADR-027: Context and Consequences
=================================

Context
-------

Today the next session is started by the session that ends. Its brief carries
a "then:" step, and the agent runs ``invariant oracle start-session`` (ADR-009
D16) or ``invariant session handoff`` (ADR-005) once its work has landed.
Which work comes next lives in the brief, in a memory note or in a chat
message, and an agent that forgets the step, or stops for the user, ends the
chain with nothing recording that it ended.

On 2026-11-18 the user asked to "give the control of firing the next session
to the Oracle ... when a session finishes, it will inform Oracle that work is
finished, and Oracle will decide what to run next according to the project's
plan and priorities, and starts the next session." The oracle already sees
every session in every registered project (ADR-007) and can already open a
Claude window in one (ADR-009 D16). What it lacks is a record of what comes
next, a reported end, a decision rule, and the standing permission to act on
it without a tap each time.

Consequences
------------

- What comes next is a record, not a line in a brief: the user can see and
  reorder it from the phone, and a chain that stops says why.
- The oracle gains its second standing power (after ADR-009's confirmed
  actions): starting a session without a tap, bounded by the project's
  setting and the limits, and typing one "continue" into a stalled session.
- Until increment 2 lands, sessions still start their successor by hand;
  increment 1's ``oracle next`` shows what the oracle would have done.
- From increment 2 the oracle starts queued work on its own in every
  registered project, and offers each project's first ready backlog item
  once, as a proposal. A failure costs a triage session and one retry, not a
  stopped chain (ruling 9); only a stop report, a failed triage or an empty
  queue stops it, and ``oracle chain pause`` stops it by hand.
- The repository queue gains writes from the watcher in the main checkout;
  they stay uncommitted until the next landing's memory/config sync commits
  them.
- From increment 2b nothing starts or is proposed on its own until the user
  installs the status line (``invariant hooks statusline``) or gives a
  greenlight: without a reading the weekly hold is ``unknown``. A machine
  with no session running for 30 minutes has no fresh reading either, so the
  first chained start after a quiet spell may wait for a greenlight.
- The oracle types into a running session for the first time: one
  "continue" per stall, only into a chained session's own tab. A chained
  session given up on stays parked beside the next one, so its worktree is
  the user's to land or abandon.
- From increment 3 the phone shows each project's chain and acts on it,
  every action confirmed with its command (ruling 14): the queue can be
  reordered and trimmed, a proposal started, the chain paused or resumed,
  the usage hold lifted and a stall answered without the Mac. A queue edited
  on the Mac between a confirm and its press refuses instead of moving the
  wrong entry.
- From increment 4 every alert and chain notice also reaches each phone that
  turned push on, as ciphertext through its browser's push service: the
  oracle's first notifications that leave the Mac, limited to the banner's
  own text (ruling 17). Push needs the ``invariant[oracle]`` extra and the
  page over HTTPS; on an iPhone, the home-screen app. A push that fails while
  the Mac banner showed is reported, not re-sent.
- From increment 5 every open backlog item is on its project's queue, and
  the chain works through it on its own, in rank, one at a time under the
  limits; a project opts out in its manifest. A filed bug costs a
  reproduction session before its fix, and its fix starts as soon as the
  reproduction lands red; a bug the reproduction closed leaves the queue, and
  one owing a live repro or unseen twice waits for the user as a proposal.
  The repository queue gains many entries ``added_by: backlog`` on the first
  idle tick after landing, committed by the next landing's sync.
- From increment 6 (ruling 21) a chained session that lands no longer holds
  its project until someone closes its window by hand: once the window has
  been quiet the oracle types one question into it, and closes it when the
  session answers ``invariant oracle chain consent <project> --close``. The
  oracle types into a finished session's tab, up to three times; a window the
  user typed in is never asked, and one that does not answer reaches the
  phone with Close and Leave open, never a silent close. Every attention
  record now counts the person's prompts.
- From increment 7 (ruling 22) a queue entry can name the entries and work
  items it waits on, and the chain passes it over until they are finished,
  instead of trusting the queue's order or a brief's prose; a wait that can
  never finish costs one notice and leaves a proposal, never a pause.
- From increment 8 (ruling 23) setting aside a chained session that has only
  registered costs nothing: its entry goes back on the queue, and ``oracle
  chain yield`` reorders a started entry on purpose. The user closes an entry
  done with ``queue done`` instead of editing the queue file, and a triage's
  retry can be taken off and added again without losing its link.

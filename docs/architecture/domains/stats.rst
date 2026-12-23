Stats
=====

Not an FSM either. A store with invariants and repair operations, added by
ADR-002.

+----------------------+----------------------+--------------------------+
| Invariant            | Check                | Repair                   |
+======================+======================+==========================+
| Every record parses  | Readable JSON with a | report only              |
|                      | known shape          |                          |
+----------------------+----------------------+--------------------------+
| Records match their  | Stored watermark     | ``stats refresh``        |
| source               | equals the source's  |                          |
+----------------------+----------------------+--------------------------+
| Nothing is silently  | A record whose       | ``stats archive``        |
| lost                 | transcript is gone   |                          |
|                      | is archived          |                          |
+----------------------+----------------------+--------------------------+
| Every model is       | No model outside the | report only              |
| priced               | price table          |                          |
+----------------------+----------------------+--------------------------+
| The report matches   | Fingerprint in the   | ``stats report --write`` |
| the store            | artifact equals the  |                          |
|                      | store's              |                          |
+----------------------+----------------------+--------------------------+

Selecting a record
------------------

A record is addressed by an identifier — the host session's or the invariant
session's — or by the invariant session's name, climbing the same ladder
``SessionDomain.resolve_name`` climbs: full name, bare task slug, name prefix.
It has to be the same ladder because it is the same question, and the
precedence is written down once, in ``domains/session.name_rank``, which both
callers read. The predicate beside it answers only *yes*, so a bare-slug match
and a prefix match come back indistinguishable; a caller choosing between
records needs the rung, not the answer.

Two properties are decisions rather than shape.

**A selector that matches several records refuses.** The rungs get narrower, so
a tie inside one rung is a genuine tie, and the wider rung below it must not be
allowed to break it. Taking the first hit would archive or render one session's
telemetry under another's name — quietly, since every figure in the output
would be internally consistent. The refusal lists the candidates by full name,
which carries the id and so cannot be ambiguous.

**The join is scanned, not indexed.** Records outlive the sessions that
produced them, and a name is read off the record rather than off a live
session, which is exactly why the ladder is available here at all.

One ambiguity has no remedy and says so instead of offering one: several
records carrying ONE name are one invariant session measured across several
host sessions, and no selector this domain accepts separates them. It is
unreachable today — ``_bindings`` joins the session's CURRENT binding only, so
each session claims one record — and it becomes reachable the moment the
earlier hosts recorded on ``Session.hosts`` are joined too. That join is filed
as IDEA_007 rather than taken here: mapping every id in ``hosts`` to the session
would hand ``_breakdown`` the same session id N times and report the session's
whole spend against each of N records.

What a transition records
-------------------------

Each recorded pipeline and session transition carries three fields beyond
``{from, to, reason}``:

- **``elapsed``** — seconds spent in the state just left.
- **``usage``** — the cumulative token counts observed for that host session at
  that moment: a **watermark**.
- **``usage_host``** — the host session that watermark was counted against. The
  machine's baseline carries the same pair (``usage_at_start``,
  ``usage_at_start_host``).

Per-state duration is ``elapsed`` directly. Per-state spend is the difference
between consecutive watermarks, with the machine's own starting watermark
(``usage_at_start``) as the earlier reading for the first state.

A difference is only taken between two readings of the **same** counter. A
forced rebind moves the binding mid-run, so the readings either side of it
count two different transcripts; subtracting them is well-formed and measures
nothing, and where the new transcript's total is the higher it comes out
positive and looks exactly like a measurement. Recording which counter each
reading came from is what makes that visible rather than plausible. Two
*equal* readings are declined for the same reason in the other direction: they
say nothing was written to the transcript in between, which is what a whole
subagent run looks like from the parent's side, and never that the state was
free.

Neither is a clock time, so the privacy rule is satisfied by construction
rather than by scrubbing. The anchor ``elapsed`` is measured against is
*derived*, not stored — a pipeline's is ``started`` plus every ``elapsed`` since,
and a session's is the heartbeat it already stamped — so no second timestamp
was added to make this work.

This is a better design than the timestamp it replaces and not only a
compliant one. Attributing spend by comparing a response's timestamp against a
transition's has a boundary problem: a response spanning a transition must be
assigned to one side arbitrarily, and the arbitrariness is invisible in the
output. A watermark has no boundary; a subtraction of two counts is exact.

The cost is a **permanent asymmetry**. Every transition recorded before this
existed has neither field and can never acquire one, because the information
was not merely unstored — it was never observed. One entry missing ``elapsed``
makes the whole machine's breakdown unavailable rather than partial, and the
report says "no breakdown available" explicitly. Never a zero, and never a
blank: a blank invites the reader to conclude the work was free.

That sentence is reserved for that case. A machine that has not left a state
yet, and a session that has never started a pipeline, also have no breakdown —
and neither of them lost anything, so neither is told it predates the
instrumentation. The report says which of the three it is, because a stated
wrong cause is harder to catch than an absence: the reader has been given a
reason and stops looking for one.

Storing what was measured, not when
-----------------------------------

A stats record holds durations and a bare date and no timestamp of any kind.
The host's transcript timestamps are read at the boundary, turned into a wall
duration, an active duration and a date, and discarded. The cache key is a
content fingerprint rather than a modification time, for the same reason: an
mtime is a stored clock time, and it answers the wrong question anyway — the
cache asks whether the source changed, not when.

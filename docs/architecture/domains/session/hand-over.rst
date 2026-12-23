Handing off: an event, not an edge
==================================

``invariant session handoff --note "<line>"`` is how a session hands its work to
the next host session: the note is privacy-scanned and recorded on
``handoffs``, and a new Claude Code session is launched in the main checkout with
the note as its first prompt (ADR-005). The machine above is unchanged by it,
and that is the decision rather than an omission.

A handoff changes nothing the machine governs — no worktree, branch or gate —
so it is legal in **every** state, terminal ones included. That matters,
because the documented place for it is after ``merged`` and ``torn_down``, where no
edge exists to walk. It is recorded the way a resume is, as a standstill row in
``history`` (``from`` equal to ``to``, carrying ``handoff: <name>``), and it passes and
forces no gate. A finished session is saved and NOT re-registered: the registry
indexes sessions in flight, and teardown removed this one from it.

Which session a handoff belongs to, most reliable first:

1. An explicit ``--id``, else ``INVARIANT_SESSION_ID``.
2. A session the call PROVES — any attribution route except ``origin``.
3. Otherwise the most recently moved session registered at or above the
   working directory, in ANY state, preferring one bound to this host now or
   earlier (``handoff_candidate``). This is a guess, so the command prints which
   session it recorded on.

Where nothing is bound, the greeting and ``invariant context`` show the newest
**unconsumed** handoff recorded here (``latest_handoff``) while it is younger
than ``session.plan_stale_days`` — derived on every read, like the stand-down's
expiry, so nothing has to run for an old note to stop being offered.

A note leaves the offer three ways
----------------------------------

Freshness was the only exit at first (ADR-005 D5), so a note went on being
offered — to every unbound greeting here, including the one in the very host
session launched to act on it — for most of its life after the work was already
in flight. Two exits were added beside it (IDEA_008, ADR-005 D6), and each
consumes **one** note:

.. mermaid::

   stateDiagram-v2
       [*] --> offered: session handoff --note (recorded)
       offered --> claimed: first start / resume in the host its token names
       offered --> dismissed: session handoff --dismiss
       offered --> stale: older than session.plan_stale_days (derived, nothing writes)
       claimed --> [*]
       dismissed --> [*]
       stale --> [*]

- **Claimed — by the token the launcher set.** The launched line is
  ``exec env -u … INVARIANT_HANDOFF=<session-id>:<at> /bin/sh <launch file>``,
  and the launch file enters the main checkout and runs ``claude`` (BUG_075,
  IDEA_035, BUG_129), so the variable reaches that
  one ``claude`` process and every hook it spawns. On the
  PostToolUse that brackets the host's first ``session start`` or
  ``session resume`` — the binding path under "Host binding" above —
  ``claude_code`` reads it and calls ``SessionDomain.claim_handoff``, which marks
  EXACTLY that note. Not at ``SessionStart``, which must not write. The first
  claim wins; the host keeps the variable for its whole life, and every later
  claim with it is a no-op.
- **Dismissed — by hand.** ``session handoff --dismiss`` marks the note the
  greeting is showing, recorded as ``dismissed`` rather than ``claimed``, so the
  history says nobody acted on it.
- **Stale — unchanged.** Still derived on every read.

There is deliberately **no** "any start after ``at`` consumes" fallback. A note
launched by hand carries no token, and a time window would silence a note on
behalf of an unrelated session that merely started later in the same project
— which is the duplicated-work failure this exists to remove, inverted. Such a
note leaves by dismissal or staleness. Consumption is per note, so a handoff
recorded after the one a session claimed is still offered.

The marker lives on the entry — when, ``how`` (``claimed`` or ``dismissed``), the
consuming invariant session and host session — and the entry stays on
``handoffs``: the list is history, not a queue to pop. The write lands on the
HANDING-OFF session's record, which is usually torn down by then, so it takes
the handoff's own shape: a standstill row in ``history`` (carrying
``handoff_consumed: <name>`` and ``how``), saved and never re-registered, passing
and forcing no gate. A hook that cannot read the record, or a token that names
nothing, changes nothing and fails nothing — the note simply goes on being
offered.

Reporting how it ended: an event too
------------------------------------

``invariant session report --outcome done|blocked|needs-user|working|stuck [--note]``
(:need:`DEC_ADR_027_D1`, :need:`DEC_ADR_027_D11`) takes the handoff's shape
for the same reasons: it changes nothing the machine governs, so it is legal
in every state, torn down included, and is recorded as an entry of
``reports`` and a standstill row in ``history`` (carrying ``report:
<outcome>``), passing and forcing no gate. A finished session is saved and not
registered again. It finds its session as a handoff does, and its note goes
through the same vetting (``vet_line``). ``reports`` is under the round-trip
contract: a record without it loads with an empty list, and an older build
writes it back untouched (BUG_061).

The oracle reads it. A session torn down with its plan complete has ended as
``done`` with nothing written (ADR-027 ruling 1); a report covers the other
endings. ``done`` on a session not yet torn down means "my part is finished",
and the chain still waits for the teardown. Since ADR-038 increment 2
(:need:`DEC_ADR_038_D9`, :ref:`ruling 8 <adr-038-ruling-8>`) no report pauses
anything: ``stuck``, ``blocked`` and ``needs-user`` raise the ``stuck``
status on the session's row while they are its latest report, and
``working`` answers the oracle's health check and changes nothing. A later
``working`` or ``done`` report clears the status. Until then ``blocked`` and
``needs-user`` paused the project's chain.

How a session lands: two modes, asked rather than remembered
============================================================

A session that outlives its host lands **once**, at the end of the plan, and
every increment before that ends at a commit. Which of the two a given run is
doing is a question with a recorded answer, and the reviewing agent asks the
engine for it — ``invariant session plan show --json``, whose ``planned`` and
``complete`` keys exist for exactly this consumer:

+-------------+--------------+-----------+-----------------------------+
| ``planned`` | ``complete`` | Mode      | What the run does           |
+=============+==============+===========+=============================+
| ``false``   | ``false``    | FINAL     | commit, merge, sync,        |
|             |              |           | teardown — the behaviour    |
|             |              |           | that predates the plan      |
+-------------+--------------+-----------+-----------------------------+
| ``true``    | ``false``    | INCREMENT | commit and stop; the        |
|             |              |           | session stays open          |
+-------------+--------------+-----------+-----------------------------+
| ``true``    | ``true``     | FINAL     | the run that closed the     |
|             |              |           | last deliverable is the run |
|             |              |           | that finishes the session   |
+-------------+--------------+-----------+-----------------------------+

Three properties are decisions rather than shape.

**It is asked, not told.** Before this, the reviewing agent's Definition of Done
was commit → merge → teardown unconditionally, and holding a session open across
several increments meant pasting a paragraph into every invocation that said not
to merge. That is prose-as-control-flow — remembered or not, with nothing
recording which — in the library whose whole argument is that discipline
belongs in state a script owns. Five increments of this repository's own session
work rested on a human retyping it.

**The unplanned session lands, and that is why the two keys are separate.** A
session with no plan is *unplanned*, not *unfinished*, so it takes the
pre-existing behaviour. Collapsed into one flag the two cases are
indistinguishable, and every project that keeps no checklist would defer its
merge forever — which is the same failure ``core.plan.progress`` computes
``complete`` once to avoid, one layer up.

**An engine that cannot answer falls back to FINAL.** Where the command fails or
no plan record exists, the run merges and says so. The opposite default sounds
safer and is not: it parks every run of every project silently, and unmerged
work on branches looks exactly like the tool working.

The state machine above is unchanged by this, and it is worth saying why the
absence of an edit is the right outcome. An INCREMENT run never enters
``reviewed``: it commits, rebases, marks its deliverables, and stops — which the
diagram already draws as ``working --> working: commit (local, granular)``. The
loop was there for granular commits within one host session; a plan makes the
same loop span several. A mode that needed a new edge would be a mode the
session machine had never modelled.

What the two modes do change is which gates a run meets. An increment never
reaches ``session.deliverables_complete`` — an entry gate on ``reviewed`` and on
``merged`` — because it never attempts either transition, which is the gate
working rather than being avoided: it refuses a landing, and no landing is being
claimed. ``session.work_would_be_stranded`` is the one that stays live between
increments, and it abstains on an open plan that moved recently, so an increment
that marked a deliverable done has clocked the very touch that keeps the closeout
quiet. The pair documented above as duals is what makes a parked session legal
and a half-done merge illegal at the same time.

**Only a landing needs the turn** (:need:`DEC_ADR_046_D16`). An increment takes in the main branch
with ``session sync`` whenever it likes; a final run takes the turn first and keeps it until its merge:
:doc:`/architecture/functions/one-landing-at-a-time`.

Teardown will not remove the ground under the caller
----------------------------------------------------

Teardown's other two preconditions are git questions — a clean tree, and a
safe ``git branch -d``. Neither asks whether anything *outside* git is standing
in the directory, and git will remove one that is occupied (BUG_009). When the
occupant is an agent host the result is not an inconvenience: that host's own
worktree isolation refuses every subsequent shell call and orders the caller
back into the path just deleted, and the commands that would repair it sit
behind the same refusal. The deadlock is self-sealing, so this is a **refusal**
rather than a warning — there is no in-band recovery to scroll past it into.

The precondition is a conjunction, and each half is what keeps the other
honest:

+----------------------+----------------------+----------------------+
| Half                 | Alone it would       | Why it is measurable |
+======================+======================+======================+
| The binding is       | refuse every healthy | it is the model      |
| **live** —           | teardown: a session  | above, read from the |
| ``host_session_id``  | ending the           | record before        |
| set, ``host_ended``  | documented way is    | anything is removed  |
| false                | bound to the very    |                      |
|                      | host session running |                      |
|                      | the teardown, and    |                      |
|                      | ``SessionEnd`` has   |                      |
|                      | not fired because    |                      |
|                      | that host is still   |                      |
|                      | alive                |                      |
+----------------------+----------------------+----------------------+
| The worktree is      | refuse a cleanup     | the caller's own     |
| **occupied** — the   | that only costs one  | working directory,   |
| caller is standing   | ``cd``, because with | which under a 1:1    |
| inside it            | the binding already  | binding identifies   |
|                      | spent there is       | that session's host  |
|                      | nobody left to       |                      |
|                      | strand               |                      |
+----------------------+----------------------+----------------------+

Occupancy is measured from the **caller's** working directory because that is
the only evidence there is. The binding is a scalar with no notion of where
its host stands (BUG_010), so a *different* host wedged in this worktree stays
invisible; closing that needs the binding to record a location, not a wider
predicate here. ``--force`` remains for the deliberate case, in the same shape
as every other override in this domain.

The reads must happen **before** the removal, which is a real constraint
rather than a stylistic one: teardown reads ``host_session_id`` afterwards
anyway — twice for the transition's telemetry watermark, once when the record
is serialised — and a check satisfied by those reads would be a precondition
that ran after the thing it was guarding.

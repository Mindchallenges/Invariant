The two gates the plan arms, and why they are duals
===================================================

The plan exists so a session can outlive its host. That model breaks both
closeout questions unless they are asked as a pair:

+------------------------------------+----------------------+----------------------+
| Gate                               | Fires at             | Asks                 |
+====================================+======================+======================+
| ``session.work_would_be_stranded`` | ``stop``, every turn | are these commits    |
|                                    |                      | abandoned, or        |
|                                    |                      | parked?              |
+------------------------------------+----------------------+----------------------+
| ``session.deliverables_complete``  | entering             | did the session      |
|                                    | ``reviewed`` and     | finish what it said  |
|                                    | ``merged``           | it was for?          |
+------------------------------------+----------------------+----------------------+
| ``session.brief_accounted``        | entering             | did the session say  |
|                                    | ``reviewed``         | what of its queue    |
|                                    |                      | entry's brief landed,|
|                                    |                      | and what carries the |
|                                    |                      | rest?                |
+------------------------------------+----------------------+----------------------+

**``work_would_be_stranded`` abstains exactly where ``deliverables_complete`` has
something to hold.** An open plan that moved recently is ``clean`` at the closeout
— the work is parked against a recorded promise, and under the multi-host model
that is the *resting* state at the end of every increment, not a defect. The
same open plan is a refusal at the landing boundary, because merging is the
claim that the session is over. Cold is the one case the closeout still refuses
on: the threshold is ``session.plan_stale_days``, drawing the line between "paused
over a weekend" and "abandoned". Reversed, the two would fight — a gate firing
on every parked turn is a gate that teaches people to ignore it, and a merge
that lands a half-done checklist is the thing the checklist was written to stop.

An **empty** plan is ``na`` at both, deliberately, and ``na`` rather than ``clean``:
an empty plan is not "the plan is finished", it is "no plan was made". ``clean``
would be a vacuous green on a gate guarding the merge, and ``fail`` would make a
checklist mandatory for every one-line chore — a gate legitimate work must
override routinely is what teaches people to reach for ``--force``. The skip names
``invariant session plan add``, the command that would arm it, rather than "not
applicable here" (BUG_027).

``session.deliverables_complete`` is an **entry** gate on both ``reviewed`` and
``merged``. Both, because ``reviewed`` can be re-entered from ``working`` and the
merge is the irreversible step, so guarding only the reviewable step guards
nothing once the work moves on from it — the same argument ``pipeline.complete``
carries in the machine file. *Entry* rather than exit, so the
``reviewed -> working`` retreat stays walkable: a session that discovers more is
owed must be able to go back and do it without first satisfying the gate that
says it is all done (BUG_037).

``session.branch_is_current`` is the third, and the one that is ``warn`` in every
profile. The model has always said "rebase onto the local base after every
commit"; nothing owned it, so a branch discovered it was behind at the
fast-forward merge — the one step where the fix costs a rebase of work already
declared done. It stays advisory because a stale branch costs a rebase and never
data, and a ``block`` whose trigger is *somebody else's commit* is one the person
holding it cannot prevent. It reads ``commits_ahead(root, base, branch)``: the
same helper as the closeout rule with the arguments the other way round, which
is the whole rule.

The fixes all three name — ``invariant session plan add|done|remove|show`` and
``invariant session sync`` — are the CLI surface over the plan; the rules landed
with the domain that answers them and the commands followed one increment
later. A fix naming a command that does not exist yet was a forward reference
on purpose: the alternative was a gate that refuses and suggests nothing.

The reference is closed, and what keeps it closed is a test rather than a
memory. A ``fixes`` line is a string literal, so a renamed subcommand breaks it
silently and the only reader who finds out is somebody already stopped at a
blocking gate. ``tests/test_cli.py`` reads every ``invariant …`` command named in
``core/rules`` and in ``domains/session`` and puts it through the real argument
parser, so a fix that cannot be run is a failing test.

The plan is a **field, not a file**. It is per-session, it is read on the same
turn as the state it qualifies, and it is small, so a second document under
"Storage layout" would buy a second thing to keep consistent and a second thing
to lose. That section is unchanged by this: the layout is per-session JSON plus
the locked registry, and the plan is part of the per-session JSON.

``session.ff_merge_target`` deserves its comment: merging a branch while standing
inside that branch's own worktree merges it into itself and the follow-up push
pushes an unchanged target. Both commands exit zero. The failure is invisible
without a check, which is exactly the class of problem this library exists for.

Both it and ``session.own_file_set_only`` ask git a question, and "git could not
answer" is not an answer: the underlying helpers (``in_linked_worktree``,
``staged_files``) return ``None`` on an unreadable repository and the rules FAIL on
it, in the same do-not-relax convention as ``branch_files`` and ``unpushed_files``.
They used to default to ``False``/``[]``, which read as "running from the main
checkout" and "0 staged file(s), all declared" — a clean pass exactly when
nothing had been checked (AUD-07).

**The machine's gates hold on every route.** ``SessionDomain._advance`` — the
one function every session transition passes through, whether it was reached
by ``session review``, ``session merge``, ``session isolate``, or the generic
``session transition`` — evaluates the exit gates of the state being left and
the entry gates of the state being entered, exactly as ``PipelineDomain.advance``
always has. The gates used to be read by two hardcoded CLI call sites only, so
``session transition reviewed`` then ``merged`` walked the lifecycle with zero
gates, ``session.named_after_isolating`` was a gate no code path evaluated, and
``session.push_enabled`` lived a second life as a hardcoded ``if`` inside the push
command (AUD-05). Three consequences of the one-route design:

- **An entry gate runs while the record still reads the previous state.** A
  rule attached as an entry gate must not abstain on the source state —
  ``session.named_after_isolating`` abstained on ``registered`` and so could never
  fire on the only edge it guards (AUD-14).
- **A forced transition past a blocking gate records the override** — which
  gates were forced, and why — on the session record, next to the structural
  overrides. Silent is not an option the API has.
- **Commands with an irreversible step ask first.** ``session merge`` and
  ``session push`` evaluate the same gate list through ``SessionDomain. pending_gates`` *before* touching git, because refusing the transition after
  the merge or push has run would leave git and the record disagreeing. The
  pre-flight and the transition read one list from the machine, so they cannot
  drift.

The rules that also fire from the pre-tool-use hook on raw git commands
(``session.ff_merge_target``, ``session.push_barrier``) are told which question
they are being asked: a transition *entering* ``merged`` or ``pushed`` carries the
``merging`` / ``pushing`` context, so those gates judge the machine transition
rather than parsing an empty command string and abstaining.

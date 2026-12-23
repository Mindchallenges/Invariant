What the record carries beyond the state
========================================

Four fields exist so that a session can outlive the agent-host session that
started it. None of them needs a migration, in either direction: every field
has a default, so a document written before they existed loads with an empty
plan, no recorded hosts and a zero resume count and behaves exactly as it did
— and a document carrying them is written back INTACT by a build that has
never heard of them, which is the half that had to be added (BUG_061, and the
round-trip contract under Storage layout below).

+-------------------+--------------------------------------------------+--------------------------------------+
| Field             | Holds                                            | Read by                              |
+===================+==================================================+======================================+
| ``plan``          | The deliverable set this session owes, in the    | ``core/plan``, through four derived  |
|                   | order it was recorded:                           | properties on the record             |
|                   | ``{"n", "title", "done", "done_at"}`` per entry  |                                      |
+-------------------+--------------------------------------------------+--------------------------------------+
| ``plan_touched``  | When the plan last MOVED                         | the resumable ordering, and          |
|                   |                                                  | ``session.work_would_be_stranded``'s |
|                   |                                                  | staleness check                      |
+-------------------+--------------------------------------------------+--------------------------------------+
| ``resumed_count`` | How many host sessions picked this one up        | the report                           |
+-------------------+--------------------------------------------------+--------------------------------------+
| ``hosts``         | Every host session bound to it BEFORE the        | provenance                           |
|                   | current one, oldest first                        |                                      |
+-------------------+--------------------------------------------------+--------------------------------------+
| ``handoffs``      | What it told the NEXT host session:              | the greeting and                     |
|                   | ``{"note", "name", "at", "state"}`` per          | ``invariant context``, when nothing  |
|                   | ``session handoff``, plus                        | is bound                             |
|                   | ``"consumed": {"at", "how", "session", "host"}`` |                                      |
|                   | once the note was claimed or dismissed           |                                      |
+-------------------+--------------------------------------------------+--------------------------------------+
| ``reports``       | How it said it ended:                            | the oracle's scan, onto the          |
|                   | ``{"outcome", "note", "at", "state"}`` per       | session's row (``report``)           |
|                   | ``session report`` (ADR-027 D1, D11)             |                                      |
+-------------------+--------------------------------------------------+--------------------------------------+

``handoffs`` is the fifth, added with ``session handoff`` (ADR-005) and under the
same no-migration contract. Its ``consumed`` key (IDEA_008) is under it too, one
level down: an entry without the key is unconsumed, so every entry written
before it existed reads exactly as it did.

``legs`` is the seventh (ADR-014 D5, increment 4a), under the same contract.
A store project's session carries one store leg, ``{"kind": "store", "root",
"started_at_sha", "lock_spans"}``; an in-repo session's list stays empty.
``started_at_sha`` is the store's ``HEAD`` when the session was started, written
by ``session start`` itself (:need:`DEC_ADR_014_B142`), so the store files the
session's change touched can be told from the store's history; a session started
before BUG_142's fix, or in a store with no commit yet, has none. A span opens when a
unit is granted (``lease``, ``unit``, ``acquired_at``, ``acquired_at_sha``, the
store's ``HEAD``) and closes at release (``released_at``, ``released_at_sha``,
and ``changed``: the unit's paths that differ across the span, empty when
nothing was written). Both are entered from the lease record: an open span from
the unit the lease holds, a closed one from the note the release left there
(``owed``,
:doc:`/architecture/system/where-things-are-kept`), so a unit gained by hand-over is entered the next
time the session's own command reads it. A span closed
by a back-off carries ``backed_off``; one taken from the session carries
``taken_over``, ``taken_by`` and ``reason``; one freed by landing, teardown or
abandoning carries ``uncommitted``, the unit's paths left dirty in the
store's checkout. Who wrote a store commit is not recorded on the commit: a
span's sha range and its unit's paths say it, since units never overlap and
only the holder writes a unit (:need:`DEC_ADR_014_I4A`).

``store_pull`` is the eighth (ADR-014 D7, increment 5a), under the same
contract: how the store's last pull went for a store project's session,
``stale`` when session start, resume or ``docs lock`` could not reach the
store's remote and carried on with the local copy, ``current`` once a pull
reached it, and null when no pull ran (an in-repo project, or
``sync.pull_at_start: false``). ``session status`` names a stale one and the
command that pulls again. Written by the CLI after it pulled
(``SessionDomain.record_store_pull``); a hook never pulls.

``landing`` is the ninth (ADR-014 D6, increment 5b), under the same contract:
where each leg landed, for a store project's session, ``{"store", "repo",
"failed"}``. ``store`` is the store's sha at the release that left the session
holding no docs-lock unit, and goes back to null when it takes a unit again;
``repo`` is the base's sha after the merge; ``failed`` is the last repo merge
that failed, ``{"at", "detail", "head", "base"}``, cleared when the merge
lands. The record's ``landing_state`` reads it: ``docs_landed`` (docs landed,
code pending), ``half_landed`` (the same after a failed merge), ``landed``, or
none. Null for an in-repo session, and for a record written before it
existed. Written by the CLI's release and merge through
``SessionDomain.docs_unlock``, ``record_repo_failure`` and
``record_repo_landed``; ``session status`` names it.

The final landing joins that record (ADR-031 increment 1,
:need:`DEC_ADR_031_D2`, :need:`DEC_ADR_031_I1`): ``session teardown`` of a
session with no deliverable open adds, in the save that moves it to
``torn_down``, ``at`` (the heartbeat that save stamps), ``host`` (the bound
host session id), ``prompts`` (the person's prompt count from the host's
attention record, ``null`` when it cannot be read), ``background`` (the ids
of that record's open background entries, ``null`` likewise), ``carrier``
(``{"kind": "main"}`` or ``{"kind": "task", "id"}``, the work that ran the
teardown, ``null`` until the host's hook writes it; the same hook has the
attention ledger hold a ``task`` carrier until it hands back,
:need:`DEC_ADR_042_D1`), ``exit`` (``scheduled``,
``kept_open``, ``no_closer``, ``off`` or ``not_chained``), ``wait`` (seconds),
and ``outcome`` and ``outcome_at`` (``users``, ``ongoing``, ``unread``,
``ended`` or ``failed``, and since ADR-038 increment 1 ``withheld``,
``unbound`` or ``asked``, :need:`DEC_ADR_038_I1`; null until the landing
closer, since ADR-038 the hand-over, writes it, once, with a
standstill row ``landing <outcome>``). The part carrying ``exit`` is
``Session.final_landing``; ``landing_state`` reads only ``store``, ``repo``
and ``failed``, so the two never answer for each other. A teardown with a
deliverable open writes none. Written by ``SessionDomain.teardown`` (given
the CLI's ``LandingStamp``), ``record_landing_carrier`` (the host's
``PostToolUse``) and ``record_landing_outcome`` (the hand-over,
``cli/session_next``, through the domain).

``created`` is the eleventh (ADR-031 increment 1, :need:`DEC_ADR_031_D12`),
under the same contract: the epoch ``session start`` registered the session
at. ``oracle chain status`` counts the records created on the machine's local
day; a record written before it existed carries ``0.0`` and is not counted.

``migrate`` is the tenth (ADR-014 D12, increments 7a and 7b,
:need:`DEC_ADR_014_I7A`, :need:`DEC_ADR_014_I7B`), under the same contract:
the move a ``store migrate`` session carries, ``{"to", "store", "identity",
"wiring", "roots", "finished"}``: the home it moves to (``store`` or
``repo``), the store's main checkout, the key the store lists the repository
under, which wiring (``hooks``, ``agents``) changes form once the repository
leg lands (committed to local, or local to committed), the relative roots
that moved, and when the move finished (null until then). A migrate session keeps
its ``landing`` record whichever home the tree in hand resolves to: its
main checkout reads ``.claude/invariant.yaml`` until the merge, while its
store leg has already landed, so a failed merge leaves it half-landed and
``session merge`` or ``session resume`` finishes it. Null for every other
session. Written by ``SessionDomain.record_migrate``, ``record_store_landed``
and ``finish_migrate``. While it is under way, ``<state root>/migrate.json``
names the session (``{"session", "to", "store", "identity", "worktree"}``),
which ``Manifest.locate`` reads to name it and its worktree when a store does
not list the repository; the marker goes when the move finishes or the
session is abandoned. Mid-way through ``--to repo`` the main checkout finds
neither home, since the store no longer lists the repository and the
manifest lands with the merge; ``session merge`` and ``session resume`` read
the marker's worktree there and resolve the project from it, so the move is
finished from the main checkout (:need:`DEC_ADR_014_I7B`).

``decisions`` is the sixth (ADR-018 D9, increment 5), under the same contract:
the decisions the session made, ``{"n", "id", "draft"}`` per ``session decisions`` entry, numbered as the plan is. An entry with no ``id`` is a draft.
``docs.decisions_recorded`` reads it at the landing (the docs gates, below),
and a record written before it existed reads as declaring nothing.

``brief`` is the twelfth (ADR-031 increment 7, :need:`DEC_ADR_031_D17`),
under the same contract: the account a session a started queue entry names
gives of that entry's brief, ``{"state", "left", "carried_by", "entry",
"at"}``. ``state`` is ``met`` or ``left``; ``left`` is the one line of what
did not land and ``carried_by`` the open queue entries or backlog items that
carry it (both empty for ``met``); ``entry`` the queue entry it answers.
``null`` until ``session brief`` writes it, and a later account replaces it.
``session.brief_accounted`` reads it at the merge and ``chain.session_end``
after the teardown. Written by ``SessionDomain.record_brief``.

``syncs`` is the thirteenth (:need:`DEC_ADR_046_D17`), under the same contract: the account ``session
sync`` keeps of each time it took in the base branch, oldest first. ``{"at", "from", "onto", "came_in",
"same", "changed", "gone"}``: ``from`` and ``onto`` are the commits of the base branch the session's
change stood on before and after; ``came_in`` the files that differ between them; ``same``, ``changed``
and ``gone`` the files of the session's own change that are the same as before, are not, and are no
longer part of it. Only the newest entry keeps the lists of files, the older ones their two commits. A
rebase made by hand adds none. Written by ``SessionDomain.record_sync``; read by the reading of a moved
ruleset, by ``session.tested_as_landed``, and by whoever asks what came in.

Three properties of that set are decisions rather than shape.

**A deliverable's number is never reused.** ``plan_add`` takes ``max(existing) + 1``
rather than ``len + 1``, so ``plan done 3`` means the same thing after a
``plan remove`` as it did before one. The cost is gaps in the sequence, which are
cheap and visible; the alternative costs a command that acts on the wrong entry
and looks like it worked.

**``plan_reopen`` and ``plan_remove`` exist from day one.** ``session files add``
shipped without a ``remove``, and the result was a declared set with no way back
— a path nobody could delete blocking the review boundary until the missing
command was written (BUG_057). A ``done`` that cannot be undone is that defect one
field over, against a gate that blocks a turn.

**``plan_touched`` is deliberately not ``heartbeat``.** The heartbeat anchors the
per-transition ``elapsed`` telemetry below, so stamping it on a checklist edit
would shorten the next transition's recorded duration by however long the edit
happened to be after the last one: a plan edit silently rewriting the record of
what a *state* cost.

There is a second reason, and it is what makes the field load-bearing rather
than merely tidy. ``session.work_would_be_stranded`` refuses on a **cold** plan,
and a ``block`` must be clearable by the commands its own fixes name. ``plan_done``,
``plan_remove`` and ``plan_reopen`` each stamp ``plan_touched``; had the plan reused
``heartbeat``, the one way to clear that gate would have been to stamp the anchor
of the ``elapsed`` measurement — a gate satisfiable only by corrupting a number.
The staleness reading is ``max(plan_touched, heartbeat)``, so a session moving
through its lifecycle counts as alive without touching its checklist, and **both
clocks at zero reads as fresh**: every record written before the field existed
carries ``0.0``, and failing on missing data would fire a blocking gate on all of
them at once, at ``stop``, the surface with the least room to be wrong.

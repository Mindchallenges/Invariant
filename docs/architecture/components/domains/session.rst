``domains/session``
===================

.. comp:: ``domains/session``
   :id: COMP_DOMAINS_SESSION
   :part_of: SUB_USE_CASES

   identity, isolation, the push barrier, teardown, and the
   handoff note a session leaves for the next host session. Multiple
   sessions coexist on one machine, which the locked registry mediates, and
   one session is many processes, so each write of its record holds the
   record's lock across load and save (``_changing``, BUG_108,
   :need:`DEC_ADR_046_B108`); no other module writes one. A transition
   goes through ``_advance``, which enters only a state the machine declares,
   forced or not, and lets force leave one it does not
   (:need:`DEC_ADR_001_B138`); ``reap_stranded`` and ``repair`` abandon a
   session whose worktree is gone without it (``_abandon_lost``). A session can
   be started parked (``start(parked=True)``, ADR-016 ruling 9): no host bound,
   a fresh identifier, recorded as put down so ``resume`` picks it up. It keeps
   the decisions a session declares (``decisions_add``, ``decisions_resolve``,
   ``decisions_remove``, ADR-018 D9, increment 5), an id checked against the
   decision types' prefixes through ``core/needs``; ``docs.decisions_recorded``
   reads them at the landing. It keeps a session's legs (ADR-014 D5,
   increment 4a): the repository leg is the record's own ``worktree``,
   ``branch`` and ``base``, and a store project adds a store leg, written at
   ``start`` with ``started_at_sha``, the store's ``HEAD`` then
   (:need:`DEC_ADR_014_B142`), whose
   ``lock_spans`` it opens and closes as the session's docs-lock units are
   granted and released (``docs_lock``, ``docs_unlock``, ``docs_wait``,
   ``docs_take_over``), always by bringing the record level with the lease and
   what the lease owes it (``_deliver``), the previous holder's record after a
   takeover included, in whichever repository's state root it lives; landing,
   teardown and abandoning release every unit (``release_docs_lock``).
   Whether a holder's host is alive is the CLI's injected ``host_alive``.
   Increment 4b: the host's on-access grant, made for a session the call
   proves, with the heartbeat and the store leg brought in line with the
   lease record (``docs_access``); the lease and unit a read is recorded under
   (``docs_read_lease``); the hooks' heartbeat (``docs_heartbeat``); and what
   the turn context tells a session about its lease, read only
   (``docs_notice``: units passed to it, held, queued for). Increment 4c-2:
   a CLI write into a store's policy (``docs_write``), the on-access grant
   for every path a ``guidelines render``, ``guidelines baseline`` or
   ``init``'s starter is about to write, refusing the whole write when a unit
   cannot be had, and with no session admitting only units nobody holds or
   queues for.
   Increment 5a: how the store's last pull went (``record_store_pull``,
   ``store_pull``: ``stale`` after an offline pull, ``current`` after one that
   reached the remote), recorded by the CLI after it pulled (ADR-014 D7).
   Increment 5b: the landing record (ADR-014 D6, ``landing``,
   ``landing_state``): ``landing.store`` set by the release that leaves the
   session holding no unit (``docs_unlock``, after ``docs_releasable`` and the
   CLI's pull) and cleared when a unit is held again; a failed repo merge and
   the merge that lands (``record_repo_failure``, ``record_repo_landed``); the
   check of the record against the store before a finish
   (``store_landing_mismatch``, ``record_landing_override``); and ``abandoned``
   held while the docs landed and the code did not, unless forced, naming the
   store commits that stay (``landed_store_commits``), which ``reap_stranded``
   and ``repair`` respect. The repo merge's git steps stay the CLI's.
   ADR-014 increment 7a: a ``store migrate`` session's move
   (``record_migrate``, ``migrate``, with the marker ``core/storemigrate``
   keeps), whose landing record is kept whichever home the tree in hand
   resolves to (``store_root_of``, ``record_store_landed``), finished once its
   repository leg lands (``finish_migrate``) and its marker cleared when it is
   abandoned.
   ADR-021 increment 1: the project's steps due on an edge, run through
   ``domains/steps`` before the edge's gates read them (``run_steps``:
   ``session.before_merge`` into ``merged``, ``session.before_teardown``
   into ``torn_down``; ``transition(run_steps=True)``, which a forced edge
   skips); and ``teardown`` asking ``torn_down``'s gates before it removes
   anything, a refusal removing nothing, the advance reusing those verdicts
   (``_advance(judged=...)``). ADR-021 increment 2: the
   ``session.after_merge`` steps, run once the session is ``merged``
   (``run_after_merge``, which ``session merge`` calls after the
   fast-forward); their rules ride ``torn_down`` as the hold, judged and
   never run there, a merged session whose branch was deleted by hand
   included (BUG_144, :need:`DEC_ADR_021_B144`): the run it records at the
   merge carries the session's id, which is how the hold finds the merge
   without the branch.
   ADR-027 increment 1 (:need:`DEC_ADR_027_D1`, :need:`DEC_ADR_027_D11`):
   ``record_report``, how a session ended (``done``, ``blocked``,
   ``needs-user``), an event like a handoff, on the record's ``reports`` and
   as a standstill row, in any state; and ``vet_line``, the one check a
   handoff note, a report note and a queue entry's ``ref`` and ``brief`` go
   through. ``vet_text`` is the same check for words that may have several lines,
   the user's own for a task (:need:`DEC_ADR_045_I26C`).
   ADR-031 increment 1 (:need:`DEC_ADR_031_D2`, :need:`DEC_ADR_031_I1`):
   the final landing, written by ``teardown`` from the CLI's ``LandingStamp``
   in the save that moves a session with no deliverable open to
   ``torn_down`` (``Session.final_landing``); its ``carrier``, written once
   by the host's hook (``record_landing_carrier``); its one ``outcome``,
   written by the landing closer through the store alone
   (``record_landing_outcome``, ``landing_of``); and ``created``, when the
   session was started, which ``oracle chain status`` counts.
   The account of a sync (``record_sync``, :need:`DEC_ADR_046_D17`), on the
   record's ``syncs``, which ``domains/landing`` hands it.
   Tasks side by side (:need:`DEC_ADR_046_D22`, :need:`DEC_ADR_046_I7`): ``isolate`` asks
   ``session.parts_declared`` before it makes the worktree, since the edge's gates are asked after;
   ``set_aside`` ends the session of a task that was put back, its plan moved into its history, so
   that it reads as work-free (:need:`DEC_ADR_027_D73`).
   The one-shot grants (``grant_override``, ``clear_override``,
   ``consume_override``): one naming a guideline is refused as
   ``core/rules.guideline_override_refusal`` answers over the running
   pipeline, and one the user gave over an overturn records it as ``over``
   (:need:`DEC_ADR_040_B203`).
   ``setting_facts`` and ``mac_settings``, which the CLI injects, go to the
   gates' ``RuleContext`` for ``config.changes_signed`` at a merge
   (:need:`DEC_ADR_045_I17`).
   ``ways_past`` and ``step_held`` (:need:`DEC_ADR_044_I2`): the ways past what refused a step of the
   session's own, and the first step from here that a gate holds. ``grant_override`` refuses a pass
   over a check as ``core/rules.check_override_refusal`` answers.

``cli/migrate``
===============

.. comp:: ``cli/migrate``
   :id: COMP_CLI_MIGRATE
   :part_of: SUB_COMMAND_LINE

   **Owns:** ``store migrate --to store``'s sequence (ADR-014 D12, increment
   7a): the plan asked of ``core/storemigrate``, the store leg written and
   linked first, the parked ``chore``-lane session started and isolated, the
   repository leg committed on its branch, the history carried under the
   session's docs-lock grants and released, which lands the store leg; and,
   once ``session merge`` or ``session resume`` lands the repository leg, the
   committed wiring installed again as ``local`` and the move recorded
   complete (``finish``). ``--to repo``'s (increment 7b, ``to_repo``): the
   session started and isolated, the repository leg laid and committed with
   the local wiring in its committed form, the store leg removed under the
   session's docs-lock grants and released; after the merge the local
   wiring retired and the user level's link removed (``finish``).
   Whether a landing's plan page render is carried instead
   (``page_carried``, :need:`DEC_ADR_032_B173`): a whole move's landing,
   ``--to repo`` or ``--to store``, renders none, since the move carries the
   page as it stands, and the line saying so is answered here; a queue
   move's, and any other session's, renders as ever.
   ``--to store --records queue``'s (ADR-035 increment 3, ``queue_to_store``):
   the plan asked first, the data store created or added to, its privacy
   hooks installed, its ``invariant.yaml`` committed and the user level
   linked, then the parked ``chore``-lane session started, isolated and
   recorded with ``records: [queue]``, and the repository leg committed on
   its branch; the output saying the queue will live on this machine only
   where the store has no remote; ``--dry-run`` printing the plan alone.
   ADR-035 increment 4 (:need:`DEC_ADR_035_I4`): the carry at a queue
   move's merge (``carrying``, a context ``session merge`` and ``session
   resume`` hold around the fast-forward): the move's session told by its
   ``migrate`` and the marker, a records move the marker does not name
   refused; the state root's ``locks/queue.lock`` taken before git runs and
   held through the fast-forward; ``core/storemigrate.carry_queue`` asked
   with the base, the roots and how far an earlier carry went; that
   recorded on the marker (``carried``); a refusal naming the step; the
   working bytes written back when the fast-forward fails. Once
   merged, the move recorded complete with the queue's home named
   (``finish``). ``--to repo --records``
   refused naming DEC_ADR_035_D17 and IDEA_080 (``refuse_records``).

   **Never does:** roll a move back (ADR-014 ruling 8); install local wiring
   before the repository leg lands; print the binding sequence ``session
   <id> (`` for the session it parks.

**Built (ADR-014 D12, increment 7a; :need:`DEC_ADR_014_I7A`).** ``CMIGRATE``
is ``cli/migrate``, ``store migrate --to store``'s sequence, in the CLI layer
for the reason ``cli/onboarding`` is: it joins the session and pipeline
domains, a store write and the host. ``CSTOREMIG``, ``core/storemigrate``,
owns what a move is, with no host and no session in it: the plan and every
refusal, read before anything is written (``plan_to_store``); the history,
``git fast-export`` of the moved paths re-aimed at a temporary ref on the
other home's HEAD and fast-forwarded onto (``retarget``, ``transfer``), which
serves both directions; the store leg's configuration and the repository
leg's commit; and the marker, ``<state root>/migrate.json``, naming the
session that is moving the project. ``MANIFEST -. CSTOREMIG`` is
``Manifest.locate`` naming that session when a store no longer lists the
repository mid-move (ADR-020 D3); ``SESSION --> CSTOREMIG`` writes the marker
with the session's ``migrate`` field and clears it when the move finishes or
is abandoned. ``CSTOREMIG --> CSYNC`` is ``standing``: a target store behind
or diverged from its remote refuses the move, and nothing is pulled.
``CMIGRATE --> CC`` reads the committed wiring before the move, takes it out
of the session's worktree for the repository leg, and installs it again as
``local`` once that leg has landed (``finish``, from ``session merge`` and
``session resume``), never before, so nothing fires twice.

**Built (ADR-014 D12, increment 7b; :need:`DEC_ADR_014_I7B`).** ``store
migrate --to repo`` runs over the same arrows the other way.
``CMIGRATE --> CSTOREMIG`` gains ``plan_to_repo`` (the plan, the
materialised ``.claude/invariant.yaml`` and every refusal of that
direction, the placement checks shared with ``--to store``),
``lay_repo_leg`` and ``commit_repo_leg`` (the records' history carried from
the store onto the session's branch, the manifest, the committed wiring)
and ``remove_from_store`` (this repository's block and records out of the
store, its own level untouched). ``CMIGRATE --> CC`` gains the local
wiring's paths (``local_wiring``), its committed form written in the
session's worktree with each file edited since the local install carried
as edited (``commit_local``), and, once the merge lands, its settings
entries and exclude lines retired, the files now tracked
(``retire_local``). ``CMIGRATE --> CSTORES`` gains ``unlink_repo``, ``store
link``'s inverse, after the merge. ``CMIGRATE --> SPHINX`` is the content
folders and ``conf_excludes``, which reads a ``conf.py``'s literal
``exclude_patterns``: a ``conf.py`` at or above the docs project's folder
that does not exclude it refuses the move (ADR-020 D8), and the adapter is
handed in rather than imported by ``core/storemigrate``. ``CLI -->
CSTOREMIG`` is ``read_marker``: mid-move the main checkout finds neither
home, so ``session merge`` and ``session resume`` read the session's
worktree from the marker and resolve the project there, the merge still
run from the main checkout; every other command there refuses, naming the
session.

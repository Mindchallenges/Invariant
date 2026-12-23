``oracle/index``
================

.. comp:: ``oracle/index``
   :id: COMP_ORACLE_INDEX
   :part_of: SUB_ORACLE

   **Owns:** ``projects.json`` — every registered project once, keyed by its state root;
   register, remove, prune

   **Never does:** Read or write anything under a project's state root; store a
   clock time

``oracle/index``
----------------

``ProjectIndex(home)`` manages ``projects.json``. The format and its invariants
are specified in :doc:`state_model.md </architecture/state_model>`, "User-level state". In
summary:

- An entry is ``{key, root, name, via}``. ``key`` is ``Manifest.state_root``, so all
  of a repository's worktrees, and several manifests in one repository,
  collapse to one entry.
- ``root`` is the main checkout's spelling of the project. A registration made
  from inside a linked worktree records the same relative position in the main
  checkout, provided a manifest exists there.
- No clock times. The format also keeps keys it does not know, and refuses a
  newer ``version`` instead of rewriting it.
- Writes take ``JsonStore.locked``, through ``HomeStore``, the home's store,
  which the watcher shares. The home holds ``projects.json``, ``locks/`` and the
  watcher's ``oracle/``. A project state root's ``sessions/`` and ``pipelines/`` are
  never laid out here.

+----------------------------------+----------------------------------+
| Operation                        | Behaviour                        |
+==================================+==================================+
| ``register(manifest, via)``      | Reads first. Locks only when the |
|                                  | key is missing, and checks again |
|                                  | under the lock. Returns          |
|                                  | ``(entry, added)``. An existing  |
|                                  | entry is returned unchanged.     |
+----------------------------------+----------------------------------+
| ``match(selector)`` /            | Tries the selector as a key,     |
| ``remove(selector)``             | then a root (relative or         |
|                                  | absolute), then a name. The      |
|                                  | first rung with a hit wins. A    |
|                                  | name shared by several entries   |
|                                  | is refused, and so is a selector |
|                                  | that matches nothing.            |
+----------------------------------+----------------------------------+
| ``prune(dry_run)``               | Drops the entries whose ``root`` |
|                                  | no longer has a manifest. The    |
|                                  | manifest is checked again under  |
|                                  | the lock. If nothing is stale,   |
|                                  | no lock is taken.                |
+----------------------------------+----------------------------------+

**Built (:need:`ADR-014 <DEC_ADR_014>` D10, increment 2).** A store project has no
``.claude/invariant.yaml`` in its root, so the five checks that tested
``root / MANIFEST_RELPATH`` for existence (``ProjectEntry.has_manifest``,
``_canonical_root``, ``oracle/scan`` twice, ``oracle/gates``) ask
``Manifest.is_project_root``, which asks ``Manifest.locate``; otherwise ``prune``
would drop a store project and ``oracle list`` would show it as an ALERT. An
in-repo root still answers by the file's existence alone, and a project that
is found and does not load is still a project, as a manifest that exists and
does not parse always was. ``register`` names an entry after ``project.name``
when the project's own repo or store level sets it (``set_by_project``), else
after its root. The key, ``Manifest.state_root``, is unchanged.

How a project gets in
---------------------

+------------------------------------------+-------------------+------------------------+
| Route                                    | ``via``           | Failure handling       |
+==========================================+===================+========================+
| ``invariant init`` (not ``--dry-run``)   | ``init``          | A failure is reported  |
|                                          |                   | in the output and the  |
|                                          |                   | JSON ``oracle`` key.   |
|                                          |                   | The command still      |
|                                          |                   | succeeds, because the  |
|                                          |                   | project is             |
|                                          |                   | initialised.           |
+------------------------------------------+-------------------+------------------------+
| ``invariant hook session-start`` (not    | ``session-start`` | A failure is           |
| the probe)                               |                   | swallowed. The hook's  |
|                                          |                   | response is computed   |
|                                          |                   | first and cannot       |
|                                          |                   | change.                |
+------------------------------------------+-------------------+------------------------+
| ``invariant oracle projects add [PATH]`` | ``manual``        | This is the command,   |
|                                          |                   | so a failure is its    |
|                                          |                   | error: exit 2 for no   |
|                                          |                   | manifest, exit 3 for a |
|                                          |                   | broken index.          |
+------------------------------------------+-------------------+------------------------+

The CLI surface is in :doc:`cli.md </architecture/cli>`, "Oracle".

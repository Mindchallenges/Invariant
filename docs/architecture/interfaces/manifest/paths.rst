Paths
=====

The exemption follows the declaration, not the declaration's spelling. A
manifest path is used two ways, and only one of them used to be safe:

- **Joined onto the root** to find a store on disk (``path_for``, the item
  backends). Joining and resolving accepts every spelling, so this half was
  never affected.
- **Compared with a target** to decide whether that target is exempt, in
  scope, or held out of a gate. The target's side of that comparison is its
  project-relative spelling (``_project_relative_forms``), which never starts
  with ``./``, never ends with ``/`` and never carries an empty or ``..`` segment.
  The declaration's side was compared as written. So ``items.path: ./docs/backlog`` exempted nothing: every write to the work-item store in the
  main checkout was refused by an isolation rule that named neither the path
  nor its spelling (BUG_071).

Every comparison now goes through one normaliser, ``project_relative`` in
``core/manifest``, applied to both declared stores and declared globs:

.. mermaid::

   graph TD
       D["a declared path or glob"] --> A{"absolute?"}
       A -- no --> N["normalise: drop ./ and a trailing /,<br/>collapse //, resolve .. lexically"]
       A -- yes --> B{"under one of the project's checkouts?<br/>(manifest root, git top level, main checkout)"}
       B -- yes --> R["spell it relative to that checkout"] --> N
       B -- no --> X["names nothing in the project:<br/>DROPPED, matches nothing"]
       N --> C{"climbs out with ..,<br/>or is the root itself?"}
       C -- "climbs out" --> X
       C -- "the root" --> X
       C -- no --> M["compared with the target's<br/>project-relative spelling"]

+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| Declaration                                   | Where it is compared        | ``x``       | ``./x``           | ``x/``      |
+===============================================+=============================+=============+===================+=============+
| ``items.path``                                | ``_is_exempt`` (isolation,  | exempt      | **was not         | exempt (a   |
|                                               | push barrier, a session's   |             | exempt**; now     | trailing    |
|                                               | first edit)                 |             | exempt            | ``/`` was   |
|                                               |                             |             |                   | already     |
|                                               |                             |             |                   | stripped)   |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.reports``                             | ``_is_exempt``              | exempt      | **was not         | exempt      |
|                                               |                             |             | exempt**; now     |             |
|                                               |                             |             | exempt            |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``session.exempt_paths``                      | ``_is_exempt``              | exempt      | **was not         | **was not   |
|                                               |                             |             | exempt**; now     | exempt**;   |
|                                               |                             |             | exempt            | now exempt  |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.non_source``              | ``coverage.meets_floor``,   | held out    | **was not held    | **was not   |
|                                               | ``docs.updated``            |             | out**; now held   | held out**; |
|                                               |                             |             | out               | now held    |
|                                               |                             |             |                   | out         |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.coverage_exclude``        | ``coverage.meets_floor``    | held out    | **was not held    | **was not   |
|                                               |                             |             | out**; now held   | held out**; |
|                                               |                             |             | out               | now held    |
|                                               |                             |             |                   | out         |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.coverage_advisory_paths`` | ``coverage.meets_floor``,   | advisory    | advisory          | advisory    |
|                                               | ``doctor``                  |             | (normalised from  |             |
|                                               |                             |             | the start)        |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``methodology.gates.schedule.held_paths``     | ``coverage.meets_floor``,   | held        | held (normalised  | held        |
|                                               | ``test.all_pass``,          |             | from the start)   |             |
|                                               | ``sweep.no_full_run``       |             |                   |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.sweeps``                              | ``_is_exempt``,             | exempt;     | exempt; read at a | exempt;     |
|                                               | ``sweep run``, and          | read at a   | ref (normalised   | read at a   |
|                                               | ``sweep.fresh`` and the     | ref         | from the start)   | ref         |
|                                               | advisory verdict through    |             |                   |             |
|                                               | ``core.sweep.directory_of`` |             |                   |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``privacy.scope`` entries and the ``paths.*`` | ``privacy.clean``           | in scope    | in scope          | in scope    |
| its keywords name                             |                             |             | (``Path()``       |             |
|                                               |                             |             | already absorbed  |             |
|                                               |                             |             | it)               |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``paths.docs``                                | ``docs.read_architecture``, | every tree  | every tree        | every tree  |
|                                               | ``docs.updated``            |             | (resolved on      |             |
|                                               |                             |             | join)             |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+
| ``coverage_baseline`` entries                 | ``coverage.meets_floor``    | matched     | matched           | matched     |
|                                               |                             |             | (``_same_file``); |             |
|                                               |                             |             | ``x`` and ``./x`` |             |
|                                               |                             |             | together are now  |             |
|                                               |                             |             | refused as one    |             |
|                                               |                             |             | file recorded     |             |
|                                               |                             |             | twice             |             |
+-----------------------------------------------+-----------------------------+-------------+-------------------+-------------+

The spellings the first rows' columns do not show broke the same way and are
fixed by the same change: ``x//y`` and ``x/z/../y`` everywhere, and an absolute
in-project path in ``privacy.scope``, in the stores and globs, and in ``paths.docs``
read from a linked worktree, where the manifest root is the worktree and the
old relativisation answered "outside the project" for a path naming the main
checkout.

**Normalised, not refused at load.** Refusing would have turned a spelling
that already worked — a trailing ``/`` on ``items.path`` — into a manifest that no
longer loads, for every command and every hook, and a spelling the library
can read unambiguously is not an error the operator should be made to fix.
Refusal is the right answer only where reading is ambiguous, and nothing here
is.

**Nothing outside the project is exempted, scoped or excluded.** An absolute
path under none of the project's checkouts, or a relative one whose ``..``
climbs out, is dropped from the comparison rather than matched against
anything. It used to be compared with the absolute spelling a path outside
every checkout falls back to, so ``session.exempt_paths: ["/some/parent/**"]``
answered "exempt" for files in unrelated directories. Such a declaration can
still name a STORE outside the project — joining it onto the root still finds
it — and edits there are outside this project's isolation rules anyway
(``_is_outside_project``). **The project root itself is dropped too**: a store
declared as ``.`` used to exempt nothing, and normalising it must not quietly
make it exempt everything.

``paths.memory`` is listed above among the declared stores, but ``_is_exempt``
does not add it the way it adds ``items.path`` and ``paths.reports``: the default,
``.claude/memory``, is exempt through ``session.exempt_paths``' ``.claude/*``, and a
memory store declared anywhere else is not exempt today. That is a gap between
this section and the code, recorded rather than closed here, because closing
it widens an exemption and is its own decision.

Where worktrees live
--------------------

``session.worktree_dir`` exists for hosts that trust one location and confirm
every other. Claude Code, for one, asks before relocating its permission root
into a worktree outside ``.claude/worktrees/``, and that confirmation is
deliberately not suppressible by any permission rule — so a project whose
worktrees sit beside the repository is asked once per session, forever. Pointing
this at the trusted directory ends that, and the trust is decided by path: a
worktree created there by plain ``git worktree add`` is entered without a prompt.

Placing worktrees inside the repository has one consequence worth stating,
because it fails silently rather than loudly. Exempt patterns are matched with
``fnmatch``, whose ``*`` spans path separators, so ``.claude/*`` matches
``.claude/worktrees/wt-1/src/app.py`` — every source file in a worktree placed
there. The isolation rule consults the exemption first and skips on a match, so
the result would not be an error but an absence of enforcement. The library
therefore resolves a path inside a linked worktree against **that worktree
alone**, which is the more accurate reading anyway: a file's project-relative
identity is where it sits in its own checkout, not where its checkout sits. A
directory prefix cannot exempt what is underneath it.

The directory should also be ignored by git, or the main checkout is dirtied by
every live session. Claude Code writes ``.claude/worktrees/`` into
``.git/info/exclude``, which is local to one clone — a project that wants this to
hold on every machine commits the entry to ``.gitignore`` instead.

**Accepted, not built** (:need:`DEC_ADR_034`, accepted 2026-11-27, its
increments queued; IDEA_079). invariant's own project files
move from ``.claude/`` to a fixed ``.invariant/`` folder at the project root:
the in-repo manifest (``.invariant/invariant.yaml``, read before
``.claude/invariant.yaml``, which stays a fallback until every managed
project has migrated), ``paths.memory``'s default, the outside-git state
fallback (a repository's state stays in the git common directory), a store
project's pointer (``.invariant/store.yaml``, read before the root
``.invariant.yaml``), and session worktrees, whose default becomes
``.invariant/worktrees`` (``session.worktree_dir`` still overrides). The
host's own files stay in ``.claude/``. The folder's machine-local parts are
ignored by an invariant-owned ``.invariant/.gitignore`` unless the user opts
out and manages the ignores, and ``invariant
layout migrate`` moves an existing project. Until it is built, this page
describes the manifest as built.

Every key has a default. A minimal usable manifest is three lines:

.. code:: yaml

   version: 1
   project: { name: example, ecosystems: [python] }

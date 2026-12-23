Stores: sync and writing
========================

**Built (:need:`ADR-014 <DEC_ADR_014>` D7, increment 5a,**
:need:`DEC_ADR_014_I5A` **).** A store project resolves a ``sync`` block,
read like any key in D3's order: the user's ``defaults`` below the store's
own level, then the repository's block in the store. Its defaults are the
ruled ones (ruling 7), labelled ``default``, and they are layered into a store
project only, so an in-repo project's configuration carries no ``sync`` block
and reads exactly as before:

.. code:: yaml

   sync:
     pull_at_start: true        # session start, resume and `docs lock` pull first
     push_after_landing: false  # true: push the store after landing, once D8's screen passed it
     offline: warn              # warn | stop: what a failed or timed-out fetch does
     diverged: stop             # the only value in v1 (ruling 9)
     timeout_seconds: 20        # the fetch's time limit; a hung remote is offline

Refused at load, naming the key: a key outside the five, a non-boolean
switch, an ``offline`` or ``diverged`` value outside its choices, and a time
limit that is not a number above 0. ``push_after_landing: true`` was refused
until D8's push scan was built (increment 6), and now loads: ``session
merge`` pushes the store once the session is ``merged``, after the scan. An in-repo project's own
manifest setting ``sync`` is refused too: it has no store to pull. A user
default reaches an in-repo project as every default does (ruling 19), and is
inert there. ``core/storesync`` reads the block (``settings``); the CLI pulls
(``invariant store pull``; ``cli.rst``, ``session start``). The release that
lands the docs (``docs unlock``, D6, increment 5b) fetches when
``pull_at_start`` is on, and ``offline`` decides it as at session start.

Declared stores are writable stores
-----------------------------------

``items.path``, ``paths.memory``, ``paths.reports`` and ``paths.sweeps`` are not merely locations —
declaring one is what makes the CLI's write-scope invariant cover it, and what
exempts it from session isolation. ``cli.md`` states the invariant as "the state
root and the stores the manifest declares" (ADR-002 D4) rather than as a list,
so a feature that needs somewhere to write adds a key here instead of adding
an exception there.

The consequence to be aware of: ``paths.reports`` defaults to ``docs/reports``, so
a project that already keeps hand-written prose at that path would find it
exempt from isolation. Point the key somewhere else if so — the exemption
follows the declaration, which is the whole point. ``paths.sweeps`` defaults to
``docs/sweeps`` on the same terms.

**Built (ADR-014 increment 2, D10).** ``items.exempt: false`` with
``records.backlog: store`` is refused at load, with the reason.

**Built (:need:`ADR-036 <DEC_ADR_036>` increment 1; :need:`DEC_ADR_036_D3`,
:need:`DEC_ADR_036_D4`).** ``items.commit_on_write`` (a boolean, ``false`` by
default) keeps the exempt backlog from leaving working changes in the main
checkout. When it is true, each item write made there (``item new``,
``transition``, ``set``, ``residue``) commits the items store's changed paths
alone, by pathspec, on the branch the main checkout has checked out, under
``locks/items.lock`` in the state root, as ``Backlog: <verb> <id>``. A refusal
never fails the write: it is printed on stderr and the next write's commit
takes the paths again. A session worktree's item writes stay on its branch.
The key is refused at load when it is true with ``records.backlog: store``
(a store's main line carries docs-lock spans, :need:`DEC_ADR_035_D6`) or with
``items.exempt: false`` (the backlog is then reviewed on a branch), and any
value but a boolean is refused. The sweep files into the store and commits
its record and its filings itself, unchanged (:need:`DEC_ADR_036_D5`).

**Built (ADR-014 increment 2, D10).** A declared store resolves where its
record lives: under ``records.<type>: store`` the data records' paths (backlog,
memory, reports, sweeps) are joined onto the store's main checkout, so they
are written there. A path there lies under none of the project's checkouts,
which ``_is_outside_project`` in ``core/rules`` already answers as outside the
project, so the isolation rules do not hold it (read, not yet run end to end).

**Built (:need:`ADR-014 <DEC_ADR_014>` D10, D5 increment 4b).** Memory under a
store is outside the docs lock (ruling 20): ``store.docs_lock_held`` answers
N/A for a path under memory, the backlog, reports or sweeps kept in the store,
so a session holding no unit writes them, and ``docs lock`` refuses them as
units (increment 4a). The policy records kept there, ``docs`` and
``guidelines``, are what the lock governs, with any path a declared area
matches, and the store's own ``invariant.yaml``, which holds the guidelines'
``baseline`` and ``ruleset`` keys since increment 4c-2 (:need:`DEC_ADR_014_B143`):
a host's Read or edit of it takes its unit, ``file:invariant.yaml`` unless a
declared area matches it. The CLI's own writes of that file, ``rules loosen``
and ``rules carry-over`` at the user's terminal and ``store migrate`` under
its session, take no unit for it and are never refused by the lock; a
session that holds the unit cannot ``docs unlock`` while such a write is left
uncommitted in the store, as for a doc edited by hand there. Policy records
are never exempt. A whole session in a store project, start to merge, is proved by
increment 2's repository proof, which the user runs on a named repository.

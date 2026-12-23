Records and their locations
===========================

**Built (ADR-014 increment 2, D1).** ``records`` says where each record type
lives. Every key defaults to ``repo``, which is today's layout exactly, so a
project that writes nothing here resolves as it did before the block
existed. Under ``store``, a record's path keys are read against the store root
rather than the project root:

+----------------+-----------------------------------------------------+
| Record         | Its path keys                                       |
+================+=====================================================+
| ``docs``       | ``paths.docs``                                      |
+----------------+-----------------------------------------------------+
| ``backlog``    | ``items.path``, ``items.closed_path``               |
+----------------+-----------------------------------------------------+
| ``guidelines`` | ``guidelines.ruleset``, ``.baseline``,              |
|                | ``.checklist``, the values of ``agents.overlays``,  |
|                | and the policy files that follow it,                |
|                | ``methodology.extra_machines`` and                  |
|                | ``methodology.gates.coverage_baseline``             |
+----------------+-----------------------------------------------------+
| ``memory``     | ``paths.memory``, ``paths.memory_index``            |
+----------------+-----------------------------------------------------+
| ``reports``    | ``paths.reports``                                   |
+----------------+-----------------------------------------------------+
| ``sweeps``     | ``paths.sweeps``                                    |
+----------------+-----------------------------------------------------+
| ``queue``      | ``paths.queue``                                     |
+----------------+-----------------------------------------------------+

``RECORD_PATH_KEYS`` in ``core/manifest`` is that table, and
``store_record_paths`` joins one record's keys onto a store root. A path under
a ``store`` record is **store-relative**: an absolute path, or one with a ``..``
segment, is refused at load naming the key, because a store can be shared
and an absolute path would carry one machine's home directory. The joined
value is absolute, which ``path_for`` and every reader that joins onto the
root already resolve; its provenance stays the level that set it. A record
in the repo keeps the freedom it always had.

Refused at load, each with its reason, rather than loaded to do nothing:

- an unknown record type, and ``manifest``, which is no record: where the
  manifest lives is answered by the config levels (D3);
- a value outside the record's locations (``repo`` or ``store``; ``repo`` or
  ``local`` for ``hooks`` and ``agents``);
- ``user`` for ``hooks`` or ``agents``, which is retired
  (:need:`DEC_ADR_020_D9`): nothing is installed at user level, and the
  refusal names ``local`` and ``repo`` as the two locations that remain;
- a ``store`` record when the project has no store, except, in an in-repo
  project, a record of ``DATA_STORE_RECORDS`` (the queue), which is kept in a
  data store (:need:`DEC_ADR_035_D4`, below);
- in an in-repo project, a ``store`` record outside ``DATA_STORE_RECORDS``,
  the message naming the table, :need:`DEC_ADR_035_D4` and ``invariant store
  migrate --to store`` as the route that moves every record;
- ``items.exempt: false`` with ``records.backlog: store`` (D10): a backlog in a
  store is written in the store's main checkout, which no session branch
  reviews.
- ``items.commit_on_write: true`` with ``records.backlog: store`` or with
  ``items.exempt: false`` (:need:`DEC_ADR_036_D3`, "Declared stores are
  writable stores", below).

**Built (ADR-014 increment 3, D11 as amended by :need:`DEC_ADR_020_D9`;
:need:`DEC_ADR_014_I3`).** ``hooks`` and ``agents`` are not path records:
they say where the host adapter wires the project, and ``core/manifest``
only checks the value. ``repo`` is the committed wiring (``.claude/settings.json``,
``.claude/hooks/``, ``.claude/agents/``). ``local`` is the same ``.claude/``
with nothing committed: the hook entries in ``.claude/settings.local.json``,
each file listed in the clone's ``.git/info/exclude``, the store's main
checkout in ``permissions.additionalDirectories``, and a receipt in the state
root that makes uninstall exact. Each record is read on its own, so hooks
and agents may differ. Under ``agents: local`` no managed guidelines block is
written into an instruction file unless ``guidelines.instruction_files``
names one. ``hosts/claude_code_wiring`` says what each location means for
Claude Code (overview, ``hosts/``).

**Built (:need:`ADR-020 <DEC_ADR_020>` increment 3, the switch;
:need:`DEC_ADR_020_I3`).** These load-time defaults do not move
(:need:`DEC_ADR_020_D2`): an absent key still means ``repo``, and
``paths.docs`` still defaults to ``docs/architecture``. What changed is what
``init`` writes. Its default home is the store, and a fresh store project's
block sets ``records`` explicitly, every data and policy record ``store`` and
``hooks`` and ``agents`` ``local`` (:need:`DEC_ADR_020_D1`;
``core/storemigrate.STORE_HOME_RECORDS``, the same set ``store migrate --to
store`` writes), with ``paths.docs: invariant-docs/architecture`` beside
them; the project and its profile go at the level of a store ``init``
created. ``init --home repo`` writes the in-repo manifest as before. The
configuration is in the repository only while every record is; ``store
migrate`` moves everything together (:need:`DEC_ADR_020_D3`).

**Built (ADR-014 D12, increment 7a; :need:`DEC_ADR_014_I7A`).** ``store
migrate --to store`` makes an in-repo project a store project: the store's
``store.repos.<identity>`` block takes every key ``.claude/invariant.yaml``
sets but ``version``, and ``records`` with every data and policy record
``store`` and ``hooks`` and ``agents`` ``local``. A record's path keys keep
their spelling, now read store-relative, because its files move to the same
relative paths with their history; the docs project's folder moves whole.
A record whose path key is absolute or climbs out of the repository stays
``repo``, since a store path must be store-relative and nothing of it lies in
the repository to move. ``paths.memory_index`` is a name inside
``paths.memory``, not a path of its own. ``config show`` then resolves the
same values, labelled ``store:``, a ``store`` record's paths joined onto the
store root, and the ``sync`` defaults a store project alone layers.

**Built (ADR-014 D12, increment 7b; :need:`DEC_ADR_014_I7B`).** ``store
migrate --to repo`` makes a store project an in-repo one again: its
``.claude/invariant.yaml`` takes every key the store's own level and the
repository's block set, the block winning, less ``store`` and ``records``
(every record ``repo``, the load-time default) and the keys an in-repo
manifest refuses at load, ``sync`` and ``privacy.store``, which stay behind
and are named. A ``store`` record's files return to the same relative paths,
so its path keys keep their spelling, read repository-relative again.
``config show`` resolves the same values, labelled ``repo:``, without the
``sync`` defaults. The user level's ``defaults`` are the operator's and are
not copied. The repository's block leaves the store; the store's own level
never changes, since other repositories may read it.

**Built (ADR-020 increment 1, :need:`DEC_ADR_020_D8`).** A new project's
``init`` writes ``docs.needs.srcdir: invariant-docs`` and ``paths.docs:
invariant-docs/architecture`` explicitly, in the in-repo manifest or in the
store's block for the repository, so neither load-time default moves. A
``paths.docs`` whose source directory would be a content folder (``docs``,
``doc``, ``source``, ``docs/source``, ``doc/source``) is refused for a new
project at ``init``'s location offer, never at load.

**Built (:need:`DEC_ADR_020_D10`).** The guidelines ruleset follows the docs
project: a new project's ``init`` writes ``guidelines.ruleset:
invariant-docs/guidelines/ruleset.yaml`` explicitly, beside the two keys
above, and ``guidelines.ruleset`` keeps its load-time default, null. In a store
project the starter writes the ruleset in the store, beside its docs project,
and its block sets ``records.guidelines: store`` (ADR-014 increment 4c-2,
below).

**Built (:need:`DEC_ADR_020_D11`, the user's unblock ruling, amending
:need:`DEC_ADR_020_D6`).** The in-repo manifest may be kept out of git: untracked,
and hidden through ``.git/info/exclude`` (any ignore source counts). Nothing it
means changes, and ``Manifest.locate`` finds it as before.
``core/manifest.manifest_tracking`` names how git holds it (``committed``,
``local`` or ``uncommitted``); ``session isolate`` copies a ``local`` one into
each new worktree, where the shared exclude keeps the copy out of ``git
status``, and ``doctor``'s ``config home`` row recognises it. The checks that
read the base branch's manifest (``docs.mandate_kept``, the guidelines
baseline's base copy) find none there. To choose it::

   git rm --cached .claude/invariant.yaml   # only if it was committed
   echo .claude/invariant.yaml >> .git/info/exclude

The store a ``store`` record is read against is the one ``Manifest.locate``
found for the project ("Finding the project", below). An in-repo project
does no store lookup (D2: "exactly as today") unless its
``.claude/invariant.yaml`` places a record of ``DATA_STORE_RECORDS`` in a
store; then the store is its **data store**, found through the user level
(:need:`DEC_ADR_035_D5`, below). Every other ``store`` record in an in-repo
manifest is refused.

**Built (ADR-014 D5, increment 4a; :need:`DEC_ADR_014_I4A`).** A store's
``invariant.yaml`` may set ``store.docs_lock``:

.. code:: yaml

   store:
     docs_lock:
       areas:                     # name -> store-relative path patterns
         architecture: [docs/architecture/**]
         guidelines: [docs/guidelines/**, methodology/*.yaml]
       lease_minutes: 30          # the ruled default

A pattern uses the one glob matcher every declared glob uses (``glob_matches``)
and is store-relative: absolute, or climbing with ``..``, is refused naming the
area. An area name is letters, digits, ``.``, ``_`` and ``-``, since it is spelled
``area:<name>`` in a unit key. Two areas whose patterns overlap are refused when
the store's config loads, naming both, so every path has one unit: one
pattern matching the other's text, read as a path (``docs/**`` beside
``docs/architecture/**``). An overlap no pattern text shows (``docs/*.md``
beside ``docs/x*``) is refused, naming both areas, when a path both match is
first resolved to a unit. ``lease_minutes`` is a whole number, at least 1. Any
other ``docs_lock`` key is refused. With no areas declared every path is its
own unit. The lock itself is ``core/doclock`` (overview).

**Built (ADR-014 D9, increment 4c-1; :need:`DEC_ADR_014_I4C1`).** With
``records.docs: store`` the docs gates read the store leg: ``docs.updated``
counts a store doc only when it was committed under a docs-lock span of its
unit that also holds a recorded read in it (or is new in that span), and
``docs.diagrams_current`` reads the store's changed docs. The privacy review
boundary scans the store leg too, with scope spelled store-relative: ``all``,
and each scope keyword whose path resolves into the store. A store project's
design states carry ``store.docs_lock_released`` (state model, the gates
table). Nothing here changes for a project with no store.

**Built (ADR-014 D9, increment 4c-2; :need:`DEC_ADR_014_I4C2`).**
``records.guidelines: store`` loads: the ruleset, the baseline, the
checklist, the overlays and the policy files that follow them are
store-relative and joined onto the store root. The guidelines gates read
them from the **policy tree**, the store's main checkout, and evaluate the
**change tree**, the session's tree in hand, which is the same tree only
for guidelines kept in the repository. Where the project's own level lives
is ``Manifest.location`` (``core/manifest.ManifestLocation``): the in-repo
``.claude/invariant.yaml``, the store's ``invariant.yaml`` for a store
project (its top level overlaid by the repository's ``store.repos`` block,
``ManifestLocation.level``), or the pointer alone. The readers of the base's
manifest (``guidelines.baseline_only_shrinks``, ``docs.mandate_kept``,
``docs.needs``' change, ``config home``, ``docs assess --plan``) read it
there rather than at ``.claude/invariant.yaml``. The user level is in no
base tree, so the guidelines' base reader takes its ``guidelines`` defaults
as they stand now, beneath the level it reads at the base, and resolves
``guidelines.baseline`` and ``guidelines.ruleset`` in the working
configuration's order (D3; :need:`DEC_ADR_014_B141`). A store's base is the
commit where the session's first docs-lock span began, or the store's HEAD
for a session that held none; a store manifest missing there fails. A store
project may set ``guidelines.baseline``; a project defined by a pointer
alone, with no store, still may not, since its baseline could come only
from the user level, which no base holds.

A ``store`` key other than ``repos`` and ``docs_lock`` is refused at load,
naming it. ``sync`` (D7) is its own top-level block ("A store's sync",
below), and ``privacy.store.scan`` (D8) lives in the store's ``privacy``
block ("A store's privacy screen", below).

**Built (:need:`ADR-016 <DEC_ADR_016>` D4, increment 2).** ``init``'s relocate offer
writes another repo ``paths.docs`` into ``.claude/invariant.yaml``, or, for a
store, ``records.docs: store`` with a store-relative ``paths.docs`` into the
store's ``store.repos.<identity>`` block (``core/stores.write_store_settings``).
A store file holding any comment is never rewritten, since the rewrite would
drop it: ``write_store_settings`` writes nothing and answers the YAML block to
merge in by hand, which ``init`` prints (and carries under ``--json`` as
``store_settings_by_hand``) before carrying on.
Because the paragraph above refuses a ``store`` record in an in-repo
manifest, the store choice makes a store project and writes no
``.claude/invariant.yaml``.

**Built (ADR-016 D7, increment 4).** ``docs adopt --mode in_place``
points ``paths.docs`` at a source under the repo root or the project's store
root, because a path key cannot be absolute; in a store project it writes
``records.docs`` too, naming the root the source lies under. ``--mode copy``
copies into the resolved docs location, repo or store, and writes the
receipt there. Both write this repository's own level: the in-repo
manifest, or its block in the store. Docs invariant creates go wherever
``paths.docs`` / ``records.docs`` resolves; there is no separate setting.

**Built (:need:`ADR-027 <DEC_ADR_027>` increment 1, :need:`DEC_ADR_027_D10`).**
``queue`` is a record type: the project's queue of work that runs next,
``paths.queue`` (default ``docs/queue.json``), ``repo`` or ``store``. It is
the one record with no default location of its own: when no level sets
``records.queue``, it takes ``records.backlog``'s value as the configuration
loads (``RECORD_FOLLOWS``), and ``config show`` names it ``default (follows
records.backlog)``. ``DEFAULTS`` therefore carries no ``records.queue``. A
store queue is data, like the backlog, so the docs lock never governs it
(``core/doclock.DATA_RECORDS``). ``store migrate --to store``, which moves
every other record, does not move the queue's file; a project that moves its
records keeps its queue by moving the file by hand. ``store migrate --to store
--records queue`` moves the queue alone into a data store (below).

**Built (:need:`ADR-035 <DEC_ADR_035>` increment 1;
:need:`DEC_ADR_035_D4`, :need:`DEC_ADR_035_D5`, :need:`DEC_ADR_035_D12`,
:need:`DEC_ADR_035_I1`).** An in-repo project may keep its queue in a
**data store** while its configuration, docs and backlog stay in the
repository. Its own level, ``.claude/invariant.yaml``, sets
``records.queue: store``, committed and reviewed like any record location;
the store is found through the user level by the repository's identity
("Finding the project", below), never named in the committed manifest,
since an absolute path there would carry one machine's home directory.

- ``DATA_STORE_RECORDS`` in ``core/manifest`` is the table of records an
  in-repo manifest may place in a data store, each with the decision that
  admitted it: ``queue`` alone (:need:`DEC_ADR_035_D4`). Another data
  record joins as one row and its own decision; a policy record
  (``docs``, ``guidelines``) never does. Any other ``store`` record in an
  in-repo manifest is refused at load, naming the table, ADR-035 and
  ``invariant store migrate --to store``, the route that moves every record.
- ``Manifest.data_store`` is the store as the lookup found it (a
  ``StoreLink``), and ``store_root`` is set from it, so
  ``store_record_paths`` joins ``paths.queue`` onto the data store's root
  and every ``store_root`` reader, each of which asks a record's location
  first, reads the queue there unchanged. ``paths.queue`` is
  store-relative, like any ``store`` record's path.
- ``Manifest.store`` keeps its meaning, "the configuration lives in a
  store", and stays ``None`` for an in-repo project: none of its readers
  (the docs lock, the landing's store leg, the sync, ``store migrate``, the
  questionnaire) sees a data store. ``Manifest.location`` is still the
  in-repo manifest.
- The data store contributes **no configuration level**: nothing of it is
  merged, and ``config show`` labels ``records.queue`` with the repository
  level that set it (``repo:.claude/invariant.yaml``) and prints the data
  store's path on a line of its own. The store's top level is the store's
  own: its ``privacy`` block screens the store's commits through its hooks
  (ADR-014 D8), and ``project`` and every other key there are not read for
  the in-repo project. No ``sync`` defaults are layered, since the
  configuration is not a store's.
- **A clone without the data store loads** (:need:`DEC_ADR_035_D12`). With
  no link for the identity (or no identity at all), or a link naming a
  folder that is absent, ``Manifest.data_store`` is ``None``, the queue's
  path key is left as written, and ``Manifest.unavailable_records`` maps
  ``queue`` to the reason and the command to run (``invariant store link
  <path>``). The readers' refusals are increment 2's: until it lands, a
  reader of the queue that does not ask ``unavailable_records`` still reads
  the repository's ``paths.queue``.

**Built (ADR-035 increment 3; :need:`DEC_ADR_035_D10`,
:need:`DEC_ADR_035_D11`, :need:`DEC_ADR_035_I3`).** ``invariant store migrate
--to store --records queue`` makes the move: planned first
(``core/storemigrate.plan_queue_to_store``), each refusal named; the store
leg written at once, a store with no remote whose ``invariant.yaml`` is
``version`` and ``store.repos.<identity>: {}``, its privacy hooks installed,
committed, and the user level linked; the repository leg a commit on a
parked ``chore``-lane session that sets ``records.queue: store`` in the
project's own level (a line edit, so the file's other bytes stay), deletes
``paths.queue`` and the plan page, and takes the starter's ``plan`` line out
of the docs index. Until that session merges, the in-repo manifest still
names ``repo`` and the main checkout reads its own queue. A project whose own
level already sets ``records.queue: store`` is told so, exit 0.

**Built (ADR-035 increments 4 and 5; :need:`DEC_ADR_035_D10`,
:need:`DEC_ADR_035_D13`, :need:`DEC_ADR_035_I4`, :need:`DEC_ADR_035_I5`).**
The merge of the move's session carries the queue's history and the main
checkout's working changes into the store under the queue's lock, and the
landing's page render runs there. invariant keeps its own queue this way:
its ``.claude/invariant.yaml`` sets ``records.queue: store``, so
``docs/queue.json`` and the plan page beside it live in its data store, and
the repository carries neither; the docs project no longer builds a plan
page.

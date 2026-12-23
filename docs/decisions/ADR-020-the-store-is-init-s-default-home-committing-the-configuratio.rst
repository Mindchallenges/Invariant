.. _adr-020:

ADR-020 — The store is init's default home; committing the configuration is opt-in
==================================================================================

.. dec:: The store is init's default home; committing the configuration is opt-in
   :id: DEC_ADR_020
   :status: accepted
   :amends: DEC_ADR_012, DEC_ADR_014, DEC_ADR_016, DEC_ADR_017, DEC_ADR_018
   :affects: COMP_CMD_SETUP, COMP_CORE_STORES, COMP_CORE_QUESTIONNAIRE, COMP_HOSTS_CLAUDE_CODE

   - **Status:** Accepted (2026-11-10) by the user's direction. Rulings 1 to
     4 were given by the user on 2026-11-10. Rulings 5 to 8 were given the
     same day, in the user's review of this record's first draft, by
     interview. Ruling 9 was given on 2026-11-11, after increment 1 was
     built, and D10 carries it out. Ruling 10 was given on 2026-11-12 as
     the user's unblock ruling, and D11 carries it out, amending D6 and D5
     in place. All are recorded below as decided. Each decision gives the
     design that carries out its rulings. Any choice beyond a ruling is
     marked *recommended*. No question is open.
   - **Date:** 2026-11-10
   - **Supersedes:** nothing as a record. For Claude Code it replaces the
     user-level wiring of ADR-014 D11 (its ruling 17) with a per-project
     install (D9 here); ADR-014 D11 and its increment 3 are amended in place
     and say so. Amends
     :need:`ADR-014 <DEC_ADR_014>`
     (ruling 1's "In-repo stays the default", as init's default only; D1's
     ``hooks`` and ``agents`` locations, ``user`` retired for ``local``; D11
     and increment 3; D12, the configuration's move; ruling 11 and
     IDEA_040's carve-out stand as invariant's and Heap's own choice),
     :need:`ADR-016 <DEC_ADR_016>`
     (D4: the docs location's default follows the home; ruling H's "today's
     files" as to where they are written),
     :need:`ADR-017 <DEC_ADR_017>`
     (ruling 3's level default, ruling 5's "today's files", D1's core
     sections, D3's order, D4's offered levels, D8's flags, D9's report) and
     :need:`ADR-018 <DEC_ADR_018>`
     (D3's "Default: in the repository", its ruling 17, and D3's and D11's
     starter source directory, ``docs/`` for a new project becoming
     ``invariant-docs/``; D13's in-repo folder takes the same name, and its
     exclusion requirement is unchanged) and
     :need:`ADR-012 <DEC_ADR_012>`
     (ruling 1's ``docs/guidelines/ruleset.yaml``, for new projects only,
     and the privacy-scope reason given for it; D3 and D13 say so in place;
     D10 here). Amends
     ``docs/architecture/overview.rst`` ("Where things live at rest"),
     ``docs/architecture/manifest.rst`` ("Records and their locations") and
     ``docs/architecture/cli.rst`` (``init``, ``doctor``, ``store``). Folds
     IDEA_048 into IDEA_040, and removes the second cause of
     :need:`BUG_118 <BUG_118>`.

Context
-------

ADR-014 made a store possible. A store is a separate git repository,
outside the project's repository. It holds the project's configuration and
any of its records, and it is found through the user level by the
repository's identity. ADR-014 kept the in-repo layout as the default
(ruling 1). So ``init`` still commits ``.claude/invariant.yaml``, the host
assets and the docs project into the repository it governs. ADR-014
increment 2 is built, and increments 3 to 7 are open.

Two backlog items asked for less in the repository. IDEA_040 is ADR-014's
own item: documentation repositories must keep their content their own.
IDEA_048 asked for a lighter mode, an in-repo ``.claude/`` kept out of git.
A session worktree cannot see that, because a worktree holds only committed
files.

The user weighed a store-only design and rejected it. With the
configuration in a store only, a configuration change never appears in a
code diff. A check that compares the base's configuration with the tip's
(``docs.mandate_kept``) then has nothing to compare. A fresh clone and CI
would run unconfigured, and the configuration would not be versioned with
each commit. So the store becomes the default and the repository stays
available.

The first draft raised three further questions, which the user then ruled
on. The first was where invariant's own docs project goes in a repository
whose content already uses ``docs/``. The second was whether ``init`` may
wire hooks and agents for the whole user, as ADR-014 D11 had designed. The
third was what sharing takes with it.

Rulings (user, 2026-11-10)
~~~~~~~~~~~~~~~~~~~~~~~~~~

.. _adr-020-ruling-1:

1. **The default.** The store becomes ``init``'s default home for a
   project's invariant configuration (the manifest) and its records. A
   project's repository need not carry ``.claude/invariant.yaml``.

.. _adr-020-ruling-2:

2. **Sharing is opt-in.** Committing the configuration into the repository
   is an opt-in, for users who want to share it with teammates, with CI and
   in pull-request review. The in-repo layout stays fully supported, and
   invariant and Heap keep it.

.. _adr-020-ruling-3:

3. **IDEA_048 is folded into IDEA_040.** A machine-local, git-ignored
   ``.claude/`` is not built separately. The store covers "keep it out of
   git".

.. _adr-020-ruling-4:

4. **Default, not only.** This is the parent session's reasoning, accepted
   by the user. Store-only would lose configuration changes from code diffs
   (the base-versus-tip check of ``docs.mandate_kept``). It would leave
   fresh clones and CI unconfigured, and it would lose per-commit
   configuration.

Rulings at review (user, 2026-11-10, by interview):

.. _adr-020-ruling-5:

5. **Sharing is everything.** Committing the configuration moves the
   configuration, the docs, the backlog and the memory to the repository.
   The configuration has one home at a time.

.. _adr-020-ruling-6:

6. **invariant's own docs folder.** For new projects, invariant's
   sphinx-needs docs project lives in a folder only invariant owns,
   ``invariant-docs/`` at the repository root. The same relative name is
   used inside the store, so ``store migrate`` is a plain move. It never
   uses ``docs/``, ``doc/``, ``source/`` or ``docs/source``. A content
   repository whose ``conf.py`` is at its root must exclude
   ``invariant-docs``. invariant never edits that ``conf.py``. ``doctor``
   names the line to add, and until the line is added, that repository's
   docs stay in the store. invariant itself keeps ``docs/``.

.. _adr-020-ruling-7:

7. **The store default holds for a non-interactive init too.**

.. _adr-020-ruling-8:

8. **No global install.** In the user's words: "we should not install
   hooks globally to take over everything in the system ... user should
   tell us if invariant should install the hooks in each project". ``init``
   asks, per project, whether to install invariant's hooks and agents, and
   a non-interactive ``init`` installs nothing and names the command to run
   later. A store project gets its hooks in ``.claude/settings.local.json``
   and its agents in ``.claude/agents/``, both hidden from git through
   ``.git/info/exclude``. No commit, no shared ``.gitignore`` edit, and
   nothing outside the project is touched. A shared in-repo project keeps
   today's committed ``.claude/settings.json`` and ``.claude/agents/``. This
   replaces ADR-014 D11's user-level design for Claude Code.

Ruling at build (user, 2026-11-11):

.. _adr-020-ruling-9:

9. **The guidelines ruleset follows the docs project.** Increment 1's build
   found that the starter still wrote ``docs/guidelines/ruleset.yaml``, so
   every new project gained a ``docs/`` folder, and in a documentation
   repository the file landed inside the content's own ``docs/`` tree. A
   new project's ruleset lives at
   ``<docs.needs.srcdir>/guidelines/ruleset.yaml``, which is
   ``invariant-docs/guidelines/ruleset.yaml`` for a fresh ``init``. This
   amends ADR-012 ruling 1 for new projects only. Existing projects,
   invariant among them, keep ``docs/guidelines/ruleset.yaml`` byte for
   byte.

Ruling at unblock (user, 2026-11-12):

.. _adr-020-ruling-10:

10. **Unblock first: a local manifest.** In the user's words: "invariant
    does not allow not committing the YAML file in .claude ... some user may
    want to keep it local", and "Keep the fixes small. So you unblock me
    first for now, and then later on we proceed with what we planned." An
    in-repo ``.claude/invariant.yaml`` hidden through ``.git/info/exclude``,
    like the local hooks, is supported, and ``session isolate`` copies it
    into each worktree. This amends D6 for the manifest. The store default
    and its increments continue unchanged.

What was read to write this
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Labels follow ADR-014. **Read** means read in the docs and items at
5c91b07. That covers ADR-014 in full, ADR-016, ADR-017, ADR-018 D3 to D13,
``overview.rst``, ``manifest.rst``, ``cli.rst``, ``state_model.rst``
("Attribution"), IDEA_040, IDEA_048 and BUG_118. Nothing was run. Every
other claim is **reasoned**.

- ``Manifest.locate`` first asks whether a level holds
  ``.claude/invariant.yaml``. An in-repo project does no store lookup, so a
  ``store`` record in an in-repo manifest is refused at load as having no
  store (``manifest.rst``, "Records and their locations"; read). A
  project's configuration therefore already has exactly one home: the
  repository, or a store.
- ``records.*`` and ``paths.docs`` have library defaults at load (``repo``
  and ``docs/architecture``; read). ``init`` writes ``docs.needs.srcdir``
  explicitly (``cli.rst``, ``init``; read).
- ``init``'s docs step can already make a fresh project a store project,
  and then it writes no ``.claude/invariant.yaml`` (ADR-016 D4, built;
  read).
- The store is offered only inside a git repository, at its top level
  (``cli.rst``, ``init``; read).
- The sphinx adapter's detection skips a ``conf.py`` at the location
  invariant reserves for its own docs project, ``docs/``. So a content tree
  at ``docs/`` is never detected as ``sphinx``. That is BUG_118's second
  suspected cause (read in the item; not yet reproduced).
- ``.git/info/exclude`` lives in the git common directory. Every linked
  worktree of a clone shares it, ``git clone`` does not copy it, and it is
  not tracked (git's documented behaviour; reasoned, not run here).

Decisions
---------

- :need:`D1 <DEC_ADR_020_D1>`: A fresh init puts the configuration and every record in a store
- :need:`D2 <DEC_ADR_020_D2>`: Existing projects are unchanged, and no migration is forced
- :need:`D3 <DEC_ADR_020_D3>`: One home at a time; store migrate moves everything to share it, or back
- :need:`D4 <DEC_ADR_020_D4>`: init asks for the home first; the store is the default in every mode
- :need:`D5 <DEC_ADR_020_D5>`: doctor names the home, two homes, and a missing exclusion
- :need:`D6 <DEC_ADR_020_D6>`: A git-ignored .claude/ is not a mode; the store keeps the configuration out of git
- :need:`D7 <DEC_ADR_020_D7>`: The switch lands only after ADR-014's increments 3 to 7
- :need:`D8 <DEC_ADR_020_D8>`: invariant's docs project lives in invariant-docs/, a folder only invariant owns
- :need:`D9 <DEC_ADR_020_D9>`: Hooks and agents are installed only when the user says so, per project, and locally in a store project
- :need:`D10 <DEC_ADR_020_D10>`: A new project's guidelines ruleset follows its docs project
- :need:`D11 <DEC_ADR_020_D11>`: A manifest kept out of git through .git/info/exclude is copied into each worktree
- :need:`I1 <DEC_ADR_020_I1>`: ADR-020 increment 1 as built: how the adapter learns the docs project, and where a new project begins
- :need:`I2 <DEC_ADR_020_I2>`: ADR-020 increment 2 as built: the round trip between the two homes
- :need:`I3 <DEC_ADR_020_I3>`: ADR-020 increment 3 as built: the store home planned before it is written, and what an existing project keeps

.. toctree::
   :maxdepth: 1

   ADR-020/D1
   ADR-020/D10

Increments
----------

Each increment leaves every existing project, in-repo or store, resolving
and wired exactly as before, and proves it with the existing suite.
ADR-014's increments keep their own scope, and increment 3 takes D9's
design. This record adds to increment 7, and adds the switch after it.

.. list-table::
   :header-rows: 1
   :widths: 12 44 44

   * - Order
     - Lands
     - Proven by
   * - Record
     - This ADR, accepted, and ADR-014 D11 and its increment 3 row amended to
       D9. The architecture docs note the unbuilt decisions. **Built.**
     - Docs only: a green ``invariant docs build``.
   * - ADR-020 inc 1 (the docs folder)
     - D8: the starter at ``invariant-docs/`` with ``docs.needs.srcdir`` and
       ``paths.docs`` written explicitly, the reserved names refused at
       ``init``, and the sphinx adapter skipping the resolved source
       directory. It depends on nothing below and may land any time after
       the record. **Built.**
     - ``init`` on a toy repository writes ``invariant-docs/``, which builds
       strictly. A toy content tree at ``docs/conf.py`` is detected as
       ``sphinx`` (BUG_118's case b). This repository resolves and builds
       ``docs/`` exactly as before.
   * - ADR-020 inc 1, follow-up (the ruleset)
     - D10: the starter's ruleset at ``<srcdir>/guidelines/ruleset.yaml``,
       ``guidelines.ruleset`` written explicitly, and the gates' fixes
       naming the docs project's folder. **Built.**
     - A fresh ``init`` writes no ``docs/`` folder. A ``docs/conf.py``
       content repository's ``docs/`` is untouched. This repository resolves
       ``docs/guidelines/ruleset.yaml`` with the same pin.
   * - ADR-014 inc 3
     - ADR-014 D11 as amended by D9: ``records.hooks`` and
       ``records.agents`` ``local``, ``.claude/settings.local.json``,
       shims and agents under ``.claude/``, the ``.git/info/exclude``
       lines, the receipt, isolate rendering into worktrees, the doctor
       rows, ``user`` retired and ``linked-repos.txt`` removed. With it,
       brought forward from the switch at the user's direction
       (:need:`DEC_ADR_014_I3`): ``init``'s ``host:install`` question,
       default no, and ``--host-install``. **Built.**
     - The amended row in ADR-014, and a non-interactive ``init`` that
       installs nothing and names the commands.
   * - ADR-014 inc 4
     - ADR-014 D5 and D9: the docs lock, gates per leg, and the guidelines
       refusal lifted. **Built.**
     - ADR-014's own proof.
   * - ADR-014 inc 5
     - ADR-014 D6 and D7: release, the landing record, half-landed resume,
       sync and ``store clone``. **Built.**
     - ADR-014's own proof.
   * - ADR-014 inc 6
     - ADR-014 D8: the push scan, store git hooks and store-aware routes. **Built.**
     - ADR-014's own proof.
   * - ADR-014 inc 7, with ADR-020 inc 2
     - ADR-014 D12 (``store migrate`` both ways), with D3 here:
       everything moves together, the configuration's keys are
       materialised from the store's level and block, the user-level link
       is removed or written, the wiring converts between ``local`` and
       ``repo``, and the refusals. **Built.**
     - On a copy of a toy in-repo project: ``store migrate --to store``,
       then ``--to repo``. ``config show`` gives the same values, labelled
       ``store:`` and then ``repo:``. Path history is intact both ways, and
       ``invariant-docs/`` is moved with no path rewritten. Installed wiring
       goes from committed to local and back, and ``git status`` is clean
       in the store home. Each of D3's refusals exits 2 with nothing
       written, the root-``conf.py`` refusal included. A failed repository
       merge on ``--to repo`` is half-landed and finished by ``session
       resume``.
   * - ADR-020 inc 3 (the switch)
     - D1, D4, D5 and D9's question: the ``home`` section and
       ``home:location``, ``--home`` and ``--store``, the store default in
       every mode, the level and docs defaults following the home, the
       ``home`` report row and field, and ``doctor``'s ``config home`` and
       ``docs folder`` rows. (``host:install`` and ``--host-install`` landed
       with ADR-014 increment 3.) **Built.**
     - On a toy git repository with a scratch ``INVARIANT_HOME`` and a
       scratch ``HOME``:

       - ``init`` with no terminal leaves ``git status`` empty, writes no
         ``.claude/``, and leaves the scratch ``HOME`` without any Claude
         Code setting. It creates and links a store, sets ``records`` as D1
         says, and builds the starter strictly at ``invariant-docs/`` in the
         store. Its report names the install commands.
       - With ``--host-install``, the local files exist, ``git status`` is
         still empty, and the hooks fire once.
       - A docs-lane session runs from start to merge, and the repository
         holds only its own commit.
       - ``init --home repo`` writes the in-repo layout.
       - Outside a git repository, ``init`` takes ``repo`` and names the
         reason.
       - A root-``conf.py`` content repository is not offered ``repo``,
         and ``doctor`` names the exclude line.
       - On this repository, ``config show`` and ``doctor`` are unchanged
         except for the informational rows.

.. mermaid::

   graph TD
       INIT["cli: init (home step first, host:install last)"] --> Q["core/questionnaire: home section, home:location, host:install"]
       INIT --> STORES["core/stores: store init / link (ADR-014 D2)"]
       INIT -. "only when the user says yes" .-> HOST["hosts/claude_code: wiring_plan(repo or local)"]
       HOST --> LOCAL[(".claude/settings.local.json, hooks/, agents/; .git/info/exclude")]
       ISOLATE["domains/session: isolate"] -. "renders local wiring into the worktree" .-> HOST
       MIGRATE["cli: store migrate --to repo / --to store (ADR-014 D12)"] --> STORES
       MIGRATE --> HOME["core/home: user-level link written or removed"]
       MIGRATE --> HOST
       DOCTOR["cli: doctor: config home, docs folder, host wiring"] --> LOC["core/manifest: locate (unchanged)"]
       SPHINX["adapters/sphinx: detect skips the resolved docs.needs.srcdir"] --> LOC

Alternatives rejected
---------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Alternative
     - Why not
   * - The store as the only home
     - Ruling 4: configuration changes would leave code diffs, fresh clones
       and CI would run unconfigured, and per-commit configuration would be
       lost.
   * - Moving the load-time defaults (``records`` to ``store``,
       ``paths.docs`` to ``invariant-docs/``)
     - It would change what every existing manifest means. Ruling 2 keeps the
       in-repo layout fully supported (D2).
   * - Sharing the configuration alone, with the records left in a store
     - Ruling 5: sharing is everything, one home at a time.
   * - A new ``store share`` / ``store unshare`` pair
     - ADR-014 D12 already owns moving a project's files between the
       repository and a store with their history. A second command would
       fork that owner (D3).
   * - A git-ignored ``.claude/`` for the configuration (IDEA_048)
     - Ruling 3: the store covers it (D6). Amended by ruling 10: the
       manifest alone may be kept local (D11).
   * - Keeping in-repo as the non-interactive default
     - Ruling 7.
   * - User-level hooks, shim and agents (ADR-014 D11 as accepted)
     - Ruling 8: never install globally. The user decides per project.
   * - Installing hooks and agents by default, or without asking
     - Ruling 8.
   * - Hiding local wiring through the shared ``.gitignore``
     - Ruling 8: it would be a committed edit to the user's repository.
       ``.git/info/exclude`` is clone-local.
   * - Keeping ``docs/`` for invariant's docs project in new projects
     - Ruling 6: it collides with a documentation repository's content
       and causes BUG_118's second cause.
   * - Editing a content repository's ``conf.py`` to exclude
       ``invariant-docs``
     - Ruling 6: invariant never edits it, and ``doctor`` names the line.
   * - Switching the default before ADR-014's increments 3 to 7
     - D7: there would be no wiring without a commit, a docs gate that
       cannot pass, no landing record, no route to a second machine, no
       privacy screen and no way back.

Consequences
------------

- A new project commits nothing of invariant's and leaves the shared
  ``.gitignore`` alone. Its configuration and records are reviewed and
  versioned in the store.
- Nothing invariant does reaches outside the project, apart from the store
  and the user level's ``repos:`` link (ADR-014 D2). A machine gains no
  global hook, shim or agent, and an unrelated repository never sees
  invariant.
- A project the user does not choose to wire has no hooks and no agents.
  Its gates still answer through the CLI, but nothing enforces them in the
  host. ``init``'s report and ``doctor`` name the commands that wire it.
- In a store project, a configuration change is not in the repository's
  pull requests, and a fresh clone or CI is unconfigured until it links the
  store. Ruling 4 names these costs, and they are why sharing stays one
  command away (D3) and is named by ``init``'s report and by ``doctor``.
- A documentation repository whose content ``conf.py`` is at the root
  shares its configuration only after its maintainers add one
  ``exclude_patterns`` line.
- invariant and Heap are unchanged. Their in-repo layout is their choice to
  share, and invariant keeps ``docs/``.
- IDEA_048 closes, merged into IDEA_040. BUG_118 keeps only its first
  cause once increment 1 lands.

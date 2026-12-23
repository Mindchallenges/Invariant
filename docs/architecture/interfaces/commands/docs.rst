invariant docs
==============

::

   invariant docs assess [--json]
       Print the assessment of the architecture docs (ADR-016 D1 to D3,
       increment 1): every gap by check, a line `<check>: off` for each check
       `docs.assess.checks` leaves out, then a one-line summary and the input
       digest. Read-only. Exit 0 whatever the gaps; 2 on a configuration it
       cannot load. The docs are read at the resolved `paths.docs`, joined onto
       the store root under `records.docs: store`. `domains/docs` owns the
       assessment:
         sections  each heading of `docs.assess.sections` found in no doc,
                   compared after whitespace normalisation and case folding,
                   counted once across the docs
         areas     each source area no doc names as a whole word; the areas
                   come from the adapter's `source_areas` hook, from globs or
                   from a declared list (`docs.assess.areas`), less `exclude`.
                   An adapter that cannot tell is a gap naming the ecosystem.
                   Where the docs are a sphinx-needs project (`docs.format:
                   sphinx` and the docs project's `conf.py` lists
                   `sphinx_needs`), only an `element` need's title and content
                   name an area (ADR-018 D11); prose elsewhere does not
         links     each relative link whose target does not exist, by file and
                   line. Anchors and queries are stripped; external URLs and
                   root-absolute paths are never checked
       Headings and links are read through `core/docformat`'s reader for
       `docs.format`. Markdown has one, and so has `sphinx`, which reads the
       `.rst` files (ADR-018 increment 2): section titles, and the `:doc:`,
       `toctree`, `:download:`, `include`, `image` and `figure` targets and
       hyperlink targets, a document name resolving to its `.rst` file, with
       literal blocks, code directives and comments skipped. Any other format
       makes `sections` and `links` report "not assessable: no reader for
       <format>", never a pass, and `areas` reads every file's text. Files are read in sorted order and
       the digest covers every input (the settings, each doc's bytes, the
       areas, each link target checked), so two runs over an unchanged tree
       print byte-identical output. Anything under a dot-named directory of the
       docs is held out, and so is any dot-named file, the adoption receipt
       among them. `--json` carries the same, the gaps under `checks`.
       Under `docs.adopt.mode: copy` an `adoption drift` heading follows the
       digest, naming each original file changed, added or removed since the
       copy (`domains/docs.adoption_drift`, the `doctor` row's own read), and
       `--json` adds it as `adoption`. Without that mode neither appears, so
       the output is what it was before increment 4.

   invariant docs assess --plan [--json]
       Record the all-at-once plan (ADR-016 D5, ruling 9, increment 2): a
       parked `docs`-lane session, `document-architecture-<id>`, whose plan
       holds first one `Write the missing sections: <list>` line when the
       `sections` check has gaps, then one `Document <area>` line per area no
       doc names (`domains/docs.plan_deliverables`). A gap no doc can close
       (a check with no reader, areas that cannot be derived) and a broken
       link are not planned. The session binds no host and is registered as put
       down (`SessionDomain.start(parked=True)`), so `doctor`'s parked row and
       the greeting offer it and `session resume` picks it up; its `docs`
       pipeline starts in `drafting`, and each deliverable is written and
       reviewed through that lane. The output never prints `session <id> (`,
       the binding sequence, so the command that records the plan is not bound
       to it. Refused, exit 2, until the base carries the manifest: in an
       in-repo project, `.claude/invariant.yaml` committed at HEAD. A second
       run while the plan is parked is refused by `session start`'s fork
       guard, naming it. No gap a doc can close records nothing and says so.
       `--json` adds `plan`: `{"session", "id", "deliverables"}`, or null.
       `init`'s all-at-once choice runs the same code.

   invariant docs adopt <source> --mode in_place|copy [--force] [--dry-run] [--json]
       Adopt existing documentation as the architecture docs (ADR-016 D7, D8,
       increment 4). The mode is configuration, not a flag of each later run:
       the command writes `docs.adopt.mode` and `docs.adopt.source`, at the
       project's own level (the in-repo manifest, or this repository's block in
       its store, as `init`'s store choice writes it). `<source>` is a
       directory, read against the working directory when relative; dot-named
       files under it are held out, and one holding no other file is refused.
       `docs.format` is set from the source's detected format
       (`core/docformat.detect_format`: the format most of its document files
       carry, `.rst` read as `sphinx`).
         in_place  `paths.docs` points at the source, and under a store
                   `records.docs` names the root it lies under (`repo` or
                   `store`). The source must lie under the repo root or the
                   store root, below the root itself, because a path key cannot
                   be absolute (ADR-014 D1); outside both it is refused,
                   offering copy. A format with no reader is refused naming it
                   and offering copy (ruling 5). Nothing is copied, so the
                   docs-first gate reads, and agents update, the original.
                   Markdown is refused in place, offering copy (ADR-018 D11):
                   Markdown is adopted by copy only, into a migrating project,
                   whose migration converts it.
         copy      every file is copied into the resolved docs location (repo,
                   or store under `records.docs: store`), and the original is
                   never written. Any format copies; one with no reader is
                   said at copy time to make the `sections` and `links` checks
                   report not assessable (ruling 10). The receipt
                   `<docs location>/.invariant-adoption.yaml` records the
                   source, the time, and per file the SHA-256 of the original
                   and of the copy. The source is spelled relative to the root
                   `records.docs` names when it lies under it, else as given,
                   absolute. Running it again re-copies, but is refused, naming
                   the files, when it would write over a copy edited since the
                   receipt or over a file no earlier copy wrote, unless
                   `--force`. A copy whose original is gone is kept and named.
                   The source and the docs location may not lie one inside the
                   other.
       Refused, exit 2, before anything is written: a mode outside the two, a
       source in any format but `sphinx` in an enforced project (ADR-018 D11),
       a receipt that cannot be read, and in a store project a key the pointer
       sets, because the pointer is read above the store's block and would
       silently win. A file holding comments a rewrite would drop is not
       rewritten: in the in-repo manifest the settings are appended as a block
       of their own when the file sets none of their top-level keys and the
       result reads back as the merge (`core/stores.write_repo_settings`);
       otherwise, there and in a store file, nothing is written to it, and the
       block to add by hand is printed and carried under `--json` as
       `settings_by_hand` (`{"path", "reason", "yaml"}`). `--dry-run` says what
       it would write and writes nothing. `--json` carries the plan: `mode`,
       `source`, `location`, `format`, `assessable`, `files`, `overwrites`,
       `kept`, `settings`, `written` and `dry_run`.

       Built (ADR-018 D4, D5, increment 3):
         docs venv [--check]    create `<srcdir>/.venv` with `uv venv` when it
                                is absent, then `uv pip sync` it to
                                `<srcdir>/requirements.txt` when every package
                                there is pinned with `==`; any other file
                                (ranges, includes) is first resolved with `uv
                                pip compile --python <.venv>` into
                                `.venv/invariant-requirements.lock.txt`, which
                                is synced instead (BUG_124,
                                DEC_ADR_018_B124). Then `uv pip check`
                                and `.venv/bin/sphinx-build --version` must
                                pass, and only then is the file's SHA-256
                                recorded in
                                `.venv/invariant-requirements.sha256`, removed
                                before the first step. `--check`
                                creates nothing and exits 1 unless the
                                environment is present and its recorded hash
                                matches the file. No `uv` on `PATH`, no
                                requirements file, a failed step, a package
                                missing what it needs (quoted from `pip
                                check`; a pinned file is told to pin it too)
                                or a `sphinx-build` that is absent or does not
                                run is refused, naming it, and leaves the
                                environment out of sync. `--json` carries
                                `srcdir`, `venv`, `present`, `in_sync` and both
                                hashes.
         docs build [--force]   the strict build: `<srcdir>/.venv/bin/sphinx-build
                                -E -W --keep-going -n -b html -D
                                needs_build_json=1 <srcdir>
                                <state>/docs/build/html`, under a lock on the
                                state root (a second build refuses rather than
                                share the output directory). An absent or stale
                                environment is refused naming `invariant docs
                                venv`, and records nothing. The record,
                                `<state>/docs/builds/<digest>.json`, holds the
                                exit status, every `WARNING:`/`ERROR:`/
                                `CRITICAL:`/`SEVERE:` line read by the `sphinx`
                                adapter's parser and spelled from the project
                                (file, line, `[type]`), the documents read, the
                                command, and the path of the build's
                                `needs.json`, kept beside the record as
                                `<digest>.needs.json`. The digest is of the
                                source directory's tree (core/needs,
                                `tree_digest`). A tree already recorded green is
                                not built again unless `--force`; a red one is.
                                Exit 0 when green, 1 when not. `--json` carries
                                the record and `built`.
       Built (ADR-018 D7, increment 5):
         docs decision new "<title>" [--dry-run]
                                mint the next decision record page,
                                `<srcdir>/decisions/ADR-<nnn>-<slug>.rst`: the
                                label `adr-<nnn>`, the title, and one need, the
                                record, of the `decision` role's first type
                                (`.. dec::`, id `DEC_ADR_<nnn>`) in the first
                                of `docs.needs.decision_statuses`. The number is
                                taken from the counter all worktrees share: one
                                past the highest it has given and any `.rst`
                                there or in the main checkout spends, by file
                                name or by a decision type's `<prefix>ADR_<n>`
                                need id. `--dry-run` says it and takes none; a
                                counter that cannot be read is refused (ADR-046
                                D11). The page is appended to the last
                                toctree of `decisions/index.rst` (one is added
                                if there is none; a `:glob:` toctree is left
                                alone). Refused, writing nothing, for a title
                                that is not one line, no docs project, or no
                                `decisions/index.rst`. The output names what the
                                record owes next: its decisions as needs linked
                                as `docs.needs.require_links` asks, `docs build`,
                                and `session decisions add`. `--json` carries
                                `id`, `number`, `status`, `path`, `index` and
                                `dry_run`.
       Built (ADR-018 D14, increment 6):
         docs migrate adr <files>... [--from <reader>] [--dry-run]
         docs migrate prose <files>... [--into <dir>] [--from <reader>] [--dry-run]
                                Markdown into the docs project through the
                                pandoc `pypandoc_binary==1.17` installs in
                                `<srcdir>/.venv` (refused, naming that line and
                                `invariant docs venv`, when the environment
                                lacks it or is out of sync). pandoc reads the
                                Markdown (`gfm` unless `--from` names another
                                reader) into its tree, `core/mdconvert`
                                rewrites it, and pandoc writes the rST. A link
                                to another record's file becomes `:need:` to its
                                record need; one to a page of the docs project
                                (in the batch, or there already) becomes
                                `:doc:`, its anchor dropped and said; an
                                external URL stays. Raw HTML, an in-page
                                anchor, and a link to anything else are not
                                converted: the smallest block holding one is
                                left as `.. invariant-unconverted:: <reason>`
                                with its Markdown inside, which nothing
                                registers, so the strict build fails on it. An
                                HTML comment becomes an rST comment; a
                                `mermaid` or `plantuml` block its directive.
                                `adr`: each file becomes
                                `<srcdir>/decisions/ADR-<nnn>-<slug>.rst`,
                                keeping its number, the record a need
                                (`DEC_ADR_<nnn>`, its status the first word of
                                `Status:`, one of
                                `docs.needs.decision_statuses`; `amends` and
                                `supersedes` read from the metadata) holding
                                the metadata list, each `D<k>` heading a need
                                `DEC_ADR_<nnn>_D<k>` `part_of` it, and each
                                ruling under a "Rulings" heading its own
                                paragraph under `adr-<nnn>-ruling-<k>`; listed
                                in `decisions/index.rst` in number order. A
                                number already spent there, or carried by two
                                files, is refused. `prose`: each file becomes
                                its `.rst` beside it, or under `--into`, inside
                                the docs project and never over a page, listed
                                in the nearest `index.rst` at or above it. A
                                page under `paths.docs` owes its element needs,
                                which the converter never writes. Every file is
                                converted before anything is written, so a
                                refusal writes nothing; the Markdown is never
                                deleted (the migration session does that).
                                The output names, per page, the needs, each
                                construct left unconverted, the notes and the
                                index; `--json` carries `pages` (`source`,
                                `path`, `needs`, `unconverted`, `notes`,
                                `index`, `element_owed`) and `dry_run`.
       Built (D11, increment 4): `docs adopt` of Markdown docs is limited to
       copy mode into a migrating project, which the migration then converts
       (`docs adopt`, above).

       A Sphinx tree adopts in place like Markdown: its `.rst` files make the
       detected format `sphinx`, which has a reader (built in ADR-018 increment
       2), so `paths.docs` points at it and the assessment reads it. With
       `records.docs: store` an adopted source is store docs like any other, so
       ADR-014 D5's docs lock covers it.
       Built (ADR-014 D5, increment 4a; the session's docs lease, a store
       project only):
         docs lock [<unit>...] [--wait [--timeout <s>]] [--id <session>]
                                take the store's docs-lock units in key order,
                                or, with none named, report where the lease
                                stands. A unit is an area's name, `area:<name>`,
                                `file:<store path>`, or a store path, absolute
                                or store-relative, which resolves to the area
                                its patterns put it in, else to that file
                                (`core/doclock`). Free units are granted at
                                once; at the first busy one the session is
                                queued, first in, first out, and the units
                                after it wait in order ("then"). A unit that
                                sorts before one the session holds is a late
                                unit (ruling 21): granted if free; if busy, the
                                session backs off, releasing every held unit
                                that sorts after it (each passes to its queue's
                                head) and queuing for the late unit and then
                                those; refused, changing nothing, while one of
                                them has uncommitted changes, naming the paths.
                                It never loops. `--wait` blocks until every
                                unit is granted, or for `--timeout` seconds
                                (600 by default), on the lease's named pipe,
                                which a hand-over writes to; timing out exits
                                1 and keeps the place. The output names what
                                was granted, backed off and passed on, what is
                                held, the queue position and its holder, and
                                what follows; `--json` carries `lease`,
                                `granted`, `held`, `queued` (unit: `position`,
                                `holder`), `pending`, `backed_off`, `released`
                                and `handed`. Each grant opens a span on the
                                session's store leg (state model, "What the
                                record carries beyond the state"). Refused,
                                exit 2: in an in-repo project, with no session,
                                for an area the store does not declare, for a
                                path outside the store, and for a path under a
                                data record kept in the store, memory, the
                                backlog, reports or sweeps, which are written
                                outside the lock (ruling 20).
                                Built (ADR-014 D7, increment 5a): taking units,
                                or a takeover, pulls the store first, as
                                `session start` does, and prints the outcome
                                above the lease (`store_pull` under --json); a
                                pull that must stop takes nothing (exit 2). A
                                report of the lease pulls nothing, and the
                                hook's on-access grant never fetches.
         docs lock --take-over <unit> --reason <why> [--id <session>]
                                take one unit of another session's stale lease
                                over: its heartbeat older than
                                `store.docs_lock.lease_minutes`, or its host
                                process dead by the attention sidecar's `pid`.
                                Recorded in both sessions' `overrides` (rule
                                `store.docs_lock`, the unit, the reason, who
                                took it from whom); the holder's span closes
                                as `taken_over`. Refused with no reason, for a
                                free unit, for one the caller holds, and while
                                the holder's lease is live.
         docs unlock [<unit>...] [--id <session>]
                                release the named units, or every one, in any
                                order; it never waits. Each passes to the head
                                of its queue in the same write, which may then
                                take what it waits for next. Refused, changing
                                nothing, while a unit's paths carry uncommitted
                                changes in the store's checkout: commit the
                                update on the store's main line first. A
                                release with nothing written is allowed, and
                                its span's `changed` is empty. Naming a unit
                                the session only queues for drops it; naming
                                one it neither holds nor waits for is refused.
                                Built (ADR-014 D6, increment 5b): the release
                                lands the store leg. The units it would
                                release are checked for uncommitted changes
                                first; then, with a remote and pull on
                                (`sync`), the store is pulled as `store pull
                                --replay` pulls it, printed above the lease
                                (`store_pull` under --json): behind
                                fast-forwards, and past a remote that moved
                                the unpublished commits are replayed on top.
                                A file changed on both sides since the merge
                                base stops the release with both diffs and
                                every unit still held (exit 2, ruling 9), and
                                so does offline under `sync.offline: stop`;
                                offline otherwise warns and releases. Another
                                session's held unit does not hold the replay,
                                since a release never waits. A release that
                                leaves the session holding no unit records
                                `landing.store`, the store's sha (`landing`
                                under --json). Releasing only a queued want
                                pulls nothing.
       The heartbeat is written by `docs lock` and `docs unlock`, at most once
       a minute. Landing, teardown and abandoning release every unit the
       session holds or waits for (`domains/session`). The gates that read the
       spans (ADR-014 D9, increment 4c-1): `docs.updated` counts a store doc
       committed under a span that also holds its read, and
       `store.docs_lock_released` holds a store project's design state until
       `docs unlock` has released every unit.
       Built (ADR-014 D5, increment 4b): the lock is enforced at the host. A
       Read, Edit or Write of a store policy path takes the path's unit in
       the same hook call when it is free, with an empty queue, and when the
       session's lease waits for no unit sorting before it, for a session the
       call proves; otherwise `store.docs_lock_held` (pre-tool-use, block)
       refuses it, naming the unit, its holder, the queue position, and the
       `docs lock` command to run (`--wait` when queued, `--take-over` when
       the holder is stale). Memory and the other data records kept in the
       store are outside the lock (ruling 20), and so is the store's git
       directory. The store's `invariant.yaml` is under it, its own unit
       `file:invariant.yaml` unless a declared area matches it
       (DEC_ADR_014_B143): since increment 4c-2 it holds the guidelines'
       policy keys. `rules loosen`, `rules carry-over` and `store migrate`
       write it from the CLI, outside every hook, and take no unit for it; a
       session holding its unit cannot `docs unlock` while such a write is
       left uncommitted. The hook calls keep the lease's
       heartbeat (`invariant hook`, below), and the turn context says which
       units a release passed to the session (`invariant context`, below).

Pages, moves, records and the look
----------------------------------

::

   invariant docs page new <level> "<title>" [--in <group>] [--id <session>] [--dry-run]
       Write a page from its level's pattern and list it, with the index of a
       level or group when it is the first page there. The need is of the
       level's type, or the project's first element type; its id comes from the
       title. Refused, writing nothing: a level the project does not have, a
       title that gives no name, a page that is there, an id any page of the
       docs project holds.
   invariant docs move <plan.yaml> [--id <session>] [--dry-run]
       Move the text of old pages to new ones by a plan. Every line goes to one
       page. The new pages, read back, must hold the same lines, needs, labels
       and links and keep to `docs.pages.max_lines`, or nothing is written. An
       old page becomes a signpost, unless the plan has it among the new pages
       too: then it stays and lists what left it. A rule that watches an old
       page gets the plan's `watch` globs. Owes `guidelines render` (when the
       ruleset changed) and `docs build`.
   invariant docs decision split <ADR-nnn>... | --all [--id <session>] [--dry-run]
       Cut a record over the limit into its page and `decisions/ADR-<nnn>/`. The
       page keeps its need, the list of its decisions and the increments table.
       Refused: a record that fits, is not there or holds no need of its own.
   invariant docs theme [--check] [--force] [--id <session>]
       Write the look into the docs project, or say how it stands; exit 1 where
       it is not current. A file the project changed is kept without `--force`.

All four take ``--json`` (:need:`DEC_ADR_047_D4` to :need:`DEC_ADR_047_D7`). A refusal by
the first three exits 2.

Two more checks of ``docs assess``
----------------------------------

``size`` names each page of the docs project (the architecture pages where there is none) over
``docs.pages.max_lines``, the longest first, unless it holds one decision or item alone or invariant writes it.
``levels`` names a required level with no page, an architecture page on no level (the index, signposts and
generated pages aside) and a level folder with no index; it is one line where no level folder holds a page.
With a format that has no reader, every check but ``areas`` is "not assessable" (:need:`DEC_ADR_047_D3`).

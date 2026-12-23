invariant store migrate
=======================

::

   invariant store migrate --to repo|store [--records <type>,...] [--store <path>] [--dry-run]
       ADR-014 D12, with ADR-020 D3. Move a project's records between the
       repository and a store, with their history, as its own session lane
       landed through ADR-014 D6. The configuration has one home, and it is
       in the repository only while every record is. invariant-docs/ has the
       same relative path in both homes, so the docs move is a plain move.
       Refused, exit 2, with nothing written, naming each reason.

       --to store: built (increment 7a, DEC_ADR_014_I7A). Run in an in-repo
       project's main checkout, at its top level. It moves everything:
       every data and policy record (the docs project's folder whole, the
       backlog, the guidelines, memory, reports, sweeps) becomes `store`,
       and `hooks` and `agents` become `local`; a record whose path key is
       absolute or outside the repository stays `repo`, and is named. The
       target is --store (an existing store, or an absent or empty folder
       for a new one), else a new store at ~/.invariant/stores/<name>, named
       as `store init` names one. The command:
         1. writes this repository's block in the store's invariant.yaml:
            every key .claude/invariant.yaml sets but `version`, and the
            `records` above; a new store is created and committed at once;
         2. links the repository at the user level, at once (the in-repo
            manifest is found first until the merge, so nothing resolves
            differently), and installs the store's privacy hooks;
         3. starts a parked `chore`-lane session, `store-migrate-to-store-<id>`,
            isolated into its worktree, and commits the repository leg on its
            branch: .claude/invariant.yaml, the moved records and the
            committed wiring (each shim, this library's settings entries, the
            settings file when nothing else is in it, and each library agent
            as installed; one edited since stays committed and is named)
            removed;
         4. carries the moved paths' history into the store with `git
            fast-export`, on top of its HEAD, the same relative paths and the
            original commits, under the session's docs-lock grants, commits
            the block in an existing store, and releases the units, which
            lands the store leg (`landing.store`).
       It writes `<state root>/migrate.json`, naming the session, while the
       move is under way. The output never prints `session <id> (`; it names
       `session resume <name>` and `session merge --id <id>`. The repository
       leg is reviewed and lands at `session merge` like any change. The
       session's worktree resolves as a store project, so `docs.builds_strict`
       and `docs.needs_traceable` read its store leg (ADR-014 D9, BUG_123):
       the moved docs project is judged against `invariant docs build`'s
       record for the store tree, run from the session's worktree. Once the leg has landed, the committed wiring is installed again as `local`
       (.claude/settings.local.json, listed in .git/info/exclude), the move
       is recorded finished and the marker removed. A repository merge that
       fails is recorded on the session's landing record, half-landed, and
       finished by `session merge` or `session resume`. With a remote the
       output says that every other clone finds no configuration after the
       merge until it links the store. Ignored files under a moved folder
       stay in the working tree, named. --json carries `to`, `store`,
       `created`, `identity`, `session`, `worktree`, `branch`, `repo_commit`,
       `store_commits`, `landing`, `roots`, `moved`, `records`, `kept`,
       `wiring`, `kept_agents`, `left` and `remote`. Refused: outside a
       project, below the top level, from a linked worktree, in a store
       project ("the configuration is already in store <name>"), with
       .claude/invariant.yaml not committed at HEAD or changed, on a detached
       head, over uncommitted changes on a path it would change (the moved
       records and the committed wiring), with the docs project in a content
       folder (docs/, doc/, source/ and their source/, naming invariant-docs,
       ADR-020 D8), into a store already listing the repository or with the
       repository linked to another store, over a target path already in the
       store (it never writes over a file or merges a folder), into a store
       whose invariant.yaml holds comments or has uncommitted changes, into
       a store behind or diverged from its remote (naming `store pull`;
       nothing is pulled), into a folder that is no store and is not empty,
       and while another session holds or queues for a docs-lock unit of a
       path it would write.

       --to repo: built (increment 7b, DEC_ADR_014_I7B). Run in a store
       project's main checkout, at its top level; that is how a project
       shares its configuration. It moves everything back: every record
       kept in the store returns to the same relative path with its history
       (the docs project's folder whole), and the configuration becomes
       .claude/invariant.yaml, written with every key the store's own level
       and this repository's block set, the block winning, less `store` and
       `records` (each record `repo`, the load-time default) and the keys
       only a store project may set (`sync`, `privacy.store`), which are
       left behind and named; the output names each key copied from the
       store's own level. `config show` then resolves the same values,
       labelled `repo:`. The command:
         1. starts a parked `chore`-lane session, `store-migrate-to-repo-<id>`,
            isolated into its worktree;
         2. lays the repository leg on its branch: the records' history carried
            from the store with `git fast-export`, the original commits, the
            manifest written, a committed pointer (.invariant.yaml) removed,
            and the local wiring in its committed form (.claude/settings.json,
            .claude/hooks/, .claude/agents/, through the same install plan;
            a file edited in the main checkout since the local install is
            committed as edited, and named), committed;
         3. removes this repository's block and its records' files from the
            store and commits that there, under the session's docs-lock
            grants, then releases the units, which lands the store leg
            (`landing.store`). The store's own level is never changed; a
            store left serving no repository is kept, and the output says so.
            Ignored files under the moved folders stay in the store, named.
       Until the merge the main checkout finds neither home: every command
       there refuses, naming the session and its worktree, except `session
       merge` and `session resume`, which finish the move from the main
       checkout and read the project from the session's worktree. Once the
       repository leg lands, the local wiring's entries in
       .claude/settings.local.json, its .git/info/exclude lines and its
       receipt are removed (the files are tracked now), the user level's
       link is removed (`store link`'s inverse), the move is recorded
       finished and the marker removed. The landing renders no plan page:
       the page came back with its history, and the completed move leaves
       the working tree clean (BUG_173, DEC_ADR_032_B173). A repository
       merge that fails is
       half-landed and finished by `session merge` or `session resume`, run
       in the main checkout. --json carries `to`, `store`, `identity`,
       `session`, `worktree`, `branch`, `repo_commit`, `repo_commits`,
       `store_commit`, `landing`, `roots`, `moved`, `records`,
       `from_store_level`, `dropped`, `wiring`, `edited`, `pointer`, `left`
       and `serves_none`. Refused: outside a project, below the top level,
       from a linked worktree, on a detached head, in an in-repo project
       ("the configuration is already in the repository"), in a project its
       pointer alone defines, with --store, with the docs project in a
       content folder (ADR-020 D8), with a conf.py at or above the docs
       project's folder (the repository root's among them) whose literal
       exclude_patterns do not exclude it, or cannot be read to tell (naming
       the line to add; invariant never edits it, ruling 6), over any path
       the move would add that already exists in the repository, tracked,
       untracked or ignored (it never writes over a file or merges a
       folder), over a wiring path in the main checkout that git neither
       tracks nor ignores, over an uncommitted pointer, over uncommitted
       changes in the store's paths it moves or its invariant.yaml, when
       that invariant.yaml holds comments, when another repository of the
       store names one of the records it moves, while another session holds
       or queues for a docs-lock unit of a path it removes, and while the
       store is behind or diverged from its remote (naming `store pull`;
       nothing is pulled).

       --to store --records queue: built (ADR-035 increment 3,
       DEC_ADR_035_I3). Moves only the queue of an in-repo project into a
       data store; the configuration, docs and backlog stay in the
       repository (ADR-035 D1, D10). --records takes records of
       DATA_STORE_RECORDS (core/manifest; `queue` alone). Planned first
       (core/storemigrate.plan_queue_to_store, a QueueToStorePlan), each
       refusal named, exit 2, nothing written: not run in an in-repo
       project's main checkout at its top level; a record outside the table
       (naming it); the project's own level not committed, or with
       uncommitted changes; a queue file that is not tracked at HEAD under
       paths.queue inside the repository; an own level whose `records`
       cannot take `queue: store` by a line edit (flow style; the line to add
       is named); a target store that lists this repository with settings,
       or is a home (its own level names a `project`, or it lists any
       repository with settings); the repository linked to another store;
       an existing store whose invariant.yaml would gain the block but holds
       comments or has uncommitted changes; a store behind or diverged from
       its remote (ADR-014 D7, naming `store pull`); a plan.rst beside the
       queue's store path without the managed marker; a store migrate
       already under way (the marker names its session); a default store
       path already listing the repository (naming --store). The queue's and
       the page's working changes in the main checkout are not refused: the
       chain's writes go on, and the move's merge carries them. Where
       .claude/invariant.yaml already sets records.queue: store, the command
       says the queue is already in a data store, names it (or why it is not
       on this machine) and exits 0. --dry-run prints the plan and writes
       nothing (built for --records queue only; refused with a whole move).
       The command:
         1. the store leg, at once: the store at --store, else the store the
            user level links the repository to, else the default
            <invariant home>/stores/<name> (store_naming, ADR-014 D2's
            collision rule); a new one is a git repository with no remote
            whose invariant.yaml is `version` and `store.repos.<identity>: {}`;
            an existing one gains that block where it lacks it. The privacy
            hooks are installed (pre-commit, commit-msg, pre-push), the
            invariant.yaml is committed through them, and the user level is
            linked (repos.<identity>.store). Nothing reads the store yet;
         2. starts a parked `chore`-lane session, `store-migrate-queue-to-store-<id>`,
            isolated into its worktree, recorded as the move (`migrate` with
            `records: [queue]`, and the marker), and commits the repository
            leg on its branch: the own level gains records.queue: store (its
            lines alone), the queue file and the plan page are deleted, and
            the docs index loses the starter's toctree line `   plan` (a
            toctree left empty goes with it); an index listing `plan` any
            other way is not edited and is named for the user.
       The output says loudly, where the store has no remote, that the queue
       will live on this machine only (ADR-035 D11): another clone or CI reads
       records.queue: store and finds no queue until it links the store.
       Until the merge the main checkout still reads its own queue, and the
       chain keeps writing it; `session merge` carries it into the store
       under the queue's lock (ADR-035 increment 4, below). --json carries `to`,
       `records`, `store`, `created`, `identity`, `session`, `worktree`,
       `branch`, `repo_commit`, `store_commit`, `landing`, `manifest`,
       `deleted`, `index`, `index_named`, `remote` and `dry_run`; the
       already-moved answer carries `to`, `records`, `already` and `store`.

       --to repo --records stays refused (ADR-035 ruling 4, DEC_ADR_035_D17),
       naming IDEA_080, the reverse move's idea. --records in a store project
       stays refused, naming IDEA_053 (single-record moves within a store
       project). Both exit 2, nothing written.

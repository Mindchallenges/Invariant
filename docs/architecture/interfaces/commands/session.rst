invariant session: start to merge
=================================

::

   invariant session start <name> [--base <branch>] [--force]
       The session id is APPENDED to the task slug, so the name a human types is
       an address: `add-widget` registers as `add-widget-a3f9c1de`. Uniqueness is
       then structural rather than checked — ids are unique, therefore `slug-id`
       is — and `session resume` can take the name back.

       REFUSED when the same task slug already has a session parked here, because
       that is the fork this whole model exists to prevent: a second host session
       starting a second invariant session under one task name leaves two branches
       holding half the work each. The refusal names the parked session, prints
       its plan, and gives the command that picks it up. `--force` starts a
       genuinely separate session; it is the escape the refusal's own last line
       names, and it was passed through to the domain only when the commands
       below landed — until then that line named a flag the CLI did not have.

       WARNS, below the first line, when the name ends in a queued entry's id
       (the chain prompt's `{ref}-{entry}`) or names a queued entry's ref, and
       that entry is not the one the hand-over would start by rank: the line
       names the entry the walk chooses, or the loop that holds the queue,
       and the entries above it that were skipped and why (ADR-038 ruling 14,
       DEC_ADR_038_D14). It is a warning: the session registers all the same,
       and a queue that cannot be read warns nothing.

       Built (ADR-014 D7, increment 5a): in a store project the store is
       pulled first, as `sync` says (`store pull`, above, without --replay),
       and the outcome is printed below the binding line and carried under
       --json as `store_pull` (null when nothing ran: an in-repo project, or
       `sync.pull_at_start: false`). Behind fast-forwards, ahead carries on,
       offline warns and the session records `store_pull: stale`. A pull
       that must stop refuses the start with exit 2, registering no session
       and moving no branch: diverged (naming `store pull --replay`), offline
       under `sync.offline: stop`, and a fast-forward over uncommitted
       changes on the paths it would change. A pointer or a user-level link
       naming a store not on this machine stops before that, naming the
       `store clone` command to run.

       Built (ADR-051 increment 1, DEC_ADR_051_D8): while less than
       storage.warn_below is free on this machine one line says how much, and
       what waits for it. --json carries it as `space` (null with room enough,
       or where it cannot be read). It never blocks.

       Built (ADR-014 D8, increment 6): in a store project, session start
       installs or repairs the store's privacy hooks (`store hook`, above),
       printing a line when it wrote one or could not.

       Built (BUG_142, DEC_ADR_014_B142): in a store project the session is
       registered with its store leg, recording `started_at_sha`, the store's
       HEAD after the pull, from which `guidelines show --touched` reads the
       store files the session's change touched. Nothing is printed for it.

       Built (ADR-014 ruling 22, increment 5b): a pull that moved the store
       names every `commands.*` value it changed, old and new, below the pull
       line ("the store's pull changed a command the gates run"), and
       --json carries them as `commands_changed` (`key`, `old`, `new`; empty
       when none changed or nothing was pulled). The values compared are the
       ones the project resolves, so a store value the repository's own level
       overrides is not named. It never blocks.

       --base is the branch the worktree is cut from and merged back into. It
       defaults to the branch the MAIN CHECKOUT has checked out, and the choice
       is printed on the line after the registration line, at the one moment
       somebody is looking. It used to default to a literal `master`, which
       nothing read before `isolate --execute` — so a repository whose default
       branch is `main` failed there, with git's `invalid reference: master`. A
       checkout that cannot name its branch — a detached HEAD, or no repository
       at all — is REFUSED with the flag named, never guessed at: a wrong base
       surfaces at isolate or merge time, the worst place to learn it. Line one
       of the output is unchanged; it is the host's binding contract (see
       `session resume`).
   invariant session isolate            Print the worktree and branch to create,
                                        or create them with --execute.
       Built (ADR-014 D11, ADR-020 D9, increment 3): when the main checkout
       has a `local` install on record (its receipt), --execute then renders
       that wiring into the new worktree, through the same install plan:
       `.claude/settings.local.json`, the shims and the agents, as
       `records.hooks` and `records.agents` say. A worktree holds only
       committed files, so without it a host started there would have no
       hooks. Nothing is recorded: the exclude lines are shared by every
       worktree of the clone, and the files go with the worktree. The output
       names what was rendered; `--json` carries `rendered`.
       Built (ADR-020 D11): before that, a main-checkout
       `.claude/invariant.yaml` that is untracked and git-ignored (kept
       local through .git/info/exclude) is copied into the new worktree,
       where the shared exclude keeps it out of `git status`. A manifest the
       base carries is never overwritten. The output says so; `--json`
       carries `manifest_copied`.
   invariant session status [--json]
       Built (ADR-014 D5, increment 4a): in a store project, a `docs lock`
       block lists each held unit of the store with its holder, how long it
       has held it, its queue, and STALE with the reason when the holder's
       lease is stale. An in-repo project prints nothing new.
       Built (ADR-014 D7, increment 5a): a `store pull  stale` line when the
       session's last pull could not reach the store's remote, naming
       `invariant store pull`.
       Built (ADR-021 D4, increment 1): an `owed` line per step the project
       owes, its debt count, the commit of the oldest and `invariant step
       run <name>`, which clears them. Debts are the project's, so every
       session shows them; none owed prints nothing.
       Built (ADR-014 D6, increment 5b): a `landing` line in a store project:
       "docs landed, code pending" with the store's sha once a release left
       the session holding no unit and before its merge; "half-landed",
       naming the store's sha and git's reason, once a repo merge failed,
       with the two commands that finish it; and the failed merge alone for
       a session whose docs never landed. An in-repo session prints none.
       Built (ADR-046 D18, increment 5): a `heavy run` line while a run of
       this session waits its turn ("waits for the tests of <task>, 40
       seconds so far") or has it; none otherwise. `--json` carries
       `heavy_runs`: `{running, waiting}` of the whole machine.
       Built (ADR-046 D15, increment 7): in a batch, a `lands after` line
       naming whom this session lands after and what that one waits for, and
       a line for each change that waits for its answer. `--json` carries
       `sharing`, null outside a batch.
       Built (ADR-046 D16, increment 6): a `landing turn` line while this
       session has the turn to land or waits for it, naming who has it; none
       otherwise. `--json` carries `landing_turn`: `{held, place, holder,
       line}` of the project.
   invariant session transition <state> [--reason <text>] [--force]
       The generic edge-walker. The machine's entry and exit gates for the edge
       are evaluated inside the domain, so this route is exactly as gated as
       `session review` / `session merge` (AUD-05 — it used to carry no gates at
       all). --force records an override naming the gates it went past.
       A state the session machine does not declare is refused with or without
       --force, naming the declared states or the legal ones, and nothing is
       written. A record that already holds an undeclared state is taken to a
       declared one with --force --reason (DEC_ADR_001_B138).
       A refused transition, review, merge, push or teardown prints the block
       `pipeline advance` does: what stops it and each way past it, a line that
       pushes the step through among them where the command takes one
       (DEC_ADR_044_I2). With --json it is `choices` on each such gate.
       `isolated -> working` normally needs no command: the first edit tool call
       completing inside the session's own worktree walks it from the
       PostToolUse hook (BUG_062). Naming it here is for a session that edits
       only through the shell, which that hook deliberately does not count.
       Built (ADR-021 increment 1): the project's steps due on the edge run
       first and are recorded (`session.before_merge` into `merged`,
       `session.before_teardown` into `torn_down`); --force runs none.
       Built (ADR-014 D6, increment 5b): `abandoned` is refused (exit 2) for a
       store session whose docs landed and whose code did not, docs landed or
       half-landed, naming the store commits that would stay landed;
       `--force --reason` abandons it, records them in an override (rule
       `session.landing`) and prints them under "its docs stay landed".
       Nothing is rolled back (ruling 8). `session reap` and `session repair`
       leave such a session alone.
   invariant session files add <path>...    Declare this session's file set.

Review, merge and push
----------------------

::

   invariant session turn [--wait <minutes>] | --give-back | --show
                                         [--id <id>] [--json]
       Built (ADR-046 D16, increment 6). Take the project's turn to land, or
       join the line. One session lands at a time, first come, first served,
       from taking in the base branch to the merge and the steps after it.
       Exit 0: it is this session's turn. Exit 1: "not your turn yet", with
       who is landing and how many are before you; the place in the line is
       kept, so run it again. --wait looks every 2 seconds for that many
       minutes first; without it the command answers at once. Taking a turn
       one has already changes nothing. --give-back returns the turn, or
       leaves the line. --show says who has it and who waits, and takes
       nothing. --json: {held, place, holder, line}, each entry {session,
       name, for_seconds}; place counts from 1 in the line, null for none.
       A turn is given up by itself when the session has landed or ended,
       reports that it is stuck, blocked or needs the user, or has lost its
       window, and after 30 minutes with no sign of life.
       In a batch, a session that lands after another (ADR-046 D15) joins no
       line until that one has landed or ended: exit 1, naming it. --json
       carries `after`, the tasks it lands after.
   invariant session review              Evaluate the review gates and advance to
                                         `reviewed`. The gate list is the
                                         machine's, evaluated by the same domain
                                         code as every other transition.
   invariant session merge               Validate the merge is being run from the
                                         right checkout, then perform it. The
                                         `merged` entry gates are evaluated
                                         BEFORE git runs — a refusal after the
                                         irreversible step would be a report,
                                         not a gate.
       Built (ADR-046 D16, D17, increment 6): the merge needs the turn to
       land. Without one it takes a free turn, and gives it back if it is
       refused; if another session has it the merge is refused, exit 1,
       naming that session, whatever --force says. A merge that lands frees
       the turn once the steps after it have run. `session.tested_as_landed`
       is asked at the merge, and on a project with a ruleset
       `guidelines.blocking_verdicts` at the review and the merge. When the
       base branch moved, the refusal names `session sync`, and a turn taken
       with `session turn` is kept. With --json a refused review or merge
       prints {advanced: false, gates} as `session transition` does.
       Built (ADR-021 increment 1): the project's `session.before_merge`
       steps run first, in the session worktree, and are recorded, so the
       `merged` gates read them; a failing `block` step refuses with
       nothing merged. --force runs none and passes their gates, recorded.
       Built (ADR-021 increment 2): once the session is `merged`, the
       project's `session.after_merge` steps run in the main checkout, at
       the merged commit, and each prints a line ("after merge, step
       <name>: <outcome> at <sha> (exit <n>): <last line>"). The merge
       stands whatever they do, and exits 0. A failing `block` one adds
       "the merge stands; teardown and handoff wait until 'invariant step
       run <name>' passes or exits owed"; a `warn` one holds nothing.
       --force runs none, and is then held (fail closed, ADR-001 D25): it
       prints "forced: step <name> did not run after the merge; …" for each
       `block` step. --json carries `after_merge`, the runs.
       Built (ADR-032 increment 6, DEC_ADR_032_I6): last, after those steps,
       the plan page is rendered again from the main checkout's queue as it
       stands once the branch is merged, as `queue render` renders it, and
       one line says so ("plan page <path>: <status>"), or why it was not
       ("plan page not rendered: <reason>"). It never fails the landing, and
       a project with no docs project prints nothing. `session resume`
       finishing a landing does the same. The landing of a whole `store
       migrate` move (--to repo or --to store; BUG_173, DEC_ADR_032_B173)
       renders none: the move carries the page with its history as it
       stands, so the completed move leaves the working tree clean, and the
       line is "plan page not rendered: store migrate --to <home> carries it
       as it stands; the next queue edit renders it again". A queue move's
       landing renders as below.
       Built (ADR-014 D6, increment 5b), in a store project: units the session
       still holds are released first, as `docs unlock` releases them, and a
       stop there merges nothing (exit 2). The merge then records
       `landing.repo`, the base's sha. A repo merge that fails is recorded
       (`landing.failed`: git's reason, the branch's head and the base) and
       the refusal says the session is half-landed when its docs landed;
       running `session merge` again, or `session resume`, finishes it. A
       finish first checks the store still contains `landing.store`; a
       mismatch stops with the recorded sha and the store's HEAD, and
       --force finishes anyway, recording the override (rule
       `session.landing`). A branch the base already contains is recorded
       as "already merged" without merging again. An in-repo merge is
       unchanged and records nothing.
       Built (ADR-014 D12, increment 7b): while `store migrate --to repo` is
       under way the main checkout finds neither home; `session merge`, run
       there, reads the project from the session's worktree the marker
       names (`<state root>/migrate.json`), and merges from the main
       checkout as ever. A main checkout that resolves, and every other
       move, is unchanged.
       Built (ADR-035 D10, increment 4, DEC_ADR_035_I4): the carry of a
       queue move's session (`store migrate --to store --records queue`:
       the session's `migrate` names `records`, and the marker names the
       session with them; a records move the marker does not name is refused
       before git runs, whatever --force says). After the gates, and before
       git runs, the merge takes the state root's `locks/queue.lock` and,
       holding it: (1) carries the history of the queue file, and of the
       plan page where it lies beside the queue, from the base into the
       store (core/storemigrate.transfer, the same relative paths, the
       original commits); the main checkout must be
       on the base, and the store's copies of the two files must carry no
       uncommitted change; (2) writes the main checkout's working bytes of
       both over the store's copies where they differ and commits them there
       ("Queue: carried over at the move", the store's hooks run); (3)
       checks the store's queue against the main checkout's working queue:
       queue_digest, every entry's id and state in order, `next`,
       `mirrored` and every unknown key; (4) discards the main checkout's
       working changes to the two files, in one git command; (5)
       fast-forwards, as every merge does; (6) releases the lock. A writer
       that waited asks where the queue lives once it holds the lock, so it
       writes, and commits, in the store; the landing's plan page render is
       written and committed there too. A failure at steps 1 to 4 resets the
       store's branch and its copies of the two files to the commit before
       step 1 (a step 4 that stopped part way writes back the working bytes
       it held), refuses the merge (exit 2) naming the step and the store's
       commit ("refused at step <n> of the queue's carry (<what>)"), and
       records no failed merge. A fast-forward that fails is recorded as any
       merge's, and the working bytes step 4 discarded are written back into
       the main checkout, which the chain still reads. The marker records how far a carry went
       (`carried`: the base's and the store's commits), so after a failure at
       step 5 the next `session merge`, or `session resume` finishing it,
       carries only the base's commits since, over an equal copy. A branch
       the base already contains carries nothing. Once merged, the move is
       complete ("store migrate --to store --records queue is complete: the
       queue resolves from data store <name>") and the marker goes.
       Built (ADR-014 D7 and D8, increment 6): with `sync.push_after_landing:
       true`, once the session is `merged` the store is pushed as `store
       push` pushes it, after the same privacy screen, and its outcome is
       printed. It is not part of the landing: a push refused or failed
       leaves the session `merged`, exits 0, and adds "the session is
       merged; push after landing did not publish the store. 'invariant
       store push' retries it."
   invariant session push                Publish the base branch. `pushed`'s
                                         entry gates — session.push_enabled
                                         (off by default) and the one-push
                                         barrier — are read from the machine and
                                         evaluated before the push runs.

.. comp:: The session commands
   :id: COMP_CMD_SESSION
   :part_of: COMP_CLI_MAIN

   The command group for the session's lifecycle, its plan, its decisions,
   handoff, landing and teardown; each command's contract is in this section.

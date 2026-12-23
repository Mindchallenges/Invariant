invariant store
===============

::

   invariant store init [PATH]
       Create a store for the repository you stand in, and link it (ADR-014
       D2). PATH defaults to ~/.invariant/stores/<name>, named by the user
       level's store_naming (ruling 14): `repo`, the origin's last segment or
       the directory name; `url`, the origin with slashes as underscores. Under
       `repo`, a name another store or directory already holds falls back to
       the `url` form (the local ID, `:` as `_`, with no remote), and the output
       names both. The store is a new git repository holding invariant.yaml,
       which names the project and lists the repository under store.repos. It
       is left uncommitted, to be reviewed and committed in the store. Refused:
       outside a git repository, in an in-repo project (moving records is
       `store migrate --to store`, increment 7a), at a store already listing this
       repository (link it instead), and at a PATH that is not empty. Built
       (ADR-014 D8, increment 6): the new store gets its privacy hooks (`store
       hook`, below) through its local core.hooksPath.

   invariant store link [PATH] [--update]
       Link the repository to the store at PATH from the user level: the
       repos: entry in ~/.invariant/config.yaml and the repository's
       invariant.id in its local git config (written even when it has a
       remote, D4). The linked-identity index, ~/.invariant/linked-repos.txt,
       written for D11's user-level hook shim, is gone with that shim (ADR-020
       D9, increment 3); a copy an earlier build wrote is unread. Nothing is
       written to the repository's tracked files, and the other keys of the
       user config are kept. Refused,
       writing nothing to the user level, when the store does not list the
       repository under store.repos (the refusal names the line to add) or the
       repository is already linked to another store. Linking again is a no-op,
       except that it installs or repairs the store's privacy hooks, as every
       link does (ADR-014 D8, increment 6).
       --update re-keys a link made by local ID onto the origin added since,
       once the store lists the origin; `doctor`'s `repo identity` row offers it.
       Built (ADR-035 D5, D12, increment 1): accepted in an in-repo project
       whose .claude/invariant.yaml places a record in a data store
       (`records.queue: store`), which is how a clone links its data store;
       the store must list the repository with an empty block. In any other
       in-repo project it is refused, naming `store migrate --to store`, as
       `store init` is in every in-repo project.

   invariant store status [--quiet]
       Exit 0 when the repository you stand in is linked to a store, naming the
       identity and its source, the store, the level that named it and the
       records it holds; exit 1 otherwise, saying why (an in-repo project, no
       project, a refused link). --quiet prints nothing and only answers: the
       guard a user-level agent was to run first (D11; with ADR-020 D9 no
       agent is installed at user level, and it stays a status query).

   invariant store pull [--replay] [--id <session>]
       Built (ADR-014 D7, increment 5a). Bring the project's store in step
       with its remote now, whatever `sync.pull_at_start` says (core/storesync):
       fetch, with no prompt and `sync.timeout_seconds`, then behind
       fast-forwards, ahead carries on, in step says so. Exit 1, with the
       reason, when it could not: offline; diverged, naming --replay; a
       fast-forward whose incoming commits touch a path with uncommitted
       changes in the store's main checkout, naming each; anything git would
       not let through. --replay, past a divergence, replays the unpublished
       commits on top of the remote. It stops, moving nothing, when a file
       changed on both sides since the merge base (ruling 9), printing each
       such file with both diffs (`overlaps` under --json), when a unit of the
       store's docs lock is held, naming each with its session (the replay
       would rewrite commits a span reads), and when the main checkout has
       uncommitted changes; a replay git stops is aborted. The session the
       call resolves to records the outcome (`store_pull`). Refused, exit 2,
       in an in-repo project. --json carries the pull: `state`, `store`,
       `remote`, `upstream`, `before`, `after`, `ahead`, `behind`, `detail`,
       `paths`, `overlaps` and `stops`.

   invariant store clone <remote> [--path <dir>] [--yes] [--timeout <s>]
       Built (ADR-014 D7, ruling 18, increment 5a). The first clone of a store
       on this machine, which is never implicit. The store is cloned into a
       staging directory beside its target (`.clone-<hex>`), with no prompt
       and the time limit (600 seconds by default), and shown: every
       `commands.*` key it declares, per ecosystem, with its provenance label
       (`store:<name>` for its own level, `store:<name>#<identity>` for a
       repository's block), the lanes `methodology.extra_machines` names, and
       the repositories it serves. Only once confirmed is it moved into place
       and every repository registered in the user config's `repos:`, as
       `store link` would. It is confirmed by --yes, or by `y` at a terminal;
       without a terminal and without --yes it is declined. Declined, the
       staging copy is removed and nothing is registered (exit 1). The target
       is --path, else ~/.invariant/stores/<name>, named as the user level's
       store_naming says: `repo`, the remote's last segment; `url`, the
       normalised remote with slashes as underscores (a local remote has
       none, and takes the `repo` form); a taken `repo` name falls back to the
       `url` form. Refused, exit 2, with the staging copy removed and nothing
       registered: a remote git cannot clone, a clone holding no
       invariant.yaml, an invalid store config, a repository already linked
       to another store, a taken name with no fallback (naming --path), and
       a --path that is not empty. Later pulls are automatic (`sync`), and a
       repository's pointer naming the remote is found through the
       registration. --json carries `remote`, `store`, `commands`, `lanes`,
       `repos`, `registered` and `cloned`.

   invariant store push
       Built (ADR-014 D8, increment 6). Publish the store's branch to its
       remote, but only once its privacy screen (core/storescan) passed
       every commit the push would publish: each commit's content inside
       the store's scope and its message, read with the store's own
       `privacy` block (`allow`, `patterns`, `extra`, `scope`, which in a
       store defaults to `all`) as that commit holds it. What the remote's
       tracking refs already reach is left out, so the first push after
       linking a remote reads the whole unpublished history; while
       `privacy.store.scan: false` is present it reads the whole history. A
       finding refuses the push, nothing pushed (exit 1), naming each
       commit, path and pattern, the text redacted; so does a commit the
       screen cannot read, and a store config that does not load at a
       commit. The push runs with no prompt and `sync.timeout_seconds`, and
       the store's `pre-push` hook screens it again. Run from a repository
       linked to a store, or from inside the store, where the store's own
       level gives `sync`. A message's trailer block may carry the host's
       attribution trailer, for the host the store's own level names in
       `host.kind` (ADR-024 D5). Exit 0 when pushed or in step; 1 with no remote,
       refused, or a push git did not make; refused, exit 2, in an in-repo
       project. It installs or repairs the store's hooks first. --json
       carries `state` (pushed, current, no_remote, refused, blocked,
       failed), `store`, `remote`, `branch`, `commits`, `whole`, `detail` and
       `screen` (`scanned`, `findings`, `problem`).

   invariant store hook pre-commit|commit-msg|pre-push [<args>...]
       Built (ADR-014 D8, increment 6). The store's privacy screen as its git
       hooks run it; the hooks invariant installs call this, and nothing else
       needs to. Quiet when clean; a finding, or anything in scope it cannot
       read, exits 1 naming each finding redacted on stderr, which refuses
       the commit or push. `pre-commit` reads the staged content in the
       store's scope, `commit-msg` the message file git names, read as bytes
       (comment lines left out), each with the store's block as staged;
       `commit-msg` and `pre-push` let the host's attribution trailer through
       in a message's trailer block, for the host the store's own level names
       in `host.kind` over the user level and the defaults (ADR-024 D5);
       `pre-push` reads
       git's ref lines on stdin and screens every commit each would
       publish, as `store push` does. While `privacy.store.scan: false` is
       honoured (no remote) the commit hooks pass unread; `pre-push` always
       screens. The hooks live in the store's git common directory
       (`.git/invariant/hooks`), are reached through the store's LOCAL
       core.hooksPath, so a global hooks path cannot skip them and a linked
       worktree of the store fires them too, run the build that installed
       them (else an `invariant` on PATH, else they refuse: the screen fails
       closed), and then run the store's own hook of the same name in
       .git/hooks, if any. `store init`, `store link` (also when already
       linked), `store clone`, `store push` and `session start` in a store
       project install or repair them; a local core.hooksPath already naming
       somewhere else is never overwritten, and is named. `git commit
       --no-verify` skips the commit hooks; every push is still screened.

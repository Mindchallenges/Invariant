invariant doctor
================

::

   invariant doctor
       Check the installation: manifest valid, shims present and executable, host
       settings wired, state root writable, adapter commands resolvable, memory
       index current. One line per check, exit 1 if any fails. A row that
       warns passes: it prints `warn` and never sets the exit code.

       `user defaults` (ADR-014 D3, ruling 19) names every value resolved
       from the user level, `~/.invariant/config.yaml`, with its key and the
       file, or says none does. It informs and never fails. A user level that
       does not load fails `manifest valid`, naming the file.

       Built (ADR-021 D6, D8, increment 3). The `rulings` row, shown only
       when the configuration loosens a built-in or records a ruling, warns
       while a loosening carries no ruling, naming each key and `invariant
       rules carry-over`: the one release a lowering loads unruled (D8) is
       said here, not at every load. Otherwise it lists each ruling with its
       `by` and `date`. It never fails; a configuration the refusal stops
       fails `manifest valid` instead.

       Built (ADR-032 D8, increment 2). The `guidelines defaults` row, shown
       only when the configured ruleset holds a copied default (one with an
       origin) and the shipped default set's origin.version is newer than the
       newest origin.version there (the layer and plugins blocks' origins
       included), warns "N default
       rule(s) updatable", naming each and `invariant guidelines adopt
       --update <id>`. It never fails.

       `repo identity` (ADR-014 D4), in a store project only, names the
       identity, the store and the level that named it. It warns when the
       repository was linked by its local ID and has since gained an origin,
       offering `invariant store link --update`.

       Built (ADR-035 D5, D11, D12, increment 1). `data store`, in an
       in-repo project whose manifest places a record in a data store only,
       names the store found and its path, the identity it lists, whether its
       privacy hooks are installed, whether the queue's path in it is clean,
       and, with no remote, that the queue lives on this machine only. It
       warns, passing, when the store is not on this machine (no link, or
       the linked folder absent), naming `invariant store link <path>`, on a
       hook missing (naming `invariant store link`, which installs them), and
       on an uncommitted queue path. It never fails: a store that does not
       list the identity, or whose block is not empty, fails `manifest valid`.

       Built (ADR-014 D11 as amended by ADR-020 D9, increment 3). The `host
       wiring` row names where hooks and agents are wired (`repo`, `local`)
       or that they are not installed, which passes, naming `invariant hooks
       install` and `invariant agents install`: not installing is the
       user's choice. It fails on a receipt entry missing from its file (a
       settings entry, a granted directory, an exclude line or a file) and on
       a `local` path missing from .git/info/exclude, which `git status`
       would then show. With nothing installed the shim rows pass saying
       so, and `agents loadable by host` lists no absent library agent; once
       any is installed, an absent one fails as a half install. The hook
       rows read the settings file `records.hooks` names.
       Built (ADR-014 D8, increment 6), in a store project: `store privacy`
       names the store's privacy screen. It passes naming the hooks reached
       through the store's local core.hooksPath. It warns, passing, on
       `privacy.store.scan: false` while the store has no remote, an active
       exception: its commits are not screened when made. It fails on that
       key once the store has a remote (the key is ignored, and every push
       scans the whole history, until it is removed), and on a hook missing,
       not invariant's, or not reached (core.hooksPath unset or naming
       somewhere else), naming `session start` and `store link`, which
       install them.
       Built (ADR-020 D5, as D11 amends it; the in-repo cases with D11, the
       rest with the switch, DEC_ADR_020_I3): `config home` informs and never
       fails. In-repo, it reads `committed` (shared through the repository)
       or `local` (kept out of git through .git/info/exclude; `session
       isolate` copies it into each worktree), which pass, and warns on a
       manifest git neither tracks nor ignores, naming `git add` and the
       exclude line. A store project's row names the store and its path,
       that nothing of invariant's is committed in the repository, that a
       fresh clone or CI is unconfigured until it links the store (`store
       clone`), `store migrate --to repo` as the way to share, and "this
       machine only" when the store has no remote. It warns on two homes:
       an in-repo manifest beside a store the repository's pointer or the
       user level's `repos:` link names for it (`core/stores.find_store`),
       or a link that does not resolve, naming both and the one
       `Manifest.locate` uses (the in-repo manifest), and a half-landed
       `store migrate` session as the cause where its marker says so,
       otherwise how to retire the one not in use.
       `docs folder` is present only where a conf.py in the repository at or
       above the docs project's folder would read it (`core/storemigrate.
       confs_above`; for a store project, the folder's relative name, which
       a move keeps): it passes when every such conf.py excludes the folder,
       and otherwise warns, naming the exact exclude_patterns line to add
       (invariant never edits it) and, for a store project, that the docs
       stay in the store until then.
       Built (ADR-015 D2, ruling 5, increment 2). The command rows follow
       the lanes the project's sessions can run, in every project:
       `methodology.pipeline` and every other lane `pipeline start
       --methodology` may start, shipped or in `methodology.extra_machines`
       (`core/machines.command_needs`), each assembled as a pipeline runs it,
       so an injected gate counts. A command is required where such a lane
       carries a gate that reads its run: `commands.test` for a `test.*`
       gate, `commands.coverage` for `coverage.meets_floor`, and then only
       while some declared adapter's coverage applies (ADR-015 D1). A gate
       at level `off` requires nothing, nor does `coverage.meets_floor` with
       `coverage_min` 0, which answers N/A before it reads a run. Each row
       names the lanes and gates, the configured lane first and marked
       `(methodology.pipeline)`, so a FAIL says which gate would have nothing
       to run: `commands.test  unset; required by docs-project
       (methodology.pipeline): test.all_pass; ...`. The test and coverage
       rows read the flat keys, the primary ecosystem's, which a whole run
       uses (ADR-013). Lanes that do not load fail one `commands` row naming
       why.
       Built (ADR-041 D1, increment 1, DEC_ADR_041_I1): the
       `commands.build` row is never required and always passes. It names
       what arms build.passes and the lanes whose landing reads it, from the
       same assembly (`command_needs` reads build.passes as a gate on
       `commands.build`): `uv build (repo:.claude/invariant.yaml); arms
       build.passes for python; read at the landing of tdd
       (methodology.pipeline), bugfix, chore, spec-first`, each further
       ecosystem armed by `commands.<eco>.build` named the same way; with
       nothing armed, `unset; arms nothing: ...` or `npm run build
       (adapter:node); arms nothing: ...`, saying that only a value set at
       the repository, store or user level arms the gate and an adapter
       default never does; with build.passes off, "read by no lane".
       Built (ADR-041 D5, increment 2, DEC_ADR_041_I2): a `commands.lint`
       row beside it, answered by the same row function
       (`armed_command_row`, by command name and gate; `command_needs`
       reads lint.clean as a gate on `commands.lint`): never required,
       always passing, naming what arms lint.clean and the lanes whose
       landing reads it: `uv run ruff check . (repo:.claude/invariant.yaml);
       arms lint.clean for python; read at the landing of tdd
       (methodology.pipeline), bugfix, chore, spec-first`; with nothing
       armed, `unset; arms nothing: ...`; with lint.clean off, "read by no
       lane".
       ADR-015 D5 adds the measured median, the budget and which side of it
       the project is on. It also adds a `commands` command group (`commands
       derive`, with `--accept`, `--update` and `--measure`, D3 to D5) and
       the rule `commands.derivation_current`; this file gains their
       sections when they are built, increment 3 `commands derive` and the
       rule, and increment 4 `--measure` and the D5 row.

       `coverage` (ADR-015 D1, built in ADR-018 increment 2), once per declared
       ecosystem whose adapter declares coverage not applicable, reads `not
       applicable (sphinx): a documentation build executes no measurable lines`
       and passes, so an unset coverage command reads as the stated choice it
       is.

       `docs assessment` (ADR-016 D3, increment 1) asks the rule
       `docs.assessment` directly, as the guidelines rows do, and lists the
       gaps by check: required sections found in no doc, source areas no doc
       names, and relative links whose target file is missing (see `invariant
       docs assess` below). Its level is the rule's under `enforcement.rules`:
       `warn` in every profile, so gaps print `warn` and never make `doctor`
       exit 1; `block` (or `ask`) makes the row fail; `off` removes it. With
       every check off it says so and passes. The architecture-docs row above
       it is unchanged.

       `plan page` (ADR-032 increment 6, DEC_ADR_032_I6) asks the rule
       `docs.plan_current` the same way: `warn` in every profile, so a stale,
       missing or hand-edited plan page prints `warn` with `invariant queue
       render` as the fix; `block` (or `ask`) fails the row; `off` removes
       it. Where the project has no plan page to judge (no Sphinx docs
       project, the docs and the queue in two homes, or neither a queue nor a
       page) there is no row.

       `docs adoption` (ADR-016 D8, ruling 3, increment 4) is present only
       under `docs.adopt.mode: copy`. It reads the receipt the copy wrote and
       names every original file changed, added or removed since, or says the
       original is unchanged. It warns and never fails, and it also warns
       on a missing or unreadable receipt and on an original not reachable on
       this machine. Nothing re-syncs: its fix is re-running `docs adopt`
       (below). A project that adopted nothing has no such row.

       Built (ADR-017 ruling 13, increment 2). The `command shape` row warns,
       and never fails, naming each configured command of every declared
       ecosystem that is not one non-empty line, lacks a placeholder the engine
       substitutes for it (`{selector}` for `test_one` and `coverage_one`), or
       names one nothing substitutes, with its key and what is wrong. It reads
       the questionnaire's own check (`core/questionnaire.command_problems`),
       so a typed and a hand-written command are judged alike; a misshapen
       command still loads.

       Built (ADR-018 D4, D10, increment 3). The `docs mandate` row passes for
       an enforced project and fails for one still `migrating`, naming the
       migration (D14) and its last step, `docs.needs.state: enforced`, so the
       debt is never silent; increment 7 proves it passing for invariant itself.
       The `docs venv` row: the docs environment is present, matches
       `requirements.txt` (the hash recorded in it) and its `sphinx-build
       --version` runs; each failure names `invariant docs venv`. While a
       project migrates on a docs format other than `sphinx` it passes, saying
       the environment is not required until the migration. The `plantuml` row,
       present only when `docs.diagrams` lists `plantuml`, checks that the
       program of the command `conf.py` assigns to `plantuml` (read without
       running it; the extension's default `plantuml` otherwise) is found on
       `PATH`, because PlantUML needs Java outside the environment. Nothing is
       run but `sphinx-build --version`.

       A failing row names its remedy. The architecture-docs row used to say
       only "docs-first is core policy", which told a fresh adopter the rule
       they were about to be blocked by and nothing about satisfying it; it now
       says to create `overview.md` there (`init` scaffolds one when the
       directory is absent) or to set `docs.read_architecture` to `warn`.

       It also reports what was left PARKED here — sessions whose host binding is
       spent, and live sessions with an open plan — which `end_host_session` has
       promised in its docstring since it was written. Those two rows are
       INFORMATIONAL and never fail: any false row makes this command exit 1, and
       a parked session is the designed resting state of a plan that spans several
       host sessions. A `doctor` that goes permanently red on every project which
       adopts a checklist is the gate that gets ignored, and then switched off.

       The `coverage advisory paths` and `sweep cadence` rows are informational
       in the same way: the first names a configured `coverage_advisory_paths`
       as an active exception, the second the sweep cadence, its scheduled gates,
       any `held_paths` and the last sweep's age, prefixed STALE when
       `sweep.fresh` would warn (ADR-010 D6). A late sweep is that rule's
       warning, never a failed diagnosis.

       The `guidelines ruleset` row is `guidelines.ruleset_valid`'s verdict on
       the tree in hand: "no guidelines ruleset configured" passes, a ruleset
       that validates passes naming its guideline count and digest, and one that
       is configured but missing, outside the project or invalid FAILS, naming
       every problem (ADR-012 D3). It asks the rule directly, so a level or a
       stand-down holding the gate does not change what the diagnosis reports.
       With no ruleset, in a project whose declared ecosystems bring an
       ecosystem set (dart or flutter, ADR-041 D7, DEC_ADR_041_I6), the row
       WARNS that the set's rules are not judged, naming each and the fix,
       `invariant guidelines adopt`.

       The `guidelines generated` row is `guidelines.generated_current`'s
       verdict, asked the same way: "no guidelines ruleset configured" passes,
       every generated output current passes naming the count and the ruleset
       digest, and drift WARNS, naming each output (a checklist missing, stale
       or edited by hand; a block stale or edited by hand) and the command that
       fixes it. It never fails, so drift alone never makes `doctor` exit 1: the
       row warns as the gate does at the landing (ADR-012, A2 increment 5, by
       user ruling). A plan refusal warns here as well, naming the refusal and
       its fix; a ruleset that does not load is the `guidelines ruleset` row's
       failure, not this one's. A warned row prints `warn` in the status column
       and carries `"warn": true` beside `"ok": true` in `--json`; every other
       row carries `"warn": false`.

       The `guidelines always layer` row appears only when the ruleset has
       `always` rules and no instruction file carries the guidelines/index
       block (ADR-012, the A5 ruling D12, A5 increment 4). It WARNS, naming how
       many always rules there are, the instruction files it looked in and the
       fix, `invariant guidelines render --insert guidelines/index`; with no
       instruction file configured (guidelines.instruction_files null and a
       host kind with no default) the fix names that key first. With the key
       an explicit empty list there is no row: the project chose no block. It never
       fails: the turn index still lists the always rules on every turn. With
       no ruleset, no always rules, a block present in any instruction file
       (whatever its state) or a render plan that is refused, there is no row.

       The `guidelines baseline` row reads the ratchet baseline the way the
       gates do (ADR-012 D6, A3 increment 5): "no guidelines ruleset
       configured" and "no baseline configured" pass, and a baseline that reads
       in full passes naming its entries, the findings they hold, the files and
       guidelines they cover, and its path. A baseline that is missing,
       unreadable, malformed, exempt or outside the project WARNS, naming every
       problem and the fix, and never fails: the gates that read it fail at the
       landing, and a ruleset that does not load is the `guidelines ruleset`
       row's failure. A warned row carries `"warn": true` in `--json`.

       The `library agents current` row is `agents.rendered_current`'s verdict
       over the host's own install plan (ADR-012, A6 increment 4): its message,
       its detail and each fix as `try: <fix>`, so the row and the rule give
       one answer. It passes naming how many library agents are current, and
       WARNS on any agent that is absent, older or edited locally (the user's
       A6.4 ruling), naming each one as the rule does; drift alone leaves
       `doctor`'s exit code clean, and the row carries `"warn": true`. A plan
       the install refuses, an unparseable shipped agent source, a broken
       overlay or an unshipped library name among them, is a defect and FAILS
       the row naming the refusal rather than stopping the diagnosis. With an empty agents.library there is no row.
       Commands and skills keep their own currency rows, which no rule reads.

       Built (ADR-042 D6, ruling 2, increment 7; DEC_ADR_042_I7). Where the
       project's `host.launch` names a launch host that needs a program, a row
       named for it: `tmux` where it is `tmux`, the default. Found, it passes
       naming the version and the path (`tmux 3.4 (/opt/homebrew/bin/tmux);
       host.launch is tmux`; a version `tmux -V` does not give is said as
       unread). Missing, it warns and never fails: `MISSING: not on PATH, and
       host.launch is tmux, so a window invariant opens is refused; install
       it: brew install tmux`. A missing tmux stops only the windows invariant
       opens, which the launch refuses with the same fix, and every project
       takes the default, so a failing row would make `doctor` red on every
       new machine. Where `host.launch` is `terminal` there is no row:
       Terminal is part of macOS and needs no install. A `host.launch` this
       build does not know fails a `host.launch` row naming the launch hosts
       it knows, as every launch would refuse it.

       The `effort levels` row (ADR-039 D1, D4) names the level windows run at
       (host.window_effort) and each tier's (host.tier_effort), each the host
       adapter's where no level sets it. It FAILS naming each key whose level
       the host does not know, with the host's levels, because a launch and an
       agent render refuse that level.

       A copy whose tier hint moved is current on that row. The `agent tier hints`
       row names it, `<name> (tier hint moved)`, with `invariant agents install`
       as the way to apply it (the A7 ruling 6). It reads no gate and no gate reads
       it. It carries `"warn": true`, never fails, and is absent while no hint has
       moved or the plan is refused.

       The `claude window environment` row is machine-wide and warns, never
       fails (IDEA_035). It lists every running `claude` from one `ps -axo
       pid=,tty=,comm=` and reads each one's OWN environment as it was started,
       with `ps -E -ww` on that pid, never `doctor`'s: Claude Code sets markers
       on its tool shells, so `doctor` run from a clean host's shell carries
       them and proves nothing. A host warns when its environment carries
       `CLAUDE_CODE_CHILD_SESSION` or `COLORTERM=truecolor` and the parent chain
       shows Terminal.app started it with no other `claude` between: a
       Terminal.app started from a Claude tool shell before BUG_068's scrub
       hands both to every window it opens, so Claude draws colour Terminal.app
       cannot show and writes no transcript and no per-process record (BUG_099).
       The row names each such host by pid and terminal and the remedy, "quit
       Terminal.app fully and relaunch it from the Dock"; with none it passes,
       saying how many windows it read, and how many could not be read. Only the
       two names are reported; no other variable and no value is shown or kept.
       iTerm and editors set `COLORTERM` themselves and are not judged, and a
       Claude started by a Claude inherits by design. The suite replaces the
       read (`_doctor_host_environments`) everywhere.

       Built (ADR-037 increment 3, DEC_ADR_037_D14). Two machine-wide rows,
       shown in every project and outside one, that never fail. `signers`
       names each signer with how many keys it holds and the host they are
       bound to, and how many keys are revoked, naming `invariant guidelines
       signer list`; with none it says a ruling with no terminal is refused
       until a passkey is registered on the oracle page and added at a
       terminal. `signing requests` names each open signing request (id,
       command, project, signed or not) and each pending registration (id,
       name, and whether the oracle page can approve it), or "none open".
       Each warns only when its state cannot be read; `signing requests`
       also warns while a request is unsigned or a registration waits,
       since each is the user's step on the oracle page or at a terminal.
       A request declined on the oracle page is not open, so the row no
       longer names it (ADR-037 increment 8, DEC_ADR_037_D29).

       When the oracle's LaunchAgent is installed, one more row, `oracle agent
       interpreter`, fails if the interpreter its plist names no longer exists:
       an editable install can move, and the agent would then fail at every
       login without a word. The remedy is `invariant oracle install`. The row
       reads the plist only and asks launchd nothing; with no plist there is no
       row. `oracle agent programs` (and `oracle web programs` for the page's
       plist) reads the plist's PATH and warns, never fails, naming each program
       the agent needs that it cannot find, claude among them (BUG_155,
       ADR-028). The interpreter row also fails when that interpreter's
       environment lacks a distribution the installed invariant declares, or
       holds one outside its specifier (DEC_ADR_007_D20): the source
       `pyproject.toml` is read when the install is editable, since an
       editable install's metadata goes stale with the source; otherwise its
       `Requires-Dist`. Markers are evaluated in that interpreter, an optional
       group is judged only where its distribution is present, and what the
       reader cannot judge fails nothing. The row names each missing
       distribution, the repair (the `uv tool install` line the venv's
       `uv-receipt.toml` reproduces, else `<python> -m pip install`) and then
       `invariant oracle install`, which restarts the agent. A probe that
       cannot run passes, saying the dependencies were not checked. The
       `python dependencies` row is the same check on the interpreter running
       `doctor`, in every project, and fails the same way; nothing is ever
       reinstalled. Beside it, while a fresh snapshot shows a watcher running, `oracle
       watcher build` fails when that watcher runs an older invariant than the
       installed one: its stamp differs, it wrote none, or it reports a skew
       itself (BUG_089). It restarts itself once it notices; `invariant oracle
       install` restarts it now.

       When the web page's LaunchAgent is installed, two more: `oracle web
       interpreter`, the same check on its plist (remedy `invariant oracle
       install --web`), and `oracle web page`, which passes while the process
       that last reported in <oracle home>/oracle/web.json is alive and no bind
       error stands. Its detail is where the page serves (or that it waits for
       Tailscale, which passes), the paired device count and the last action
       from the audit log. Both read files and ask launchd nothing (ADR-008
       D17). While that process runs, `oracle web build` fails when it runs an
       older invariant than the installed one, as the watcher's row does. When that report names a certificate, a third row, `oracle web
       certificate`, fails while the page is served over plain HTTP (its detail
       says why: HTTPS Certificates off in the Tailscale admin console, or
       Tailscale not answering) or once fewer than 14 days remain before the
       certificate expires (ADR-008 D21, D23).

       `oracle alerts`, where a device is paired, says which of them get alerts,
       and of each other one whether it lost them, turned them off, has none since
       its browser was paired anew, or never had them. It never fails, and warns where none gets them, unless each was
       turned off on purpose (BUG_237).

       Two rows say what the app can do beyond being read, and never fail
       (ADR-045): `oracle library search`, whether this Python's SQLite can
       search texts, and `oracle speech`, whether what writes a spoken answer
       down is installed, and where. The first is the library's own: without that
       feature there is no such row. A feature that is there and cannot be looked at
       has a failing row under its id, with why.

       The "hook shims actually run" row executes every installed shim, so it
       proves the shim resolves the CLI, the engine imports, the rules evaluate
       and a parseable verdict comes back without the degraded marker. Running a
       hook is delivering an event, and every hook is a writer — so each probe
       payload carries `invariantProbe: true`, and `invariant hook` answers a
       probe from a state store that reads the real state and discards every
       write. The payloads used to be harmless by choice instead (no session id,
       no file path), and the hook found the caller anyway through the
       `INVARIANT_HOST_SESSION_ID` it inherits: the session-end probe ended the
       caller's real host binding, and the parked row below then reported the
       caller's own live session as parked (BUG_059). The guarantee sits at the
       store because identity has more routes than the environment — cwd and
       worktree resolve a session too — and a store that writes nothing covers
       every write path, present and future, at once. A shim that execs an OLDER
       build of the library does not know the marker and is not covered.

       A manifest that will not LOAD is one of those checks and not a reason to
       stop: this is the command someone runs because the manifest is wrong, and
       it used to resolve the manifest before it could report anything, so a
       refusal at load took out the one command that would explain it (BUG_050).

``docs theme`` says how the look stands in the docs project: absent, older, current, or changed by the
project, and which lines ``conf.py`` lacks. It is a warning at most, since the look stops nothing
(:need:`DEC_ADR_047_D5`). The ``docs assessment`` row names long pages and pages on no level as well, three of
each and the count of the rest (:need:`DEC_ADR_047_D3`).

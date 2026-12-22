CLI surface
===========

The CLI is the whole API. Hooks are shims that call it, agents are instructed
to call it, and a human debugging a wedged state calls the same commands.
Nothing reaches the engine another way.

Conventions
-----------

- Every command accepts ``--json`` and prints a machine-readable result.

- **Every command that resolves a session takes it as ``--id <id>``** (IDEA_042).
  One flag, inherited from one shared parent parser, so the synopses below
  leave it out. "Resolves a session" is decided by the code path, not the
  name: the ``session`` and ``pipeline`` subcommands that act on one session,
  ``check``, ``context``, ``doctor``, ``override``, ``standdown``, and every
  ``guidelines`` subcommand, since each reads the session's worktree as the
  tree in hand. ``session start --id`` (the id a new session registers under)
  and ``session resume --id`` (the session to pick up) are their own flags; the
  ``hook`` command takes none, because a hook is identified by its payload.
  ``--id`` outranks ``INVARIANT_SESSION_ID``, which stays a silent working
  fallback for scripts that export it, and the variable outranks the host
  binding and the working directory as before (state_model.md,
  "Attribution"). Both given and naming different sessions is REFUSED with
  exit 2, naming both, before anything is read or recorded. No message,
  oracle step or shipped agent text offers the variable as a command line to
  copy: a Claude Code permission rule matches a command by its prefix, and
  ``Bash(invariant:*)`` covers ``invariant <command> --id <id>`` where a line
  starting with an assignment raises a prompt on every call. A test walks the
  parser and fails when a command whose code path resolves a session lacks
  the shared flag.

- Exit codes: ``0`` clean, ``1`` a gate failed or a transition is illegal, ``2``
  usage error, ``3`` state store problem. A gate failure and a crash are never
  the same code, because a shim must be able to tell them apart.

- Every command that mutates state is idempotent where that is meaningful, and
  says so in ``--help`` where it is not.

- **A blocking gate that did not apply is reported; a gate that passed is
  not.** Without ``--verbose`` the verdict stream carries failures and
  ``block``-level skips, and drops plain passes and advisory skips. A skip and a
  pass are different facts — a pass has vouched for something and a skip has
  not — and collapsing them is how a blocking gate going inert stayed
  invisible (BUG_020). A ``block``-level skip renders as ``[skip:BLOCK]`` and is
  counted separately in the transition summary, because a rule the project
  chose to enforce going inapplicable is news about that project's own
  enforcement. Advisory skips stay behind ``--verbose``, where there is nothing
  to act on.

  **A skip states the limit that applies to the call it is answering about.**
  Rendering it separately is only half the job: a skip carrying a reason that
  is untrue of this call, or no reason at all, reads as a pass to the one
  reader who could act on it. ``privacy.clean`` returned one sentence — "nothing
  in privacy scope was written here" — on every route including the
  shell-mediated write it was false about, and the three rules keyed on the
  same "is this an edit tool" predicate returned a bare N/A whose default text
  is "not applicable here" (BUG_027). Both are now route-specific.

- No command ever writes to the repository outside the state root, **the
  stores the manifest declares** (``items.path``, ``paths.memory``,
  ``paths.reports``, ``paths.sweeps``), the generated files the manifest declares
  and the host assets the host adapter installs (both classes below). One
  command commits what it wrote: ``sweep run``, its own record and the items it
  filed, and nothing else.

  This was once a flat list of three exceptions. ADR-002 D4 generalised it
  rather than adding a fourth, and the reason is worth stating: an enumeration
  grows on every feature, and the second exception is always easier to justify
  than the first. Expressed this way, a feature that needs a writable location
  adds a manifest key — which is visible in ``config show``, reviewable in the
  manifest diff, and exempt from session isolation by the same mechanism that
  already exempts the backlog — instead of quietly widening a guarantee.

  **A third class: generated files the manifest declares** (ADR-012 ruling
  13). The guidelines domain renders files from the project's ruleset, and
  those files are neither state nor a store: ``guidelines.checklist``, the
  managed blocks in ``guidelines.instruction_files``, and the ratchet baseline
  ``guidelines.baseline``. Only the commands that generate them write them:
  ``guidelines render`` the first two, and ``guidelines baseline --record`` and
  ``--prune`` the baseline. The engine never writes one at the landing; the
  gates only read them. In an instruction file the class is only the text
  between a block's markers; every other line is the project's, and render
  never rewrites it.
  Unlike a declared store, a generated file is **never exempt from session
  isolation**. A render goes through the session's branch and its review
  like any edit, and ``guidelines render`` and ``guidelines baseline`` refuse a
  target that ``session.exempt_paths`` or a declared store would exempt. A store is exempt
  because it holds data every session touches. A generated file is a
  projection of policy, and an unreviewed write to it is a policy change
  nobody reviewed. The two other ways to do this were rejected (ADR-012,
  Alternatives). Printing the text for an agent to write would make fixing
  drift a model's act. Declaring the files as stores would land them
  unreviewed.

  **A fourth class: host assets.** The host adapter installs files where
  its host reads them: for Claude Code, the hook shims under
  ``.claude/hooks/``, this library's entries in ``.claude/settings.json``
  (``records.hooks: repo``) or ``.claude/settings.local.json`` (``local``),
  and the managed agents, commands and skills under ``.claude/``. Only
  ``init`` (when the user says yes), ``hooks install``, ``agents install`` and
  ``assets install`` write them, and ``uninstall`` removes them. Under
  ``local`` each file is listed in the clone's ``.git/info/exclude`` and
  recorded in a receipt in the state root (ADR-014 D11). In the settings file
  the class is only the entries the library wired; every other key is the
  project's. A managed
  asset an operator has edited is the operator's and is never rewritten
  unasked ("A managed file the operator has edited", below). Unlike a
  generated file, a host asset is a host's own wiring rather than a
  projection of the project's policy, so it stays exempt from session
  isolation under the default ``session.exempt_paths`` (``.claude/*``), as
  ADR-012's A6 ruling 3 keeps it.
  Which host, and so which locations, is the manifest's ``host.kind``.

  One store sits outside every repository and so outside this rule: the
  oracle's user-level directory (``$INVARIANT_HOME``, else ``~/.invariant``;
  ADR-007). It holds which projects exist, plus the watcher's derived
  snapshot, alert ledger and log, and nothing of any project's. Only ``init``,
  the SessionStart hook and the ``oracle`` commands write it. Two files lie
  outside both: ``oracle install`` writes, and ``oracle uninstall`` removes, the
  LaunchAgent plists under ``~/Library/LaunchAgents``, the watcher's and,
  with ``--web``, the web page's (ADR-007 D17, ADR-008 D15).

Setup
-----

.. comp:: The setup commands
   :id: COMP_CMD_SETUP
   :part_of: COMP_CLI_MAIN

   The command group for install, init, configure, doctor, uninstall, the docs
   group and the store group; each command's contract is in this section.


::

   invariant init [--ecosystem <id>] [--host claude_code] [--profile <name>]
                  [--home store|repo] [--store <path>] [--host-install]
                  [--level <target>] [--set <id>=<value>]... [--answers <file.yaml>]
                  [--yes] [--questions]
       Make the project's configuration home and write its configuration
       there: by default a store outside the repository, created or linked,
       with nothing written to the repository's working tree; or, with
       `--home repo`, a manifest in the repository, the state root created and
       added to .gitignore (ADR-020 D1, D4; below). Install the hook shims,
       the host settings wiring and the library agents only when the user
       says so (below). Refuses to clobber an existing manifest, or an
       existing store project's block, without --force; prints what it would
       write with --dry-run.

       Built (ADR-020 D1, D4, D5 and D9's question; its increment 3, the
       switch; DEC_ADR_020_I3). The store is init's default home, in every
       mode. The first core section of the questionnaire is `home`, and its
       step, `home:location`, is asked first, before the level:
       "Where does this project's invariant configuration live?", `store`
       (the default: outside the repository, in a store on this machine;
       nothing of invariant's is committed) or `repo` (committed in the
       repository: shared with teammates, CI and pull-request review).
       `--home store|repo` and `--store <path>` answer it and the store step
       as `--profile` answers its question: checked like a typed answer, a
       refused one exits 2 before anything is written, and `--store` alone
       means the store home. The store is planned before anything is written
       (`core/stores.plan_home_store`): `--store`'s path, or the store step's
       answer, links a store there that lists this repository, and gets a new
       one in an empty or absent directory; with neither, the default parent
       under the invariant home, named by `store_naming` (ADR-014 D2, ruling
       14), where a name already holding a store for this repository is
       linked and a taken name falls back to the URL form, saying so.
       `--set home:location=repo` waits for ADR-017's scripted flags.

       Under `store`, init writes a store project. The store is created or
       linked first among the writes, its privacy hooks installed as `store
       init` installs them (ADR-014 D8). A store it created gets the
       project, and the profile where nothing was asked, at its own level;
       this repository's block gets `records` explicitly (every data and
       policy record `store`, `hooks` and `agents` `local`;
       `core/storemigrate.STORE_HOME_RECORDS`, the layout `store migrate
       --to store` makes), `paths.docs`, the adapters' settings and the
       starter's, in one write. The docs starter is written at
       `invariant-docs/` in the store (ADR-020 D8). The repository's working
       tree gains nothing: no `.claude/`, no `.gitignore` line; its local git
       config gains `invariant.id` (ADR-014 D4) and its runtime state is in
       the git common directory. The store's files are left uncommitted, for
       review in the store, and the report says so.

       A home not available is said, never silently replaced. Outside a git
       repository or below its top level there is no store, and the home is
       `repo`. Where a `conf.py` at the repository root would read
       `invariant-docs/` without excluding it (`core/storemigrate.
       conf_readers`, the rule `store migrate --to repo` refuses on), `repo`
       is not offered. An existing project keeps its home (ADR-020 D2):
       `--force` over an in-repo manifest is `repo`, and over a store
       project (found by `Manifest.locate` at this root) it links that store
       again and writes init's settings into its block, its records kept;
       `store migrate` is the one route between the homes. An interactive
       run says which home it took and why, instead of asking.

       Under `store` the level question offers `user`, `store` and
       `store-repo`, with `store-repo` the default: the repository's own
       level would be the pointer, which init does not write. The answers
       are asked over the store as planned (`_PlannedStore`), so every
       default, check and provenance label reads `store:` as it will once
       written. The docs step's location offer arises where the docs
       directory exists in the home, the store's or the repository's, and
       offers `reuse` or another path within that home. The `host:install`
       question stays last, default no, in both homes (D9's question); a yes
       under `store` wires `local`.

       The configuration report opens with a `home` row, its value
       `store:<name> (<path>)` or `repo (.claude/invariant.yaml)` and its
       provenance `default`, `--home`, `--store` or `kept`, and after the
       rows a line naming the other route: under `--dry-run`, `invariant init
       --home repo` (or `--home store`) and, later, `invariant store migrate
       --to repo` (or `--to store`); a written run names only `store
       migrate`. Where one home was not offered, the line says why instead.
       `--json` carries `home`: {"location", "store", "reason"}, `reason`
       non-null only when one home was not offered, and the `configuration`
       list opens with the `home:location` row. `--dry-run` names the store
       it would create or link and lists the files it would write there,
       writing nothing: no store, no user-level link, no `invariant.id`.

       Built (ADR-020 D9, with ADR-014 increment 3; DEC_ADR_014_I3): the
       `host:install` question. Last, init asks "Install invariant's hooks and
       agents in this project?", default no in every mode; nothing is ever
       installed at user level. It is asked through its own seam,
       `_host_install_prompter`, only where a run may ask
       (`prompts.interactive`), and it is not a catalogue question: it writes
       no configuration. A non-interactive init installs nothing, and its
       report names `invariant hooks install` and `invariant agents install`;
       `--host-install` answers yes, from a script or with `--dry-run`, whose
       actions then list the install. Yes installs after every other write,
       where the project as written says (`records.hooks` and
       `records.agents`: committed under `repo`, kept out of git with a
       receipt under `local`). `--json` carries `host_install`:
       {"installed", "commands"}, the commands empty once installed.

       Built (ADR-042 D6, ruling 2, increment 7; DEC_ADR_042_I7): the
       launch host's program. Where `host.launch`, as the configuration
       init writes resolves it, names a launch host that needs a program on
       this machine (`tmux`, the default; `terminal` needs none) and that
       program is not on PATH, init offers to install it. After the
       `host:install` question, and before any write, a run that may ask
       (`prompts.interactive`, through its own seam,
       `_program_install_prompter`; never under `--yes`, which takes the
       default) asks "Install tmux with Homebrew now?", default no, but only
       where `brew` is on PATH. Yes runs `brew install tmux` after every
       other write, the hook install included, with Homebrew's own output on
       the terminal, and says what it did; a `brew` that fails, or finishes
       with tmux still not on PATH, is said with the line to run by hand,
       never a failed init. With no Homebrew nothing is asked and the manual
       step is printed: install tmux with the system's package manager, or
       Homebrew and then `brew install tmux`. A run that may not ask
       (`--dry-run`, `--json`, no terminal, `--yes`) installs nothing and
       names `brew install tmux` (or the manual step) after its report; no
       flag answers yes. A program already on PATH is said nothing about.
       `--json` carries `launch_program`: {"program", "launch", "found",
       "asked", "installed", "next"}, `next` the line said or null, and
       null where the launch host needs no program.

       Where the docs directory (`paths.docs`: `invariant-docs/architecture`
       for a new project, ADR-020 D8; an existing manifest's own, or
       `docs/architecture`, under `--force`) does not exist it also writes the
       docs starter (ADR-018 D11, below). A
       fresh project otherwise began by failing its own docs-first gate with
       nothing to read: `doctor` reported the directory missing and the first
       `pipeline advance` blocked on `docs.read_architecture` — "read the
       relevant doc under docs/architecture" — against a path with nothing in
       it. A directory that EXISTS — even empty — is the project's and is left
       alone, `--force` included: that flag rewrites the manifest, not the docs.
       `--dry-run` lists the writes when they would happen. Written once; no
       command rewrites it afterwards.

       Each declared ecosystem's adapter may add settings its static defaults
       cannot know (`Adapter.init_settings`), written beneath any answer the
       questionnaire gave, and a further ecosystem's commands under its own
       `commands.<ecosystem>` key. Only `sphinx` adds any (ADR-015 D1, built in
       ADR-018 increment 2): `vars.srcdir`, the source directory it detected,
       and, when that `conf.py` lists `sphinx_needs`, a `commands.test` and
       `commands.test_one` that run the needs builder after linkcheck. Two
       candidate trees, none, or extensions it cannot read are each a note in
       the report (`notes` under `--dry-run --json`) naming what to set. A store
       project gets them in its block of the store.

       Built (ADR-016 D4, D5, increment 2): the docs offers. Interactive
       init, and only interactive init, asks; `cli/onboarding` holds the
       offers and `cli/prompts` asks them. Interactive means no `--dry-run`, no
       `--json`, and a terminal on both standard input and output
       (`prompts.interactive`); the seam `_init_prompter` answers a
       `TerminalPrompter`, or `None` for a run that may not ask, and the suite
       replaces it with a scripted prompter rather than faking a terminal.
       End of input answers each question's default.

         1. Where `paths.docs` exists (empty included) in the home, init
            names what is there and offers `reuse` (the default: today's
            result, nothing written) or `path` (another directory within the
            home: repo-relative, written as `paths.docs` in
            `.claude/invariant.yaml`, or store-relative, written in the
            store's block). Since ADR-020 increment 3 the docs step offers no
            `store` of its own: the store is the home's, chosen first
            (above), and under `repo` an in-repo manifest cannot name a store
            (manifest.md, "Records and their locations"). A store the home
            created gets init's `project` and `enforcement.profile` at its own
            level; a store it linked keeps its own policy, and only this
            repository's block changes. The store file is rewritten whole and left
            uncommitted for review in the store, unless it holds a comment
            (a `#` opening a line or after whitespace): a rewrite would drop
            it, so init writes nothing to that file, prints the exact YAML
            block to add by hand (the keys under `store.repos.<identity>`,
            and any top-level ones), says why, and carries on; `--json`
            carries the same as `store_settings_by_hand` (`{"path",
            "reason", "yaml"}`, null when everything was written). A store
            init itself created holds no comment, so it is always written.
            Until the block is added, the project resolves as the store's
            file says. A path that climbs out with `..` or is
            absolute is asked again. The existing directory is never written;
            the starter goes to the chosen location when it is absent.
         2. The assessment (`invariant docs assess`) runs on the chosen
            location and prints its gaps.
         3. Where there are gaps, init offers `not_now` (the default: writes
            nothing), `incremental` (writes `docs.onboarding: incremental`, with
            the rest of init's writes since ADR-017 increment 2,
            which injects `docs.area_documented` at every landing)
            or `all_at_once` (writes `docs.onboarding: all_at_once`, then the
            plan of ruling 9). When the base already carries the manifest, a
            store project or a re-run whose `.claude/invariant.yaml` is
            committed at HEAD, init records the plan as `docs assess --plan`
            does; otherwise it records nothing and says to commit its files,
            then run `invariant docs assess --plan`. init still never commits.

       Non-interactive init (ruling H) asks nothing and offers nothing; since
       ADR-020's switch it writes the default home's files, the store
       project above, and `--home repo` the files it always did. It prints the assessment after its report, and under
       `--json` carries it as `docs_assessment`, the `docs assess --json`
       document (`{"error"}` when it could not run: reported, never a failed
       init). `--dry-run` assesses the manifest it would write over the tree as
       it stands.

       Built (ADR-017, increment 1): the configuration report. A
       non-interactive `init` (no prompter: `--dry-run`, `--json`, or no
       terminal) writes exactly the files it wrote before, byte for byte
       (with `--home repo` since ADR-020's switch), and after everything
       else it reports, the assessment included, lists the home (ADR-020 D4,
       above), each core question's resolved value and provenance, the line
       naming the other home's route, then the line naming
       `invariant configure`:

         configuration (core questions):
           home                            repo (.claude/invariant.yaml)  --home
           project.ecosystems              [python]           repo:.claude/invariant.yaml
           commands.test                   pytest             adapter:python
           commands.test_one               pytest {selector}  adapter:python
           enforcement.profile             standard           repo:.claude/invariant.yaml
           methodology.pipeline            tdd                default
           methodology.gates.coverage_min  85                 user:~/.invariant/config.yaml
           paths.docs                      docs/architecture  default
           docs.onboarding                 off                default
         to keep the configuration out of the repository instead: invariant store migrate --to store
         run 'invariant configure' to change them

       The rows are the core sections of `core/questionnaire`'s catalogue
       (ADR-017 D1), the commands narrowed to `test` and `test_one`, the
       primary's and then each further ecosystem's (`commands.<eco>.test`).
       Each value and label is the one `config show --provenance` prints for
       that key, read from the same resolved manifest; that is why
       `project.ecosystems` reads `repo:` here, where an interactive run's
       pre-fill (D10, increment 2) would read `detected`. `--dry-run` lists what
       the manifest it would write resolves to. Under `--json` the same is the
       `configuration` field, a list of `{"id", "key", "value", "provenance"}`,
       the id being the question's (`docs:location` for `paths.docs`,
       `commands:test` for `commands.test`), or `{"error"}` when it could not be
       resolved: reported, never a failed init. An interactive run lists
       nothing. `invariant configure` itself is increment 3 (below).

       Built (ADR-017, increment 2): interactive `init` asks the core
       questions. The catalogue is data (`data/questionnaire/catalogue.yaml`,
       `core/questionnaire`), and `cli/configure` (since ADR-017 increment 3 the
       `configure` plug-in, `cli/commands/configure`) asks it through the same
       `Prompter`. First the home (ADR-020 D4, above), then the target level:
       under `repo`, `user` (`defaults:` in `~/.invariant/config.yaml`) or
       `repo`, default `repo`; under `store`, `user`, `store` and `store-repo`,
       default `store-repo`. Then the core
       sections in catalogue order, each question shown with its default and
       where that comes from, "(now standard, from default)": the ecosystems
       (pre-filled from the adapters' detection, "from detected"), the commands
       step (every command of every declared ecosystem in one table with its
       default and provenance, then "change any?", default no; yes walks them one
       by one, and Enter keeps a command's default), the profile, the lane
       (`methodology.pipeline`) and the coverage floor, then the docs step, which
       is ADR-016 D4's offers above in their order, with their defaults and
       meaning. A flag given is an answer, checked like a typed one and not
       asked: `--profile`, which has no parser default any more (absent, a
       non-interactive `init` writes `profile: standard` as before), and
       `--ecosystem`. A flag refused is exit 2, before anything is written.

       Every answer is checked as the configuration it produces: the config
       levels with every answer so far placed at its level, resolved through the
       manifest's own `validate`. A refusal prints the manifest's reason and the
       question is asked again (a floor of 101: "methodology.gates.coverage_min
       must be a number from 0 to 100, got 101"). A choice is checked against its
       choices and a path against the path rule first, so the refusal names the
       options, and a command against its shape only, never run: one non-empty
       line, the placeholders the engine substitutes for it present (`{selector}`
       for `test_one` and `coverage_one`), and none that nothing substitutes (the
       engine's `{result_bundle}`, `vars` or `discover`). An answer its level may
       not hold goes to the nearest level that may, saying so beside it:
       "project.ecosystems goes to repo: the user level may not hold project".

       Nothing but a chosen store is written until the last answer. Then only
       answers that differ from the default they were shown with are written, at
       their level; one equal to what the levels below its level resolve, at a
       level that sets the key, removes the key there and says so (ruling 12).
       The user level is written through `core/home.write_user_defaults`, merged,
       unless the file holds a comment: then nothing is written to it, and the
       `defaults:` block to add by hand is printed, and carried under `--json`
       in `settings_by_hand`, a list of `{"path", "reason", "yaml"}` (`[]` when
       every file was written; the store's held block is in it too, and keeps
       its own `store_settings_by_hand`). The repo level's answers are folded
       into the manifest init writes, so accepting everything writes the
       `project` block and init's comment, and no `enforcement` block: a profile
       set at the user level keeps applying. Where the docs step chose a store,
       the project's repo level is its pointer, which init does not write, and an
       answer aimed at it goes to the store's block for this repository, saying
       so. The docs step's assessment reads the candidate configuration, as
       `--dry-run` does, so an absent docs directory is assessed as absent and
       the starter is written after the offer; `docs.onboarding` is written with
       the rest, and an all-at-once plan is recorded after the writes from the
       docs as written. An interactive run lists no configuration report.

       The questionnaire's prompter comes from its own seam,
       `_questionnaire_prompter`, beside `_init_prompter`, which answers the
       docs step; both answer by `prompts.interactive`. The suite replaces each
       on its own, so a run whose questionnaire is not asked (only the docs step
       scripted) writes the body init always wrote.

       Built (ADR-017, increment 3; DEC_ADR_017_I3): the scripted flags, on
       `init` as on `configure` (below). `--set <id>=<value>` (repeatable),
       `--answers <file.yaml>`, `--yes` and `--level <target>`; each scripted
       answer is checked exactly as a typed one and a refused one exits 2,
       naming the question, the value and the reason, before anything is
       written. `--yes` takes every unscripted question's default and asks
       nothing; with a scripted answer but no `--yes`, a terminal is still
       asked the rest, and a run without one takes their defaults. A
       scripted `init` writes the changed answers only, like an interactive
       one: `init --yes` writes the `project` block and no `enforcement`
       block. A scripted `init` without a terminal lists the configuration
       report above after its own, and creates no docs environment (it may
       not ask, ADR-018 D4). `--questions` prints the questions `init` would
       ask over the configuration it would write, the ecosystems pre-filled
       from detection, and writes nothing. Non-interactive `init` without any
       of `--set`, `--answers` and `--yes` writes today's files byte for byte
       and adds the report above. `init` over an existing manifest still
       refuses without `--force`, and now names `invariant configure` too.

       Built (ADR-017, increment 4; DEC_ADR_017_I4). After the core
       sections a run that may ask asks one question, "Configure advanced
       settings?", default no. Yes asks the advanced sections in catalogue
       order (agents, guidelines, records and the `store` step, privacy,
       session), then a review of where each answer goes: every answer that
       will be written with its level, and every removal, then "Move an
       answer to another level?", default no, asked until no. Yes moves any
       one answer, core answers included, to a level the run offers,
       re-routed to the nearest level that may hold it and saying so; the
       moved candidate is validated again, and a refusal keeps the answer
       where it was. The project block and the docs step's location and
       mode are init's own and are not listed. The records section offers
       the locations the home has: `store` only under the store home, so an
       in-repo project is offered `repo` (and `local` for hooks and agents),
       and a choice with one option is said, not asked. `records.docs`,
       `records.backlog` and `records.guidelines` are not asked by init: the
       docs step placed the docs project in the home, and the starter writes
       the backlog and the ruleset inside it; a scripted answer to one is
       refused, naming `invariant configure records`. The `store` step asks
       no path of its own: the home's store is the one placement, one store
       per project, and the step names it. `--set store:location=<path>`
       answers it as `--store <path>` does; with a different `--store` it is
       refused, naming both. The catalogue asked is the one the levels'
       `questionnaire` block makes (manifest.rst), and the configuration
       report lists the core sections it holds.

       Built (ADR-020 D8, its increment 1): a new project's docs folder. With
       no `.claude/invariant.yaml` yet, `paths.docs` is
       `invariant-docs/architecture`, in a folder only invariant owns, at the
       repository root or, when the docs step chose a store, at the store
       root under the same relative name; `init` writes it and the starter's
       `docs.needs.srcdir: invariant-docs` explicitly, so the load-time
       defaults do not move. The docs step's location offer arises where
       that folder exists, and a `path` or store-relative answer whose source
       directory would be a content folder (`docs`, `doc`, `source`,
       `docs/source`, `doc/source`, the `sphinx` adapter's homes) is asked
       again, naming `invariant-docs` (refused at `init`, never at load;
       `store migrate --to store` refuses the same, ADR-014 increment 7a). `init
       --force` over an existing manifest keeps that manifest's `paths.docs`,
       `docs/architecture` where it sets none, so invariant itself keeps
       `docs/`. Detection and `init_settings` are told the docs project's
       resolved source directory (`invariant-docs/` for a new project, the
       existing manifest's `srcdir_of` otherwise), so a documentation
       repository whose content is at `docs/conf.py` is detected as `sphinx`.

       Built (ADR-020 D10): the guidelines ruleset follows the docs project.
       The starter writes it at `<docs.needs.srcdir>/guidelines/ruleset.yaml`
       and names it in `guidelines.ruleset` explicitly, so a new project's is
       `invariant-docs/guidelines/ruleset.yaml` and a fresh `init` writes no
       `docs/` folder at all; in a documentation repository the content's
       `docs/` is never written into. A docs step that chose another folder
       carries the ruleset with it (`design/guidelines/ruleset.yaml` for
       `design/arch`). `init --force` over an existing manifest keeps its
       `guidelines.ruleset`; one that sets none, with its docs project at
       `docs/`, gets `docs/guidelines/ruleset.yaml`, ADR-012's path. A file
       already at the place is never written over: the note names it and the
       two rules to add by hand.

       Built (ADR-018 D10, D11, increment 4): the docs starter. `init`,
       interactive or not, writes a sphinx-needs docs project wherever
       `paths.docs` / `records.docs` resolves (the Markdown `overview.md` is
       retired). Its source directory is the one above `paths.docs`
       (`invariant-docs/` around a new project's `invariant-docs/architecture`,
       ADR-020 D8; `docs/` around `docs/architecture`, D3), and it holds, from
       the templates under
       `data/scaffold/sphinx/`: `conf.py` (sphinx-needs and sphinxcontrib-mermaid;
       `needs_types` from the configuration's need types, the seven baseline
       ones by default; `needs_links` with dang's set plus `amends` and
       `supersedes`; `needs_fields` with `design_link` and, read from the items
       page at build time, every option an item carries; `needs_id_required`,
       `needs_id_regex`, `needs_build_json`; the keys of the pinned sphinx-needs,
       which warns on the deprecated ones), `index.rst` (a toctree of every
       page), a fully pinned `requirements.txt` (the set the suite builds the
       starter in), `.gitignore` (`.venv/`, `_build/`),
       `<paths.docs>/overview.rst` (the three sections the assessment requires
       by default, any further `docs.assess.sections` heading, and one `element`
       need per source area, its id the element prefix and the area name as a
       need id, the path where two names collide), `requirements.rst`,
       `decisions/index.rst`, `ui.rst`, the generated `rules.rst`,
       `checklist.rst` and `patterns.rst` (rendered from the starter's
       ruleset, or from none where the project configures its own, with the
       managed marker, so `guidelines render` takes them over),
       `guidelines/ruleset.yaml` (ADR-032's default set, version 2: the four
       layers with empty paths, the five `solid.*` rules, the pattern rule,
       `docs.design-before-code` and the mandate's two judgement rules, each
       with its `origin`, where the project configures no ruleset; ADR-020
       D10), `guidelines/patterns.yaml` (the 32-entry pattern catalogue the
       ruleset's `catalogue` names) and `backlog.rst` (the items store). The
       manifest gains `docs.format: sphinx`, `docs.needs.state:
       enforced`, `docs.needs.srcdir` and `items.backend: sphinx_needs` with
       `items.path` the backlog page (a store project: in its block, with
       `records.backlog: store`), and `guidelines.ruleset` the ruleset it
       wrote: in a store project the ruleset is written in the store, beside
       its docs project, and the block gains `records.guidelines: store`
       (ADR-014 increment 4c-2, DEC_ADR_014_I4C2). A store's units are checked
       first, with no session to grant them to: a unit another session holds
       or queues for leaves the starter unwritten, with a note naming the
       holder and `invariant docs lock`. The starter is not written, and the project
       is left migrating with a note naming why, where the source directory
       would be the root, already holds a `conf.py`, or holds a file the
       starter would write. Where that `conf.py` loads `sphinx_needs`, the
       note is the adoption of a hand-built docs project (BUG_128,
       DEC_ADR_018_B128): set `docs.format: sphinx` to adopt it as it stands,
       describe its vocabulary in `docs.needs.types` (naming the directives
       its literal `needs_types` declares beyond the configured types),
       `docs.needs.decision_statuses` and `docs.needs.require_links`, none of
       which `init` derives or writes, then `docs build`; a `conf.py` that is
       the repository's own content still points to ADR-018 D13. The same
       note is given where `paths.docs` already exists inside such a project
       and the configuration being written, what `--force` keeps
       included, is not `docs.format: sphinx`. Only an interactive `init` creates the docs
       environment (`docs venv`, which needs the network); a failure is
       reported and is never a failed `init`. Without a terminal, and under
       `--dry-run`, it writes (or lists) the same files and names `invariant
       docs venv`; `--json` carries `docs_venv`: `{"created", "srcdir",
       "command"}` and `error` when one was met, null with no starter. The
       `docs` step still asks no format. `init --force` over an enforced
       manifest keeps the keys that make it enforced.

       ADR-040 increment 1 (DEC_ADR_040_D3): after its writes and the host
       install, `init` inserts the guidelines/index block into each
       instruction file `guidelines render` would write, wherever a ruleset
       is configured (the starter's, or the project's own), through the
       guidelines domain's `insert_index`: the render is planned as `render
       --insert guidelines/index` plans it and only the blocks are written.
       The block carries the oversight paragraph (`guidelines render`,
       below). No ruleset, an empty guidelines.instruction_files, or
       records.agents: local with no configured file inserts nothing. A
       render refusal is reported with its fix, `invariant guidelines render
       --insert guidelines/index`, and is never a failed `init`. Each block
       written is an action line ("insert the guidelines/index block into
       CLAUDE.md"); `--dry-run` lists the step generically; `--json` carries
       `guidelines_block`: a list of {path, status, written}, or {refused,
       fix}, or null. In a store home the closing note names the block as
       the one thing of invariant's in the repository.

       Fixed (BUG_147, DEC_ADR_018_B147): `init --force` over an in-repo
       manifest also keeps the docs project's description, in any state:
       `docs.format`, `docs.needs.srcdir`, `docs.needs.types`,
       `docs.needs.decision_statuses` and `docs.needs.require_links`, each
       exactly as that manifest's own file sets it (`_kept_on_force`,
       `DESCRIBED_DOCS_KEYS`). An adopted project, still migrating, used to
       come back `docs.format: markdown` with its hand-described vocabulary
       gone; now it keeps them and stays migrating, and is not told to adopt
       its docs project again. Under an enforced manifest the mandate's own
       values come first and the description fills in the rest. Nothing is
       read from a default or another level, so a manifest with no `docs`
       block is rewritten byte for byte as before. Every other key of the
       `docs` block (`diagrams`, `index`, `needs.refused_paths`, ...) is
       rewritten as before: `--force` rewrites the manifest, and `invariant
       configure` is the route that edits one. A store project's block is
       rewritten in place and keeps them already.

       A successful, non-dry-run `init` also registers the project in the
       oracle's index (`via: init`; see "Oracle" below). A failure to register is
       REPORTED and never fails the command — the project is initialised by then
       — and the note names `invariant oracle projects add` as the retry. The
       JSON result carries `oracle`: `{"added", "key"}`, or `{"error"}`.

   invariant uninstall [--remove-assets] [--remove-manifest] [--dry-run]
       Remove the hook shims, unwire the entries this library added to the host
       settings file, and SAY WHAT IS LEFT BEHIND.

       Built (ADR-014 D11, increment 3): a `local` install is taken back out
       by its receipt, `<state root>/host/claude_code/installed.json`, which
       lists each settings entry it added verbatim, each `.git/info/exclude`
       line it added, each file with its hash, and the directories it
       created. Uninstall removes exactly those, agents included, and nothing
       else; when what remains of `settings.local.json` or the exclude file is
       what it held before the first install, its earlier bytes are written
       back, and a file the install created is removed once nothing else is
       in it. A file whose hash no longer matches, an agent the user edited,
       is left in place and named, and keeps its exclude line; so does a
       `settings.local.json` invariant created that still holds the user's
       own keys. `--dry-run` names the receipt's settings entries, exclude
       lines and files; `--json` carries them as `local`. The committed
       settings file is rewritten only when it held an entry of ours.

       The inverse of `init`, and it exists for the reason `init` does not need
       one stated: adoption was one command and withdrawal was hand surgery —
       delete each shim, then hand-edit the JSON `_wire_settings` merged its
       entries into, and know which entries were the library's. Miss one and the
       shim still fires; it then finds no `invariant` on PATH and exits silently
       BY DESIGN, so the leftover is invisible until it is not. The right to stop
       using a tool is part of authority over one's own project (IDEA_004).

       Two properties matter more than the command existing:

       * **It removes only what it wrote.** `_wire_settings` recognises its own
         entries by the shim path; removal is the same test, in one function, so
         an install that recognises its entries and a removal that does not is
         impossible to write. Everything else in the settings file is left exactly
         as found, and an emptied event list is deleted rather than left as `[]`.
         Malformed JSON is REFUSED rather than overwritten — the same care
         `_wire_settings` takes, and more so: there a bad parse costs the operator
         their wiring, here it would cost them the whole file as the last thing
         the tool ever did to their project.

       * **It never deletes the operator's data.** Sessions, work items, memories,
         architecture docs and the manifest survive by default, so uninstalling is
         not a decision about the backlog. An asset the operator has EDITED
         survives even `--remove-assets`, by the same rule `assets install`
         follows. `--dry-run` enumerates before anything moves, which is not a
         nicety here: what a removal takes away cannot be got back by running it
         again.

       An agent whose render the install refuses (an overlay that does not
       apply, a shipped source that does not parse) does not refuse the
       removal (ADR-012, A6 increment 4). Its copy is judged against the
       render without the overlay, which gives the same answer, because the
       classifier reads the copy's own witness: an untouched copy is removed
       and an edited one kept. A source that does not parse leaves nothing to
       judge against, so its copy is kept and listed under `kept`. An
       agents.library name the library does not ship still refuses it.

       A COMPLETE removal stops reading as broken. `doctor`'s shim check used to
       offer `hooks install` for any absence, pushing back toward the state the
       operator was leaving; where every shim is gone it now says "not installed"
       and passes, naming `invariant hooks install` as the way back, since
       not installing is the user's choice (ADR-020 D9). A HALF removal is
       still reported as broken, because it is.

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

   invariant assets list [--kind agent|command|skill]
       Every host asset: kind, whether the host can load it, and whether this
       library or the project owns it.

       The asset commands (assets list, assets install, agents list, agents
       show, agents install) ask the manifest's host.kind for the host adapter, since the
       files are that host's format in that host's locations. A kind with no
       adapter in this release is refused by name, exit 2, before anything is
       read or written; claude_code is the only one (ADR-012, the A6 ruling 12).

   invariant assets install [--kind ...] [--overwrite-local] [--dry-run]
       Reinstall library-shipped assets and nothing else. Not a flag on `init`:
       `init --force` rewrites the manifest, so routing a repair through it would
       trade a broken asset for a discarded enforcement configuration.

       An asset you have EDITED is skipped and named, whichever release
       installed it. See "A managed file the operator has edited" below.
       --overwrite-local asks for the shipped version back; --dry-run enumerates
       every target, its divergence, and whether the run would write it.

       It reads the install plan, ClaudeCodeHost.plan_assets, which is the
       one plan: `doctor`'s currency rows, `agents install`, `init` and
       `uninstall --remove-assets` read it too, so no two of them can classify
       one target differently.

       Each rewritten stale copy says which input moved: `agent:<name> — the
       overlay changed` (or the library, both, or the renderer; see "A managed
       file the operator has edited" below), and --dry-run appends the same to
       the target's line. --json carries it as `changed`. A skipped agent adds
       the hint to move the edit into an overlay, or a model line into agents.tiers
       and host.tier_map.

   invariant agents list
       Every library agent: installed or not, whether the host can load it,
       which pipeline role it answers for, and its capability tier (ADR-012 D9):
       `tier deep (source) -> <value>`, `tier light (agents.tiers), not mapped`, or
       `no tier`. --json carries them as `tier`, `tier_from` and `mapped`. The
       library is the manifest's agents.library (ADR-012, the A6 ruling 11).

   invariant agents show <name> [--sections]
       One library agent as the host would install it, without the marker an
       install adds. Writes nothing. The text is the host adapter's render of
       the agent's host-neutral source (ADR-012 D8, A6 increment 2) with the
       project's overlay applied (agents.overlays, A6 increment 3): for Claude
       Code, the capabilities as a `tools:` line, the section anchors dropped,
       a `model` line only where host.tier_map maps the agent's tier (ADR-012
       D9, A7 increment 2), and, for an agent with a tier, an `effort` line from
       host.tier_effort, else the host adapter's level for that tier (ADR-039
       D4); a level the host does not know is refused, naming its levels. Printed byte for byte, so it can be redirected and
       diffed against an installed copy. --sections lists the section anchors
       instead, in order, those an overlay inserts included: the ids an overlay
       can target. A name the library does not ship is refused naming the ones
       it does, exit 2, and the host is the manifest's host.kind, as for the
       other agent commands. An overlay that does not apply is refused as the
       install refuses it.

       A body names the invariant commands it runs as literal text, so the
       render never reads the ruleset (A6 increment 5). Every command a shipped
       body names, in a code span or on a line of its own, parses with this
       CLI's parser (tests/test_agent_bodies.py): a renamed flag or subcommand
       fails a test instead of leaving an instruction nobody can run. The
       review agent runs, in order, `guidelines show --phase review --touched`,
       `check guidelines.mechanical_clean`, `guidelines verdicts show`, and one
       `guidelines verdict` per owed rule, and pastes the standings into its
       report.

   invariant agents install [--overwrite-local] [--dry-run]
       Reinstall the library agents and nothing else. Deliberately not a flag on
       `init`: `init --force` rewrites the manifest, so routing an agent repair
       through it would trade a broken agent file for a discarded enforcement
       configuration. Same edit protection as `assets install`, and it matters
       more here: this is the command `doctor` actually points people at. It is
       that command's plan and writer narrowed to agents, and its loadable row
       is `doctor`'s row, naming `agents install` as the repair; it once kept a
       classifier loop, a writer and a check of its own.

       It installs what agents.library lists, and never touches an agent in
       agents.local. Under `records.agents: local` each agent it writes is
       listed in `.git/info/exclude` and recorded with its hash in the
       install receipt (ADR-014 D11), which is how `uninstall` later tells a
       copy it wrote from one the user has edited. Each agent is rendered with its overlay, if
       agents.overlays names one (ADR-012 D8, A6 increment 3; manifest.md,
       "Agents: the library, the project's own, and overlays"). Each rewritten
       stale copy is named with the input that moved, `updated <name> — the
       overlay changed`, and --dry-run says the same. A copy whose tier hint moved
       is rewritten too, `updated <name> — the tier hint changed`. An edited copy
       is skipped and named, with the fix to move the edit into an overlay, or a
       model line into agents.tiers and host.tier_map.

       A bad overlay is refused before anything is written, exit 1, by this
       command and by `assets install`, naming each problem with its fix: an
       unknown key or operation; an anchor the agent does not carry, with the
       nearest real one; an inserted id that is already a section; an overlay
       path outside the project, exempt from session isolation (an overlay is
       policy, ADR-012 D10) or naming no file; and a privacy finding the
       overlay brings into the merged text. So is an agents.library name the
       library does not ship. `doctor` reports the refusal on its `library
       agents current` row rather than failing to run, and so does
       `agents.rendered_current`.

       --dry-run --json carries `plan`, one entry per agent with its
       `identity`, `state`, `write` and `changed` (the input that moved), as
       `assets install --dry-run` does, beside `would_install` and
       `would_skip`. That plan is what `agents.rendered_current` reads.

   invariant config show [--provenance]
       Print resolved configuration and where each value came from: a label
       per value, `default`, `adapter:<eco>`, `profile:<name>`, and the config
       levels (ADR-014 D3): `user:<file>` for the user level's defaults,
       `store:<name>` and `store:<name>#<identity>` for a store and its block
       for this repository, `repo:<file>` for the repository's own level
       (`repo:.claude/invariant.yaml`, or the pointer `repo:.invariant.yaml`),
       and `env:<variable>`.

       Built (ADR-035 D5, increment 1). In an in-repo project that keeps a
       record in a data store, `records.queue` is labelled with the
       repository level that set it, and a line of its own, `data store:`,
       prints the data store's path and the user level entry that named it,
       or that it is not on this machine with the reason and the link
       command; `--json` carries it as `data_store` (null when none is
       named) and `unavailable_records`.

       Built (ADR-021 D7, increment 3). A ruling's `by`, `date` and
       `reason` print as `enforcement.rulings.<key>.by` and the rest, each
       with the label of the level that recorded it; a date written as a
       YAML date prints as its ISO text.

   invariant ask file <questions.yaml> | wait <id>... | reply <id> --file <f>
                 | answered <id> | withdraw <id> --reason <why> | list | show <id>
       Accepted (ADR-045 D18 to D22), not built. An agent's question to the
       user: filed whole or refused naming what is missing, answered from the
       oracle or the window, never by the agent.

   invariant config set <key> (<value> | --unset) [--project <p>]...
                        [--level <level>] [--to <signer> | --by <who> --reason <why>]
                        [--json]
       Accepted (ADR-045 D6, D7), not built. Change one setting, in this
       project or in each one named: planned, validated whole, and when
       the key's lock asks, confirmed at a terminal or signed with the user's
       passkey on the oracle; written in place with its
       comments kept, and in a main checkout committed on its own. Refused,
       writing nothing: a value the load would refuse, a file with unsaved
       changes, a key another command moves (named), a loosening
       neither signed nor confirmed.

   invariant configure [section...] [--level user|store|store-repo|repo]
                       [--set <id>=<value>]... [--answers <file.yaml>] [--yes]
                       [--questions] [--dry-run] [--json]
       Built (ADR-017 D7, D8, increment 3; DEC_ADR_017_I3). Ask `init`'s
       questionnaire again on an initialised project, whole or by section,
       through the same engine and catalogue (`core/questionnaire`,
       the `configure` plug-in, `cli/commands/configure`, which `init` requires;
       ADR-017 ruling 14). First the level, offered as the project has it
       (`user` and `repo`; in a store project `user`, `store`, `store-repo`
       and `repo`, the pointer), default `repo`, in a store project
       `store-repo`; then the sections named, or with none every core
       section and then, on a terminal, "Configure advanced settings?",
       default no, and the review of where each answer goes (`init`, above;
       ADR-017 increment 4, DEC_ADR_017_I4). Naming an advanced section asks
       it, without the advanced question, and the review follows it. The
       `store` step inside `records` names the project's store, the one
       placement its records under `store` use; scripted, `store:location`
       must name that store, and another path is refused naming `invariant
       store migrate`. The sections are the catalogue as the levels'
       `questionnaire` block makes it: a section in neither `core` nor
       `advanced` is not asked unless named. The `home` section names where the configuration
       lives and the command that moves it (`store migrate`); it changes
       nothing. Each default is the value the project resolves to now, "(now
       tdd, from default)". The `docs` section is ADR-016 D4's offers on the
       initialised project: where the docs live, within the project's own
       docs root, then, when the docs at the chosen location have gaps, how
       they are closed (`not_now` keeps the value as it is); scripted, its
       questions are `docs:location` (a path, or `reuse` for the current one)
       and `docs:onboarding` (`off`, `incremental` or `all_at_once`).

       Every answer is checked as `init`'s are (ADR-017 D6) and goes to the
       nearest level that may hold it, saying so (D4). After the last answer
       the whole candidate is validated once more, and only then written,
       level by level, lowest first; only answers that differ from the
       default they were shown with are written, and one equal to what the
       levels below its level resolve, at a level that sets the key, removes
       the key there and says so (ruling 12). The writers keep the comment
       rule: the user level through `core/home.write_user_defaults`; the
       store's own level and this repository's block through
       `core/stores.write_store_settings`; the repo level, the manifest of the
       tree `configure` stands in (inside a session worktree the worktree's
       copy, which lands through the session), through
       `core/stores.write_repo_settings`, which rewrites a file whose only
       comment is `init`'s own (ruling 9), putting that comment back, and
       holds one carrying any other comment unless the answers append as a
       block of their own. A held file writes nothing and prints the YAML to
       add by hand; `--json` carries every one as `settings_by_hand`, a list
       of `{"path", "reason", "yaml"}`. `configure` writes configuration only
       and never commits: a change to `agents.library` names `invariant
       agents install`, one to `guidelines.*` names `invariant guidelines
       render`, and `docs.onboarding: all_at_once` names `invariant docs
       assess --plan`, none of them run.

       Scripted: `--set <id>=<value>`, repeatable, the value read as a YAML
       scalar or flow sequence (`methodology.gates.coverage_min=85`,
       `privacy.scope=[docs, memory]`), a command's or a path's as the text
       given; `--answers <file.yaml>`, a mapping of `level` (optional, as
       `--level`) and `answers`, each an id to a value or to `{value, level}`
       for an answer's own level. `--set` wins over the file for the same id,
       and `--level` over the file's `level`. An id is a question id: a plain
       question's key, a command's `commands:<name>` (`commands:node.test` for
       a further ecosystem) or a step's `docs:location` or `store:location`; an id the catalogue
       does not hold is refused, naming the nearest. `--yes` takes every
       unscripted question's default; without it a terminal is asked the rest
       and a run without one takes their defaults. `--dry-run` prints the
       writes by level and writes nothing. `--questions` prints the questions
       instead of asking them, every section the catalogue asks (core, then
       advanced) or the ones named: per question its id, key, kind, prompt,
       choices, default, provenance, current value at the level, the levels
       allowed and the placeholders required, and first the level question
       with its choices and default; under `--json` that document, which an
       agent or the oracle page answers back through `--answers`. It writes
       nothing.

       Refused, exit 2, with nothing written: outside a project (naming
       `invariant init`), a section the catalogue does not hold (naming those
       it does), a level the project does not have (naming those it does),
       and any scripted answer that does not validate.

       Under `--json`: `level`, `answers` (`{"id", "key", "value", "level"}`
       for each answer that differs from its default), `writes` (`{"level",
       "sets", "removes"}`), `notes` (every routing and removal said),
       `actions`, `settings_by_hand`, `next` (the commands named above) and
       `dry_run`.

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
                                one past the highest any `.rst` there spends,
                                by file name or by a decision type's
                                `<prefix>ADR_<n>` need id, read by the rST
                                reader, so a page written since the last build
                                counts. The page is appended to the last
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

A managed file the operator has edited
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Library assets are **managed** files: each carries a marker holding the digest
of what was shipped, which is what makes divergence detectable at all. So
"managed" reasonably means the library owns the bytes — and it does not,
quite. The project already offers ``agents.local`` for project-owned agents, and
an operator who edits a *shipped* one is saying something, usually "your
version is nearly right".

The resolution: **the library owns the shipped copy and the operator owns the
installed one.** An install that would diverge from what is on disk is a
question rather than a write.

The marker is what separates the two divergences, and one function —
``assets.classify``, read through ``classify_installed`` by the install plan —
is the only place that judgement is made. The marker is its own witness: an
install writes the digest of the very text it writes, so a body that still
hashes to its own marker is exactly what some release put there, and a body
that does not was changed after. For an agent, what is shipped is the
render of its host-neutral source, so an installed copy is judged against
the render, and a copy an earlier release wrote reads as older, not edited,
when only the format moved (ADR-012, A6 increment 2).

Since A6 increment 3 the marker records three digests (ADR-012, the A6
ruling 1): ``source=<d> overlay=<d|none> body=<d>``, the neutral source's,
the overlay's, and the rendered body's own. The body digest is the witness,
and the classifier reads nothing else, so a one-digest marker an earlier
release wrote, which is that witness alone, classifies the same way with no
history. The other two say which input a stale copy answers to: the library
changed, the overlay changed (added, edited or removed), both, or, where
neither moved, the renderer. A one-digest marker records no inputs, so it is
"the overlay changed" when one is configured now, and otherwise says it
cannot tell the library from the renderer.

An agent's ``model`` line is a rendered hint (ADR-012 D9, the A7 ruling 6), so one
more question follows the witness, for agents only. An untouched copy that
differs from the render only in that line is ``tier hint moved``: an install
rewrites it and names it, ``--dry-run`` shows the write, and ``agents.rendered_current``
and the ``library agents current`` row read it as current, the one place the dry
run and the rule differ. The host answers ``current`` on its ``AgentCopy``, so no
rule ever sees the state. A model line edited by hand fails the witness first,
and reads as edited locally.

.. mermaid::

   graph TD
       T["an installed asset"] --> A{"is it there, with<br/>frontmatter on line 1?"}
       A -- "no file" --> AB["absent: written"]
       A -- "no frontmatter" --> U["unreadable: written"]
       A -- yes --> E{"does its body still<br/>reconstruct to what we ship?"}
       E -- yes --> C["current: rewritten, at no cost"]
       E -- no --> M{"does its body still hash<br/>to its own marker's digest?"}
       M -- "no, or it has no marker:<br/>it changed after it was written" --> L["edited locally: the operator's work,<br/>whichever release installed it"]
       M -- "yes: some release wrote it<br/>and nobody touched it" --> H{"an agent, differing from<br/>the render only in its model line?"}
       H -- yes --> TM["tier hint moved: rewritten and named;<br/>current to every gate"]
       H -- no --> O["installed from an older version"]
       L --> S["skipped, and NAMED, with the fix:<br/>move the edit into an overlay,<br/>or a model line into agents.tiers and host.tier_map"]
       O --> W["rewritten; this is what<br/>the command exists for"]
       W --> I{"which input moved?<br/>the marker against today's digests"}
       I --> IN["named: the library, the overlay,<br/>both, or the renderer"]

The witness question is the second rule. The first asked whether the
marker held the digest *this* release ships, and so could only see an edit
made to a copy the current release had installed. A copy an earlier release
installed, then edited, carries that release's digest, and went to "older
version", which both install commands rewrote without naming it (BUG_106).
A file with frontmatter and no marker is the project's own under a shipped
name, and is kept as well.

The edited-or-older distinction was computed all along, rendered into a **failing** ``doctor``
check, and then ignored by the only command ``doctor``'s output pointed at:
``install_assets`` overwrote every target unconditionally, with no ``--force``, no
per-asset skip, no backup, and a ``--dry-run`` that named nothing it would
flatten. The knowledge needed to protect the edit existed; the code that acted
on it did not (BUG_051).

Four consequences are load-bearing:

- **An agent edit belongs in an overlay.** An edited agent copy is kept, and
  the skip, the dry run and the ``doctor`` row each name the fix: move the
  edit into an overlay (``agents.overlays``), which every upgrade re-applies,
  then take the shipped version back with ``--overwrite-local``.
- **A skip is named, never counted.** The defect was an install reporting a
  tidy total while a flattened file went unmentioned; a skip nobody can see is
  the same fault with the opposite sign.
- **The currency row says how to reverse it.** A locally edited asset is a
  standing FAILED check, and it must not read as a demand to discard the edit —
  so the row states that the edits are kept and names ``--overwrite-local``.
- **A target that already matches is still rewritten.** It costs nothing, and a
  repair command reporting "installed 0" on a healthy project reads as a
  failure. The one case withheld is the one where writing destroys work.

The managed block ``guidelines render`` keeps in an instruction file follows the
same rule (ADR-012 D3), and asked the witness question first. Its begin
marker holds the digest of its body, so a
body that no longer matches is the operator's edit: skipped and named, and
``--overwrite-local`` takes the rendered text back. The generated checklist is
the exception. The whole file is render's and the ruleset is its only source,
so its hand edits are replaced and named.

Session
-------

.. comp:: The session commands
   :id: COMP_CMD_SESSION
   :part_of: COMP_CLI_MAIN

   The command group for the session's lifecycle, its plan, its decisions,
   handoff, landing and teardown; each command's contract is in this section.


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
   invariant session transition <state> [--reason <text>] [--force]
       The generic edge-walker. The machine's entry and exit gates for the edge
       are evaluated inside the domain, so this route is exactly as gated as
       `session review` / `session merge` (AUD-05 — it used to carry no gates at
       all). --force records an override naming the gates it went past.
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
   invariant pipeline test [--phase <state>] [--selector <sel>]...
       Run the configured suite and record it as pipeline evidence. --phase
       labels the run; it defaults to the pipeline's current state, which is
       what the proof-of-red gate reads.

       --selector is REPEATABLE, and how several are spelled in one command is
       the adapter's answer: pytest takes node ids positionally, xcodebuild needs
       a repeated `-only-testing:` flag that lives in the manifest's template.
       An adapter that cannot join them makes the command REFUSE, having run and
       recorded nothing. The one behaviour that is not on offer is the one it
       used to have — accepting both flags and silently keeping the last, so the
       run reported a healthy green for a scope nobody asked for (BUG_031). A
       refusal costs one retry; a discard costs the belief that the scope was
       covered.

       In a project declaring several ecosystems the selectors also decide
       WHOSE run it is: the ecosystem whose adapter claims them supplies
       commands.<ecosystem>.test_one and reads the result, and selectors no
       adapter claims stay with the primary. Selectors spanning two ecosystems,
       or one two adapters claim, are REFUSED having run and recorded nothing,
       for the same reason as above. With no --selector the run is the primary
       ecosystem's whole suite (ADR-013; manifest.md, "Several ecosystems").

       The spawned suite does NOT inherit INVARIANT_SESSION_ID. That variable
       names the session a CALLER is recording against, and the test command is a
       child program: in the one repository whose suite exercises session
       creation, inheriting it collided every test that starts a session with the
       live one and wrote 25 false failures into durable evidence (BUG_035).
       INVARIANT_HOST_SESSION_ID and INVARIANT_HANDOFF are stripped too, for the
       same reason one variable over (BUG_058, BUG_077). One seam spawns and reads
       every recorded run, module-level in domains/pipeline so the sweep
       (ADR-010) runs the suite the same way.

       Each record says which run it was: `selectors` as given, and `scope`,
       `full` with none and `scoped` with some, and `ecosystem`, whose command
       ran and whose adapter read it.

       Under a sweep cadence that schedules test.all_pass, a run with no
       --selector is the whole suite on a change, and `sweep.no_full_run` is
       asked BEFORE anything spawns. Where it stops the work (block, or ask:
       there is nobody here to ask) the command exits 1 having run and recorded
       nothing, unless `invariant override sweep.no_full_run` was granted, which
       this command spends and records with surface `cli`. At warn it prints the
       verdict and runs. A change touching a `schedule.held_paths` glob owes the
       full run and is not asked about it (ADR-010 D5, D8).

   invariant pipeline coverage [--selector <sel>]...
       Run commands.coverage, parse it with the adapter, and record per-file
       numbers as pipeline evidence. This is what coverage.meets_floor reads.

       --selector runs commands.coverage_one instead, the scoped sibling
       (ADR-010), repeatable, joined by the adapter and routed to its ecosystem
       exactly as for `pipeline test` (commands.<ecosystem>.coverage_one and
       .coverage_report for a further ecosystem, ADR-013); with no coverage_one configured or supplied by the adapter it is
       refused, having run nothing. A scoped run that executes no tests is still
       refused, but its message names the selector as the likely cause (a filter
       that matched nothing), keeps the build-or-launch alternative, and appends
       the adapter's own note; a full run keeps the build-or-launch hint alone.
       The record's `scope` says `scoped`, and the
       figures are a lower bound: under a sweep cadence they are reported, never
       held to the floor. With no --selector, under a cadence scheduling either
       gate, it is asked about first exactly as `pipeline test` is: a
       whole-scheme coverage run also runs the whole suite.

       Where an ecosystem measures and reports with separate programs, set
       commands.coverage_report too: the suite's exit status is then read from
       the first command and the numbers from the second, and neither can be
       mistaken for the other. Joining them into one command is REFUSED — a
       shell reports only the LAST command's status, so a red suite followed by
       a clean read exits 0 and a green suite followed by a failed read exits
       non-zero. Whatever the first leg needs in its environment the second
       needs too: a `VAR=value cmd` prefix applies to that one command alone.

       A changed file with no row in that evidence normally BLOCKS: an absent row
       is what "never measured" looks like. Four absences are set aside instead,
       each on positive evidence — a file git reports the change deleted, a file
       outside the directories the coverage reporter is CONFIGURED to measure,
       a file the ecosystem's adapter recognises as part of the TEST SUITE, and a
       file that adapter reports carries no executable lines. None could ever
       earn a row, so demanding one is a gate no test can clear, and a gate no
       test can clear is one people route around. Anything else, including every
       "cannot tell", keeps blocking, and every file set aside is NAMED in the
       verdict — a pass that quietly narrowed its own scope is the vacuous green
       the gate exists to prevent.

       The test-file case is a separate question from the executable-lines one and
       not a special case of it: a test file is full of executable lines, so the
       honest fact is not that it cannot be measured but that it is what does the
       measuring, and the usual coverage configuration is defined never to emit a
       row for one. A file that DOES carry a row is held to the floor like any
       other — setting aside is for an absent row, never for a low one.

       A file under methodology.gates.coverage_advisory_paths is a different
       case again: a POLICY about where the floor binds. It is named in the
       verdict with its figure, or as not measured, and never fails the gate. A
       change touching only such files needs no coverage run at all, and the
       pass says so, naming the coverage run still owed before the list is
       removed.

       Under a sweep cadence scheduling coverage.meets_floor, every touched file
       outside methodology.gates.schedule.held_paths is advisory the same way,
       through the same split, the verdict naming the cadence instead of a glob.
       A held path is held as before, and its figure must come from a run with
       no --selector (manifest.md, "A sweep cadence"). Each advisory file is
       named with the last committed sweep's figure for it and that sweep's
       commit — "last sweep 97% at <12 hex>", "not in the last sweep", or one
       sentence saying no sweep is recorded or the last measured no coverage —
       so the scoped lower bound is read beside the number the floor is held to.

       Each run signs the tree it measured, before and after it (ADR-026 D1):
       the commit, every uncommitted change and every untracked file git does
       not ignore, by content, kept in the record as `coverage_run.tree`. That
       record is the gate receipt `pipeline receipt` reads.

   invariant pipeline receipt
       Whether the coverage run on record still vouches for the tree (ADR-026
       D2): compliance-reviewer's fast path. Reads the record and writes
       nothing. MATCH, exit 0, when a coverage run is on record and signed its
       tree, the tree held still for the whole run, the tree now has the same
       commit and digest (new, modified and deleted files alike), the run's
       suite passed and coverage.meets_floor passes now, acknowledgements
       applied. It then prints the run's command, scope, suite counts and
       per-file coverage. Otherwise NO MATCH, exit 1, naming each condition
       that failed. The tree compared is the root the record names, so a check
       from another directory reads the tree the run measured. --json carries
       `match`, `reasons`, `commit`, `tree`, `root`, `command`, `scope`,
       `executed`, `failed`, `coverage` and `floor`.

   invariant pipeline ack <rule> --reason "<why>"
       Record a deliberate decision to proceed against an ADVISORY gate. It then
       reports as skipped, carrying that reason, for the rest of the pipeline —
       at a transition AND at a hook. The acknowledgement used to be read only by
       `PipelineDomain.evaluate_gates`, so a warn-level rule bound to a host event
       repeated on every tool call for the life of the run with the
       acknowledgement recorded and inert (AUTH-01). Both routes now read one
       function, `core.rules.apply_acknowledgements`.

       Refused for a gate that stops work — `block` or `ask`. Satisfy those, or
       override them, and the refusal now names only the routes that can actually
       reach THIS rule: `invariant override` where it fires at a hook,
       `advance --force --reason` where it gates a state of the pipeline being
       run, both where both are true, and neither-plus-a-reason where neither is.
       It used to name `advance --force` unconditionally, which for a rule that
       fired on a tool call pointed at a command that could not help — worse than
       saying there is no override.

   invariant session adopt <host-id> [--id <id>] [--force]
       Bind a host session to an invariant session. Normally automatic; needed by
       hand only to claim a session registered before the binding existed.

       What it is NOT is a rebind of a LIVE binding. That is the hand-over
       ADR-001 D19 forbids — work changing owner behind its owner's back, with
       its pipeline, its evidence and its declared file set going with it — and
       `--force` is the deliberate exception, not the ordinary route. The case
       that looks like it and is not is a binding that is SPENT: the host session
       ended, and there is nobody on the other end to take anything away from.
       That is a continuation, and it has its own command.

   invariant session resume <name> [--id <id>] [--force]
       Pick up a session a previous host session put down. `<name>` is a full
       name, a bare task slug, or an id; a partial name that matches more than one
       session is refused with every candidate printed in full, because a full
       name carries its id and therefore cannot be ambiguous.

       Built (ADR-014 D7, increment 5a): in a store project the store is
       pulled first, as at `session start`; a pull that must stop resumes
       nothing and moves no binding, and its refusal names no session in the
       binding's shape.

       Built (ADR-014 D6 and ruling 22, increment 5b): a command the pull
       changed is named as at `session start` (`commands_changed`). A session
       whose repo merge failed is then finished, after the binding moved,
       exactly as `session merge` finishes it: "finished the half-landed
       merge", or, when the finish stops, the reason under "still
       half-landed" and exit 1, the success line still first. --json carries
       `finished` (null when there was nothing to finish).

       Built (ADR-014 D12, increment 7b): mid-way through `store migrate --to
       repo` it runs in the main checkout, which finds neither home, reading
       the project from the session's worktree the marker names, as `session
       merge` does.

       The success line is a CONTRACT with the host adapter, which binds a host
       session by parsing `session <id> (` out of the stdout of the command that
       claimed it — a command run through a shell carries no hook payload, so this
       text is the only evidence of which session was claimed. The refusals are
       shaped so that sequence never appears in them: the same reader searches the
       whole tool response, stderr included on a host that merges the streams, so
       a refusal carrying it would bind the caller to the session it just declined
       to give them.

   invariant session handoff --note "<line>" [--name <slug>] [--dry-run] [--keep-open] [--id <id>]
       Deprecated (ADR-031 ruling 10, DEC_ADR_031_D11): every run, --dry-run
       and --dismiss included, first prints on stderr "invariant session
       handoff is deprecated (ADR-031 ruling 10): a successor goes on the
       queue with invariant queue add, and the finished session's hand-over
       (invariant session next) starts it." (worded so since ADR-038
       increment 1), and
       --help opens with the same words. It keeps working, unchanged in
       output, records and exit codes, for the user's own context resets; no
       shipped agent, skill or template names it, and a later ADR removes it.
       Hand the work to a fresh Claude Code session, in one command. The note is
       privacy-scanned with the project's own patterns and REFUSED on a finding
       (exit 1, findings redacted); it must be one line, and may not carry the
       exemption marker. It is recorded on the session — in any state, torn down
       included, since the handoff normally runs after merge and teardown — and a
       new macOS Terminal window opens in the MAIN checkout running

           claude --name <slug> --remote-control <slug> "<note>"

       The slug is derived from the note's `next:` item, up to the first
       separator, type prefixes dropped, at most six words and 48 characters:
       `next: P1.11 BUG_SOME_ITEM_NAME critical -> bugprep` names
       `p1-11-some-item-name-critical`. `--name` overrides it. Having neither is
       a refusal: a session named after nothing is one nobody can find again.

       Every refusal comes before anything is written: a bad note, no name,
       another `host.kind`, no `claude` on PATH, or a host that is not macOS —
       that last one printing the command to run by hand.
       Built (ADR-021 increment 1): last of the refusals, the project's
       `session.before_handoff` steps run in the main checkout and are
       judged; a failing `block` step refuses (exit 1) with nothing recorded
       or launched. A dry run runs none. Built (ADR-021 increment 2): a
       merged session whose `session.after_merge` step failed is refused the
       same way, the step judged and never run here. The project's open step debts ride
       the note, after it on the same line: "· owed steps: <step> (<count>,
       since <sha>)", so the next session starts knowing them. Only the
       step, the count and the commit ride it, never a run's output. `--dry-run` prints the
       exact command, the line a real run types and the AppleScript, records,
       writes and launches nothing, and needs neither macOS nor `claude`. The note is recorded BEFORE the launch, so a
       failed launch keeps it, and the next unbound greeting shows it.

       Which session hands off: `--id` / `INVARIANT_SESSION_ID`, else a session
       the call proves, else the most recently moved one registered here. The
       output names the one it recorded on. It never prints `session <id> (`,
       the binding sequence `start` and `resume` own: a handoff claims nothing.

       The note never rides the typed line (BUG_075). Terminal TYPES the line into
       the new window's tty, which keeps at most 1024 bytes of it (`MAX_CANON`),
       so a long note was cut and nothing ran. The whole `claude` command goes
       into a launch file instead — mode 0600, in a private 0700 directory under
       the user's temporary directory, never in the project, both named by
       capital letters alone so that no pattern meant for another process
       matches the window (ADR-042 D12) — and the line
       actually typed only runs it, carrying the claim token:

           exec env -u CLAUDECODE -u … INVARIANT_HANDOFF=<session-id>:<at> /bin/sh <launch file>

       The launch file removes itself, changes into the main checkout, and then
       runs `claude --name <slug> --remote-control <slug> "<note>"`. The typed
       line carries no `cd` (BUG_129, ADR-005 D8): it is typed before the
       window's shell has started, and a start-up step that reads the terminal
       first, such as oh-my-zsh's update prompt, can eat its leading
       characters. A line that has lost any of `exec` names no command and runs
       nothing; one that lost more either fails or runs the launch file, which
       enters the checkout itself. A checkout the file cannot enter prints
       "invariant: cannot enter the main checkout <path>; claude was not
       started." and exits 1 without running `claude`. The note is still the one positional
       argument and so the first prompt, whatever its length. A launch file left
       by a failed launch is removed; any older than an hour is swept on the next
       handoff, in the folder of earlier versions too. The JSON result carries `launch_file` and `by_hand`, the same
       command as one line with the note inline, to paste into a running shell.

       The window ends with Claude (IDEA_035), and closes itself (ADR-031
       D16). The typed line `exec`s the launch shell, so the tab's own shell
       is replaced and no prompt is left once Claude exits. A checkout the
       launch file cannot enter ends it with status 1, which keeps the window
       on screen with its message. The launch file runs `claude` as its child,
       not by `exec`, so it can still speak afterwards: when Claude fails to
       start, a non-zero exit up to 128 within 30 seconds of starting
       (`LAUNCH_PAUSE_SECONDS`), and only at a terminal, it prints "claude
       exited with status N. Press Return to close this window." and waits, so
       a start-up error stays on screen. A later failure, or a status above
       128 (Claude ended by a signal, such as the closer's SIGTERM below),
       never waits. The file then runs the terminal-app port's arm helper
       (`python -m invariant.hosts.terminal_tabs arm`, the interpreter that
       wrote the file), which, while the file still holds its tty and only
       when Terminal itself runs the file, asks Terminal for the id of the
       window whose tab is on that tty and starts a detached settle; the file
       exits 0, and the settle closes that tab once it is empty, only in that
       window and on that tty. No "[Process completed]" tab is left, by
       whichever route Claude ended, and no Terminal profile is changed. The
       typed line also sets `INVARIANT_TAB=self_closing`, which the closers
       below read to leave such a tab to close itself. The by-hand line is never
       `exec`-ed: it is pasted into a shell somebody is still using. The
       successor watch is unchanged, because it finds `claude` by its flags and
       the launch shell's argv carries none; a Claude that fails at start is
       gone within the grace, so the launch still fails and prints the by-hand
       line, while its window shows why.

       The token names the note just recorded, so the launched host's first `session
       start` or `session resume` marks THAT note consumed and the greeting stops
       offering it (state_model.md, "A note leaves the offer three ways"). A
       `--dry-run` and the by-hand line printed on another platform carry no
       token, because nothing was recorded for one to name; the dry run says what
       a real run adds. The JSON result carries `token` (`null` on a dry run).
       `env -u` removes the launching host's markers (`HOST_MARKERS`: `CLAUDECODE`,
       the `CLAUDE_CODE_*` session variables, `COLORTERM`), so the successor
       starts as a top-level session, not as a child of this one (BUG_068). The
       list also names `CLAUDE_EFFORT` and `GIT_EDITOR`, which Claude Code sets
       for its own tool shells: the first would pin the successor's effort level,
       and `GIT_EDITOR=true` makes git skip the editor, so git falls back to the
       user's configured one instead (BUG_069). The same `env` unsets an
       inherited `INVARIANT_HANDOFF` before it sets this launch's own token, so
       a window that names no note (`oracle start-session`, the dashboard's
       terminal step) claims none (ADR-009 D16).

       A launch has succeeded only when a successor is seen alive (BUG_075): a new
       process — not one of that name already running — whose argv runs `claude`
       with `--name <slug>` and `--remote-control <slug>`, found within 15
       seconds (`SUCCESSOR_TIMEOUT_SECONDS`) and still running 3 seconds later
       (`SUCCESSOR_GRACE_SECONDS`), and running in the main checkout (BUG_129,
       ADR-005 D8): its working directory, read with `lsof`, must be the main
       checkout on disk. Without one the handoff exits 1, says no
       successor started and prints the command to run by hand, removes the
       launch file, and leaves this session running whatever `--keep-open`
       says. A successor found elsewhere, or one whose directory cannot be
       read, fails the handoff the same way: the error names its pid and where
       it runs, and it is left running for its user to close. The note stays
       recorded. The JSON result carries `successor`: `{"pid": <pid>}`.

       Once the launch has succeeded, the old session ends itself, its window
       included (IDEA_009, BUG_100). The output is printed in full; then, 20
       seconds later (`CLOSE_DELAY_SECONDS`), the Claude Code process named by
       `CLAUDE_PID` is sent SIGTERM, and once it has exited its Terminal tab
       closes under the rules of the panel's Close (oracle.md, "Close host"):
       only on a tty, only when the parent chain, read before the signal, shows
       Terminal.app, only when nothing but the tab's shell is left
       (`TERMINAL_TAB_SCRIPT`, asked again while the tab is busy for up to 5
       seconds), and never by starting Terminal. A Claude still running 10
       seconds after the signal is not forced, and its window is left; so is a
       window in any other terminal, an editor or over Remote Control, where
       Claude still ends. The delay is the 15-second budget of the PostToolUse
       hook that records the call, plus a margin; the note itself was recorded
       before the launch. The wait runs in a detached process of its own
       (`python -m invariant.cli.host_close <pid> <delay>`, started by
       `DetachedCloser`) that exits on its own. It describes the pid with `ps`
       when it starts and again immediately before the signal, and ends only
       the same process: still `claude`, started at the same moment, on the same
       terminal, so a pid reused in the meantime is spared and nothing is
       signalled. `--keep-open` launches and leaves the session running. A `--dry-run`, any
       refusal and a failed launch never end it.

       The closer meets a window invariant itself launched (IDEA_035, ADR-031
       D16): its `claude` carries `INVARIANT_TAB=self_closing`, read from its
       environment before the signal, so the closer closes no tab and its last
       line says "Claude ended; its window closes itself, as a window
       invariant launched does." A window started by hand, or by an older
       launch file, gets the tab close above unchanged. Since ADR-042
       increment 4 a window opens where host.launch says (DEC_ADR_042_I4):
       tmux, the default, runs the same typed line as the command of a
       detached tmux session, `tmux new-session -d -s invariant-<name>`, which
       ends with the launch file; its `claude` carries the same mark, so the
       closer asks no app to close anything. terminal is the Terminal window
       above. A launch with tmux and no tmux on PATH is refused, naming
       `brew install tmux`, before anything is recorded. When `CLAUDE_PID` is unset,
       unusable, or names something other than `claude`, the handoff still
       succeeds, prints why it is leaving the session open, and signals nothing.
       The JSON result carries `close`: `scheduled`, `pid` and `delay`.

   invariant session handoff --dismiss [--dry-run] [--json]
       Retire the note the unbound greeting is showing — the latest fresh,
       unconsumed one here — without acting on it, recorded as `dismissed`
       rather than `claimed`. For a handoff somebody decided not to take up, and
       the only exit short of staleness for a note launched by hand. One note
       per call, never "all of them": a dismissal must not silence a note the
       caller has not seen. Refused (exit 2) when nothing fresh is recorded here,
       and refused with --note, --name or --id, which select or describe a
       handoff this form does not make. --dry-run names the note and writes
       nothing. Prints no `session <id> (`.

   invariant session next [--wait] [--keep-open] [--dry-run] [--id <id>] [--json]
       Built (ADR-038 increment 1, DEC_ADR_038_D1 to D6, DEC_ADR_038_I1).
       Hand this window over to the next session and end it once that one
       runs (oracle.md, "A finished session starts its successor"). The
       session is the one `session report` resolves. Live with deliverables
       open, it hands over to its own continuation: an entry at the head of
       the queue (ref its name, `resumes` its id) whose prompt runs
       `invariant session resume <name>` in a new window, the worktree and
       pipeline kept. The continuation takes the model of the entry that
       started or last continued the session; at or above the user's
       minimum model it files its own signing request before the start is
       claimed and waits (ADR-037 ruling 23, DEC_ADR_037_D25), and not
       signed in the wait the hand-over is withheld, its line naming the
       request: sign it on the oracle page, then run session next again.
       Declined on the oracle page, the continuation is queued on the
       default model, its reason saying so, the user is told through the
       notifier, and the hand-over goes ahead (ADR-037 ruling 31,
       DEC_ADR_037_D32).
       Torn down, it hands over to the queue's first runnable
       entry (oracle/chain.successor), the queue taken as it will be once
       this session's own entry is settled (done, partial, failed or
       yielded; DEC_ADR_038_D15), so an entry waiting only on it is
       runnable; the entry itself is settled when the start is claimed.
       Since ADR-038 ruling 14
       (DEC_ADR_038_D11 to D14) an entry held by a loop above it withholds
       the hand-over (verdict `held`, the line naming the loop and the wait
       to drop; nothing pauses), a wait only lower entries can meet starts
       that dependency out of rank, and each entry skipped above the one
       started is a reason, so --dry-run prints it, and ends the successor's
       first prompt. Every window it launches runs on its
       entry's model, verified at the launch (DEC_ADR_037_D26). Live with no deliverable open is
       refused (exit 2): land it first; its teardown hands over. Withheld,
       writing nothing, by the user's pause, the weekly-usage hold, and,
       only where set, oracle.chain.daily_cap, chain.machine_cap and a
       closed oracle.chain.hours window.
       By default it starts the hand-over detached (`python -m
       invariant.cli.session_next <order>`, through `_handoff_closer`, in a
       session of its own, holding none of this command's streams) and
       prints what it started, exit 0. --wait runs it here and prints its
       outcome: the successor's name and entry once it is bound (a live
       invariant session in the project bound to the launched window,
       polled every 5 s for oracle.chain.bind_wait seconds), launched once
       more after a launch that raised or did not bind (a busy window that
       did not bind is never ended: it is told to bind, waited for once
       more, then left running with its entry failed "unbound, needs
       attention", ADR-042 D9), its entry marked
       failed with the reason after a second; then this window ends (the
       prompt stamp, the same claude, end_then_close_tab, a claude still
       running oracle.chain.kill_after seconds after its SIGTERM killed,
       ADR-042 D2), or, when the
       person typed in it since, a line asks it to close with `invariant
       oracle close-host`. Withheld, nothing runnable or unbound, one
       notice and one line typed into this window say why, and it stays.
       --keep-open launches and keeps this window. Which window: the pid
       the host kind's landing closer names (Claude Code: CLAUDE_PID, only
       for this session's own host); with none, the successor still
       launches and nothing is ended. --dry-run prints the choice and why,
       the one the real run makes, and changes nothing: not the queue, not
       the ledger, no notice. Never prints `session <id> (`. JSON:
       {"session", "verdict", "candidate", "reasons", "order", "started",
       "outcome"}.
   invariant session brief (met | left "<line>" --carried-by <id> [<id>...]) [--id <id>] [--json]
       Built (ADR-031 increment 7, DEC_ADR_031_D17). Record this session's
       account of the brief of the queue entry that names it (started, its
       session this one): met, every part of it landed; or left, the one
       line of what did not, and the open queue entries (Q<n>) or open
       backlog items that carry it. Written on the record as `brief`
       ({"state", "left", "carried_by", "entry", "at"}), replacing an earlier
       account. Refused (exit 2), writing nothing: no started entry names the
       session; left with no --carried-by, or with a carrier that is not an
       open entry other than its own or an open item; met with --carried-by;
       and a carrier that would close a loop of waits once the entry is done
       carried by it (ADR-027 ruling 25, DEC_ADR_027_D80), the refusal naming
       the loop and the wait to drop. `session.brief_accounted` asks the same
       at the merge, so a teardown that would close the loop is held too.
       The line is vetted as a report note is (exit 1 on a privacy finding).
       `session.brief_accounted` holds the merge until it is recorded.
   invariant session report --outcome done|blocked|needs-user|working|stuck [--note "<line>"] [--id <id>] [--json]
       Built (ADR-027 D1, D11, increment 1; working and stuck, ADR-038
       increment 2, DEC_ADR_038_D9). Record how this session stands, for the
       oracle to read: done (this session's part is finished; the chain still
       waits for its teardown), working (the answer to the oracle's health
       check: still making progress; it stops nothing), stuck, blocked or
       needs-user (each raises the stuck status on the session's row and its
       project, and notifies the user; none pauses the chain, which only the
       user pauses, ADR-038 ruling 8). An event, not an edge, as a handoff is: legal in
       every state, torn down included, written as an entry of the record's
       `reports` ({"outcome", "note", "at", "state"}) and a standstill row in
       `history` carrying `report: <outcome>`; a finished session is saved
       and not registered again. The session is the one `session handoff`
       would record on: --id or INVARIANT_SESSION_ID, else a session the call
       proves, else the most recently moved one at or above here. --note is
       one line, vetted as a handoff note is, and refused (exit 1) on a
       privacy finding. No session here is a usage error (exit 2). The text
       never prints `session <id> (`. JSON: {"session", "session_name",
       "report"}.

   invariant session plan add "<deliverable>" | done <n> | reopen <n>
                       | remove <n> | show          [--id <id>] [--json]
       The deliverable set this session owes — what makes a session outlive its
       host, and what `session.deliverables_complete` and
       `session.work_would_be_stranded` read. A number is retired when its entry
       is removed and never reissued, so `plan done 3` means the same thing after
       a `remove` as it did before one.

       `add` takes exactly ONE positional, so a lost quote is a usage error rather
       than a deliverable called "wire". Every action prints the whole plan and
       the same JSON document, because a mutation that reported only itself would
       leave the caller re-running `show` to see the numbering it just changed.

       `show --json` carries `planned` and `complete` as SEPARATE keys. `planned`
       is "a checklist exists"; `complete` is "and nothing on it is open".
       Collapsed into one flag, a session that never recorded a plan is
       indistinguishable from one that finished its plan — so a consumer
       switching mode on it either defers the merge forever on every project that
       does not keep checklists, or passes every unplanned session as finished.
       That consumer now exists: the shipped reviewing agent reads these two keys
       to decide whether a run commits and stops or commits and finishes the
       session. See state_model.md, "How a session lands".

   invariant session decisions add <DEC_id> | add --draft "<one line>"
                            | resolve <n> <DEC_id> | remove <n> | show
                                                     [--id <id>] [--json]
       Built (ADR-018 D9, increment 5). The decisions this session made, on
       the session record (`decisions`: `{n, id, draft}` each), numbered as a
       plan is. `add` takes the id of a need of a decision type (its prefix,
       `DEC_` by default) or `--draft`, one of the two; `resolve` names the need
       a draft became and keeps its text; every action prints the whole list,
       and `--json` carries `decisions` and `drafts`. The design agents end
       their design phase with it and list what they recorded in their report's
       `DECISIONS:` block. The landing gate `docs.decisions_recorded` blocks
       while an entry is a draft or names an id the green `docs build` of the
       tree does not hold, and holds the decision ids the plan's deliverables
       and the session's commit messages cite to the same check
       (state_model.md).

   invariant session sync [--id <id>]
       Rebase this session's branch onto its base. What
       `session.branch_is_current` names as its fix: the model has always said
       "rebase onto the local base after every commit", and until this existed,
       saying it was all anything did.

       Every refusal runs BEFORE git does, the same shape as `session merge`, and
       for the same reason: a rebase rewrites commits, so a validation after it
       would be a report. It refuses to run outside the session's own worktree —
       the mirror of `session.ff_merge_target` one command over, because `git
       rebase` acts on whatever HEAD the CALLING tree has checked out, so run from
       the main checkout it rebases the base branch onto itself and exits zero. A
       detached HEAD is refused on the same evidence.

       A conflict is reported, never resolved: the rebase is aborted, which leaves
       the commits exactly where they were, and the decision stays with the
       operator. Resolving a conflict is a judgement about two people's intent,
       and a program that guesses at one produces a merge nobody reviewed.

   invariant session reap [--dry-run]
       Abandon sessions whose worktree AND branch are both gone. A missing
       worktree alone is not enough: its branch may still hold unmerged commits.

   invariant session teardown [--keep-worktree] [--keep-branch] [--force] [--keep-open]
       Remove the worktree, delete the branch, deregister.

       Built (ADR-031 increment 1, D2 to D5, DEC_ADR_031_I1): a final
       landing, the teardown of a session with no deliverable open, writes
       the landing record in the save that moves it to `torn_down`
       (state_model.md, the record's `landing`), and decides whether the
       window that ran it ends itself: `--keep-open` records `kept_open`;
       `oracle.chain.end_window: off` records `off`; under `chained` (the
       default) a session that is not its project's current chained start
       in the oracle's ledger records `not_chained`; a host kind with no
       closer, a session with no bound host, or a host the closer will not
       end (Claude Code: `CLAUDE_PID` unset, not `claude`, or another host
       session's window) records `no_closer`; otherwise `scheduled`, and
       the detached landing closer is started (`python -m
       invariant.cli.host_close landing ...`). One line says which: "this
       window ends itself about 20 s after this teardown; a prompt typed in
       it keeps it", or "this window stays open: <why>". Since ADR-031
       increment 6 (D15) the closer waits `CLOSE_DELAY_SECONDS` and ends the
       same `claude` unless a prompt came since the landing, whatever
       background work is still open; it launches no successor. A closer that cannot be started records the outcome
       `failed`.
       Built (ADR-038 increment 1, DEC_ADR_038_D1, DEC_ADR_038_I1): the
       teardown no longer starts that closer. For a final landing whose
       window the closer names (whatever `exit` says), it starts the
       hand-over, `session next` detached (above), which launches the
       queue's first runnable entry, waits for it to bind and only then ends
       this window when `exit` is `scheduled`; under `kept_open`, `off` and
       `not_chained` it launches and keeps the window. `not_chained` now
       means no queue entry names the session (D6). The line says it: "the
       next session starts from the queue; this window ends once it is
       running", or "...; this window stays open: <why>", or, with no
       window, "no next session is started from here: <why>; invariant
       session next starts one". A hand-over that cannot be started records
       the outcome `failed`. The landing's `wait` is end_window_wait or two
       bind waits and the close delay, whichever is longer. A teardown with a deliverable open writes no record and
       ends nothing. The closer is the seam `_landing_closer`; its one
       effect goes through `_handoff_closer`, which the suite replaces.
       --json carries the record as the session document's `landing`.

       REFUSED when the session's host binding is still live AND this command is
       running inside the worktree it would remove. Removing an occupied worktree
       wedges its host: the host's own isolation then refuses every shell call and
       orders the caller back into the deleted path, and the repair commands sit
       behind that same refusal, so there is no in-band recovery. The refusal
       names the way out — step to the main checkout and run it from there. A
       binding spent by SessionEnd, or none at all, tears down from anywhere.
       --force is for the case where the operator knows the host has moved.

       Run it from the MAIN CHECKOUT. That is the documented route, it is what
       the refusal asks for, and git's own calls run from there too — removing
       the worktree a later git call is standing in fails after the removal has
       already happened.

       Built (ADR-021 increment 1): `torn_down`'s gates are asked BEFORE
       anything is removed. The project's `session.before_teardown` steps
       run first, in the worktree about to go, and a failing `block` step
       refuses (exit 1) with the worktree and branch still there. --force
       is about the occupied worktree only; standdown is the route past a
       step here, or `invariant step run <name>` once it is fixed.
       Built (ADR-021 increment 2): a `block` `session.after_merge` step
       is one of those gates. It refuses the same way, never re-running the
       step, unless the newest run at the merged commit or a later one
       containing it passed or exited owed; no such run refuses too (a
       forced merge, `session transition merged`, a merge from before the
       step was declared). `invariant step run <name>` releases it; a forced
       `session transition torn_down` passes it, recorded. BUG_144
       (DEC_ADR_021_B144): a branch deleted by hand after the merge still
       refuses; the merged commit is then the one of the step's oldest run
       tagged with the session, and with none the refusal names
       `invariant step run <name> --id <session>`.

       Built (ADR-014 D6, increment 5b, DEC_ADR_014_I5B): in a store
       project the docs land in the store when the session releases its
       docs-lock units (`docs unlock`: with a remote and pull on, a fetch,
       then 5a's same-file check, which stops and shows a conflict rather
       than resolving it, then a replay on top), always before the repo's
       merge. `session merge` then runs the gates over every leg's changed
       set and merges the repo leg as today. A repo merge that fails leaves
       the session half-landed, recorded, and `session merge` or `session
       resume` finishes it; there is no rollback. Teardown removes the repo
       worktree and branch as today and releases every unit the session
       still holds; there is no store worktree to remove.
   invariant session list                All registered sessions on this machine,
                                         with how far each is through its plan.
                                         The fraction is what distinguishes two
                                         sessions on one task; a session with no
                                         plan reads `-` rather than `0/0`, because
                                         those are different facts. `--json` is
                                         unchanged — the record already carries
                                         the plan. In a store project the
                                         store's `docs lock` block follows, as
                                         in `session status` (ADR-014 D5,
                                         increment 4a).

Pipeline
--------

.. comp:: The pipeline commands
   :id: COMP_CMD_PIPELINE
   :part_of: COMP_CLI_MAIN

   The command group for starting, advancing and recording a pipeline: its test,
   coverage, build and lint runs and its gates; each command's contract is in
   this section. ``pipeline build``'s and ``pipeline lint``'s handlers are the
   ``pipeline`` plug-in's (``COMP_CLI_PIPELINE``, ADR-041 D11); the rest of the
   group is in ``cli/main.py`` until it moves (IDEA_072).


::

   invariant pipeline start [--methodology <id>] [--task <text>]
       --methodology overrides the manifest's methodology for THIS pipeline —
       a chore in a TDD project is the motivating case. The choice is recorded
       on the pipeline and every later command resolves the machine from that
       record, so neither the override nor a mid-pipeline manifest edit can
       swap a running pipeline's gate set (AUD-02/03).

       With guidelines.ruleset configured, the ruleset is pinned the same way
       (ADR-012 D3): the record's `ruleset` holds its path and digest, read
       from the tree in hand as guidelines.ruleset_valid reads it, and start
       prints "ruleset <path> pinned at <digest>". A ruleset that does not load
       does not refuse the start (ruling DN-D): the record keeps the path, a
       null digest and the reason in `error`, start names it, and the landing
       refuses it through guidelines.ruleset_valid until it loads. The
       guidelines landing gates stay on a pipeline that pinned a ruleset even
       if the manifest key is cleared later. With no ruleset configured nothing
       is pinned and `ruleset` is null.
   invariant pipeline status [--json]
       The methodology, task, state and legal successors, and the pinned
       ruleset: "ruleset <path> @ <digest>", or the reason it could not be
       loaded at start. No line when nothing was pinned. --json is the record,
       `ruleset` included, and the evidence, each landing's guidelines record
       and `audit` included.

       One more line when the host recorded subagents (ADR-012 A7.3):
       "audit   <host>: <agent> tier <t>, asked <m>, observed <m> + <m>; ...",
       with "none" for a fact it does not hold. asked is the model requested at
       dispatch, or the one on the agent's installed model line. observed is what
       the run's own transcript showed. No gate reads any of it but whether
       host.forbidden_models holds a model (ADR-030 D4), and a pipeline older
       than the record prints no line.

       And a line when an agent ran with no model known, so the forbidden list
       could not judge it and its gate passed on the role alone (ADR-030 D3):
       "models  not checked against the forbidden list (<entries>): <agent>, ...
       ran with no model known".
   invariant pipeline advance <state> [--force]
       Validates the transition against the FSM and runs the gates. --force
       records an override with a required --reason rather than bypassing
       silently; the override is visible in status and in the session record.
       An advance that succeeds into the landing state, with guidelines gates
       on the edge, appends what they decided to
       evidence["guidelines_landings"] (ADR-012 DN-7, A4 increment 6): each
       guidelines.* gate's outcome and level, its ruleset digest, the findings
       and standings, and each grant spent or held, copied from this advance's
       verdicts. A forced landing records the same, with `forced: true`; a
       refused advance records nothing. It prints nothing new.
       Built (ADR-021 increment 1): the project's `pipeline.enter.<state>`
       steps run first, in the session worktree, and are recorded; their
       `step.<name>` gates then read the runs. A forced advance runs none.
       Built (ADR-032 increment 3, DEC_ADR_032_I3): an advance out of a
       design-role state into a build state records the design snapshot in
       evidence["design_snapshots"] and prints it after the gates:
         "design snapshot  <n> design document(s) changed: <path>, ..."
       or, with none changed,
         "design snapshot  no design document differs from the merge base"
         "  a structural change will fail docs.ahead_of_code at review: write
          the doc now"
       or why it could not be read. --json carries it as `design_snapshot`.
       docs.ahead_of_code judges it on entering the review state.
   invariant pipeline gates [--state <id>]
       List the gates for a state and their current verdicts, without advancing.
       A step's gate is read, never run: before the advance that runs it, it
       reads "no run ... over this tree".
   invariant pipeline build [--ecosystem <eco>] [--json]
       Built (ADR-041 D1, increment 1, DEC_ADR_041_I1). Runs each armed
       build, one after another, in the session's tree, and records each in
       evidence["build_runs"]: {ecosystem, command, passed, exit_code,
       timed_out, hazards, note, tree}. A build is armed for a declared
       ecosystem when its commands.build (commands.<eco>.build for a further
       one) is set at the repository, store or user level; an adapter
       default arms nothing. --ecosystem runs that one alone, refused (exit
       2, nothing run) when the project does not declare it or it is not
       armed. Each run is bounded by methodology.gates.build_timeout: past
       it the process group is killed and the run recorded red with
       timed_out true. One line per run:
         "passed  python  uv build"
         "FAILED  python  make  (exit 2)"   with "  note: <its last line>"
         "TIMED OUT  python  make"           with the note naming the bound
       and "  hazards: <ids>" where the output matched one or the adapter's
       reading of the resolved command found one (ADR-041 D6,
       DEC_ADR_041_I6), whose notes join the run's note. With nothing
       armed it runs and records nothing and says why, naming each declared
       ecosystem's command and where it comes from, exit 0. Exits 1 when a
       build it recorded is red. build.passes reads the runs at the landing.
       Its handler is the pipeline plug-in's (cli/commands/pipeline), the
       rest of the group stays in cli/main.py (ADR-041 D11).
   invariant pipeline lint [--ecosystem <eco>] [--json]
       Built (ADR-041 D5, increment 2, DEC_ADR_041_I2). Runs each armed
       lint, one after another, in the session's tree, and records each in
       evidence["lint_runs"]: {ecosystem, command, exit_code, findings,
       tree, note, hazards}; hazards are what the adapter's reading of the
       resolved command found (DEC_ADR_041_I6), which lint.clean fails as
       build.passes does. A lint is armed for a declared ecosystem when its
       commands.lint (commands.<eco>.lint for a further one) is set at the
       repository, store or user level; an adapter default arms nothing.
       --ecosystem runs that one alone, refused (exit 2, nothing run) when
       the project does not declare it or it is not armed. No timeout.
       findings are what the ecosystem's adapter read from the output
       (lint_findings), each {path, line, code, message} with a
       project-relative path, or null where they could not be read. One
       line per run, then what was read:
         "passed  python  uv run ruff check ."
         "FAILED  python  uv run ruff check .  (exit 1)"
         "  findings: 63 read; lint.clean fails on those in files the change touches"
         "  findings: not read by path and line; lint.clean reads the exit status"
       and "  note: <its last line>" for a run that exited non-zero or
       could not start. With nothing armed it runs and records nothing and
       says why, exit 0. Exits 1 when a lint it recorded exited non-zero or
       could not start, as the tool did; lint.clean, at the landing, fails
       only on the findings in files the change touches. Its handler is the
       pipeline plug-in's, beside build's (ADR-041 D11).

``pipeline gates`` is deliberately separate from ``advance``. Asking "what is owed
here" must not have the side effect of moving.

Work items
----------

.. comp:: The work items commands
   :id: COMP_CMD_ITEMS
   :part_of: COMP_CLI_MAIN

   The command group for ``invariant item``: new, list, show, transition,
   set, residue and migrate; each command's contract is in this section.


::

   invariant item new <type> --title <t> [--field k=v]... [--body <text>]
                      [--section "<title>" | --after <id>]
       Files the item in its machine's initial state. Every --field is honoured
       or refused, never dropped: `id=X` replaces the minted id, and is refused
       if X is malformed or already spent in any store the backend reads
       (items.closed_path included), naming the clash; `status`, `type`,
       `title`, `residue` and `history` are refused, each naming the surface
       that sets it (a status is reached with `item transition`). A pair
       without `=` and a key given twice are refused. --section files at the
       end of the named section's own content and --after directly after the
       named entry; either naming nothing is an error, never a fallback, and
       the markdown and json backends refuse both. With neither, a
       sphinx_needs entry lands after the last entry of its type (BUG_006).
       manifest.md, "What item new writes".
   invariant item list [--type <t>] [--status <s>] [--open]
   invariant item show <id>
   invariant item transition <id> <status> [--reason <text>] [--force]
                             [--evidence <commit> [--ruling "<who, date>"]]
       --evidence is the commit the transition rests on, given alone or with
       a ruling (DEC_ADR_022_D1). It must resolve to a commit, or nothing is
       written, and every history row the command writes carries its full
       hash. --ruling needs --evidence, and is refused alone; the ruling is
       recorded on every row beside the commit. Only a ruling walks a missing
       edge: where the machine has no direct edge but exactly one state lies
       between, that state is recorded too, on the ruling — how an
       ALREADY-FIXED bug goes filed -> reproduced -> fixed in one command and
       one write (state_model.md, "An already-fixed bug closes through a
       ruling"). A commit alone buys no route: filed -> fixed with
       --evidence and no --ruling is refused, naming the ruled route.
   invariant item set <id> [--field k=v]... [--add k=v]... [--remove k=v]...
                           [--unset k]... --reason <text> [--evidence <commit>]
       Changes an existing item's fields (DEC_ADR_023_D1): --field replaces
       a value, --add and --remove edit it as a comma-separated list (a field
       --remove empties is dropped), --unset drops it. Every change is
       checked before anything is written, then one save; each field that
       changed gets one history row. Refused, writing nothing: no change or
       no --reason; id, status (naming `item transition`), type, title,
       residue (naming `item residue`) and history; a key that is not a
       plain name or that the backend cannot hold as a field; a key under
       two operations; a value with a line break; an empty --field value;
       --remove of a value not held and --unset of an absent field; a commit
       that does not resolve. Any state, terminal included (DEC_ADR_023_D3).
   invariant item residue <id> [--add <text> | --clear <text>]
   invariant item migrate --to markdown|json|sphinx_needs [--path <p>]
                          [--closed-path <p>] [--from <reader>] [--dry-run]

**Built (ADR-018 increment 1).** On ``sphinx_needs``, ``transition`` persists
its history rows in an ``.. invariant-history:`` comment block, so ``show`` reads
them back on that backend too (BUG_073).

**Built (ADR-018 D14, increment 6).** ``item migrate`` moves every item, from
the configured store and its closed store (``items.closed_path``), into the
named backend, with its id, fields, residue, body and history. ``--path`` is
the target store, which for ``sphinx_needs`` defaults to the docs project's
``backlog.rst``. With ``--closed-path``, an item in a terminal state of its
machine goes there instead; a closed store no item goes to is not written.
The move is made on a staged copy of the target and read back by a fresh
backend. Every item must read back exactly (``core/items.differences``), or
nothing is written and each difference is named by item and field. Items
the target already holds are kept, and an id it holds is refused. The source
store and the manifest are left alone. The output names the switch
(``items.backend``, ``items.path``, ``items.closed_path``), which the migration
session makes, deleting the source in the same session. ``--json`` carries
``backend``, ``path``, ``closed_path``, ``open``, ``closed``, ``kept``, ``settings``,
``dry_run``, ``converted``, ``unconverted`` and ``notes``.

**Built (ADR-018 ruling 20).** A body moves as written, byte for byte and
without pandoc, when both backends hold the same markup (``markdown`` and
``json`` hold Markdown, ``sphinx_needs`` rST). From Markdown to rST each body is
converted by ``docs migrate``'s converter, with the docs environment's pandoc
(refused before anything is written, naming ``pypandoc_binary==1.17`` and
``invariant docs venv``, or naming the missing docs project) and ``--from``'s
reader (``gfm`` by default), as text standing inside a directive: a heading
becomes a rubric, and a horizontal rule is left unconverted. Links follow
``docs migrate``'s rules, read against the store's directory, and a link to
an item's own file in a markdown store becomes ``:need:`` to that item. The
read-back compares the body as converted. Each construct left as ``.. invariant-unconverted::`` is named by target store, line, item and reason
(``unconverted``: ``id``, ``path``, ``line``, ``reason``), and each note by item. rST
to Markdown has no converter: a move that would need one, any item carrying
a body, is refused, naming the items, and writes nothing.

**Built (ADR-018 D8, increment 5).** ``item new`` (its title, body and
fields), ``item transition`` (its reason and ruling) and ``item residue --add``
are refused, writing nothing and exiting 1 with the verdict, when the text
names a decision, requirement, ui or rule need id (``DEC_``, ``REQ_``, ``UI_`` or
``RULE_`` by default) that the recorded build of the tree, or else the last
build recorded, does not hold, or when no build is recorded at all:
``items.decisions_linked``. While the project migrates the write goes through
and the verdict is printed on stderr as a warning. ``item transition --force --reason`` passes it, the recorded route.

``item show`` prints the history, one row per line, with its reason, ``forced``,
the ruling and the evidence commit (on a row that names a commit with no
ruling too, IDEA_052), and marks a row recorded on a ruling
rather than walked — which is what tells a ruled close apart from a
``not_reproducible`` one. A field row (``item set``) prints as ``<field>: <was>
-> <now>``, an absent value as ``(unset)``, with its reason, date and commit.

**Built (:need:`ADR-036 <DEC_ADR_036>` increment 1, :need:`DEC_ADR_036_D4`).**
With ``items.commit_on_write`` on, ``item new``, ``transition``, ``set`` and
``residue`` run in the main checkout commit the items store's changed paths
alone as they write, ``Backlog: <verb> <id>``, under ``locks/items.lock``. A
commit that is refused is printed on stderr as ``backlog not committed:
<reason>`` and the command exits as the write did; the next write's commit
takes the paths again. In a session worktree they commit nothing.

**Built (IDEA_051, :need:`DEC_ADR_023`).** ``item set`` changes the fields an
item was filed with, which before it only a hand edit of the store could:
``affects``, ``severity``, ``priority``, ``batch`` and the rest. Its shape and
refusals are in the synopsis above. The text it adds, the new values and the
reason, is asked of ``items.decisions_linked`` as ``item new``'s fields are,
and a blocking verdict refuses the write with exit 1; there is no ``--force``.
``--evidence`` is resolved as ``item transition``'s is (:need:`DEC_ADR_022_D1`)
and recorded on every row; ``--ruling`` is not offered, since a field change
has no route to buy. A ``--field`` to the value already held and an ``--add``
of a value already listed change nothing; a command that changes nothing
writes nothing, prints ``nothing changed`` and exits 0. The command writes the
items store alone, through the backend, so ``items.exempt`` covers it as it
covers ``new`` and ``transition``. ``--json`` carries the item and
``changed``, the rows written. Each row is ``field``, ``was``, ``now``,
``reason``, ``date`` and, when given, ``evidence``, with no ``from`` and ``to``
(:need:`DEC_ADR_023_D2`; state_model.md, "Domain: work item").

The queue
---------

.. comp:: The queue commands
   :id: COMP_CMD_QUEUE
   :part_of: COMP_CLI_MAIN

   The command group for ``invariant queue``: add, list, remove, move, and
   since increment 5 link and mirror (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`, :need:`DEC_ADR_027_D44`,
   :need:`DEC_ADR_027_D48`), and since ADR-032 increment 6 render, the plan
   page (:need:`DEC_ADR_032_I6`). Since ADR-031 increment 3 a session's
   ``queue add`` is placed by rank and takes ``--priority`` and ``--tier``
   (:need:`DEC_ADR_031_D10`, :need:`DEC_ADR_031_I3`). Since ADR-027
   increment 7 an entry names what it waits on, ``add --waits-on`` and
   ``wait-on`` (ruling 22, :need:`DEC_ADR_027_D67`,
   :need:`DEC_ADR_027_D69`). Since ADR-027 increment 8 (ruling 23, BUG_162)
   ``done`` closes an entry by the user's ruling, ``remove --retry-of`` and
   ``add --retry-of`` find and link a retry from its failed entry, and
   ``list`` says "retry of" and "triage of" (:need:`DEC_ADR_027_D76`,
   :need:`DEC_ADR_027_D77`); each command's contract is in this section.
   Since ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D23`,
   :need:`DEC_ADR_037_D24`) an entry names the model it runs on, ``add
   --model``, and ``model`` switches a queued entry's; an entry at or above
   the user's minimum model is written only once the user signs it on the
   oracle page. Since ADR-027 ruling 25 (BUG_194, :need:`DEC_ADR_027_D80`,
   :need:`DEC_ADR_027_D81`) every write that would close a loop of waits,
   carried-by links and retries is refused naming it, and ``list`` flags a
   loop already standing. Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`)
   ``accept`` turns a proposed entry into an ordinary one where it stands:
   the oracle page's Add to queue….


::

   invariant queue add REF [--brief "<line>"] [--at N] [--priority high|medium|low] [--tier N] [--propose] [--serves ITEM] [--increment REF] [--waits-on REF]... [--retry-of Q<n>] [--model MODEL] [--by NAME] [--project <name|key|root>] [--id <id>] [--json]
       Put work on the project's queue: a session's entry by rank, a user's
       at the end, or either at position N (counting from 1). REF is a work item id, which must name an item in no terminal
       state of its machine, or any other one-line label (at most 200
       characters), taken as is. A REF a queued or started entry already holds
       is refused. --brief is the next session's first prompt: one line, at
       most 2000 characters. REF and --brief are vetted as a handoff note is
       and refused (exit 1) on a privacy finding. The entry's added_by is the
       session the call resolves (--id, INVARIANT_SESSION_ID, or a session the
       call proves), else `user`. --propose makes the entry one the oracle only
       offers and never starts on its own (`oracle chain start` does; ADR-027
       ruling 9). It is the user's alone: no engine path, agent or default
       brief passes it (ADR-027 ruling 24). --project queues in another registered project, matched as
       `oracle projects remove` matches, from wherever the command runs; the
       adder is then `user` when no session here can be resolved. --serves
       names the open work item the entry serves (ADR-027 ruling 18): the
       backlog mirror skips that item while the entry is queued or started.
       --increment names the decision record's increment the entry carries,
       <record id>#<increment> (ADR-031 increment 7, DEC_ADR_031_D20); any
       other shape is refused (exit 2). --waits-on names what the entry waits
       on (ADR-027 ruling 22, DEC_ADR_027_D63, D67): an entry id (Q<n>) or a
       work item id, repeatable and each comma-separated, a range such as
       Q215-Q219 expanded to the entries the queue holds between the two
       (printed). An entry whose ref is a work item is stored as that item
       (said). Refused (exit 2), writing nothing: an entry the queue does not
       hold (a range endpoint too), a work item id that names no item, any
       other text, and a dependency that can already never finish (a failed
       entry with no retry left, a dropped, wont_fix or not_reproducible
       item). A dependency already finished is accepted and said. The chain
       passes the entry over until every dependency is finished.
       --retry-of Q<n> adds a retry of failed entry Q<n> (ADR-027 ruling 23,
       DEC_ADR_027_D77), checked under the queue's lock: refused (exit 2),
       writing nothing, unless Q<n> is failed, its ref is REF, and no queued
       or started retry of that work is on the queue. The entry's retry_of is
       the first entry of the work (Q<n>'s own retry_of, else Q<n>), as the
       chain's retry stores it, so a triage brief and a wait find it; with no
       --brief it takes Q<n>'s brief, with no --waits-on its waits, and its
       mode; with no --model, its model (never its signature).
       --model names the model the entry's window runs on, one word of the
       host's own text (ADR-037 rulings 16 to 19, DEC_ADR_037_D22,
       DEC_ADR_037_D23); with none the window takes host.window_model as
       before. A model that is blank, holds a space or starts with '-', or
       one the forbidden-model list holds, is refused (exit 2). The model
       line is the user config's signing.minimum_model on its
       signing.model_ladder, each else the host adapter's (Claude Code:
       fable on haiku < sonnet < opus < fable); a model is placed on the
       ladder as a forbidden model is matched, ignoring case, and one on no
       rung counts as at or above the minimum. An entry at or above the line
       needs the user's signature, at a terminal too: every check that
       writes nothing runs first, then the add files a signing request (the
       command "queue add", the shown lines, "Add this entry on <model>?",
       the add's own arguments as the payload), announces it and waits up to
       signing.wait_minutes, as a ruling's signed route does (DEC_ADR_037_D1;
       --by names the signer, else the only one). Signed, the entry is
       written with its model and signed: {by, request, record}, and is an
       ordinary entry from then on. Refused, exit 1, nothing written: no
       signer registered (naming guidelines signer list), not signed in the
       wait ("not signed yet", naming the request: run the same command
       again once it is signed), a signature that does not verify, several
       signers and no --by; under --json {"written": false, "refused",
       "request", "signed": null}. Declined on the oracle page (ADR-037
       rulings 28 and 31, DEC_ADR_037_D31): exit 1, nothing written,
       refused "declined" with declined: {note}, its text "declined on the
       oracle page: <note>. Nothing was written."; the same command
       answers so again at once until the request expires (24 h). Adding
       the entry with no --model, on the default model, is the queuing
       session's own next step. A model below the line needs nothing.
       A session's entry with no --at is placed by rank (ADR-031 ruling 9,
       DEC_ADR_031_D10, DEC_ADR_031_I3): before the first queued ranked entry
       (added_by `backlog`, or placed by rank) that ranks after it by
       core/queue.rank_key, else at the end; hand-queued, the oracle's and
       started, done or failed entries are never moved or ranked against. A
       work item ranks by its tier, priority and id in the main checkout's
       backlog (or the store); one the main checkout does not hold yet ranks
       by --tier and --priority, else last. A free label from a session must
       name --priority (refused, exit 2, without it, --at or not) and ranks as
       an item of that priority, its tier --tier, else its --serves item's,
       else none (after every tiered item); a label ties with nothing and
       goes behind the entries of its own tier and priority. The entry
       keeps `rank: {tier, priority}` and `placed: rank`, and the mirror
       places later items around it. --at from a session places exactly
       (a hand-placed entry, its rank kept). A user's add (no session)
       appends; --priority or --tier there is refused (exit 2). The text
       says how the entry was placed, and the lines --waits-on's check said
       (a range expanded, an entry stored as its item, a dependency finished
       already). Every refusal writes nothing. JSON: {"entry", "told",
       "path", "next", "entries"}.
   invariant queue list [--project <name|key|root>] [--json]
       The queue, in order: position, id, state, ref, who added it, and the
       brief; a proposed entry is marked [proposed], and one serving an item
       (serves ITEM), one a session placed by rank (by rank), one that
       waits (waits on Q215, IDEA_081: every id stored), a retry (retry of
       Q<n>) and a triage (triage of Q<n>). JSON:
       {"path", "next", "entries": [{"id", "ref", "added_by", "state",
       "brief", "session", "reason", "mode", "triage_of", "retry_of",
       "serves", "blind", "rank", "placed", "increment", "waits_on",
       "resumes", "model", "signed"}]}, an unset key
       left out; an entry naming an increment shows (increment REF), and a
       session's continuation (resumes <session>) (ADR-038 increment 1); an
       entry in a loop of waits standing on the queue is marked [in a loop],
       and the list ends with one "error: a loop holds Q1, Q2, Q3: Q1 → Q2
       carried by Q3 → Q1; drop Q1's wait on Q2: invariant queue wait-on Q1
       --clear" line per loop; JSON adds "loops": [{"entries", "loop",
       "drop", "command"}] (ADR-027 ruling 25, DEC_ADR_027_D81); still exit 0; an
       entry naming a model (model MODEL), with ", signed by NAME" when it
       carries a signature (ADR-037 increment 7).
   invariant queue remove (ID | --retry-of Q<n>) [--if-queued-at N] [--json]
       Take entry ID (Q<n>) off the queue; its id is never issued again.
       --retry-of Q<n> names the entry by the failed one it retries (ADR-027
       ruling 23, DEC_ADR_027_D77): the newest queued or started retry of
       Q<n>'s work minted after it, refused (exit 2) when there is none; the
       triage brief names this form, so it survives any edit of the queue.
       ID and --retry-of are exclusive.
       --if-queued-at N refuses (exit 2), writing nothing, unless the entry is
       still queued at position N, checked under the queue's lock: the phone's
       confirmed remove (ADR-027 increment 3, DEC_ADR_027_D33). An entry a
       queued entry waits on is refused (exit 2), naming the waiters
       (DEC_ADR_027_D67): clear their waits with `queue wait-on` first.
       JSON: {"removed", "path", "next", "entries"}.
   invariant queue accept ID [--if-queued-at N] [--json]
       Built (ADR-043 increment 5, ruling 6, DEC_ADR_043_D9,
       DEC_ADR_043_I5). Turn queued entry ID, of the propose mode (add
       --propose), into an ordinary entry where it stands: its mode is
       cleared, and its position, brief, waits, serves, model and the model's
       signature are kept. The chain then runs it in its turn. Refused (exit
       2), writing nothing: an entry the queue does not hold, one that is not
       queued, one of no propose mode ("ID is not a proposal"), and with
       --if-queued-at N one no longer queued at position N, checked under the
       queue's lock: the phone's confirmed Add to queue…. The plan page is
       rendered again and the write committed as every edit's. JSON:
       {"accepted", "path", "next", "entries"}.
   invariant queue prune --triage [--project <name|key|root>] [--json]
       Built (ADR-038 increment 1, ruling 5, DEC_ADR_038_D3). The user's
       one-time cleanup of the triage entries ruling 9 queued: every entry
       with triage_of set, in any state, is removed, its id never issued
       again; one a queued entry waits on is kept and named. Nothing runs
       it on its own. --triage is required: it is the only kind pruned.
       Exit 0, "nothing to prune" when there is none. JSON: {"removed":
       [{"entry", "ref"}], "kept": [{"entry", "ref", "waiters"}], "path",
       "next", "entries"}.
   invariant queue done ID --reason "<ruling>" [--project <name|key|root>] [--json]
       Close queued or started entry ID as done by the user's ruling
       (ADR-027 ruling 23, DEC_ADR_027_D76): its reason is "done by the
       user's ruling: <ruling>" (one line, vetted as a brief is). No failed
       mark, no triage and no retry. A started entry the oracle's chain
       follows also leaves the chain ledger: the start is recorded done with
       the ruling and its session is released (it no longer holds the
       project); its window is left open. Refused (exit 2), writing nothing,
       for an entry already done or failed, or one the queue does not hold.
       JSON: {"done", "dropped", "path", "next", "entries"}, "dropped" the
       chain start let go, or null.
   invariant queue move ID --to N [--if-queued-at P] [--json]
       Put entry ID at position N, counting from 1. --if-queued-at P refuses
       (exit 2), writing nothing, unless the entry is still queued at
       position P. JSON: {"path", "next", "entries"}.
   invariant queue increment ID (REF | --clear) [--json]
       Built (ADR-031 increment 7, DEC_ADR_031_D20). Say which decision
       record's increment entry ID carries, as <record id>#<increment> (for
       example DEC_ADR_035#2), or --clear it; naming both, or neither, or a
       reference of another shape, is refused (exit 2).
       `docs.increments_carried` reads it. JSON: {"entry"}.
   invariant queue model ID (MODEL | --clear) [--by NAME] [--json]
       Built (ADR-037 increment 7, ruling 20, DEC_ADR_037_D24). Switch
       queued entry ID to MODEL, or --clear it to the default window model;
       naming both, or neither, an entry that is not queued, or a model
       --model refuses, is refused (exit 2) with nothing written. At or
       above the model line the switch is signed exactly as queue add
       --model is (the command "queue model", "Run ID on MODEL?", the
       payload {entry, ref, brief, model}), with the same exits, a decline
       on the oracle page included; signed, the entry's model and signed are
       replaced. Below the line, or --clear, it
       is written at once and any signature the entry carried is dropped.
       JSON: {"entry"}.
   invariant queue wait-on ID (REF... | --clear) [--json]
       Built (ADR-027 increment 7, DEC_ADR_027_D67). Replace what queued
       entry ID waits on with REF... (each as --waits-on takes them), or
       --clear it; naming both, or neither, an entry that is not queued, and
       every refusal of --waits-on, plus the entry itself and any cycle
       through the entries' waits, is refused (exit 2) with nothing written.
       Since ADR-027 ruling 25 (DEC_ADR_027_D79, D80) a cycle counts a done
       entry's carriers and a failed entry's retry as links, and the refusal
       names the loop ("Q3 → Q1 → Q2 carried by Q3") and the wait to drop;
       `queue add --waits-on` and `--retry-of` refuse a loop the same way.
       Prints what it now waits on, each with its standing, and what the
       check said. JSON: {"entry", "told"}.
   invariant queue link ID (ITEM | --clear) [--json]
       Say which open work item entry ID serves, or --clear it; naming both,
       or neither, is refused (exit 2). A label such as "ADR-029 inc 1"
       serving IDEA_060 keeps the mirror from queueing that idea while the
       label is live (ADR-027 ruling 18, DEC_ADR_027_D48). JSON: {"entry"}.
   invariant queue mirror [--project <name|key|root>] [--json]
       Mirror the backlog onto the queue now, as the oracle's chain step does
       on its own once a minute while a project is idle (ADR-027 ruling 18,
       DEC_ADR_027_D44 to D47): every open item in a mirrored state goes on
       the queue once, added_by `backlog`, by backlog rank among the mirrored
       entries and those a session placed by rank (ADR-031 D10); a queued
       mirrored entry leaves when its item closes or
       another live entry serves it, unless a queued entry waits on it by
       its id (DEC_ADR_027_D67). It reads the main checkout's backlog.
       Exit 0; "oracle.chain.mirror is off" when it is; a mirrored state the
       machine does not have is refused (exit 2). JSON: {"off", "added":
       [{"entry", "ref"}], "removed": [{"entry", "ref"}]}.
   invariant queue render [--project <name|key|root>] [--json]
       Render the plan page (ADR-032 D11, DEC_ADR_032_I6): `plan.rst` in the
       docs project's source directory, read in the main checkout beside the
       queue (the store's, where the docs and the queue are both kept
       there), or, for a queue in an in-repo project's data store, `plan.rst`
       beside the queue file in that store, its linked items plain text
       (DEC_ADR_035_D8), committed there with the queue. The page is the queue in order (position, entry, ref, kind,
       linked item as a :need: reference where it is a need in the docs
       project, else plain text, and status) under the managed marker and
       the queue's digest, then each live session's deliverable plan as of
       today's date. Written under the queue's lock. Prints "<path>: new",
       "current" (not written), "stale" or "edited" (written over the hand
       edit). With no page home, "no plan page: <reason>", exit 0. A file
       there without the marker, or a privacy finding in the text, is
       refused (exit 2) with nothing written. Every other queue command
       above, and the chain's writes, render the page again after their
       edit, under the same lock; a refusal there never fails the edit and
       is printed on stderr ("plan page not rendered: <reason>").
       `docs.plan_current` (warn in every profile; `invariant check`)
       fails when the page's queue digest is not the record's. JSON:
       {"path", "status", "written"}, or {"path": null, "reason"}.

The queue is one JSON file at ``paths.queue`` (``docs/queue.json``), where
``records.queue`` places it, which follows ``records.backlog`` unless set
(manifest.md, "Records and their locations"). A repository queue is read and
written in the main checkout whatever worktree the command runs in, so it is
committed from there. Each edit holds the state root's ``locks/queue.lock`` and replaces the file atomically.
Increment 1 wrote ``queued`` only. Since increment 2 the watcher's chain step
writes ``started`` (with the session once bound), ``done`` and ``failed``, and
until ADR-038 increment 1 queued a failure's triage and retry (ADR-027 ruling
9; since then a failure is only marked, :need:`DEC_ADR_038_D3`); since
ADR-038 a finished session's hand-over writes ``started`` and ``failed``, and
a continuation's entry (``resumes``), through the same domain. The chain's
writes go always through the
CLI's ``ChainHands`` over ``domains/queue``: the oracle writes no record
(:need:`DEC_ADR_027_D18`). A repository queue's writes land in the main
checkout, and the reviewer's memory/config sync commits them
(:need:`DEC_ADR_027_D22`). Since increment 5 the step also mirrors the backlog
(``ChainHands.mirror``) and routes a reproduce-first session's verdict
(``ChainHands.reproduced``), through the same hands. Since ADR-032 increment
6 each of those writes renders the plan page beside the queue again, so the
reviewer's memory/config sync commits the page with ``paths.queue``
(:need:`DEC_ADR_032_I6`).

**A queue in a data store** (:need:`DEC_ADR_035`, increment 2,
:need:`DEC_ADR_035_I2`). An in-repo project may keep its queue in a data
store (``records.queue: store``, the store found through the user level,
:need:`DEC_ADR_035_I1`). There, ``paths.queue`` is joined onto the store's
main checkout, and every queue write above, the chain's through
``ChainHands`` and the landing's page render included, is committed in that
checkout, still under ``locks/queue.lock``: exactly the queue file and its
plan page, staged by pathspec (``core/stores.commit_paths``), never with
``--no-verify``, so the store's own hooks screen each commit. The message is
one line, ``Queue: <verb> <entry id>[, <entry id>...]`` (``Queue: add Q12``,
``Queue: mark Q9 done``, ``Queue: mirror Q13, Q14``, ``Queue: render``),
with no clock time, path or brief. The record is written before the commit
runs, so a commit that fails (a hook's refusal, git refusing) never fails
the edit: it is printed on stderr as "queue not committed: <reason>" and
the next write's commit takes the paths again. The plan page is
``plan.rst`` in the queue file's own directory, beside it in the store; it
belongs to no docs project, so ``docs.format`` is not asked and every
linked item is plain text. Nothing is written or committed on the
repository's base branch, so the reviewer's memory/config sync finds no
queue paths. The queue's path is resolved after the lock is taken, so a
writer that waited while the queue changed home writes to the new one. A
project whose configuration lives in a store, and a repository queue, are
not committed by the queue: their writes are as above.

A clone with no data store loads (:need:`DEC_ADR_035_D12`), and the queue is
unavailable there: every queue command exits 2 with "queue not on this
machine: <reason>; link the store's folder with 'invariant store link
<path>'", the chain's writes are refused the same way, ``docs.plan_current``,
``session.brief_accounted`` and ``docs.increments_carried`` are N/A naming
why, and the oracle's chain view shows the same line. Nothing falls back to
the repository's ``paths.queue``.

Memory
------

.. comp:: The memory commands
   :id: COMP_CMD_MEMORY
   :part_of: COMP_CLI_MAIN

   The command group for the memory directory's checks and index; each
   command's contract is in this section.


::

   invariant memory check           Validate schema, links, index currency, dupes,
                                    privacy. Exit 1 on any failure.
   invariant memory write <name> --type <t> --description <d> [--body-file <f>]
   invariant memory index           Regenerate the index from the directory.
   invariant memory dedup           Report candidate duplicate pairs.
   invariant memory link-check      Report dead [[links]].

Stats
-----

.. comp:: The stats commands
   :id: COMP_CMD_STATS
   :part_of: COMP_CLI_MAIN

   The command group for what a session took and what it cost; each command's
   contract is in this section.


What a session took and what it cost. Measurement is **scripted** — parsing
and arithmetic, no model in the loop — because a measurement that varies
between runs is not a measurement. See ADR-002.

::

   invariant stats refresh [--force]
       Rebuild the raw store from the host's own transcripts. A record whose
       source watermark has not moved is left alone; --force re-parses anyway.
       The JOIN to an invariant session is re-run either way, because a session
       can be named, bound or advanced without its transcript changing.

   invariant stats report [--write]
       Render the report. Without --write it goes to stdout and nothing is
       written. With it, the artifact lands in paths.reports, carrying a
       fingerprint of the store it was rendered from — which is what `stats
       check` compares against, and why stdout-only was rejected: the staleness
       contract needs an anchor.

   invariant stats show <session>
       <session> is a selector, not a spelling: the host session id, the
       invariant session's id, its full name, its bare task name, or a prefix of
       the name — the same ladder `session resume` takes, because it is the same
       question asked of a record that outlives the session. A selector matching
       several records REFUSES and lists them by full name; it never takes the
       first hit, which would render one session's telemetry under another's
       name. The listing names no host session identifier, for the reason
       `check` names none.

       One session in full, including its per-state breakdown. A session with no
       breakdown says so explicitly and says WHY: recorded before per-state
       attribution existed, no pipeline state left yet, no pipeline at all, no
       invariant session joined to the record, or the reason itself never
       recorded — five facts, five sentences. Never a zero and never a blank: a
       blank invites the reader to conclude the work was free, and a cause that
       is not the real one invites them to stop asking. The unjoined case is the
       one that most tempts an over-claim: nothing in such a record can
       distinguish "ran before the instrumentation" from "ran after and was never
       joined", so it names the absent join and stops there (BUG_024). A state whose two watermarks cannot be subtracted — the counter
       changed under a rebind, the reading went backwards, or it did not move —
       renders as unattributable, with the reason, and never as a figure.

   invariant stats archive <session>
       Promote a record to permanent. The raw store is a cache only while the
       host's transcripts survive; once they are pruned it is the only copy, and
       this is where the user decides what outlives the host's retention.

   invariant stats check
       Staleness against the source, host sessions not yet ingested, records that
       are now the only copy and are not archived, models missing from the price
       table, and whether the rendered report matches the store. Exit 1 on any.
       Problems are named by the invariant session's name or counted, never by a
       host session identifier: this output gets pasted into commits, and the
       repair is the same single command whichever record is affected.

Two properties of the output are not stylistic:

- **Every currency figure is a floor**, labelled "excludes subagent spend". A
  subagent's own loop is billed and never written down, so the honest answer
  is "at least this much". The agents view reports launches, declared model
  and frequency, and no cost at all — estimating the missing share would be
  modelling stacked on modelling, producing an invented number in the same
  units as a measured one.
- **Tokens are measured, cost is modelled.** A model missing from the price
  table prices ``None``, never zero, and a session containing one reports no
  total rather than a partial one. A total that silently omits a model's spend
  is worse than no total, because it looks like a total.

Deliberately absent: any gate that regenerates the report at teardown.
Teardown is the step that must never acquire new ways to refuse.

Sweep
-----

.. comp:: The sweep commands
   :id: COMP_CMD_SWEEP
   :part_of: COMP_CLI_MAIN

   The command group for the scheduled whole-suite run (ADR-010); each
   command's contract is in this section.


The whole suite on a cadence (IDEA_032, ADR-010 D4, D9). A scheduler, CI or a
person runs it; the engine judges the evidence it leaves, not what started it.

::

   invariant sweep run [--dry-run]
       Refused before anything runs outside the main checkout, on a detached
       HEAD, or with a tracked change (untracked files do not count), with
       items.backend 'none', or with a coverage_baseline that cannot be read.
       One run of commands.coverage when coverage.meets_floor is scheduled,
       else commands.test, through the seam `pipeline coverage` uses: a run
       that executed nothing, or measured no rows, records and files nothing.
       Failing tests are read through the adapter's failing_test_ids. Against
       the last COMMITTED record on this branch (read from git, never the
       working tree): each new red is re-run alone through commands.test_one,
       its selector built by the adapter's selector_for from the template (a
       red it builds none for is kept and noted "could not be re-run alone"),
       red again files test:<id>, green alone files flaky:<id>, and more than
       20 new reds files one suite:red instead; a held file under the floor
       that was not under it last time files floor:<path>, judged by the
       floor's own non_source, coverage_exclude and baseline policy. Each is a
       bug carrying sweep_key and sweep_range (<last head>..<this head>, both
       the first 12 hex digits, as every hash the sweep writes is), and a
       key an OPEN item holds (fixed and verified count) is reported as still
       broken instead, a fixed one flagged as a regression. Recovered keys are
       reported, never closed. The first sweep on a branch is a baseline and
       files nothing. Then the record is written to paths.sweeps, scanned with
       the project's privacy patterns together with the commit message and the
       filed items, and committed with `git commit --only` over exactly those
       paths. Never pushed. No full commit hash is written anywhere, so the
       opt-in device_ids pattern passes the sweep's own output (BUG_090). A
       privacy finding or a failed commit leaves them in the working tree and
       exits 1, each finding named by its project-relative path. A lock under
       the state root refuses a
       second concurrent sweep (exit 3).

       Where the guidelines ruleset's plugins map names a plug-in, the
       removal matrix runs after the suite (ADR-033 D16, D19,
       DEC_ADR_033_I4): every plug-in's absent and locked (locked skipped
       for an essential one) and, for each plug-in another requires, its
       resolved (DEC_ADR_033_D28; none for an essential one), empty, every
       declared build profile and the
       implied all and none, each alone through commands.test_one with the
       removal selector filled, as `pipeline test --selector` spawns it. The
       record's removal field holds each run's key, mode, plug-in, profile,
       filled selector and outcome (pass, fail, or unfilled where no
       selector names it); a red run files removal:<key> like a red test,
       unless the last sweep recorded no matrix, when it is reported only
       ("red, no previous matrix"). One line counts the matrix's runs, passed,
       red and unfilled. A ruleset that does not load, a paused block or a
       commands.test_one that cannot be formed leaves removal null with a
       note.

       Where the manifest declares targets (ADR-041 D3, D4,
       DEC_ADR_041_I3), each target's build and then its integration leg
       runs after the removal matrix, each alone, bounded by the target's
       timeout. The record's builds field holds one entry per declared leg:
       target, leg, ecosystem, outcome (pass, fail, owed, or unfilled for an
       integration leg skipped after a red or owed build) and the failing
       test identities of a red integration leg. A red leg files
       build:<target> or integration:<target> like a red test, unless the
       last sweep recorded no builds, when it is reported only ("red, no
       previous matrix"). One line counts the legs by outcome, and every
       owed leg is named on its own line ("owed  build:<target>") on every
       sweep that records it; an owed leg files nothing. No leg is re-run.
       Each run's resolved command is read by its adapter (ADR-041 D6,
       DEC_ADR_041_I6): a hazard there fails a leg, and a re-run or a
       removal run carrying a hazard is not read as green; a leg whose
       template carries its target's device is not asked whether one is
       named. What the reading notes is printed as a note,
       "  note: target <t>'s <leg> leg: cannot tell whether a device is
       named" for a script runner, and kept nowhere.

       --dry-run runs and diffs, and writes no record, files nothing and
       commits nothing; it says what it would file.

   invariant sweep status [--branch <b>]
       The last sweep on the branch, its age in days, and the cadence and grace
       it is held to. With a cadence it ends with the `sweep.fresh` verdict for
       that branch, rendered as every gate renders it (`fresh` in --json), so
       `status` and the gates cannot disagree about whether the sweep is stale.

   invariant sweep show [<seq> | <record file name> | <head prefix>] [--branch <b>]
       One record, the latest by default. A head is matched by prefix either
       way, at least 7 digits, so a short name finds a record written before
       BUG_090 with a full head and a full hash finds a short one. A prefix
       matching records of more than one commit is refused with their seqs; one
       commit swept twice answers its latest record.

Freshness (``sweep.fresh``, ADR-010 D6) is not a command of its own. It is a
rule, injected beside every gate a cadence schedules, so it is reported on
each transition and ``pipeline gates`` call that carries one; ``invariant check``
evaluates it with every other unbound rule; and ``doctor`` prints a ``sweep cadence`` row naming the cadence, the scheduled gates, any ``held_paths`` and
the last sweep's age (``core.rules.sweep_cadence_summary``), informational and
never failing. It reads committed records on the session's base branch, or on
the checked-out branch with no session, so a worktree cut before the latest
sweep still sees it. It warns on no sweep, an unreadable branch, an unreadable
date, or an age past ``cadence_days + grace_days``, and, where the plugins map
names a plug-in and a removal selector is set, on a last sweep that recorded
no removal matrix (DEC_ADR_033_I4), and, where the manifest declares
``targets``, on a last sweep that recorded no ``builds`` and on each leg owed
for longer than ``cadence_days + grace_days``, naming the target, the leg and
the date it last passed or "never passed" (DEC_ADR_041_I3); the manifest
refuses it at ``block`` or ``ask``.

Guidelines
----------

.. comp:: The guidelines commands
   :id: COMP_CMD_GUIDELINES
   :part_of: COMP_CLI_MAIN

   The command group for rendering, showing and judging the guidelines ruleset
   (ADR-012); each command's contract is in this section.


The project's coding guidelines live in one YAML ruleset (ADR-012 D3). Render
and baseline write the generated-file class from Conventions, and nothing
else; a verdict writes only the pipeline's evidence, under the state root;
``show`` and ``verdicts show`` write nothing.

::

   invariant guidelines amend <rule> --file <new words> (--by <who> | --to <signer>)
                              --reason <why> [--json]
       Accepted (ADR-045 D4), not built. Put new words of a rule, its
       statement or where it applies, to the user's ruling, confirmed or
       signed as `guidelines add` is.

   invariant guidelines render [--dry-run] [--insert <block>]... [--overwrite-local]
       Write the human checklist from the ruleset, in docs.format: markdown
       gives a .md file, sphinx a .rst file. The target is guidelines.checklist,
       or with that key null, checklist.<md|rst> beside the ruleset. The
       ruleset is read from the tree in hand (the session's worktree when there
       is one), and the checklist is written into that same tree.

       Built (ADR-014 D9, increment 4c-2; DEC_ADR_014_I4C2). Under
       records.guidelines: store the ruleset and the checklist are the store's:
       read from and written into the store's main checkout (the policy tree),
       while the instruction files stay the repository's (the change tree). A
       write into a store's policy takes the path's docs-lock unit on access,
       as a host Read or Edit does, for the session the call resolves to, and
       records the span; a unit that cannot be granted refuses the whole
       render (exit 2, nothing written), naming the unit, its holder and
       `invariant docs lock`. A guessed session is granted nothing and must
       already hold the unit; with no session, the write goes only into units
       nobody holds or queues for. --dry-run takes no unit.

       The first line is a managed marker holding the digest of everything
       after it: `<!-- invariant-managed: <digest> -->` in markdown,
       `.. invariant-managed: <digest>` in rst. That marker is how a hand edit
       is seen without rendering again.

       The rendered text is privacy-scanned BEFORE anything is written, and any
       finding refuses the whole render. The finding is named by line, pattern
       and redacted match. --dry-run renders and scans in full and reports what
       it would write, and writes nothing.

       The status names what was there: new; current (still rewritten, as
       assets install rewrites a matching file); stale (rendered from an older
       ruleset); or edited (its body no longer matches its marker). Hand edits
       are replaced and named, because the ruleset is the source: the fix for
       drift is to move the change into the ruleset, then render. The file is
       never exempt from isolation, so the replaced text is still in the
       branch's diff.

       Refused (exit 1, nothing written, each naming its fix):
         - a ruleset that does not load or validate (every problem named);
         - a guidelines.checklist that names nothing inside the project, names
           the ruleset itself, or has a suffix that disagrees with docs.format;
         - a docs.format with no checklist renderer;
         - a target that session.exempt_paths or a declared store exempts from
           isolation (ruling 13);
         - an existing file at the target with no managed marker, because
           render did not write it and the text is the project's;
         - a privacy finding in the rendered text.

       Drift is reported without rendering by `guidelines.generated_current`
       (ADR-012 D3), at the landing and as a `doctor` row. It asks the same plan
       this command writes from (`core.rules.plan_render`), so it calls an
       output current exactly when --dry-run does: a checklist that is new
       (missing), stale or edited, and a block that is stale or edited, are its
       findings, each named by file with `invariant guidelines render` as the
       fix, and `--overwrite-local` for an edited block. An absent block is not
       a finding. Anything this command refuses fails the rule as well. The
       rule warns in every profile and never renders. When the ruleset has
       `always` rules and no instruction file carries the block, its detail
       says so, with the count, the files and
       `invariant guidelines render --insert guidelines/index`, and the rule
       does not fail on that alone (A5 increment 4).

       Built (ADR-018 D12, increment 4). Where the docs are a sphinx-needs
       project in the tree (`docs.format: sphinx` and a source directory), the
       render writes a third file, `<srcdir>/rules.rst`: one need per rule of
       the `rule` role's first type (`rule`, `RULE_` by default), id the prefix
       and the rule id upper-cased with every non-alphanumeric character as `_`
       (`RULE_LAYERS_ONLY_THE_CLI_IMPORTS_THE_ORACLE`), its content the
       checklist's text of the rule, with the managed marker
       `guidelines.generated_current` checks as it checks the checklist (new,
       stale, edited, and refused where a file without the marker is there).
       Two rule ids that would collide are refused at ruleset load, naming
       both. Need ids (`NEED_ID`, the starter's `needs_id_regex`) in a rule's
       `links` and `amended[].adr` render as its `decided_by`; a path link
       stays text. Under the mandate (`docs.needs.state: enforced`, which only
       `docs.format: sphinx` loads with) the checklist is rST, and a null
       `guidelines.checklist` puts it at `<srcdir>/checklist.rst`, beside
       `rules.rst`, where the starter's toctree names both. The text output
       adds a line for `rules.rst`, and `--json` a `rules` field, `{"path",
       "status", "written"}`, null with no rules page.

       Built (ADR-032 D5, increment 1a). Where the ruleset names a
       `catalogue` and the docs are a sphinx-needs project in the tree, the
       render writes a fourth file, `<srcdir>/patterns.rst`: the catalogue
       by family, one label per pattern id (so a verdict cites
       `patterns.rst#<id>`), with the managed marker
       `guidelines.generated_current` checks as it checks the rules page. The
       text output adds a line for it, and `--json` a `patterns` field of the
       `rules` field's shape, null with no catalogue or no docs project. A
       rule derived from the layer map is rendered on both pages with a
       "derived from the layer map" line.

       With no ruleset configured it reports "nothing to render" and exits 0
       (ADR-012 D3, "No ruleset, no change"). --json carries status, written,
       dry_run, path, the ruleset digest, and blocks: one entry per instruction
       file with its path, block, status and written.

       The same render rewrites the managed block in each instruction file:
       guidelines.instruction_files, or with that key null the host adapter's
       default (CLAUDE.md for claude_code; none for a host kind with no
       adapter), which the CLI supplies on the rule context, so the drift rule
       reads the same files. An empty list names no file: render writes the
       checklist and no block (BUG_161). A host default exempt from session
       isolation is refused, and the fix names instruction_files: [].
       There is one block, guidelines/index (ADR-012 DN-C): a header
       naming the ruleset, then one line per rule, the `always` rules first with
       their statements, then every other rule's id and title. It is capped at
       guidelines.injection.max_lines lines, and past the cap its last line is
       "N more: `invariant guidelines show`". Between the header and the rule
       lines, set off by an empty line on each side, sits the oversight
       paragraph (ADR-040 D2, DEC_ADR_040_D2): the engine's own text, held in
       one place (`core/guidelines.OVERSIGHT`), saying how agents are
       overseen here, the user's standing ruling on verdicts and the engine's
       checks, and that a ruling only the user gives is asked for, never
       given, by an agent. The cap never counts or cuts it. It is on by
       default; guidelines.injection.oversight: false renders the block as
       before. The block sits between two marker
       lines, and the begin marker holds the digest of the body:

         <!-- invariant:begin guidelines/index digest=<12 hex> -->
         ...
         <!-- invariant:end guidelines/index -->

       Only the text between the markers is render's. Each block's status:
         absent   no block there, and none inserted. Render never inserts one
                  unasked (`init` asks it, ADR-040 D3): --insert
                  guidelines/index appends it after the
                  project's text (creating the file if it is missing), and the
                  operator moves it where they want it. After that it is found
                  by name wherever it sits.
         new      inserted by this render.
         current  the body matches its digest and what render produces now
                  (still rewritten).
         stale    the body matches its digest but came from an older ruleset;
                  rewritten.
         edited   the body no longer matches its digest: a hand edit. Skipped
                  and named, unless --overwrite-local takes the rendered text
                  back. The same three-way rule as an installed asset ("A
                  managed file the operator has edited", above).
       A block of another name is left alone.

       Refused as well, with nothing written to any file, the checklist
       included:
         - a malformed pair (a begin with no end, an end with no begin, a nested
           or crossed pair, two blocks of one name, a line that opens like a
           marker and is not one), named by file and line;
         - an --insert naming a block render does not know;
         - an instruction file outside the project, not a .md file, exempt from
           isolation, or the same file as the ruleset or the checklist;
         - a privacy finding in a block that is about to be written, named by
           file, block and line within the block. Like the checklist's, the scan
           always runs, whatever privacy.enabled and privacy.scope say.

   invariant guidelines show [--phase <role> [--files <path>...]... [--touched]]
       Print the full checklist text from the ruleset in the tree in hand, in
       markdown whatever docs.format says, without its marker line. Writes
       nothing. This is where a capped block points. A ruleset that does not
       load is refused (exit 1); with none configured it says so and exits 0.
       --json carries the ruleset digest and the text.

       --phase prints only the rules a state with that role sees (ADR-012 D7,
       A5 increment 1), selected by core.guidelines.select: design sees design
       and always rules, review sees review, landing and always rules, landing
       and abandon see none. A state carrying none of these roles (tdd's red,
       green and refactor, chore's doing) is a build state and sees what design
       sees, so --phase design is what such a state is shown. Each rule is
       printed as the checklist prints it, under one header line naming the
       ruleset, the phases and the file scope.

       --files narrows the selection to the rules these files bring into play:
       under a rule's applies_to and not set aside by a path exception. A path
       is read against the working directory; one naming nothing inside the
       project is refused (exit 1). --touched adds the declared plus changed
       files of the session resolved from the working directory (its working
       tree, its branch's commits and its declared set; a declared file not yet
       created counts), and in a store project the store files changed since
       the session started, committed or not, spelled store-relative as the
       store's configuration spells them (DEC_ADR_014_B142). With both, the
       scope is the union. An empty scope is
       no file filter: every rule of the phases.

       --json carries phase, phases, the selected rule ids in declared order
       (rules), the ruleset digest, the files and the text. Refused, exit 1,
       writing nothing: an unknown phase, naming the four; --touched with no
       session; and --files or --touched without --phase.

       The shipped agents call it (ADR-012, "As built: A6 increment 5"):
       feature-architect asks --phase design --touched before it plans, and
       compliance-reviewer asks --phase review --touched first in its review.
       Both take the no-ruleset line, "no guidelines ruleset configured;
       nothing to show", as the signal to fall back to the checklist under
       paths.docs, so its wording is pinned by a test.

   invariant guidelines baseline (--record [--rule <id>]... | --prune) [--dry-run]
       Write the ratchet baseline guidelines.baseline names (ADR-012 D6, A3
       increment 5), into the tree in hand: under records.guidelines: store,
       the store's main checkout, with the entries still naming the
       repository's files and the write admitted by the docs lock as render's
       is (ADR-014 increment 4c-2). One entry per line,

         rule-id  path  fingerprint  count

       sorted by path, rule and fingerprint under one header comment, with no
       managed marker. The path is everything between the rule id and the last
       two fields, so a path with spaces still parses.

       --record scans every file the index tracks under each pattern and
       imports boundary rule's applies_to (a fitness boundary rule is never
       baselined: its test keeps its own ratchet, ADR-032 D3), with the evaluator
       guidelines.mechanical_clean uses, and records each (rule, path,
       fingerprint) it finds with how many times. A staged new file counts; an
       untracked one does not. With --rule (repeatable) it replaces only those
       rules' entries and keeps every other rule's, so the existing file must
       then read in full; an entry whose rule is gone from the ruleset, or is
       no longer pattern or boundary, is dropped and named. Without --rule the
       file is replaced whatever it held. It creates a configured file that
       does not exist yet. Admission of the entries it adds is
       guidelines.baseline_only_shrinks' question (A3 increment 6), not this
       command's.

       --prune recomputes the files the change touched and only ever shrinks.
       An entry whose file the change renamed (git's detection from the merge
       base, DN-7) moves to the new path first, merging with one already
       recorded there. Then it lowers a count to what the file still holds, and
       drops an entry whose
       count reaches zero, whose file was deleted, whose rule is gone or no
       longer pattern or boundary, or whose rule no longer applies to its file.
       It never adds an entry and never raises a count. Each lowered, dropped
       or moved entry is named with its reason.

       Refused (exit 1, nothing written, each naming its fix):
         - guidelines.baseline null (DN-1: --record refuses until it names a
           path), or a path naming nothing inside the project;
         - a target that is the ruleset, the checklist, an instruction file or
           a registry the ruleset names, or that isolation exempts (ruling 13);
         - --rule naming no guideline, or a rule that is not pattern or
           boundary (a cochange finding has no fingerprint, DN-4) or is a
           fitness boundary; --rule with --prune;
         - a scan with an unanswerable file: a record of part of the tree is no
           record, and a prune cannot say what such a file still holds;
         - --prune with no file, a file that does not parse, or a changed set
           that cannot be established; --prune when an entry's file is gone,
           a base is recorded, and git cannot say which files the change
           renamed; --record --rule with a file that does not parse;
         - a privacy finding in the text, scanned whatever privacy.enabled and
           privacy.scope say, as render's is.

       --dry-run plans, scans and reports, and writes nothing. With no ruleset
       configured it reports "nothing to record" (or prune) and exits 0. --json
       carries mode, status (new, current or changed), written, dry_run, path,
       the ruleset digest, entries (how many the file holds after), and
       changes: each {rule, path, fingerprint, before, after, reason,
       moved_to}, after 0 for a dropped entry, moved_to the new path for a
       moved one and null otherwise.

       The gates read the file in full or not at all: a line with fewer than
       four fields, a bad fingerprint, a count that is not a positive integer,
       a duplicate, a path outside the project, a rule the ruleset lacks, and a
       rule that is not pattern or boundary each fail guidelines.mechanical_clean
       rather than yield a smaller record.

   invariant guidelines except <rule-id> <path> [--fingerprint <fp>] (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 D7, increment 2; DEC_ADR_032_I2). Record the user's
       exception to a guideline: an entry under the rule's `exceptions`
       (for a rule derived from the layer map, under its layer's in the
       map), {path, reason, fingerprint, ruled: {by, date: today, reason}}.
       <path> is a project-relative path or glob; --fingerprint (twelve hex,
       as `check guidelines.mechanical_clean` prints it) excuses one finding
       instead of the whole file. It shows the ruleset, the rule and the
       entry, and asks "Record this exception? [y/N]" at a terminal; with no
       terminal on stdin, or under --json, it refuses, writing nothing and
       exiting 1, as `rules loosen` does: an exception an agent could write
       is the agent ruling for the user. There is no --yes. An agent that
       would except a finding proposes this line in its report instead.

       The entry is written into the ruleset in place, every other line
       kept, under the docs lock as `render`'s writes are, and only when the
       result reads back as exactly the ruleset plus the entry and still
       validates; otherwise nothing is written and the entry is printed to
       add by hand. A ruleset changed while the question was asked is not
       written over. Refused, exit 2, naming the fix: no ruleset configured
       or one that does not load, a rule id the ruleset lacks, an engine
       guideline (its rule is overridden instead), a path that is not
       project-relative, a malformed fingerprint, and an exception the rule
       already carries.

   invariant guidelines loosen <rule-id | layers> --level warn|off (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 D7, increment 2; ruling 13). Lower a guideline and
       record the user's ruling on it: `severity: warn` or `severity: off`
       and `ruled: {by, date: today, reason}` on the rule, replacing an older
       ruling. `off` pauses the rule: it stays in the ruleset, no gate
       evaluates it, no verdict is owed on it, `guidelines show` and the
       generated pages leave it out, and its baseline entries are kept for
       when it is raised again. `layers` lowers the layer map, whose severity
       every derived rule takes; a derived rule's id is refused naming that
       route. The same terminal confirmation, in-place write and refusals as
       `except`, and refused too: a rule already at or below the level asked
       for (raising needs nothing). A version-1 ruleset refuses `off`.
       The severity is --level (ADR-040 ruling 12, DEC_ADR_040_D4), so --to
       names the signer asked on the signed route, as on every ruling
       command. No alias keeps the old spelling: without --level, `--to warn`
       or `--to off` is refused, exit 2, nothing written, "the severity
       loosen lowers to is --level warn; --to names the signer asked on the
       signing route"; no --level at all is refused, exit 2, "--level is
       required: warn, or off to pause the rule".

   invariant guidelines retire <rule-id> (--by <who> | --to <signer>) --reason <why>
       Built (ADR-032 ruling 13, increment 2). Take a declared rule out of the
       ruleset for good: its lines are removed and `{id, ruled: {by, date:
       today, reason}}` is appended to the version-2 top-level `retired`
       list, the ruling guidelines.user_rules_ruled reads for the removal;
       `guidelines adopt` never adds a retired id back. The same terminal
       confirmation, in-place write and refusals as `except`; a derived
       rule's id is refused naming `loosen layers --level off`.

   invariant guidelines plugins essential <plugin-id> --reason <why> (--by <who> | --to <signer>)
       Built (ADR-033 D21, increment 5; DEC_ADR_033_I5). Mark a plug-in of
       the plugins map essential: its map entry's essential: {reason, ruled:
       {by, date: today, reason}}, the one --reason serving both, replacing
       an older one. An essential plug-in is enabled in every build profile
       (a profile only resolving it is refused, DEC_ADR_033_D27), carries no
       entitlement and owes no locked or resolved run; it still owes absent
       and empty.
       The same terminal confirmation ("Mark this plug-in essential?"),
       in-place write, read-back and docs lock as `except`; with no terminal,
       or under --json, it refuses and writes nothing (exit 1). There is no
       --yes. Refused, exit 2, naming the fix: no ruleset or one that does
       not load, no plugins block, a plug-in the map lacks, a plug-in with
       entitlements, the same reason it already carries, and a result that
       does not validate (a build profile leaving the plug-in out is named).

   invariant guidelines plugins approve <plugin-id> (--by <who> | --to <signer>) --reason <why>
       Built (ADR-033 D23, increment 5; DEC_ADR_033_I5). Approve an external
       plug-in's capabilities: its map entry's approved: {capabilities,
       ruled: {by, date: today, reason}}, the capabilities those the entry
       declares as they stand, replacing an older approval. Widening the
       entry's capabilities later voids it: plugins.<id>.approved names each
       capability not approved until the user runs this again. The same
       terminal confirmation ("Approve these capabilities?"), write and
       refusals as `essential`, and refused too: an in-repo plug-in (an
       approval belongs to an external one) and an approval already covering
       exactly the declared capabilities.

   invariant guidelines add <file> (--by <who> | --to <signer>) --reason <why> [--dry-run]
       Built (ADR-043 D3, increment 1; DEC_ADR_043_I1). Record the user's
       ruling that adds rules of the project's own. <file> (read against
       the working directory) is YAML in the ruleset's own shape: `rules`,
       one or more, and optionally `sections`, the new sections they name.
       Each section is appended to the ruleset's `sections` and each rule to
       its `rules`, the file's lines copied as written and re-indented to
       the list's own indent, every rule given `ruled: {by, date: today,
       reason}` as its last key (with `signed: <record id>` when signed).
       Every other byte of the ruleset is kept; the result must read back
       as exactly the ruleset plus the additions and validate against the
       rule registry, or nothing is written and the entry is printed to add
       by hand, as for `except`. It shows the ruleset, what it adds and the
       entry written, and asks "Add these rules? [y/N]" at a terminal; with
       no terminal, or under --json, it takes the signed route below. The
       plan carries the entry in full and not the file's path, so the user
       signs exactly the text that lands, and the same file over the same
       ruleset on the same day is the same plan, found again by a rerun.
       --dry-run prints the plan anywhere, files no request and writes
       nothing; --json carries file, entry, written, signed (and dry_run).

       Refused, exit 2, nothing written, each naming its fix: no ruleset
       configured or one that does not load; a file that cannot be read, is
       not a YAML mapping, holds a key other than sections and rules, or
       names no rule; an item with no id, or an id twice in the file; a
       rule id the ruleset holds (declared, paused or derived) or retired;
       a section id it holds; a rule carrying ruled, origin or exceptions;
       a sections or rules list written inline; a result that does not
       validate. Each added rule's ruled names the signed record, so
       guidelines.user_rules_ruled re-verifies every one at the landing, as
       it does every signed ruling a change adds.

   invariant guidelines adopt [--layer <id>=<glob>]... [--update <id>]... [--to <signer>] [--dry-run]
       Built (ADR-032 D8, increment 2). Copy invariant's default guidelines
       into this project. With no ruleset configured it writes the default
       set at the docs project's guidelines folder (ADR-020 D10), the
       catalogue beside it, sets guidelines.ruleset and, where unset,
       guidelines.baseline (baseline.txt beside the ruleset) at the
       project's own level, records the baseline, and renders. With one it
       adds each default rule, section and the layer block the ruleset
       lacks, never one it retired, and rewrites nothing the project wrote (the merge of ADR-032
       increment 1b), records the baseline for each pattern or boundary rule
       it added (`baseline --record --rule`), and renders.

       --layer fills a layer's paths in a map it adds (repeatable; a layer
       id the defaults name); without it the map stays empty and the run
       says so. Refused where the ruleset maps its layers already.

       It lists each default the ruleset holds with an origin: current;
       updatable (the copy is as it was copied, and the shipped rule, filled
       for this project, moved); or diverged (the project changed its copy,
       which is left). --update <id> (repeatable) replaces an updatable rule
       with the shipped one; any other is refused. The layer map is listed
       and never replaced: it holds the project's paths.

       ADR-033 increment 1 (DEC_ADR_033_I1): the default set is version 3
       and carries the plugins block, empty, and the judgement rule
       plugins.features-are-plugins. adopt adds the block (before rules,
       after the layer block) and the rule where absent, raising the
       version to 3, and never rewrites a present block; the plan says "the
       plugins block added" and that its map names no plug-in yet. The
       block is listed as `plugins` (current while untouched, diverged once
       filled) and never replaced. --json's added carries plugins.

       ADR-041 increment 6 (DEC_ADR_041_I6): the default set takes in the
       ecosystem sets of the project's declared ecosystems. A project
       declaring dart or flutter gets the dart set: a section `dart` and
       the three marker rules, dart.suppression_added,
       dart.coverage_ignore_added and flutter_test.update_goldens, each
       blocker, owner: user, phases [review, landing], on the pattern
       kind's markers engine, origin {set: dart, version: 3}. adopt adds
       them as it adds any absent default and renders them; no baseline is
       recorded for them, since a marker finding describes the change.

       A run that would add and update nothing writes nothing and says
       "nothing to adopt", exit 0. Otherwise it prints the plan and asks
       "Adopt the defaults? [y/N]" at a terminal; with no terminal, or under
       --json, it refuses as `rules loosen` does. --dry-run prints the plan
       anywhere and writes nothing. --json carries status, ruleset, added
       (sections, rules, layers, catalogue), standings ({rule, standing}),
       updated, settings and written.

   The signed route (ADR-037 D1, increment 1)
       Every command above that confirms at a terminal (except, loosen,
       retire, plugins essential, plugins approve, add, adopt) and `override`
       naming an owner: user guideline share one helper. At a terminal, and
       not under --json, it asks exactly as described. With no terminal, or
       under --json, and no signer in the user config, it refuses exactly as
       described. With a signer registered it does not refuse: it builds the
       planned confirmation (the command, the project's identity, each file
       it writes with the SHA-256 of its text before and after, the lines
       shown, the question and the payload) and its digest, finds the open
       signing request for that digest in <invariant home>/signing/ or files
       one, pushes a new one to the phone through the oracle's notifier, and
       waits up to signing.wait_minutes (10) for the signature the oracle
       page stores, saying on stderr what it waits for. A signature is
       verified (the challenge sha256(digest|nonce|who|when), the origin and
       RP id, user presence and verification, the ECDSA P-256 signature with
       the signer's key), its nonce is spent, and the record is appended to
       signed-rulings.jsonl beside the ruleset; then the command writes, the
       ruled entry carrying `signed: <record id>` (an override grant carries
       it beside `by`; adopt has no ruled entry). Who is asked (ADR-040
       D4, DEC_ADR_040_D4, amending DEC_ADR_037_D7): on this route --to
       names the signer, else the only one; a --to naming no registered
       signer, or none with several registered, is refused, naming the
       signers. --by is refused on this route, exit 1, nothing written:
       "--by is the ruler's own name at a terminal; to ask a signer, add
       --to <signer>, or nothing when one signer is registered". The name is
       resolved before the plan, so the entry shown and signed carries the
       signer's name as its `by`. At a terminal --by is required (the person
       giving the ruling) and --to is refused, exit 2. `loosen` takes --to
       too, its severity being --level (ADR-040 ruling 12). The stderr line
       reads "waiting
       for a signature: request <id> asks <who> to sign it on the oracle
       page (up to N min)". A signature that does not verify, a spent nonce
       and a plan changed since the signature are refused, exit 1, writing
       nothing. On timeout it exits 1 naming the request ("sign it on the
       oracle page, then run the same command again"); a later run over the
       same files finds the request by its digest and uses the signature.
       --json carries `request` (the id) and `signed` (the record id, or
       null).

       Declined (ADR-037 increment 8, rulings 25 to 29, DEC_ADR_037_D29,
       DEC_ADR_037_D31). The user may decline a ruling's request on the
       oracle page, with an optional note of at most 280 characters and no
       passkey. The wait ends at its next read: exit 1, nothing written;
       --json carries refused "declined", `request`, `declined` ({note}) and
       signed null; the text is "declined on the oracle page: <note>.
       Nothing was written." The declined request is not spent, so until it
       expires (24 h) the same command over the same plan answers declined
       at once, filing and pushing nothing; a changed plan is a new
       request, and after the expiry the command files afresh.

       Signed verdicts (ADR-037 rulings 12 to 14, DEC_ADR_037_D17,
       increment 5) took this route through `guidelines verdicts propose`,
       whose request's passkey signed the verdicts the owner kept. Retired by
       ADR-040 increment 5 (DEC_ADR_040_D10, DEC_ADR_040_I5): every signing
       request is a ruling's, its challenge over the plan's digest. A
       judgement verdict is recorded with `verdicts submit` and overseen
       after the fact.

   invariant guidelines signer add <pending-id>
   invariant guidelines signer list
       Built (ADR-037 D2, increment 1). `add` turns a registration the
       oracle page filed (its "Register…" on a passkey just created) into a
       signer: it shows the name, the key id and the host name the key is
       bound to and asks "Add this signer? [y/N]", only at a terminal; with
       no terminal, or under --json, it refuses and writes nothing (exit 1).
       It writes {name, key_id, public_key, rp_id, added: today} under
       signing.signers in the user config and drops the pending
       registration. Refused, exit 2: no such pending registration, a key
       already registered, and a user config holding comments (the block is
       printed to add by hand). `list` prints each signer and each pending
       registration, anywhere; --json carries signers and pending.
       Increment 3 (DEC_ADR_037_D13): `add` also refuses a revoked key, exit
       2, naming the date it was revoked; `list` prints each revoked key
       with its date, and --json carries `revoked`. A registration under a
       name that already has a signer may instead be approved on the oracle
       page by that name's key (DEC_ADR_037_D12); the first key of a name is
       added here.

   invariant guidelines signer revoke <key-id>
       Built (ADR-037 ruling 7, DEC_ADR_037_D13, increment 3). Terminal
       only: with no terminal, or under --json, it refuses and writes nothing
       (exit 1), as `add` does. At a terminal it shows the signer's name, the
       key id, the host the key is bound to and the date it was added, says
       when it is its name's last key or the last of all (a ruling with no
       terminal is then refused, as with no signer), and asks "Revoke this
       key? [y/N]"; a decline writes nothing (exit 1). It removes the key
       from signing.signers and appends {key_id, revoked: today} to
       signing.revoked in the user config. Refused, exit 2: a key id no
       signer holds (the registered keys are named), a key already revoked
       (its date named), and a user config holding comments (the change is
       printed to make by hand). A revoked key verifies nothing: the page,
       the command's wait and the landing read keys from signing.signers
       only, and `add`, the page's approval and the user config's load
       refuse a revoked key id. A ruling it signed that has landed is not
       verified again (DEC_ADR_037_I2).

   invariant guidelines verdict <rule-id> --status pass|fail|na
       [--cite <path> <first> <last>]... [--test <selector>]...
       [--na-condition <id>] [--note "<text>"]
   invariant guidelines verdicts submit <file.json>
       Answer a judgement guideline with a cited verdict (ADR-012 D5, A4
       increment 1). The first form is one verdict; the second is a JSON list
       of D5 objects, each {rule, status, citations: [{path, lines: [first,
       last]}], tests, na_condition, note}. An object may also carry ruleset
       and a citation's blob, and each must then equal what the engine
       records. The session is resolved by working directory, and both need a
       running pipeline.

       Checked by core.rules.plan_verdicts. The guidelines.verdicts_complete
       gate (A4 increment 3) reads the same facts and checks every recorded
       verdict again with the same predicates, the review role aside. A
       verdict is accepted only when every predicate holds:
         P1  the rule is a judgement guideline; it is judged against the
             ruleset the pipeline pinned (no pin, or a null one, takes the
             tree's). With the tree moved off the pin (DEC_ADR_012_B115), a
             rule the pin lacks is judged against the tree's ruleset and its
             record carries the tree's digest, a rule the pin holds unchanged
             is judged against the pin, and a rule the change edited is
             refused naming it and both digests; when the pinned rules cannot
             be read at the base, every rule is refused, naming why.
             "Unchanged" compares the rule's statement, applies_to (with
             exclude) and check only (ADR-037 ruling 11, DEC_ADR_037_D16): a
             ruling that moved only exceptions, ruled entries, severity or
             prose keeps the pin. Each verdict recorded against the pin while
             the tree's digest is another appends {rule, pin, tree, state} to
             evidence["pin_judgements"]. The turn hook names the same rules
             a verdict is refused on (core/verdicts.refused_on_pin), or says
             every other rule is judged against the pin. A
             changed file present in the tree falls under the
             rule's applies_to outside its path exceptions (a deleted file
             does not count); the state carries the review role, and the
             rule's phases name review, landing or always.
         P2  a pass or fail rests on the evidence the rule's `evidence` names:
             citation, test, either or both. A kind it does not name is
             refused, not ignored.
         P3  each citation is spelled project-relative and names a UTF-8 text
             file the change touched, present in the tree (any touched file,
             under applies_to or not), with 1 <= first <= last <= its line
             count. For scope: diff, one cited range meets a line the change
             added (git, from the merge base to the working tree). No base,
             no merge base, or lines git cannot give: unanswerable, refused.
         P4  each test is a selector equal to an entry of `selectors` on a
             run `pipeline test` recorded in this pipeline. A full run never
             vouches for a named test. For a pass, the latest run naming it
             passed and was not read as red.
         P5  an na names one of the rule's declared conditions with
             --na-condition, and carries no citations and no tests. A claim
             is the agent's pick, recorded for audit. A mechanical condition
             is the engine's to answer: the na is accepted only when the
             engine finds it true over the change, and refused, naming the
             file and line or why it cannot answer, when it is false or
             unanswerable. An na on an `owner: user` rule is refused
             whatever condition it names (ADR-032 D7, increment 2): only the
             user excepts such a rule, and only the engine's mechanical
             conditions answer it N/A, which the gate reads on its own.
         P6  the note is at most guidelines.verdicts.note_max_chars characters
             (default 280), and the privacy scan finds nothing in it, whatever
             privacy.scope says. A note may not carry the exemption marker.
         P7  a pass or an na on a rule the user overturned is judged over a
             change that differs from the one overturned (ADR-040 ruling 13,
             DEC_ADR_040_B203): the files the change touches, by content,
             compared with the change the overturned verdict was judged over
             and with the change as it stood at the overturn. A commit, or an
             edit made and reverted, is no difference. A change that cannot
             be read is refused too. A fail is recorded, and clears nothing.
       Each record keeps the digest of the change it was judged over, as
       change, the engine's key.

       Refused (exit 1, nothing recorded): any failed predicate, named per
       entry with its fix ("entry 2 (data.tested): P2: ..."); no session, no
       running pipeline, no ruleset configured, a ruleset that does not load;
       a file that cannot be read or is not JSON, not a list, or empty; a
       shape the schema does not have (an unknown key, a line that is not an
       integer); one rule answered twice. A bulk submission with any invalid
       entry records none of them (DN-11).

       Under --json a refusal still prints a document (A4 increment 7):
       {recorded: [], refused: [{entry, rule, predicate, problem}]}, one
       object per line of the refusal, in its order. predicate is one of
       core/verdicts.PREDICATES: P1 to P7, shape for a shape problem, pipeline
       for a refusal of the whole with nothing to check against (no session,
       no running pipeline, no ruleset, a ruleset that does not load, a
       pipeline that moved), and submission for a file that cannot be read or
       is not JSON. entry counts from 1 and is null, with rule, for a problem
       of the whole; rule is null for an entry that names none. problem is the
       line the text form prints. A host, a script or the conformance harness
       reads which predicate failed from here, never from the prose. The exit
       is still 1.

       Accepted verdicts are appended to the pipeline's evidence["verdicts"]
       (state_model.md), each with its citations' blobs (the cited file's
       digest in the tree), the pinned ruleset digest, the state and surface
       "cli", the submission's token, and no clock time. Nothing is written
       into the tree. The text's first line is "recorded N verdicts (ruleset
       <digest>, state <state>, token <hex>)". --json carries recorded (the
       records), ruleset, state and token. After the records the text ends
       with the oversight paragraph's verdicts line (ADR-040 D2,
       `core/guidelines.OVERSIGHT_ON_SUBMIT`), and --json carries it as
       oversight; guidelines.injection.oversight: false leaves both out
       (oversight null).

       The token is 32 random hex digits, one per accepted submission, on
       every record it wrote (A4 increment 8). It is the engine's: an object
       naming token, like one naming agent, model, state or surface, is refused
       as an unknown key. Its only reader is the host. A host that can name the
       agent acting in the call (Claude Code's agent_type, on a subagent's
       own shell calls) reads the token out of this output after the command
       returns and stamps that agent on the records, once. A main-loop call
       is not stamped. The same stamp carries the model that agent's own
       transcript shows, when it can be read (A7.3), and a submission naming
       model is refused as an unknown key too. No gate reads the agent, the
       model or the token (ADR-012 DN-12); pipeline status --json prints them.

   invariant guidelines verdicts propose
       Retired (ADR-040 ruling 10, DEC_ADR_040_D10, increment 5,
       DEC_ADR_040_I5), with no alias or shim: the parser no longer knows
       it, so it is refused as any unknown command is (exit 2). It filed a
       review's verdicts as one signing request for the owner to sign on the
       oracle page (ADR-037 rulings 12 to 14, DEC_ADR_037_D17), the exception
       route since ruling 15 (DEC_ADR_037_D21); no template had run it since
       ADR-040 increment 1 (DEC_ADR_040_D5). Verdicts are recorded with
       `verdicts submit` above, and the user oversees them after the fact on
       the oracle page's Reviews screen (DEC_ADR_040_D8, DEC_ADR_043_D5), overturning any
       with `verdicts overturn` (DEC_ADR_040_D9). Its retirement closed
       BUG_183: no command left carries the shared --id without resolving a
       session.

   invariant guidelines verdicts show
       Show what guidelines.verdicts_complete sees over the change in hand
       (ADR-012 D5, A4 increment 4), for the session resolved by working
       directory, in any state. It writes nothing. The command and the gate
       ask one read, core.rules.read_standings, and the gate's verdict is
       core.rules.standings_verdict over that read, so the two cannot
       disagree.

       One line per judgement guideline the change owes a verdict, in ruleset
       order, led by its standing:
         current  the latest verdict still holds: "pass", or "fail at blocker"
                  or "fail at warn";
         stale    the latest verdict no longer holds, naming every predicate it
                  now fails and its fix. A cited file edited after the verdict
                  names both blobs and asks for the rule again;
         missing  no verdict;
         engine   answered by a mechanical N/A condition the engine finds true,
                  with its reason, and "the pass (or fail) recorded on it is
                  set aside" when one was;
         overturned  the user overturned a verdict on it, with the note, and
                  no pass or na over a changed change has answered that yet,
                  in this pipeline or an abandoned one before it.
       A missing, stale or failing rule a live grant passes (A4 increment 5)
       keeps its standing and adds "passed by override, granted with
       `invariant override <rule>` (reason: ...)"; it does not block. An
       overturned rule is passed only by a grant given over that overturn
       (DEC_ADR_040_B203).
       Then, under "recorded on guidelines the change no longer owes:", each
       rule with a recorded verdict that is not owed now: the latest status,
       how many were recorded, and why it is not owed (core/verdicts.not_owed,
       the reading owed asks: no changed file meets its applies_to, its phases
       name neither review, landing nor always, it is not a judgement
       guideline, or it is gone from the ruleset). Then, under "grants on
       judgement guidelines that pass nothing here:", each live grant naming a
       judgement guideline that passed nothing, and why: its latest verdict
       holds, the engine answers it, the change does not owe it a verdict, or
       the user overturned the verdict and the grant was not given over that
       overturn.
       Last, the gate's own line, rendered as a gate prints, with its "try:"
       fixes.

       Exits 0 whenever it can show the standings, whatever the gate would
       say, as `pipeline gates` does; `invariant check
       guidelines.verdicts_complete` is the gate's own exit. With no ruleset
       configured, or no running pipeline, it says no verdict is owed and
       exits 0, where the gate is N/A. Refused (exit 1), naming the gate's
       message and its "try:" fixes: no session; a ruleset that does not
       load; a changed set that cannot be established.

       --json carries status (standings, no-ruleset or no-pipeline), ruleset
       (the digest verdicts are judged against), state, owed (each {rule,
       severity, standing, status, reason, problems: [{predicate, message,
       fix}], set_aside, blocks, warns, override, overridden}), not_owed (each
       {rule, status, recorded, reason}), unused_grants (each {rule, reason,
       why}) and gate (the verdict payload). override is the reason of the
       grant that passes the rule, or null. It never reads or shows the acting
       agent (DN-12), and it never spends a grant. A rule the user overturned
       stands overturned (ADR-040 increment 4), its status fail and its
       reason the user's note.

   invariant guidelines verdicts overturn <session> <rule> --note "<text>" [--json]
       Built (ADR-040 D9, ruling 6, increment 4; DEC_ADR_040_I4). The user's
       overturn of the latest verdict recorded on <rule> in <session>, in the
       project the working directory resolves (the oracle page runs it in
       the project's main checkout, as the Chain screen's queue actions run).
       The session is named by its id and read from the project's state
       root, a torn-down one included. No passkey: it only tightens. The
       note is one line of 1 to 280 characters once its ends are trimmed,
       and the privacy scan finds nothing in it, whatever privacy.scope says.
       What the rule is then owed is a changed change and a new pass or na
       (ADR-040 ruling 13).

       Which verdict: the latest on the rule, before the merge in the
       running pipeline, after it in every pipeline of the session (the
       completed first, in the order recorded). Its status must be pass or
       na; a fail is not overturned (it only tightens), nor is the user's
       overturn already recorded, except one that carries no change to
       compare with, which nothing else can clear.

       Before the merge (the session's history never reached merged, and it
       is neither abandoned nor torn down) the user's fail is appended to the
       running pipeline's evidence["verdicts"] in the state the pipeline is
       in: the overturned verdict's citations, with their blobs, its tests
       and ruleset, status fail, the note, surface cli, overturned, the
       status it overturned, and change, the digest of the session's change
       as it stands (engine-only keys a submission may not carry).
       guidelines.blocking_verdicts then holds the landing whatever the
       rule's severity, until the change differs from what was overturned and
       a pass or na on the rule is recorded over it; a fail the session
       records does not clear it, and a new pipeline in the session does not
       drop it (ADR-040 ruling 13). No override the session holds or grants
       itself passes it (DEC_ADR_040_B203; see `override`). The text is
       "recorded the user's fail on <rule> in session <id> (state <state>);
       guidelines.blocking_verdicts holds its landing until the change
       differs from the one overturned and the rule passes again", and, where
       the change could not be read, "the change could not be read, so
       nothing clears this overturn until you make it again".

       After the landing an idea item is filed, titled "Overturned verdict:
       <rule> on <commit>" (the landed commit's first 12 characters, else
       "on session <id>"), its body the note, the overturned verdict and the
       session, and queued auto at position 1, added by user, its brief one
       line naming the rule, the commit, the note and the route by the
       rule's fix kind. The item and the entry are written as `item new` and
       `queue add` write them, each committed where the project commits such
       writes. The text is "filed <item> "<title>" and queued it as <entry>
       at the head of the queue".

       --json carries route (recorded or filed), session, rule, overturned
       (the status overturned), state, record, item, entry and title, each
       null where the route has none.

       Refused (exit 1, nothing written): a note empty, over 280 characters,
       of more than one line or with a privacy finding; no such session; no
       verdict on the rule; a latest verdict that is a fail or the user's
       overturn already; before the merge, no running pipeline, or one in a
       terminal state ("overturn it once it has landed"); a session that
       ended without a merge ("it never landed"); after the landing, an
       open item of the same title (overturned already, named).

Rules and gates
---------------

.. comp:: The rules and gates commands
   :id: COMP_CMD_RULES
   :part_of: COMP_CLI_MAIN

   The command group for listing rules, checking one, overrides and standing
   enforcement down, running and listing the project's own steps, and
   recording the user's ruling for a loosened built-in at a terminal
   (ADR-021); each command's contract is in this section.


::

   invariant check [<rule-id>...]   Evaluate rules; default is every rule bound
                                    to no particular event.
       With --json, each verdict is {rule, level, ok, skipped, message, detail,
       fixes}. A rule that computes findings adds "findings", and today that is
       guidelines.mechanical_clean alone (ADR-012 D5, A3 increments 3 and 4):

         invariant check guidelines.mechanical_clean [--json]

       evaluates the pattern, boundary and cochange guidelines over the changed
       files and names each finding by rule, path, line and, for a boundary,
       target. A fitness boundary (ADR-032 increment 5) is answered by the
       latest run recorded with `invariant pipeline test` that included its
       test selector over the tree in hand: a pass is clean, a failure is one
       finding whose target is the selector, and no such run is an
       unanswerable finding whose fix is that command with --selector.
       plugins.sdk-semver (ADR-033 D22, DEC_ADR_033_I5) is answered the same
       way from host.sdk.compat_test when the change touches the SDK
       surface, except that a red run passes when host.sdk.version's major
       number rose over the base branch's (read only then), and fails
       otherwise, naming both versions; each plug-in whose sdk range then
       excludes the version is a finding of its plugins.<id>.sdk-range. A cochange finding names the rule and the trigger file, and its
       note says what triggered it and what did not change with it. Under
       --json each finding is a record in D5's shape: rule, kind, severity,
       status (fail, or pass for an exception that applied), finding (new,
       unanswerable or excepted), citations [{path, lines}], fingerprint, target,
       note, fix and the ruleset digest. The fingerprint is what a reasoned
       exception names in the ruleset, and what a baseline entry records.
       With guidelines.baseline configured (A3 increment 5), a pattern or
       boundary finding the baseline records is `baselined`: status pass,
       never counted, whether or not its file is touched. For each touched
       file and rule, F findings of one fingerprint against N recorded give
       min(F, N) baselined and F - N new; N - F stale entries are named in the
       detail with `invariant guidelines baseline --prune` as the fix, and do
       not fail this rule; guidelines.baseline_only_shrinks fails them (DN-5).
       A baseline that does not read in full
       fails the rule. A cochange finding has no line and no
       fingerprint, because it describes the change and not the tree, so no
       baseline can hold it (DN-4); its fix is what the rule owes (the files to
       change, or a registry class's fix), and the verdict's fixes carry each
       blocking finding's fix. The findings are printed and kept nowhere (DN-16).
       The rule is N/A with no ruleset, and fails on a ruleset that does not load
       and on a changed set that cannot be established. There is no guidelines
       verb for this.

         invariant check guidelines.baseline_only_shrinks [--json]

       compares the baseline in the change with the base branch's committed
       copy, read at the merge base at the path the base's own manifest names
       (ADR-012 D6, A3 increment 6). In a store project (ADR-014 D9, increment
       4c-2) the base's manifest is the store's invariant.yaml, its top level
       overlaid by the repository's block, and it and the guidelines records
       kept in the store are read in the store at the commit where the
       session's first docs-lock span began, or at the store's HEAD when the
       session held no span; a store manifest missing there fails. Renames are
       the repository's, since an entry names a code path. Each added entry is named "added <rule>
       <path> <fingerprint> (count N)" and each raised count "raised <rule>
       <path> <fingerprint> from N to M". Growth is admitted, and named with
       its reason in the detail of a passing verdict, when the base configured
       no baseline or the entry's rule is absent from the base's ruleset or
       has a different applies_to, check or exceptions there (DN-6). An entry
       follows a rename git detects from the merge base (DN-7). Each stale
       entry of a touched file is named as mechanical_clean names it, and the
       fix is `invariant guidelines baseline --prune` (DN-5). N/A with no
       ruleset or no baseline. It fails on a ruleset or baseline that does not
       load, a changed set that cannot be established, no base recorded, a
       merge base or rename listing git cannot give, and a base copy that git
       cannot read or that does not parse.

         invariant check guidelines.verdicts_complete [--json]

       asks whether every judgement guideline the change owes a verdict has
       one that still holds (ADR-012 D5, A4 increment 3). A rule is owed when
       its phases name review, landing or always and a changed file present in
       the tree falls under it outside its path exceptions; a deleted file owes
       nothing. A mechanical N/A condition the engine finds true answers the
       rule, and the detail names it ("na, answered by the engine (no-code
       holds: ...)"); a pass or fail recorded on that rule is named as set
       aside. Otherwise the latest recorded verdict answers the rule, checked
       again by P1 to P6 without the review-role predicate, unless the
       user's overturn stands on the rule, which is read first. Each failing rule
       is named: "<rule>: no verdict", "<rule>: the latest verdict no longer
       holds (P3: ...)" for a cited file edited since, a ruleset not the pin,
       a test whose latest run is not green or a mechanical N/A no longer
       true, and "<rule>: fail at blocker". A fail at warn is named in the
       detail of a passing verdict. The fixes name `invariant guidelines
       verdict <rule>` per rule. N/A with no ruleset or no running pipeline;
       it fails on a ruleset that does not load and on a changed set that
       cannot be established. It warns in loose and standard and blocks in
       strict. A live grant naming a judgement guideline (`invariant override
       <guideline-id>`, A4 increment 5) passes every failure of that guideline
       in one evaluation, a warn guideline's included (DN-9): no verdict, a
       stale one, a current fail. The message counts "N passed by override",
       the detail names each with the grant's reason, and a fail at warn passed
       this way is named as deciding nothing. A grant passing nothing (a
       current pass, the engine's N/A, a rule not owed) is named as unused. A
       blocking rule's fixes name `invariant override <rule> --reason '<why>'`
       beside the verdict, except for a rule the user overturned: its fix is
       the rework alone, and a grant not given over that overturn is named
       as unused with the reason (DEC_ADR_040_B203). Every other guideline
       stays in force.

         invariant check guidelines.blocking_verdicts [--json]

       Built (ADR-032 D7, increment 2). The same read as verdicts_complete
       (core.rules.read_standings), judged on the judgement guidelines at
       blocker alone: a missing verdict, a stale one and a current fail each
       fail it, unless a live grant passes the rule, as above. So a
       blocker's fail stops the landing where verdicts_complete only warns.
       A rule the user overturned (`guidelines verdicts overturn`, ADR-040
       increment 4) fails it whatever its severity, until a pass or na on
       the rule is recorded over a change that differs from what was
       overturned (ruling 13); its fix names the note. No live
       grant passes it but one the user gave over that overturn
       (DEC_ADR_040_B203).
       A path the user excepted (`guidelines except`) is set aside as every
       path exception is (DN-3), so a rule only excepted files meet is not
       owed. Block in standard and strict, warn in loose. N/A with no ruleset
       or no running pipeline.

         invariant check plugins.removal_proven [--json]

       Built (ADR-033 D3, D16, increment 4, DEC_ADR_033_I4). The removal runs
       the change owes: for each plug-in whose paths it touches and each
       transitive dependant (through requires and extends, DEC_ADR_033_D28),
       absent and locked (an essential plug-in owes no locked), and resolved
       for each of them another plug-in requires (none for an essential
       one); empty when it touches host source, the SDK surface or the
       composition root; each build profile it adds or edits, mode profile.
       Each is answered by the latest recorded run of its filled selector
       over the final tree, as a fitness test is: a red run fails, naming
       it; none fails with `invariant pipeline test --selector <filled>`. A
       run no selector fills is named in the detail and left to
       plugins.<id>.removal-test. Block in standard and strict, warn in
       loose. N/A with no ruleset, no plugins map naming a plug-in, or the
       block at severity off; a ruleset that does not load fails it.

         invariant check guidelines.user_rules_ruled [--json]

       Built (ADR-032 D7, increment 2). Compares the ruleset with the base
       branch's committed copy, read where guidelines.baseline_only_shrinks
       reads the baseline's. Each `owner: user` rule of the base, and an
       `owner: user` layer map, that the change removed, lowered, made the
       project's, narrowed (phases or applies_to losing an entry, exclude
       gaining one, a check changed other than by dropping an N/A
       condition; for the map, a layer dropped, retitled, moved or losing a
       path) or reworded, without a `ruled` that is set and differs from the
       base's, fails, named with what changed; so does an exception added to
       such a rule whose `ruled` is one the rule held at the base. Adding a
       rule, a layer, a path or a phase, or raising a severity, needs
       nothing. A removed rule passes only with a `retired` entry for its id
       whose ruled is new in the change (`invariant guidelines retire`); a
       paused one (`severity: off`) needs its new ruled as any lowering does.
       Built (ADR-033 increment 5, DEC_ADR_033_I5): the plugins block too. An
       essential or an approval added or changed, and a kit_skip gaining a
       part, each need their own ruled, equal to none the base's block held
       (`invariant guidelines plugins essential` and `approve` write them);
       an owner: user block removed, lowered, made the project's, its
       evidence or test changed, its compat test, a kit part, a namespace or
       a capability surface dropped, a capability surface losing a glob, or
       a registry's path unset, needs the block's ruled set and new. Adding
       or removing a plug-in needs nothing. The fixes name `invariant guidelines loosen` and
       `invariant guidelines except`, run by the user. Block in every
       profile. N/A with no ruleset; a base copy that cannot be read fails
       it, as for the shrink gate.

       Built (ADR-037 increment 2, DEC_ADR_037_I2): each ruling carrying
       `signed` that the change adds or changes (one the base's ruleset holds
       nowhere, wherever it sits) is re-verified. Its record must be in
       signed-rulings.jsonl beside the ruleset exactly once and read as one;
       its plan must digest to its digest; its signer (`who`) must be in the
       user config's signing.signers with the record's key_id, and the
       assertion must verify with that key over
       sha256(digest|nonce|who|when); and the plan must be the change's own:
       `who` is the ruling's `by`, and the plan's entry holds a ruled with
       exactly its by, date and reason. A record missing, altered or forged
       fails, naming the ruling and why; so does a signer this machine's
       user config does not hold, or a user config or log that cannot be
       read. The plan's file hashes are not recomputed (a later edit of the
       ruleset moves them legitimately). A ruling that landed before is not
       verified again, and the user config is read only when a signed
       ruling is new.

         invariant check agents.rendered_current [--json]

       asks whether every library agent's installed copy is what the host
       would render now from its neutral source and overlay (ADR-012 D8, the
       A6 ruling 10, A6 increment 4). Each one that is not is named "<name>
       (<state>)": absent, edited locally, unreadable, or installed from an
       older version followed by "— <the input that moved>" (the library, the
       overlay, both, or the renderer). A copy differing only in its tier hint
       is current here (the A7 ruling 6). The fixes are `invariant agents
       install`, and, for an edited copy, moving the edit into an overlay, or a
       model line into agents.tiers and host.tier_map, then `invariant agents
       install --overwrite-local`. It reads the plan `agents
       install --dry-run` prints, through a callable the CLI puts on the rule
       context, so the two cannot disagree. A plan the install refuses (an
       overlay that does not apply, a shipped source that does not parse, an
       agents.library name the library does not ship) fails it, naming the
       refusal. N/A for a host.kind with no adapter and for an empty
       agents.library. It warns in every profile, installs nothing, and rides
       the landing entry only where host.kind has an adapter.
   invariant rules list [--level]   Every rule, its bound event, resolved level.
       Built (ADR-021 D3, increment 1): after the registered rules, each step
       the project declares, `step.<name>`, with its summary and where it was
       declared ("[repo:.claude/invariant.yaml]"; `provenance` under --json,
       on a step's row only). `invariant check` with no ids judges them too.
       Built (ADR-021 D6, D8, increment 3): a rule the configuration loosens
       ends "[ruling: by <who>, <date>]", or "[loosened with no ruling:
       invariant rules carry-over]" during D8's release, and then a last line
       counts the unruled loosenings, the profile and machines included.
       --json adds `loosenings`: {key, value, source, ruling}, the ruling
       null when none is recorded.

   invariant rules loosen <key> [--to <level>] --by <who> --reason <why>
       Built (ADR-021 D7, increment 3). Lower a built-in and record the
       user's ruling for it in one write: the level in enforcement.rules and
       the ruling, {by, date: today, reason}, under enforcement.rulings.
       <key> is a registered rule (--to a level below its standard one),
       `profile` (--to a profile that sets a rule below standard, `loose`),
       or `machine.<name>` (no --to; its methodology.extra_machines entry is
       already there, and only the ruling is written). It shows the file, the
       level and the entries, and asks "Record this ruling? [y/N]" at a
       terminal: with no terminal on stdin, or under --json, it refuses,
       writing nothing and exiting 1, because a ruling an agent could write
       is the agent ruling for the user (ruling 3). There is no --yes. The
       user runs it in a terminal of their own.
       Refused, exit 2, naming the fix: a floored rule (no ruling lowers
       one), a level that is not below standard (raising needs nothing), a
       level the chosen profile already holds (its `profile` ruling covers
       it), the project's own step (D1), an id that is no rule, a profile
       that loosens nothing, and a machine nothing shadows. It writes the
       project's own level, the in-repo manifest or the repository's
       `store.repos.<key>` block of the store's invariant.yaml, in place: every
       other line, comments included, is kept, and a level's trailing comment
       stays on its line. A file it cannot edit that way (a flow-style
       mapping, a duplicated key; any result that would not read back as
       exactly the settings meant) is not written, and the entries are
       printed to add by hand. A file changed while the question was asked
       is not written over. The configuration is loaded again after the
       write, and a load that fails puts the file back. It loads a
       configuration the refusal would stop, so it is also how such a one is
       repaired.

   invariant rules carry-over
       Built (ADR-021 D8, increment 3). Write a ruling for each loosening the
       configuration has with none: `by: carried over`, today, and as the
       reason the comment directly above the entry that set it (its trailing
       comment when there is none above), or "lowered before rulings were
       recorded, carried over at the upgrade". It reads the comment from the
       level that set the loosening and writes where `rules loosen` writes,
       under the same terminal confirmation, and refuses the same way without
       one. With nothing loosened it writes enforcement.rulings empty, so a
       loosening added later is refused; once the refusal is in force with
       nothing unruled it says "nothing to carry over" and writes nothing.

   invariant step run <name>        Run one of the project's steps and record it.
       Built (ADR-021 D3, D4, increment 1). It runs in the tree its point
       names: the session's worktree (--id, else the session here), the main
       checkout for `session.before_handoff` and `session.after_merge`
       (increment 2: how a failed after-merge step is run again, releasing
       the teardown and handoff it holds), or with no session the checkout
       here. Prints the outcome, the commit, the exit, the duration and the
       last line of output; an owed run says it was recorded as a debt, and a
       pass says how many debts it cleared. Exit 0 on pass or owed, 1 on fail,
       2 for a name not declared (naming the declared ones). --json carries
       `run`, the record. It is how a step is run again once whatever stopped
       it is fixed, and how a debt is paid.
   invariant step list              Each declared step: its point, its level,
                                    its last outcome and its open debts.
       Built (ADR-021 increment 1). "never run" for a step with no run;
       "no steps are declared under steps" with none. --json carries `steps`:
       {name, at, level, summary, last, debts}.
   invariant privacy scan <path>... Report personal-data matches with offsets.

   invariant standdown --reason "<why>" [--until pipeline|session]
                       [--include <rule-id>]... [--id <sid>]
   invariant standdown --clear [--id <sid>]
       Hold every gate for an INTERVAL, reversibly, without editing project
       policy. Every rule reports `stood down — <reason>` while it holds, which a
       `block`-level rule renders as `[skip:BLOCK]` — on the default verdict
       stream, not behind --verbose, because enforcement being held is news about
       the project's own enforcement.

       Per-call and per-interval are different wants: `override` is "let this call
       through", this is "stop asking for the next while". They share a seam and
       neither replaces the other.

       --until defaults to `pipeline`, the SHORTEST scope that is useful, and
       expiry is DERIVED rather than stored: a pipeline-scoped hold dies when that
       pipeline finishes or is replaced. A stand-down nobody remembers to lift is
       indistinguishable from having uninstalled the tool, and an expiry that
       depends on a later command running is an expiry that does not happen.

       Granted while NO pipeline is running, it WAITS for the next one and then
       rides it to its finish. "No pipeline yet" is not a scope already satisfied
       — standing down for work outside a pipeline is usually done precisely so
       that the pipeline that work leads into does not reopen the gates the hold
       was thrown for. Reading a pipeline's mere existence as the end of the hold
       ended it at `pipeline start`, before anything ran under it (BUG_052).

       `privacy.clean` is held OUT unless --include names it. It is the one gate
       whose failure cannot be undone after the fact, and this library has argued
       that case twice already — the `loose` profile keeps it blocking and so does
       the README. Going past it stays a separate sentence the operator wrote.

       It is loud. `session status` shows it, and `build_context` puts it at the
       top of every turn, because this is the one state that must not be
       discoverable only by noticing that nothing is stopping you.

   invariant override <rule-id> --reason "<why>" [--calls N] [--id <sid>]
   invariant override <guideline-id> --reason "<why>" [--by <who> | --to <signer>] [--id <sid>]
   invariant override <rule-id | guideline-id> --clear [--id <sid>]
       Pass a rule that fires at a HOOK, deliberately, with the decision
       recorded. The next N evaluations of that rule at `pre-tool-use` or `stop`
       are let through; spending one appends to the session's `overrides` — the
       same list a forced transition writes to — naming the rule, the reason and
       the surface. An unspent grant shows in `session status`.

       Naming a GUIDELINE instead (ADR-012 ruling 4) passes that guideline in
       one evaluation of its family gate, reported as passed by override and
       naming the grant:
         - a pattern, boundary or cochange guideline at `blocker`: its new
           blocker findings at `guidelines.mechanical_clean`; every other
           finding of the gate stands, the guideline's unanswerable ones
           included;
         - a judgement guideline whose phases name review, landing or always,
           at either severity (A4 increment 5, DN-9): its missing, stale or
           failing verdict at `guidelines.verdicts_complete`, a fail at warn
           included; the engine's mechanical N/A still answers the rule, and a
           grant on a rule whose verdict holds passes nothing.
       Built (ADR-032 D7, increment 2). A guideline marked `owner: user` is
       the user's to pass: its grant needs --by <who> and a confirmation at
       a terminal, "Grant this override? [y/N]", and is refused, writing
       nothing, with no terminal or under --json, as `rules loosen` is. The
       grant records `by`. guidelines.blocking_verdicts reads it as
       verdicts_complete does, and one advance spends it once.
       Since ADR-037 increment 1 the confirmation may instead be signed on
       the oracle page (the signed route, under `guidelines`); the shown
       lines then name the session, and a signed grant records `signed`
       beside `by`.

       A judgement the user overturned (`guidelines verdicts overturn`) is
       the user's word, so no override the session gives itself passes it
       (BUG_203, DEC_ADR_040_B203). On a guideline the project owns the override is
       refused, exit 2, nothing written and no signing request filed: the
       refusal names the user's note, the rework and the verdict to record
       then. On one marked `owner: user` the user may still give it: the
       lines shown add "over your overturn of its verdict: <note>", and the
       grant records `over`, that overturn. A grant held from before the
       overturn passes nothing: the gate names it as unused with the reason,
       and `session status` prints "passes nothing: the user overturned its
       verdict" for it. The overturn is answered by a pass or na recorded
       over a changed change, never by a fail (ADR-040 ruling 13), and the
       override is then granted as on any verdict.

       The id must name such a guideline in the ruleset of the tree in hand
       (an engine guideline is refused naming its rule, a warn mechanical one
       and a design-only judgement one as never spendable), and the grant
       covers one evaluation, so `--calls` above one is refused. `pipeline
       advance` spends it, with surface `cli`, only when the advance succeeds
       while the family gate blocks or asks here and passed because of the
       grant; otherwise the command says it is held. The decision is
       core.rules.grant_outcomes, and a landing records it, spent or held. A grant that passed only a
       fail at warn decided nothing and is not spent. `pipeline gates`,
       `check`, `doctor`, `guidelines verdicts show` and the oracle never spend
       one, and the family gate names an unspent grant on every evaluation.

       A held guideline grant carries over: it stays in `pending_overrides`
       for the rest of the session, passing its guideline at every later
       evaluation, in this pipeline and the next, until an advance spends it
       or `--clear` withdraws it. Where the family gate warns, as both do in
       `loose` and `standard`, nothing ever spends it, so a judgement grant
       there holds for the whole session. It is loud throughout: `session
       status` names it and its gate, and every evaluation of the gate names
       it, used or unused.
       `guidelines.baseline_only_shrinks` is not passed by any guideline grant;
       its route is a forced advance.

       This is the appeal for the surface the operator actually meets. Everything
       the CLI evaluates already had one; the twelve rules that fire from hooks
       did not, and a blocking verdict there was final, with the only relief a
       permanent edit to project policy made mid-task to get past a single call
       (BUG_049).

       One CLI surface spends a grant too: `sweep.no_full_run`, asked by
       `pipeline test` and `pipeline coverage` before a full run on a change.
       The command is the delivery surface there, so the grant is consumed and
       recorded there, with surface `cli` (ADR-010 D5).

       A GRANT, not a flag, because there is nothing for a flag to be on: a tool
       call carries no argument the operator can add and no environment a running
       host will re-read. `--reason` is required for the same reason `--force`
       requires one — an override with no stated reason is indistinguishable from
       the gate never having run.

**A rule set to ``ask`` is not overridden by this and does not need to be.** At
``pre-tool-use`` an ``ask`` verdict is delivered to the human as the host's ``ask``
decision, which is the override, in band, with the verdict as its reason. At
every other surface there is nobody to ask, so it stops the work and the token
is what passes it. See ``manifest.md`` § Levels.

State maintenance
-----------------

.. comp:: The state maintenance commands
   :id: COMP_CMD_STATE
   :part_of: COMP_CLI_MAIN

   The command group for pruning and repairing the state root; each command's
   contract is in this section.


::

   invariant state show [--session <sid>]
   invariant state repair [--dry-run]
       Reconcile the registry against session files and the worktrees actually on
       disk. Marks entries with no live worktree as abandoned rather than deleting
       them.
   invariant state gc [--older-than <days>]

Oracle
------

.. comp:: The oracle commands
   :id: COMP_CMD_ORACLE
   :part_of: COMP_CLI_MAIN

   The command group for the machine-wide oracle's commands (ADR-007, ADR-008,
   ADR-009); each command's contract is in this section.


The machine-wide view of every invariant project (IDEA_012; see
:doc:`oracle.md </architecture/oracle>` and ADR-007). These commands read and write the
user-level index, not a project's state, so none of them needs a manifest:
they run from any directory.

::

   invariant oracle projects list [--json]
       Every registered project: name, root, how it arrived, and its state-root
       key. The JSON result is {"home", "projects": [{"key", "root", "name",
       "via"}]}.

   invariant oracle projects add [PATH] [--json]
       Register the project governing PATH (default: here) by hand, `via:
       manual`. Idempotent: a project already registered — from any of its
       worktrees, or through another manifest in the same repository, since the
       key is the state root — is reported and left as it was. No manifest at or
       above PATH is a usage error (exit 2). JSON: {"added", "project"}.

   invariant oracle projects remove KEY [--json]
       Drop one entry from the index. KEY is tried as the state-root key, then
       as a root (relative to here, or absolute), then as a project name; the
       first rung with a hit wins. A name shared by several entries is refused
       with every candidate's key, and a KEY matching nothing is refused (exit
       2) — a typo should not read as a removal. Nothing in the project is
       touched. JSON: {"removed"}.

   invariant oracle projects prune [--dry-run] [--json]
       Drop every entry whose root no longer carries a manifest. --dry-run names
       them and writes nothing. JSON: {"pruned": [...], "dry_run"}.

   invariant oracle list [--project NAME] [--json]
       Scan every registered project once, read-only, and print each live
       session with its hosts, each orphan host, each leaked worktree and each
       project that could not be read, with the signals each raises and the
       one next step recommended for it. --project narrows to one project,
       matched as `projects remove` matches (key, root, then name); a NAME
       matching nothing is a usage error (exit 2). The text is a status table:
       a line per project with its scan time, then a line per row flagged
       ALERT, note or ok, and a `next` line naming the recommended command and
       the directory to run it in, and under it the gates owed when they are
       known. It never runs one. The gates of each idle session with a running
       pipeline are evaluated once, read-only, in the session's worktree, and
       the wait for them is bounded by a 10-second timeout; they add detail to
       the recommendation and never raise an alert. Exit 0 whatever the rows
       say: it is a query. An oracle older than the installed invariant (a
       profile naming a rule this build lacks, or, for a long-lived process,
       the installed tree changed since it started) is one line under the
       table, "oracle OLDER than the installed invariant: <why>; not read:
       <projects>", and a project it could not read for that reason has no
       rows and no error row (BUG_089). JSON: {"home", "now", "oracle":
       {"skew": {"reasons", "started", "installed", "rules", "detail"} | null,
       "unread": [<project name>]}, "projects": [{"project", "unread",
       "scanned_at", "elapsed", "rows": [{<row>, "signals": [{"kind",
       "severity", "alert", "detail", "key", "cause"}], "recommendation":
       {"label", "argv", "cwd", "kind", "env", "detail"} | null, "gates":
       {"pipeline_state", "owed": [{"rule_id", "level", "message", "blocks",
       "to", "fix"}], "stale", "timed_out", "error"} | null, "turn_state":
       "busy" | "waiting" | "idle"}]}]}. turn_state is whether the row's current
       host is mid-turn (oracle.md, "Mid-turn").
       Built (ADR-014 D5, increment 4b): in a store project a session row
       carries `docs_lock`, {"held": [{"unit", "since", "held_seconds",
       "queue", "stale", "new"}], "waiting": {"unit", "position", "holder"} |
       null}, or null with no lease; the text adds a `docs` line per held unit
       (its age, queue, "passed to it; not yet seen", STALE and why) and one
       for the unit it queues for. A unit passed to a session it has not
       seen raises the `docs_granted` alert; a queue place is the
       `docs_queued` marker.

   invariant oracle watch [--once] [--interval 5] [--stuck-minutes 20] [--no-notify] [--no-chain] [--json]
       Every --interval seconds: scan every registered project, write the
       snapshot (<oracle home>/oracle/snapshot.json — the `oracle list --json`
       document plus version, generated, watcher_pid and interval), and post one
       notification per rising edge of an alert, de-duplicated through the
       ledger (<oracle home>/oracle/alerts.json). An edge alerts once; a
       condition that clears and returns alerts again; markers never notify.
       --once runs one tick and exits, and a failure in it is this command's
       error (exit 3 for a home it cannot write). Without --once it runs until
       interrupted (exit 0), a failed tick is logged to stderr and the next one
       runs, and the text prints only ticks with news; --json prints one line
       per tick. Without --once it also restarts itself when invariant changes
       under it (BUG_089): once the installed tree has changed and held still
       for 5 s, it runs the same command again in the same process, between two
       ticks (exit 75 if that exec fails, for launchd to start it again). The
       snapshot carries "build", the stamp of the tree the watcher started from.
       --stuck-minutes is the threshold for `stuck`. --no-notify posts
       nothing: the edges it sees are recorded as owed, and a later watcher that
       notifies delivers them. Gates are evaluated as `list` evaluates them, in
       worker threads the loop never waits for; an answer that finishes between
       ticks is the next tick's. --once waits for them, up to the timeout. Both numbers must be positive (exit 2).
       After the alerts, every tick (--once included) runs the chain step
       (ADR-027 increment 2, oracle.md "The chain step"): it follows the
       session it started in each project, and starts, proposes or holds the
       next one; a failed start is triaged (ruling 9). --no-chain leaves the
       chain to another watcher; --no-notify keeps its notices owed. JSON:
       {"snapshot", "ledger", "rows", "elapsed", "alerts": [{"key", "project",
       "subject", "kind", "severity", "detail", "since", "notified"}],
       "chain": [{"project", "action", "detail"}]}; an action is started,
       proposed, held, bound, done, failed or paused, and since increment 2b
       stalled, nudged, not nudged or still stalled; text mode prints each as
       a CHAIN line. A "held" with project "chain" is the machine's weekly
       usage hold (ruling 10). Since ADR-038 increment 2 the step starts
       nothing and pauses nothing: its actions are bound, done, failed,
       yielded, let go, mirrored, proposed, stranded, held (the usage hold
       only), kept, ended itself, told (the waiting window's line), health
       check, health answer, reopened (a crashed window resumed) and not
       reopened. Since ADR-038 ruling 16 also started again: an unpaused
       chain with nothing open for ten minutes starts its next entry itself;
       idle is said once when its starts did not come up and it stops trying.
       Since ruling 15 (BUG_201) also adrift
       (a started entry with no session), and stuck (the job's window cannot
       be told or another window may hold it); not reopened is a try that
       waits or the end of the tries, naming which.
       After the chain step, every tick runs the reaper (ADR-042 increment
       6, oracle.md "The reaper"): a Claude invariant launched in one of its
       own tmux sessions (invariant-<name>) whose invariant session is torn
       down or abandoned, idle, and kept by nothing (not typed into after
       the end, not the waiting window, not --keep-open, and for a torn-down
       session not oracle.chain.end_window; an abandoned session's window is
       ended whatever end_window says, ADR-042 ruling 10; a window whose
       session has no record is kept) is ended as the hand-over ends a window
       (SIGTERM, then SIGKILL after oracle.chain.kill_after seconds), then its
       tmux session. JSON adds "reaped": [{"project", "action", "detail"}],
       an action reaped or not reaped; text mode prints each as a REAP line.
       Each end it asks for is one line in <oracle home>/web/actions.log.

   invariant oracle chain parallel PROJECT [--entries Q<n>,...] [--limit N]
                          [--add Q<n>] [--off] [--to <signer>] [--dry-run] [--json]
   invariant queue add ... --parts <part> | queue parts Q<n> (<part>... | --clear)
                       (either also takes --unknown --why <line>)
   invariant session parts <part>... | --unknown --why <line>
   invariant session patch ask|offer|apply|decline|withdraw|list|show
   invariant session turn [--wait <minutes>] [--give-back | --show]
   invariant pipeline run -- <command>
       Accepted (ADR-046 D2, D10, D14, D16, D18, D22), not built. Run several of
       a project's queued entries side by side for one batch: asked at a
       terminal or signed on the oracle to switch on, add or raise, free to
       lower or switch off. An entry says beforehand which files it changes;
       a task that needs another's file sends it a patch; sessions land one
       at a time; heavy runs wait for each other on the whole Mac, batch or
       not, so an agent's own test, coverage or build command is refused,
       naming `pipeline test` and `pipeline run`. A task that has not said which files it changes keeps its place,
       says them first with `session parts`, and is kept or put back.

   invariant oracle chain status [PROJECT] [--json]
   invariant oracle chain pause PROJECT [--reason "<line>"] [--json]
   invariant oracle chain resume PROJECT [--json]
   invariant oracle chain start PROJECT [--entry Q<n> | --item <id>] [--json]
       Built (ADR-027 increment 2; --item, increment 3; waits, increment 7,
       DEC_ADR_027_D69). `status` also lists each queued entry that waits,
       "Q220 waits on Q215 (queued), IDEA_081 (accepted)", and its JSON
       carries "waiting": [{"entry", "ref", "waits": [{"on", "state",
       "why"}]}] per project; a queue that cannot be read is said there. A
       bare `start` passes over a waiting entry as the chain does; --entry
       starts one anyway and prints which waits it overrides. Since ADR-038
       ruling 14 (DEC_ADR_038_D11, D12) a bare `start` walks as the
       hand-over does: an entry held by a loop above what it would start
       refuses it (exit 2), naming the loop, the wait to drop and --entry;
       a wait only lower entries can meet starts that dependency.
       Since ADR-038 ruling 15 (BUG_201, DEC_ADR_038_D22) a project's line
       opens with what the chain is: "PAUSED: <why>", "stuck: <why, and what
       happens next>", "starting", "running" or "idle". Stuck is said of a
       followed start whose window is not there: "stuck: the window of Q1
       IDEA_1 has been gone since <time>; the next try to reopen it,
       number 2, is at <time>", or, with no try left, what to run by hand. A paused chain
       whose job lost its window says both. JSON adds "status" ("paused",
       "stuck", "starting", "running", "idle") and "why" (the same words, or
       null) to each project; an idle chain with work to start says what it
       waits for: when it starts by itself, the open window that holds the
       queue, by name, the limit that withholds it, or that its starts did not
       come up ("idle: Q7 IDEA_9 is next, and waits while the window demo-x is
       open here"). Since ADR-046 increment 4 (DEC_ADR_046_D8) "current"
       and "landed" are lists in JSON, each start with its "lost". One start
       prints as before; with several the line counts them, "1 stuck, 2
       running: <why>; following 3 starts", and each has a line below it. The
       ledger is only
       as true as the watcher that keeps it, so a last line says when no
       watcher has written for three intervals, and JSON adds "watcher":
       {"stale", "age"}. PROJECT is matched as `projects remove`
       matches; one the index does not name, or a root that lost its
       manifest, is refused (exit 2). `status` prints each project's chain
       (every registered one, or PROJECT): paused and why, the start it
       follows, the day's starts against oracle.chain.daily_cap, and the
       machine's live chains against chain.machine_cap; a chain ledger that
       cannot be read exits 3 naming it. JSON: {"projects": [{"key", "name",
       "paused", "resumed", "current", "proposed", "started_today",
       "daily_cap", "starts"}], "machine_live", "machine_cap",
       "notices_owed"}. `pause` stops the project's chain until `resume`; one
       already paused keeps its first reason. `resume` lifts a pause, and a
       stop report made before it no longer pauses; it retries nothing, and
       one not paused says so; both exit 0. Since ADR-038 ruling 15 it also
       renews the three tries to reopen the followed job's window, and the
       starts of an idle chain that stopped trying (ruling 16), paused or
       not, and says so; JSON adds "renewed" (true or false). JSON: {"project", "paused"} and
       {"project", "was"}. `start` is the user's start, which accepts a
       proposal: the --entry named (a queued one, else exit 2), or the
       --item named (a ready backlog item no queue entry names, in any state,
       else exit 2: a backlog proposal accepted from the phone,
       DEC_ADR_027_D34), else the queue's first queued entry whatever its
       mode, else the backlog's first ready item no entry names; --entry and
       --item are exclusive. No limit holds it. It opens the window
       exactly as `oracle start-session` does, marks the entry started and
       records it as a chained start (by: user) the watcher follows. Refused
       (exit 2) with nothing to start, or while the project has a live
       chained window: a chained start the ledger follows, or a waiting
       window (a landed window whose hand-over was withheld), which the
       refusal names with `invariant session next` to run there (ADR-038
       ruling 1, increment 2). A launch that fails exits 1, and is marked
       failed as any failure is.
       JSON: {"project", "started": {"entry", "ref", "name", "pid"},
       "actions"}.
       Since increment 2b `status` also prints the plan's weekly usage
       against chain.weekly_usage_max and whether it holds the chain; JSON
       adds "usage": {"weekly", "five_hour", "read_at", "weekly_usage_max",
       "hold", "greenlight"} and "weekly_usage_max".
       Built (ADR-031 increment 1, D12, DEC_ADR_031_I1): each project's
       line says "N started today (M chained)" before its daily cap. N is
       the project's session records created on the machine's local day,
       torn-down and abandoned ones included, read through an inert store
       from its state root (a record written before `created` existed is
       not counted, and a root whose configuration does not load reads
       "?"); M is the ledger's starts that day, the number the daily cap
       still counts alone. JSON adds "sessions_today" (null for that root)
       and "chained_today" to each project; "started_today" stays.

   invariant oracle chain greenlight [--json]
       Built (ADR-027 increment 2b, ruling 10, D25). Lets the chain go ahead
       while the plan's weekly usage cannot be read (no status line, or a
       reading older than 30 minutes), for the whole machine, until a fresh
       reading arrives. Refused (exit 2) while a fresh reading is at or over
       chain.weekly_usage_max; with nothing held, nothing is recorded (exit
       0). JSON: {"greenlit", "was"} or {"greenlit": false, "why"}.

   Withdrawn by ADR-038 increment 2 (DEC_ADR_038_D7): `oracle chain
   continue|retry|close` (the stall's verbs; the health check replaces the
   nudge) and `oracle chain consent|close-window|leave-open` (ruling 21's
   ask; a landed window that does not end itself is kept open for the
   user). argparse refuses each as an unknown verb (exit 2).

   invariant oracle chain yield PROJECT [--entry Q<n>] [--to N] [--json]
       Built (ADR-027 ruling 23, BUG_162, DEC_ADR_027_D74). Puts PROJECT's
       chained start back on the queue without counting a failure, stalled
       or not: its bound session must be work-free (still registered, with
       no worktree, branch, plan or files). It closes the window through
       close-host's checks (a window already gone is said), puts the same
       entry back queued at position N, else where it stands, records the
       start yielded and releases the session, then abandons the session
       ("yielded to the queue by the user"). No failed mark, no triage, no
       retry spent. --entry names the start, and is needed when the chain
       follows more than one; left out then, the refusal lists them
       (DEC_ADR_046_D8). Refused (exit 2), writing nothing: no chained start, no
       session bound yet, a session that did work (abandon it with `session
       transition --id ID abandoned`), or N outside the queue. JSON: {"project", "actions",
       "abandoned"}.

   invariant oracle tui
       The live dashboard (needs the [oracle] extra: pip install
       'invariant[oracle]'; without Textual it exits 2 naming the extra). One
       table of every live session with its hosts nested under it, then orphan
       hosts, leaked worktrees and unreadable projects; columns project,
       session, stage / lane, status, signals (a high alert red, any other
       alert amber, markers dim) and the recommended next command. It reads the
       watcher's snapshot while it is fresh, and otherwise scans in-process, as
       `list` does, under a "watcher not running" banner. It refreshes on the
       snapshot's interval; r refreshes now, q quits. n opens a New session
       modal for `oracle start-session`: a picker of the registered projects
       (the highlighted row's preselected), an optional first message, an
       editable label and an optional model (blank: the configured window
       model, ADR-030 D6), then the full name, the model, the open-window and
       uncommitted-change facts and the exact command, asked again after each edit through
       the command's own prepare step. Nothing launches until Start, which
       prepares again from a fresh read and starts nothing if the name moved;
       the outcome ("started as <name>", or "did not start: <why>") is shown as
       a step's output is. Enter or a on a row opens
       a confirm modal showing the step's exact argv, cwd and added environment;
       nothing runs without y or the Run button. A run step is started as a
       subprocess with no shell and no stdin, without Claude Code's host markers
       or INVARIANT_SESSION_ID, and its output is shown; a terminal step opens a
       new Terminal window through the `session handoff` launcher; an info step
       shows its text and has no action. It never answers a prompt: a step on a
       row waiting on one is refused, and so is any argv that is not an
       invariant command. Exit 0 when quit.

   invariant oracle close-host HOST_ID --pid N --start TOKEN [--tty TTY] [--json]
       End a leftover Claude window, then close its Terminal tab (IDEA_027
       increment 6, ADR-009 D15). The step the panel's "Close…" runs; the oracle
       recommends it with every fact filled in. It first checks all of them
       again: Claude Code's per-process record for N exists, names HOST_ID and
       carries TOKEN; kill 0 finds N; ps says N is claude, started at TOKEN, on
       TTY (on no terminal when --tty is omitted); and no live session in any
       registered project lists HOST_ID. Any mismatch exits 1 with "nothing was
       done: <why>", and nothing is signalled. Then one SIGTERM, and a wait of
       oracle.chain.kill_after seconds (10; read from the project it runs in)
       for N to exit; still running, N gets SIGKILL, that one pid, and a wait of
       up to 5 s (ADR-042 D2, ruling 9). A Claude still running after the kill
       exits 1 with "Claude did not exit within 5 s of being killed; nothing
       else was done". Once Claude
       has gone, and only when Terminal.app owns the window, the tab on TTY is
       closed if nothing but its login shell is left (with its window when it was
       the only tab); otherwise the window is left and the last line says why.
       No tab on TTY once Claude has gone says the window closed with it, or was
       already closed: a window invariant launched ends with its Claude
       (IDEA_035).
       The last line is always the outcome; exit 0 once Claude has ended. The
       first close from the launchd agent may raise macOS's Automation prompt for
       Terminal; refused or unanswered (30 s), it says so and how to allow it.
       JSON: {"host_id", "pid", "tty", "lines"}.

   invariant oracle attach TARGET [--json]
       Open a Terminal window on the Mac attached to the tmux session a
       window invariant launched runs in (ADR-042 D4, increment 5). The step
       the page's "Open in Terminal…" runs, with the window's host id.
       TARGET is a live session, by its id or its name, or a Claude window,
       by its host session id, in any registered project; the window is the
       row's current host while the scan knows it alive. A TARGET no row
       answers may name one of invariant's own tmux sessions itself, as
       invariant-<name> or <name> (a failed start's paused session). Only a
       tmux session named invariant- is attached (ruling 4): any other
       window (a Terminal tab, another tmux session, no terminal) exits 1,
       naming the window, its project and where it runs, and so does a
       session with no live window or a TARGET two rows answer; a TARGET
       nothing answers is a usage error (exit 2). Nothing opens on a
       refusal. Otherwise tmux is asked that the session still exists, and
       Terminal opens a window running `exec env -u TMUX <tmux>
       attach-session -t =<name>` (exact name). Closing that window only
       detaches it: the session and its Claude go on, and nothing is
       signalled. A Terminal that refuses (macOS's Automation prompt, or no
       osascript off macOS) exits 1 with the line to run by hand. JSON:
       {"target", "name", "project", "host_id", "lines"}.

   invariant oracle start-session PROJECT [--prompt TEXT] [--name LABEL] [--model MODEL] [--effort LEVEL] [--dry-run] [--json]
       Open a new window, where the project's host.launch says (a detached
       tmux session named invariant-<name> by default, or a macOS Terminal
       window, ADR-042 D3), running `claude --name <name>
       --remote-control <name> --model <model> --effort <level> [TEXT]` in a
       registered project's main checkout (IDEA_030, ADR-009 D16, ADR-030 D6,
       ADR-039 D4). LEVEL defaults to host.window_effort, resolved as MODEL
       is, else the host adapter's (high for claude_code); a level the host
       does not know (claude_code: low, medium, high, xhigh, max) is refused
       (exit 1), naming them, and nothing launches. Every window invariant
       opens carries --effort as it carries --model. MODEL
       defaults to host.window_model, resolved at the project over the user
       level, else the host adapter's default (opus for claude_code); one that
       host.forbidden_models holds, or that claude would misread (blank, a
       space, a leading '-'), is refused (exit 1) and nothing launches. Every
       other window invariant opens (a chained, triage or reproduce start, the
       dashboard's terminal step, session handoff) carries the configured one. PROJECT is matched as `projects remove` matches
       (key, root, then name); one the index does not name is refused (exit 2)
       and nothing launches, and so is a registered root that lost its manifest
       or a project whose host.kind is not claude_code. The name is
       <project>-<LABEL>, slugged; LABEL defaults to the local time, MMDD-HHMM,
       and a name a live Claude window holds (its Claude Code record, or a
       --name or --remote-control on a claude in the process table) gets -2,
       -3. --prompt is the first prompt, carried as one argument in the private
       launch file the handoff writes; empty is none, and one that starts with
       '-' is refused (exit 1), because claude would read it as a flag. Before
       the launch it prints two facts, neither of which blocks it: the Claude
       windows the scan knows to be alive in the project, and the main
       checkout's uncommitted changes (git status, read without optional
       locks). Claude runs in its default permission mode: the command never
       carries --dangerously-skip-permissions or --permission-mode. No invariant
       session is created, no note is recorded, and an inherited
       INVARIANT_HANDOFF is unset in the window. The window ends when its Claude
       exits, and waits for Return first when Claude failed, as a handoff's does
       (IDEA_035). It counts once the new claude
       is seen alive; otherwise exit 1 with the line to run by hand. Off macOS,
       or without claude on PATH, exit 1. --dry-run prints the command and the
       facts and launches nothing. JSON: {"project", "name", "label", "model",
       "effort", "cwd", "argv", "prompt", "by_hand", "facts": {"open_windows", "uncommitted",
       "dirty"}, "dry_run", "successor": {"pid"} | null}; "label" is the label
       the name was made from (the time when --name was not given). The web
       page's "New session…" sheet and the dashboard's n run this command's own
       prepare and launch steps, not a copy (oracle.md, "Start a session").

   invariant oracle next PROJECT [--json]
       Built (IDEA_057, ADR-027 increment 1). What the oracle would start next
       in one registered project, and every reason, read-only; it starts
       nothing. PROJECT is matched as `projects remove` matches; one the index
       does not name, or a root that lost its manifest, is refused (exit 2).
       It reads the project's queue (`invariant queue`), its open backlog items
       in a ready state, `oracle.chain` and one scan of its sessions and
       windows, and prints the verdict: start (auto or propose), wait, paused
       or idle, the candidate (the queue's head, else the backlog's first
       ready item by tier, priority and id) and why (oracle.md, "What runs
       next"). Exit 0 whatever it decides. JSON: {"project", "verdict",
       "mode", "candidate": {"source", "ref", "entry", "brief", "title"} |
       null, "reasons", "facts": {"live_sessions": [{"session_id", "name",
       "state", "report"}], "open_windows", "queued", "ready", "paused"}};
       "paused" is the chain ledger's pause (an unreadable ledger reads as
       one); increment 2 adds "started_today", "daily_cap", "machine_live"
       and "machine_cap" to "facts", and "limit" (the cap a wait is held by)
       and "proposals" (the queued entries of propose mode) to the document;
       increment 7 adds "waiting" (each queued entry passed over, with its
       unmet dependencies) and "stranded" (each whose wait can never finish,
       with the reason), DEC_ADR_027_D63, D65.

   invariant oracle notify-test [--json]
       Post one notification through the seam the watcher uses, to check that
       notifications reach you: the Mac banner and, since ADR-027 increment 4,
       web push to every paired device that turned it on (where cryptography,
       a core dependency since ADR-037 ruling 3, is installed). It prints each channel's
       outcome ("Mac banner: sent", "push to iPhone: sent", "push: no device
       has turned push on", or why push is not available). No channel
       delivering exits 1 with the reason; one channel failing while another
       delivered also exits 1, naming it. JSON: {"sent": true, "channels":
       [{"channel", "target", "ok", "detail"}]} ("ok" null for a channel with
       nobody to send to).

   invariant oracle install [--interval 5] [--dry-run] [--json]
   invariant oracle install --web [--port 7341] [--dry-run] [--json]
       Install the LaunchAgent that keeps `oracle watch --interval N` running
       (macOS): write ~/Library/LaunchAgents/dev.invariant.oracle.plist, then
       `launchctl bootstrap gui/<uid> <plist>`. The plist runs this
       interpreter (absolute) with `-m invariant`, at load and kept alive, logs
       both streams to <oracle home>/oracle/watcher.log, and carries an explicit
       PATH that finds git, osascript and claude (the chain step opens it),
       plus INVARIANT_HOME only if it is set. A program this process's PATH
       cannot find is looked for in /opt/homebrew/bin, /usr/local/bin,
       ~/.local/bin and ~/.claude/local, and a note names where; one found
       nowhere is a warning naming it and the remedy, and the install still
       goes ahead (ADR-028).
       An agent already loaded is booted out first, and install waits for it to
       go, so a second install replaces the first cleanly. --dry-run prints the
       plist and the launchctl calls it would make, and changes nothing; it asks
       `launchctl print` whether the agent is loaded so the calls are exact. A
       non-positive --interval exits 2; a launchctl refusal exits 1 and names
       the plist. JSON: {"plist_path", "plist", "steps": [[argv]...],
       "was_loaded", "dry_run", "wrote", "removed", "programs": {"path",
       "fallback": {program: where}, "missing": [program]}}.
       --web installs the web page's agent instead, and only it (ADR-008 D15):
       ~/Library/LaunchAgents/dev.invariant.oracle.web.plist, running `oracle
       web --port N --wait`, kept alive, logging to <oracle home>/oracle/web.log,
       with a PATH that also finds invariant (an action runs it), claude (a
       start from the page opens it; the folder `claude` resolves to in the
       shell that runs the install), git, osascript, tailscale and the
       interpreter's own directory, with the same fallback and warning. After an upgrade that adds a program to that
       list, run `install --web` again so the plist carries it. A second --web install replaces it. It
       says so when the watcher's agent is not installed. --port without --web,
       --interval with it, and a port outside 1-65535 exit 2. JSON: as above.

   invariant oracle uninstall [--web] [--dry-run] [--json]
       `launchctl bootout gui/<uid>/dev.invariant.oracle` if it is loaded, then
       remove the plist; the same for dev.invariant.oracle.web, whose loop's
       report, <oracle home>/oracle/web.json, is removed too. --web removes the
       web page's agent only. Nothing installed is nothing to do (exit 0).
       --dry-run prints what it would run and changes nothing. The logs and the
       snapshot are left; they are derived and safe to delete. The paired
       devices and the audit log under web/ are records and are left too.
       JSON: as install, for the watcher, plus "web": the same for the page;
       with --web, the page's alone.

   invariant oracle status [--json]
       Is the agent installed and loaded, does the interpreter its plist names
       still exist, and how old is the watcher's snapshot. A `programs` line
       (`web programs` for the page) appears when the plist's PATH cannot find
       a program the agent needs, naming it and the remedy (BUG_155). The snapshot is
       STALE when it is older than three of its own intervals, or missing: no
       watcher is writing it. Then the web page's half: its agent, installed
       and loaded, its port and interpreter; where the page serves, or that it
       waits for Tailscale, and whether the process reporting it is alive; its
       certificate (the name, when it expires and in how many days, "renewing"
       inside the last 30, a failed renewal; or NONE and why, over plain
       HTTP); the paired device count; and the last action from the audit
       log. With no
       web agent and no report, one line says how to install it. Under a fresh
       snapshot, `build` says whether the watcher runs the installed invariant
       (`current (<digest>)`, or OLDER, which a snapshot with no stamp, or one
       whose document reports a skew, is too); `web build` says the same of a
       running page (BUG_089). Exit 0
       whatever it finds: it is a query. JSON:
       {"agent": {"plist_path", "installed", "loaded", "interpreter",
       "interpreter_exists", "interval", "error", "label", "port",
       "missing_programs"}, "snapshot":
       {"path", "exists", "age", "interval", "stale", "watcher_pid"}, "web":
       {"agent": <as agent>, "page": {"path", "exists", "state", "pid",
       "running", "addresses", "port", "urls", "since", "error", "unreadable",
       "scheme", "certificate", "devices", "devices_error", "last_action",
       "build"}}, "build": {"installed": {"version", "digest", "files"},
       "watcher": {"older", "text"}, "web": {"older", "text"}}}; "older" is
       null when no process is behind the report. The snapshot also carries
       "build" and "skew".

   invariant oracle web [--port 7341] [--allow-loopback | --wait]
       Serve the dashboard to paired devices, with the TUI's confirm-first
       actions, in the foreground until Ctrl-C (ADR-008). It listens only on
       this Mac's Tailscale addresses, found with `tailscale ip`, else on
       ifconfig's tunnel interfaces, and never on the wildcard. With no
       Tailscale address it exits 1, unless --allow-loopback, which then serves
       on loopback alone. GET / is the page; GET /api/state is {"document":
       <oracle list --json>, "view", "freshness": {"source", "age", "interval",
       "stale_after", "stale", "text", "served_at", "banner"}, "jobs"}. A
       request without a paired device's token gets only a "not paired" page
       (401), and one whose Host is not this server gets 421. The page
       refreshes itself on the snapshot's interval, backs off after a failed
       fetch, and flags its rows STALE after three intervals.
       A row whose step is run or terminal has a button. GET
       /api/confirm?row=<key> shows exactly what the TUI's confirm shows (argv,
       cwd, added environment; for a terminal the launch line and the Remote
       Control name) and a nonce: single use, 120 s, bound to this device and
       this row. POST /api/act {"row", "nonce"} (JSON or a form, at most 4096
       bytes) runs it only with a same-origin Origin header, which is required
       here: 202 with a job, polled at GET /api/job?id=<id> for its exit
       status, output and elapsed time. The server scans afresh and derives the
       step itself; nothing the client sends but the row key and the nonce is
       read. It refuses what the TUI refuses (a row waiting on a prompt, an
       argv that is not invariant, a missing cwd, an unknown kind) and a step
       that changed since the confirm (409). It runs one action at a time per
       row, four at most, and audits each in <oracle home>/web/actions.log. It
       never answers a permission prompt. Each connection reads with a 10 s
       timeout and at most 40 headers (431), and at most 32 are served at once.
       A --port outside 1-65535 exits 2; an address it cannot bind exits 1.
       macOS may ask once for Local Network permission for the Python that
       serves it.
       Over HTTPS (IDEA_026, ADR-008 D19-D24): it asks Tailscale's CLI for the
       Let's Encrypt certificate of the Mac's MagicDNS name (`status --json`,
       then `cert --cert-file - --key-file - <name>`, through stdout), keeps it
       in <oracle home>/web/tls/oracle.pem, owner-only, and serves HTTPS on the
       same port at that name: https://<host>.<tailnet>.ts.net:<port>/. Then
       only that name is a Host (others get 421 naming the https URL), the
       Origin must be https, the cookie is Secure, and a plain-HTTP request gets
       only a 307 to the https name. With no certificate to be had it serves
       plain HTTP as before and says so: "PLAIN HTTP: ..." here, and a red line
       on the page and the pairing form. --allow-loopback is always plain HTTP
       and asks Tailscale nothing.
       --wait is the mode the web agent runs (ADR-008 D16): with no Tailscale
       address it waits, looking every 10 s, instead of exiting; it binds when
       one appears, looks again every 30 s while serving, listens again when
       the addresses change and closes when they go. A failed bind is retried
       every 10 s. It never binds anything outside Tailscale's ranges, and
       --wait with --allow-loopback exits 2. Each change is one line on stdout
       and in <oracle home>/oracle/web.json, which it removes when it stops.
       Under --wait the certificate is kept by the loop: it asks Tailscale again
       once fewer than 30 days remain (hourly until a newer one comes), or
       every 10 minutes while it has none, and swaps a renewal into the running
       listener with no restart. A first certificate, a lost one or a new name
       makes it listen again, over HTTPS or plain HTTP.
       Under --wait it also restarts itself when invariant changes under it
       (BUG_089): once the installed tree has changed and held still for 5 s,
       new actions and starts are refused (409, "the oracle is restarting to
       pick up an updated invariant; nothing ran"), the running ones finish,
       and then it closes, removes its report and runs the same command again
       in the same process (exit 75 if that exec fails, for launchd to start it
       again). The report carries "build", the stamp it started from.

   invariant oracle web pair [--name device] [--ttl 300] [--port PORT] [--allow-loopback] [--json]
       Issue a one-time pairing code, valid --ttl seconds, and print it with its
       link: https://<host>.<tailnet>.ts.net:<port>/pair?code=<code> when a
       valid certificate is kept (read from the file; Tailscale is not asked),
       else one per Tailscale address (http://<address>:<port>/pair?code=<code>).
       The port is --port, else the one the page reports serving on, else the
       one its agent was installed with, else 7341.
       Opening the link shows a form; its button pairs the device, which keeps
       an HttpOnly, SameSite=Strict cookie, Secure over HTTPS. Only the code's
       hash is stored.
       Without a Tailscale address it still issues the code and says so.
       JSON: {"code", "name", "expires", "links"}.

   invariant oracle web devices [--json]
       The paired devices and the count of unused codes; a device with web
       push on says "notifications on". JSON: {"devices": [{"id", "name",
       "paired", "push"}], "pending"}, "push" the device's push subscriptions
       (null when web/push.json cannot be read).

   invariant oracle web revoke ID [--json]
       Forget one device; its next request gets nothing, its web push
       subscriptions are dropped, and the others are untouched. An unknown ID
       exits 2. JSON: {"revoked", "push_dropped"}.

The other two routes into the index are automatic: ``init`` (above) and the
first SessionStart in a project, which ``invariant hook session-start``
registers after computing its response — reading first, locking only for a
missing project, skipped for ``doctor``'s probe, and swallowing any failure so
the hook's output cannot change.

``oracle list`` writes nothing anywhere: not to any project's state root, and
not to the oracle home. Neither does ``oracle tui`` itself; what a confirmed
action changes is what that command changes. ``oracle watch`` writes only its two derived files and
their lock under the oracle home (and, with web push on, each push's result in
``web/push.json``, and each end its reaper asks for in ``web/actions.log``,
ADR-042 increment 6), never under a project's state root; both derived files
are safe to delete. ``oracle web`` writes nothing
but ``web/devices.json`` under the oracle home, when a device pairs, and
``web/actions.log``, one line when an action from the page starts and one when
it ends, and ``web/push.json`` when a device turns web push on or off and when
push is first offered (its VAPID key); what a confirmed action changes is what
that command changes. ``pair`` and
``revoke`` write ``web/devices.json`` too, and ``revoke`` ``web/push.json``.
These files are created owner-only, and so is ``web/tls/oracle.pem``, the HTTPS certificate and its
key, which ``oracle web`` writes when Tailscale hands it one. ``oracle web --wait`` also writes its report, ``oracle/web.json``,
derived and removed when it stops. ``oracle install`` and ``uninstall`` are the
only commands that write outside a repository and the oracle home: the two
plists under ~/Library/LaunchAgents. The signal and recommendation tables it prints from
are in :doc:`oracle.md </architecture/oracle>`.

A gate refusal from ``pipeline advance``, ``session transition``, ``session review`` or ``session merge`` is also recorded for the oracle. The refused
rule ids go into the attention sidecar of the host bound to the session
(``blocked``, ``surface: cli``), when it has a live one. A later success from
one of those commands clears it. The command's output and exit status are
unchanged, and a failure to record is swallowed.

Host bridge
-----------

.. comp:: The host bridge commands
   :id: COMP_CMD_HOST
   :part_of: COMP_CLI_MAIN

   The command group for the hook entry point hosts call; each command's
   contract is in this section.


::

   invariant hook <event>
       Read the host's payload on stdin, evaluate the rules bound to <event>, and
       write the host's expected response on stdout. Events for Claude Code:
       session-start, user-prompt-submit, pre-tool-use, post-tool-use, stop,
       session-end, notification. `hooks install` wires all seven, in
       `.claude/settings.json` under `records.hooks: repo` or
       `.claude/settings.local.json` under `local`, where it also lists each
       path in `.git/info/exclude`, grants the store's main checkout in
       `permissions.additionalDirectories` and records it all in the receipt
       (ADR-014 D11). A second run adds nothing already wired.

       `invariant hook statusline` is not an event but Claude Code's status
       line (ADR-027 ruling 10, D24): it needs no manifest, records the
       plan's usage from its stdin's rate_limits in the oracle home, prints
       one line such as "week 41% · 5h 12%" ("usage ?" without a reading)
       and always exits 0. `invariant hooks statusline` installs it as the
       user's statusLine in Claude Code's settings.json, opt-in; another
       statusLine already there is refused (exit 2) and never replaced.

       The governing manifest is resolved from CLAUDE_PROJECT_DIR when the host
       supplies it, falling back to the working directory. The host guarantees
       that variable to its hooks; the process cwd it does not, and resolving
       from cwd alone meant a hook firing anywhere else found no manifest and
       silently disabled every gate (AUD-04). When no manifest is found at all
       the response still exits zero and never denies — a missing manifest must
       not wedge the host — but it carries the degraded marker
       (`invariantDegraded`) and says enforcement is off, instead of an empty
       verdict that read as a pass.

       That manifest is the HOST's project. A tool call (pre-tool-use or
       post-tool-use) can still be handled in another one: the one its path
       names, when that path lies in a live session worktree of another
       invariant project (ADR-011). The path is the call's `file_path`, or the
       paths its brief names when it has none. The project is the nearest
       manifest above the path, and it is foreign when its state root differs.
       The call is re-rooted only when every live-worktree match lands on one
       session. It is then evaluated and recorded there, standing in that
       session's worktree, with no host identifier, so no binding is ever
       learned across roots. A call that reaches into another project and cannot
       be placed is recorded nowhere, the host's project included. A dispatch,
       or a read that would have been docs evidence there, says so as
       PostToolUse additionalContext. The hook still exits zero and never
       denies on that account. The attention sidecar and the SessionStart
       registration stay with the host's project.

       With guidelines.ruleset configured, post-tool-use on an edit tool, once
       the edit has landed, carries the guidelines edit layer (ADR-012 D7,
       A3 increment 8 and A5 increment 3) as additionalContext, never as a
       permission decision: the edited file's new pattern and boundary findings
       with the baseline applied, then the statements of the judgement rules
       the current state's phases select for that file (off with
       guidelines.injection.on_edit false). One cap,
       guidelines.injection.max_lines, covers both, and its last line names
       `invariant check guidelines.mechanical_clean`,
       `invariant guidelines show --phase <role> --files <path>`, or both. An
       edit outside the session's tree, or one no rule covers, is silent.
       user-prompt-submit and session-start carry the turn layer, the lines
       `invariant context` prints (below). The third layer, the
       guidelines/index block, is `guidelines render`'s; when always rules
       exist and no instruction file carries it, `doctor` warns.

       A payload carrying `invariantProbe: true` is `doctor`'s liveness probe,
       never something a host sends. It is evaluated in full — same rules, same
       response — against a state store that discards every write, so a probe
       binds, records, spends and ends nothing. Only the literal `true` counts.
       It registers nothing in the oracle's index either.

       `session-start` additionally registers the project in the oracle's index
       the first time a host starts there (`via: session-start`). It never
       changes the response: a known project costs one read, and a failure is
       swallowed.

       `session.no_machine_wide_kill` (block in every profile, ADR-042 D13) is
       among the pre-tool-use rules: a shell command that signals processes
       picked by name or command line (`pkill <pattern>`, `killall <name>`,
       `kill $(pgrep ...)`, `... | xargs kill` after an unbounded listing,
       `kill -9 -1`) is denied, naming what it would have reached and the way
       to one's own processes: the pid recorded at the start. `kill <pid>`,
       `pkill -P <pid>` with the option first, and every form that only lists
       pass. It reads the command's text alone.

       Built (ADR-021 D7, increment 3). `config.rulings_by_user` (block in
       every profile) is among the pre-tool-use rules: an Edit, Write or
       MultiEdit whose result adds or changes an enforcement.rulings entry
       in a file a config level is read from, an in-repo manifest in any
       checkout, the project's store invariant.yaml or the user level, is
       denied, naming `invariant rules loosen` and `invariant rules
       carry-over`. Since ADR-032 increment 2 the same is said of an edit
       adding or changing a `ruled` entry in the configured guidelines
       ruleset, in any checkout, or the catalogue it names, a `ruled`
       inside a `retired` entry included (ruling 13), naming `invariant
       guidelines except` and `invariant guidelines loosen`. Since ADR-037
       increment 2 (DEC_ADR_037_I2) it also denies an edit that changes the
       user config's `signing` block in any way (a signer added, changed or
       removed, wait_minutes too), naming `invariant guidelines signer add`,
       and every edit of signed-rulings.jsonl beside the configured ruleset,
       in any checkout or the store's, whatever it writes: the log is
       appended only by a ruling command once its signature verified. The
       edit is applied to the file as it stands and both
       are read as YAML; a ruling removed passes, and an edit that does not
       read as YAML is denied only when it names rulings. A shell command
       writing the file is not screened, as for every edit rule; the
       terminal confirmation is what holds that route.

       Built (ADR-014 D5, increment 4b), in a store project: a path in the
       project's own store is home, attributed by the ordinary order and
       checked against the holder of its docs-lock unit; a path in another
       project's store is unplaced (reason `store`), recorded nowhere, and a
       Read of one says so. pre-tool-use first lets the session domain grant
       a free unit for a proven session, then evaluates the rules, among them
       `store.docs_lock_held`. post-tool-use records a store doc read as
       `{"path", "lease", "unit"}`. Every event except session-start refreshes
       the heartbeat of the lease the host's session holds, at most once a
       minute; a failure there changes nothing.

       Every event except session-start also updates the host's attention
       sidecar, <state root>/attention/<host-id>.json (see oracle.md for the
       per-event table). `notification` exists for that alone: its response is
       always empty, and it marks the host as waiting on a permission prompt,
       a question, or idle. A handler that raises records `degraded` there.
       These writes happen after the response is computed, except that a stop
       records `turn: ended` before its closeout runs, so a closeout the host
       cancels at the hook timeout still ends the turn (BUG_095). They never
       change the response, a failure is swallowed, and the probe writes none.

   invariant context
       Print the state projection a host would inject: current state, legal
       transitions, pending gates, outstanding residue. Useful standalone for
       debugging what an agent is actually being told.

       With guidelines.ruleset configured and a session bound, the last lines
       are the guidelines turn index (ADR-012 D7, A5 increment 2), the same
       lines UserPromptSubmit and the SessionStart greeting carry. A header
       names the phases the pipeline's state sees, the ruleset and its digest,
       how many rules are listed out of how many, and the file scope: the
       session's declared plus changed files, or no file filter, saying so when
       the changed files could not be established. Then one line per rule, id
       and title: the always rules first, whatever the phase and the files, then
       the state's own rules over the scope. Capped at
       guidelines.injection.max_lines, the last line counting what was left out
       and naming the command that prints it,
       `invariant guidelines show --phase <role> --touched` (with no pipeline,
       `invariant guidelines show`). No pipeline lists the always rules alone;
       a landing or abandon state lists nothing; nothing selected is silent. A
       ruleset that does not load is one line naming
       `invariant check guidelines.ruleset_valid`, a tree ruleset whose digest
       is not the pipeline's pin adds one line saying a verdict is refused until
       they agree, and a failure inside the projection is one line. No
       statement and no verdict standing is carried.

       In a store project, after the plan lines (ADR-014 D5, increment 4b): a
       unit another session's release passed to this one, until the session's
       next store call or `docs` command opens its span ("docs lock: <units>
       passed to this session; read it again before designing on it"); the
       units it holds; and its queue position with the holder and what
       follows. Read only, and nothing at all with no lease.

       With no session bound it prints nothing — unless a fresh, unconsumed
       handoff is recorded here, in which case it prints that note, who left it
       and `invariant session handoff --dismiss`, as the SessionStart greeting
       does. That is the backstop for a handed-off session whose prompt argument
       was lost. A note a session has claimed, or somebody dismissed, is not
       shown; an older open one is, if there is one.

``invariant context`` existing as a plain command is the point of the design.
What the model gets injected is not a static rulebook someone hopes is being
followed — it is this command's output, reproducible on demand, derived from
the recorded state.

invariant init
==============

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

.. comp:: The setup commands
   :id: COMP_CMD_SETUP
   :part_of: COMP_CLI_MAIN

   The command group for install, init, configure, doctor, uninstall, the docs
   group and the store group; each command's contract is in this section.

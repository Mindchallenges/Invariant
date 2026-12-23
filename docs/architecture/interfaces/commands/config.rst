Show and change the configuration
=================================

::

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

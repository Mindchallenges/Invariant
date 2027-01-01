The hooks
=========

::

   invariant hook <event>
       Read the host's payload on stdin, evaluate the rules bound to <event>, and
       write the host's expected response on stdout. Events for Claude Code:
       session-start, user-prompt-submit, pre-tool-use, post-tool-use, stop,
       session-end, notification, permission-request. `hooks install` wires all
       eight, in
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

       `session.heavy_run_in_turn` (block in every profile, ADR-046 D18) is
       another: a shell command that begins with the project's own test,
       coverage or build command, behind `env` and the like too, is denied,
       naming the two ways that wait their turn: `invariant pipeline test`
       (or `coverage`, `build`) for a run that is evidence, `invariant
       pipeline run -- <command>` for any other. A test file started without
       the project's parallel options passes, and so does a command that
       only names one.
       `session.no_window_close` (block in every profile, ADR-045 I7) denies
       `invariant oracle close-host --session` in an agent's shell command:
       whose work is given up is the user's to say. `questions.filed` (block in
       every profile, ADR-045 D18, DEC_ADR_045_B236B) lets the host's own
       question tool through when it asks what this task filed, in the same
       words and choices, while it is open. It denies a bare one, one answered,
       put off or asked back about meanwhile, one another conversation of the
       task asks in a dialog now, and one whose dialog Oracle could not close,
       each naming what to run instead. Where no alert reaches the user, or nothing
       can be filed, the tool works as it always did. Claude Code's tool is
       AskUserQuestion.

       permission-request is wired for that tool alone, with a day of time. It
       runs beside the open dialog (DEC_ADR_045_B236C), waits on the filed
       question, and closes the dialog when Oracle has the answer, or when the
       user asks back there or puts it off. A dialog that asks nothing filed
       is answered {} at once. post-tool-use keeps what was tapped as the
       answer and tells the agent which answer counts. What fails of this is
       recorded as `degraded`, and an answer that could not be kept is told to
       the agent.

       user-prompt-submit keeps the hash and time of the window's last twenty
       prompts, never a word, by which `invariant ask answered` knows that a
       person typed an answer. The turn's lines, and `session resume`, name
       each question of the session that is open, or answered and not read,
       with the command to run.

       `session.shared_file_asked` (block in every profile, ADR-046 D13)
       applies only while a batch is on: an edit in a session's own worktree
       of a file another task holds is denied until it was asked for, naming
       that task and `invariant session patch ask`. A file nobody holds is
       the session's from that call on. With no batch the hook looks whether
       one file exists and does nothing else. A record that cannot be read
       is said and lets the edit through. In a batch, post-tool-use and the
       turn's lines also carry what another task asked, sent or answered.

       Built (ADR-051 increment 1, DEC_ADR_051_D8): post-tool-use and the
       turn's lines also carry one sentence once the conversation's temporary
       folder is over storage.tell_above ("invariant: your temporary folder
       holds at least 12 GB. Delete what you no longer need there: nobody
       does it for you."), and again after each further as much. Only the
       conversation itself is told, no helper of it. The hook reads what the
       watcher's last look kept and measures nothing. A probe tells nobody.

       Built (ADR-021 D7, increment 3). `config.rulings_by_user` (block in
       every profile) is among the pre-tool-use rules: an Edit, Write or
       MultiEdit whose result adds or changes an enforcement.rulings entry
       in a file a config level is read from, an in-repo manifest in any
       checkout, the project's store invariant.yaml or the user level, is
       denied, naming `invariant rules loosen` and `invariant rules
       carry-over`. Since ADR-032 increment 2 the same is said of an edit
       adding or changing a `ruled` entry in the configured guidelines
       ruleset, in any checkout, or the catalogue it names, a `ruled`
       inside a `retired` entry included (ruling 13), saying that the command
       which gives a ruling writes it. Since ADR-037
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

       A denial, a question put to the human and a turn that may not end say, after
       what each rule found, how it can be settled (DEC_ADR_044_I2): what follows if
       it is let through, then two lines a way, its title with when it is right and
       what to type.

       Since ADR-045 increment 17 it also denies an edit that loosens a
       locked setting, in every file a config level is read from: a
       project's own in any checkout, each level of a store's file, and the
       user's own keys and defaults. It names both values and the
       `invariant config set` line that asks the user. An edit whose result
       does not load passes, since nothing holds then; the next one is
       compared with what was last committed. An edit of accepted.json, or of
       the signed log beside the settings, is denied whatever it writes.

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

.. comp:: The host bridge commands
   :id: COMP_CMD_HOST
   :part_of: COMP_CLI_MAIN

   The command group for the hook entry point hosts call; each command's
   contract is in this section.

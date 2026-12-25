Rules, steps, privacy scan, stand down and override
===================================================

::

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

Stand down and override
-----------------------

::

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

       `config.rulings_by_user` takes no override (DEC_ADR_044_I2): a pass over
       it would be an agent writing the user's own word. Exit 2, nothing written;
       the refusal names `invariant config set <key> <value> --to <signer>`.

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

Tests, coverage and receipts of a session
=========================================

::

   invariant pipeline test [--phase <state>] [--selector <sel>]... [--ecosystem <eco>] [--json]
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
       for the same reason as above. With no --selector each declared
       ecosystem's whole suite runs, in declared order, one record each, going
       on after a red one; --ecosystem runs one alone (DEC_ADR_045_I3). An
       ecosystem the project does not declare, or one whose command is not
       set, is refused before anything runs. --json is {"runs": [...]} where
       several ecosystems are declared, and one run's object where one is
       (ADR-013; manifest.md, "Several ecosystems").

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

   invariant pipeline coverage [--selector <sel>]... [--ecosystem <eco>] [--json]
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
       not ignore, by content, kept with that ecosystem's run in the record's
       `coverage_runs`. That record is the gate receipt `pipeline receipt`
       reads. With no --selector and no --ecosystem every declared ecosystem is
       measured, but one that has nothing to cover.

   invariant pipeline receipt
       Whether the coverage run on record still vouches for the tree (ADR-026
       D2): compliance-reviewer's fast path. Reads the record and writes
       nothing. MATCH, exit 0, when a coverage run is on record and signed its
       tree, the tree held still for the whole run, the tree now has the same
       commit and digest (new, modified and deleted files alike), the run's
       suite passed and coverage.meets_floor passes now, acknowledgements
       applied; with several ecosystems, for each that has a coverage run or
       owns a touched source file. It then prints the run's command, scope, suite counts and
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

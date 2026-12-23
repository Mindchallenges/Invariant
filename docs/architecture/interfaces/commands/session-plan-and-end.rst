The plan, the decisions and the end of a session
================================================

::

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

Sync, reap, tear down and list
------------------------------

::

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

       Built (ADR-046 D16, D17, increment 6): it keeps account of what came
       in (`syncs`, on the session) and carries over each verdict whose
       ground did not move. It says how many files came in, which rules are to
       be judged again, and what else is owed before the merge, with the
       line to run. It needs no turn; one the session has is kept. A stopped
       rebase names the files where both changed the same lines. The project's
       common files, and those this session shared with another task, are
       named apart from the others: only they may be brought together by
       hand, with `git rebase`, and nothing is carried over then.
       --json carries `came_in` (every file), `verdicts` ({carried,
       judge_again}, rule ids) and `owed` ([{gate, message, run}]).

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

Adopt, resume, hand off and report
==================================

::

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

The next session, the brief and the report
------------------------------------------

::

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
       did not bind is never ended: it is told to bind where a line may
       be typed (ADR-038 B198), else you are told; it is waited for once more, then left running with its entry failed "unbound, needs
       attention", ADR-042 D9), its entry marked
       failed with the reason after a second; then this window ends (the
       prompt stamp, the same claude, end_then_close_tab, a claude still
       running oracle.chain.kill_after seconds after its SIGTERM killed,
       ADR-042 D2), or, when the
       person typed in it since, a line asks it to close with `invariant
       oracle close-host`. Withheld, nothing runnable or unbound, one
       notice and, where a line may be typed, one in this window say why,
       and it stays.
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

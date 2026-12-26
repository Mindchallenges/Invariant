invariant oracle: windows
=========================

::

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

   invariant oracle close-host --session ID [--json]
       Close the window of a session that is still open (ADR-045 I7), by the
       same path. The session stays, unfinished. A fresh scan says whether it
       may go: exit 1, nothing done, while its window works or asks something,
       is closed already or cannot be told, where Claude Code has no record of
       its process, where another live session uses it, and where the chain
       follows the session, since the chain would open it again (put the task
       back, or say that it is done). It is asked for by the user alone:
       `session.no_window_close` blocks the command in an agent's shell call,
       in every profile. JSON: {"session", "lines"}.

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

   invariant oracle start-session PROJECT [--prompt TEXT | --prompt-file FILE] [--name LABEL] [--if-named NAME] [--model MODEL] [--effort LEVEL] [--sign [--by SIGNER]] [--dry-run] [--json]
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
       What the app begins it with (ADR-045 I26D): --prompt-file reads the
       first prompt from FILE, so that it is no argument of this command: its
       line breaks kept, at most 4000 characters, looked through for private
       text by the project's own patterns. With --prompt, empty, longer, no
       such file, no UTF-8 text or a NUL in it: exit 2; private text: exit 1;
       the file is read before anything waits. No error repeats the message:
       the line to run by hand has "$(cat FILE)" in its place.
       --if-named NAME opens the window only under that name; another one now
       is exit 1. --sign asks for your passkey on the oracle page before it
       opens, whatever the model; one signature covers the name, the project,
       the model, the effort and the first prompt. Without a signer, declined,
       not signed in time, or with the name taken by then (the signature is
       kept unspent): exit 1. The signed record goes to this Mac's log
       (~/.invariant/signed-rulings.jsonl). --by names the signer where there
       are several; alone it is refused (exit 2). With --dry-run nothing is
       asked. Without --sign nothing is asked, whatever the model: at the Mac
       that is as it was. JSON gains "written", true once the window counts;
       refused with --sign, {"written": false, "refused", "request",
       "signed"}, as the queue's commands answer.

   invariant oracle next PROJECT [--json]
       Built (IDEA_057, ADR-027 increment 1). What the oracle would start next
       in one registered project, and every reason, read-only; it starts
       nothing. PROJECT is matched as `projects remove` matches; one the index
       does not name, or a root that lost its manifest, is refused (exit 2).
       It reads the project's queue (`invariant queue`), its open backlog items
       in a ready state, `oracle.chain` and one scan of its sessions and
       windows, and prints the verdict: start (auto or propose), wait, paused
       or idle, the candidate (the queue's head, else the backlog's first
       ready item by priority, tier and id) and why (oracle.md, "What runs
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
       with the reason), DEC_ADR_027_D63, D65. While a batch is on
       (`oracle chain parallel`) it prints that instead, as `oracle chain
       status` does; JSON: {"project", "verdict": "side_by_side", "batch"}.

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

``hosts/claude_code_launch``
============================

.. comp:: ``hosts/claude_code_launch``
   :id: COMP_HOSTS_CLAUDE_CODE_LAUNCH
   :part_of: SUB_HOSTS

   **Owns:** starting a new Claude Code session, the one place the library
   spawns a host (ADR-005): the launch file, which enters the main checkout
   itself (ADR-005 D8), the claim token, the Terminal window, the successor
   watch, which counts a successor only in the main checkout, and the probe
   and seams the CLI injects into the oracle; since ADR-027 increment 2b the
   ``TerminalTyper`` that types a stalled chained session's one "continue"
   into its tab, never into a tab where only a shell runs. Every plan's
   ``--model`` and the refusal of a model ``claude`` would misread or the
   forbidden list holds (``require_allowed_model``, :need:`DEC_ADR_030_D6`);
   the CLI resolves which model (``_window_model``). The host's effort levels,
   lowest first (``EFFORT_LEVELS``, the values ``claude --effort`` takes),
   every plan's ``--effort`` after ``--model``, and the refusal of a level
   the host does not know (``require_known_effort``); the CLI resolves which
   level (``_window_effort``, :need:`DEC_ADR_039_D4`, :need:`DEC_ADR_039_I1`). Since ADR-031 increment 6
   (:need:`DEC_ADR_031_D16`, :need:`DEC_ADR_031_I6`), a plan given a
   ``TerminalTabs`` writes its ``arm_lines`` at the end of the launch file and
   sets ``INVARIANT_TAB=self_closing`` on the typed line (a ``HOST_MARKERS``
   name, so no other window inherits it); the launch file pauses only for a
   failed start (``LAUNCH_PAUSE_SECONDS``). Since ADR-042 increment 4
   (:need:`DEC_ADR_042_I4`), ``plan_launch``'s ``self_closing`` marks the
   typed line ``INVARIANT_TAB=self_closing`` with no arm lines, for a window
   whose host ends it with the launch file (a tmux session); the
   ``Launcher`` port has a second implementation, ``hosts/tmux``'s. Since
   BUG_202 (:need:`DEC_ADR_042_D12`), the launch file's path holds no user id
   and no word: the folder (``launch_dir``, ``user_folder``) is sixteen
   capital letters derived from the user id, the file eight random ones; and
   the sweep of both that folder and the ``invariant-handoff-<uid>`` folder of
   earlier versions beside it.

   **Never does:** decide whether a session may hand off; ``domains/session``
   does.

``CLI -. launches and watches the successor through .-> CCLAUNCH`` is the same
shape as the telemetry injection and the newest dotted arrow: ``session handoff``
is the one command that STARTS a host process, and the CLI is where the
host-specific launcher — and the watch that proves the launch started
something (BUG_075) — is chosen and handed the plan. The domain never sees it — ``domains/session`` vets
the note, derives the next session's name and records the handoff, and the
launch is a value the CLI builds from those answers and passes down (ADR-005
D3). ``SESSION --> PRIVACY`` is drawn for that vetting: the note is scanned with
the project's own ``PrivacyScanner`` before it is recorded or handed to a host
whose transcript this library cannot scrub.

``CC -. reads the claim token named by .-> CCLAUNCH`` is horizontal, between two
modules of one host, and carries one name: ``HANDOFF_ENV``. The launcher sets
that variable in front of ``claude`` with a token naming the recorded note, and
``claude_code`` reads it back — from the environment the hook subprocess
inherited from its host — on the PostToolUse that binds the host's first
``session start`` or ``resume``, then asks ``domains/session`` to mark that note
claimed (IDEA_008, ADR-005 D6). One constant imported, rather than one string
spelled twice, because a launcher that writes a variable the reader no longer
looks for fails silently: the note just goes on being offered. The token's
FORMAT is not host knowledge and lives with the domain that parses it
(``handoff_token``); the arrow is dotted because what crosses it is a name, not
a call.

``claude_code_launch`` is the third module for the same host, and the third
relationship: ``claude_code`` drives a running host, the telemetry reader reads
back what one wrote, and this one STARTS one. It turns a handoff into a
``LaunchPlan`` — the ``claude --name <slug> --remote-control <slug> "<note>"``
argv, a *launch file* that enters the main checkout and holds that whole
command, the
``exec env -u <marker> … INVARIANT_HANDOFF=<token> /bin/sh <launch file>``
line quoted with ``shlex`` (the token is set only once the note is recorded), and
the AppleScript that types that line into a new macOS Terminal window — and
``TerminalLauncher`` runs ``osascript`` on it. Claude Code has no flag for a
working directory or a window, so those two are this module's. The CLI reaches
it through one replaceable function, which is how the suite keeps every test
from opening a window (ADR-005).

**The note never rides the typed line (BUG_075).** ``do script`` TYPES the line
into the new window's tty before its shell has started line editing, and a tty
in canonical mode keeps at most ``MAX_CANON`` bytes of a line — 1024 on macOS.
A note over about 540 bytes was cut mid-quote and no ``claude`` ran. The note now
goes into the launch file: a short ``/bin/sh`` script, written by
``plan_launch`` with ``mkstemp`` (mode 0600) into ``launch_dir()`` — a directory
under the user's temporary directory, mode 0700 and proved to be the user's
own, never under the project, so the file cannot be committed. The script
removes itself, changes into the main checkout and then runs ``claude``, so
the note leaves the disk the moment the successor holds it, and it stays ONE
positional argument — the initial prompt — quoted by ``shlex`` as before.
The typed line ``exec``\ s the
launch shell, so the window's own shell is replaced and the window ends
with Claude (IDEA_035); the launch file runs ``claude`` as its child so that a
failed start (a non-zero exit up to 128 within ``LAUNCH_PAUSE_SECONDS`` of
starting) can pause for Return at the terminal before the window goes, and
exits 0 on every path that ran it. Since ADR-031 increment 6
(:need:`DEC_ADR_031_D16`), a plan given a ``TerminalTabs`` (the CLI passes
Terminal.app's) ends the launch file with the port's arm lines: the helper
names the window whose tab holds the file's tty, starts a detached settle
that closes that tab once it is empty, and the file exits, so no "[Process
completed]" tab is left whatever ended Claude; the typed line carries
``INVARIANT_TAB=self_closing`` so the closers leave that tab to it. A program reads the file, not the window's shell, so the line means the
same in zsh, bash or fish. The typed line no longer grows with the note, and
``plan_launch`` refuses one that would still exceed ``MAX_CANON`` (only a very
long launch-directory path can) rather than let the tty cut it.

**The launch file enters the checkout, not the typed line (BUG_129, ADR-005
D8).** ``do script`` types the line before the window's shell has started,
so a start-up step that reads the terminal — oh-my-zsh's update prompt
runs ``read -r -k 1`` — can eat its first characters. The line once began
``cd <main> &&``: with the ``c`` eaten, zsh ran oh-my-zsh's ``d`` (``dirs``),
which succeeds without moving, and ``claude`` started in the home
directory. The typed line now begins with ``exec`` and carries no ``cd``, so
a line missing any of ``exec`` names no command and runs nothing, and one
missing more either fails or runs the launch file, whose
``cd -- <main> || { …; exit 1; }`` decides the directory alone. A checkout
the file cannot enter prints ``LAUNCH_NO_CHECKOUT`` and exits 1 without
running ``claude``. A launch file nobody
ran is removed by the CLI when the launch fails, and any older than
``LAUNCH_FILE_TTL_SECONDS`` is swept the next time one is staged. A preview plan
(``stage=False``, for ``--dry-run`` and refusals) writes nothing, and ``by_hand``
carries the self-contained line, note inline, for a person to paste into a
shell that is already up. ``LaunchPlan`` itself refuses an argv without
``--remote-control <name>``: Remote Control is not optional.

**A launch counts only once a successor is seen alive, in the main
checkout.** Terminal accepting the script proves nothing about what the
window then runs. ``SuccessorWatch`` is
a third seam, reached through ``_handoff_successor``, and the real
``ProcessTableWatch`` reads ``ps -axo pid=,command=``: before the launch, for the
sessions of that name already running, which are never counted; after it, for
a NEW process whose argv runs ``claude`` with both ``--name <slug>`` and
``--remote-control <slug>``, within ``SUCCESSOR_TIMEOUT_SECONDS``, and still there
``SUCCESSOR_GRACE_SECONDS`` later. It then counts only where the plan asked
it to start (BUG_129): ``process_cwd`` reads its working directory, and
``same_directory`` compares it with the main checkout as files, so a link or
another spelling of the same directory still counts. One elsewhere, or one
whose directory cannot be read, raises ``SuccessorNotPlaced``, naming its
pid and place; the process is left running for its user to close
(ADR-005 D8). Without a placed successor the handoff exits non-zero, the
launch file is removed, and the closer is never reached. The suite replaces
the watch everywhere with one that finds nothing, matching a stub launcher
that starts nothing; a test about the launch that worked says so.

.. mermaid::

   sequenceDiagram
       participant CLI as cli (session handoff)
       participant L as claude_code_launch
       participant T as Terminal window
       participant C as successor claude
       CLI->>L: plan_launch(stage) writes the 0600 launch file
       CLI->>L: watch.running(slug) before the launch
       CLI->>L: launcher.launch(plan)
       L->>T: osascript do script "exec env -u … /bin/sh <file>"
       T->>C: /bin/sh <file> (in place of the tab's shell): rm the file, cd -- <main> or exit 1, run claude --name --remote-control "<note>"
       C-->>T: claude exits: a failed start (1 to 128, within 30 s) at a terminal waits for Return
       T->>T: the arm helper names the window of its tty, starts the detached settle; exit 0; the settle closes that tab once empty
       CLI->>L: watch.wait_for(slug, cwd=main) — new pid, alive after the grace, in the main checkout
       alt successor alive in the main checkout
           CLI->>L: closer.close(CLAUDE_PID) unless --keep-open
       else none, or one elsewhere or unreadable (SuccessorNotPlaced, left running)
           CLI->>L: plan.discard(), exit 1, nothing signalled
       end

The module also owns ``HOST_MARKERS``: the variables a running Claude Code
session sets for its children — ``CLAUDECODE``, the ``CLAUDE_CODE_*`` session
markers, ``CLAUDE_PID``, ``AI_AGENT``, and ``CLAUDE_EFFORT`` and ``GIT_EDITOR``,
which it exports for its own tool shells — and ``COLORTERM``, which Terminal.app
never sets. ``handoff`` runs inside a host session, so without this the successor
inherited them and started as that session's child, with transcripts off and
colour its terminal could not draw (BUG_068), its effort level pinned, and
``GIT_EDITOR=true``, which makes git skip the editor, so a ``git commit`` without
``-m`` finished silently (BUG_069). They are removed twice from one
list: ``env -u`` on the typed line, which cleans the successor even when
Terminal.app is already polluted, and the environment ``osascript`` is run with,
which keeps a Terminal.app the launch starts clean for every window opened
afterwards. The list is named rather than matched by prefix because
``CLAUDE_CODE_`` also prefixes the user's own configuration, which the new
window's login shell re-exports before the typed line runs. The typed line
also unsets ``INVARIANT_HANDOFF`` (``LAUNCH_UNSET``), before setting a token of
its own when the launch recorded a note, so a window opened from a host that
was itself handed off never claims that host's note.

The plan is shared. ``session handoff``, the oracle dashboard's terminal step,
``oracle start-session`` (ADR-009 D16) and ``session next``'s hand-over
(ADR-038, through ``start-session``'s own two steps) open their window through
one CLI function, ``_open_claude_window``, over this module's ``plan_launch``, launcher
and successor watch. The first prompt is optional, and a plan refuses an
argv that carries a permission flag (``require_default_permissions``), as it
refuses one without Remote Control: every window invariant opens runs
Claude in its default permission mode.

It also ends the host that ran the handoff, once the launch has succeeded —
that is, once the watch has seen the successor alive (IDEA_009, BUG_075). ``HostCloser`` is a second seam beside ``Launcher``, reached through
``_handoff_closer`` the way the launcher is through ``_handoff_launcher``, and the
suite replaces it everywhere, so no test signals a process. The real
``DetachedCloser`` lives in the CLI layer (``cli/host_close``), because it joins
this module's facts to the oracle's ``closehost``, which neither layer may
import from the other. It starts ``python -m invariant.cli.host_close`` in a
session of its own, holding none of the command's streams: ``ps`` on
``CLAUDE_PID`` at once, ``sleep CLOSE_DELAY_SECONDS``, ``ps`` again, and only for
the same ``claude`` (same start, same tty) ``closehost.end_then_close_tab``,
the panel Close's own SIGTERM, wait and Terminal tab close (BUG_100). The
check runs at kill time because a pid can be reused while it sleeps. The CLI checks once
too, before scheduling, so a missing or foreign pid is reported instead of
being left to fail silently. ``CLAUDE_PID`` is read as ``HOST_PID_ENV``, a constant
of its own: the same spelling is in ``HOST_MARKERS``, but there it is a value the
successor must not inherit, and here it is the process to end.

The oracle's close of a leftover host (ADR-009 D15) reuses this module's
process primitives, ``process_facts`` and ``is_claude_process_name``, for its own
check at the moment it acts, and adds two of its own: ``runs_in_terminal_app``,
which walks the parent chain for Terminal.app, and ``TerminalTabCloser``, which
runs ``TERMINAL_TAB_SCRIPT`` through ``osascript`` with the tty as the script's
argument, never as its text. It closes a Terminal tab only once Claude has
exited and only a login shell is left in it. Since BUG_100 the handoff's
closer closes the old host's tab through the same ``end_then_close_tab``
(ADR-005 D7, amended), and ``host_close.claude_code_seams`` is the one place
both get Claude Code's seams from. Since ADR-031 increment 6 that close is
the fallback for windows invariant did not launch: ``end_then_close_tab``
reads the process's ``INVARIANT_TAB`` before the signal, and a window that
closes itself is left to do so.

``TerminalTyper.draft`` puts no line down (:need:`DEC_ADR_038_B198`): Terminal's ``do
script`` ends every text with a Return, so none can be looked at before it is sent. It
answers ``no_draft`` with the reason, and nothing is typed.

.. _adr-005:

ADR-005 — A session hands off by recording a note and launching its successor
=============================================================================

.. dec:: A session hands off by recording a note and launching its successor
   :id: DEC_ADR_005
   :status: accepted
   :affects: COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   - **Status:** Accepted
   - **Date:** 2026-10-19
   - **Supersedes:** nothing. Builds on ADR-004 (a session outlives its host) and
     ADR-003 D4 (what ``hosts/`` own).
   - **Amended by** (built in ADR-031 increment 3, :need:`DEC_ADR_031_I3`) :ref:`ADR-031 <adr-031>` (2026-11-22): ``session
     handoff`` is deprecated. It keeps working for the user's own context
     resets, no shipped agent or template names it, and a later ADR removes
     it once nothing uses it (:need:`DEC_ADR_031_D11`).

Context
-------

ADR-004 made a session outlive the host session that started it, and named the
continuation: ``session resume``. What it left to prose is the moment between two
host sessions. The ending session writes a terse keyword line — what was done,
what is next, what carries over — and a human pastes it into a new terminal,
types ``claude``, and remembers to name the session. In a consuming project the
step happens after merge and teardown, so by then no live session exists to
hold the line, and the only record of what comes next is a chat message.

That is the shape this library exists to remove: a step that is remembered or
not, with nothing recording which. The maintainer settled what the command
does by questionnaire — the ending session passes the note, invariant
privacy-scans and records it, derives the new session's name from the note's
``next:`` item, and opens a new macOS Terminal window in the main checkout
running ``claude --name <slug> --remote-control <slug> "<note>"``. This record
holds the decisions that implementing it required and that the questionnaire
did not reach.

It is also the first command that starts a host process. Every earlier contact
with a host is a hook it calls, a file it reads, or a transcript it wrote.

Decision
--------

``invariant session handoff --note "<line>" [--name <slug>] [--dry-run]`` vets
the note, settles the name, refuses what cannot launch, records the handoff on
the session record, and only then launches. Nothing is written on any refusal.

Decisions recorded
------------------

.. dec:: The note is vetted by the existing privacy scanner and recorded on the session record
   :id: DEC_ADR_005_D1
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   The note is scanned with ``PrivacyScanner.from_manifest``, the project's own
   patterns and allow list, and a finding REFUSES with the findings redacted. The
   exemption marker is refused outright: in a document it marks a place a reviewer
   can see, and in a one-line note it would exempt the whole note from the only
   scan it gets. A note is one line and bounded.

   It is recorded as ``Session.handoffs``, a list on the per-session document,
   for the reasons ADR-004 D3 gives for the plan: per-session, small, read beside
   the state it qualifies. No new store, and the round-trip contract (BUG_061)
   carries the field across builds that predate it.

   *Rejected:* a project-level handoff file. A second store for one list, outside
   the session it describes, and the first thing to drift from it.

.. dec:: A handoff is an event, not an edge; every state may hand off
   :id: DEC_ADR_005_D2
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   A handoff changes nothing the session machine governs — no worktree, branch or
   gate — so it is legal in every state, ``torn_down`` and ``abandoned`` included,
   and the machine is unchanged. It is recorded the way ``resume`` is: a standstill
   row in ``history`` carrying ``handoff: <name>``. A finished session is saved and
   not re-registered, because the registry indexes sessions in flight.

   Which session hands off, most reliable first: an explicit ``--id`` or
   ``INVARIANT_SESSION_ID``; a session the call PROVES (the attribution routes other
   than ``origin``); otherwise the most recently moved session registered at or
   above the working directory, in any state, preferring one bound to this host
   now or earlier. The last is a guess, so the command prints which session it
   recorded on.

   *Rejected:* a ``handed_off`` state. It would need an edge out of every state,
   including the terminal ones, to model something that is not a position in the
   lifecycle.

.. dec:: Launching lives in a third Claude Code host module, behind a seam
   :id: DEC_ADR_005_D3
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH

   ``hosts/claude_code_launch`` builds a ``LaunchPlan`` — the ``claude`` argv, the
   ``cd <main checkout> && …`` shell line (amended by D8: the launch file enters
   the checkout, and the typed line carries no ``cd``), and the AppleScript that types it into a
   new Terminal window — and ``TerminalLauncher`` runs ``osascript`` with the script
   as one argument. The CLI reaches the launcher through one function,
   ``_handoff_launcher``, which the suite replaces for every test, so no test opens
   a window.

   It is a sibling of ``claude_code`` and ``claude_code_telemetry`` rather than part
   of either because it is a third relationship with the same host: ``claude_code``
   DRIVES a running host, the telemetry module READS BACK what one wrote, and this
   STARTS one. The domain stays host-agnostic: it vets, names and records, and
   never learns that a terminal exists.

   Quoting is two layers with one owner each: ``shlex`` for the shell, and
   AppleScript's two string escapes for the literal. The suite proves the
   composition with a real shell handing a fake ``claude`` the note byte for byte,
   and with ``osascript`` reading the literal back unchanged.

   ``claude`` is resolved from PATH and its absolute path is typed, since the new
   window's login shell builds its own PATH. A non-macOS host is refused with the
   command printed to run by hand; another ``host.kind`` is refused; ``--dry-run``
   prints the plan and needs neither macOS nor ``claude``.

   *Rejected:* passing the note through a temporary file. It leaves the note on
   disk with a lifetime nobody owns, and the two quoting layers are provable
   without it.

   *Note (BUG_068, implementation detail, not a new decision):* the launch runs
   inside a Claude Code session, and its host markers — ``CLAUDECODE``, the
   ``CLAUDE_CODE_*`` session variables, ``COLORTERM`` — reached the successor through
   ``osascript`` and the Terminal.app it started, so the successor ran as a child
   session with transcripts off. ``claude_code_launch.HOST_MARKERS`` names them, the
   typed line runs ``claude`` through ``env -u <each>``, and ``osascript`` is run with
   them removed. A named list rather than a prefix match, because ``CLAUDE_CODE_``
   also carries the user's own settings; ``env -u`` rather than shell syntax,
   because the window's shell is the user's. The two quoting proofs cover the new
   line unchanged. BUG_069 added ``CLAUDE_EFFORT`` and ``GIT_EDITOR`` to the list:
   Claude Code sets both for its own tool shells, and ``GIT_EDITOR=true`` makes git
   skip the editor, so the successor's window committed without one. Same
   mechanism, two names the first list missed.

.. dec:: The name is derived from the next: item, deterministically
   :id: DEC_ADR_005_D4
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_DOMAINS_SESSION, COMP_HOSTS_CLAUDE_CODE_LAUNCH

   The text after ``next:`` up to the first separator (``·``, ``•``, ``|``, ``;``, an
   arrow, or the next ``label:``), with ``BUG_`` / ``IDEA_`` type prefixes dropped,
   lowercased, split into alphanumeric words, kept to six words and 48
   characters, and cut at a word. ``--name`` overrides and is only normalised. No
   ``next:`` item and no ``--name`` is a refusal: a session named after nothing is one
   nobody can find again.

.. dec:: The latest fresh handoff is surfaced where nothing is bound
   :id: DEC_ADR_005_D5
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_CORE_RULES

   ``SessionStart`` and ``invariant context`` show the newest handoff recorded here
   when no session is bound — the turn a handed-off session starts on — as the
   backstop for a prompt argument that did not arrive. Fresh means younger than
   ``session.plan_stale_days``, derived on every read, so nothing has to run for an
   old note to stop being offered. Amended by D6: a CONSUMED note is skipped, and
   the newest open one answers instead.

.. dec:: A launched session claims exactly the note its launcher named (amendment, IDEA_008)
   :id: DEC_ADR_005_D6
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_CORE_RULES, COMP_CMD_SESSION

   *Added after acceptance, from the follow-up the Consequences below named; the
   claim signal, the dismiss form and the storage were settled by the maintainer
   on IDEA_008 and are recorded here rather than in a new ADR because they extend
   D3 and D5 without reversing either.*

   The launcher prefixes ``claude`` in the typed line with
   ``INVARIANT_HANDOFF=<session-id>:<at>``, naming the note it just recorded. A
   hook subprocess inherits the environment its host was started with, so on the
   PostToolUse that binds that host's first ``session start`` or ``session resume``
   the Claude Code adapter reads the token and the session domain marks that one
   note consumed — on the binding path, never at ``SessionStart``, which must not
   write. The first claim wins; later ones with the same token do nothing.

   ``session handoff --dismiss`` retires the note the greeting is showing, recorded
   as ``dismissed`` rather than ``claimed``. Staleness by ``session.plan_stale_days``
   is unchanged.

   The marker is a ``consumed`` key on the handoffs entry — when, how, and the
   consuming invariant and host session — so an entry without it reads as
   unconsumed and the round-trip contract needs nothing new. It is written onto
   the handing-off session's record as a standstill row, the shape D2 gave the
   handoff itself: saved, not re-registered, no gate.

   *Rejected:* consuming every note recorded before a start or resume ("any start
   after ``at``"). It silences a note on behalf of whatever unrelated session
   happens to start next in the project, and it needs no evidence that the
   starting session had anything to do with the note. A note launched by hand
   carries no token and leaves only by dismissal or staleness.

   *Rejected:* reading the new host's session name instead of a token. Hooks are
   not told it, and two hosts launched from two handoffs would be told apart only
   by a name somebody may have overridden.

.. dec:: The launching host ends once its successor is running (amendment, IDEA_009)
   :id: DEC_ADR_005_D7
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_CLI_HOST_CLOSE

   *Added after acceptance. The maintainer settled the four decisions on IDEA_009,
   and they extend D3 without reversing it, so they are recorded here rather than
   in a new ADR, as D6 was.*

   Only a launch that succeeded ends the old session. A dry run, a refusal and a
   failed launch leave it running, so the user is never left without a session.
   After the output is printed, the Claude Code process named by ``CLAUDE_PID``,
   which Claude Code exports to its tools, is sent SIGTERM ``CLOSE_DELAY_SECONDS``
   later. ``--keep-open`` opts out. A pid that is missing, unusable or not ``claude``
   is reported, and nothing is signalled.

   The delay is a detached, bounded ``sleep N; <check>; kill -TERM <pid>``, and
   nothing outlives it. ``N`` is 20. IDEA_008's claim and record land before the
   launch, so only two things are still in flight when the command returns: the
   output, which the host shows when the tool call ends, and the PostToolUse hook
   that records the call. The hook is installed with a 15-second timeout, so 20
   seconds covers its whole budget. The suite reads the installed timeout back and
   fails if the delay stops exceeding it. The check, ``ps -p <pid> -o comm=`` naming
   ``claude``, runs immediately before the signal as well as before scheduling,
   because a pid can be reused while the script sleeps. The process is signalled
   and the window is not closed, so this works in any terminal and over Remote
   Control.

   The closer is a seam beside the launcher (``_handoff_closer``), and the suite
   replaces it for every test.

   *Rejected:* closing the Terminal window through AppleScript. It ends the shell
   along with the host, does nothing over Remote Control, and needs the window to
   be the one the host runs in, which nothing here knows.

   *Note (2026-10-25):* ADR-009 D15 departs from this rejection for one other
   case only, a confirmed close of a leftover host from the oracle, where the
   person asked for that window to be gone, its tty is known, and the tab is
   closed only once Claude has exited and nothing but its shell is left. The
   handoff closer is unchanged.

   *Amended by BUG_100 (2026-10-28):* the rejection above is withdrawn for the
   handoff too. Every handoff left one more idle window at a shell prompt, and
   the maintainer asked for the old session to end itself window included.
   Each objection is met by the panel Close's own rules, which the handoff now
   reuses rather than restates: the tab is closed only after Claude has
   exited, so the shell is ended only once nothing but it is left; over
   Remote Control, in another terminal or an editor there is no Terminal.app
   tab, and Claude still ends while the window is left as before; and the
   window is known, because its tty and whether Terminal.app owns it are read
   from the process itself, the parent chain before the signal. The closer is
   no longer a shell ``sleep; check; kill``: it is a detached invariant process
   (``cli/host_close``) that describes the pid when it starts and again at kill
   time, ends only the same ``claude`` (same start, same tty), and then runs
   ``closehost.end_then_close_tab``, the one SIGTERM, bounded wait and settled
   ``TERMINAL_TAB_SCRIPT`` close the oracle uses. Nothing else in this decision
   changes: the delay, ``--keep-open``, and which launches end the old session.

   *Note (IDEA_035, implementation detail, not a new decision):* the window a
   launch opens now ends with its Claude. The typed line ``exec``\ s the launch
   shell, so no shell prompt is left behind in any launched window; the
   launch file runs ``claude`` as its child and, when Claude fails (a non-zero
   exit up to 128) at a terminal, waits for Return so a start-up error stays
   readable, then exits 0. This composes with the closer above without
   changing it: after its SIGTERM the launch file exits at once (a signal's
   status is above 128), the window ends by the user's Terminal profile, and
   the tab script finds no tab, or a finished one holding only a shell, which
   it closes. The ``no_tab`` outcome now reads as a window that closed with
   Claude. The by-hand line is never ``exec``-ed.

   *To be amended by ADR-031 (accepted 2026-11-25):* the closer gains a second caller, a
   final ``session teardown``, which ends its own window through the same
   detached process once its last turn is over and the person's prompt
   count is unchanged (:need:`DEC_ADR_031_D4`, :need:`DEC_ADR_031_D5`). The
   handoff's use of it is unchanged.

.. dec:: The launch file enters the main checkout, and a successor counts only there (amendment, BUG_129)
   :id: DEC_ADR_005_D8
   :status: accepted
   :part_of: DEC_ADR_005
   :affects: COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_CLI_MAIN

   *Added after acceptance, from BUG_129. It extends D3 and D7 without
   reversing either, so it is recorded here rather than in a new ADR, as D6
   and D7 were.*

   ``do script`` types the line before the window's shell has started, so a
   start-up step that reads the terminal can eat its first characters.
   oh-my-zsh's update prompt (``read -r -k 1``) ate the ``c`` of
   ``cd <main> && exec …``; zsh ran its ``d`` alias (``dirs``), which succeeds
   without moving, and the successor started in the home directory. The watch
   matched its flags, so the handoff counted it and ended the parent.

   **The launch file decides the directory.** It runs
   ``cd -- <main checkout> || { <message>; exit 1; }`` after removing itself
   and before ``claude``, so where ``claude`` starts never depends on the
   typed line arriving whole. A checkout it cannot enter ends it with status 1
   and ``LAUNCH_NO_CHECKOUT``, which a default Terminal profile keeps on
   screen.

   **The typed line fails closed.** It is ``exec env -u … [INVARIANT_HANDOFF=…]
   /bin/sh <launch file>``: no ``cd``, starting with ``exec``. A line missing any
   of ``exec`` names no command and runs nothing; one missing more either
   fails or runs the launch file, which enters the checkout itself. The
   ``env -u`` scrub stays on the typed line, where BUG_068 and BUG_069 put it.

   **A successor counts only in the main checkout.** After the grace,
   ``ProcessTableWatch.wait_for(name, exclude, cwd=…)`` reads each live
   successor's working directory with ``process_cwd`` (``lsof``) and compares
   it with the checkout as files (``same_directory``: a link or another
   spelling of the same directory counts). The first in place is the
   successor. Otherwise it raises ``SuccessorNotPlaced``, naming the pid and
   where it runs, and the CLI fails the launch: exit 1, the launch file
   removed, the by-hand line printed, and, by D7, the parent never signalled.

   **A directory that cannot be read is not proof.** ``lsof`` missing,
   refused or silent reads as "not shown to be in the checkout", and the
   launch fails closed. The cost is a parent left open beside a successor that
   was probably in place, which the person closes; accepting it with a
   warning would let the defect this record exists for recur silently, and
   that cost is a lost session and lost remote access.

   *Rejected:* terminating a misplaced successor. After the launch file's
   ``cd``, a ``claude`` with these flags somewhere else is not one this launch
   placed, so it is not proven to be this launch's to end, and an unreadable
   directory may hide one that is exactly where it should be. A wrong SIGTERM
   ends a working session; a misplaced one left alone waits at its trust
   prompt for its user. The error names its pid instead.

   *Rejected:* moving the ``env -u`` scrub and the token into the launch file
   and typing only ``exec /bin/sh <launch file>``. Starting the line with
   ``exec`` already makes an eaten prefix run nothing, and the scrub has one
   owner on the typed line that BUG_068 and BUG_069's proofs pin; two copies
   would be two places to keep in step.

Consequences
------------

- A host process is started by this library for the first time. It is macOS
  only, and says so rather than degrading.
- The handoff note reaches the new host's transcript, which this library does
  not own. That is why the scan refuses rather than warns.
- A recorded note was offered, while fresh, to every unbound greeting here —
  including one that already acted on it. That follow-up is D6: the launched
  session claims its note, and ``--dismiss`` retires one nobody will act on.
- The handoff launcher now writes an environment variable the Claude Code
  hook adapter reads, so two modules of one host share a constant. A note
  whose host was started some other way is never claimed automatically.
- The two override routes are unchanged: a handoff passes no gate and forces
  none.

Notes
-----

The documented flags are ``--name/-n``, ``--remote-control/--rc [name]`` and a
positional initial prompt. Claude Code has no flag for the working directory
or a new window, which is the whole reason the launch is this library's.

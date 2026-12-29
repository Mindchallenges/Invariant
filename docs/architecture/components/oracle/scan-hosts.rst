How the scan tells which process is a window's
==============================================

A part of :need:`COMP_ORACLE_SCAN` (:doc:`scan`).

**Where the pid comes from** (IDEA_024). Two sources name a host's pid: its
attention record, written by the hooks, and Claude Code's per-process record,
``<claude home>/sessions/<pid>.json``, which every running Claude Code process
keeps whatever hooks it ran. The scan joins the second to the hosts it already
knows by host session id (the record's ``sessionId``), so a host that never
wrote an attention record still has a pid. The join adds no host: a project's
hosts are still its attention records and its transcripts, so attribution
stays transcript-based, and the record's ``cwd`` is shown, not used to place a
host.

A recorded pid gets one check more than an attention pid. One ``ps -o tty=,lstart=,comm=`` (``ClaudeCodeProbe.process_facts``) answers the name, the
process's start and its terminal; when the record's ``procStart`` and the
process table both give a start, they must be equal, because a reused pid can
be another ``claude``. Claude Code writes ``procStart`` in UTC and ``ps`` prints
``lstart`` in local time, so ``ps`` runs with ``TZ=UTC`` (the rest of its
environment unchanged) and both sides spell one instant the same way; neither
is converted between zones (BUG_086: compared across zones, every live host
on a machine outside UTC read as a reused pid). A start either side cannot read (another locale's
spelling, a missing field) is not compared. One ``ps`` answers
for every pid of a scan (``ClaudeCodeProbe.facts_of_all``), with each scan. A live pid ``ps``
cannot describe is unknown, not gone.

.. mermaid::

   flowchart TD
       A["host id"] --> R{"per-process records for it?"}
       R -- "none" --> P{"attention pid?"}
       P -- "no" --> E{"ended, with a last_pid? (ADR-038 D17)"}
       E -- "no" --> U["pid null, alive null"]
       E -- "yes" --> EP{"last_pid: kill 0, name, started before the end?"}
       EP -- "dead, another program, or started after" --> EG["pid null, alive false: gone"]
       EP -- "alive since before: /clear, or still closing" --> U
       P -- "yes" --> AP["pid_source attention: kill 0 + name check"]
       AP --> O{"a live orphan?"}
       O -- "no" --> AK["pid_source attention"]
       O -- "yes" --> V["one ps (TZ=UTC): claude, start, tty"]
       V -- "cannot describe / no start" --> UV["pid_source attention, unverified ps / start"]
       V -- "not claude" --> G["alive false: a reused pid"]
       V -- "described" --> W{"started before the attention record's last write?"}
       W -- "no" --> UN["unverified newer"]
       W -- "yes" --> RR{"records read, none names this pid?"}
       RR -- "not read" --> UR["unverified records"]
       RR -- "another host's record" --> UO["unverified other"]
       RR -- "yes" --> L{"lsof: its cwd?"}
       L -- "cannot read" --> UC["unverified cwd"]
       L -- "read" --> AV["pid_source attention+ps: start, tty and cwd kept"]
       R -- "two or more alive" --> C["pid_source conflict: pid null, alive null, every candidate listed"]
       R -- "one alive, or the newest dead one" --> J{"attention pid differs?"}
       J -- "yes" --> C
       J -- "no attention pid" --> RP["pid_source record"]
       J -- "same pid" --> BP["pid_source both"]
       RP --> CHK["kill 0 + one ps (TZ=UTC): claude, same start; tty kept"]
       BP --> CHK

**An attention pid no record describes** (BUG_099). A host whose
environment inherited ``CLAUDE_CODE_CHILD_SESSION`` (a Terminal.app itself
started from a Claude tool shell, IDEA_035) writes no per-process record,
so only its attention record names its pid. For such a host the scan reads
the evidence the record would have given, and only when the row is a live
orphan, because only an orphan can be offered Close: one ``ps`` (the same
``process_facts`` read) for the name, the start and the
tty, and its working directory (``ClaudeCodeProbe.process_cwd``), which the
system is asked for itself where it answers (``proc_pidinfo`` on a Mac), and
``lsof -a -p PID -d cwd -Fn`` elsewhere: that takes a tenth of a second, too
much for every scan. What
ties the pid to the host, the job the record's ``sessionId`` does, is the
attention record itself: one host writes it, so a process that started
before its last write is the process that wrote the pid, not a later one on
a reused pid. ``ProcessFacts.started`` gives the start as epoch seconds for
that one ordering; the start token is still compared for equality only. The
records must have been read and none may name the pid for another host (a
``/clear`` or a resume moves one process to another conversation). All of it
read, the row's ``pid_source`` is ``attention+ps``, with ``process_start``, ``tty``
and ``cwd`` filled. The first fact that fails is kept as ``unverified`` (``ps``,
``start``, ``newer``, ``records``, ``other``, ``cwd``) and the pid stays ``attention``;
``ps`` naming another program makes the host not alive, as on the record
path. A host a live session holds, or one that is gone, costs nothing more.

**What a host inherited from its terminal** (IDEA_035). A Terminal.app that
was itself started from a Claude tool shell, before BUG_068's scrub, hands
``CLAUDE_CODE_CHILD_SESSION`` and ``COLORTERM=truecolor`` to every window it
opens. A Claude started there writes no transcript and no per-process record
(the case above) and draws colour Terminal.app cannot show, as large white
or inverse blocks. The cure is the user's: quit Terminal.app fully and
relaunch it from the Dock. The scan names such a host on its row so the
user sees it, from the phone too. For each live host whose pid is its own,
the probe's ``inherited_markers(pid)`` (``ClaudeCodeProbe``, through
``ScanCache.inherited``, once for each program: kept with its start for as
long as it runs) reads
the ``claude`` process's OWN environment, as it was started: ``ps -ww -o command=`` and ``ps -E -ww -o command=`` on that pid, and only what follows the
argv, so a note on the command line that mentions a marker is not one. Only
the two names count, ``COLORTERM`` only as ``truecolor``, and only when the
parent chain shows Terminal.app started the host with no other ``claude``
between: iTerm and editors set ``COLORTERM`` themselves, and a Claude started
by a Claude inherits by design. The row's host gets ``inherited_env``, the
names found, sorted (``[]`` for none, ``null`` when unread); no other variable
and no value is read into the scan. "Its own pid" is the record's
(``record``, ``both``), or an attention pid ``ps`` says is ``claude`` and that
started before the attention record's last write, BUG_099's ordering, so a
reused pid's environment is never taken for this host's. That costs a
session's attention-only host one ``ps`` (``process_facts``, cached) beyond its
name check, and only with a probe that reads environments. ``ps`` reads the
environment of the user's own processes without privilege, whole with
``-ww``; anything it cannot show (another user's process, a process gone
between the two reads) is unknown, never clean.

.. mermaid::

   flowchart TD
       H["live host, its own pid"] --> E{"ps -E: environment after the argv?"}
       E -- "cannot read" --> U["inherited_env null"]
       E -- "neither marker" --> C["inherited_env []"]
       E -- "CLAUDE_CODE_CHILD_SESSION and/or COLORTERM=truecolor" --> T{"parent chain: Terminal.app before any claude?"}
       T -- "cannot read" --> U
       T -- "another app, or a claude first" --> C
       T -- "yes" --> F["inherited_env: the names, sorted"]
       F --> S["signal inherited_env (info): the remedy"]

**The oracle never picks one silently.** When both sources name a pid and the
pids differ, or two records for one host are both alive, the row carries
``pid_source: conflict`` and ``pid_conflict``, each candidate with its own
liveness, and ``pid`` and ``alive`` stay ``null``. Unknown liveness is what no
signal reads as gone, so a conflict never raises ``host_gone`` and never offers
adopt. The TUI says ``pids disagree: attention 3 (gone), record 4 (alive)``.

**A conflict is not read as waiting** (BUG_176, :need:`DEC_ADR_007_B176`).
Two live windows on one host session (the session resumed in a second
window) leave the attention record naming a prompt only one of them raised,
and the first window's hooks may never fire again: its question or
permission prompt was cut off by the takeover. With no status to outrank it,
that wait stood for days as a Needs you card. So for a ``conflict`` host
``signals`` reads the attention record's ``waiting`` as absent
(``_record_wait``): no ``waiting`` alert and no ``your_turn`` marker comes
from it, and ``turn_state`` reads the turn and the ledger as for any other
host. The conflict keeps its own words under Technical details. It is not
keyed on the transcript's interrupted-call marker: the live wait was dated
two seconds after that marker.

A host row also keeps the record's ``launched_name`` (the session name it was
started with), ``cwd``, ``started`` (epoch seconds) and ``process_start`` (the
start token, so a later action can compare it again at the moment it acts),
and the verified process's ``tty``. The tty is what close host needs to find
the terminal tab the host runs in ("Close host" below). On an
``attention+ps`` row these come from ``ps`` and ``lsof`` instead (``launched_name``,
``started`` and ``status`` stay ``null``), and ``unverified`` names what could not
be read. It keeps the
record's ``status`` too, as written (Claude Code writes ``busy``, ``idle``,
``waiting``, or ``shell`` while its turn is idle and a background shell runs),
and only when the record joined the host: ``signals.turn_state`` decides what
it means ("Mid-turn" below, BUG_087, BUG_094). A conflict row has no
status, as it has no pid.

**Where an orphan was started** (IDEA_027 increment 6). An orphan host row's
view also carries ``rooted_here``: whether its ``cwd`` (the record's, or on an
``attention+ps`` row the one ``lsof`` read) is the project's
root, a folder under it, or one of its worktrees (the ones git lists and the
ones its session records name), compared by whole path components after
resolving; ``null`` without a ``cwd``. And once every project is read,
``scan.mark_claims`` names on each orphan row the project whose live session
lists the same host, as ``claimed_elsewhere``: a project's own live sessions
never leave an orphan, so such a host is one another project attributed to
it, BUG_040's case. ``assess`` calls it first. Both are evidence close host
needs, and neither changes a signal.

**When the records are not used.** They are Claude Code internals, not a
contract, so the reader (``claude_code_launch.read_host_processes``) is strict:
only ``<digits>.json`` is opened (the ``<pid>.<hash>.key`` files beside them never
are), a record must be a JSON object of at most 64 KiB whose ``pid`` is the
positive integer the file is named after, with a non-empty ``sessionId``, and a
``pidDomain`` other than this platform is skipped. Optional fields of the wrong
type read as ``null``. A missing directory, or files of which none parse, raise,
and so does a probe that cannot read them; the scan then uses no record, every
host's pid is the attention record's or ``null`` as before, and each project of
the document says so under ``host_processes``: ``{used, records, detail}``. ``oracle list`` prints ``host process records: not used: <why>`` under its table. An empty
directory is a source with nothing running. The records are read once per 60
seconds, like the other cached answers.

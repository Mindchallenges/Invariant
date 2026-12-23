``oracle/scan``
===============

.. comp:: ``oracle/scan``
   :id: COMP_ORACLE_SCAN
   :part_of: SUB_ORACLE

   **Owns:** One read-only snapshot per registered project: live sessions with their
   hosts nested, orphan hosts, leaked worktrees, and one error row per project
   or record that cannot be read; host liveness (pid exists, and is still the
   host); the cache that keeps a repeat scan cheap; in a store project, each
   session's place in the store's docs lock, its held units with age, queue,
   staleness and whether a release passed them to it unseen, and the unit it
   queues for (``docs_lock_views``, ADR-014 D5, increment 4b); whether a lease
   holder's host is alive, read from the attention sidecar
   (``lease_host_alive``, which the CLI hands the session domain too); the
   project's open step debts on each live session row (``step_debts``,
   ADR-021 D4, increment 1), left out of a row's document when there are
   none; the session's latest report on its row (``report``,
   :need:`DEC_ADR_027_D11`), left out when it has made none. Since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), ``WindowProbe``, the port the
   attachable windows are read through (``attachable()``: each one's tty to
   the name it is attached by), handed to ``ScanCache`` as ``windows`` and
   asked once per ``ttl``; a live host with a tty in it carries ``attach``,
   that name, else ``None``. Since BUG_201 (:need:`DEC_ADR_038_D17`), whether
   the process behind an ended conversation is gone, asked of its record's
   ``last_pid``: the ended flag alone never says so

   **Never does:** Write anything; name a state; import ``hosts/`` (host facts
   arrive through the injected ``HostProbe`` and ``WindowProbe``)

``OSCAN`` is the read the whole oracle rests on (increment 3), and its arrows
are all reads. ``OSCAN --> SESSION`` and ``OSCAN --> PIPELINE`` reuse the domains'
own record types and lookups over an ``InertStore`` (``OSCAN --> STORE``) built on
the project's state root, so a scan answers with exactly what the domains
would say and can write nothing. ``OSCAN --> MANIFEST`` loads each project's
manifest from its recorded root, and ``OSCAN --> FSM`` is how a session's stage
is derived from the project's own session machine rather than from state
names. ``OSCAN --> GIT`` is ``git worktree list``, for leaked worktrees. ``OSIG --> OSCAN`` is the pure half: ``classify`` and ``recommend`` read the scan's rows and
nothing else.

What the oracle needs to know about Claude Code — which transcripts are a
project's, and whether a live pid is still ``claude`` — reaches it the way
telemetry reaches ``domains/stats``: the scan defines the shape it reads
(``HostProbe``), ``hosts/claude_code_launch`` implements it as ``ClaudeCodeProbe``,
and the CLI injects it (``CLI -. injects ClaudeCodeProbe .-> CCLAUNCH``). No
``oracle → hosts`` arrow exists either: the ruleset rule
``layers.oracle-never-imports-hosts`` forbids one at the landing, and
``tests/test_oracle_scan.py`` scans for one too (ADR-007 D11). ``CCLAUNCH --> CCTEL`` is the probe composing the
transcript reader that already knew the host's on-disk layout; it is an arrow
inside ``hosts/``.

Shipped: the scan, the signals and the recommendations
------------------------------------------------------

``oracle/scan``
---------------

``scan_project(entry, clock, cache)`` reads one registered project and returns a
``ProjectSnapshot``; ``scan_all(index, clock, cache, select)`` does it for every
project, or for the one ``select`` names (by key, root or name, as ``projects remove`` matches). Nothing in a scan writes:

- sessions, pipelines and attention records are read through an ``InertStore``
  on the entry's key, the state root, with the domains' own record types and
  lookups;
- the manifest is loaded from the recorded root only, never by walking upward,
  so a root that lost its manifest is an error and not some enclosing
  project's sessions;
- git is asked ``worktree list`` and nothing else.

The suite builds three projects and five live sessions and fingerprints every
file under every state root and the oracle home before and after two scans
(path, size, mtime). Nothing moves.

**Rows.** One shape, four kinds, so the classifier reads them all the same way.

+--------------+-------------------------------------------------------+
| Kind         | What it is                                            |
+==============+=======================================================+
| ``session``  | A live session: any state the project's session       |
|              | machine does not call terminal or abandoned. The      |
|              | registry is not consulted; ``sessions/*.json`` is     |
|              | enumerated, because the registry can lag the records. |
|              | Its hosts are nested under it, the current binding    |
|              | first and then ``hosts``, oldest first. Live here     |
|              | means not ended, whether or not a host is attached;   |
|              | the panel's Projects line calls these open sessions   |
|              | and names the paused ones apart (BUG_092).            |
+--------------+-------------------------------------------------------+
| ``host``     | An orphan host: an attention record or a transcript   |
|              | that no live session claims, shown while the host is  |
|              | alive or for 24 hours after its last sign of life. A  |
|              | host bound only to an ended session counts, and the   |
|              | row names that session. A record whose host said      |
|              | ``SessionEnd`` does not. The row lists the project's  |
|              | live, not-stranded sessions with no live binding as   |
|              | ``adoptable``.                                        |
+--------------+-------------------------------------------------------+
| ``worktree`` | A linked worktree on disk that no live session        |
|              | records.                                              |
+--------------+-------------------------------------------------------+
| ``error``    | A project that cannot be read (no manifest at the     |
|              | root, a manifest that does not parse, a machine that  |
|              | does not load), or one session record that cannot be. |
|              | One error row never hides another row. A project an   |
|              | older oracle cannot read is not one ("An older        |
|              | oracle" below).                                       |
+--------------+-------------------------------------------------------+

**An older oracle** (BUG_089). The watcher and the web page are long-lived,
and the install is usually editable, so a merge on the main checkout changes
the code and data files under them while they keep the modules they started
with. An older rule registry then reads a newer shipped profile, the manifest
refuses it, correctly, as naming a rule "this build" does not carry, and
every project used to become an ``error`` row: "Cannot read this project", on
every card. ``oracle/build`` tells the two apart:

+---------------+--------------------------+--------------------------+
| Signal        | How                      | Cost                     |
+===============+==========================+==========================+
| The stamp     | ``BuildWatch`` hashes    | About 75 files, under 1  |
|               | the relative path, size  | ms                       |
|               | and modification time of |                          |
|               | every file under the     |                          |
|               | installed package, code  |                          |
|               | and ``data/``            |                          |
|               | (``__pycache__`` left    |                          |
|               | out), when it is made,   |                          |
|               | which is when            |                          |
|               | ``ScanCache`` is: a      |                          |
|               | long-lived command makes |                          |
|               | its cache when it        |                          |
|               | starts. Each             |                          |
|               | ``scan_all`` stamps the  |                          |
|               | tree again; a different  |                          |
|               | digest is ``changed``.   |                          |
+---------------+--------------------------+--------------------------+
| The rule gaps | The rule ids the shipped | Three small YAML files,  |
|               | profiles on disk name    | parsed again only when   |
|               | that this process's      | one changes              |
|               | registry does not carry: |                          |
|               | ``rules``. Needs no      |                          |
|               | start stamp, so it holds |                          |
|               | for any process.         |                          |
+---------------+--------------------------+--------------------------+

The package version is no signal: ``__version__`` is a constant in the source
and a merge does not move it. A build stamp would need a build step, and an
editable install has none.

With either signal, ``scan_all`` hands the ``Skew`` to every project's read. A
project whose load failed the way an older build fails is then ``unread``, with
the load's error, and has no rows: under ``rules`` alone, a manifest refusing
one of the gap ids (``UnknownRuleError``, a ``ManifestError`` that keeps the id);
once the tree has ``changed``, any failed load, because an older build cannot
tell a manifest it cannot read from one it reads wrongly, and the restarted
oracle reports the project's own errors. A root with no manifest stays an
error row, and so does a session record that cannot be read. ``assess`` says
the skew once, as the document's ``oracle``: ``{skew, unread}``, the skew's
reasons, both stamps, the gap ids and a detail, and the names of the projects
left unread. It raises no signal, so nothing notifies; the watcher keeps an
unread project's ledger keys, as for any project it could not read; the panel
shows one Problems card (:doc:`oracle-panel.md </architecture/oracle-panel>`, "States");
``oracle list`` prints one line under its table.

.. mermaid::

   flowchart TD
       S["scan_all"] --> C{"cache.build.check()"}
       C -- "same stamp, no gap" --> N["skew none: a failed load is an error row"]
       C -- "rules only" --> R{"UnknownRuleError naming a gap id?"}
       C -- "changed" --> M{"no manifest at the root?"}
       R -- "yes" --> U["project unread, no rows"]
       R -- "no" --> E["error row"]
       M -- "yes" --> E
       M -- "no" --> U
       U --> A["assess: document oracle.skew and oracle.unread, said once"]

**Stages, not state names.** A project may shadow the session machine, so the
scan never names a state. ``session_stages(machine)`` derives where each state
sits from the machine's structure:

+--------------+-----------------------------+---------------------------+
| Stage        | Derived as                  | Shipped machine           |
+==============+=============================+===========================+
| ``ended``    | terminal, or carrying the   | ``torn_down``,            |
|              | ``abandon`` role            | ``abandoned``             |
+--------------+-----------------------------+---------------------------+
| ``landed``   | the merge — the state whose | ``merged``, ``pushed``    |
|              | entry gates include         |                           |
|              | ``session.ff_merge_target`` |                           |
|              | — and every non-terminal    |                           |
|              | state reachable after it    |                           |
+--------------+-----------------------------+---------------------------+
| ``reviewed`` | a state with an edge into   | ``reviewed``              |
|              | the merge                   |                           |
+--------------+-----------------------------+---------------------------+
| ``working``  | a state with an edge into a | ``working``               |
|              | reviewed one                |                           |
+--------------+-----------------------------+---------------------------+
| ``early``    | everything else             | ``registered``,           |
|              |                             | ``isolated``              |
+--------------+-----------------------------+---------------------------+

A pipeline is read the same way: ``landed`` is terminal and not the abandon
state, and the red phase is the machine's ``red_phase`` (else ``red``, the rule's
own fallback).

**Host liveness.** A host is alive when its pid exists (``os.kill(pid, 0)``,
every scan) and the process is still the host (a process-name check, kept
for 60 seconds and dropped the moment the pid is seen dead). A reused pid is
therefore "not alive", and a host that died without ``SessionEnd`` stops reading
as waiting. No pid known means liveness is unknown (``null``), which no signal
treats as gone.

**An ended conversation** (BUG_201, :need:`DEC_ADR_038_D17`). ``SessionEnd``
clears the pid, and it fires on ``/clear`` as well as when the window closes,
so the ended flag alone proves nothing about the process. The record keeps
the cleared pid as ``last_pid``. For a host no per-process record names,
whose record is ``ended`` and has no pid, the scan asks that one: not
running, or not ``claude``, is ``alive: false``; running but started after the
record's end is a reused pid, also ``false``; running since before it is
``/clear``, or a window still closing, and stays ``null``, as an ended record
with no ``last_pid`` does. A conversation resumed with ``claude --resume``
keeps its host id: its per-process record is asked first, and without one
its ``SessionStart`` has cleared ``ended``, so it reads alive.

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
spelling, a missing field) is not compared. The facts are kept for 60 seconds
and dropped when the pid is seen dead, as the name check is. A live pid ``ps``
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
``process_facts`` read, kept for 60 seconds) for the name, the start and the
tty, and one ``lsof -a -p PID -d cwd -Fn`` (``ClaudeCodeProbe.process_cwd``,
kept for 60 seconds, dropped with the pid) for its working directory. What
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
``ScanCache.inherited``, kept for 60 seconds and dropped with the pid) reads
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

**A session's own values, masked** (BUG_093). A pipeline view carries
``last_scoped``, the session's newest test run that named selectors: its index
in the record (``run``), the pipeline's ``started``, its ``selectors``, whether the
run kept what its discovery found (``recorded``), whether the project's
``test_one`` command has a placeholder only ``discover`` supplies
(``needs_discovery``), and ``env``, each discovered value under the variable a
replay exports it as, ``INVARIANT_<KEY>`` (``scan.discovery_env``; a key that is
no variable name, or that would be ``INVARIANT_SESSION_ID``, is left out).
Each value the project's privacy patterns flag is masked with ``core/privacy``'s
own redaction, a finding's ``redacted`` (``scan.mask_value``: two characters kept,
the rest blocked out, as in ``A1████``), and named in ``masked``. Patterns that
cannot be built mask every value whole, so a broken setting never reads as
"nothing flagged". ``last_test`` is masked the same way: its ``discovered``
values, and each one where its resolved ``command`` spells it. So no flagged
value is in the scan's rows, the ``assess`` document or the watcher's snapshot
in the clear. ``scan.replay_values`` reads it back, for one recorded run only,
when a confirmed step runs ("Confirm-first actions" below).

**Last activity** is the latest of the host transcripts' last turns, the
attention records' modification times, the session's ``heartbeat`` and its
``plan_touched``. The times are read, never stored, so the "no stored clock
time" rule is untouched.

A transcript's last turn is the ``timestamp`` of its newest ``user`` or
``assistant`` entry, not the file's modification time (BUG_078). Claude Code
keeps appending bookkeeping lines (``last-prompt``, ``cost-state``,
``bridge-session``, ``system``, ``attachment``) to a conversation that has gone
quiet, so the mtime moved while the host did nothing: an orphan idle for ten
days read as active minutes ago, never left the 24-hour window, and ``stuck``
was judged against a clock that kept being reset. A ``user`` entry that only
carries a tool result counts as a turn, because a tool finishing is the host
working, and that is what ``stuck`` asks during a running turn. A subagent's
(``isSidechain``) entry counts too, and it is not in the main transcript: Claude
Code writes each subagent's entries to a file of its own,
``<host id>/subagents/agent-<agent id>.jsonl`` beside the host's transcript, so
the main transcript can stay quiet for as long as a subagent works (BUG_096).
``activity()`` credits each such file to the host whose directory holds it and
takes the latest of their last turns with the host's own. It reads one only
when the file's mtime is newer than the host's answer so far, because a file
cannot hold a turn later than its last write, so a finished subagent costs a
``stat`` per scan. The subagent files are never hosts or telemetry sources of
their own: ``paths()``, ``sessions()`` and ``find()`` list main transcripts only, and
a subagent directory with no main transcript beside it credits nobody.

The read is ``hosts/claude_code_telemetry.last_turn``, behind the probe's
``activity()``. It reads the transcript backwards from its end in 32 KiB
blocks, joins a line split across blocks, and stops at the first turn. It
skips the bytes after the last newline (a line still being written) and any
line that does not parse, and reads at most 2 MiB. **The mtime is the
fallback**, used only when no turn is found within that budget: a transcript
with no turn yet, or one whose tail is a single line longer than 2 MiB. A
file is only written after its last turn, so the fallback errs towards
"active", as the old formula always did. The reader also returns the turn's
role and its text (capped at 4000 characters), and takes a predicate, so
IDEA_029's Read half can ask it for the newest entry with text. That half
shipped as ADR-029's increment 1 (IDEA_060 took it in) through its own
reader, ``hosts/claude_code_talk``, on the same ``scan_tail``: the web server,
not the scan, asks for it, so no transcript text enters the ``assess``
document (ADR-009 D17; "Shipped: a window's last message" below).

**Host facts are injected** (ADR-007 D11). Which transcripts belong to a
project and whether a pid is ``claude`` are Claude Code knowledge. The scan
defines ``HostProbe`` (``transcripts(root)``, ``is_host_process(pid)``, and, since
IDEA_024, ``host_processes()`` and ``process_facts(pid)``, and since BUG_099
``process_cwd(pid)``), the CLI injects
``hosts/claude_code_launch.ClaudeCodeProbe``, and the oracle imports nothing
from ``hosts/``. IDEA_035 adds ``inherited_markers(pid)``, optional like the
others: without it no environment is read and no row is flagged. The start token in a record and in ``process_facts`` is one
UTC spelling, ``YYYY-MM-DDTHH:MM:SS``: ``procStart`` is UTC as Claude Code writes
it, and ``process_facts`` runs ``ps`` with ``TZ=UTC``. The oracle compares the two
for equality and never parses them.
Without a probe the scan still runs: no transcripts, no records, and a live
pid counts as the host. A probe without the two newer methods is a probe whose
records are not used; one without ``process_cwd`` leaves an attention-only
orphan ``unverified: cwd``, so it is never offered Close.

**A store's docs lock on a session row** (ADR-014 D5, increment 4b). In a
store project the scan reads the store's lease record once
(``docs_lock_views``) and puts each live session's place on its row as
``docs_lock``: every unit its lease holds, with ``since``, how long, the
queue as session ids, ``stale`` and why, and ``new`` when the session's
store leg has no open span for it, so a release passed it on unseen; and the
unit it queues for with its position and holder. Staleness reads the
holder's host from its attention sidecar (``lease_host_alive``, which the
CLI hands the session domain as well). A store that cannot be read leaves
every row without it. ``signals`` raises ``docs_granted`` and
``docs_queued`` from it; ``oracle list`` prints a ``docs`` line per unit; the
panel and page name it under "Technical details", with the chips in
:doc:`/architecture/oracle-panel`'s wording.

**Cheap on the next pass.** ``ScanCache`` keeps the git-backed answers — each
project's worktree list and its transcript source, whose construction asks git
for the project's worktrees — and the process-name checks for 60 seconds. A
repeat scan re-reads only small JSON files, directory listings and the tails of
the transcripts that changed: the source remembers each transcript's last turn
against its size and mtime. Measured:
the suite's three projects and five sessions scan in about 0.1 s cold and
0.04 s warm, and this machine's two real projects in 0.11 s and 0.29 s each.

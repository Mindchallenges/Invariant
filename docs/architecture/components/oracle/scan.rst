``oracle/scan``
===============

.. comp:: ``oracle/scan``
   :id: COMP_ORACLE_SCAN
   :part_of: SUB_ORACLE

   **Owns:** One read-only snapshot per registered project: live sessions with their
   hosts nested, orphan hosts, leaked worktrees, and one error row per project
   or record that cannot be read; host liveness (pid exists, and is still the
   host); the cache that makes a repeat scan cheap and nothing in it old (:need:`DEC_ADR_050_D7`); in a store project, each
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
   asked once a scan; a live host with a tty in it carries ``attach``,
   that name, else ``None``. Since BUG_201 (:need:`DEC_ADR_038_D17`), whether
   the process behind an ended conversation is gone, asked of its record's
   ``last_pid``: the ended flag alone never says so

   A session's row says how many filed questions it waits on (``asks``), read
   once a pass through the callable the CLI hands in (:need:`DEC_ADR_045_I8`); a host
   says how what its dialog asks stands (``dialog``, handed in alike), and nothing where that
   is not known (:need:`DEC_ADR_045_B236B`); and
   in a project with several ecosystems the run a row tells is a red one of any
   of them until that one runs again (:need:`DEC_ADR_045_I3`)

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
project, or for the one ``select`` names (by key, root or name, as ``projects remove`` matches);
``scan_of(index, key, clock, cache)`` for the one that an action's key is of, as ``scan_all`` would say of it ("One project, as all of them would say it" below). Nothing in a scan writes:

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
every scan) and the process is still the host (a process-name check, one ``ps``
a scan for all of them). A reused pid is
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

**Which process is a window's**, what an attention pid no record describes means, what
a host inherited from its terminal and where an orphan was started are on :doc:`scan-hosts`.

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

**Cheap on the next pass, and nothing in it old** (:need:`DEC_ADR_050_D7`). ``ScanCache`` keeps nothing by its age. ``look`` begins a scan: what the last one asked is
forgotten, and what this one needs of others is asked side by side while the files are read: git for each project's worktrees and main checkout, one ``ps`` for
every program the host's records name or the last scan asked about, and the attachable windows.

- **Records** are read through a ``KeptStore`` for each project (:need:`COMP_CORE_KEPT`): one ``stat`` each, and again only where one changed. Those of a project
  that is no longer registered are let go of. The web agent counts today's tasks over the same stores (:need:`COMP_ORACLE_CHAINVIEW`), so a record is read
  once for both.
- **The transcript source** of a project stays, with the last turn of each transcript by its stamp, and asks git again with each scan whose they are
  (``look_again``, which a source may lack).
- **What a program was given at its start** is asked once for each program, told apart by its number and its start.

One project, as all of them would say it
----------------------------------------

An action and its sheet are about one project, and ``scan_of`` reads that one alone (:need:`DEC_ADR_050_I5`). A project's rows are made of its own records, the programs, the windows and the filed questions, which every scan asks for the whole Mac. One fact is of another project:

- **Whether a task of another project uses a conversation** (``claimed_elsewhere``, by which nobody is offered to close it). It is in that project's own records of its tasks, so where the scanned project has a conversation without a task, the others' tasks that are not over are read for the conversations they name, and nothing else of them: no transcript, no git, no program.
  What was found goes with the snapshot (``ProjectSnapshot.elsewhere``), and ``mark_claims`` joins it as it joins what several snapshots say of each other. A project that cannot be read claims nothing, as in a scan of all. One whose tasks can be read and something else cannot claims what its tasks say, which a scan of all does not know: more is then left alone, never less.

It **forgets nothing** of the projects it leaves out: what is kept by its stamp and what each program was given at its start stay for the next scan of all (``ScanCache.look(roots, whole=False)``). A key that is of no registered project gives no snapshot, so what it names is not there.

``scan_project`` alone is a scan of its own. A scan that is made for a decision goes the same way, and rests on nothing older than its beginning.

``oracle/recommend``
====================

.. comp:: ``oracle/recommend``
   :id: COMP_ORACLE_RECOMMEND
   :part_of: SUB_ORACLE

   **Owns:** ``recommend(row, signals)``: one next step as label, argv, cwd and kind;
   ``assess`` joins rows, signals and steps into the ``oracle list --json``
   document, handing ``classify`` the chain's lost jobs as it is handed the
   gates' answers (:need:`DEC_ADR_038_D22`); ``row_label``, the one name a
   row is shown by

   A session that waits on nothing but its own filed question is recommended to
   be answered in the oracle or in its window (:need:`DEC_ADR_045_I8`)

   **Never does:** Run anything; answer a prompt

``oracle/recommend``
--------------------

``recommend(row, signals, gates)`` names one next step: a label, the exact ``argv`` and
``cwd``, and a kind — ``run`` (an ``invariant`` command), ``terminal`` (one that
belongs in a new host session) or ``info`` (nothing to run). The first row of the
table that holds wins.

+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| Condition            | Kind     | Command                                                                      | Run in            |
+======================+==========+==============================================================================+===================+
| ``waiting``          | info     | none: answer it in its own terminal. The oracle never answers a prompt       | —                 |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| error row            | info     | none: what stops the read                                                    | —                 |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| leaked worktree      | info     | none: inspect it, remove it with git if spent                                | —                 |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| orphan host,         | run      | ``invariant oracle close-host <host> --pid N --start TOKEN [--tty ttysNNN]`` | project root      |
| ``leftover`` and     |          |                                                                              |                   |
| every close guard    |          |                                                                              |                   |
| holds                |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| orphan host, alive,  | run      | ``invariant session adopt <host> --id <session>``                            | project root      |
| exactly one          |          |                                                                              |                   |
| adoptable session,   |          |                                                                              |                   |
| and no other live    |          |                                                                              |                   |
| orphan host here     |          |                                                                              |                   |
| could take it        |          |                                                                              |                   |
| (``adopt_rivals`` 0) |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| orphan host,         | run      | ``invariant oracle close-host …``, as above                                  | project root      |
| ``unmanaged`` and    |          |                                                                              |                   |
| every close guard    |          |                                                                              |                   |
| holds                |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| orphan host, alive,  | info     | none: "not closeable from here: ``<the guard>``", with ``reason`` naming it  | —                 |
| ``leftover`` or      |          | (BUG_099)                                                                    |                   |
| ``unmanaged``, a     |          |                                                                              |                   |
| close guard failing  |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| orphan host,         | info     | none: start or resume a session from that host                               | —                 |
| otherwise            |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| failed tests, a      | run      | ``invariant pipeline test --id <session> --selector S …``, each selector of  | worktree, else    |
| scoped run on record |          | the session's newest scoped run, with ``INVARIANT_<KEY>`` in ``env`` for     | root              |
|                      |          | each value that run's discovery resolved (BUG_093)                           |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| failed tests, no     | info     | none: run its tests from the session's own window. The oracle never runs the | —                 |
| scoped run on        |          | whole suite (ADR-010)                                                        |                   |
| record, or one older |          |                                                                              |                   |
| than the record of   |          |                                                                              |                   |
| discovered values    |          |                                                                              |                   |
| while the project's  |          |                                                                              |                   |
| ``test_one`` needs   |          |                                                                              |                   |
| discovery            |          |                                                                              |                   |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``gate_blocked``     | run      | ``invariant pipeline gates --id <session>``                                  | worktree, else    |
|                      |          |                                                                              | root              |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``stuck``            | run      | ``invariant context --id <session>``                                         | worktree, else    |
|                      |          |                                                                              | root              |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``finished``,        | run      | ``invariant session merge --id <session>``                                   | project root (the |
| reviewed             |          |                                                                              | merge runs from   |
|                      |          |                                                                              | the main          |
|                      |          |                                                                              | checkout)         |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``finished``, ready  | run      | ``invariant session review --id <session>``                                  | worktree, else    |
|                      |          |                                                                              | root              |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``teardown_pending`` | run      | ``invariant session teardown --id <session>``                                | project root      |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``stranded``         | run      | ``invariant session reap --dry-run`` (look before reaping)                   | project root      |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``parked``           | terminal | ``invariant session resume --id <session>``                                  | its origin, else  |
|                      |          |                                                                              | root              |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``host_gone``        | terminal | ``invariant session resume --id <session> --force``                          | its origin, else  |
|                      |          |                                                                              | root              |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``error``, degraded  | run      | ``invariant doctor``                                                         | project root      |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+
| ``your_turn``        | info     | none                                                                         | —                 |
+----------------------+----------+------------------------------------------------------------------------------+-------------------+

**Two exceptions to that order** (:need:`DEC_ADR_045_I14B`). A session that is ``gate_blocked``, ``stuck`` or
stalled and whose window has ended (``parked``, ``host_gone``) is resumed first: nobody is there to read what is
listed. Not where its folder is gone, nor where the chain lost its window (``stuck`` with the cause ``window``), since
the chain says itself what brings it back; there merging, reviewing and clean-up come before ``context``.

``recommend`` never answers a prompt, and ADR-029 keeps that: the answers
the phone gives are typed through a path of their own (``oracle/talk``),
never offered as a step here (a question's since increment 5, "Shipped:
answering a question" below; a permission prompt's since increment 6,
"Shipped: answering a permission prompt" below).

The close guards are ADR-009 D7's and D15's: the host is alive by a
verified source (``pid_source`` ``record`` or ``both``, or ``attention+ps`` since
BUG_099), with a start token and no ``pid_conflict``; it is ``rooted_here``;
and no other project's live session claims it (``claimed_elsewhere``). A
gone, active or unknown orphan is never offered close, and an active one
includes a host Claude Code says is busy or waiting ("Mid-turn" above).

**Why a live leftover is not closeable** (BUG_099). ``recommend.close_blocker``
names the first guard a live ``leftover`` or ``unmanaged`` host fails, in the
order above, and the ``info`` step carries it as ``reason``, which the panel
words on the host's leftovers row:

+----------------------+-----------------------+-------------------------+
| ``reason``           | The guard             | From                    |
+======================+=======================+=========================+
| ``close_ps``         | ``ps`` describes the  | ``unverified: ps``, or  |
|                      | process               | an attention pid with   |
|                      |                       | nothing read            |
+----------------------+-----------------------+-------------------------+
| ``close_start``      | a start token         | ``unverified: start``,  |
|                      |                       | or a record with no     |
|                      |                       | ``procStart``           |
+----------------------+-----------------------+-------------------------+
| ``close_newer``      | the process started   | ``unverified: newer``   |
|                      | before the attention  |                         |
|                      | record's last write   |                         |
+----------------------+-----------------------+-------------------------+
| ``close_records``    | Claude Code's records | ``unverified: records`` |
|                      | were read             |                         |
+----------------------+-----------------------+-------------------------+
| ``close_other``      | no record names the   | ``unverified: other``   |
|                      | pid for another host  |                         |
+----------------------+-----------------------+-------------------------+
| ``close_cwd``        | a working directory   | ``unverified: cwd``, or |
|                      |                       | a record with no        |
|                      |                       | ``cwd``                 |
|                      |                       | (``rooted_here`` null)  |
+----------------------+-----------------------+-------------------------+
| ``close_not_rooted`` | the directory is in   | ``rooted_here`` false   |
|                      | this project          |                         |
+----------------------+-----------------------+-------------------------+
| ``close_claimed``    | no other project's    | ``claimed_elsewhere``   |
|                      | live session lists it |                         |
+----------------------+-----------------------+-------------------------+

A conflict, a gone or unknown host and an active one keep their own words.

**Attach only when the match is unique both ways.** ``assess`` calls
``scan.mark_rivals`` on each project after ``mark_claims``: an orphan host row
with exactly one adoptable session gets ``adopt_rivals``, the number of the
project's other orphan hosts known alive (``alive`` true) that list the same
session. Adopt is the step only when the host is alive, has exactly one
adoptable session, and has no rivals. Six idle hosts each told to adopt the
one session a project has were offered something none of them could take,
and it hid their Close: now each host that every close guard lets go is
offered Close, and one that fails a guard is offered nothing to run. A gone
host, or one whose liveness is unknown, is nobody's rival. The close guards
themselves are unchanged. A row carries one step; offering Close beside
Attach waits for the panel's second action (:doc:`oracle-panel.md </architecture/oracle-panel>`,
"As built in increment 6").

Every step that acts on a session names it with ``--id`` in its ``argv``
(IDEA_042); none carries the session in ``env``. Until IDEA_042 ``pipeline gates``
and ``pipeline test`` took no ``--id``, and those two steps pinned the session
through ``INVARIANT_SESSION_ID`` in ``env``. A step's ``env`` now carries only the
discovery values below, and the runner still drops the dashboard's own
``INVARIANT_SESSION_ID`` from the child, which also keeps an ambient variable
from contradicting the step's ``--id`` (a contradiction the CLI refuses).

**A re-run is the session's own** (BUG_093). A project whose discovery reads
a value the session's own shell exported (Heap's ``INVARIANT_DESTINATION_ID``,
which refuses to guess with several simulators booted) used to fail the
phone's re-run with exit 2, and with a value found it would have run the whole
suite. Each test run now records what its discovery resolved (state_model.md,
"Domain: pipeline"), and the step replays the session's newest scoped run: the session as ``--id``, its
selectors as ``--selector``, and each recorded value in ``env`` as
``INVARIANT_<KEY>``. That variable is an input to the project's own discovery
script, which still decides; core honours no ``INVARIANT_<NAME>`` override, so
a script that ignores it resolves as it always did. BUG_093 left the ``pipeline test`` CLI
unchanged. A value the project's privacy patterns flag is carried masked,
listed in ``masked``, and ``replay`` names the run its real value is read from:
``{project, root, session, started, run}``. With nothing to replay the step is
``info`` with a ``reason`` (``rerun_unscoped``, ``rerun_unrecorded``), which the panel
words.

.. mermaid::

   sequenceDiagram
       participant Own as the session's own shell
       participant P as domains/pipeline
       participant S as oracle/scan
       participant R as oracle/recommend
       participant A as oracle/actions
       Own->>P: pipeline test --selector S (INVARIANT_DESTINATION_ID exported)
       P->>P: command_for, then discovered_in: record {destination_id: value}
       S->>P: read the record (inert store)
       S->>S: last_scoped: selectors, env masked where flagged, run, started
       R->>R: argv pipeline test --id <session> --selector S, env INVARIANT_DESTINATION_ID (masked), replay
       A->>A: confirm shows the masked value, command_of keeps it with masked and replay
       A->>S: perform: replay_values(replay): the one run, its value masks as shown
       A->>A: the child's environment gets the real value, nothing else does

Adopt is offered only for a host known to be alive: a project that
just tore several sessions down has several transcript-only hosts, and each
would otherwise be told to adopt the same session. The suite parses every
``argv`` in the table with the real CLI parser.

``assess(snapshots, now, thresholds, gates)`` joins each row with its signals
and its recommendation, with the gate cache's answer for it under ``gates``
(``null`` when there is none), and with its current host's ``turn_state``. Each
project carries ``unread``, and the document ``oracle``, the read's own condition
("An older oracle" above). It is the ``invariant oracle list --json``
document, and the body of the watcher's snapshot. How the gate answer changes
a recommendation is in "Shipped: the gate cache" below.

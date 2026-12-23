The dashboard
=============

``invariant oracle tui`` is a live terminal dashboard. It is a Textual app, and
Textual ships as the ``invariant[oracle]`` extra, so the core install does not
carry it (ADR-007 D19). The command imports ``oracle/tui`` inside itself and
nowhere else; without Textual it is a usage error naming the extra.

Three modules, split so that only the drawing needs Textual:

+---------------+----------------------------+--------------------------+
| Module        | Owns                       | Never does               |
+===============+============================+==========================+
| ``dashboard`` | ``load(home, now, scan)``: | Import Textual; run      |
|               | the watcher's snapshot     | anything                 |
|               | while it is fresh, else    |                          |
|               | the ``scan`` it is handed, |                          |
|               | behind a banner.           |                          |
|               | ``lines(document)``: each  |                          |
|               | row as a table line, each  |                          |
|               | line's tone, the status    |                          |
|               | flag ``oracle list``       |                          |
|               | prints too                 |                          |
+---------------+----------------------------+--------------------------+
| ``actions``   | ``Step``, a row's          | Import ``hosts/``; run a |
|               | recommendation as the      | step nobody confirmed;   |
|               | confirm modal shows it;    | answer a prompt          |
|               | ``confirm_lines``;         |                          |
|               | ``refusal``;               |                          |
|               | ``child_env``;             |                          |
|               | ``Actions``, the dispatch  |                          |
|               | on a confirmed step        |                          |
|               | through an injected runner |                          |
|               | and terminal launcher;     |                          |
|               | ``run_subprocess``, the    |                          |
|               | real runner;               |                          |
|               | ``RecordingRunner`` for    |                          |
|               | tests                      |                          |
+---------------+----------------------------+--------------------------+
| ``tui``       | ``OracleApp``, the table   | Decide anything the two  |
|               | and its refresh, and four  | modules above decide, or |
|               | modals: ``ConfirmScreen``, | what a start would be    |
|               | ``InfoScreen``,            |                          |
|               | ``OutputScreen`` and       |                          |
|               | ``StartScreen``, the ``n`` |                          |
|               | key's "New session"        |                          |
|               | confirm ("Start a          |                          |
|               | session", "From the        |                          |
|               | dashboard")                |                          |
+---------------+----------------------------+--------------------------+

**Where the rows come from.** ``load`` asks ``watcher.snapshot_status``, the rule
``oracle status`` reports. A snapshot that exists, is not older than three of
its own intervals, and parses as the ``assess`` document is shown as it is. One
that is missing, stale or unreadable makes the dashboard scan in-process,
through the same ``scan_all`` and ``assess`` path as ``oracle list``, and show a
banner: "watcher not running", why, and that ``oracle install`` keeps one
running. The in-process read asks the gate cache without waiting, so gate
detail appears from the next refresh on. Either way the table refreshes on
the snapshot's interval (5 s by default), in a worker thread, and keeps the
cursor on the row it was on.

**It always refreshes** (ADR-008 D6). The timer is armed when the app mounts,
at 5 s, before the first read, and re-armed when a snapshot names another
interval. A read that fails shows its error in the banner and leaves the
timer running, so a first read that fails is retried on the next tick. A line
under the banner says ``updated N s ago``, every second: the rows' age when
read (the snapshot's age, or 0 for an in-process scan) plus the time since.
It turns red with ``STALE`` once that is older than three intervals.
``dashboard.freshness`` words it, and the web page and ``oracle status`` use the
same rule. Once the app has begun shutting down, a freshness tick or a read's
result that arrives shows nothing: textual removes the widgets before it
stops the timers and cancels the read (BUG_134).

**The table.** Project by project: each live session, with its hosts nested
under it (current first, then earlier ones), then the orphan hosts, the
leaked worktrees and the error rows.

+--------------+-------------------------------------------------------+
| Column       | Shows                                                 |
+==============+=======================================================+
| project      | the project's name (blank on a nested host line)      |
+--------------+-------------------------------------------------------+
| session      | ``row_label``, the name ``oracle list`` and the       |
|              | notifications use                                     |
+--------------+-------------------------------------------------------+
| stage / lane | a session's stage and its pipeline, as                |
|              | ``working · tdd:green``;                              |
|              | ``orphan host · alive, pid N`` (its liveness as the   |
|              | status column words it), ``leaked worktree``,         |
|              | ``unreadable``; a nested host's ``current host`` or   |
|              | ``earlier host``                                      |
+--------------+-------------------------------------------------------+
| status       | ``ALERT``, ``note`` or ``ok``; a nested host's        |
|              | liveness, its pid (or the pids its sources disagree   |
|              | on) and what it waits on                              |
+--------------+-------------------------------------------------------+
| signals      | each signal and its detail: a high alert red, any     |
|              | other alert amber, a marker dim                       |
+--------------+-------------------------------------------------------+
| next         | the recommended command, or the step's label when     |
|              | there is nothing to run                               |
+--------------+-------------------------------------------------------+

A row with a high alert is drawn red throughout, and a host waiting on a
permission prompt or a question is a high alert. Measured with the suite's
three projects and five sessions, from a stale snapshot so it scans
in-process: the first render took 0.4 s, inside the 5-second acceptance.

Confirm-first actions
---------------------

Enter (or ``a``) on a line acts on its row; a nested host line acts for its
session. Nothing runs from the key itself (ADR-007 D18):

+--------------+---------------------------+--------------------------------------------------------+
| Step         | The modal                 | On ``y`` or Run                                        |
+==============+===========================+========================================================+
| ``info``     | The label and detail. No  | nothing; any key closes it                             |
|              | Run button                |                                                        |
+--------------+---------------------------+--------------------------------------------------------+
| ``run``      | ``run <argv>``,           | the runner starts it: no shell, no stdin, a 600 s      |
|              | ``in <cwd>``, each        | limit. A masked variable's real value is joined first, |
|              | variable ``env`` adds (a  | into the child's environment only. The output and exit |
|              | masked one as shown,      | status are shown, and the table refreshes              |
|              | marked "masked; the       |                                                        |
|              | session's recorded value  |                                                        |
|              | is used when it runs"),   |                                                        |
|              | and a note that host      |                                                        |
|              | markers and               |                                                        |
|              | ``INVARIANT_SESSION_ID``  |                                                        |
|              | are removed. Cancel is    |                                                        |
|              | focused                   |                                                        |
+--------------+---------------------------+--------------------------------------------------------+
| ``terminal`` | The same, plus the exact  | a ``session handoff`` launch:                          |
|              | line a new Terminal       | ``claude --name <session> --remote-control <session>`` |
|              | window will run           | in the ``cwd``, whose first prompt asks it to run the  |
|              |                           | step's command. It counts once the successor is seen   |
|              |                           | alive. No note is recorded and no host is ended        |
+--------------+---------------------------+--------------------------------------------------------+
| refused      | Why it will not run       | nothing                                                |
+--------------+---------------------------+--------------------------------------------------------+

**A masked value is joined when it runs, and only then** (BUG_093, the user's
ruling: use it, but mask it). The real value is never in a step, a confirm,
a Copy line, the snapshot or the audit log. ``Actions.perform`` asks its
``reveal`` (by default ``actions.recorded_values``, which is
``scan.replay_values``) for the values behind the step's ``masked`` names, from
the run its ``replay`` names, and adds them to the child's environment. A run is
appended and never rewritten, and ``started`` tells one pipeline of a session
from the next, so the reference names one set of values for good; each must
still mask to what was shown. A pipeline that moved, a run that is gone, or a
value that no longer masks alike runs nothing, and the outcome says why.
``command_of`` keeps the masked value, the masked names and the reference, so
two runs whose values mask alike are still two commands: a confirm for one
does not run the other.

``refusal`` refuses a runnable step on a row whose host is waiting on a prompt:
no confirmed action answers one, and a waiting row recommends nothing to run in
the first place. No confirmed action answers a prompt; since ADR-029
increments 5 and 6 the phone answers questions and permission prompts on a
separate path (``oracle/talk``), and this refusal stays as it is. It also refuses an ``argv`` that is not an ``invariant``
command, a ``cwd`` that does not exist, and a kind it does not know, because
the snapshot is a file and a file is not a reason to run a program.

``n`` opens the "New session" modal, a start in any registered project; its
rules are under "Start a session", "From the dashboard (increment 3)".

**The host facts are injected.** Which variables are host markers
(``without_host_markers``) and how a terminal is opened (``_handoff_launcher``,
``plan_launch`` and the successor watch) are ``hosts/claude_code_launch``'s. The
CLI's ``_oracle_actions`` hands them to ``Actions``, so the oracle still imports
nothing from ``hosts/``. The runner is reached through ``_oracle_runner``. The
suite replaces both seams for every test with recorders (``RecordingRunner``,
and an inert launcher), and the ``osascript`` guard stays the backstop.

**Setting it up.** See the installation guide's "The Session Oracle" section:
``pip install 'invariant[oracle]'`` (or add Textual to a uv tool install), then
``invariant oracle install`` and ``invariant oracle tui``.

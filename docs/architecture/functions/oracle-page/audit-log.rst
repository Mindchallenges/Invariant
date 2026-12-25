The web actions' audit log
==========================

Each action confirmed on the web page (IDEA_023 increment 2, ADR-008 D13)
appends two lines to ``<oracle home>/web/actions.log``, one when it starts and
one when it ends:

.. code:: json

   {"at": "<iso>", "event": "start", "job": "<id>", "device": "<8 hex>",
    "device_name": "<--name>", "row": "<project key>|<subject>", "kind": "run",
    "argv": ["invariant", "session", "merge", "--id", "<session>"], "cwd": "<dir>"}
   {"at": "<iso>", "event": "done", "job": "<id>", "device": "<8 hex>", "...": "as above",
    "exit": 0, "ok": true, "elapsed": 1.234, "tab": "closed_tab"}

``tab`` is on the done line of a close host that ran (exit 0) and nowhere else.

Since ADR-042 increment 6 (:need:`DEC_ADR_042_I6`) the watcher's reaper
appends one line of its own for each window it asked to end, with no start
line before it, no device and no command (nothing was run from the page):

.. code:: json

   {"at": "<iso>", "event": "reap", "kind": "reap", "row": "<project key>|host:<host id>",
    "project": "<name>", "session": "<id>", "host": "<host id>",
    "window": "invariant-<name>", "pid": 4242, "outcome": "ended", "closed": true}

``outcome`` is the end's (``ended``, ``failed``, ``unread`` or ``users``,
``cli/host_close``'s words) and ``closed`` whether the tmux session was ended
after it.

Each subscription to alerts that ends has a line too (:need:`DEC_ADR_027_B237`), from
whichever process saw it end. It names the device and holds no endpoint and no key:

.. code:: json

   {"at": "<iso>", "event": "alerts-ended", "device": "<8 hex>", "device_name": "<--name>",
    "why": "gone", "status": 410, "left": 0}

``why`` is ``gone``, ``off``, ``revoked``, ``moved`` or ``full``, ``status`` the push service's
answer where it gave one, and ``left`` how many the device still has.

+----------------------------------+-------------------------------------+
| Property                         | Why                                 |
+==================================+=====================================+
| **A record, not derived**        | Nothing else can say afterwards     |
|                                  | what was run from the phone, so the |
|                                  | log sits in ``web/`` beside the     |
|                                  | paired devices, not in the          |
|                                  | watcher's ``oracle/``. Only         |
|                                  | ``oracle status`` and ``doctor``    |
|                                  | read it back, and only its last 8   |
|                                  | KiB, for the last action            |
|                                  | (``AuditLog.last``, ADR-008 D17).   |
|                                  | It is appended to and never         |
|                                  | rewritten, rotated or locked: the   |
|                                  | page's process and the watcher's    |
|                                  | reaper append to it, and each line  |
|                                  | is a single ``O_APPEND`` write.     |
+----------------------------------+-------------------------------------+
| **No record, no action**         | The start line is written before    |
|                                  | the action runs. If it cannot be,   |
|                                  | the action is refused and nothing   |
|                                  | runs. A server killed mid-run       |
|                                  | therefore still leaves the start    |
|                                  | line. An end line that cannot be    |
|                                  | written is reported on the page's   |
|                                  | job.                                |
+----------------------------------+-------------------------------------+
| **No secrets**                   | No token, nonce, environment or     |
|                                  | output (so no masked value's real   |
|                                  | value either, BUG_093; a close's    |
|                                  | outcome is a fixed word, the next   |
|                                  | row): the device by id and name,    |
|                                  | the row by its key, and the command |
|                                  | by its ``argv`` and ``cwd``.        |
|                                  | ``exit`` is ``null`` for a terminal |
|                                  | step, which has no exit status.     |
+----------------------------------+-------------------------------------+
| **A close names its outcome by a | The one thing read from an action's |
| word**                           | output: a close host's last line    |
|                                  | becomes ``tab``, one of             |
|                                  | ``close_host``'s fixed outcome      |
|                                  | codes (``closed_tab``,              |
|                                  | ``closed_window``, ``not_allowed``, |
|                                  | ``no_tty``, ``not_terminal``,       |
|                                  | ``unknown_app``, ``busy``,          |
|                                  | ``no_tab``, ``tab_not_closable``,   |
|                                  | ``failed``;                         |
|                                  | ``closehost.outcome_word``,         |
|                                  | BUG_098). The line itself, and the  |
|                                  | processes, tty or error it may      |
|                                  | name, are never written; a line     |
|                                  | that is not one of the outcomes     |
|                                  | writes no ``tab``. Everything else  |
|                                  | stays "no output".                  |
+----------------------------------+-------------------------------------+
| **A start is an action too**     | A session started from the page     |
|                                  | (IDEA_030, ADR-009 D16) writes the  |
|                                  | same two lines with ``kind``        |
|                                  | ``start``, ``row``                  |
|                                  | ``<project key>|start``, and the    |
|                                  | ``argv`` and ``cwd`` of the         |
|                                  | ``claude`` line it ran in the main  |
|                                  | checkout, the first message         |
|                                  | included: it is part of what ran.   |
|                                  | ``exit`` is ``null``.               |
+----------------------------------+-------------------------------------+
| **Owner-only from creation**     | Opened                              |
|                                  | ``O_APPEND | O_CREAT | O_NOFOLLOW`` |
|                                  | with mode ``0600`` in a ``0700``    |
|                                  | ``web/``, so a symbolic link        |
|                                  | planted in its place is refused     |
|                                  | rather than followed.               |
+----------------------------------+-------------------------------------+
| **Clock times, machine-local**   | ``at`` is UTC to the second:        |
|                                  | ADR-007's D14 exception again,      |
|                                  | under the home and never committed. |
+----------------------------------+-------------------------------------+

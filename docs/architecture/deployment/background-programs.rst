The two programs that run in the background
===========================================

``invariant oracle install``, ``uninstall`` and ``status``
----------------------------------------------------------

``install [--interval 5] [--dry-run]`` writes and loads the agent; a second
``install`` replaces it cleanly. ``uninstall [--dry-run]`` unloads it and removes
the plist. ``status`` reports the agent and the snapshot: the snapshot's age is
its modification time (``watcher.snapshot_status``), and it is **stale** when it
is older than three of its own intervals, or missing. ``doctor`` adds one row
when the plist exists: ``oracle agent interpreter``, failing when the
interpreter has moved. ``install`` prints a note for each program it found only
in a well-known directory and a warning naming each it found nowhere, and
``status`` a ``programs`` line naming each the plist's ``PATH`` cannot find;
``doctor``'s ``oracle agent programs`` row warns of the same, and never fails
(BUG_155, ADR-028). See :doc:`cli.md </architecture/cli>`, "Oracle".

Both also judge the interpreter's environment (:need:`DEC_ADR_007_D20`).
An interpreter that exists is probed (``core/pydeps``; another interpreter in
a subprocess, ``<python> -I -c``, through the CLI's ``_python_probe`` seam)
and checked against the requirements the installed invariant declares: the
source ``pyproject.toml`` when the install is editable, else its metadata.
``status``'s ``interpreter`` and ``web python`` lines read ``INCOMPLETE`` in
place of ``ok`` while a distribution is missing or outside its specifier,
naming each and the repair (the ``uv tool install`` line the venv's receipt
reproduces, else ``pip install``) and then the agent's remedy, which
restarts it; ``--json`` carries the check as the agent's ``dependencies``.
``doctor``'s ``oracle agent interpreter`` and ``oracle web interpreter`` rows
fail the same way. A probe that cannot run leaves the line ``ok`` and says
the dependencies were not checked. Nothing is reinstalled, and neither
process checks itself at start-up.

Both also say whether the processes run the installed invariant (BUG_089).
``status`` stamps the installed tree (``build.stamp``) and compares it with the
``build`` a fresh snapshot carries, and with the page's report: ``build current (<digest>)``, or ``OLDER than the installed invariant``, which a fresh
snapshot with no stamp is too, since every build that writes snapshots stamps
them, and so is one whose own document carries a skew. ``doctor`` adds ``oracle watcher build`` when the watcher's plist exists and a fresh snapshot is behind
it, and ``oracle web build`` beside the page's rows; each fails while the
process is older. A stale snapshot or a page whose process is gone says
nothing about a running build, so there is no line and no row.

The CLI reaches the installer through the ``_oracle_installer`` seam. The suite
replaces it for every test with a recording installer over a temporary
``LaunchAgents`` directory, and the ``conftest.py`` guard makes ``subprocess.Popen``
refuse ``launchctl`` outright, with no marker that admits it. Real ``launchctl``
never runs in the suite.

**The guard** raises ``RefusedProgram``, a ``BaseException``, so code under test
that catches ``Exception`` (the watcher's notify path does, on purpose) cannot
swallow it. It reads the program from an argument list, a bare string, bytes
or a path (``os.fspath``), an ``executable=`` override, and, best effort, a shell
command string: ``shell=True``, or ``sh``/``bash``/``zsh -c``, where each command's
first word after assignments and ``exec``/``env`` wrappers is checked, one level
of nested ``sh -c`` included.

The page, always on (increment 3)
---------------------------------

``invariant oracle install --web [--port 7341]`` installs a second
LaunchAgent, ``dev.invariant.oracle.web``, whose plist runs ``oracle web --port N --wait``. The watcher's agent is untouched by it; ``oracle uninstall --web``
removes the page alone and ``oracle uninstall`` removes both (ADR-008 D15).

+--------------------------+---------------------------------------------------------------+-----------------------+
| Key                      | Value                                                         | Why                   |
+==========================+===============================================================+=======================+
| ``Label``                | ``dev.invariant.oracle.web``                                  | Its own agent: a      |
|                          |                                                               | listener that fails   |
|                          |                                                               | takes no notification |
|                          |                                                               | with it, and the page |
|                          |                                                               | stays opt-in.         |
+--------------------------+---------------------------------------------------------------+-----------------------+
| ``ProgramArguments``     | ``[<python>, -m, invariant, oracle, web, --port, N, --wait]`` | The watcher's rules   |
|                          |                                                               | for the interpreter.  |
|                          |                                                               | Never                 |
|                          |                                                               | ``--allow-loopback``. |
+--------------------------+---------------------------------------------------------------+-----------------------+
| ``RunAtLoad``,           | ``true``                                                      | As the watcher's.     |
| ``KeepAlive``            |                                                               | ``--wait`` means it   |
|                          |                                                               | never exits for a     |
|                          |                                                               | missing tailnet, so   |
|                          |                                                               | launchd has no crash  |
|                          |                                                               | to restart.           |
+--------------------------+---------------------------------------------------------------+-----------------------+
| ``StandardOutPath``,     | ``<oracle home>/oracle/web.log``                              | The loop's state      |
| ``StandardErrorPath``    |                                                               | changes only:         |
|                          |                                                               | waiting, serving, a   |
|                          |                                                               | changed address, a    |
|                          |                                                               | failed bind. Requests |
|                          |                                                               | are never logged,     |
|                          |                                                               | because a request     |
|                          |                                                               | line can carry a      |
|                          |                                                               | pairing code.         |
+--------------------------+---------------------------------------------------------------+-----------------------+
| ``EnvironmentVariables`` | ``PATH``, and ``INVARIANT_HOME`` only if set                  | ``PATH`` finds        |
|                          |                                                               | ``invariant`` (an     |
|                          |                                                               | action runs it),      |
|                          |                                                               | ``claude`` (a resume  |
|                          |                                                               | or a start from the   |
|                          |                                                               | page opens it,        |
|                          |                                                               | IDEA_030), git,       |
|                          |                                                               | osascript and         |
|                          |                                                               | ``tailscale``, then   |
|                          |                                                               | the interpreter's own |
|                          |                                                               | directory, then the   |
|                          |                                                               | system directories.   |
|                          |                                                               | Built as the          |
|                          |                                                               | watcher's, with the   |
|                          |                                                               | same well-known       |
|                          |                                                               | fallback and the same |
|                          |                                                               | warning for a program |
|                          |                                                               | found nowhere         |
|                          |                                                               | (ADR-028). No         |
|                          |                                                               | ``TERM``, which       |
|                          |                                                               | launchd does not set  |
|                          |                                                               | either:               |
|                          |                                                               | ``web.run_program``   |
|                          |                                                               | gives Tailscale's CLI |
|                          |                                                               | one (BUG_084, "Over   |
|                          |                                                               | HTTPS").              |
+--------------------------+---------------------------------------------------------------+-----------------------+

``LaunchdInstaller`` takes the label, so both agents are written, loaded,
replaced and checked by one code path. The CLI reaches the second through
``_oracle_web_installer``, which the suite replaces with a recording installer
over the watcher's temporary directory and the same recording launchctl.

**The loop** (``oracle/webservice.WebService``, ADR-008 D16):

.. mermaid::

   stateDiagram-v2
       [*] --> waiting: no Tailscale address
       [*] --> serving: addresses found, bound
       waiting --> waiting: still none, or the bind failed (look again in 10 s)
       waiting --> serving: addresses found, bound
       serving --> serving: same addresses (look again in 30 s)
       serving --> serving: addresses changed: close, bind the new ones
       serving --> waiting: addresses gone: close
       serving --> serving: certificate renewed (same name): swapped in, no rebind
       serving --> serving: first certificate, lost, or a new name: close, bind over https or http
       serving --> [*]: stopped (report removed)
       waiting --> [*]: stopped (report removed)

Discovery is the foreground's (``_oracle_web_addresses``), filtered to
Tailscale's ranges again inside the loop. Each listener gets a fresh ``WebApp``
bound to its addresses, for the ``Host`` check, and all of them share one
``RemoteActions``, so jobs survive a rebind. The pause is the
``_oracle_web_wait`` seam, which the suite replaces with a scripted recorder,
so no test sleeps.

**The report.** On each change of state the loop writes
``<oracle home>/oracle/web.json`` (the format is in
:doc:`state_model.md </architecture/state_model>`, "User-level state"). ``web_status`` reads it,
checks its pid with ``scan.pid_exists``, counts the paired devices and reads the
audit log's last line (``AuditLog.last``, the last 8 KiB only). ``oracle status``
prints that under the watcher's lines, and ``doctor`` adds ``oracle web interpreter`` and ``oracle web page`` when the web plist exists, asking launchd
nothing (ADR-008 D17). Since ADR-029 increment 7 the report also carries
``talk``, what the page's reads of running sessions could not read, which
``doctor``'s ``oracle talk`` row names ("Shipped: Claude Code drift in
doctor" below).

**A restart when invariant changes** (BUG_089). The loop is handed the scan
cache's ``BuildWatch`` and the page's ``RemoteActions``. Each step first checks
the installed tree; while it is moving the loop looks again every 5 seconds
(``BUILD_SECONDS``) instead of 30. Once it has held still, the page drains:
``RemoteActions.close`` makes every new action and start a 409, "the oracle is
restarting to pick up an updated invariant; nothing ran", and the loop
restarts only when ``RemoteActions.running()`` is zero, so a confirmed action
already running is never cut off; each action has the runner's 600-second
limit, so the wait is bounded. Then ``run`` returns with ``restarting`` set, the
listener closes and the report is removed, and ``oracle web --wait`` runs
itself again through ``_oracle_restart``, as the watcher does. Paired devices,
the audit log and the certificate are files and survive it. A confirm not yet
acted on is lost with the process's nonces and is asked again ("Look again"),
and a job's result is the audit log's, as after any restart (D18). The
report carries ``build``, the stamp the page started from.

.. mermaid::

   stateDiagram-v2
       serving --> serving: tree unchanged (look again in 30 s)
       serving --> settling: tree changed (look again in 5 s)
       settling --> settling: still changing
       settling --> draining: held still 5 s, new actions refused
       draining --> draining: actions still running (look again in 5 s)
       draining --> [*]: none running, so close, remove the report, re-exec

**The certificate, inside the loop** (IDEA_026, ADR-008 D19–D23). With the
tailnet up, each look also calls ``Certificates.ensure``: it reads the kept
``web/tls/oracle.pem`` and asks Tailscale through the seam only when fewer than
30 days remain or there is none, at most hourly while the answer stays the
same (every 10 minutes with none). A renewal for the same name is swapped
into the running listener's ``Served``, so the next connection gets it with no
restart. A first certificate, a lost one (expired, renewal failing) or one
for a new name makes the loop listen again: over HTTPS on the same port,
whose plain-HTTP requests get only a ``307`` to the https name, or over plain
HTTP with the page's warning. The report gains ``scheme`` and ``certificate``,
which ``oracle status`` prints as ``certificate  <name> expires <when> (in N days)`` and ``doctor`` checks as ``oracle web certificate``.

**The page recovers.** The refresh loop never stops (D6), so a listener or
agent restart is recovered by itself within the backoff. A look at the page
(visible again, focus, restored, back online) cuts the backoff short and
reads at once, with no second read while one is in flight. A job the
restarted server no longer knows (``/api/job`` 404) is reported lost, with a
pointer to the audit log, instead of being polled forever (D18). A page open
over plain HTTP when the listener moves to HTTPS gets the redirect on its
next read, which it does not follow; it reloads, and the browser follows the
redirect to the https name (D23).

.. comp:: The watcher's LaunchAgent
   :id: COMP_AGENT_ORACLE_WATCH
   :uses: COMP_ORACLE_WATCHER

   The user LaunchAgent that keeps ``invariant oracle watch`` running on macOS,
   its plist under ``~/Library/LaunchAgents`` written by ``oracle/launchd``
   (ADR-007 D17).

.. comp:: The web page's LaunchAgent
   :id: COMP_AGENT_ORACLE_WEB
   :uses: COMP_ORACLE_WEBSERVICE

   The second LaunchAgent, running ``invariant oracle web --wait``, so the page
   is served whenever the Mac is up (ADR-008 D15).

The web page loop's report
--------------------------

``oracle web --wait``, the mode the web page's LaunchAgent runs (IDEA_023
increment 3, ADR-008 D16, D17), writes ``<oracle home>/oracle/web.json`` each
time its state changes:

.. code:: json

   {"version": 1, "pid": 4242, "state": "waiting|serving",
    "addresses": ["<tailnet address>"], "port": 7341,
    "urls": ["https://<host>.<tailnet>.ts.net:7341/"], "since": "<iso>", "error": null,
    "scheme": "https|http",
    "certificate": {"name": "<host>.<tailnet>.ts.net", "not_after": 1800000000.0,
                    "expires": "<iso>", "error": null},
    "build": {"version": "0.1.0", "digest": "<16 hex>", "files": 75},
    "talk": [{"reason": "an assistant entry with an unknown block 'x'",
              "version": "2.1.340", "since": "<iso>"}]}

``build``, the stamp of the installed tree the page started from, was added
by BUG_089, within version 1; a running page whose report has none is older
than stamps, and reported so.

``scheme`` and ``certificate`` were added by IDEA_026 (ADR-008 D23), within
version 1: a reader that does not know them reads the rest as before.
``certificate`` is the one being served (``name``, ``not_after`` and ``expires`` are
``null`` over plain HTTP) and ``error`` is why the last request to Tailscale
failed, until one succeeds. Over plain HTTP ``urls`` lists each address with
``http://``, as before.

``talk`` was added by ADR-029 increment 7 (:need:`DEC_ADR_029_D58`), within
version 1: what the page's reads of running sessions could not read, one
entry per reason and Claude Code version, oldest first. ``reason`` is the host
module's words for the shape it did not know, at most 200 characters, never a
session's text (ADR-009 D17); ``version`` is the Claude Code version the read
named, or ``null``; ``since`` is when the page first met it, UTC to the second.
At most 16 entries; one the page has not met again for 24 hours is dropped.
It is ``null`` from a loop that was handed no ledger, and a report without it
is from a page older than the field. ``doctor``'s ``oracle talk`` row reads it
(:need:`DEC_ADR_029_D59`).

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Derived, safe to delete**      | It says what one running process |
|                                  | is doing, nothing more, so it    |
|                                  | sits in ``oracle/`` beside the   |
|                                  | snapshot. The loop removes it    |
|                                  | when it stops;                   |
|                                  | ``oracle uninstall`` removes it  |
|                                  | after the ``bootout``, because   |
|                                  | launchd's SIGTERM ends the       |
|                                  | process first. A report left by  |
|                                  | a process that died says so: its |
|                                  | ``pid`` is checked alive on      |
|                                  | every read.                      |
+----------------------------------+----------------------------------+
| **Written on a change, not on a  | ``waiting`` to ``serving``, a    |
| timer**                          | new address set, a new bind      |
|                                  | error, a certificate renewed,    |
|                                  | lost or failing, a ``talk``      |
|                                  | entry met or dropped (never a    |
|                                  | read). ``since`` is              |
|                                  | when the state began, so a       |
|                                  | steady loop writes nothing. Its  |
|                                  | pid's liveness, not the file's   |
|                                  | age, says whether anything is    |
|                                  | behind it.                       |
+----------------------------------+----------------------------------+
| **``error`` means waiting for a  | A bind that failed (a port in    |
| reason**                         | use) leaves ``state: waiting``   |
|                                  | with the error. ``doctor`` fails |
|                                  | on it; waiting for Tailscale     |
|                                  | with no error passes.            |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``since`` is UTC to the second:  |
|                                  | the D14 exception again, under   |
|                                  | the home and never committed.    |
+----------------------------------+----------------------------------+

``web.log`` is the agent's output, like ``watcher.log``: appended to, never read
back, safe to delete. It holds the state changes and never a request line.

As built for BUG_089: the oracle out of date
--------------------------------------------

When the document's ``oracle.skew`` is set, the oracle running the page is
older than the invariant installed under it (:doc:`oracle.md </architecture/oracle>`, "An older
oracle"). ``panel.view`` then puts one card first under Problems, with the row
key ``oracle|build``, which no project row can have, and a detail under the same
key; the page draws both with the components it has, so the script is
unchanged.

+-------------------+--------------------------------------------------+
| Element           | Rule                                             |
+===================+==================================================+
| The card          | Kicker "Session Oracle", title "The oracle is    |
|                   | out of date", one problem chip ("Restarting"     |
|                   | when the installed tree changed, so the oracle   |
|                   | restarts itself; "Restart needed" when only a    |
|                   | rule gap shows it), the note "Not read:          |
|                   | ``<names>``" when it left projects unread, no    |
|                   | button, not a tap card                           |
+-------------------+--------------------------------------------------+
| The count         | It counts once on the Problems tile and in the   |
|                   | document title, however many projects it left    |
|                   | unread                                           |
+-------------------+--------------------------------------------------+
| No project blamed | A project left unread has no card at all: never  |
|                   | "Cannot read this project" for the oracle's own  |
|                   | age                                              |
+-------------------+--------------------------------------------------+
| The detail        | "What is going on" says what happened and        |
|                   | whether it restarts itself, then which projects  |
|                   | it cannot read until then; no step; "Technical   |
|                   | details" carries both stamps, the rule ids this  |
|                   | build lacks, each unread project's load error,   |
|                   | and the commands that restart it by hand         |
+-------------------+--------------------------------------------------+

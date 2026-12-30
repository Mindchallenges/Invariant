Start a session
===============

``invariant oracle start-session <project> [--prompt TEXT] [--name LABEL] [--dry-run]`` opens a new macOS Terminal window running ``claude --name <name> --remote-control <name> [prompt]`` in a registered project's main checkout.
It is the core the panel's "New session" sheet and the TUI's ``n`` run
(IDEA_030 increments 2 and 3). The decisions are ADR-009 D16's.

+------------------------------+---------------------------------+----------------------+
| Module                       | Owns                            | Never does           |
+==============================+=================================+======================+
| ``startsession``             | ``session_name``                | Import ``hosts/``;   |
|                              | (``<project>-<label>``,         | launch anything;     |
|                              | slugged, ``-2``, ``-3`` past a  | block a start on a   |
|                              | name in use), ``default_label`` | fact                 |
|                              | (``MMDD-HHMM``, local),         |                      |
|                              | ``open_windows`` and            |                      |
|                              | ``start_facts`` (pure, over one |                      |
|                              | project of the ``assess``       |                      |
|                              | document, for the panel to      |                      |
|                              | reuse), ``checkout_changes``    |                      |
|                              | (one ``git status --porcelain`` |                      |
|                              | with optional locks off),       |                      |
|                              | ``fact_lines``                  |                      |
+------------------------------+---------------------------------+----------------------+
| ``hosts/terminal_tabs``      | ``TerminalTabs`` and            | Close a tab by tty   |
|                              | ``TerminalAppTabs``: the arm    | alone from a launch  |
|                              | lines, the arm helper and the   | file; act from the   |
|                              | detached settle (ADR-031 D16)   | oracle               |
+------------------------------+---------------------------------+----------------------+
| ``hosts/claude_code_launch`` | ``plan_launch`` with an         | Decide the project,  |
|                              | optional prompt; the            | the name or whether  |
|                              | ``exec``-ed typed line and the  | to start             |
|                              | launch file that pauses on a    |                      |
|                              | failed start                    |                      |
|                              | (``launch_script``,             |                      |
|                              | ``LAUNCH_PAUSE``, IDEA_035) and |                      |
|                              | ends with the port's arm lines  |                      |
|                              | (ADR-031 D16);                  |                      |
|                              | ``require_default_permissions`` |                      |
|                              | and ``PERMISSION_FLAGS``;       |                      |
|                              | ``LAUNCH_UNSET`` (the host      |                      |
|                              | markers and                     |                      |
|                              | ``INVARIANT_HANDOFF``);         |                      |
|                              | ``names_in_use``,               |                      |
|                              | ``command_names_in_use``        |                      |
+------------------------------+---------------------------------+----------------------+
| CLI                          | ``cmd_oracle_start_session``;   | Pass a permission    |
|                              | ``_open_claude_window``, the    | flag; accept a path  |
|                              | one way invariant opens a       | the index does not   |
|                              | Claude window                   | name                 |
|                              | (``session handoff``, the       |                      |
|                              | dashboard's terminal step and   |                      |
|                              | this command); the              |                      |
|                              | ``_oracle_names_in_use`` seam   |                      |
+------------------------------+---------------------------------+----------------------+

.. mermaid::

   sequenceDiagram
       participant Cmd as oracle start-session
       participant Index as oracle/index
       participant Start as oracle/startsession
       participant Host as hosts/claude_code_launch (injected)
       Cmd->>Index: match(project): key, root or name
       Note over Cmd: not registered, no manifest at its root, or host.kind not claude_code: refused, nothing launched
       Cmd->>Host: names in use (live records, ps)
       Cmd->>Start: session_name(project, label, taken)
       Cmd->>Start: start_facts(scan of that project, checkout_changes(root))
       Cmd->>Host: plan_launch(claude, name, prompt, root): launch file, typed line
       Note over Host: refused: a permission flag in argv, a prompt starting with '-'
       Cmd->>Host: _handoff_launcher().launch(plan); successor watch
       Host-->>Cmd: pid of the live claude, or a failure with the line to run by hand

**Which projects.** The selector is matched as ``projects remove`` matches
it: key, then root, then name. A selector that names no entry is refused
(exit 2), so a free path is never launched; a root that lost its manifest is
refused with a pointer to ``projects prune``, and so is a project whose
``host.kind`` is not ``claude_code``. The window starts in the entry's ``root``,
the main checkout's spelling of the project.

**The name.** ``--name`` is the label; the name is ``<project>-<label>``, each
part slugged as a session name is (lower case, runs of other characters
folded to ``-``), so it cannot start with ``-``. Without ``--name`` the label is
the local time, ``MMDD-HHMM``. A name held by a live Claude window gets ``-2``,
then ``-3``: the names in use are the ``name`` of each Claude Code per-process
record whose pid is alive, and every ``--name``/``-n`` and
``--remote-control``/``--rc`` value on a ``claude`` line of the process table. The
CLI reads them through ``_oracle_names_in_use``, which the suite replaces
everywhere.

**The prompt.** Optional; an empty one is none. It is the last argument,
quoted by ``shlex`` into the launch file the handoff writes (mode 0600, removed
as ``claude`` starts), never in the typed line. One that starts with ``-`` is
refused, because ``claude`` would read it as a flag; one that only mentions a
flag is data.

**The facts.** Printed before the launch and in the JSON, and neither
blocks it: ``open_windows``, the distinct hosts the scan knows to be alive in
the project (a session's current or earlier host, or an orphan; unknown
liveness does not count), and ``uncommitted``, the paths ``git status --porcelain`` lists in the main checkout (ignored files do not count), with
``dirty`` (``null`` when git cannot say). The checkout is read with
``GIT_OPTIONAL_LOCKS=0``.

**What it never does.** It passes no ``--dangerously-skip-permissions``,
``--allow-dangerously-skip-permissions`` or ``--permission-mode``, and
``LaunchPlan`` refuses one. It creates no invariant session and records no
note; the typed line unsets an inherited ``INVARIANT_HANDOFF``, so the new
window claims nothing. It ends no host.

**When the window counts.** As for a handoff: once the successor watch sees
a new ``claude`` carrying the name's flags still alive 3 s after it appeared,
within 15 s. Otherwise the command fails, removes the launch file, and
prints the line to run by hand.

**When the window ends** (IDEA_035, ADR-031 D16). The typed line is ``exec env -u … INVARIANT_TAB=self_closing /bin/sh <launch file>``: the window's shell is replaced, so when
Claude exits no prompt is left. The launch file runs ``claude`` as
its child. When Claude fails to start (a non-zero exit up to 128 within
``LAUNCH_PAUSE_SECONDS``, 30 s, of starting) at a terminal, it
prints "claude exited with status N. Press Return to close this window." and
waits, so a start-up crash does not vanish with the window; a later failure
or an ending by a signal, such as a close's SIGTERM, never waits. Then the
launch file runs the terminal-app port's arm helper with its tty: while the
file still holds the tty, the helper asks Terminal for the ``id`` of the
window whose tab is on it, starts a detached settle (a session of its own, no
terminal, no streams) and returns; the file exits 0, and the settle closes
that tab, only in that window, on that tty and with no process left (the
window whole when it is the only tab). No "[Process completed]" tab is left,
whichever route ended Claude, and the person's Terminal profiles are not
touched. A checkout the file cannot enter keeps its window, as before. A launch that fails before Claude starts is the same
failure as before: the watch sees no successor, and the by-hand line, which
is never ``exec``-ed, is printed to paste into a shell that is already up. The
same holds for the panel's start, the dashboard's ``n`` and its terminal
step, and ``session handoff``, which all open their window here. The JSON's ``name`` is what a later scan
matches the window by (the record's ``launched_name``), which the panel's
"Starting…" card uses; its ``label`` is the label the name was made from.

From the phone (increment 2)
----------------------------

The panel's "New session…" sheet runs the command's own two steps, not a copy
of them. The CLI splits ``start-session`` into ``_start_prepare`` (resolve the
project from the index, check its manifest and host kind, name the window,
read the facts, build the plan without staging it) and ``_start_launch``
(``_open_claude_window`` in the entry's root), and hands the page both as an
``oracle/startsession.Starter``. ``oracle/webactions`` imports neither the CLI
nor ``hosts/``.

.. mermaid::

   sequenceDiagram
       participant Page as Phone (New session sheet)
       participant Web as web
       participant Srv as webactions
       participant Start as Starter (the CLI's prepare and launch)
       participant Host as hosts/claude_code_launch (via the CLI)
       Page->>Web: GET /api/start/confirm?project=KEY&label=L&prompt=P
       Web->>Srv: confirm_start(device, KEY, L, P)
       Srv->>Srv: fresh read of the project KEY is of
       Srv->>Start: prepare(KEY, L or None, P or None, that project of the read)
       Note over Start: index.match(KEY), manifest, host.kind, name, facts, plan (not staged). A refusal is the command's own
       Start-->>Srv: name, label, argv, cwd, facts
       Srv-->>Page: the sheet's words, and a nonce bound to (device, KEY|start, label, name, prompt)
       Note over Page: every edit asks again after 400 ms, Start session waits for the answer
       Page->>Web: POST /api/start {project: KEY, nonce} (this page's Origin)
       Web->>Srv: start(device, KEY, nonce)
       Srv->>Srv: spend the nonce, fresh read, prepare again from the confirmed label and prompt
       Note over Srv: the name changed (another window took it), or any refusal: 409, nothing ran
       Srv->>Srv: reserve KEY|start (one per project), audit start line
       Srv->>Start: launch(prepared), in a thread
       Start->>Host: _open_claude_window(name, prompt, root): plan, launcher, successor watch
       Srv->>Srv: audit end line, the job's words (Why from invariant's own line)
       Page->>Web: GET /api/state (every refresh)
       Web->>Srv: observe(document): a live host launched as the name? mark it appeared

+---------------------------------+-------------------------------------------------------+
| Step                            | Rule                                                  |
+=================================+=======================================================+
| The project                     | Only a key the page got from the snapshot's project   |
|                                 | list is offered, and the server resolves whatever it  |
|                                 | is sent through ``ProjectIndex.match``, as the        |
|                                 | command does. A path that names no entry is refused   |
|                                 | with the command's own sentence; nothing is launched  |
|                                 | (ADR-009 D16)                                         |
+---------------------------------+-------------------------------------------------------+
| The label and the first message | Validated where the command validates them: a label   |
|                                 | with no letter or digit is refused by                 |
|                                 | ``session_name``, and a first message that starts     |
|                                 | with ``-`` by ``plan_launch``. A blank label takes    |
|                                 | the time, a blank message is none. A first message    |
|                                 | over 4000 characters (``startsession.MAX_PROMPT``) is |
|                                 | refused before anything is asked, because it travels  |
|                                 | in the confirm's query string                         |
+---------------------------------+-------------------------------------------------------+
| The nonce                       | Bound to the device, the row ``<key>|start`` and the  |
|                                 | tuple ``("start", key, label, name, prompt)`` the     |
|                                 | server answered. The start carries only the project   |
|                                 | and the nonce; the label and prompt are the server's  |
|                                 | own copy. A row's nonce cannot start a session and a  |
|                                 | start's nonce cannot run a row's step: the rows       |
|                                 | differ                                                |
+---------------------------------+-------------------------------------------------------+
| The name at the start           | Prepared again, with fresh names in use. If it is no  |
|                                 | longer the name the sheet showed, the start is        |
|                                 | refused, 409, and the sheet is opened again; a window |
|                                 | is never started under a name the person did not see  |
+---------------------------------+-------------------------------------------------------+
| One at a time                   | The job is keyed ``<key>|start``, so a second start   |
|                                 | in the same project waits for the first launch (at    |
|                                 | most the successor watch's 15 s); starts in two       |
|                                 | projects run side by side, under ``MAX_RUNNING``      |
+---------------------------------+-------------------------------------------------------+
| The audit                       | The start and end lines of every action, with         |
|                                 | ``kind`` ``start``, the ``argv`` of the ``claude``    |
|                                 | line (the prompt included: it is what ran) and the    |
|                                 | ``cwd``. ``exit`` is ``null``                         |
+---------------------------------+-------------------------------------------------------+
| A launch that failed            | The ``InvariantError`` the launcher raised becomes    |
|                                 | the job's output as ``invariant: <message>``, so      |
|                                 | "Why" quotes invariant's own sentence (ADR-009 D9)    |
+---------------------------------+-------------------------------------------------------+
| The window appearing            | ``RemoteActions.observe``, on every ``/api/state``,   |
|                                 | marks a start once ``startsession.find_started``      |
|                                 | finds a host in its project that is alive and whose   |
|                                 | ``launched_name`` is the start's name. The panel      |
|                                 | draws the rest                                        |
|                                 | (:doc:`oracle-panel.md </architecture/oracle-panel>`, |
|                                 | "As built in IDEA_030 increment 2")                   |
+---------------------------------+-------------------------------------------------------+

The seams are the command's: ``_oracle_names_in_use``, ``_oracle_cache``,
``_handoff_launcher`` and ``_handoff_successor``. The suite replaces all four, so
no test opens a window, reads the process table or reads ``~/.claude``.

.. _start-from-the-app:

From the app
------------

"New conversation" on a project's screen (:need:`DEC_ADR_045_I26D`) begins the command itself, as every change of the app is
made (:need:`COMP_ORACLE_SIGNEDRUNS`), and not the page's two steps: a bigger model than the project's own waits for the
passkey, for longer than an action of the page may last. What the sheet says in each state is
:doc:`/architecture/interfaces/oracle-app/new-task`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant N as oracle/newtalk
       participant R as oracle/signedruns
       participant C as oracle start-session
       participant M as The Mac
       U->>P: New conversation
       P->>N: GET /conversation/new: the first line, the models
       loop at once, each pause in typing, each pick
           P->>N: POST /conversation/new/plan: the name, the message, the model
           N->>N: private? too long? a command? bigger than the project's own?
           N->>M: prepare: the name it would get, others that are open, the main folder
           N-->>P: why not, with the words to mark, or a turn with what was looked at
       end
       U->>P: Open the conversation
       P->>N: POST /conversation/new/open: the turn
       N->>M: prepare again, with the name that was shown
       Note over N: the name is taken by now, or it asks for more than was shown: nothing is begun
       N->>R: begin: the message goes into a private file
       R->>C: the project, --name, --if-named, --prompt-file, --model, --sign
       C->>C: read the file, look through it for private text
       opt a bigger model
           C->>R: a request, with this run's number
           U->>P: Use my passkey
           P->>R: POST /conversation/new/sign
           C->>C: is the name still free? keep the record in the Mac's log
       end
       C->>C: take the run's number out of its environment
       C->>M: open the window, watch until its program is alive
       C-->>R: written, and the name
       loop until it is there
           P->>N: GET /conversation/new/opened
           N->>M: is there an open conversation of this name?
           N-->>P: its key, or that it is looked for, or after a minute that it is not to be seen
       end

- **The name is one thing from the plan to the last list.** The command makes it (``session_name``), ``--if-named`` holds the command to it, and what the app calls
  the conversation, before it is there and after, is ``sessionreads.spelled`` of it, until it has a task and goes by that one's title. The time in a name nobody typed is taken once, with the plan.
- **The run's number does not reach the conversation.** A command that is begun from the app finds it in its environment and puts it on its request, which then is not announced. An agent
  that inherited it would ask for signatures nobody is told of. So the command takes it out before it opens anything.
- **Where the first message is.** In the app's memory, and in its tab once the Mac found nothing private in it; in the web agent's memory with its plan; in a file of the user's alone under ``~/.invariant/web/handed/`` while the command runs, until somebody asks how it went, this device begins
  its next change or Oracle starts anew; in the launch file until the program has begun; and, with a passkey, in the request and in the Mac's log of what was signed. The command's JSON answer has it too (``prompt``, ``argv`` and ``by_hand``), which the web agent keeps in a temporary file without a name and in its memory for as long as it remembers the run. A fingerprint of it, without its words, stays in ``oracle/typed.json``, as of every first message (:need:`DEC_ADR_045_I8`). It is in no argument of ``invariant`` and in no line of the audit. **It is an argument of the agent's program,** as every first message is, so the Mac's list
  of programs has it while the conversation is open. That is why private text is refused here and not in a message sent later.
- **With the app closed** the command goes on, and so does the conversation. With Oracle started anew too: only what became of the turn is forgotten. A request that still waits has a card then.

From the dashboard (increment 3)
--------------------------------

``n`` in ``invariant oracle tui`` opens ``StartScreen``, the same confirm in a
Textual modal. ``cmd_oracle_tui`` hands ``OracleApp`` the Starter
``_oracle_starter`` builds for the page, so the modal reaches
``_start_prepare`` and ``_start_launch`` and nothing else; ``oracle/tui`` imports
neither the CLI nor ``hosts/``.

.. mermaid::

   sequenceDiagram
       participant Key as n (OracleApp)
       participant Modal as StartScreen
       participant Start as Starter (the CLI's prepare and launch)
       participant Host as hosts/claude_code_launch (via the CLI)
       Key->>Modal: choices(the shown read), the highlighted row's project_key
       loop every edit, after 0.3 s, in a worker thread
           Modal->>Start: prepare_in(the shown read, key, label or None, message or None)
           Start-->>Modal: name, facts, by_hand, cwd, or the command's refusal
           Note over Modal: an answer for fields that moved since is dropped. Start is enabled only on a current answer
       end
       Modal-->>Key: Start: (key, prepared). Cancel or Escape: nothing
       Key->>Key: a fresh read (the dashboard's loader), in a worker thread
       Key->>Start: again(that read, key, the resolved label, the shown name, the message)
       Note over Key: the name moved, or any refusal: did not start, nothing ran
       Key->>Start: launch(prepared)
       Start->>Host: _open_claude_window(name, prompt, root)
       Key->>Key: OutputScreen New session: started as NAME, or did not start and why. Then a refresh

+---------------+------------------------------------------------------+
| Step          | Rule                                                 |
+===============+======================================================+
| The key       | ``n``, named "new session" in the footer. It offers  |
|               | nothing when the app has no Starter, or the shown    |
|               | read lists no project                                |
+---------------+------------------------------------------------------+
| The project   | A ``Select`` of ``startsession.choices`` of the read |
|               | the table shows, every registered project by name;   |
|               | the highlighted line's ``project_key`` is            |
|               | preselected (a nested host line carries its          |
|               | session's), else the first. Whatever is chosen is    |
|               | resolved by ``ProjectIndex.match`` in ``prepare``,   |
|               | as the command resolves it                           |
+---------------+------------------------------------------------------+
| The fields    | An optional first message and a label; the first     |
|               | message has the focus, so the dashboard's            |
|               | single-letter keys type into it. A blank label takes |
|               | the time, a blank message is none, as on the page    |
+---------------+------------------------------------------------------+
| What it shows | The full name, the first message, ``fact_lines``     |
|               | (the open windows and the main checkout's            |
|               | uncommitted changes, as the command prints them),    |
|               | the exact ``by_hand`` command and its folder, and    |
|               | that Claude runs in its default permission mode. A   |
|               | refusal replaces them with "will not start:          |
|               | ``<why>``", the command's own sentence               |
+---------------+------------------------------------------------------+
| Asking again  | Each edit disables Start and asks again 0.3 s after  |
|               | the last keystroke (``tui.START_DEBOUNCE``), in a    |
|               | thread worker, because the names in use cost a       |
|               | process-table read. An answer for fields that have   |
|               | moved on since is dropped                            |
+---------------+------------------------------------------------------+
| Start         | ``Starter.again``, the page's own rule: prepare      |
|               | again from a fresh read with the label the modal     |
|               | resolved (so a default time label is not taken       |
|               | twice) and refuse if the name or the message         |
|               | differs. Then ``launch``, in a worker thread. No     |
|               | nonce: the modal and the button are one process on   |
|               | the Mac, not a request from another device           |
+---------------+------------------------------------------------------+
| The outcome   | An ``OutputScreen`` titled "New session": "done" and |
|               | "started as ``<name>``" with the launcher's lines,   |
|               | or "failed" and "did not start: ``<why>``",          |
|               | invariant's own sentence for a refusal or a window   |
|               | that did not open. Any other error is shown the same |
|               | way and the dashboard goes on. The table refreshes   |
|               | afterwards                                           |
+---------------+------------------------------------------------------+
| The audit     | None: the audit log is the page's record of what     |
|               | remote devices ran (ADR-008 D13). A start from the   |
|               | TUI is a person at the Mac, like ``start-session``   |
|               | in a terminal                                        |
+---------------+------------------------------------------------------+

The dashboard keeps refreshing under the modal: its timer belongs to the
app, and the modal's workers are in their own group. The tests drive the
modal through ``App.run_test()`` with a recording Starter, and through the
CLI's own Starter behind the suite's launcher and successor seams, so no
test opens a window.

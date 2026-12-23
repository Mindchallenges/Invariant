``oracle/launchd``
==================

.. comp:: ``oracle/launchd``
   :id: COMP_ORACLE_LAUNCHD
   :part_of: SUB_ORACLE

   **Owns:** The LaunchAgent: ``plist_for`` (absolute interpreter, explicit ``PATH``, log
   under the home), ``search_path`` (each agent's ``PATH`` from where its
   programs are found, a well-known fallback, and the programs found nowhere,
   ADR-028), ``LaunchdInstaller`` (install, reinstall, uninstall, status, the
   interpreter and programs checks ``doctor`` runs), ``RecordingLaunchctl`` for
   tests. Since ADR-042 increment 4 (:need:`DEC_ADR_042_I4`) ``tmux`` is one
   of both agents' programs: the watcher's crash resume and the page's start
   launch into tmux.

   **Never does:** Run ``launchctl`` except through its injected runner; import
   the watcher

``OLAUNCHD`` is the LaunchAgent that keeps ``oracle watch`` running (increment
6). ``CLI --> OLAUNCHD`` is its only arrow: the module builds the plist with
``plistlib`` and runs ``launchctl`` through an injected runner, and imports
nothing else from the oracle. The plist runs ``python -m invariant oracle watch``, so the daemon is the CLI again rather than a new entry point, and no
arrow from ``OLAUNCHD`` to ``OWATCH`` exists. The CLI reaches it through the
``_oracle_installer`` seam, which the suite replaces (ADR-007 D17).

``oracle/launchd``
------------------

The watcher is useful only while it runs, so on macOS it is a user
LaunchAgent: ``~/Library/LaunchAgents/dev.invariant.oracle.plist``, loaded into
the person's GUI domain, ``gui/<uid>``. It is the first long-lived process this
library starts (ADR-007 D17).

``plist_for(python, home, interval, path, pin_home)`` builds the property list,
and ``plist_bytes`` writes it with ``plistlib``:

+--------------------------+-------------------------------------------------------------+------------------------------------+
| Key                      | Value                                                       | Why                                |
+==========================+=============================================================+====================================+
| ``Label``                | ``dev.invariant.oracle``                                    | One agent per user.                |
+--------------------------+-------------------------------------------------------------+------------------------------------+
| ``ProgramArguments``     | ``[<python>, -m, invariant, oracle, watch, --interval, N]`` | The absolute interpreter that ran  |
|                          |                                                             | ``install``, unresolved. A virtual |
|                          |                                                             | environment's ``python`` is a      |
|                          |                                                             | symlink and finds its environment  |
|                          |                                                             | from its own path, so resolving it |
|                          |                                                             | would lose the environment.        |
|                          |                                                             | ``-m invariant``, not the console  |
|                          |                                                             | script, so nothing depends on      |
|                          |                                                             | ``PATH``.                          |
+--------------------------+-------------------------------------------------------------+------------------------------------+
| ``RunAtLoad``,           | ``true``                                                    | Starts at login and is restarted   |
| ``KeepAlive``            |                                                             | if it exits.                       |
+--------------------------+-------------------------------------------------------------+------------------------------------+
| ``StandardOutPath``,     | ``<oracle home>/oracle/watcher.log``                        | Both streams. The watcher prints   |
| ``StandardErrorPath``    |                                                             | only ticks with news and failed    |
|                          |                                                             | ticks, so the log grows slowly.    |
|                          |                                                             | ``install`` creates the directory, |
|                          |                                                             | because launchd does not.          |
+--------------------------+-------------------------------------------------------------+------------------------------------+
| ``EnvironmentVariables`` | ``PATH``, and ``INVARIANT_HOME`` only if it was set         | launchd's ``PATH`` is minimal.     |
|                          |                                                             | This one is the directories        |
|                          |                                                             | ``git``, ``osascript`` and         |
|                          |                                                             | ``claude`` (the chain step opens   |
|                          |                                                             | it, ADR-027) are found in now,     |
|                          |                                                             | then                               |
|                          |                                                             | ``/usr/bin:/bin:/usr/sbin:/sbin``. |
|                          |                                                             | A program this ``PATH`` lacks is   |
|                          |                                                             | looked for in                      |
|                          |                                                             | ``/opt/homebrew/bin``,             |
|                          |                                                             | ``/usr/local/bin``,                |
|                          |                                                             | ``~/.local/bin`` and               |
|                          |                                                             | ``~/.claude/local``; one found     |
|                          |                                                             | nowhere is a warning naming it,    |
|                          |                                                             | never dropped in silence (BUG_155, |
|                          |                                                             | ADR-028). An unset                 |
|                          |                                                             | ``INVARIANT_HOME`` stays unset, so |
|                          |                                                             | it keeps meaning ``~/.invariant``. |
+--------------------------+-------------------------------------------------------------+------------------------------------+

``LaunchdInstaller(agents_dir, uid, run, sleep)`` owns the plist file and the
``launchctl`` calls. ``launchctl`` is reached only through ``run``, an injected
``(argv) -> (status, text)``; the CLI passes ``run_launchctl``, which runs
``/bin/launchctl``.

+-------------------------+--------------------------------------------+
| Operation               | Calls                                      |
+=========================+============================================+
| ``install(plist)``      | ``print gui/<uid>/dev.invariant.oracle``   |
|                         | to see whether it is loaded. If it is:     |
|                         | ``bootout`` that service, then ``print``   |
|                         | until it is gone (up to 5 s), because      |
|                         | ``bootout`` returns before the process has |
|                         | left and launchd refuses to bootstrap a    |
|                         | label still loaded. Then the plist is      |
|                         | written atomically and                     |
|                         | ``bootstrap gui/<uid> <plist>`` loads it.  |
|                         | A refusal is a ``LaunchdError`` (exit 1)   |
|                         | that names the plist.                      |
+-------------------------+--------------------------------------------+
| ``uninstall()``         | ``print``; ``bootout`` and wait, if        |
|                         | loaded; remove the plist, if present.      |
|                         | Nothing installed is nothing to do. A      |
|                         | ``bootout`` that fails because the agent   |
|                         | already left is not an error.              |
+-------------------------+--------------------------------------------+
| ``--dry-run`` of either | Only the ``print``, so the steps reported  |
|                         | are the ones a real run would make. No     |
|                         | file is written, no directory created,     |
|                         | nothing loaded or unloaded.                |
+-------------------------+--------------------------------------------+
| ``status()``            | Whether the plist exists, whether          |
|                         | ``print`` finds the agent, the interpreter |
|                         | it names and whether that still exists,    |
|                         | its interval, and ``missing_programs``:    |
|                         | the programs its label needs               |
|                         | (``AGENT_PROGRAMS``) that the plist's own  |
|                         | ``PATH`` cannot find, asked of             |
|                         | ``shutil.which`` as the agent would        |
|                         | (BUG_155).                                 |
+-------------------------+--------------------------------------------+
| ``interpreter_check()`` | ``doctor``'s row. Reads the plist only,    |
|                         | asks launchd nothing. ``None`` with no     |
|                         | plist.                                     |
+-------------------------+--------------------------------------------+
| ``programs_check()``    | ``doctor``'s programs row: the same read   |
|                         | as ``missing_programs``. ``None`` with no  |
|                         | plist or an unreadable one, which the      |
|                         | interpreter row reports.                   |
+-------------------------+--------------------------------------------+

``RecordingLaunchctl`` is a fake launchd for tests: it records every call,
keeps a loaded set, can refuse a verb, and can keep an agent "exiting" for a
number of ``print`` calls after its ``bootout``. ``recording_installer(dir)`` pairs
it with a temporary directory and a sleep that does not sleep.

This project's weeknight sweep
==============================

..
   Where does each part run, and how does it get there?

.. node:: This project's weeknight sweep
   :id: NODE_THIS_PROJECT_S_WEEKNIGHT_SWEEP

   The user's own Mac, where a LaunchAgent the user looks after runs
   ``invariant sweep run`` on this project's main checkout, Monday to Friday at
   two in the morning, local time.

What runs here
--------------

The agent belongs to this project, not to invariant: no command writes it, and
no other project gets one (:need:`DEC_ADR_010_D11`). What a sweep does is on
:doc:`its own page </architecture/domains/sweep>`.

.. mermaid::

   flowchart LR
       PLIST["The property list on this page"]:::external -- "installed by hand" --> AGENT
       MAIN["The main checkout, on main"]:::external -- "read, then one commit of its own" --> SWEEP
       subgraph MAC["The user's Mac, logged in"]
           AGENT["launchd: local.invariant.weeknight-sweep"]:::component
           GUARD{"Monday to Friday, between six in the evening and six in the morning?"}:::component
           SWEEP["invariant sweep run"]:::component
           LOG["~/Library/Logs/invariant-sweep.log"]:::component
           AGENT --> GUARD
           GUARD -- "yes" --> SWEEP
           GUARD -- "no: one line, no sweep" --> LOG
           SWEEP --> LOG
       end
       class MAC deployment

``~/Library/LaunchAgents/local.invariant.weeknight-sweep.plist``, with ``HOME``
for the user's home folder and ``REPO`` for the main checkout, both written out
as absolute paths because launchd expands neither ``~`` nor a variable:

.. code:: xml

   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0">
   <dict>
     <key>Label</key><string>local.invariant.weeknight-sweep</string>
     <key>WorkingDirectory</key><string>REPO</string>
     <key>ProgramArguments</key>
     <array>
       <string>/bin/sh</string>
       <string>-c</string>
       <string>date; case $(date +%u%H) in [1-5]0[0-5]|[1-5]1[89]|[1-5]2?) exec caffeinate -i HOME/.local/share/uv/tools/invariant/bin/python -m invariant sweep run;; *) echo "not a weeknight hour: no sweep";; esac</string>
     </array>
     <key>StartCalendarInterval</key>
     <array>
       <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>0</integer></dict>
       <dict><key>Weekday</key><integer>2</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>0</integer></dict>
       <dict><key>Weekday</key><integer>3</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>0</integer></dict>
       <dict><key>Weekday</key><integer>4</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>0</integer></dict>
       <dict><key>Weekday</key><integer>5</integer><key>Hour</key><integer>2</integer><key>Minute</key><integer>0</integer></dict>
     </array>
     <key>EnvironmentVariables</key>
     <dict>
       <key>PATH</key><string>HOME/bin:/usr/local/bin:/usr/bin:HOME/.local/bin:/bin:/usr/sbin:/sbin</string>
       <key>LC_CTYPE</key><string>UTF-8</string>
       <key>PYTEST_XDIST_AUTO_NUM_WORKERS</key><string>8</string>
     </dict>
     <key>StandardOutPath</key><string>HOME/Library/Logs/invariant-sweep.log</string>
     <key>StandardErrorPath</key><string>HOME/Library/Logs/invariant-sweep.log</string>
   </dict>
   </plist>

- **The hour is checked again when it starts.** launchd starts a job it missed
  while the Mac slept as soon as the Mac wakes, which can be the middle of a
  working day. The check lets such a start pass without a sweep.
- **The Mac stays awake for as long as the sweep runs** (``caffeinate -i``), and
  no longer.
- **launchd's own** ``PATH`` **finds neither** ``uv`` **nor** ``node``, which the
  sweep's commands start, so the list names their folders.
- **Eight test workers**, the user's number for this Mac.
- **No** ``RunAtLoad`` **and no** ``KeepAlive``: installing it starts nothing, and
  a refused or failed sweep is not tried again before the next weeknight.

A night can pass without a sweep: the main checkout has a tracked change, the
Mac sleeps or nobody is logged in. The log says why where the agent started.
After four days without one ``sweep.fresh`` warns (a cadence of one day and
three days of grace), and it only ever warns (ADR-010, ruling 10).

How it gets here
----------------

By hand, once. A change to it is made on this page first, then installed again
in the same way:

1. Write the property list to the path above and check it with ``plutil -lint``.
2. ``launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.invariant.weeknight-sweep.plist``.
   Where it is loaded already, step 4's ``bootout`` comes first.
3. To run it now, in an evening:
   ``launchctl kickstart gui/$(id -u)/local.invariant.weeknight-sweep``. Then
   ``invariant sweep status`` names the new sweep.
4. To take it back: ``launchctl bootout gui/$(id -u)/local.invariant.weeknight-sweep``,
   then delete the property list. ``invariant uninstall`` does not know it.

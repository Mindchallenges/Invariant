``oracle/watcher``
==================

.. comp:: ``oracle/watcher``
   :id: COMP_ORACLE_WATCHER
   :part_of: SUB_ORACLE

   **Owns:** The tick: scan, assess, the atomic ``oracle/snapshot.json``, and the
   rising-edge de-dup ledger ``oracle/alerts.json`` that decides what notifies;
   the loop that survives a failed tick; running the chain step it was given
   after the alerts (``TickResult.chain``, ADR-027 increment 2), and, since
   ADR-042 increment 6 (:need:`DEC_ADR_042_I6`), the reaper it was given
   after the chain step (``TickResult.reaped``)

   The questions' step (``oracle/questionstep``) runs after the reaper, with
   ``--no-chain`` too, since it has nothing to do with a chain
   (:need:`DEC_ADR_045_I8`)

   The space step (``oracle/spacestep``, :need:`DEC_ADR_051_D9`) reads the free space at the beginning of a step, and its two alerts are sent
   and noted in the same writing of the ledger as the others, in a block of their own

   Where an alert leads: to its task's screen in the app, to its project's where the project cannot be
   read, and to the conversation for what is answered in one, whether or not a task belongs to it. The address is
   ``oracle/appaddress``'s (:need:`DEC_ADR_045_I14B`, :need:`DEC_ADR_045_I15B`)

   **Never does:** Decide what a signal means (``signals`` does); know how a
   notification is delivered; write under a project's state root itself (the
   chain step's queue writes are the CLI's ``ChainHands``); decide which
   window ends (the reaper does)

``OWATCH`` is the oracle's only loop (increment 4). Its arrows are the tick in
order: ``OWATCH --> OSCAN`` and ``OWATCH --> OSIG`` scan and assess exactly as
``oracle list`` does, ``OWATCH --> OINDEX`` is the project list plus ``HomeStore``,
the home's store, through which the snapshot and the de-dup ledger are written
atomically and the ledger is locked, and ``OWATCH --> ONOTIFY`` is the seam an
alert leaves through. The watcher names a notifier protocol and never a
channel. The real channel, ``osascript``, needs AppleScript quoting, which
``claude_code_launch.applescript_string`` already owns for ``session handoff``.
So the CLI hands that function to ``OsascriptNotifier``
(``CLI -. injects applescript_string .-> CCLAUNCH``), the same dotted injection
as the probe, and still no ``oracle → hosts`` arrow exists (ADR-007 D13).

``oracle/watcher``
------------------

``Watcher(index, notifier, clock, interval, cache, thresholds)`` runs one tick
at a time. A tick does these things in order:

1. **Scan** every registered project with ``scan_all``, read-only as before.
2. **Assess** it with ``assess``, the same document ``oracle list --json`` prints.
3. **Write the snapshot**, ``<oracle home>/oracle/snapshot.json``. It is that
   document plus ``home``, ``version``, ``generated``, ``watcher_pid`` and
   ``interval``, written atomically, so a reader never sees half of one. The old page and the
   app's reads take it from there (:need:`DEC_ADR_050_D2`), so ``now`` is when the scan began.
4. **De-duplicate and notify** through the ledger,
   ``<oracle home>/oracle/alerts.json``, and in the same writing the two alerts
   on the free space ("oracle/spacestep").
5. **The chain step**, unless ``--no-chain``: follow, decide and start the
   next session in each project ("The chain step" below). The tick's result
   carries what it did as ``chain``.
6. **The reaper** (ADR-042 increment 6): end invariant's own launched Claude
   whose invariant session has ended and that nothing keeps ("The reaper"
   below). The tick's result carries what it did as ``reaped``.

``run(once, max_ticks, on_tick)`` repeats the tick and sleeps so that ticks
start one ``interval`` apart. A tick that raises is logged to stderr, and the
loop goes on. ``watch --once`` calls one tick directly, so a failure there is the
command's error.

**It restarts itself when invariant changes under it** (BUG_089). Each tick's
scan compares the installed tree with the one the watcher started from ("An
older oracle" above). Once it has changed and then held still for 5 seconds
(``build.SETTLE_SECONDS``, so a checkout still writing files is not restarted
into), ``run`` returns between two ticks with ``restarting`` set, and ``oracle watch`` runs itself again through the ``_oracle_restart`` seam:
``build.reexec``, the same interpreter and arguments in the same process, so
launchd keeps the job and its pid. An exec that fails exits 75 instead, and
``KeepAlive`` starts the agent again. Nothing is lost: the snapshot and the
ledger are on disk and written whole inside a tick, and the gate cache is
evaluated again, as after any restart. A rule gap alone never restarts it:
the restarted process would carry the same registry, and an install that
disagrees with itself would restart for ever. ``--once`` never restarts. The
snapshot carries ``build``, the stamp the watcher started from.

**The ledger makes "once" true.** It maps each alert's signal key
(``project|subject|kind|discriminator``, see "oracle/signals") to ``{since, notified}``. Each tick applies these rules:

+----------------------------------+----------------------------------+
| Case                             | What happens                     |
+==================================+==================================+
| A key not in the ledger          | A rising edge. It is added,      |
|                                  | notified, and reported.          |
+----------------------------------+----------------------------------+
| A key already there,             | Not news. Nothing is sent.       |
| ``notified: true``               |                                  |
+----------------------------------+----------------------------------+
| A key already there,             | Owed. Either there was no        |
| ``notified: false``              | notifier (``--no-notify``) or    |
|                                  | delivery failed. The next tick   |
|                                  | that can deliver it does.        |
+----------------------------------+----------------------------------+
| A key the tick no longer sees    | Dropped, so the same condition   |
|                                  | coming back alerts again.        |
+----------------------------------+----------------------------------+
| A key of a project this tick     | Kept. "Cannot read" is not       |
| could not read                   | "cleared", and a broken manifest |
|                                  | must not re-alert everything in  |
|                                  | the project once it is fixed.    |
+----------------------------------+----------------------------------+
| The same condition, recurring as | Has a new discriminator, so it   |
| a new occurrence                 | is a new key and alerts again.   |
|                                  | Examples are a new prompt,       |
|                                  | another failed test run, or a    |
|                                  | different set of refusing rules. |
+----------------------------------+----------------------------------+

Only alerts notify. Markers never do. There is no repeat timer in v1. The
read-modify-write runs under the home's lock (``locks/alerts.lock``), so the
daemon and a ``watch --once`` cannot both announce one edge.

**Each alert is tried on its own.** One that cannot be sent stays owed and keeps no other back, the free space's included. ``_Sending`` sees to it: it is what one watcher
remembers of its tries, for as long as it runs. It follows no pattern of the catalogue: it has no second form and stands for nothing else, and a watcher without a notifier has one that sends nothing.

.. list-table:: What it costs while the notifier is down
   :header-rows: 1
   :widths: 40 60

   * - How a try fails
     - What a step does
   * - at once, as a refused banner does
     - tries all that are owed, until the failed tries took two seconds together (``FAILING_SECONDS``)
   * - after a wait: ten seconds for the banner, five for each device
     - one such try, as before, and no further one in that step

What was not tried comes first at the next step, then what failed longest ago, so each has its turn. Why one failed is logged when it begins to fail, and not at every step.

**Both files are derived and safe to delete.** Deleting the snapshot costs
nothing, because the next tick writes it again. Deleting the ledger costs at
most one repeat of each live alert. A ledger that is not a JSON object, or
that has another ``version`` or shape, is replaced, not refused, because it is
the watcher's own derived state and not a record anybody else writes. The
formats are in :doc:`state_model.md </architecture/state_model>`, "User-level state".

**The latency budget.** A permission prompt is written to the sidecar by the
``Notification`` hook at once. The next tick sees it, so the time from prompt
to ping is at most one ``interval`` (5 s) plus one tick. Measured on this
machine: the suite's three projects with five sessions each, all waiting, took
0.10 s for a cold tick and 0.04 s warm, and the suite asserts under 2 s. This
repository's real state root took 0.09 s for a cold ``watch --once``. That is
well inside IDEA_012's 30-second acceptance, and inside the plan's "under 10 s"
with room to spare.

``invariant oracle watch`` and ``notify-test``
----------------------------------------------

``watch`` runs the loop until it is interrupted. In text mode it prints only the
ticks that have news. With ``--json`` it prints one line per tick. ``--once`` runs
a single tick and prints its result. ``--no-notify`` sends nothing, and the edges
it sees stay owed to a watcher that does notify. ``notify-test`` posts one
notification through the same seam and prints each channel's outcome: the
Mac banner and each device with web push on, or why push is not available.
Any channel that failed exits 1, naming it, even when another delivered
(:need:`DEC_ADR_027_D43`). See :doc:`cli.md </architecture/cli>`, "Oracle".

The watcher's derived state
---------------------------

``oracle watch`` (IDEA_012 increment 4) keeps two files under ``oracle/``. Neither
is a record of anything: each is derived from the projects' own state on every
tick.

.. code:: json

   {"version": 1, "generated": "<iso>", "watcher_pid": 4242, "interval": 5.0,
    "home": "<oracle home>", "now": 1792640000.0,
    "build": {"version": "0.1.0", "digest": "<16 hex>", "files": 75},
    "oracle": {"skew": null, "unread": []},
    "projects": ["<each project entry of oracle list --json>"]}

``build`` and ``oracle`` were added by BUG_089, within version 1: ``build`` is the
stamp of the installed tree the watcher started from, and ``oracle`` the read's
own condition, a skew when the watcher is older than the install and the
projects it left unread for it. A snapshot without ``build`` was written by a
watcher older than stamps, which ``oracle status`` and ``doctor`` report as older.

.. code:: json

   {"version": 1,
    "alerts": {"<project>|<subject>|<kind>|<discriminator>":
                 {"since": "<iso>", "notified": true}},
    "space": {"warn": {"at": 1800000000.0, "clear": false}}}

``space`` is what was said of the free space (ADR-051 increment 1): when each of the two alerts, ``warn`` and ``starts``, was last sent, and whether the space was a
tenth over its limit since. One that was never sent has no entry, one that is owed anew keeps its last until it is sent. A ledger without the block has said nothing.

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Derived, safe to delete**      | The snapshot is rewritten every  |
|                                  | tick. Deleting the ledger costs  |
|                                  | at most one repeat of each live  |
|                                  | alert. A ledger that cannot be   |
|                                  | read, or has another version or  |
|                                  | shape, is replaced and not       |
|                                  | refused, because nothing but the |
|                                  | watcher writes it and nothing is |
|                                  | lost by starting it again. The   |
|                                  | index, which is a source of      |
|                                  | truth, refuses instead.          |
+----------------------------------+----------------------------------+
| **Atomic replace**               | A reader, such as the planned    |
|                                  | TUI, never sees half a snapshot. |
+----------------------------------+----------------------------------+
| **The ledger is locked**         | The daemon and a                 |
|                                  | ``watch --once`` run at the same |
|                                  | time must not both announce one  |
|                                  | edge, so the read-modify-write   |
|                                  | takes ``locks/alerts.lock``. The |
|                                  | snapshot is not locked: the last |
|                                  | writer wins, and either one is a |
|                                  | whole tick.                      |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``generated`` and ``since`` are  |
|                                  | UTC to the second, the attention |
|                                  | sidecar's spelling, and ``now``  |
|                                  | is the assessed epoch            |
|                                  | ``oracle list --json`` already   |
|                                  | prints. They are the second      |
|                                  | exception to "Storing what was   |
|                                  | measured, not when". They are    |
|                                  | scoped by where they live:       |
|                                  | outside every repository, never  |
|                                  | committed or rendered, and       |
|                                  | outside what ``privacy.clean``   |
|                                  | screens (ADR-007 D14).           |
+----------------------------------+----------------------------------+
| **The log is output, not state** | ``watcher.log`` is where launchd |
|                                  | sends the agent's two streams    |
|                                  | (``oracle install``, ADR-007     |
|                                  | D17). Nothing reads it back; it  |
|                                  | holds the ticks with news and    |
|                                  | the failed ticks the loop        |
|                                  | survived. It is appended to, not |
|                                  | rotated, and safe to delete. The |
|                                  | agent's plist lives outside the  |
|                                  | home, in                         |
|                                  | ``~/Library/LaunchAgents``,      |
|                                  | because launchd reads it there.  |
+----------------------------------+----------------------------------+
| **``notified: false`` is owed,   | An edge seen with no notifier,   |
| not spent**                      | or whose delivery failed, is     |
|                                  | delivered by the next tick that  |
|                                  | can deliver it. A key that is no |
|                                  | longer seen is dropped, so the   |
|                                  | condition returning is a new     |
|                                  | edge. A project that could not   |
|                                  | be read keeps its keys.          |
+----------------------------------+----------------------------------+

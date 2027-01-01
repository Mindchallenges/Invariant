The chain ledger
================

The watcher's chain step (ADR-027 increment 2, :need:`DEC_ADR_027_D14`) keeps
``<oracle home>/oracle/chain.json`` under ``locks/chain.lock``:

.. code:: json

   {"version": 2, "next": 13,
    "projects": {"<state root>": {
      "paused": {"reason": "<why>", "by": "user", "since": "<iso>"},
      "resumed": "<iso>", "resumed_epoch": 1800000000.0,
      "current": [{"id": "C12", "state": "launching|running", "source": "queue|backlog",
                  "ref": "IDEA_7", "entry": "Q3", "mode": "auto|accepted",
                  "name": "<window name>", "pid": 4242, "by_pid": 777,
                  "at": "<iso>", "at_epoch": 1800000000.0, "appeared_epoch": 1800000000.0,
                  "session": "<session id>", "gone_since_epoch": null,
                  "seen_alive_epoch": 1800000000.0,
                  "triage_of": null, "retry_of": null,
                  "reproduce": false, "residue": null, "by": "oracle|user|session",
                  "parts": ["core/rules.py"], "looks": true, "came_up": true,
                  "window": "open|beside|gone|unknown",
                  "open_since_epoch": 1800000000.0,
                  "reopens": [{"at_epoch": 1800000000.0, "host": "<host id>",
                               "opened": true}],
                  "resume": {"host": "<host id>", "state": "opening|opened|failed",
                             "at_epoch": 1800000000.0, "detail": null},
                  "lost": {"since_epoch": 1800000000.0, "next_epoch": null,
                           "said": ["again", "spent"], "project": "<name>",
                           "label": "<session name>",
                           "why": "again|paused|spent|no_conversation|no_hand|succeeded|beside|unknown|unstarted"}}],
      "idle": {"since_epoch": 1800000000.0, "due_epoch": 1800000600.0,
               "project": "<name>", "work": "Q7 IDEA_9",
               "window": {"name": "<window or session name>", "session": "<id>|null"},
               "withheld": null, "limit": "hours|daily_cap|machine_cap|weekly_usage|unallowed|space|null",
               "sole": false,
               "session": "<session name>", "failed": 0, "said": false},
      "tried": {"entries": {"Q7": 1}, "failed": 0},
      "batch": {"entries": ["Q3", "Q5"], "limit": 4, "since": "<iso>",
                "by": {"how": "mac|signed", "who": "<signer>|null", "record": "<signed record>|null"},
                "winding": "finished|off|null", "next": "Q5|null", "filled": ["Q9"],
                "landed": ["Q1"], "failed": [], "most": 3,
                "passed": {"Q5": {"ref": "IDEA_9", "kind": "taken", "why": "<words>"}},
                "waited": {"core/rules.py": ["Q5"]},
                "refused": {"Q6": "<what refused its start>"},
                "hold": {"kind": "room|scan|shared|failures|weekly_usage|unallowed|space|hours|daily_cap|machine_cap",
                         "why": "<words>"},
                "seen": "<what ran when refusals were last forgotten>", "read_epoch": 1800000000.0,
                "said": ["waiting", "unmeasured", "failures"]},
      "batches": [{"...": "a finished batch", "ended": "<iso>", "left": ["Q7"]}],
      "settled_epoch": 1800000000.0, "adrift": ["Q4"],
      "proposed": {"entry:Q5": {"since": "<iso>"}},
      "held": {"daily_cap|2026-11-18": {"since": "<iso>"}},
      "starts": [{"id": "C12", "ref": "IDEA_7", "entry": "Q3", "at": "<iso>",
                  "day": "2026-11-18", "mode": "auto|accepted|session", "session": null,
                  "by": "oracle|user|session", "reproduce": false, "residue": null,
                  "outcome": "done|failed|yielded|let_go|null",
                  "detail": "<the launcher's words>"}],
      "released": ["<session id>"],
      "mirrored_epoch": 1800000000.0,
      "landed": [{"id": "C12", "entry": "Q3", "ref": "IDEA_7", "session": "<session id>",
                 "name": "<window name>", "pid": 4242, "host": "<host id>", "tty": "ttys004",
                 "landed": "<iso>", "landed_epoch": 1800000000.0,
                 "state": "ending|ongoing",
                 "exit": {"exit": "scheduled|kept_open|no_closer|off|not_chained",
                          "wait": 600, "at": 1800000000.0, "prompts": 4,
                          "outcome": "ended|users|ongoing|unread|failed|withheld|unbound|asked|null",
                          "outcome_at": null},
                 "gone_since_epoch": null}],
      "landings": [{"...": "an ended landed record",
                    "outcome": "gone|ended_itself|users|ongoing|open|<a kept outcome>",
                    "ended": "<iso>"}],
      "kept": [{"session": "<session id>", "host": "<host id>", "name": "<window name>",
                "pid": 4242, "since": "<iso>",
                "why": "users|ongoing|open|withheld|unbound|asked",
                "tty": "ttys004", "gone_since_epoch": null,
                "told": [{"entry": "Q7", "at": "<iso>",
                          "code": "sending|typed|<the typer's code>"}]}],
      "health": {"<session id>": {"host": "<host id>", "since_epoch": 1800000000.0,
                                  "asked_epoch": null, "code": "sending|typed|<code>|null",
                                  "checks": [{"at": "<iso>", "answer": "working|stuck|blocked|needs-user|none|not_typed",
                                              "note": null}]}}}},
    "batch_start_epoch": 1800000000.0,
    "usage": {"held": {"kind": "over|unknown", "since": "<iso>"},
              "greenlight": {"at": "<iso>", "at_epoch": 1800000000.0}},
    "notices": [{"title", "subtitle", "message", "sound"}]}

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Never replaced**               | Unlike ``alerts.json``, a ledger |
|                                  | that cannot be read, or of a     |
|                                  | newer version, is left as it is  |
|                                  | and the chain does nothing until |
|                                  | it is mended: replacing it would |
|                                  | lift every pause and reset the   |
|                                  | caps. Deleting it by hand does   |
|                                  | exactly that.                    |
+----------------------------------+----------------------------------+
| **Every start on its own**       | ``current`` lists the starts the |
| (:need:`DEC_ADR_046_D8`)         | step follows, ``landed`` the     |
|                                  | windows of those that landed;    |
|                                  | each is followed to its end by   |
|                                  | itself. With no batch nothing    |
|                                  | starts while one is followed. A  |
|                                  | ``launching``                    |
|                                  | one is a reservation made under  |
|                                  | the lock before the launch, so   |
|                                  | two watchers never start one     |
|                                  | piece of work twice.             |
+----------------------------------+----------------------------------+
| **A batch**                      | ``batch`` is there while a       |
| (:need:`DEC_ADR_046_D4`)         | project's tasks run side by      |
|                                  | side: its own entries, the       |
|                                  | limit, how it was switched on,   |
|                                  | and why each entry passed over   |
|                                  | does not run. ``winding`` is set |
|                                  | once nothing new starts in it.   |
|                                  | ``batches`` keeps the last ten.  |
|                                  | ``batch_start_epoch``, one for   |
|                                  | the machine, is the last start   |
|                                  | the step made for a batch, or    |
|                                  | gave up.                         |
+----------------------------------+----------------------------------+
| **Version 1 is read as lists**   | Of one start and one landed      |
| (:need:`DEC_ADR_046_I4`)         | window, or none, and written as  |
|                                  | version 2 with the next write. A |
|                                  | ledger with no version is        |
|                                  | version 1. A build that knows    |
|                                  | only version 1 refuses version 2 |
|                                  | and starts nothing.              |
+----------------------------------+----------------------------------+
| **Days are local**               | ``day`` is the machine's local   |
|                                  | calendar day, what the daily cap |
|                                  | counts. ``starts`` keeps the     |
|                                  | last 100 per project.            |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | As in ``alerts.json``: outside   |
|                                  | every repository, never          |
|                                  | committed. The committed queue   |
|                                  | carries only a short reason; the |
|                                  | launcher's words stay here.      |
+----------------------------------+----------------------------------+
| **Owed notices**                 | A notice no notifier delivered   |
|                                  | stays in ``notices`` (at most    |
|                                  | 50) for the next tick.           |
+----------------------------------+----------------------------------+
| **One usage hold per machine**   | ``usage`` is not a project's:    |
| (increment 2b)                   | the plan's usage holds every     |
|                                  | project alike. ``held`` is the   |
|                                  | hold already said; a greenlight  |
|                                  | is spent once a newer reading    |
|                                  | arrives (ADR-027 D25).           |
+----------------------------------+----------------------------------+
| **An unbound window seen alive** | ``current.seen_alive_epoch`` is  |
| (BUG_163)                        | the first tick that saw a host   |
|                                  | of the start's window alive.     |
|                                  | Since ADR-038 increment 2 no     |
|                                  | timer fails a start: one whose   |
|                                  | launcher's process is gone, and  |
|                                  | whose window is gone or was      |
|                                  | never seen alive in 10 minutes,  |
|                                  | is let go (``let_go``), its      |
|                                  | entry queued again at its place. |
+----------------------------------+----------------------------------+
| **A job's window gone**          | ``current.window`` is the last   |
| (ADR-038 ruling 15, BUG_201)     | answer (``open``, ``beside``,    |
|                                  | ``gone``, ``unknown``) and       |
|                                  | ``gone_since_epoch`` when it     |
|                                  | became that. ``reopens`` are the |
|                                  | tries of the running series, at  |
|                                  | most three: when, on which       |
|                                  | conversation, and whether a      |
|                                  | window opened (D19).             |
|                                  | ``open_since_epoch`` is since    |
|                                  | when the window has been seen    |
|                                  | open without a break; half an    |
|                                  | hour of it empties the series.   |
|                                  | ``resume`` is the reservation.   |
|                                  | ``lost`` is there only while the |
|                                  | job has no window: since when,   |
|                                  | why, the next try, null when     |
|                                  | none comes on its own, and the   |
|                                  | reasons already ``said`` for     |
|                                  | this loss (D22). An older        |
|                                  | ledger's ``resumed_hosts``,      |
|                                  | ``crash_said``, ``stall`` and    |
|                                  | ``nudged_epoch`` are left as     |
|                                  | they are and read by nothing.    |
+----------------------------------+----------------------------------+
| **The idle chain**               | ``idle`` is there while an       |
| (ADR-038 ruling 16)              | unpaused chain follows nothing   |
|                                  | and an entry could start: which  |
|                                  | work, since when nothing holds   |
|                                  | it (null while something does),  |
|                                  | when it starts by itself, the    |
|                                  | open window or the limit that    |
|                                  | holds it, whether that limit is  |
|                                  | all that does (``sole``,         |
|                                  | ADR-051 I1), a session left with |
|                                  | no window, and, once its starts  |
|                                  | stopped, how many entries failed |
|                                  | and whether that was said (D21). |
|                                  | ``tried`` counts them: by entry  |
|                                  | the starts that did not come up, |
|                                  | and the entries failed in a row. |
|                                  | A bound start drops its entry's  |
|                                  | count and the row; the user's    |
|                                  | start and ``oracle chain         |
|                                  | resume`` drop all of it.         |
|                                  | It is judged at each step of the |
|                                  | watcher, beside an open window   |
|                                  | too.                             |
+----------------------------------+----------------------------------+
| **Entries nobody follows**       | ``settled_epoch`` is when the    |
| (ADR-038 ruling 15)              | queue's ``started`` entries were |
|                                  | last settled by their sessions'  |
|                                  | records; ``adrift`` names the    |
|                                  | ones with no session, said once  |
|                                  | each (D20).                      |
+----------------------------------+----------------------------------+
| **The health check**             | ``health`` is per live session:  |
| (ADR-038 increment 2)            | the window it checks, when the   |
|                                  | interval started, the ask made   |
|                                  | and the last 20 checks with      |
|                                  | their answers (D9). A session    |
|                                  | that is no longer live leaves.   |
+----------------------------------+----------------------------------+
| **The waiting window**           | A ``kept`` window whose ``why``  |
| (ADR-038 increment 2)            | is ``withheld``; ``told`` names  |
|                                  | each entry the oracle typed into |
|                                  | it, once each (D8).              |
+----------------------------------+----------------------------------+
| **Released sessions**            | The last 100 sessions per        |
| (increment 2b)                   | project the chain has finished   |
|                                  | with (failed, retried, closed):  |
|                                  | they no longer hold the project  |
|                                  | (ruling 13, D30). A landed       |
|                                  | session whose window the oracle  |
|                                  | closed joins them (ruling 21).   |
+----------------------------------+----------------------------------+
| **A landed window**              | ``landed`` follows the window of |
| (ruling 21)                      | a start that ended done until it |
|                                  | ends itself or is kept. Ruling   |
|                                  | 21's asks, answers and           |
|                                  | ``close_*`` limits were          |
|                                  | withdrawn by ADR-038 increment   |
|                                  | 2; an older ledger's are read by |
|                                  | nothing. An ended one moves to   |
|                                  | ``landings``, the last 20 per    |
|                                  | project (D53).                   |
+----------------------------------+----------------------------------+
| **The landing record on landed** | ``exit`` is the session's final  |
| (ADR-031 increment 2)            | landing as the tick that marked  |
|                                  | the start done read it (D6),     |
|                                  | ``null`` for a session with      |
|                                  | none. ``scheduled`` starts       |
|                                  | ``ending``: nothing is asked or  |
|                                  | typed, and the window gone after |
|                                  | ``ended`` ends ``ended_itself``  |
|                                  | at once. ``ongoing`` holds until |
|                                  | the window's turn is idle (D8).  |
|                                  | Anything else, and ``ending``    |
|                                  | past ``wait`` + 120 s, is kept   |
|                                  | (``open``, ADR-038 increment 2). |
+----------------------------------+----------------------------------+
| **Kept windows**                 | ``kept`` lists the landed        |
| (ADR-031 increment 2)            | chained windows the user keeps   |
|                                  | (``why``: ``users``, ``ongoing`` |
|                                  | once its work finished, or       |
|                                  | ``left_open``). One at a time    |
|                                  | passes over their hosts, in the  |
|                                  | step and in ``oracle next``; no  |
|                                  | cap counts them (D7). A record   |
|                                  | leaves once its window is seen   |
|                                  | gone for 60 s. A ledger written  |
|                                  | before ``kept`` reads it as      |
|                                  | empty and keeps every other key. |
+----------------------------------+----------------------------------+

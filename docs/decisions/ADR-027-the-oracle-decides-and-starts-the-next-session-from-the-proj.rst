.. _adr-027:

ADR-027 — The oracle decides and starts the next session from the project's queue
=================================================================================

.. dec:: The oracle decides and starts the next session from the project's queue
   :id: DEC_ADR_027
   :status: accepted
   :affects: COMP_CMD_ORACLE, COMP_ORACLE_WATCHER, COMP_ORACLE_STARTSESSION, COMP_CMD_SESSION, COMP_DOMAINS_SESSION, COMP_CORE_MANIFEST, COMP_ORACLE_USAGE, COMP_HOSTS_CLAUDE_CODE_USAGE, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_NOTIFY, COMP_ORACLE_PUSH, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_MACHINE_BUG, COMP_MACHINE_IDEA, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_CMD_QUEUE, COMP_DATA_AGENTS

   - **Status:** Accepted (2026-11-18). The rulings below are the user's,
     from a four-round interview on IDEA_057 the same day.
   - **Date:** 2026-11-18
   - **Supersedes:** nothing. Amends ADR-009 D1 and D16 (every oracle action
     is confirmed first) for one action, the chained start (D4), and narrows
     ADR-007's read-only stance as ADR-009 already did. Builds on ADR-005
     (handoff), ADR-009 D16 (``oracle start-session``) and ADR-014 D1 (each
     record type has a location).
   - **Amended 2026-12-11** for BUG_194 by :ref:`ruling 25
     <adr-027-ruling-25>` (a loop through a carried-by link is a cycle), and
     for BUG_195 by :ref:`ADR-038 ruling 14 <adr-038-ruling-14>` (a held head
     stops the chain).
   - **Amended 2026-12-23 for IDEA_098** by :need:`DEC_ADR_046` (accepted, not built):
     in a batch the user switches on, several entries of one project run side by
     side. With none on, one at a time stays.

Decisions recorded
------------------

- :need:`D1 <DEC_ADR_027_D1>`: A session ends as done by teardown with a complete plan, or by a report
- :need:`D2 <DEC_ADR_027_D2>`: The queue is a record type with a location, edited through invariant queue
- :need:`D3 <DEC_ADR_027_D3>`: What runs next is a pure decision over the queue, the backlog and the limits
- :need:`D4 <DEC_ADR_027_D4>`: A project's chain setting is the standing confirmation for a chained start
- :need:`D5 <DEC_ADR_027_D5>`: Limits hold auto-starts only; a manual start is never refused
- :need:`D6 <DEC_ADR_027_D6>`: A failure pauses the project's chain until the user resumes it
- :need:`D7 <DEC_ADR_027_D7>`: A stalled session is diagnosed, nudged once, then handed to the user
- :need:`D8 <DEC_ADR_027_D8>`: Sessions queue their successor; the oracle starts it
- :need:`D9 <DEC_ADR_027_D9>`: The engine owns the queue and the report; the oracle reads and decides; the CLI launches
- :need:`D10 <DEC_ADR_027_D10>`: The queue is one JSON file in the main checkout, its ids never reused
- :need:`D11 <DEC_ADR_027_D11>`: A report is a record entry the scan carries on the session's row
- :need:`D12 <DEC_ADR_027_D12>`: What increment 1's decide judges, and how it ranks the backlog
- :need:`D13 <DEC_ADR_027_D13>`: The chain step runs in every oracle watch, after the alerts, through a reservation
- :need:`D14 <DEC_ADR_027_D14>`: The chain ledger halts the chain when it cannot be read; it is never replaced
- :need:`D15 <DEC_ADR_027_D15>`: A chained start is followed by its window's name or pid to its session's end
- :need:`D16 <DEC_ADR_027_D16>`: A user's start accepts a proposal; the caps hold auto-starts only
- :need:`D17 <DEC_ADR_027_D17>`: A report pause outlives its session until resume, and resume retries nothing
- :need:`D18 <DEC_ADR_027_D18>`: The oracle writes no record: the CLI's hands mark, triage and retry
- :need:`D19 <DEC_ADR_027_D19>`: A chained window is named by its ref; its prompt and the triage brief are templates
- :need:`D20 <DEC_ADR_027_D20>`: A queue entry has its own propose mode
- :need:`D21 <DEC_ADR_027_D21>`: Chain notices are owed until delivered
- :need:`D22 <DEC_ADR_027_D22>`: Sessions queue their successor through the reviewer; the parent reports a stop
- :need:`D23 <DEC_ADR_027_D23>`: A triage that fails pauses the chain
- :need:`D24 <DEC_ADR_027_D24>`: The plan's usage is a host-neutral fact the status line records in the oracle home
- :need:`D25 <DEC_ADR_027_D25>`: The weekly hold is machine-wide, said once, and a greenlight is spent by a newer reading
- :need:`D26 <DEC_ADR_027_D26>`: Stalled is an alert on a live session whose host is known alive
- :need:`D27 <DEC_ADR_027_D27>`: A stall is diagnosed from the transcript's last turn, a limit by its quota window
- :need:`D28 <DEC_ADR_027_D28>`: One continue is typed into the chained session's tab; a stall soon after it is the same stall
- :need:`D29 <DEC_ADR_027_D29>`: Continue, Retry and Close need a recorded stall, and Retry puts the same entry back
- :need:`D30 <DEC_ADR_027_D30>`: The ledger keeps the sessions it released; they hold nothing
- :need:`D31 <DEC_ADR_027_D31>`: The phone reads the chain through one reader the CLI injects, which also says what is offered
- :need:`D32 <DEC_ADR_027_D32>`: A chain action is a run step on the page's own confirm and act, named by its chain key
- :need:`D33 <DEC_ADR_027_D33>`: A move or a remove carries the position the confirm saw, checked under the queue's lock
- :need:`D34 <DEC_ADR_027_D34>`: A proposal's Start is the user's start of that entry, or of that backlog item
- :need:`D35 <DEC_ADR_027_D35>`: The chain's Needs-you cards are what the step said and what the user must answer
- :need:`D36 <DEC_ADR_027_D36>`: Each project's row carries a chain line and opens a Chain screen inside the page
- :need:`D37 <DEC_ADR_027_D37>`: Retry and Close are destructive sheets naming the stalled window; the rest are safe sheets
- :need:`D38 <DEC_ADR_027_D38>`: Push fans out beside the Mac banner; delivered once any channel delivered
- :need:`D39 <DEC_ADR_027_D39>`: The VAPID key and the subscriptions live in web/push.json, bound to a paired device
- :need:`D40 <DEC_ADR_027_D40>`: The payload is the banner's text, sealed per RFC 8291 and signed per RFC 8292
- :need:`D41 <DEC_ADR_027_D41>`: The page offers push over HTTPS only, through a service worker behind the token
- :need:`D42 <DEC_ADR_027_D42>`: The Notifications row: one list row and one pill, after Projects
- :need:`D43 <DEC_ADR_027_D43>`: notify-test reports each channel; the extra joins the dev group
- :need:`D44 <DEC_ADR_027_D44>`: The mirror is the engine's reconcile over the main checkout's backlog
- :need:`D45 <DEC_ADR_027_D45>`: What is mirrored is a state role, or the project's list
- :need:`D46 <DEC_ADR_027_D46>`: A mirrored entry is added once per open spell and leaves when its item does
- :need:`D47 <DEC_ADR_027_D47>`: A mirrored entry goes in by backlog rank; hand-queued entries keep their places
- :need:`D48 <DEC_ADR_027_D48>`: An entry may name the item it serves
- :need:`D49 <DEC_ADR_027_D49>`: Mirrored entries are backlog work; the shipped defaults are on
- :need:`D50 <DEC_ADR_027_D50>`: A filed bug's entry starts reproduce-first, from a template
- :need:`D51 <DEC_ADR_027_D51>`: The verdict is read from the item when the session lands, and the same entry carries on
- :need:`D52 <DEC_ADR_027_D52>`: The phone says where an entry came from, what it serves and that a start reproduces
- :need:`D53 <DEC_ADR_027_D53>`: A landed chained window is followed in the ledger's landed until it closes
- :need:`D54 <DEC_ADR_027_D54>`: The user's window is told from the person's prompts the attention record counts
- :need:`D55 <DEC_ADR_027_D55>`: Quiet is an idle turn and no activity for close_ask_after minutes
- :need:`D56 <DEC_ADR_027_D56>`: The ask is ruling 21's line, reserved under the lock and typed by the nudge's typer
- :need:`D57 <DEC_ADR_027_D57>`: Consent is an engine record the CLI writes, answered from the window asked
- :need:`D58 <DEC_ADR_027_D58>`: The watcher closes a consenting window through close-host's path, then releases it
- :need:`D59 <DEC_ADR_027_D59>`: Close and Leave open are the user's verbs on a window whose notice was sent
- :need:`D60 <DEC_ADR_027_D60>`: The four numbers are oracle.chain.close\_\*, read when the window lands
- :need:`D61 <DEC_ADR_027_D61>`: The phone shows a landed window on the Chain screen and, once noticed, as a card
- :need:`D62 <DEC_ADR_027_D62>`: The shipped first prompts open with the session start
- :need:`D63 <DEC_ADR_027_D63>`: A queue entry names what it waits on, and the chain passes a waiting entry over
- :need:`D64 <DEC_ADR_027_D64>`: A wait follows a failed entry to its retry and a partial landing to its carriers
- :need:`D65 <DEC_ADR_027_D65>`: A wait that can never finish makes its entry a proposal where it stands
- :need:`D66 <DEC_ADR_027_D66>`: A work item is waited on by its status, through the delivered role
- :need:`D67 <DEC_ADR_027_D67>`: A wait is checked when it is written; an entry waited on is not removed
- :need:`D68 <DEC_ADR_027_D68>`: A retry carries the waits of the work it retries; a triage waits on nothing
- :need:`D69 <DEC_ADR_027_D69>`: A start by hand is never refused; status, next and list say what waits
- :need:`D70 <DEC_ADR_027_D70>`: The phone and the plan page say what an entry waits on
- :need:`D71 <DEC_ADR_027_D71>`: The reviewer queues a successor with the waits its brief names
- :need:`D72 <DEC_ADR_027_D72>`: The bind timeout fails only a window never seen alive; a live unbound window is followed until it closes
- :need:`D73 <DEC_ADR_027_D73>`: A work-free abandon yields its entry back to its place; it is not a failure
- :need:`D74 <DEC_ADR_027_D74>`: oracle chain yield puts a work-free chained start back on the queue
- :need:`D75 <DEC_ADR_027_D75>`: requeue takes a position; Retry names the head
- :need:`D76 <DEC_ADR_027_D76>`: queue done closes a queued or started entry by the user's ruling
- :need:`D77 <DEC_ADR_027_D77>`: The triage brief names only the failed entry; a retry is found from it
- :need:`D78 <DEC_ADR_027_D78>`: invariant writes no proposal: a never-finishing wait fails, an owed reproduction leaves the queue, closed hours withhold
- :need:`D79 <DEC_ADR_027_D79>`: A loop counts carried-by links and retries, and holds only with two waits in it
- :need:`D80 <DEC_ADR_027_D80>`: Every write that would close a loop is refused, naming it and the edge to drop
- :need:`D81 <DEC_ADR_027_D81>`: A loop already on a queue is flagged on each entry, said once and carded
- :need:`B237 <DEC_ADR_027_B237>`: BUG_237: why a device's alerts ended is kept and audited, and the page and doctor say when no paired device has them

.. toctree::
   :maxdepth: 1

   ADR-027/context
   ADR-027/rulings
   ADR-027/ruling-25
   ADR-027/D1
   ADR-027/D19
   ADR-027/D39
   ADR-027/D62
   ADR-027/D81
   ADR-027/B237

Increments
----------

+-----+------------------------------------------------------------------+
| Inc | Builds                                                           |
+=====+==================================================================+
| 1   | The queue record and ``invariant queue``; ``session report``;    |
|     | the pure ``decide`` and ``invariant oracle next`` (D1–D3, the    |
|     | limits it can judge without a ledger). Nothing starts on its     |
|     | own.                                                             |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 2   | The watcher's chain step: auto and propose, the ledger, daily    |
|     | and machine caps, hours, pause/resume, failure pauses (D4–D6);   |
|     | the agents' landing step queues instead of launching (D8).       |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 2b  | The ``plan_usage`` probe and the weekly-usage hold and           |
|     | greenlight (D5); stall detection and the nudge (D7); Continue,   |
|     | Retry and Close; released sessions (rulings 10 to 13, D24 to     |
|     | D30).                                                            |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+
| 3   | The phone panel: the queue (reorder, remove), proposals,         |
|     | pause/resume, greenlight, the stall actions (rulings 14 to 16,   |
|     | D31 to D37). **Built.**                                          |
+-----+------------------------------------------------------------------+
| 4   | Web push from the oracle's page (IDEA_013) as a notifier, fanned |
|     | out beside the Mac banner; the panel's opt-in per paired device  |
|     | (ruling 17, D38 to D43). **Built.**                              |
+-----+------------------------------------------------------------------+
| 5   | The whole backlog reaches the chain: the mirror, ``serves``,     |
|     | backlog work auto by default, a filed bug reproduced first and   |
|     | its verdict routed (rulings 18 to 20, D44 to D52). **Built.**    |
+-----+------------------------------------------------------------------+
| 6   | A landed chained window is asked whether it may close, closed on |
|     | its consent, and handed to the user with Close and Leave open    |
|     | otherwise (ruling 21, IDEA_062, D53 to D61). **Built.**          |
+-----+------------------------------------------------------------------+
| 7   | A queue entry waits on the entries and work items it names, and  |
|     | the chain passes it over until they are finished; one that can   |
|     | never finish becomes a proposal (ruling 22, IDEA_082, D63 to     |
|     | D71). **Built.**                                                 |
+-----+------------------------------------------------------------------+
| 8   | A work-free chained session yields its entry back to the queue,  |
|     | ``oracle chain yield`` does it on purpose, ``queue done`` closes |
|     | an entry by the user's ruling, and the triage brief finds its    |
|     | retry from the failed entry (ruling 23, BUG_162, D73 to D77).    |
|     | **Built.**                                                       |
+-----+------------------------------------------------------------------+

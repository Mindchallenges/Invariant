The backlog on the queue
========================

Every open backlog item is on its project's queue, the chain works through it
on its own, and a filed bug is reproduced before anyone fixes it
(:ref:`rulings 18 to 20 <adr-027-ruling-18>`, :need:`DEC_ADR_027_D44` to
:need:`DEC_ADR_027_D52`). The shipped defaults are on for every project; a
project opts out in its manifest (``oracle.chain.mirror``,
``oracle.chain.backlog``, ``oracle.chain.reproduce_first``,
:doc:`manifest.md </architecture/manifest>`).

+------------------+---------------------------------------+---------------------------+
| Module           | Owns                                  | Never does                |
+==================+=======================================+===========================+
| ``domains/queue``| ``mirror`` (the reconcile), ``link``, | Read the oracle's ledger; |
|                  | ``add --serves``, ``after_reproduce`` | start anything            |
+------------------+---------------------------------------+---------------------------+
| ``core/queue``   | ``serves``, ``blind``, ``mirrored``,  | Know what is mirrored     |
|                  | ``BACKLOG``, ``rank_key``, the        |                           |
|                  | reproduction's outcome words          |                           |
+------------------+---------------------------------------+---------------------------+
| ``chain``        | mirrored entries under                | Write anything; parse an  |
|                  | ``oracle.chain.backlog``;             | agent's verdict words     |
|                  | ``reproducing``,                      |                           |
|                  | ``reproduce_outcome``, the reproduce  |                           |
|                  | prompt                                |                           |
+------------------+---------------------------------------+---------------------------+
| ``chainstep``    | the mirror once a minute on an idle   | Write the queue itself    |
|                  | tick; a reproduce start in the        |                           |
|                  | ledger; the verdict routed when its   |                           |
|                  | session lands                         |                           |
+------------------+---------------------------------------+---------------------------+
| CLI              | ``ChainHands.mirror`` and             | Decide what is mirrored   |
|                  | ``.reproduced`` over                  |                           |
|                  | ``domains/queue``; ``queue mirror``,  |                           |
|                  | ``queue link``, ``queue add           |                           |
|                  | --serves``                            |                           |
+------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant W as watcher tick (chainstep)
       participant H as ChainHands (the CLI)
       participant Q as domains/queue
       participant B as main checkout's backlog (domains/workitem)
       participant C as oracle/chain
       W->>H: an idle project, once a minute: mirror(key)
       H->>Q: mirror()
       Q->>B: every item, its machine's mirror states, live sessions
       Note over Q: under the queue's lock: closed or served mirrored entries leave; new items go in by rank
       W->>C: read_inputs: queue, ready, unreproduced bugs; decide
       C-->>W: start Qn (auto; reproduce-first for a filed bug)
       W->>H: begin, start: the reproduce prompt
       Note over W: the session lands (torn down, plan complete)
       W->>C: reproduce_outcome(root, bug, residue at the start)
       W->>H: reproduced(key, Qn, red|closed|owed|blind)
       H->>Q: after_reproduce: red at the head, closed done, owed or a second blind off the queue, blind at the head

**The mirror** (:need:`DEC_ADR_027_D44` to :need:`DEC_ADR_027_D47`). One
idempotent reconcile over the backlog of the main checkout (or the store),
under the queue's lock, writing only when something changed. An item in a
state its machine marks ``mirror`` (the shipped bug machine ``filed`` and
``reproduced``; ideas ``proposed``, ``accepted`` and ``in_progress``), or one
``oracle.chain.mirror_states`` names, gets one entry ``added_by: backlog``,
before the first queued ranked entry (a mirrored one, or one a session placed
by rank, :need:`DEC_ADR_031_I3`) that ranks after it, else at the end, and always behind the last queued entry
the user moved up (``placed: hand``), which nothing new passes. It is skipped while any entry names it in any state, while a live entry
serves it, while a live session names it in its name or an open deliverable,
and once the mirror has added it in its current open spell (the queue's
``mirrored``), so an entry the user removed stays off. An item whose
suggestion was dismissed stays off too while it is open (``dismissed``,
:need:`DEC_ADR_045_B287`), and comes back when it is added by its name. A queued mirrored
entry leaves when its item leaves the mirrored states or another live entry
serves it. The chain step has the hands run it for an idle project at most
once a minute, and ``invariant oracle notes sorted`` when an item came of a note
(:doc:`/architecture/functions/oracle-app/a-note-finds-its-way`); ``invariant queue
mirror`` runs it by hand.

.. _queue-rank:

**The rank** (:ref:`ADR-045 ruling 46 <adr-045-ruling-46>`, :need:`DEC_ADR_045_I24B`) is one function,
``core/queue.rank_key``: the priority first, ``high`` before ``medium`` before ``low``, then none;
of equals the lower tier, then one without; a bug after every idea of its priority, whatever tier it may be given; then
the number. ``critical`` counts as ``high``, a tier written "T2" as 2. It places what is
new: an entry on the queue keeps its place.

**Serves** (:need:`DEC_ADR_027_D48`). ``invariant queue add REF --serves
ITEM`` and ``invariant queue link ID ITEM`` (``--clear``) say which open item
an entry serves; the mirror, the fallback and ``oracle chain start --item``
pass over that item while the entry is queued or started.

**Backlog work starts on its own** (:need:`DEC_ADR_027_D49`). A mirrored entry
starts under ``oracle.chain.backlog``, ``auto`` by default, with every limit of
increment 2 and 2b: one at a time, the caps, the hours, the weekly hold.

**Reproduced first** (:need:`DEC_ADR_027_D50`, :need:`DEC_ADR_027_D51`). A
queued entry naming an item in a ``reproduce`` state (a filed bug) starts with
``oracle.chain.reproduce_prompt``, which names the bug-reproducer agent and
says to land the verdict on the item and fix nothing; the ledger's ``current``
records ``reproduce`` and the residue the bug owed. When the session lands,
the item says the verdict:

+--------------------------------------+------------+--------------------------------------+
| The bug, once the session landed     | Outcome    | The same entry                       |
+======================================+============+======================================+
| in a ``ready`` state (reproduced)    | ``red``    | back at the head, queued: the fix    |
|                                      |            | starts on this or the next tick      |
+--------------------------------------+------------+--------------------------------------+
| in no ``reproduce`` state, or gone   | ``closed`` | done                                 |
+--------------------------------------+------------+--------------------------------------+
| unreproduced, owing more residue     | ``owed``   | off the queue; the bug stays on the  |
| than at the start                    |            | backlog for the user's live repro    |
+--------------------------------------+------------+--------------------------------------+
| unreproduced, nothing more owed      | ``blind``  | at the head for one more run; after  |
|                                      |            | a second, off the queue              |
+--------------------------------------+------------+--------------------------------------+

A verdict that cannot be read marks the entry done. A reproduce session that
fails is ruling 9's, and nothing here pauses the chain.

**The seams** are the step's ``outcome`` (``chain.reproduce_outcome``, which
the suite replaces) and the hands' ``mirror`` and ``reproduced``, which
``_chain_hands`` builds over ``domains/queue``; no test writes the main
checkout's queue.

As built for ADR-027 increment 5: the backlog on the queue
----------------------------------------------------------

The queue now holds the backlog (rulings 18 to 20, :need:`DEC_ADR_027_D52`).
Nothing new is drawn: a mirrored entry is a queue row like any other, with
move up, move down and Remove…, and the words below join ``panel.WORDS``'s
chain set. Removing a mirrored entry keeps it off the queue until its item
closes and opens again (:need:`DEC_ADR_027_D46`).

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Queue row, secondary line        | "Added from the backlog" for an entry the    |
|                                  | mirror wrote (in place of "Added by …");     |
|                                  | "Serves <item>" when the entry serves one;   |
|                                  | "Reproduction saw nothing (N of 2 runs)"     |
|                                  | after a reproduce-first run that recorded    |
|                                  | nothing. In that order, after "Offered,      |
|                                  | never started on its own" and the triage and |
|                                  | retry words, joined by " · "                 |
+----------------------------------+----------------------------------------------+
| Queue row, secondary line (ruling| "Waits on <ids>": the entry's dependencies   |
| 22, DEC_ADR_027_D70)             | not yet finished, in the order declared,     |
|                                  | joined by ", "; after the triage and retry   |
|                                  | words and before "Serves <item>". Absent     |
|                                  | once every one is finished                   |
+----------------------------------+----------------------------------------------+
| Queue row, Remove… (ruling 22)   | Not drawn on an entry a queued entry waits   |
|                                  | on: ``queue remove`` would refuse it         |
+----------------------------------+----------------------------------------------+
| Now card, the step's line        | "Reproducing in a window on the Mac" while a |
|                                  | reproduce-first start runs unstalled; a      |
|                                  | stall reads as before                        |
+----------------------------------+----------------------------------------------+
| Proposed, cards                  | A bug owing a live repro, or unseen twice,   |
|                                  | is a propose entry: its card and Start… are  |
|                                  | increment 3's                                |
+----------------------------------+----------------------------------------------+

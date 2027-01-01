``oracle/chainstep``
====================

.. comp:: ``oracle/chainstep``
   :id: COMP_ORACLE_CHAINSTEP
   :part_of: SUB_ORACLE

   **Owns:** the watcher's chain step (:need:`ADR-027 <DEC_ADR_027>`
   increment 2, ruling 9, :need:`DEC_ADR_027_D13` to :need:`DEC_ADR_027_D23`):
   following each project's chained start to its end, the report pause,
   deciding and reserving under ``locks/chain.lock``, the launch outside the
   lock, a failure's triage and its one retry, the proposal, cap and pause
   notices and their delivery; the chain ledger ``oracle/chain.json``
   (``pause``, ``resume``, ``status``, ``limits``); ``ChainHands``, the shape
   of what the CLI injects; ``start_now``, a user's start.

   Increment 2b (rulings 10 to 13, :need:`DEC_ADR_027_D24` to
   :need:`DEC_ADR_027_D30`): the weekly-usage hold judged once a tick through
   the injected ``usage`` reader, said once per hold, and ``greenlight``; a
   chained session's stall on ``current.stall``, its one nudge typed outside
   the lock through ``ChainHands.nudge``, the "still stalled" notice, and
   ``stall_action`` (Continue, Retry, Close); the ledger's ``released``
   sessions, which no longer hold their project.

   Ruling 21 (IDEA_062, :need:`DEC_ADR_027_D53` to :need:`DEC_ADR_027_D61`):
   the landed window of a start that ended done, on ``landed``: asked through
   ``ChainHands.nudge`` once quiet (``chain.ask_line``), its answer recorded
   by ``consent``, closed through ``ChainHands.close`` on consent and
   released, else one notice; ``landed_action`` (Close, Leave open); a window
   the user typed in since the teardown, told from the attention record's
   ``prompts``, is never asked or closed; ended ones in ``landings``.

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D18`): a ``partial`` end
   fails the entry through ``ChainHands.fail`` with a triage and no retry, and
   the landed window is still followed; a ``left`` account marks the entry
   done with a reason naming its carriers, read through the ``brief`` seam.

   Since ADR-027 increment 7, amended by ruling 24 (:need:`DEC_ADR_027_D78`):
   each ``stranded`` entry of a verdict is marked failed through
   ``ChainHands.strand``, with one notice; the done reason naming carriers is ``core/queue``'s
   ``carried_reason``.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73` to
   :need:`DEC_ADR_027_D76`): an ``abandoned`` end whose session was
   work-free (its ``work_free`` seam) is a yield: it puts the entry back at its
   place through ``ChainHands.requeue``, which takes a position, records the
   start ``yielded``, releases the session and says so quietly, with no
   triage; ``yield_start``, the user's yield of a work-free chained start
   (its ``work_free`` seam, the window closed through the hands, the entry
   requeued at a position); ``drop_done``, the ledger's side of a started
   entry the user closed done; Retry requeues at 1.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D1`,
   :need:`DEC_ADR_038_I1`): a failure marks its entry failed through
   ``ChainHands.fail`` and notifies, queuing no triage or retry and pausing
   nothing (ruling 5); the ledger's side of a finished session's hand-over,
   under the same lock: ``session_start`` (the finished session's own start
   followed to its end, then the successor reserved with ``by: session``, or
   a continuation's window renewed on the start it continues),
   ``session_launched``, ``session_bound`` and ``session_failed``; each
   start's ``by``; the landing outcomes ``withheld``, ``unbound`` and
   ``asked`` keep a landed window, holding nothing.

   Since ADR-038 increment 2 (:need:`DEC_ADR_038_D7` to
   :need:`DEC_ADR_038_D10`, :need:`DEC_ADR_038_I2`): the step starts nothing,
   pauses nothing and nudges nothing. The auto start, the report pause, the
   stall's nudge and ``stall_action``, ruling 21's ask with ``consent`` and
   ``landed_action``, the timer failures and the step's caps are withdrawn. It
   lets go a start no launcher owns (its entry requeued), keeps a landed
   window that did not end itself, types the waiting window's line once per
   runnable entry and the health check into a long-running session through
   ``ChainHands.nudge`` under the tab's typist lock, notifies the user on a
   stuck or missing answer, and reopens a crashed chained window once per
   host session through ``ChainHands.resume``. ``start_now`` is refused
   while the project has a live chained window.

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D26`): ``ChainHands.start``
   and ``ChainHands.resume`` carry the entry's id (the reserved start's,
   kept on ``_Reopen`` for a crash), so the CLI launches the window on the
   entry's model; the step never reads or names a model.

   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D13`): a ``held``
   verdict on an idle project is said once per loop, one notice with a sound,
   remembered in the project's ``loop_said`` until no loop holds the chain;
   the done reason a carried landing writes is ``core/queue.carried_reason``'s
   (:need:`DEC_ADR_027_D80`).

   Since BUG_196 (:need:`DEC_ADR_038_D15`): ``settled_inputs``, what the
   hand-over chooses over: the project's inputs, its queue as it will be
   once the finished session's own start is followed to its end by the rules
   ``session_start`` applies in the claim, run over a copy of the ledger and
   a queue in memory. It writes nothing, takes no lock and owes no notice.

   Since ADR-038 ruling 15 (BUG_201, :need:`DEC_ADR_038_D17` to
   :need:`DEC_ADR_038_D22`): a followed job whose window is gone, however it
   ended, is retrieved: three tries further apart each time, renewed by a
   window that lasted half an hour or by ``oracle chain resume``, each after a
   second look through ``ChainHands.look``. What cannot be retrieved is kept
   as ``current.lost`` and said once; ``standing``, a project's chain in one
   word (the CLI adds the reason), and ``lost_jobs``, the lost jobs nothing will reopen,
   are read by the CLI, the watcher and the phone's chain read. A ``started``
   entry nobody follows is settled by its session's record. What differs by
   who made a start is read from ``oracle/startpolicy``. It ends no window,
   fails no entry for a lost window and pauses nothing. Since ADR-046
   increment 4 (:need:`DEC_ADR_046_D8`, :need:`DEC_ADR_046_I4`): the ledger is
   version 2, its ``current`` and ``landed`` lists, a version 1 ledger read as
   lists; every start is followed, bound, reopened, settled, let go, failed,
   yielded and landed on its own, the function told which one. ``standing`` is
   the project's word, ``start_standing`` a start's, ``tally`` both with a count;
   ``to_yield`` finds the start a yield is about. With no batch nothing starts while one is
   followed. Since increment 8 (:need:`DEC_ADR_046_I8`) a project with a batch on the ledger is handed to
   ``oracle/batchstep`` in four places: a tick, a finished session's choice and its claim, a start by hand, and
   the words of a start that did not come up. ``ChainHands`` has two more optional roles, ``room``, the reading of the
   machine, and ``share``, which begins the record of what a batch's tasks share. ``pause`` corrects what the ledger says of a window it
   would have reopened (:need:`BUG_209`). Since ADR-046 increment 7 (:need:`DEC_ADR_046_D13`, :need:`DEC_ADR_046_I7`): where the hand
   ``ChainHands.sharing`` answers for a project, which it does only while a batch is on, a start notes its
   entry's parts before the entry is marked and does not happen when one is taken; each tick says which
   starts are followed, by entry and session; and a session with something to answer whose window is
   quiet gets one line typed, as the health check does. Since
   ruling 16 (:need:`DEC_ADR_038_D21`) it starts the next work of a chain idle
   for ten minutes, chosen by ``chain.successor`` and reserved ``by: oracle``
   after a fresh look, tries a start that does not come up once more, then
   fails its entry and goes on, up to ``1 + oracle.chain.failover`` in a row.

   Before the weekly usage stands one more hold, ``unallowed``
   (``unallowed_hold``, :need:`DEC_ADR_045_I17`): a value in the user's own file
   that is looser than they allowed, asked of the injected ``unallowed`` at each
   tick. Nothing starts by itself and one notice says why, until it is put back
   or signed; no greenlight lifts it, and a hand-over's claim is refused. A start
   by the user is not held. A list that cannot be read holds too.

   Between the user's settings and the weekly usage stands the hold ``space`` (:need:`DEC_ADR_051_D8`): under ``storage.starts_from`` nothing
   starts by itself, by the reading the watcher took for this step. Outside a step, as in a hand-over's claim, the space is asked anew. It has no notice of its own, since
   the alert of ``oracle/spacestep`` says it. Which limit a hold names and whether it has a notice is said by the ``Hold`` itself (:need:`COMP_ORACLE_USAGE`), which whoever makes it decides: ``limit_named`` and the notice know no kind, so a further
   hold is a function that makes one, asked in its place. Beside the limit an idle line keeps ``sole``: whether that is all that holds it, asked of the caps and the hours, which nobody asks while a hold stands before them. No greenlight lifts it. A session's own continuation, a window that is reopened and a start by the user are not held, and
   a space that cannot be read holds nothing.

   The two limits of the user's own file, the week's share and the most tasks at once, are ``UserLimits``, a value
   (``patterns.rst#domain.value-object``) the step asks for anew (``user_limits``): once in each step, before it asks what is loosened,
   so that every project of a step is judged by the same two and none by an earlier one (:need:`DEC_ADR_050_D3`). Outside a step, as in
   a hand-over, they are asked where they are needed. Where they cannot be read the hold is ``unallowed`` too, in the same words, and no
   shipped figure stands in. What the ledger says of why a line waits is judged at each step, also beside
   an open window, out of the queue, the project's settings and the windows as they are then (:need:`DEC_ADR_050_D3`).

   A suggestion that is put off is noted as said without a notice (:need:`DEC_ADR_045_B287`), so nothing alerts when its day comes.

   Every followed start's end passes one place, which tells whoever listens
   (``ended``, the CLI fills it with ``oracle/history``) before the ledger is
   written (:need:`DEC_ADR_045_I5`). ``type_line`` is the one way the watcher's
   steps type into a window; the hand it is given types only into an empty input
   line it has seen, and says why where it did not. Before a line of the chain's the
   project is looked at once more (``ChainHands.look``), and a window that waits on the
   user by then gets nothing. A session that waits on the
   user is passed over by the health check: a question it filed
   (:need:`DEC_ADR_045_I8`), an open dialog, or a latest report that says so
   (:need:`DEC_ADR_038_B198`).

   **Never does:** write a project's record (the CLI's ``ChainHands`` do,
   through ``domains/queue``); open a window itself; type into or close one
   itself (the hands do); import ``hosts/``; replace a ledger it cannot read.

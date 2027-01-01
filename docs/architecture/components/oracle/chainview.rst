``oracle/chainview``
====================

.. comp:: ``oracle/chainview``
   :id: COMP_ORACLE_CHAINVIEW
   :part_of: SUB_ORACLE

   **Owns:** the chain as the phone reads it (:need:`ADR-027 <DEC_ADR_027>`
   increment 3, rulings 14 to 16, :need:`DEC_ADR_027_D31` to
   :need:`DEC_ADR_027_D37`): ``ChainReader``, one read of the chain ledger
   (``chainstep.read_ledger``, without its lock), each registered project's
   queue (its path found with each read, :need:`COMP_ORACLE_PROJECTREADS`), the week's limit as the user's file has it (``cap``, asked with each read; where that cannot be read the hold is ``unchecked``, with no limit and nothing to go ahead with) and the weekly-usage hold
   through the injected ``usage`` reader; each project's status and the
   actions it offers now; the action keys
   (``<project>|chain:<action>[:<entry or item>]``) and ``derive``, the
   ``invariant`` argv, folder and facts an offered action runs with. Since
   ADR-031 increment 4 (:need:`DEC_ADR_031_I4`), each project's kept-window
   count, its chained starts today and its sessions started today, counted
   by the ``sessions`` reader the CLI injects (the count of
   ``oracle chain status``), and a landing's ``outcome``. Since ADR-027
   increment 7 (:need:`DEC_ADR_027_D70`), each entry's unmet ``waits_on``,
   judged by ``core/queue.waiting`` over the ``standings`` reader (read only
   when some entry waits), and no Remove offered on an entry another waits
   on. Since ADR-042 increment 3 (BUG_191, :need:`DEC_ADR_042_D11`), a
   chain that follows nothing and is not paused offers ``start`` on its first
   runnable queued entry (no proposal, waiting on nothing), the step
   ``oracle chain start <project> --entry``. Since ADR-027 ruling 25 and
   ADR-038 ruling 14 (:need:`DEC_ADR_027_D81`, :need:`DEC_ADR_038_D12`,
   :need:`DEC_ADR_038_D13`): each project's ``loops`` and whether one holds
   its chain (``hold``), each entry's ``loop``, ``held`` and ``needs`` (the
   dependency its wait would start), all judged under the project's own
   ``oracle.chain`` settings through the injected ``settings`` reader
   (read with each read while an entry
   waits); the status ``loop_held`` while a loop holds a chain that runs
   nothing; and ``first_runnable`` stopping at an entry held by a loop and
   offering a waiting entry's dependency. Since ADR-043 increment 5
   (:need:`DEC_ADR_043_D9`, :need:`DEC_ADR_043_I5`): a proposal's three
   actions whatever the chain does, ``accept`` on a queued entry of the
   ``propose`` mode (``queue accept --if-queued-at``), ``dismiss`` on a
   proposed entry no queued entry waits on (``queue remove --if-queued-at``)
   and ``add_item`` on a backlog proposal (``queue add``), each proposal
   carrying its entry's ``mode``; ``derive`` builds each action's argv from a
   table, one entry per action, and the facts its sheet shows from a second
   one. Since ADR-038 ruling 15
   (:need:`DEC_ADR_038_D21`, :need:`DEC_ADR_038_D22`): the statuses
   ``reopening`` and ``stuck`` for a followed job with no window, by whether
   a try is due, and, for an idle chain, ``starting_soon`` while its ten
   minutes run, ``window_held`` while an open window holds it,
   ``limit_held`` while hours or a cap the user set do, or too little free space (``LIMIT_SPACE``, :need:`DEC_ADR_051_D8`), and ``not_running``
   once its starts did not come up;
   ``current`` carries ``lost`` and its ``tries``; ``renew``, which runs
   ``oracle chain resume``, is offered in Pause's place once the job's three
   tries are spent, and for no other reason. Since ADR-046 increment 4
   (:need:`DEC_ADR_046_I4`): ``current`` and ``landed`` are lists, each start
   with its own ``standing`` and its session's ``row``, by which the panel files it.
   Since increment 8 (:need:`DEC_ADR_046_I8`): Pause stays offered beside ``renew`` while another task goes
   on (:need:`BUG_210`). In a batch no Start is offered, a loop holds only its own entries, and a
   chain that runs nothing just now is ``starting_next``; with no next entry it is ``hand_held``, since a session by hand
   has what is left, or ``not_yet``, and ``batch_ending`` while its end is tried again; one whose starts did not come up offers ``resume``, and one
   a loosened setting or too little free space holds is ``limit_held``, as one is that hours or a cap hold. ``beside`` says of a batch which entry is next, what holds it, how many did not
   start and whether it is ending.

   Since :need:`DEC_ADR_045_B287`: ``dismiss`` on every suggestion that has an entry, also where others wait for it, by ``queue dismiss`` with the queue's
   digest; of each suggestion until when it is put off, who waits for it (``awaited``) and which suggestions stand behind it (``behind``), as ``core/suggestions`` has them, and the Mac's day of the read (``today``). Where a suggestion serves an item, whether that is still open, and what the project does with work from its backlog (``backlog``), for what its dismissal lets go; and what was ``dismissed``.

   For the app's lines and sheets (:need:`DEC_ADR_045_I5`,
   :need:`DEC_ADR_045_I7`): each entry's unmet waits, whether only the user starts it (``by_hand``, by ``chain.starts_by_itself``), its route, its model, its effort and who signed them,
   each start's time and whether its session did no work yet, the queue's digest,
   and the open windows that hold the chain and which may be closed; and of the week's budget when both its
   shares start anew (:need:`DEC_ADR_045_I26B`). The actions
   of ``oracle/deeds`` are offered and derived beside its own, known by no name.

   **Never does:** write anything; run or launch anything; import ``hosts/``;
   offer an action D29's or D25's verbs would refuse.

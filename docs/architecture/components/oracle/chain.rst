``oracle/chain``
================

.. comp:: ``oracle/chain``
   :id: COMP_ORACLE_CHAIN
   :part_of: SUB_ORACLE

   **Owns:** what runs next in a project (:need:`ADR-027 <DEC_ADR_027>` D3,
   :need:`DEC_ADR_027_D12`): ``decide``, pure over the queue, the ready
   backlog items, ``oracle.chain``, the live sessions and windows, a pause and
   a clock, returning ``start`` (``auto`` or ``propose``), ``wait``,
   ``paused`` or ``idle`` with every reason; ``rank`` (``core/queue.rank_key``:
   priority, tier, bugs after ideas, natural id); ``in_hours``; and the read-only gatherers ``ready_items`` (the
   item machines' ``ready`` states) and ``live_sessions`` (the session rows
   of one project of the ``assess`` document).

   Increment 2 (:need:`DEC_ADR_027_D15` to :need:`DEC_ADR_027_D20`):
   ``decide`` also takes the resume time, the day's starts and the machine's
   live chains against the caps, and carries the queue's ``propose`` entries
   as ``proposals``; ``read_inputs`` reads one project's queue, ready items
   and settings for ``oracle next``, ``oracle chain start`` and the step
   alike; ``session_end`` reads an ended session's record through an inert
   store; ``render_prompt``, ``label_for``, ``by_hand`` and ``on_failure``
   (ruling 9: triage and one retry, a failed triage pauses; withdrawn by
   ADR-038 increment 1).

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D18`): ``session_end``
   reads the session's ``brief`` and answers ``partial`` for a teardown with
   no account or no carrier; ``session_brief`` reads the account itself.

   Since ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D63`,
   :need:`DEC_ADR_027_D65`, :need:`DEC_ADR_027_D69`): ``decide`` takes the
   work items' standing (``read_inputs`` reads it through
   ``core/queue.item_standings``), passes over a queued entry whose wait is
   unmet, and carries ``waiting`` and ``stranded`` (an entry whose wait can
   never finish) on the verdict; ``by_hand`` skips a waiting entry too.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73`):
   ``work_free``, whether a session was set aside before any work (abandoned,
   or still, in the machine's initial state, with no worktree, branch, plan
   or files), read from the record alone through an inert store, which the
   chain step asks of an ``abandoned`` end.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D4`,
   :need:`DEC_ADR_038_I1`): ``successor``, the pure choice of what a finished
   session hands over to: its continuation, else the first runnable entry
   ``_candidate`` names, withheld by the user's pause, the weekly-usage hold,
   a daily or machine cap that is set, or a set ``hours`` window that is
   closed; ``decide`` skips a cap that is null. ``on_failure`` and the
   triage prompt are gone (ruling 5).

   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`): ``ChainSettings``
   carries ``kill_after``, the seconds the hand-over's end waits after its
   SIGTERM before it forces the finished window's ``claude``, and
   ``failover``, the further entries a failed hand-over tries
   (:need:`DEC_ADR_042_D10`).

   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D11` to
   :need:`DEC_ADR_038_D14`): ``walk``, the one walk of the queued entries in
   rank that ``decide``, ``successor`` and ``by_hand`` share (a ``Walk``
   value: the entry chosen, the entries skipped above it and why, the hold,
   the entry a dependency is started for). An entry held by a loop
   (``core/queue.held_by``) ends it: the verdict ``held``, carrying ``hold``;
   a wait only lower entries can meet chooses its first runnable dependency
   out of rank (``core/queue.needs_of``), carried as ``out_of_rank``; each skip
   is a reason and, on the candidate, a ``note`` that ``render_prompt`` ends
   the first prompt with; ``out_of_rank_warning`` words ``session start``'s
   warning. Since BUG_196 (:need:`DEC_ADR_038_D15`) ``read_inputs`` reads
   the work items' standing when an open entry waits, a started one
   included: settled, it may be queued again with its waits.

   Since ADR-046 increment 8 (:need:`DEC_ADR_046_I8`): ``withheld``, what holds every start of the oracle and
   every hand-over but the user's pause (the week's usage, the caps, the hours), which ``successor`` and
   a batch ask alike; ``LOOK_PROMPT``, put before the ordinary first prompt of a candidate that ``looks``
   first; the entries ``joined`` into a candidate, named after its prompt; and the verdict ``leaves``, a
   finished session with nothing to start while others of a batch run. ``session_of_host``: the session a host's conversation had, live or over, read from the records.

   Since ADR-045 increment 26 (:need:`DEC_ADR_045_I26C`): a candidate whose brief is the user's own ``words`` begins with the project's ``oracle.chain.prompt``,
   then the ``note``, with what joined tasks or a look first add, then the words as they were typed. The route is not a candidate's: whether its yes
   holds is known at the launch alone, and ``routed`` puts its line in there, before the user's words, or at the end of a brief or a continuation's prompt.

   **Never does:** start anything, write the queue or the backlog, or import
   ``hosts/``; ``oracle/chainstep`` acts on its verdict.

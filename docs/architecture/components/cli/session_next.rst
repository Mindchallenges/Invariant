``cli/session_next``
====================

.. comp:: ``cli/session_next``
   :id: COMP_CLI_SESSION_NEXT
   :part_of: SUB_COMMAND_LINE

   **Owns:** a finished session's hand-over to its successor
   (:need:`ADR-038 <DEC_ADR_038>` increment 1, :need:`DEC_ADR_038_D1` to
   :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_038_I1`): ``HandOver``, the
   Command whose ``run`` takes its steps in order (choose, claim, launch,
   wait for the bind, close an unbound window and launch once more, mark a
   second failure, end the finished window or ask it); ``HandOverOrder``,
   the value the teardown and ``session next`` hand it, as argv for the
   detached run (``main``); ``HandOverHands``, the role it depends on; and
   ``CliHandOverHands``, the Adapter the composition root builds over
   ``domains/queue``, ``oracle/chain.successor``, the chain ledger
   (``ChainStep.session_start`` and its siblings), ``oracle start-session``'s
   launch, the host's per-process records, ``cli/host_close``'s end, the
   typer under ``oracle/talk.typist`` and the notifier.

   Since ADR-037 increment 7 (:need:`DEC_ADR_037_D25`,
   :need:`DEC_ADR_037_D26`): the launch passes its candidate's entry to the
   start, so the successor runs on the entry's model; a continuation's own
   signing request is asked through ``domains/queue.add_continuation`` in
   the claim, and a request not signed in the wait withholds the hand-over
   (a refusal at the claim), naming the request. Since increment 8
   (:need:`DEC_ADR_037_D32`): a continuation whose model was declined is
   queued on the default model, and the claim tells the domain's ``told``
   line through the notifier; the hand-over goes ahead.

   Since ADR-042 increment 2 (BUG_192, :need:`DEC_ADR_042_D9`,
   :need:`DEC_ADR_042_I2`): at the end of the bind wait, ``busy_window``
   judges the successor's attention record (``HandOverHands.busy``, through
   ``HandOverParts.activity`` and ``host_of``); a busy window is told to
   bind (``HandOverHands.nudge``, typed through the ``type`` hand; the notice says it
   was told only once it was, :need:`DEC_ADR_038_B198`), waited
   for once more, and, still unbound, left running with its entry failed
   ``ATTENTION_REASON``; only an idle window is closed and launched again.
   Since increment 3 (BUG_191, :need:`DEC_ADR_042_D10`,
   :need:`DEC_ADR_042_I3`): an entry that failed is followed by the next
   runnable one, chosen again, up to ``failover`` further entries
   (``oracle.chain.failover``); spent, or nothing runnable, the notice and
   the finished window's line say the chain is idle and how to start it.
   Since ADR-038 ruling 14 (BUG_195, :need:`DEC_ADR_038_D11` to
   :need:`DEC_ADR_038_D14`): a ``held`` verdict is withheld as any other,
   its notice and line naming the loop and the wait to drop; the successor's
   first prompt ends with the candidate's ``note`` when it was started out
   of rank.
   Since BUG_196 (:need:`DEC_ADR_038_D15`): ``choose`` reads its inputs
   through ``ChainStep.settled_inputs``, so the real run and ``--dry-run``
   both choose over the queue as this session's own entry, settled, leaves
   it.
   Since ADR-051 increment 1 (:need:`DEC_ADR_051_D8`): under ``storage.starts_from`` nothing is handed over to a further task, nor is one started in a batch: the
   free space stands where the week's budget does, after a loosened setting, and the finished window waits. A session's own continuation is no new task and passes it.
   ``limits`` brings the reason as ``space`` beside ``usage``.
   Since ADR-046 increment 8 (:need:`DEC_ADR_046_D7`, :need:`DEC_ADR_046_I8`): in a batch the choice is
   ``ChainStep.beside``'s. A verdict that says to leave is settled under the ledger's lock
   (``HandOverHands.leaves``): while others run the window ends with nothing started, under the same guard as ever; for the last
   one the batch is over, and the choice is made again as on any day. After a failure in a batch no
   further entry is tried.

   **Never does:** decide what runs next (``oracle/chain.successor`` does);
   write the queue but through ``domains/queue``; end a window before its
   successor is bound, or on a doubt; end a busy successor window that has
   not bound (ADR-042 ruling 5); queue a triage or a retry; pause the
   chain.

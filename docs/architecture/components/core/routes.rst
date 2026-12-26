``core/routes``
===============

.. comp:: ``core/routes``
   :id: COMP_CORE_ROUTES
   :part_of: SUB_ENGINE

   **Owns:** the ways past a block, each declared once (:need:`DEC_ADR_044_D1`).

   - ``ROUTES``, the twelve ways in the order they are shown, each a ``Route``: its words, how its
     command is typed, who may take it, and its ``offer``, the rule that says for one case whether
     it is open and, if not, why.
   - ``Returns``, the six answers to "does it come back", each with its sentence
     (:need:`DEC_ADR_044_D3`). A guideline's engine or kind declares one of them, and so does
     every gate.
   - ``Step``, what was refused: its name, the line that pushes it through or why there is none,
     where that is kept, and whether it was one action (``AN_ACTION``). One is made for a run's
     advance, a merge, a push, a task's and an item's move (:need:`DEC_ADR_044_I2`).
   - What a gate and the code behind a command hand over: ``Stopped`` (which rule, what stands
     against it as ``Against``, each ``Place``, the files, the note, the fix lines) and
     ``Refusal`` (a plain sentence for a person, the full text for the command, and the fix).
   - ``Case``, one thing that stopped the work, with every fact an ``offer`` asks for;
     ``choices(case)``, which answers ``Choices``: what follows, the open ways as ``Offer``, the
     others as ``Withheld``. ``Choices.to_dict`` is the plain data every surface draws.
   - ``lines(choices)``, the block a terminal prints. Rules whose ways read the same share one.
     ``drawn`` prints the same from the plain data, as a signing request keeps it. ``denied`` is
     the short form a hook answers with, two lines a way.
   - ``instead(choices, way, ...)``, the way a declined request is to be settled by instead, its line
     ready to run, or why it cannot be asked for; ``next_step``, the sentence that tells an agent
     (:need:`DEC_ADR_044_I4`).
   - ``route(id)``, a way by its id, and ``Deed``, what a ruling does in words, from its
     signed plan: a way's, or its own for a rule switched off, for what a path covers beside one
     file, the layer map (``taken_by``), a rule that holds again (:need:`DEC_ADR_045_I19B`), which is no way past a
     block and so none of ``ROUTES``; ``at_a_terminal``, the line that does the same there.
   - The spelling of each way's command, for a text elsewhere that has to name one, and
     ``for_task``, a line with the task it acts on. A path that begins with a stroke stands after
     ``--``, and every option before it.

   Its plain-word fields hold no command, option, id, path or markup, and nothing of the case but
   titles and counts (:need:`DEC_ADR_044_D1`); what is typed stands in ``command``,
   ``undo_command`` and ``how`` alone.

   **Never does:** read a file, a rule or a configuration; import another module of the engine;
   judge the finding, or recommend a way round a rule.

**Never narrower than it is.** A way that takes a pass for each of several files or lines has words of its own
(``of_several``); ``of_one`` gives those for one back, for a request that asks for one of them
(:need:`DEC_ADR_044_I5`).

A new way is one entry of ``ROUTES``. Which rules allow a way changes in the code that refuses its
command, never here: the ``offer`` reads that answer from the case.

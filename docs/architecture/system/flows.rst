The two flows that matter
=========================

Enforcing a transition
----------------------

.. mermaid::

   sequenceDiagram
       participant H as Claude Code
       participant S as shim (bash)
       participant C as CLI
       participant R as rules
       participant ST as store

       H->>S: PreToolUse (Edit) + payload on stdin
       S->>C: invariant hook pre-tool-use
       opt the call's path lies in another project's live session worktree
           C->>C: re-root manifest + store to that project (ADR-011)
       end
       C->>ST: read session + pipeline state
       C->>R: evaluate rules bound to this event
       R-->>C: verdicts, each with a level
       C-->>H: hook JSON — deny (block) / context (warn) / silent (off)

The re-root step is what lets a host rooted in one project govern and record
work done in another project's session (ADR-011). It happens in the CLI, as
``Context.for_payload``, and it changes no arrow. The project is found from the
path itself, through ``MANIFEST`` and ``SESSION``, which the CLI already reads. The
oracle's index is deliberately not consulted, so no
``CLI --> OINDEX`` read joins the hook's critical path.

A rule at ``block`` returns a denial the host enforces. The same rule at ``warn``
returns the same reasoning as injected context and lets the call through. This
is why D10 and D11 compose: level is a property of the verdict's *delivery*,
not of the rule's logic, so a project retunes policy without touching code.

Injecting state instead of rules
--------------------------------

.. mermaid::

   sequenceDiagram
       participant H as Claude Code
       participant C as CLI
       participant P as pipeline
       participant F as fsm
       participant R as rules
       participant G as guidelines

       H->>C: UserPromptSubmit
       C->>P: current pipeline state
       P->>F: legal transitions + pending gates from here
       F-->>C: {state, next[], blocked_by[]}
       opt guidelines.ruleset configured (ADR-012 D7, A5 increment 2)
           C->>R: turn_guidelines(manifest, context)
           R->>F: the state's roles, from the pinned machine
           R->>G: select(ruleset, roles, touched paths)
           R-->>C: TurnIndex (plain data)
           C->>G: render_turn_index(index, max_lines)
       end
       C-->>H: additionalContext — where you are, what is legal, what is owed, which guidelines apply

The injected text is a projection of state. It is short because it describes
one node of a graph rather than the whole rulebook, and it cannot go stale
relative to what actually happened, because it is read from the record of what
actually happened.

The guidelines turn index is the same kind of projection (ADR-012 ruling 8,
D7, A5 increment 2). ``build_context`` appends it, so ``UserPromptSubmit``, the
``SessionStart`` greeting and ``invariant context`` carry the same lines.
``core/rules.turn_guidelines`` decides it: with no ``guidelines.ruleset`` it asks
for nothing and reads nothing; otherwise it reads the state's roles from the
machine the pipeline was started under, the session's declared plus changed
files (``touched_paths``, the store's since the session started included in a
store project), the ruleset from the tree in hand and the pin, and
asks ``core/guidelines.select``. The pure renderer ``render_turn_index`` beside it
writes ids and titles under one header, always rules first and listed
whatever the phase and the files (the A5 ruling D12), capped at
``guidelines.injection.max_lines`` with one line naming the
``invariant guidelines show`` command that prints the rest. It carries no
statement and no verdict standing (D10). No pipeline lists the always rules
alone; a landing or abandon state lists nothing. A ruleset that does not load,
a tree digest that differs from the pin (DN-6), and an exception inside the
projection are one line each; an exception in the host's own step is silence.

With that, all three of ruling 8's layers are built (ADR-012 D7; A5 closed
with increment 4):

+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Layer | Carries      | Where                 | Decided by                     | Written by                             |
+=======+==============+=======================+================================+========================================+
| Block | the rule     | the                   | ``core/rules.plan_render``     | ``core/guidelines.render_index_block`` |
|       | index, the   | ``guidelines/index``  |                                |                                        |
|       | ``always``   | block in each         |                                |                                        |
|       | rules with   | instruction file,     |                                |                                        |
|       | their        | rendered by           |                                |                                        |
|       | statements   | ``guidelines render`` |                                |                                        |
|       |              | (A2 increment 4)      |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Turn  | the always   | ``UserPromptSubmit``, | ``core/rules.turn_guidelines`` | ``core/guidelines.render_turn_index``  |
|       | rules, then  | the ``SessionStart``  |                                |                                        |
|       | the current  | greeting and          |                                |                                        |
|       | state's      | ``invariant context`` |                                |                                        |
|       | rules over   | (A5 increment 2)      |                                |                                        |
|       | the          |                       |                                |                                        |
|       | session's    |                       |                                |                                        |
|       | files, ids   |                       |                                |                                        |
|       | and titles   |                       |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+
| Edit  | the edit's   | ``PostToolUse``,      | ``core/rules.edit_advisory``,  | ``core/guidelines.render_edit``        |
|       | new pattern  | after an edit lands   | ``edit_guidelines``            |                                        |
|       | and boundary | (A3 increment 8, A5   |                                |                                        |
|       | findings,    | increment 3)          |                                |                                        |
|       | then the     |                       |                                |                                        |
|       | statements   |                       |                                |                                        |
|       | of the       |                       |                                |                                        |
|       | judgement    |                       |                                |                                        |
|       | rules the    |                       |                                |                                        |
|       | edited file  |                       |                                |                                        |
|       | brings into  |                       |                                |                                        |
|       | play         |                       |                                |                                        |
+-------+--------------+-----------------------+--------------------------------+----------------------------------------+

All three share the one cap, ``guidelines.injection.max_lines``. When the
ruleset has always rules and no instruction file carries the block, ``doctor``
and ``guidelines.generated_current`` say so (A5 increment 4), since only the
turn layer then carries them.

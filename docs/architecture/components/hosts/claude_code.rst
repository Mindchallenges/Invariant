``hosts/claude_code``
=====================

.. comp:: ``hosts/claude_code``
   :id: COMP_HOSTS_CLAUDE_CODE
   :part_of: SUB_HOSTS

   **Owns:** the hook protocol of Claude Code: payload parsing into
   ``core.rules.NORMALISED_PAYLOAD_KEYS``, the response shape, the settings
   wiring where ``records.hooks`` says, installing the agents, commands and
   skills with their overlays where ``records.agents`` says, and rendering a
   ``local`` install into a session worktree (``render_into``). In a store
   project (ADR-014 D5, increment 4b): asking the session domain for the
   on-access grant before the pre-tool-use rules run, recording a store doc
   read with its lease and unit, saying a read of another project's store
   was recorded nowhere, and the turn context's docs-lock lines. For a move
   between homes (ADR-014 D12, increment 7a): the committed wiring a project
   carries (``committed_wiring``), and taking it out of a tree for a commit,
   an agent edited since kept and named (``remove_committed``); and back
   (increment 7b): the local wiring's paths in their committed form
   (``local_wiring``), that form written in a session worktree with each
   file edited since the local install carried as edited
   (``commit_local``), and the local install's settings entries, exclude
   lines and receipt retired once its files are committed, the files kept
   (``retire_local``). How long a hook waits for a session's or a pipeline's
   record before it gives that write up (``HOOK_LOCK_SECONDS``). The commit
   trailers it asks agents to append, as
   ``core/privacy`` declarations (``ATTRIBUTION_TRAILERS``, ADR-024 D1).
   Where a subagent's call did its work, for an actor row
   (``_actor_places``): the path it names, else for a shell call the
   directories ``core/shell`` reads its commands running in (ADR-025 D1).
   The host's model defaults, ``WINDOW_MODEL`` and ``FORBIDDEN_MODELS``, and
   their resolution over ``host.window_model`` and ``host.forbidden_models``
   (``window_model``, ``forbidden_models``, :need:`DEC_ADR_030_D2`); the
   refusal, at ``PreToolUse`` and before the rules, of a dispatch whose asked
   model the list forbids (``_forbidden_dispatch``, :need:`DEC_ADR_030_D7`).
   The host's effort defaults, ``WINDOW_EFFORT`` and ``TIER_EFFORT``, beside
   ``WINDOW_MODEL``, and their resolution over ``host.window_effort`` and
   ``host.tier_effort`` (``window_effort``, ``tier_effort``); each tiered
   agent's level as an ``effort`` line in its render (``TierHint.effort``),
   a level the host does not know refusing the render; and ``doctor``'s
   ``effort levels`` row (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_D4`,
   :need:`DEC_ADR_039_I1`).
   The host's model line defaults, ``MODEL_LADDER`` (lowest first) and
   ``SIGNED_MINIMUM_MODEL``, which the user config's ``signing.model_ladder``
   and ``signing.minimum_model`` replace (:need:`DEC_ADR_037_D22`); the CLI
   reads them through ``host_model_line``.
   Where its copies of the library's agents lie (``agent_files``), one of the files
   two tasks may both change (:need:`DEC_ADR_046_I3`); the CLI hands them on.
   A conversation whose temporary folder is large hears of it with its next step or turn (:need:`DEC_ADR_051_D8`): the context the hook
   is handed says the sentence, once, and only to the conversation itself, never to a helper of it.
   The landing's carrier (:need:`DEC_ADR_031_D5`, :need:`DEC_ADR_031_I1`):
   from ``PostToolUse`` of a shell call that ran ``session teardown``, the
   work that carried it, ``task`` with the call's ``agent_id`` (the key its
   background ledger entry was opened under) or ``main``, written through
   ``domains/session`` (``_record_landing_carrier``). From the same call, a
   ``task`` carrier's ``background-started`` (``agent``), so the attention
   ledger holds it and its hand-back after the landing is not the person's
   prompt (BUG_189, :need:`DEC_ADR_042_D1`); the call's form is one helper
   both read (``_teardown_carrier``), and ``PostToolUse``'s launch evidence
   is the ``_LAUNCH_READERS`` sequence (the host's asynchronous launch, then
   the carrier). The window's bind from ``PostToolUse`` of ``session start``
   or ``session resume``: the id read from the JSON document, else only the
   last line that is the command's own result (``session <id> (<name>)
   registered|resumed``, anchored, ``_bind_claimed_session_id``); a bind the
   domain refuses is told to the window as the hook's context, with the
   command that binds it (BUG_192, :need:`DEC_ADR_042_D7`).
   Reading a prompt for the attention record: a task-notification
   (``background-done``), an agent's hand-back naming its sender
   (``handed-back``, :need:`DEC_ADR_007_B164`), else the person's prompt;
   the readers are the ``_PROMPT_READERS`` sequence. Background work an
   event's evidence says ended outside a turn of its own
   (``background-ended``, :need:`DEC_ADR_007_B166`), left beside the
   event's signal as ``ended``: the task a ``TaskStop`` stopped, and, from
   the transcript's tail at ``PreToolUse``, ``PostToolUse`` and ``Stop``, a
   task-notification Claude Code absorbed into a running turn; the readers
   are the ``_ENDED_READERS`` sequence. Which waits a ``Notification``'s
   wait does not replace: a permission notice keeps a ``question``, since
   Claude Code puts the ``AskUserQuestion`` dialog up through its permission
   prompt (``AttentionSignal.keeps``, :need:`DEC_ADR_007_B176`). That a
   conversation began or was resumed (``host-started``, from
   ``SessionStart``), which the sidecar writes only to a record that says it
   ended (BUG_201, :need:`DEC_ADR_038_D17`).
   While a batch is on (:need:`DEC_ADR_046_D13`, :need:`DEC_ADR_046_D14`): the note of a file a session
   changes first, made at ``PreToolUse`` before the rules are asked, as the docs lock's unit is
   (``_shared_file_reached``), a record that cannot be read said and the edit let through; what the running
   turn has not heard yet, added to what ``PostToolUse`` says; and what still needs an answer among the
   lines of each turn. Another task's reason stands there as a quotation.

   What a refused tool call and a turn that may not end are told (:need:`DEC_ADR_044_I2`): each
   verdict's message, then the ways past it as ``core/routes.denied`` prints them, from the cases of
   ``core/blocked``. A failure to work them out leaves the verdicts as they print.

   **Never does:** decide a rule, or grant a unit; it asks the engine through
   the CLI and its helpers.

``CC --> PLAN`` and ``CC --> RULES`` are the host adapter reading ``core/`` directly,
which the dependency rule below permits — arrows point down — and which the
diagram had recorded for neither. ``CC --> CGUIDE`` is the third such arrow
(ADR-012's A5 ruling D8): the turn index and everything an edit carries are
written by pure renderers in ``core/guidelines``, and the host only indents or
wraps their lines, so a second host writes the same text. ``RULES`` was the older of the two and went
undrawn: ``build_context`` has asked ``standdown_in_force`` whether enforcement is
held since the stand-down shipped. ``PLAN`` is new, and it is the arrow that
keeps the turn projection honest. The host prints how far along a session's
plan is, and so do ``session resume`` and ``session plan show``; three
hand-assembled renderings of one list is three chances for a printed total to
disagree with the numbers the commands take, so the arithmetic lives once in
``core/plan`` and the callers sit above it. The two readers there are separate on
purpose — ``render_lines`` answers a question somebody asked and lists every
entry, ``summary_lines`` is injected into every turn and is capped at two lines —
but they count from the same ``progress()``, which is what makes them unable to
disagree.

``build_context`` also names each question the session has asked its user that is open, or
answered and not read, with the command to run (:need:`DEC_ADR_045_I8`). The lines are the
CLI's (``Context.question_lines``). ``question_tool`` names ``AskUserQuestion`` as Claude Code's
own way to ask, which ``questions.filed`` lets through for a filed question and refuses for a bare one
where an alert reaches the user (:need:`DEC_ADR_045_B236B`). ``dialog_wired`` says whether the
``PermissionRequest`` hook that closes such a dialog is wired, which ``SessionStart`` notes for
its process (:need:`DEC_ADR_045_B236C`).

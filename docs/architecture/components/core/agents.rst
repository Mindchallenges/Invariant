``core/agents``
===============

.. comp:: ``core/agents``
   :id: COMP_CORE_AGENTS
   :part_of: SUB_ENGINE

   **Owns:** The host-neutral agent source (ADR-012 D8, A6 increment 2): the model
   (``AgentSource``, ``Section``), the frontmatter of ``name``, ``description``
   and ``capabilities`` (read, edit, shell, dispatch), the whole-line section
   anchors an overlay targets, and ``parse``, which refuses a source whole
   naming every problem (``AgentSourceError``); ``model``, ``tools`` and
   ``roles`` refused by name. The tier vocabulary (``TIERS``, A7 increment 1,
   ADR-012 D9): ``light``, ``standard`` and ``deep``, read as the optional
   frontmatter ``tier`` and refused naming the three; ``effort`` refused by
   name beside ``model``, in a source and in an overlay
   (:need:`DEC_ADR_039_D1`). The overlay (A6 increment
   3): ``merge`` applies a versioned YAML overlay's ``append``,
   ``insert_after``, ``replace`` and ``description_append`` operations in
   order, and refuses it whole, each problem with its fix (``OverlayError``,
   ``OverlayProblem``); ``tier`` in an overlay is refused, naming
   ``agents.tiers`` as the route

   **Never does:** Rank or compare tiers; know a host or its tool names; read a
   file (the caller hands it the text, the overlay's too); render a host's file
   (that is ``hosts/``); decide where an overlay may live or scan it for
   privacy (the host's plan does)

``CC --> CAGENTS`` is the fourth arrow of that kind (ADR-012 D8, A6
increment 2). A library agent is shipped as a host-neutral source.
``CAGENTS --> AGENTS`` is the format ``core/agents`` parses; the host reads the
file and hands it the text. ``hosts/claude_code.render_agent`` turns the parsed
``AgentSource`` into this host's agent file: capabilities become a ``tools:``
line, the section anchors are dropped, and no model line is written.
``plan_assets`` renders every agent through it, so the classifier judges an
installed copy against the render. ``CLI --> CAGENTS`` is ``agents show``, which
prints the render or, with ``--sections``, the source's anchor ids.
``core/agents`` imports no host, which ``tests/test_agents.py`` scans for.

A6 increment 3 adds the overlay. ``core/agents.merge`` applies a project's
overlay, whose text the host reads and hands in, to the parsed source, so
the merge stays pure. The host now takes the manifest: ``CC --> MANIFEST`` is
``agents.library``, the list an install covers, ``agents.overlays``, and
``project_relative``, which refuses an overlay path outside the project.
``CC --> RULES`` gains ``is_exempt_path``, the isolation rule's own question,
because an overlay is policy and may not be exempt (ADR-012 D10).
``CC --> PRIVACY`` is the scan of the merged text, which refuses only what
the overlay brings.

A6 increment 4 adds the drift rule, ``agents.rendered_current`` (ADR-012 D8,
the A6 ruling 10). Its answer has to be the install plan, so "current" means
what ``agents install --dry-run`` says, and the plan is the host's. So the
host answers it as ``ClaudeCodeHost.agent_copies``, one ``AgentCopy`` per agent
read off ``plan_assets``, and the CLI hands that method down as
``RuleContext.host_agent_plan``, beside the instruction files: on every rule
context, to ``PipelineDomain`` and to the oracle's gate cache (``CLI -. injects INSTRUCTION_FILES and agent_copies ... .-> CC``). A ``host.kind`` with no
adapter gets ``None``, the rule is N/A, and ``core/machines`` leaves it off the
landing. The judgement is ``core.rules.agents_currency``, and the host's own
``library agents current`` row asks it of the same plan (``CC --> RULES``), so
``doctor`` and the landing gate cannot disagree. ``uninstall --remove-assets``
no longer refuses on an agent whose render is refused: its plan judges that
copy against the render without the overlay, and keeps one it cannot judge.

A6 increment 5 moves the agent bodies onto the engine (ADR-012 D8, the A6
rulings 9 and 14). ``AGENTS -. names commands .-> CLI`` is how a body
reaches the engine. It is dotted because a body is text an agent follows,
not code that imports. ``feature-architect`` reads ``invariant guidelines show --phase design --touched`` before it plans, and
``compliance-reviewer`` runs ``guidelines show --phase review --touched``, ``check guidelines.mechanical_clean``, ``guidelines verdicts show`` and one ``guidelines verdict`` per owed rule, then pastes the standings into its report. On the
line ``guidelines show`` prints with no ruleset, both fall back to the checklist
under ``paths.docs``. The commands are literal text, so the render never reads
a ruleset. ``tests/test_agent_bodies.py`` parses every command a shipped body
names with the CLI's own parser, so a renamed flag fails a test rather than
leaving an instruction nobody can run. No gate asks whether the design agent
read its rules (ruling 14).

A7 increment 1 adds the capability tiers' vocabulary (ADR-012 D9, the A7 rulings
1, 4 and 14). ``core/agents`` owns ``TIERS``, three names with no order, so "at least
deep" cannot be said. A source may state one as its default. ``MANIFEST -- TIERS --> CAGENTS`` is how ``agents.tiers`` and the keys of ``host.tier_map`` are
checked against that one list. ``core/agents`` imports nothing back and stays free
of anything doing I/O. A ``tier_map`` value is one line of text the engine never
interprets.

A7 increment 2 renders the hint (ADR-012 D9, the A7 rulings 1 to 6). ``CC --> MANIFEST`` gains ``agents.tiers`` and ``host.tier_map``, and no other arrow moves.
``ClaudeCodeHost.tier_hint`` resolves an agent to its tier (``agents.tiers``, then the
source's, then none) and that to the map's value, and ``render_agent`` writes the
value as one ``model`` line after ``tools:``. So the render is no longer model-free
when a project has a map, and with an empty one it is byte for byte what it was.
A copy differing from the render only in that line is ``tier hint moved``, a
state of ``assets.classify`` for the agent kind. The host reports such a copy as
current on its ``AgentCopy``, so ``agents_currency`` and everything behind it never
see the state, and no gate can read a hint. ``doctor``'s ``agent tier hints`` row is
the host's own and is outside every gate.

ADR-039 increment 1 adds a second rendered hint (:need:`DEC_ADR_039_D4`,
:need:`DEC_ADR_039_I1`). ``CC --> MANIFEST`` gains ``host.tier_effort`` and
``host.window_effort``, ``MANIFEST --> CAGENTS`` checks ``tier_effort``'s keys
against ``TIERS``, and no arrow is added. A tiered agent's ``TierHint`` also
carries its effort level, ``host.tier_effort``'s entry else the host
adapter's, and ``render_agent`` writes it as one ``effort`` line after the
``model`` line. A tiered agent's render therefore always carries a level;
``assets.classify`` reads the ``model`` and ``effort`` lines alike as the
hint, so a copy installed before them reads ``tier hint moved``. The levels
themselves (``EFFORT_LEVELS``) are the host's, never the engine's.

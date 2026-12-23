Agents: the library, the project's own, and overlays
====================================================

``agents.library`` lists the shipped agents an install writes (ADR-012, the A6
ruling 11, A6 increment 3): ``init``, ``agents install``, ``assets install``,
``doctor``'s agent rows and ``uninstall --remove-assets`` all read that list
through the one install plan. Leaving a shipped agent out means the library
stops managing it, and ``doctor`` no longer reports it absent. ``agents.local``
names the project's own agents; nothing the library runs touches them, so a
project can drop a shipped agent from ``library`` and own one of that name
under ``local``.

``agents.overlays`` amends a library agent without editing its installed copy
(ADR-012 D8, the A6 rulings 4 to 6). Each entry maps an agent to a YAML file
in the project, read only because it is named there; ``docs/agents/<name>.yaml``
is the convention, and no location is read by default. The file is a
``version: 1`` mapping with an ordered ``operations`` list, each against a
section anchor (``invariant agents show <name> --sections`` lists them):

.. code:: yaml

   version: 1
   operations:
     - append: phase-1            # to the section's end
       text: |
         Also read docs/architecture/payments.md.
     - insert_after: phase-2      # a new section with its own anchor
       id: house-rules
       text: |
         ## House rules
         ...
     - replace: phase-8
       text: |
         ...
     - description_append: Also files work items.

An overlay changes body sections and the description and nothing else, so
``capabilities``, ``model``, ``tools``, ``tier``, ``name`` and ``roles`` are refused by
name, and the refusal of ``tier`` names ``agents.tiers`` as the route. It is policy
(ADR-012 D10), so a path exempt from session isolation is
refused like one outside the project. The install refuses a bad overlay
before writing anything, naming each problem with its fix: an unknown key or
operation, an anchor the agent does not carry (naming the nearest real one),
an inserted id that is already a section, a missing file, and a privacy
finding in the merged text. The installed file's marker records the source's
digest, the overlay's and the body's own, so an install says which of the
library, the overlay or the renderer moved (cli.md, "A managed file the
operator has edited").

**The judge role.** ``agents.roles.judge`` (ADR-040 D6, :need:`DEC_ADR_040_I2`) is empty by
default, and the shipped ``guideline-judge`` is in ``agents.library``, so an
install writes the judge everywhere and arms it nowhere. Setting
``agents.roles.judge: [guideline-judge]`` at any level arms it: in the
project's manifest, its store block, or the user's ``defaults:`` for every
project. Then ``guideline-judge`` records the guideline verdicts,
``compliance-reviewer`` records none and lands, ``agents.judge_agent_ran``
holds the landing (``block`` in ``standard`` and ``strict``), and the
oversight paragraph's verdicts line says that the agent that records
verdicts does not land the change, once ``guidelines render`` has run. Left
empty, nothing changes: the gate is N/A and the review agent judges.
``init`` does not set it, since ``init`` installs no agents unless asked.
A project rolls out with ``invariant agents install``, the role set, then
``invariant guidelines render``.

Drift between these keys and what is installed is a rule,
``agents.rendered_current`` (ADR-012 D8, the A6 ruling 10, A6 increment 4),
and it has no key of its own. It reports every agent ``agents.library`` lists
whose installed copy is not what the host would render now from its source
and its overlay: absent, older (naming the input that moved), edited locally
(naming the overlay fix) or unreadable. A copy differing only in its tier
hint is not among them (see below). It asks the install plan ``agents install --dry-run`` prints, which the CLI supplies from the adapter for
``host.kind``, so a kind with no adapter makes it N/A and keeps it off the
landing. It warns in every profile, and ``enforcement.rules`` retunes it like
any rule. A manifest naming it loads only on a build that registers it.
``doctor``'s ``library agents current`` row is its verdict.

``agents.tiers`` and ``host.tier_map`` are the capability hints (ADR-012 D9, the
A7 rulings 1, 4 and 14). A tier is one of ``light``, ``standard`` or ``deep``. They
are names with no order, so nothing can ask for "at least deep". An agent's
source may state a default, and ``agents.tiers`` is the operator's override of it
for a library agent. A local agent is the project's own file, so it takes no
entry. ``host.tier_map`` turns a tier into this host's own choice:

.. code:: yaml

   host:
     kind: claude_code
     tier_map:
       deep: <your host's name for it>

The value is one line of text the engine never interprets, and core holds no
list of model names. The map ships empty, so every agent runs on the host's
default until an operator says otherwise. No gate reads either key.

The host resolves each library agent when it builds the install plan: ``agents.tiers``,
then the source's tier, then none, and that tier through ``host.tier_map``. The
value becomes one ``model`` line after ``tools:`` in the installed file, and it is
the only line the hint changes. A tier with no map entry, or no tier at all,
writes no line, so an empty map leaves the render alone. A value is written bare
where it reads back as itself and as a double-quoted scalar where it would not,
so ``x: y`` keeps the frontmatter valid (ADR-012, "As built: A7 increment 2"). The same
tier also selects the agent's effort level through ``host.tier_effort``, else
the adapter's entry for it, written as one ``effort`` line after the ``model``
line, or after ``tools:`` where there is none; an agent with no tier writes
none (ADR-039 D4, :need:`DEC_ADR_039_I1`).

**The window model and the forbidden list** (:need:`DEC_ADR_030_D2` to
:need:`DEC_ADR_030_D7`). ``host.window_model`` is the model every window
invariant opens runs on: ``oracle start-session``, chained, triage and
reproduce starts, the dashboard's terminal step and ``session handoff`` all
pass it to the host as ``--model``, unless the person chose one at a start,
or the queue entry the window is launched for names one (its ``model``,
verified at the launch when it stands at or above the user's minimum model,
:need:`DEC_ADR_037_D26`).
``host.forbidden_models`` lists the models no development may run on: a
window or a dispatch asking for one is refused, and a design, review or repro
agent the audit observed on one fails the gate its work would satisfy. An
entry forbids every model whose name holds it, ignoring case. Both are null in
the engine's defaults, which means the host adapter's own (``opus`` and
``[haiku]`` for Claude Code), so core holds no model name; ``[]`` forbids
nothing. Both resolve at the user level like any key, so one ``defaults:``
entry in ``~/.invariant/config.yaml`` covers every project.

**The effort levels** (:need:`DEC_ADR_039_D1`, :need:`DEC_ADR_039_D4`,
built by :need:`DEC_ADR_039_I1`). Effort joins the model.
``host.window_effort`` is the level every window invariant opens runs at:
the same windows that carry ``--model`` carry ``--effort <level>``, unless
the person chose a level at a start (``oracle start-session --effort``).
``host.tier_effort`` maps a tier to the level its agents run at, rendered
as each tiered agent's ``effort`` line beside its ``model`` line, so an agent
no longer inherits its parent's level. Both are null in the engine's
defaults, which means the host adapter's (Claude Code: ``high``; ``deep:
high``, ``standard: medium``, ``light: medium``), and a ``tier_effort`` that
leaves a tier out takes the adapter's entry for it. Both resolve at the user
level like any key. A value is one line of text whose meaning is the host's:
Claude Code knows ``low``, ``medium``, ``high``, ``xhigh`` and ``max``,
lowest first, and a launch, an agent render and ``doctor``'s ``effort
levels`` row refuse any other, naming them. Core holds no level name, so
the manifest judges only the shape.

**The launch host** (:need:`DEC_ADR_042_D3`, built by
:need:`DEC_ADR_042_I4`). ``host.launch`` is where every window invariant
opens runs: ``tmux``, the default, a detached tmux session named
``invariant-<name>`` that ends with its Claude and is reached through Remote
Control or ``tmux attach``; or ``terminal``, a new Terminal window whose tab
closes itself (ADR-031 D16). It is read at the root the window opens in,
over the user level, like ``host.window_model``, so one ``defaults:`` entry
covers every project. Which launch hosts exist is the CLI's answer: a launch
with any other value is refused, naming them, before anything is written;
one with ``tmux`` and no ``tmux`` on ``PATH`` is refused naming ``brew
install tmux``. Since :need:`DEC_ADR_042_I7`, ``doctor`` has a ``tmux`` row
where it resolves to ``tmux`` (found with its version, or missing with that
fix, warning), and an interactive ``init`` asks before running ``brew
install tmux``.

**Accepted, not yet built (ADR-039 increments 2 to 4).** ``effort.kinds``,
the level a kind of work raises a window and its deep-tier agents to, never
lowering one (:need:`DEC_ADR_039_D2`; Claude Code: ``adr: max``, ``design:
xhigh``); and a design agent's run recorded below its required level failing
``agents.design_agent_ran`` at ``block`` (:need:`DEC_ADR_039_D6`).

A copy nobody touched that differs from today's render only in those lines, its
``model`` and ``effort`` lines, reads ``tier hint moved``. It is not drift: ``agents.rendered_current`` and ``doctor``'s
``library agents current`` row read it as current, while ``agents install`` still
applies it and says so, and ``doctor``'s ``agent tier hints`` row, outside any gate,
names it. A model line edited by hand breaks the copy's witness and reads as
edited locally, and the fix names these two keys as the route, because an overlay
may not carry a model.

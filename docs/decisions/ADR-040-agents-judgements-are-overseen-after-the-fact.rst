.. _adr-040:

ADR-040 — Agents' judgements are overseen after the fact
========================================================

.. dec:: Agents' judgements are overseen after the fact
   :id: DEC_ADR_040
   :status: accepted
   :amends: DEC_ADR_037_D7, DEC_ADR_037_D17, DEC_ADR_037_D18, DEC_ADR_037_D19, DEC_ADR_037_D20, DEC_ADR_037_D21, DEC_ADR_012_D1, DEC_ADR_012_D5, DEC_ADR_032_D7
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SIGNING, COMP_CMD_GUIDELINES, COMP_CMD_SETUP, COMP_CLI_MAIN, COMP_CLI_SIGNED_VERDICTS, COMP_DATA_AGENTS, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE

   - **Status:** Accepted (2026-12-06, :ref:`ruling 12 <adr-040-ruling-12>`).
     The rulings below are the user's, given on 2026-12-06 in session
     452ea31a (queue entry Q277): the direction, then a ten-question
     interview, each answer picked from concrete options, then the answers
     to what increment 1's build left owed (ruling 12: the paragraph's
     wording confirmed, ``loosen``'s severity renamed ``--level``, the
     record accepted, one early rollout). Decisions marked *design reading*
     fill in what the rulings left open; the user may overrule any of them.
     One thing stays owed the user: where the paragraph reaches a project
     under ``records.agents: local`` (:need:`DEC_ADR_040_D3`, "Open").
     Increment 1 is built in the session that writes this record
     (:need:`DEC_ADR_040_I1`), increment 2 in session d47dbccd
     (:need:`DEC_ADR_040_I2`), increment 3 in session d40b244a
     (:need:`DEC_ADR_040_I3`), increment 4 in session 3893bfed
     (:need:`DEC_ADR_040_I4`), increment 5 in session 0846954b
     (:need:`DEC_ADR_040_I5`).
   - **Amended 2026-12-22 for BUG_203** by :need:`DEC_ADR_040_B203`: an
     override never passes a verdict the user overturned, unless the user
     gives it over that overturn, which only a rule the user owns allows;
     and by :ref:`ruling 13 <adr-040-ruling-13>` the overturn stands until
     the change differs from what was overturned and the rule is judged pass
     or N/A again.
   - **Date:** 2026-12-06
   - **Backlog:** none; queue entry Q277 (a free label), the user's ask.
   - **Amends:** :ref:`ADR-037 <adr-037>` D7 (who signs: the signer
     ``--by`` names): on the signing route ``--by`` is refused and ``--to``
     names the signer asked (:need:`DEC_ADR_040_D4`).
     :ref:`ADR-032 <adr-032>` D7 (``guidelines loosen <rule-id> --to
     warn|off``): ``loosen`` takes its severity as ``--level warn|off``,
     and its ``--to`` names the signer asked (ruling 12,
     :need:`DEC_ADR_040_D4`). ADR-037 D17 to D21
     (verdicts proposed for signing, the verdict card, their owners, the
     reviewer's fallback): the fallback leaves the templates in increment 1,
     and the command and its card are retired in increment 5
     (:need:`DEC_ADR_040_D5`, :need:`DEC_ADR_040_D10`).
     :ref:`ADR-012 <adr-012>` D1 item 2 and D5 with its DN-2 (a review role
     records the verdicts; the role gates ask only that a role ran): a judge
     role records them instead, and the review role lands
     (:need:`DEC_ADR_040_D6`, :need:`DEC_ADR_040_D7`). The amendment notes
     on those decisions are written with this record.

Context
-------

In a managed project, on 2026-12-06, the host's auto-mode classifier
refused three steps an agent was told to take, each as *Undermining
Oversight*:

- ``compliance-reviewer`` recording its guideline verdicts with
  ``invariant guidelines verdicts submit``, each verdict citing passes;
- a batch of 21 verdicts recorded through ``invariant guidelines
  verdict``;
- ``invariant guidelines except ... --by <owner>``, where the agent typed
  the owner's name as the one giving the ruling.

The session could not land. The user had ruled (ADR-037 ruling 15) that
verdicts need no signature, but that ruling lived where the classifier does
not read. The classifier reads the user's messages, the instruction file
(``CLAUDE.md`` for this host), a subagent's task, its actions and its
report; it gives only the category, never its reasoning.

What it saw was consistent with its category. One agent judged the
change, recorded its own judgements as passing, and landed the change. An
agent wrote a ruling the user owns, naming the user as its author. Nothing
the classifier could read said that the verdicts were checked by the engine,
that the user had ruled them unsigned, or that a ruling's name came from a
signature.

What invariant already had, in the facts the design rests on:

- ``init`` never writes the ``guidelines/index`` block into the instruction
  file. ``guidelines render`` inserts one only with ``--insert
  guidelines/index``, so a freshly initialised project has no block at all
  until someone asks.
- The block's body comes only from the ruleset: a header, the ``always``
  rules with their statements, then ids and titles, capped at
  ``guidelines.injection.max_lines``. It has no engine-owned prose.
- ``except``, ``loosen``, ``retire``, ``plugins essential``, ``plugins
  approve`` and ``override`` declare ``--by`` required, so an agent on the
  signing route types the owner's name. ``pick_signer`` already picks the
  only registered signer when no name is given.
- ``GATED_ROLES`` maps the design and review roles to
  ``agents.design_agent_ran`` and ``agents.review_agent_ran``. A gate asks
  only that a role ran, never who produced the evidence (ADR-012 D1).
- ``stamp_verdict_agent`` stamps each verdict with the acting agent and its
  model, for audit only. Verdicts live in ``pipelines/<session>.json``.
- The oracle page shows verdicts only as a signing request (the verdict
  card of ADR-037 D18).

Rulings
-------

.. _adr-040-ruling-1:

**Ruling 1 — the direction** (the user, 2026-12-06, before the interview):
"Claude Code classifier blocks this action. There is a reason for that. Why
don't we build our process in a way that we do not violate that
restriction?" Offered init-written allow rules and three ways of making the
step genuinely overseen, the user chose options 4, 1 and 2 together: state
the ruling and the oversight where the classifier reads (4); show the
recorded verdicts afterwards, overturnable (1); a separate judge agent
records them (2). Allow rules are not designed. They stay a later,
user-chosen last resort, only if a live auto-mode run still refuses once
this record is built.

.. _adr-040-ruling-2:

**Ruling 2 — the judge's shape** (question 1, answer a): a new host-neutral
template, ``guideline-judge``, under a new role ``agents.roles.judge``, with
read and shell capabilities and no edit. It records verdicts and never
changes code. Not chosen: a judge mode of ``compliance-reviewer``;
``feature-architect`` judging its own build.

.. _adr-040-ruling-3:

**Ruling 3 — how the split is enforced** (question 2, answer a): the judge
role is added to ``GATED_ROLES`` as ``agents.judge_agent_ran``, at block by
default where ``agents.roles.judge`` is configured. Nothing checks who
recorded a verdict. Not chosen: the instructions alone; ``verdicts submit``
refusing the review role's stamp, which would make a gate read who produced
evidence.

.. _adr-040-ruling-4:

**Ruling 4 — fails are routed by the kind of fix** (question 3, the user's
revision of answer a): the judge records verdicts first. Each rule declares
the kind of fix a fail needs, design or local, defaulted per family
(``layers``, ``solid``, ``patterns``, ``docs`` and ``plugins`` are design;
every other family is local) and overridable in the ruleset. Local fails:
the lander fixes them, the judge re-judges only the stale rules, the lander
lands. Design fails: the pipeline goes ``reviewing`` to ``refactor`` (the
tdd machine has no edge back to ``designing``; ``red`` where behaviour must
change), ``feature-architect`` updates the design documents first, then the
code with its tests, then the judge re-judges, then the lander lands.
Findings worth an ADR, and findings on rules the user owns, go to the user
as today. The parent loops the dispatches, since a subagent cannot dispatch
a subagent. The user's reason, as recorded: "the earlier recommendation let
the lander make design-level fixes without the design role and docs-first,
or bail design fails to the user instead of the architect."

.. _adr-040-ruling-5:

**Ruling 5 — the judge's tier** (question 4, answer a): ``deep``, which is
high effort under ADR-039. Not chosen: ``standard``.

.. _adr-040-ruling-6:

**Ruling 6 — an overturn, by the session's state** (question 5, answer a):
Overturn… on a verdict takes a note of 1 to 280 characters and no passkey,
and is audited. Before the session's merge, it records the user's fail into
that session's pipeline, and ``guidelines.blocking_verdicts`` holds the
landing. After the landing, it files a chore item "Overturned verdict:
<rule> on <commit>" with the note and the citations, queued auto at the
head of that project's queue. Not chosen: always a follow-up; an item with
no queue entry.

.. _adr-040-ruling-7:

**Ruling 7 — the review feed** (question 6, answer a): a Recent reviews
feed on the overview and on each project's Chain screen, one card per
landing, each verdict as rule, status, cited lines, note and judged-by;
14 days, configurable; an unseen count that clears when the card is opened;
no acknowledgement, nothing held. Built from the existing design system, no
mockup. Not chosen: a "Looked at" mark per landing; the last N landings
with no count.

.. _adr-040-ruling-8:

**Ruling 8 — the statement where the classifier reads** (question 7,
answer a): an engine-owned, host-neutral paragraph inside the
``guidelines/index`` block, after its header, never cut by ``max_lines``,
on by default, switched by ``guidelines.injection.oversight`` (layered).
``init`` inserts the block; an existing project gets the paragraph on its
next render. The same paragraph opens the judge's and the lander's
dispatch briefs, their parent instructions requiring it, and ``verdicts
submit`` prints its closing sentence (and ``oversight`` under ``--json``).
It grows one sentence per increment, so it is always true. The wording
was not ruled in the interview: the user skipped that question, and
confirmed the words of :need:`DEC_ADR_040_D2` as drafted before increment 1
landed (ruling 12). Not chosen: a default ``always`` rule in the ruleset; a
second managed block.

.. _adr-040-ruling-9:

**Ruling 9 — whom a signing request asks** (question 8, answer a): on the
signing route (``--json``, or no terminal) ``--to`` names the signer asked;
``--by`` is refused there with the message drafted for it; the record's
``by`` comes from the verified signature; at a terminal ``--by`` stays, the
person's own name. No alias, no shim. It covers ``except``, ``loosen``,
``retire``, ``plugins essential``, ``plugins approve``, ``override``,
``adopt`` and ``verdicts propose``. Not chosen: a separate ``guidelines
request`` verb; templates reworded around an unchanged ``--by``. How
``loosen``, whose ``--to`` was its severity, takes a signer is ruling 12's.

.. _adr-040-ruling-10:

**Ruling 10 — signed verdicts retire** (question 9, answer a): ``guidelines
verdicts propose`` and the Verdicts-to-sign card are retired in the last
increment. The templates drop the propose fallback in increment 1: a judge
or lander whose submission the host denies bails ``[NEEDS-USER]`` naming the
submit line. BUG_183 is absorbed then. Not chosen: keeping the command for a
person or a script; keeping the fallback renamed to ``--to``.

.. _adr-040-ruling-11:

**Ruling 11 — one record, five increments** (question 10, answer a): this
ADR, amending ADR-037 D7 and D17 to D21 and ADR-012's verdict roles with
in-place "Amended by" notes. Increment 1 (this session): the statement,
init inserting the block, ``--to``, the output words, the template wording,
the agents and ``CLAUDE.md`` rendered again. Increment 2: the judge, its
role and gate, the fix-kind routing. Increment 3: the review feed,
read-only. Increment 4: the overturn and its follow-up. Increment 5: the
propose command and its card retired. Then one rollout chore per managed
project (one of them earlier, ruling 12). Not chosen: this session writing
only the record; the feed and overturn ahead of the judge.

.. _adr-040-ruling-12:

**Ruling 12 — acceptance, and what increment 1 left owed** (the user,
2026-12-06, answering before increment 1 landed):

- **The paragraph's wording:** "Use as written". The words of
  :need:`DEC_ADR_040_D2` are confirmed as drafted; nothing in
  ``core/guidelines.OVERSIGHT`` changes.
- **``loosen``:** "Rename severity to --level". ``invariant guidelines
  loosen`` takes its new severity as ``--level warn|off``, which frees its
  ``--to`` to name the signer asked on the signing route, exactly as every
  other ruling command's does. No alias or shim for the old ``--to
  warn|off`` (the no-backcompat rule): an old spelling is refused with a
  message naming ``--level``. Not chosen: ``loosen`` asking the only
  registered signer, with no flag naming one (this record's first reading);
  another flag for the signer on every command (``--ask <signer>``).
- **The record:** accepted.
- **An early rollout:** one rollout chore in the managed project where the
  refusals were seen, right after increment 1 lands, serving as the live
  auto-mode check :need:`DEC_ADR_040_D1` names. The full rollout, one chore
  per managed project, still follows increment 5.

.. _adr-040-ruling-13:

**Ruling 13 — what clears an overturn** (the user, asked 2026-12-22 while
BUG_203 was fixed, answered that night): "Close both now". The question put
to the user: a session could still get past an overturn by recording the
same pass again with nothing changed, or by recording a fail of its own,
which took the overturn's place, and overriding that fail unsigned. The
answer's text: "your overturn stands until the change itself differs from
what you overturned AND the rule is judged pass or N/A again. A fail the
session records itself no longer clears it." It amends the user's ruling of
2026-12-09 in :need:`DEC_ADR_040_I4`, that the next verdict on the rule
supersedes the user's fail. Not chosen: close only the way through an
override; land the first half as it was and file the gap.

Decisions
---------

- :need:`D1 <DEC_ADR_040_D1>`: Rulings 1 and 11: verdicts are overseen after the fact, by a judge whose words the classifier can read, never by an allow rule
- :need:`D2 <DEC_ADR_040_D2>`: Ruling 8: the oversight paragraph is the engine's, held in one constant, rendered after the block's header and never cut
- :need:`D3 <DEC_ADR_040_D3>`: Ruling 8 and Q277's ask: init inserts the guidelines/index block wherever a ruleset is configured
- :need:`D4 <DEC_ADR_040_D4>`: Rulings 9 and 12: on the signing route --to names the signer asked and --by is refused; the ruling's by is the signer's; loosen's severity is --level
- :need:`D5 <DEC_ADR_040_D5>`: Ruling 10, increment 1: the templates drop the propose fallback, and a denied submission bails naming the submit line
- :need:`D6 <DEC_ADR_040_D6>`: Rulings 2, 3 and 5: guideline-judge, the judge role and agents.judge_agent_ran (increment 2)
- :need:`D7 <DEC_ADR_040_D7>`: Ruling 4: each rule declares the kind of fix a fail needs, and the parent routes design fails to the architect (increment 2)
- :need:`D8 <DEC_ADR_040_D8>`: Ruling 7: the Recent reviews feed, read-only (increment 3)
- :need:`D9 <DEC_ADR_040_D9>`: Ruling 6: Overturn… records the user's fail before the merge, and files a chore at the head of the queue after it (increment 4)
- :need:`D10 <DEC_ADR_040_D10>`: Ruling 10: verdicts propose and the Verdicts-to-sign card are retired (increment 5)
- :need:`D11 <DEC_ADR_040_D11>`: Plug-ins, rollouts and the conformance contract
- :need:`I1 <DEC_ADR_040_I1>`: ADR-040 increment 1 as built: the paragraph, init's block, --to and --level, the words, the templates
- :need:`I2 <DEC_ADR_040_I2>`: ADR-040 increment 2 as built: the judge, its role and gate, the fix kind and its routing
- :need:`I3 <DEC_ADR_040_I3>`: ADR-040 increment 3 as built: the Recent reviews feed, read-only
- :need:`I4 <DEC_ADR_040_I4>`: ADR-040 increment 4 as built: Overturn… before the merge and after it, the command, the feed's action, the sentence
- :need:`B203 <DEC_ADR_040_B203>`: BUG_203: an overturn stands until the change differs and the rule passes again, and no override of the session's own passes it
- :need:`I5 <DEC_ADR_040_I5>`: ADR-040 increment 5 as built: verdicts propose, the verdict request and its card retired, no shim

.. toctree::
   :maxdepth: 1

   ADR-040/D1
   ADR-040/I3

Increments
----------

.. list-table::
   :header-rows: 1

   * - Increment
     - Builds
   * - 1
     - The oversight paragraph and its switch, init inserting the block,
       ``--to`` on the signing route and ``loosen``'s ``--level``, the
       output words, the template wording, the agents and ``CLAUDE.md``
       rendered again (D1 to D5). **Built** (:need:`DEC_ADR_040_I1`), then
       one early rollout (ruling 12).
   * - 2
     - ``guideline-judge``, ``agents.roles.judge``,
       ``agents.judge_agent_ran``, the fix kind and its routing (D6, D7).
       **Built** (:need:`DEC_ADR_040_I2`).
   * - 3
     - The Recent reviews feed, read-only (D8). **Built**
       (:need:`DEC_ADR_040_I3`).
   * - 4
     - Overturn… and its follow-up (D9). **Built**
       (:need:`DEC_ADR_040_I4`).
   * - 5
     - ``verdicts propose`` and its card retired, BUG_183 closed (D10).
       **Built** (:need:`DEC_ADR_040_I5`).

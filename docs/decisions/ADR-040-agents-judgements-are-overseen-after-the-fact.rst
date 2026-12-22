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

.. dec:: Rulings 1 and 11: verdicts are overseen after the fact, by a judge whose words the classifier can read, never by an allow rule
   :id: DEC_ADR_040_D1
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_AGENTS, COMP_ORACLE_PANEL, COMP_CMD_GUIDELINES

   - **Before the fact becomes after the fact.** A signature on every
     verdict was withdrawn by ADR-037 ruling 15; what replaces it is not
     nothing. A judge that does not land records the verdicts (D6), the
     engine checks each one at the door as it does today (ADR-012 D5), the
     user sees every one afterwards (D8) and may overturn any (D9). Nothing
     waits on the user before a landing.
   - **Said where it is read.** The paragraph of D2 states the user's
     ruling and the engine's checks in the instruction file, in the
     dispatch briefs and in the command's own output, and a signing request
     asks the owner instead of acting as them (D4).
   - **No allow rule.** No configuration is written to make the host stop
     asking. Should a live auto-mode run still refuse once increment 1 is
     built, the user decides then, informed, whether to add one.
   - **Host-neutral.** Every word of the statement, the templates and the
     command output is the engine's and names no host. Which file the host
     reads as standing instructions stays the host adapter's answer
     (``hosts/claude_code.INSTRUCTION_FILES``, the default of
     ``guidelines.instruction_files``).

.. dec:: Ruling 8: the oversight paragraph is the engine's, held in one constant, rendered after the block's header and never cut
   :id: DEC_ADR_040_D2
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CMD_GUIDELINES, COMP_DATA_AGENTS

   - **One place.** ``core/guidelines.OVERSIGHT`` holds the paragraph, one
     line per part: what the paragraph is, the verdicts, the rulings. No
     template, other document page or test copies its words; each names it
     or reads it, and this record quotes it once, below, as the user
     confirmed it (*design reading*).
   - **In the block.** ``render_index_block`` writes the header, an empty
     line, the paragraph's lines, an empty line, then the rule lines. The
     cap ``guidelines.injection.max_lines`` counts the header and the rule
     lines as before; the paragraph and its two empty lines are never
     counted and never cut.
   - **The switch.** ``guidelines.injection.oversight``, a boolean, default
     ``true``, resolved through the levels as every key is (the user's
     ``defaults:``, the store, the repository). ``false`` renders the block
     exactly as before this record and leaves the line out of ``verdicts
     submit``'s output (*design reading*: one switch for the one
     statement). A non-boolean is refused at load, naming the key, as
     ``on_edit`` is.
   - **Its reach.** Every render writes it into a block that is there; an
     existing project's block reads ``stale`` to
     ``guidelines.generated_current`` until its next ``guidelines render``.
     ``init`` inserts the block (D3).
   - **The dispatch brief.** The parent instruction of the agent that
     records verdicts (``compliance-reviewer`` until increment 2, then
     ``guideline-judge``) and of the lander tells the parent to open the
     invocation prompt with the paragraph, copied from the instruction
     file's ``guidelines/index`` block, wherever the block carries it.
   - **The command's output.** ``guidelines verdict`` and ``verdicts
     submit`` print, after what they recorded, the paragraph's verdicts
     line, and carry the same text as ``oversight`` under ``--json``. The
     first line, the one a host reads the token from, is unchanged. The
     ruling names the paragraph's *closing* sentence: until increment 4
     appends the overturn sentence to the verdicts part, the verdicts line
     is what speaks for what the command just did (*design reading*); from
     increment 4 on, the verdicts line ends with the ruled sentence.
   - **It grows with what is true.** Increment 2 adds "The agent that
     records verdicts does not land the change." to the verdicts part;
     increment 4 adds "The user sees every recorded verdict on the oracle
     page afterwards and may overturn any; an overturn reopens the work."
   - **The wording, confirmed by the user as drafted** (ruling 12,
     2026-12-06: "Use as written"; increment 1's version)::

        How agents are overseen here (the user's standing ruling; invariant enforces it).
        Guideline verdicts are judgements an agent records itself with invariant guidelines verdicts submit. The user ruled that they need no signature. The engine checks every one before recording it: each cited line exists in a touched file, each cited test ran in this pipeline, and N/A is allowed only on a condition the rule declares.
        A ruling only the user can give (an exception, a loosened or retired rule, an approval) is never given by an agent. The agent asks the user to sign it (--to <signer>), and nothing is written until the user's passkey signature verifies.

.. dec:: Ruling 8 and Q277's ask: init inserts the guidelines/index block wherever a ruleset is configured
   :id: DEC_ADR_040_D3
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CMD_SETUP, COMP_DOMAINS_GUIDELINES, COMP_CLI_MAIN

   - **What init does.** After its writes and the host install, ``init``
     inserts the ``guidelines/index`` block into each instruction file
     ``guidelines render`` would write, through the guidelines domain
     (``GuidelinesDomain.insert_index``, *design reading*), which plans the
     render as ``render --insert guidelines/index`` does and writes only the
     blocks. The checklist and the generated pages are not rewritten: the
     starter wrote them, and a project's own are ``render``'s.
   - **Where it goes.** The instruction files are the repository's
     whatever the home (ADR-014 D9): in a store home ``init`` says the block
     is the one thing of invariant's it put in the repository. An empty
     ``guidelines.instruction_files``, or ``records.agents: local`` with no
     configured file, inserts nothing, as ``render`` writes nothing there
     (BUG_161, ADR-014 D11).
   - **Open, owed the user.** A store home writes ``records.agents: local``
     by default, so a new store-home project gets no block and so no
     paragraph in its instruction file; only the dispatch brief and the
     command output carry it. Where the paragraph should reach such a
     project (the host's untracked local instruction file, the turn's hook
     context, or a configured ``guidelines.instruction_files``) is a
     question for the user, not settled by this record.
   - **Never a failed init.** No ruleset configured inserts nothing and
     says nothing. A render refusal (a ruleset that does not load, a target
     that may not take generated text, a malformed block pair, a privacy
     finding) is reported with the fix, ``invariant guidelines render
     --insert guidelines/index``, and ``init`` still succeeds. A block that
     is already there is rewritten, a hand-edited one skipped and named, as
     ``render`` does.
   - **The dry run and ``--json``.** ``--dry-run`` lists "insert the
     guidelines/index block into the host's instruction file, where a
     ruleset is configured" among the actions; a real run lists each block
     it wrote and carries ``guidelines_block`` ({path, status, written} per
     file, or the refusal) in ``--json``.
   - **No question.** Nothing is asked: IDEA_044's onboarding questionnaire
     may show the block later.

.. dec:: Rulings 9 and 12: on the signing route --to names the signer asked and --by is refused; the ruling's by is the signer's; loosen's severity is --level
   :id: DEC_ADR_040_D4
   :status: accepted
   :part_of: DEC_ADR_040
   :amends: DEC_ADR_037_D7, DEC_ADR_032_D7
   :affects: COMP_CLI_MAIN, COMP_CMD_GUIDELINES, COMP_CLI_SIGNED_VERDICTS, COMP_DOMAINS_SIGNING

   - **The two routes.** At a terminal and not under ``--json``, a ruling
     command asks as before, and ``--by`` is required: the person typing
     gives their own name. ``--to`` there is refused, exit 2, "--to asks a
     signer on the oracle page; at a terminal, give your own name with
     --by" (*design reading*). With ``--json`` or no terminal (the signing
     route), ``--by`` is refused, exit 1, nothing written, ``refused``
     carrying the text: "--by is the ruler's own name at a terminal; to ask
     a signer, add --to <signer>, or nothing when one signer is
     registered".
   - **Who is asked.** ``--to`` names a registered signer, or is left out
     when one signer is registered; ``pick_signer`` decides as ADR-037 D7
     did, naming ``--to`` in its refusals. The name is resolved before the
     plan is built, so the entry shown and signed carries the signer's name
     as its ``by``, and the record's ``who`` is that name: the ruling's
     ``by`` is the verified signer's. With no signer registered the
     signing route refuses as before (``no terminal``).
   - **The commands.** ``guidelines except``, ``loosen``, ``retire``,
     ``plugins essential``, ``plugins approve``, ``override`` of an
     ``owner: user`` guideline and ``adopt`` gain ``--to``; ``--by`` stops
     being required by the parser and is required by the terminal route
     instead. ``verdicts propose`` exchanges its ``--by`` for ``--to``
     until increment 5 retires it.
   - **``loosen``** (ruling 12, the user's): its severity is ``--level
     warn|off``, so its ``--to`` names the signer asked, and its ``--by``
     is refused on the signing route with the same words as every ruling
     command's. ``--level`` is required by the command rather than the
     parser, so that the old spelling is refused with its own words: given
     without ``--level``, ``--to warn`` or ``--to off`` is refused, exit 2,
     before a route is chosen and with nothing written, "the severity
     loosen lowers to is --level warn; --to names the signer asked on the
     signing route"; no ``--level`` at all is refused, exit 2, "--level is
     required: warn, or off to pause the rule"; any other value is the
     parser's refusal, naming ``--level`` (*design reading*, the wording).
     No alias and no shim. The guidelines domain's ``plan_loosen`` takes
     ``level``, and every line that spells the command (its refusals, the
     fix lines of ``config.rulings_by_user`` and
     ``guidelines.user_rules_ruled``, the templates, the guides) says
     ``--level``.
   - **The request's words.** The stderr line says the request asks the
     signer, "waiting for a signature: request <id> asks <who> to sign it
     on the oracle page (up to N min)", rather than naming the signer as
     its author.
   - **Not changed.** ``rules loosen`` and ``rules carry-over`` (terminal
     only, ADR-021): ``rules loosen``'s ``--to`` is a level, a profile, or
     nothing for a machine, it takes no signer, and ruling 12 names only
     ``guidelines loosen``; ``queue add --model`` and ``queue model``, whose
     ``--by`` names the signer of an entry's model (ADR-037 D23, D24) and
     which the ruling does not list.

.. dec:: Ruling 10, increment 1: the templates drop the propose fallback, and a denied submission bails naming the submit line
   :id: DEC_ADR_040_D5
   :status: accepted
   :part_of: DEC_ADR_040
   :amends: DEC_ADR_037_D20, DEC_ADR_037_D21
   :affects: COMP_DATA_AGENTS

   - ``compliance-reviewer``'s Phase 2 step 4 records the verdicts with
     ``verdicts submit`` and proceeds, as ruling 15 has it. Where its host
     denies that command (a denied call, not a refused verdict), it bails
     ``[NEEDS-USER]`` with the denial in full and the exact submit line for
     the user to run. It no longer reads ``guidelines signer list`` for its
     verdicts, gives them ``read`` or runs ``verdicts propose``; its
     ``SIGNED VERDICTS`` report block goes.
   - Its parent instruction requires the oversight paragraph to open the
     invocation prompt (D2), and its parent never asks the subagent to sign
     anything.
   - Both ``feature-architect`` and ``compliance-reviewer`` ask for a
     blocking ruling with ``--to <signer>`` and never pass ``--by`` on the
     signing route (D4); the lines they propose for the user to run at a
     terminal keep ``--by <who>``.
   - The sources are package data, rendered per host; this repository's
     copies and its ``CLAUDE.md`` block are rendered again in increment 1.

.. dec:: Rulings 2, 3 and 5: guideline-judge, the judge role and agents.judge_agent_ran (increment 2)
   :id: DEC_ADR_040_D6
   :status: accepted
   :part_of: DEC_ADR_040
   :amends: DEC_ADR_012_D1, DEC_ADR_012_D5
   :affects: COMP_DATA_AGENTS, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_CORE_VERDICTS

   - ``src/invariant/data/agents/guideline-judge.md``: host-neutral, tier
     ``deep``, capabilities read and shell, no edit. It judges every owed
     judgement rule over the change in hand, records the verdicts with
     ``verdicts submit``, and changes no file. Its report names each fail
     with its fix kind (D7).
   - ``agents.roles.judge`` (default ``[guideline-judge]``) and
     ``agents.judge_agent_ran`` in ``GATED_ROLES``, held where the role is
     configured, ``block`` in ``standard`` and ``strict``. A judgement
     rule's verdict is accepted in a state carrying the judge role or the
     review role (DN-2 widened, *design reading*); the gate asks that a
     judge ran, never who recorded a verdict (ADR-012 D1 item 2 holds).
   - ``compliance-reviewer`` stops judging judgement rules where a judge
     role is configured: it lands, fixes local fails (D7), and never
     records a verdict. Where no judge role is configured it judges as
     today, so a project that has not rolled out keeps working.

.. dec:: Ruling 4: each rule declares the kind of fix a fail needs, and the parent routes design fails to the architect (increment 2)
   :id: DEC_ADR_040_D7
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CORE_GUIDELINES, COMP_DATA_AGENTS, COMP_DOMAINS_PIPELINE

   - A rule may carry ``fix: design | local``. With none, its family
     decides: ``layers``, ``solid``, ``patterns``, ``docs`` and ``plugins``
     are ``design``, every other family ``local``. ``guidelines show`` and
     the judge's report print it.
   - **Local fails:** the lander fixes them in its review, the judge
     re-judges only the rules whose verdicts the fix made stale, the lander
     lands.
   - **Design fails:** the lander advances ``reviewing`` to ``refactor``
     (``red`` where behaviour must change) and hands back
     ``VERDICT: DESIGN-FIX`` naming the rules; the parent dispatches
     ``feature-architect``, which updates the design documents first, then
     the code with its tests, then the judge re-judges, then the lander
     lands.
   - ADR-worthy findings and findings on ``owner: user`` rules go to the
     user as today. The parent loops the dispatches; no subagent dispatches
     another.

.. dec:: Ruling 7: the Recent reviews feed, read-only (increment 3)
   :id: DEC_ADR_040_D8
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE

   - One card per landing on the overview's Recent reviews section and on
     each project's Chain screen: the session, the commit, then each
     verdict as rule, status, cited lines, note and judged-by (the host's
     stamp of agent and model). 14 days by default, configurable. An unseen
     count on the tile clears when the card is opened. No acknowledgement;
     nothing is ever held.
   - Read from the landed pipelines' evidence through a read-only port of
     the oracle's; whether a pipeline record survives teardown in every
     records mode is checked by that increment's design. Drawn from the
     panel's existing tokens and components, reusing the verdict inset of
     ADR-037 D18; no mockup.
   - *Amended by* :need:`DEC_ADR_043_D5` (ADR-043 rulings 2 to 4, the
     user's, 2026-12-09, as its increment 3 is built): the landings leave
     the overview and the Chain screen for one counted row and a Reviews
     screen that names only the landings worth a look
     (:need:`DEC_ADR_043_D6`); the unseen count, its tile and the "New"
     chip go. Nothing is acknowledged and nothing is held, as before.

.. dec:: Ruling 6: Overturn… records the user's fail before the merge, and files a chore at the head of the queue after it (increment 4)
   :id: DEC_ADR_040_D9
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CMD_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_ORACLE_PANEL

   - Overturn… on a feed verdict: a note of 1 to 280 characters, no passkey
     (it only tightens), audited. The page runs a CLI step on the Mac, as
     the Chain screen's queue actions do; the oracle writes nothing itself.
   - Before the merge: the user's fail on the rule is recorded into that
     session's pipeline; ``guidelines.blocking_verdicts`` holds the landing
     and the session reworks it.
   - After the landing: a chore item "Overturned verdict: <rule> on
     <commit>" with the note and the citations, queued auto at the head of
     that project's queue.

.. dec:: Ruling 10: verdicts propose and the Verdicts-to-sign card are retired (increment 5)
   :id: DEC_ADR_040_D10
   :status: accepted
   :part_of: DEC_ADR_040
   :amends: DEC_ADR_037_D17, DEC_ADR_037_D18, DEC_ADR_037_D19
   :affects: COMP_CLI_SIGNED_VERDICTS, COMP_CMD_GUIDELINES, COMP_ORACLE_PANEL, COMP_DOMAINS_SIGNING

   - ``cli/signed_verdicts``, the verdict flow of ``domains/signing``, the
     card and its routes and their tests go, no shim; BUG_183 is closed
     with them. Ruling 15's after-the-fact review is the only route left.

.. dec:: Plug-ins, rollouts and the conformance contract
   :id: DEC_ADR_040_D11
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_DATA_AGENTS, COMP_CORE_GUIDELINES

   - **Plug-in.** None added: every module touched is host code, and the
     ruling commands sit in the guidelines group. Each increment owes the
     ``empty`` removal run.
   - **Rollouts.** After increment 5, one chore per managed project
     (ruling 11): ``invariant agents install`` and ``invariant guidelines
     render``. A project picks up each increment's paragraph and templates
     on the same two commands. *Amended by ruling 12, the user's:* one
     early rollout, right after increment 1 lands, in the managed project
     where the refusals were seen, the same two commands; its next landing
     under auto mode is the live check :need:`DEC_ADR_040_D1` names. That
     project still takes the full rollout after increment 5 with the
     others.
   - **Model-agnostic.** No gate reads the stamp, the model or the agent;
     ``agents.judge_agent_ran`` asks only that the role ran (ADR-012 D1).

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

.. dec:: ADR-040 increment 1 as built: the paragraph, init's block, --to and --level, the words, the templates
   :id: DEC_ADR_040_I1
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SIGNING, COMP_CMD_GUIDELINES, COMP_CMD_SETUP, COMP_CLI_MAIN, COMP_CLI_SIGNED_VERDICTS, COMP_DATA_AGENTS

   Every item is a *design reading* within D2 to D5.

   - ``core/guidelines``: ``OVERSIGHT`` (the paragraph's three lines) and
     ``OVERSIGHT_ON_SUBMIT`` (its verdicts line, the same object);
     ``render_index_block`` takes ``oversight``, a sequence of lines, empty
     by default.
   - ``core/manifest``: ``guidelines.injection.oversight`` (default
     ``true``) among the injection keys, refused unless a boolean.
   - ``core/rules``: ``oversight_lines`` (the paragraph, or none with the
     switch off) and ``oversight_on_submit`` (its verdicts line, or
     ``None``), the one reading of the switch; ``plan_render`` hands the
     block ``oversight_lines``. The fix lines of ``config.rulings_by_user``
     and ``guidelines.user_rules_ruled`` spell ``loosen ... --level warn``.
     Boy-Scout, in the same file: ``_turn_guidelines`` names the change's
     set again before it reads the pinned ruleset at the change's base.
     BUG_142's fix had dropped the assignment, so every moved pin was
     judged by its digest alone ("no base recorded"), and two of ADR-037
     increment 5's tests failed on the base branch.
   - ``domains/guidelines.GuidelinesDomain.insert_index`` plans the render
     with the block inserted and writes the blocks only; ``cmd_init`` calls
     it after the host install. ``plan_loosen`` takes ``level`` (ruling 12),
     its refusals naming ``--level``.
   - ``domains/signing.pick_signer`` takes ``flag``, the option that named
     the signer, for its refusals: ``--to`` for a ruling, ``--by`` for a
     queue entry's model (``RulingSigning(flag=...)``, which
     ``cli/signed_entries`` sets), so ADR-037 D23's ``--by`` reads as
     before.
   - ``cli/main``: ``_ruler`` resolves the name a ruling records per route
     (D4) before the plan, and with no signer registered on the signing
     route prints the no-terminal refusal itself; ``_write_ruling_edit``
     plans with that name and plans again with the signature's ``who``;
     ``_BY_ON_THE_SIGNING_ROUTE`` is the one ``--by`` refusal, ``loosen``'s
     included; ``loosen`` takes ``--level`` and ``--to``, and
     ``_loosen_level`` refuses the old ``--to warn|off`` naming ``--level``;
     ``_Confirmed`` carries the signer; the waiting line asks; the submit
     output carries the verdicts line; ``init`` calls
     ``_init_guidelines_block`` after the host install and says what it
     wrote (``_init_block_lines``, ``_store_home_closing``).
   - ``cli/signed_verdicts``: ``propose`` reads ``--to``.
   - ``data/agents``: ``compliance-reviewer`` and ``feature-architect`` as
     D5 says; ``.claude/agents`` and ``CLAUDE.md`` rendered again.

.. dec:: ADR-040 increment 2 as built: the judge, its role and gate, the fix kind and its routing
   :id: DEC_ADR_040_I2
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_DATA_AGENTS, COMP_DATA_PROFILES, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_CORE_MACHINES, COMP_CORE_VERDICTS, COMP_CORE_GUIDELINES

   Every item is a *design reading* within D2, D6 and D7.

   - **Where the judge is armed.** The engine's ``agents.roles.judge`` is
     ``[]``: unconfigured, so ``agents.judge_agent_ran`` is N/A and
     ``compliance-reviewer`` judges as before, and a project that has not
     rolled out keeps working as it did. ``agents.library`` gains
     ``guideline-judge``, so ``agents install`` writes the template
     everywhere; installing it arms nothing (``agents.rendered_current``
     names it absent, at warn, until the install). A project arms the judge
     with ``agents.roles.judge: [guideline-judge]``, the value D6 names, at
     any level (its manifest, its store block, or the user's ``defaults:``
     for every project). This repository arms it with this increment. The
     rollout D11 names is therefore three steps: ``invariant agents
     install``, the role set, ``invariant guidelines render``. ``init`` does
     not arm it: ``init`` installs no agents unless asked, and an armed
     judge at ``block`` would hold every landing of a new project on a
     template it never installed.
   - ``core/rules``: ``GATED_ROLES["judge"]`` is ``agents.judge_agent_ran``,
     so ``agents.gated_dispatch_has_pipeline`` warns for the judge too. The
     gate is N/A where no agent is configured for the role, and where no
     guidelines ruleset is configured, since no verdict is then owed and
     the reviewer marks the checklist by hand. ``judge_configured`` is the
     one reading of "a judge role is configured", which the gate and
     ``oversight_lines`` share.
   - ``core/machines``: ``AGENT_ROLE_GATES["review"]`` puts
     ``agents.judge_agent_ran`` on the landing entry of every machine with a
     ``review``-role state, the only states a verdict is accepted in.
   - ``data/profiles``: ``agents.judge_agent_ran`` is ``warn`` in ``loose``
     and ``block`` in ``standard`` and ``strict`` (ruling 3). It is not the
     heuristic the design and review gates are: where a judge is armed, the
     project has said the judge always runs.
   - ``core/verdicts``: ``ACCEPTING_ROLES`` is ``review`` and ``judge`` (DN-2
     widened); ``_role_problems`` accepts a state carrying either and names
     both. No check reads who submitted (ADR-012 D1 item 2). ``core/guidelines``'
     ``ROLE_PHASES`` gives a ``judge``-role state the review phases, so a
     project machine with such a state selects the rules a judge owes.
   - ``core/guidelines``: the ``fix`` key (``FIX_KINDS``: ``design``,
     ``local``), optional on a rule in version 2 and 3, refused naming both
     values; ``Guideline.fix`` holds what the ruleset declared and
     ``Guideline.fix_kind`` the answer, the family default
     (``DESIGN_FAMILIES``: ``layers``, ``solid``, ``patterns``, ``docs``,
     ``plugins``; the family is the id's text before its first dot) where
     none is declared. The rule writer prints ``- Fix: design`` or ``- Fix:
     local`` for every rule, so ``guidelines show`` and the checklist page
     carry it. Changing an ``owner: user`` rule's fix from ``design`` to
     ``local`` is a loosening ``guidelines.user_rules_ruled`` holds until
     the user rules it.
   - ``core/guidelines.OVERSIGHT``: the verdicts line (``OVERSIGHT[1]``, the
     verdicts part under the constant's one-line-per-part rule) ends with
     ``OVERSIGHT_JUDGED``, "The agent that records verdicts does not land
     the change." It is said only where it is true: ``oversight(judged)``
     leaves it out where no judge role is configured, so ruling 8's "always
     true" holds in a project that has not rolled out, and the block and
     ``verdicts submit``'s line carry it once the role is set (the block
     then reads ``stale`` until ``guidelines render``).
   - ``data/agents``: ``guideline-judge`` (tier ``deep``, read and shell)
     judges every owed judgement rule, submits, changes no file, and reports
     each fail with its fix kind, flagging ADR-worthy findings and ``owner:
     user`` rules. ``compliance-reviewer`` asks ``invariant config show``
     at run time whether ``agents.roles.judge`` names an agent: a template
     is rendered once per project while the role may be set at any level
     afterwards, so a render-time condition would go stale where nothing
     sees it. Where one is named and a ruleset is configured it records no
     verdict, fixes local fails and hands back ``VERDICT: REJUDGE``, or
     returns design fails to the build state and hands back ``VERDICT:
     DESIGN-FIX``; elsewhere it judges as before. The three templates and
     their parent instructions carry D7's loop: judge, lander, and on a
     design fail architect, judge, lander; the parent dispatches, no
     subagent dispatches another.
   - **Plug-ins.** None added or touched: every module is host code
     (D11), and the change owes the ``empty`` removal run.

.. dec:: ADR-040 increment 3 as built: the Recent reviews feed, read-only
   :id: DEC_ADR_040_I3
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_ORACLE_REVIEWS, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_SIGNING, COMP_DOMAINS_PIPELINE, COMP_CORE_MANIFEST, COMP_CLI_MAIN

   Every item is a *design reading* within D8 and ruling 7.

   - **The record survives teardown, in every records mode** (D8's open
     check). ``records.*`` places a project's committed records (``repo``,
     ``store``, ``local``; an in-repo project's data store, ADR-035 D4) and
     never its runtime state: ``pipelines/<id>.json`` lives under
     ``Manifest.state_root``, the repository's git common directory unless
     ``paths.state`` or ``INVARIANT_STATE_ROOT`` says otherwise, whatever the
     records say. ``session teardown`` removes the worktree, the branch and
     the registry entry, and nothing under ``pipelines/``.
     ``tests/test_adr_040_pipeline_survives_teardown.py`` proves it in each
     mode: every record in the repository, the wiring ``local``, the queue in
     a data store, and a store home. The one placement that loses a record is
     not a records mode: a relative ``paths.state`` read from a linked
     worktree resolves inside that worktree, "a state root per checkout"
     (:doc:`state model </architecture/state_model>`), where a session's
     state was never shared to begin with. The feed reads each registered
     project's state root from the root the index holds, its main checkout.
   - **The landed commit.** An in-repo session recorded no commit: ADR-014
     D6 writes ``landing.repo`` for a store project only. ``session merge``
     now writes it into the session's pipeline once the merge is verified:
     ``PipelineDomain.record_landed`` sets ``evidence["landed"]`` to
     ``{commit, at}`` on the current pipeline, under the record's lock, the
     base's commit after the merge. A record that cannot be written costs the
     merge nothing: it is said in the merge's output. The feed reads the commit
     there, else a store project's ``landing.repo``, else says it was not
     recorded (a landing made before this increment).
   - **The port.** ``oracle/reviews`` holds ``Reviews``, the read-only port
     the page reads through (``read`` for every state read, ``verdicts`` for
     one landing's), and ``ReviewReader``, its implementation over each
     registered project's state root through an ``InertStore``, which the CLI
     composes and hands the page (``_oracle_review_reader``). A landing is a
     session whose history reached ``merged``; its verdicts are every
     pipeline's of the record, the completed ones first, in the order
     recorded. Its time is ``landed.at``, else the pipeline's ``finished``,
     else the session's heartbeat. Only a session file written inside the
     window is opened, each parsed once per change (its path and modification
     time), and a project's state root and window are found again once a
     minute. ``verdict_view`` is one verdict as an inset shows it (rule,
     status, evidence lines, note, what was read, judged-by), shared with the
     verdict card of ADR-037 D18 so the two cannot word a verdict apart.
     ``Reviews`` is a port of the Repository pattern
     (``patterns.rst#enterprise.repository``), implemented by
     ``ReviewReader`` and injected by the composition root
     (``patterns.rst#enterprise.dependency-injection``).
   - **The window.** ``oracle.reviews.days``, a manifest key, default 14, a
     whole number of at least 1, refused otherwise. It resolves through the
     levels as ``oracle.chain`` does (the user's ``defaults:``, the store,
     the repository), so each project's window is its own.
   - **The cards.** ``oracle/panel.reviews_view`` words the read: one card
     per landing, newest first, the project as the kicker with the landing's
     age, the session's name as the title, and a line with the commit (12
     characters) and the verdicts' count and fails. Opened, the card reads
     ``GET /api/review?id=<landing>`` and draws one inset per verdict, the
     verdict card's inset (``verdictInset``): "<rule> · <status>", the
     evidence lines in monospace, the note, "Read: …", and "Judged by <agent>
     on <model>" from the host's stamp. The overview's Recent reviews section
     follows Projects; each project's Chain screen shows its own cards after
     its Queue.
   - **The unseen count.** A fifth summary tile, "Reviews", while the server
     reads reviews (four tiles, as before, when it does not). Its count is
     the cards this browser has not opened: the page keeps the opened
     landings in its own storage, so nothing is written on the Mac, nothing
     is acknowledged and nothing is held. The panel gives the tile its cards'
     ids (``unseen``), and the strip counts the unseen ones for any tile that
     carries them; the Leftovers tile names the screen it opens (``opens``).
     The strip tests no tile's id, so a tile added later draws with no new
     branch (``solid.open-closed``). An unseen card carries a "New"
     chip. The strip keeps its geometry with five tiles: the tile's side
     padding narrows to 6 px and a label does not wrap.
   - **Failed reads.** A reader that raises gives the view ``reviews.error``,
     said in the section, and the rest of the page draws as before; a
     project whose state cannot be read is named with the reason. A verdict
     read that fails is a problem inset in the card, and the next opening
     reads again. The page keeps refreshing as it does.
   - **Plug-ins.** None added: every module is host code (D11), and the
     change owes the ``empty`` removal run.

.. dec:: ADR-040 increment 4 as built: Overturn… before the merge and after it, the command, the feed's action, the sentence
   :id: DEC_ADR_040_I4
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CMD_GUIDELINES, COMP_DOMAINS_OVERTURN, COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_ORACLE_REVIEWS, COMP_ORACLE_REVIEWACTIONS, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_WEB, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CLI_MAIN, COMP_DATA_AGENTS

   Every item is a *design reading* within D9, D2 and ruling 6, except
   four the user ruled on 2026-12-09, answering this increment's interview:
   the follow-up is an ``idea`` (ruling 6's "chore item": the backlog has
   no chore type); the page's Overturn… takes the after-landing route
   only, the before-the-merge route staying the command's; the user's fail
   is superseded by the next verdict on the rule (*amended by* :ref:`ruling
   13 <adr-040-ruling-13>`: only by a pass or N/A on a change that differs);
   and a pipeline committed but not yet merged is refused, "overturn it once
   it has landed".

   - **The command.** ``invariant guidelines verdicts overturn <session>
     <rule> --note <text> [--json]``, run in the project: the project is
     the one the working directory resolves, as a Chain screen action runs
     in its project's main checkout, so the page reaches every managed
     project and a person at a terminal runs it there. The session is named
     by its id and read from the project's state root, a torn-down one
     included. The note is one line of 1 to 280 characters after its ends
     are trimmed (ruling 6, not ``guidelines.verdicts.note_max_chars``), and
     the privacy scan finds nothing in it, whatever ``privacy.scope`` says.
     No passkey: it only tightens.
   - **Which verdict.** The latest recorded on the rule in that session,
     the one the change stood on: before the merge, the running pipeline's;
     after it, every pipeline's of the session, the completed first, in the
     order recorded (the feed's order). Refused, exit 1, nothing written:
     no verdict on the rule; a latest that is a ``fail`` already ("it only
     tightens"); a latest that is the user's overturn already.
   - **Before the merge** (the session's history never reached ``merged``,
     and it is neither ``abandoned`` nor ``torn_down``): the user's fail is
     appended to the running pipeline's ``evidence["verdicts"]`` through
     ``PipelineDomain.record_verdicts``, in the state the pipeline is in:
     the overturned verdict's citations (with their blobs), tests and
     ``ruleset``, ``status: fail``, the user's note, ``surface: cli``, and
     ``overturned``, the status it overturned, an engine-only key a
     submission may not carry. A pipeline in a terminal state (committed,
     waiting only for its merge) or none is refused, "overturn it once it
     has landed"; a session that ended without a merge is refused, "it
     never landed".
   - **It holds the landing.** ``core/verdicts``: a rule whose latest record
     carries ``overturned`` stands ``overturned`` (``OVERTURNED``), a fail
     at any severity, read without the predicates' re-check and set aside
     by no engine N/A, since it is the user's word and not an agent's
     judgement. The standing carries what follows as data, set where the
     standing is read (``_standing_of``), so no caller tests its kind
     (``solid.open-closed``): ``holds_any_severity``, true for an overturned
     rule, and ``fix``, its own fix line naming the note and the rework
     routed by the rule's fix kind. ``guidelines.blocking_verdicts`` counts
     a rule at ``blocker`` or one whose standing ``holds_any_severity``, so
     the user's fail holds the landing at ``warn`` as at ``blocker``; its
     message names the guidelines that hold the landing, not their
     severity, and both it and ``guidelines.verdicts_complete`` give a
     standing's own ``fix`` where it has one, the default fix otherwise. The
     session reworks the change, routed by the rule's fix kind (D7), and the
     judge judges the rule again.
     *Amended 2026-12-22 for BUG_203 by* :need:`DEC_ADR_040_B203`, twice.
     This item said the overturn "is superseded by the next verdict recorded
     on the rule", as every verdict is: by :ref:`ruling 13
     <adr-040-ruling-13>` only a pass or N/A on a change that differs from
     what was overturned answers it. And it ended "A live grant passes it as
     it passes any failure", a design reading that let a session pass the
     user's word with a grant of its own: a grant passes an overturned rule
     only where the user gave it over that overturn.
   - **After the landing:** an ``idea`` item, since the backlog's item types
     are ``idea`` and ``bug`` and an overturned verdict owes no
     reproduction, titled "Overturned verdict: <rule> on <commit>" (the
     landed commit's first 12 characters, else "on session <id>" for a
     landing made before the commit was recorded), its body the note, the
     overturned verdict's status and evidence lines, and the session (who
     judged it is the feed's to show: ``core/verdicts`` reads no acting
     agent);
     then a queue entry naming it, auto, at position 1, added by ``user``,
     its brief one line naming the rule, the commit, the note and the fix
     kind's route. Refused, exit 1, nothing written, where an open item of
     that title exists: overturned already, named. The item and the entry
     are written through ``domains/workitem`` and ``domains/queue`` with the
     committers the CLI injects, as ``item new`` and ``queue add`` are.
   - **Audited.** Each route leaves its record where it acts: the user's
     fail in the pipeline's evidence, with ``overturned``; the item and the
     queue entry, each committed as a backlog and a queue write are. A run
     from the page is also the actions log's start and done lines, as every
     page action is.
   - **The domain.** ``domains/overturn.OverturnDomain`` decides the route
     and writes through the pipeline domain and the ``FollowUp`` port it
     owns (``filed``, ``file``, ``queue``); the CLI's ``BacklogFollowUp``
     implements it over the work-item and queue domains, a Facade
     (``patterns.rst#gof.facade``) injected by the composition root
     (``patterns.rst#enterprise.dependency-injection``). ``Overturned`` is
     its answer, a value (``patterns.rst#domain.value-object``).
   - **The page.** In an opened review card, the latest verdict of each rule
     whose status is ``pass`` or ``na`` carries "Overturn…" where the page
     may act. It opens a field under the verdict ("Why, for the session",
     1 to 280 characters) with an "Overturn…" pill, which opens the confirm
     sheet: ``GET /api/confirm?row=<key>&note=<text>``, the key
     ``<project>|review:overturn:<session>:<rule>``. The server reads the
     landing again through the ``Reviews`` port the CLI hands
     ``RemoteActions``, derives the step itself (``oracle/reviewactions``:
     ``invariant guidelines verdicts overturn <session> <rule> --note
     <text>`` in the project's root) and binds the note with it in the
     nonce; ``POST /api/act`` carries the key and the nonce only, and a step
     derived differently at the press is not run. One overturn per landing
     at a time. The oracle writes nothing itself. The feed shows landings
     only (ruling 7), so the page's overturn takes the after-landing route;
     the before-the-merge route is the command's, for a session still in
     flight.
   - **The words.** An overturn record's inset reads "Overturned by the
     user" in place of its judged-by line (``verdict_view``'s ``by``). The
     command's confirm and deed words are one more row of ``panel``'s step
     table: ``("guidelines", "verdicts", "overturn")`` in ``_COMMANDS``,
     keyed ``overturn`` in ``_STEPS``, so ``step_words`` maps it as it maps
     every other command.
   - **The sentence** (D2): ``core/guidelines.OVERSIGHT_OVERTURN``, "The
     user sees every recorded verdict on the oracle page afterwards and may
     overturn any; an overturn reopens the work.", ends the verdicts line in
     every project, after the judged sentence where it is said; the block,
     ``verdicts submit``'s line and the agents' briefs carry it on their
     next render.
   - **Plug-ins.** None added: every module is host code (D11), and the
     change owes the ``empty`` removal run.

.. dec:: BUG_203: an overturn stands until the change differs and the rule passes again, and no override of the session's own passes it
   :id: DEC_ADR_040_B203
   :status: accepted
   :part_of: DEC_ADR_040
   :amends: DEC_ADR_040_I4, DEC_ADR_012_D5, DEC_ADR_032_D7
   :affects: COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_GIT, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_OVERTURN, COMP_CLI_MAIN, COMP_CMD_RULES, COMP_CMD_GUIDELINES, COMP_DATA_AGENTS

   BUG_203. An overturn reopens the work (ruling 6), but the gate let a live
   grant pass an ``overturned`` standing as it passes any failure, and on a
   rule the project owns a session grants itself that override, unsigned. So
   the user's fail could be landed over with nothing reworked. The user
   ruled it a hole to be fixed (:ref:`ADR-044 ruling 10
   <adr-044-ruling-10>`). An agent's fail is a judgement an override may
   pass; the user's overturn is the user's word, and only the user's later
   word or a new judgement answers it.

   *The user's rulings it is built to:* rulings 6 and :ref:`13
   <adr-040-ruling-13>` here; ruling 10 of ADR-044, and
   :need:`DEC_ADR_044_D4`, which offers no ``once`` for an overturned
   judgement "on a rule the project owns". The rest is *design reading*.

   *What clears an overturn (ruling 13).*

   - **A pass or N/A on a change that differs.** Both halves, and nothing
     else. A fail the session records is kept as any verdict is, and the
     overturn stands under it, so it opens no override.
   - **"The change" is every file the change touches, by content:** each path
     that differs from the merge base, or that git does not track yet, with
     its content, its executable bit, or that it is gone
     (``core/git.change_digest``, the paths ``changed_lines`` answers with).
     The whole change, not the cited files and not only the files the rule
     applies to, because rework may land anywhere: a test that was missing is
     a new file the rule does not name, and a verdict resting on tests, or an
     N/A, cites no file at all. A cited file deleted is a difference; where
     no file of the change meets the rule any more, no verdict is owed and
     nothing is held.
   - **Content alone counts.** A commit, a squash or a rebase that leaves
     every such file as it was is the same change; so is an edit made and
     then reverted. ``tree_signature`` was weighed and not used: it names the
     commit, so a commit would have cleared an overturn. An edit to a file
     outside the change makes that file part of the change, as every gate
     reads it. The session's declared file set does not count: declaring a
     file edits nothing.
   - **Recorded by the engine, never claimed.** A verdict's record gains
     ``change``, the digest of the change it was judged over, and so does the
     user's fail, the change as it stood when the user overturned. Cited
     blobs were weighed first and cannot carry this: they cover the cited
     files only. A submission naming ``change`` is refused, as one naming
     ``state`` is.
   - **What was overturned** is the change the overturned verdict was judged
     over and the change as it stood at the overturn, for every overturn on
     the rule in the session. Going back to any of them is the change the
     user overturned again, so the overturn stands again, whatever pass was
     recorded in between.
   - **Refused at the door, and read again at the gate.** A pass or N/A on an
     overturned rule over a change that does not differ is refused at
     submission, a seventh predicate, ``P7``, naming the note and the rework,
     with nothing written. The gate does not trust that: it reads the
     recorded ``change`` and the change now (``overturn_in_force``), so a
     record that reached the evidence another way clears nothing.
   - **A new pipeline does not drop it.** The reading runs over the session's
     pipelines in order (``RuleContext.earlier_pipelines``, handed in with
     the running one). It starts afresh after a pipeline that reached its
     landing (``evidence["guidelines_landings"]``): there the overturn was
     answered by the rework, or by the user's own word over it, a grant or a
     forced advance. An abandoned pipeline answered nothing.
   - **Unknown is not different.** A change git cannot read, or a verdict
     recorded with no ``change``, clears nothing. An overturn that carries
     none, one an older invariant recorded or one made while the change could
     not be read, says nothing to compare with, so no verdict clears it; the
     way out is the user's, who may overturn that rule again, which records
     the change as it then stands. Every other second overturn is refused as
     before.
   - *Limit.* The engine sees that the change differs, not that it is better.
     A trivial edit satisfies it, and so does a rebase that brings another's
     edit into a file the change touches. The change is measured from the
     session's base, as in every gate, so work committed straight onto the
     base is in no change any more. What stays is the judge, and the
     user, who sees the new verdict on the Reviews screen and may overturn it.

   *What an override may do.*

   - **A rule the project owns: refused.** ``invariant override <rule>`` is
     refused while the user's overturn stands on the rule, at any severity,
     with nothing written and no signing request filed. The refusal is ``core/rules.guideline_override_refusal``'s,
     the one place that says why a guideline takes no override, so ADR-044
     increment 1 asks it and holds no copy. It names the overturn's note,
     the rework by the rule's fix kind, and the verdict to record then.
     Once the overturn is answered, an override is granted as on any verdict.
   - **A rule the user owns: the user may still pass it.** Its override is
     the user's own ruling already, at a terminal or signed
     (:need:`DEC_ADR_032_D7`, :need:`DEC_ADR_037_D4`), so one given after the
     overturn is the user's later word. What the user confirms or signs names
     the overturn and its note, and the grant records it.
   - **A grant given before the overturn passes nothing.** Refusing the
     command is not enough: a grant can be held when the user overturns. So
     the gate decides by what the grant was given over. A grant carries
     ``over``, naming the overturn the user was shown when it was given, and
     an ``overturned`` standing is passed only by a grant whose ``over``
     names that very overturn. Every other grant, one recorded by an older
     invariant included, is named as unused with the reason, and it stays
     held until ``--clear``, as any unused grant does.
   - **How an overturn is named.** By the start of the pipeline that holds it
     and the place of the user's fail in ``evidence["verdicts"]``, which is
     append-only and ordered by position. No clock time is compared: a
     verdict record carries none, and two clocks would decide a race. An
     overturn recorded while the user was being asked is not the one the
     grant names, so the grant does not pass it. The next overturn on the
     same rule is another place, and the name holds across a new pipeline,
     so the user's grant does too.
   - **What is said.** The gates' fix lines give an overturned rule its own
     rework line, which says that a pass on the same change is refused and a
     fail clears nothing, and no ``invariant override`` line. The judge's
     template names the standing ``overturned`` among those it judges, and the
     lander's routes it as the user's fail, by the rule's kind of fix. ``guidelines verdicts
     show`` and the gate name the unused grant and why; ``session status``
     says of it that it passes nothing, in place of what it would pass;
     ``pipeline ack``'s refusal says an overturned verdict is reworked first.
   - **The behaviour is data on the standing** (``solid.open-closed``).
     ``Standing.refuses_grant`` holds why a grant not given over it passes it
     nothing, empty for every other standing. ``_standing_of`` sets it where
     it sets ``holds_any_severity`` and ``fix``; ``standing_of``,
     ``unused_grants`` and the fix lines read it and test no kind.
   - **Who owns what.** ``core/verdicts``: ``overturn_in_force``, the one
     reading of whether the user's overturn stands on a rule, answering an
     ``Overturn`` (its note, its name, the changes overturned, its fix line),
     a value (``patterns.rst#domain.value-object``), and P7, which asks it.
     ``core/git``: ``change_digest``. ``core/rules``: ``session_change``, that
     digest for a session's tree; ``user_overturn``, the reading over the
     session's pipelines and the change now, handed to ``core/verdicts`` in
     ``Facts``; ``grants_over_overturn``, the held grants given over the
     overturn that stands; the refusal. ``domains/pipeline`` hands the
     earlier pipelines in and answers ``change_of`` and ``overturn_of`` for
     ``domains/overturn``, which records the change with the user's fail. ``domains/session.grant_override`` records ``over``
     and hands the refusal the running pipeline, which it did not see before.
     ``cli/main`` reads the overturn before it asks the user, so the grant
     names what the user was shown.
   - **Not decided here.** Nothing is left open: whether a bare re-judgement
     counts, which this record first left to the user, is ruling 13.
   - **Plug-ins.** None added: every module is host code (D11), and the
     change owes the ``empty`` removal run.
   - **Tests.** ``tests/test_bug_203_repro.py``, unchanged with its marker
     removed, ``tests/test_bug_203_override_of_an_overturn.py`` and
     ``tests/test_bug_203_what_clears_an_overturn.py``;
     ``tests/test_adr_040_overturn.py``'s ``test_a_grant_passes_it_as_any_failure``,
     which held the amended sentence, is replaced by its opposite.

.. dec:: ADR-040 increment 5 as built: verdicts propose, the verdict request and its card retired, no shim
   :id: DEC_ADR_040_I5
   :status: accepted
   :part_of: DEC_ADR_040
   :affects: COMP_CLI_SIGNED_VERDICTS, COMP_CLI_MAIN, COMP_CMD_GUIDELINES, COMP_DOMAINS_SIGNING, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_VERDICTS, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_REVIEWS

   Ruling 10 (:need:`DEC_ADR_040_D10`), the user's; what counts as "the
   verdict flow" and what stays are *design readings*. The flow is the
   whole of what :need:`DEC_ADR_037_D19` gave each owner for the verdict
   request, so each owner loses its part and nothing is left for a caller
   that no longer exists. No alias, no deprecation, no shim.

   - **The command.** ``cli/signed_verdicts`` is deleted, and ``cli/main``
     loses ``guidelines verdicts propose``'s parser entry and its delegate.
     The ``verdicts`` group keeps ``submit``, ``overturn`` and ``show``.
     BUG_183 is closed with it: the parser walk of
     ``tests/test_idea_042_session_id_arg.py`` finds no command carrying the
     shared ``--id`` that resolves no session.
   - **``domains/signing``.** ``VerdictSigning``, its port ``VerdictDesk``,
     its outcomes ``Decided`` and ``Returned``, ``RETURNED`` and
     ``PlanChanged`` go. ``RulingSigning``, ``Waiting``, ``Declined``,
     ``pick_signer``, ``SignerEnrolment``, ``SignerApproval`` and
     ``revocable`` stay: the rulings, the queue entry's model
     (``cli/signed_entries``) and a Fable entry still sign through them.
   - **``domains/guidelines``.** ``propose_verdicts``, ``record_signed``,
     ``VerdictProposal`` and the ``read`` checks (``READ_MAX_ITEMS``,
     ``READ_MAX_CHARS``, ``_read_problems``) go; ``submit_verdicts`` is
     unchanged. **``domains/pipeline``**: ``record_verdicts`` loses
     ``signatures``, which only ``record_signed`` passed.
   - **``core/signing``.** ``VERDICTS``, ``RULING``, ``kept_digest``,
     ``VerdictDecision``, a request's ``kind``, ``rules`` and
     ``challenge(kept)``, and a record's ``kept``, ``rejected`` and
     ``signed_digest`` go: every request is a ruling's, its challenge is
     over the plan's digest, and ``verify_record`` verifies over the
     record's digest. **``core/signingstore``**: ``file(kind=)``,
     ``put_signature(kept=)``, ``reject``, ``rejections``, ``send_back``
     and ``decision`` go, and ``decline`` no longer asks a request's kind.
   - **The page.** ``oracle/signing`` loses the verdict request's view,
     ``reject``, ``send_back`` and the kept challenge in ``sign``;
     ``oracle/web`` loses ``POST /api/signing/reject`` and ``POST
     /api/signing/return``, which now answer as any unknown path does;
     ``oracle/webpage`` loses ``verdictCard`` and its handlers, and
     ``oracle/panel`` its twelve words. ``verdictInset`` stays: the Recent
     reviews feed draws each verdict in it, and ``oracle/reviews``'
     ``verdict_view`` is now its one wording.
   - **What stays, read only** (*design reading*). Evidence is append-only,
     so a verdict the retired command recorded keeps its ``signed`` key and
     a pipeline keeps its ``evidence["signatures"]``. ``signed`` stays among
     ``core/verdicts``' engine-only keys, so a submission naming it is still
     refused and the gate's re-check still drops it; ``VerdictRecord`` no
     longer carries the field, since nothing writes it. Nothing reads
     ``evidence["signatures"]``.
   - **Data already on the Mac.** A request file in ``<home>/signing/``
     still carrying ``kind`` reads as before, the key ignored; no verdict
     request is open (each expired after its 24 hours), and an expired
     request is never shown, signed or declined, so nothing is migrated.
     ``signing/rejections/`` is left as written and read by nothing; the
     signing home is the user's live data, which the change does not touch.
   - **Tests.** The pin's tests of ADR-037 increment 5 (ruling 11, D16),
     which stay, move with the shared fixtures to
     ``tests/test_adr_037_pin_judgement.py``; the verdict request's tests
     are deleted with ``tests/test_adr_037_signed_verdicts.py``, and
     ``tests/test_idea_084_decline.py`` drops its verdict cases.
     ``tests/test_adr_040_retired_verdict_request.py`` proves the command,
     the routes, the module and the words gone, and an old request file
     still read.
   - **Plug-ins.** None added: every module is host code (D11), and the
     change owes the ``empty`` removal run.

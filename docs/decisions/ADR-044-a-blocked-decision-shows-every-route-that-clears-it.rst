.. _adr-044:

ADR-044 — A blocked decision shows every route that clears it, with what each does, records and costs
=====================================================================================================

.. dec:: A blocked decision shows every route that clears it, with what each does, records and costs
   :id: DEC_ADR_044
   :status: accepted
   :amends: DEC_ADR_012_D4, DEC_ADR_021_D7, DEC_ADR_032_D7, DEC_ADR_037_D21, DEC_ADR_037_D30, DEC_ADR_037_D31, DEC_ADR_037_D33, DEC_ADR_041_D13, DEC_ADR_043_D4
   :affects: COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_GUIDELINES, COMP_ORACLE_GATES, COMP_ORACLE_SIGNING, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CMD_RULES, COMP_CMD_GUIDELINES, COMP_CMD_PIPELINE, COMP_DATA_AGENTS

   - **Status:** Accepted (2026-12-22, :ref:`ruling 8 <adr-044-ruling-8>`).
     Rulings 1 to 10 are the user's, given that day in session f99d7a6d
     (queue entry Q308), each picked from concrete options: 1 to 6 in the
     interview before the record was written, 7 to 10 answering the record
     and its mockup. Decisions marked *design reading* fill in what the
     rulings left open; the user may overrule any of them. No question is
     open. Nothing is built by the session that writes this record: its six
     increments are queued, each a session of its own.
   - **Date:** 2026-12-22
   - **Backlog:** IDEA_096 (high, T2). It takes in IDEA_086 (a signed
     route for a forced advance) as its last increment, by
     :ref:`ruling 5 <adr-044-ruling-5>`.
   - **Amends:** :need:`DEC_ADR_021_D7`: ``rules loosen`` takes the signed
     route as well as the terminal (:ref:`ruling 9 <adr-044-ruling-9>`).
     :need:`DEC_ADR_012_D4` and :need:`DEC_ADR_032_D7`: a gate's fix lines
     say only how the cause is fixed, and the ways past a finding come
     from one description. :need:`DEC_ADR_037_D21`: a forced advance gets its signed route. :need:`DEC_ADR_037_D30`,
     :need:`DEC_ADR_037_D31` and :need:`DEC_ADR_037_D33`: a decline may
     name the route the user wants instead. :need:`DEC_ADR_041_D13`: the
     fix lines it lists come from the description too.
     :need:`DEC_ADR_043_D4`: the signature screen gains the other routes,
     and a ruling's title and "What it does" come from the description and
     no longer from the panel's table. A note on each names this record.
   - **Related:** ADR-012 ruling 4 (the override), ADR-021 (loosening a
     built-in), ADR-029 (writing to a session), ADR-038 and ADR-043 ruling
     12 (a stuck session's card), ADR-040 (oversight after the fact).

Context
-------

When a check stops the work, the user is offered several ways past it and
nothing says which is the right call. On 2026-12-22 the user was shown a
table of the routes with their record, pros and cons, found it useful, and
asked that invariant present that analysis itself whenever a decision is put
to them (IDEA_096).

What the code says today, read for this record:

- **The routes are worded in many places, and the places disagree.** Fix
  lines naming a route are written by hand in ``core/rules`` (the
  mechanical findings, the verdicts, the ruled changes, the docs gates, the
  privacy gate, the forbidden-model check), ``core/verdicts``,
  ``core/manifest``, ``core/rulings``, ``domains/guidelines`` and
  ``domains/pipeline``, and the page holds its own wording per command
  (``oracle/panel``'s ``_RULINGS``).
- **Some leave a working route out.** ``guidelines.blocking_verdicts``
  passes a rule an override names, and neither its fix lines nor ``pipeline
  ack``'s refusal says so.
- **Some name a route that cannot work.** ``privacy.clean``, asked at a
  pipeline step, advises ``invariant override privacy.clean`` where a file
  cannot be read. No pipeline step ever spends an override naming a check;
  only a hook and the whole-suite question do. The grant would be held and
  do nothing.
- **Some tell the reader to go round the check.** ``docs.updated`` prints a
  ``--force`` line with its reason already written. The reader is an agent,
  and a forced advance is the user's.
- **None says what follows.** Whether a passed finding comes back depends
  on how the rule is checked, and no surface says it. The user found it out
  for one kind of rule only because an agent worked it out by hand
  (:ref:`ADR-041 ruling 21 <adr-041-ruling-21>`).

Rulings
-------

All ten are the user's, of 2026-12-22.

.. _adr-044-ruling-1:

**Ruling 1 — coverage.** Every blocking gate shows its routes, the
guidelines and the engine's own gates alike, from one shared description.
Each gate shows only the routes that really work for it. It may split into
increments, with the guidelines first. Not chosen: the guidelines only; only
what the user signs.

.. _adr-044-ruling-2:

**Ruling 2 — the consequence specific to a rule.** The engine derives it
from how the rule is checked, so it is always there. A rule in the ruleset
may add one optional sentence, which the user signs like any change to a
rule they own. Not chosen: derived only; written on each rule.

.. _adr-044-ruling-3:

**Ruling 3 — the recommended mark.** Fixing the cause always carries the
mark. Every other route carries one line saying when it is the right call.
The engine never recommends a way round a rule. Not chosen: the asking agent
picks; no mark.

.. _adr-044-ruling-4:

**Ruling 4 — the signing request.** Its screen shows the other routes too,
each with a button that asks for that one instead. The button declines this
request and tells the waiting agent which route the user wants; for a route
the user must sign, the agent then files a new request. It builds on the
existing Decline, and nothing is signed that was not shown. Not chosen: read
only; one request carrying every route.

.. _adr-044-ruling-5:

**Ruling 5 — the forced advance.** IDEA_086 folds into this record as its
own increment, built after the routes. Until then the route says it is only
at the Mac and gives the line. An agent still never forces anything without
the user's signature. Not chosen: keep it separate; never sign one.

.. _adr-044-ruling-6:

**Ruling 6 — a stuck session.** A session stuck on a gate with no signing
request: its card names what blocks it in plain words, and its detail screen
lists the routes. Tapping one sends the choice to the session as a reply,
and the agent carries it out or files the signing request. Not chosen: read
only; signing requests only.

.. _adr-044-ruling-7:

**Ruling 7 — the mockup.** Approved as the basis of the signature screen and
of the stuck session's screen, with "Other ways to settle this" after the
Sign and Decline buttons. Two readings were put to the user with it and
stand: the permanent sentence is always on the screen itself, in a block in
the attention colour, and the list of ways is not folded past three. Not
chosen: the ways before the buttons; changes first.

.. _adr-044-ruling-8:

**Ruling 8 — acceptance.** The record is accepted and all six increments are
queued as ``auto``, each waiting for the ones it needs. IDEA_086 is folded
into increment 6. Not chosen: queue increments 1 to 3 only; leave the record
proposed.

.. _adr-044-ruling-9:

**Ruling 9 — lowering a check.** ``rules loosen`` takes the same signed
route as the forced advance, in increment 6. This amends
:need:`DEC_ADR_021_D7`. Not chosen: only at the Mac; a later item.

.. _adr-044-ruling-10:

**Ruling 10 — the overturn hole.** A session can grant itself an override
over a judgement the user overturned ("Found while reading" below). It is
filed as a bug and fixed ahead of increment 1. The missing reason of a
forced merge is filed on the backlog beside it. Not chosen: file both with
no hurry; leave it as it is.

Standing, from earlier rulings: configurable and generic, neutral of host
and model; a mockup before any oracle surface; no hand edit of the ruleset.

The flow
--------

.. mermaid::

   flowchart TD
       G[A check stops the work] --> C["core/blocked: what stopped, under which rule"]
       C --> R["core/routes: the routes open here,<br/>the ones not offered and why,<br/>what follows if it is let through"]
       R --> T[The command's answer: text and --json]
       R --> S[A signing request, beside what is signed]
       R --> D[A stuck session's detail screen]
       T --> A{The agent can fix it?}
       A -- yes --> F[Fix the cause, recommended]
       A -- no, and one ruling is needed --> S
       S --> P{The user}
       P -- signs --> W[The ruling is written, the work goes on]
       P -- declines --> N[Nothing is written, the agent reads the note]
       P -- asks for another route --> O[This request is declined, naming the route]
       D -- picks a route --> M[A reply to the session naming the route]
       O --> A2{Does the route need a signature?}
       M --> A2
       A2 -- yes --> S
       A2 -- no --> X[The agent does it]

Decisions
---------

- :need:`D1 <DEC_ADR_044_D1>`: Ruling 1: a route is declared once, in core/routes, and every surface draws what it answers
- :need:`D2 <DEC_ADR_044_D2>`: The routes, in the words the user reads
- :need:`D3 <DEC_ADR_044_D3>`: Ruling 2: what follows a pass is derived from how the rule is checked, and always shown
- :need:`D4 <DEC_ADR_044_D4>`: Which routes a case has, who refuses one, and how the reason is shown
- :need:`D5 <DEC_ADR_044_D5>`: Ruling 2: a rule may add one sentence of its own, which the user signs
- :need:`D6 <DEC_ADR_044_D6>`: The command's answer: fix lines say how to fix, then the routes, in text and in --json
- :need:`D7 <DEC_ADR_044_D7>`: The routes travel beside what is signed, never inside it
- :need:`D8 <DEC_ADR_044_D8>`: Ruling 4: the signature screen shows the other routes, and asking for one declines this request with its name
- :need:`D9 <DEC_ADR_044_D9>`: Ruling 6: a stuck session's card names what stops it, and its detail screen offers the routes as a reply
- :need:`D10 <DEC_ADR_044_D10>`: Rulings 5 and 9: a forced advance is signed on the page, over exactly the checks it was shown to pass, and so is lowering a check
- :need:`D11 <DEC_ADR_044_D11>`: No configuration key is added
- :need:`D12 <DEC_ADR_044_D12>`: Owners: core/routes declares and derives, core/blocked reads the case, the surfaces draw
- :need:`I1 <DEC_ADR_044_I1>`: Increment 1 as built: the ways past a block, and the three guideline gates that show them
- :need:`I2 <DEC_ADR_044_I2>`: Increment 2 as built: every check says what must hold and whether it comes back, and shows the ways past it wherever it stops something
- :need:`I4 <DEC_ADR_044_I4>`: Increment 4 as built, but for its screen: a request carries the ways of its case, and a decline can name one
- :need:`I5 <DEC_ADR_044_I5>`: Increment 5 as built, the engine's half: the gate cache carries the ways, a refusal is named by its title, and a choice becomes one message

.. toctree::
   :maxdepth: 1

   ADR-044/D1
   ADR-044/D3
   ADR-044/D8
   ADR-044/I1
   ADR-044/I2
   ADR-044/I4
   ADR-044/I5

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/DMvgaeWmaDMYUtNVnP8AuM.

Increments
----------

It should be split. One session cannot hold it: the description and its
verified words, some forty gates, two oracle surfaces and a new signed route
are separate reviews with separate risks. Six increments, each a session of
its own, docs first, scoped tests only (:need:`DEC_ADR_010_D10`), queued as
``auto`` by :ref:`ruling 8 <adr-044-ruling-8>`. None is built.

*Note of 2026-12-23:* increments 1, 2, 4 and 5 are built in ADR-045's stage E
(:doc:`who builds what </decisions/ADR-045/plans-e-f>`), and of 6 the signed lowering
of a check, through ``config set``. 3 and the rest of 6 keep their own entries.

*Note of 2026-12-24:* increment 1 is built as :need:`DEC_ADR_044_I1` says, and increment 4 but for its
screen as :need:`DEC_ADR_044_I4` says; the screen is :need:`DEC_ADR_045_I13`'s.

*Note of 2026-12-25:* increment 5 is built as :need:`DEC_ADR_044_I5` says; its screen is
:need:`DEC_ADR_045_I14`'s.

*Note of 2026-12-25:* increment 2 is built as :need:`DEC_ADR_044_I2` says.

.. list-table::
   :header-rows: 1
   :widths: 5 47 48

   * - Inc
     - Builds
     - Acceptance, and its tests
   * - 1
     - The description, and the guidelines: ``core/routes``,
       ``core/blocked``, ``returns`` on every engine and kind, ``stopped``
       on the three guideline gates, their fix lines cleaned, the block and
       ``choices`` in ``--json`` where an advance is refused and in
       ``check <rule>``, ``pipeline ack``'s refusal (D1 to D4, D6).
     - ``tests/test_adr_044_routes.py``, ``tests/test_adr_044_blocked.py``.
       A gate failing on each kind of rule names exactly the routes whose
       commands then succeed, each run for real, and none that is refused.
       Each kind's sentence is proven by landing the pass and touching the
       file in a second change: it stops again, or it does not. An override
       refusal added to the one function moves the route on every surface.
       No route's command is spelled outside ``core/routes``. For every
       route over every kind of case, layer and plug-in rules included, no
       plain-word field, reason or sentence of what follows holds a
       command, an option, a dotted id, a configuration key or markup; the
       test runs with a rule id, a path and a fingerprint of its own and
       finds each of them in ``command`` alone.
   * - 2
     - The engine's own gates: ``title`` and ``returns`` on every registered
       check, the ways past it out of ``fixes``, the refusals at a merge, a
       session's or item's move and a hook; the agent templates paste the
       block (D2, D3, D6).
     - ``tests/test_adr_044_engine_gates.py``. Every check that can stop
       work declares both, and one that does not fails the suite. Following
       a check's fix lines clears it. Every check's title passes increment
       1's plain-word test. No ``fixes`` line names ``--force``,
       ``override`` or a loosening. A check at a pipeline step never offers an override; at a hook it
       does. A strictly held docs check says why it cannot be lowered.
   * - 3
     - A rule's own sentence: the ``consequence`` key, ``guidelines
       consequence``, ``guidelines.user_rules_ruled`` (D5).
     - ``tests/test_adr_044_consequence.py``. A signed sentence shows on
       each route but the fix. One holding a command or an id is refused. An unsigned one on an ``owner: user`` rule
       fails the landing. Verdicts already recorded stand.
   * - 4
     - The signature screen: the request's ``choices``, the other routes,
       "Ask for this instead", the decline's ``route``, the templates
       acting on it (D7, D8), to the approved design (ruling 7).
     - ``tests/test_adr_044_signature_routes.py``. The page and the CLI show
       the same analysis for one case. The digest is the same with and
       without choices. Asking for a route writes nothing, answers the
       waiting command with it, and leads to a new request; back to the
       first route is a new request too. A permanent sentence is on the
       screen with nothing opened. Outside "What you sign", a line to copy
       and Technical details, no string of the screen holds a command or a
       rule's id. Owed on a phone.
   * - 5
     - The stuck session: the card's sentence, the detail screen's routes,
       the reply (D9), to the approved design (ruling 7).
     - ``tests/test_adr_044_stuck_session.py``. A session refused at a
       landing names the rule by its title, lists the CLI's routes, and one
       tap sends one message naming the way by its title. A window that cannot be
       written to offers the line and no button. Owed on a phone.
   * - 6
     - A signed forced advance and a signed lowering of a check (D10,
       IDEA_086, ruling 9): ``pipeline advance --force`` and ``rules
       loosen`` on the signed route, ``rules loosen --level``, ``signed`` on
       a configuration's ruling and its check at the landing, the two
       routes' "who", the agent templates.
     - ``tests/test_adr_044_signed_force.py``,
       ``tests/test_adr_044_signed_loosen.py``. The forced advance:
       unsigned or declined it changes nothing. Signed, it passes the checks shown, over the tree
       shown, once. A check that began to fail after the signature stops
       it. The record names the signer and the request. The lowering:
       unsigned or declined it writes nothing; signed, the level and the
       ruling are written with ``signed``; a forged or missing record fails
       the landing; a floored check is refused before any request; the old
       ``--to <level>`` is refused naming ``--level``. Both routes then say
       "You sign it", in the CLI and on the page. With no signer registered
       both are as today.

The order: the overturn defect is fixed first (:ref:`ruling 10
<adr-044-ruling-10>`), then 1. Increments 2, 3 and 4 each need 1. 5 needs 2
and 4: a session is as often stuck on an engine gate as on a guideline, and
it draws the list increment 4 builds. 6 needs 2 and 4: it changes who may
take two routes that 2 offers and 4 draws. IDEA_096's acceptance is met by 1
to 5.

Consequences
------------

- The user reads the same words in the terminal, in an agent's report and
  on the phone, and the words are derived from the check that stopped the
  work.
- A gate can no longer advise a way out that does not work, or leave one
  out: the route asks the code that would refuse the command.
- Every new engine and every new check must say what follows a pass, and
  the suite refuses one that does not.
- A refusal prints more. Rules that share their routes share one block, and
  ``pipeline gates`` keeps its one line per check.
- A project on an older invariant shows the request without its routes; the
  page draws what a request carries.
- **Limit.** The engine says what follows for the rule. It does not judge
  the finding, so it cannot say which route is right here, and by ruling 3
  it does not try.

Found while reading, and not designed here
------------------------------------------

- An override names a rule and not what stands against it. So on a rule the
  *project* owns, a session could grant itself an override over a verdict the
  *user* overturned, and land it: ``standing_of`` let a grant pass an
  overturned standing, and ``invariant override`` asks for a signature only
  on an ``owner: user`` rule. ADR-040 ruled that an overturn reopens the
  work. Filed as BUG_203 and fixed ahead of increment 1 (:ref:`ruling 10
  <adr-044-ruling-10>`) by :need:`DEC_ADR_040_B203`: the override is refused
  there by ``guideline_override_refusal``, and a grant given before the
  overturn passes nothing. :need:`DEC_ADR_044_D4` offers no ``once`` there,
  and increment 1 asks that function.
- ``session merge --force`` takes no reason and records "ff-merge verified"
  as one. Filed as BUG_204, on the backlog.

Alternatives rejected
---------------------

- **Write the consequence on each rule.** The user chose derived first
  (ruling 2). A written one is missing on every rule nobody wrote it for,
  and wrong once the check changes.
- **Let the agent describe the routes.** It is what happened before, well
  on one day and not at all on others, and the reader could not tell which.
- **One request that carries every route, signed at the end.** The user did
  not choose it (ruling 4), and the signature would cover plans not yet
  made.
- **Put the routes in the signed plan** (:need:`DEC_ADR_044_D7`).
- **A command of its own, ``invariant routes``.** ``invariant check
  <rule>`` already answers for one rule, and a second command would be a
  second place to look.

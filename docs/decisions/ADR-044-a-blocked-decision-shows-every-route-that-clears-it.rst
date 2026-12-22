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

.. dec:: Ruling 1: a route is declared once, in core/routes, and every surface draws what it answers
   :id: DEC_ADR_044_D1
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_RULES, COMP_CORE_GUIDELINES

   The one description is *design reading* in its shape.

   - **``Route``** is one way to settle a blocked decision, declared once in
     ``core/routes.ROUTES``, in the order it is shown. Its fields:

     .. list-table::
        :header-rows: 1
        :widths: 16 84

        * - Field
          - Holds
        * - ``id``
          - a short name for machines (``once``, ``line``), never shown as
            a title
        * - ``title``
          - the choice in plain words
        * - ``does``
          - what it does, exactly
        * - ``reach``
          - how far it goes: one change, one line, one file, the project
        * - ``skips``
          - what is not checked because of it
        * - ``recorded``
          - where the decision is kept, and who can see it there
        * - ``who``
          - who may take it: the session, the user by signature or at the
            Mac, or the user at the Mac only
        * - ``undo``
          - how it is taken back
        * - ``good``, ``cost``
          - its pros and its cons, a sentence each; the first of ``cost``
            is the main one
        * - ``when``
          - "Right when …", on every route but the fix
        * - ``recommended``
          - true on the fix alone
        * - ``command``
          - the exact line or lines, with the rule, path and fingerprint
            filled in; the only field a surface draws as a line to copy
        * - ``undo_command``
          - the exact line that takes it back, where one exists (``once``);
            printed by the CLI, not drawn by the page
        * - ``how``
          - on the fix alone: the gate's own fix lines, commands included;
            printed by the CLI, not drawn by the page
        * - ``offer``
          - the rule that decides, for one case, whether it is open, and
            why not

   - **Plain words and commands never share a field.** ``title``, ``does``,
     ``reach``, ``skips``, ``recorded``, ``who``, ``undo``, ``good``,
     ``cost``, ``when``, a way's note, the reason a way is not offered, the
     sentence of what follows and a check's title are read by a person on a
     phone. None of them holds a command, an option, a rule's or a gate's
     id, a configuration key or markup, and nothing of the case is filled
     into them but titles and counts. What a person or an agent types stands
     in ``command``, ``undo_command`` and ``how`` alone. So a surface can
     draw any plain field as it is, and guideline 5
     (``oracle.plain-words``) is held where the words are written and not at
     each place that draws them.
   - **``Case``** is what stopped: the gate, the step it stopped, the rule
     or guideline with its title and owner, how the rule is checked, what
     stands against it (new, unreadable, no verdict, a fail, overturned),
     the places, and ``found``, what was found in plain words: the judge's
     note for a judged fail, else one sentence per kind of standing ("Nobody
     has judged this rule for this change yet."). The gate's own message
     names rule ids and states, so it is carried beside ``found`` and never
     in its place. A judge's note is a quotation, drawn as the page draws it
     on a landing's screen today.
   - **``Choices``** is the answer for one case: the case, the open routes
     with their words filled in, the routes not offered with the reason of
     each, and what follows if the work lands without a fix
     (:need:`DEC_ADR_044_D3`). It is plain data (``to_dict``), and the CLI,
     the signing request and the page each draw that data.
   - **Nothing is copied.** No surface holds a route's words. A test fails
     when a fix line, a refusal or a page string outside ``core/routes``
     names a route's command. A new route is one entry in ``ROUTES``; a
     change to which rules allow a route is one change in its ``offer``.
   - **The recommended mark** (ruling 3) is a field only the fix sets, and
     a test holds every other route to a ``when`` and to no mark.

.. dec:: The routes, in the words the user reads
   :id: DEC_ADR_044_D2
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_RULES

   *Design reading*; the approved mockup draws several of these texts
   (:ref:`ruling 7 <adr-044-ruling-7>`). The text is the same wherever it is
   shown, and every line below but *How* is a plain-word field, held to
   :need:`DEC_ADR_044_D1`'s rule. Where the text depends on the case, or on
   what is built, the variants are given and the note after them is the
   design's, never shown.

   **1. Fix the cause** (``fix``) — *Recommended*

   - *Does:* The session changes the work until the rule holds. Nothing is
     let through and no rule changes.
   - *Reach:* This change.
   - *Skips:* Nothing.
   - *Recorded:* In the change itself. No ruling is needed.
   - *Who:* The session does it. You sign nothing.
   - *Undo:* Nothing to undo.
   - *Good:* The rule keeps its meaning, and the next change starts clean.
   - *Cost:* It takes the session more time, and sometimes a change of
     design.
   - *How* (``how``, the CLI's): the gate's own fix lines.

   **2. Mark it as safe to write down** (``mark``), the privacy check only

   - *Does:* Adds a note beside the text that says it may be written down.
   - *Reach:* That line, or the block the note stands over.
   - *Skips:* The privacy check, there only.
   - *Recorded:* In the file, where every reader sees it.
   - *Who:* The session does it.
   - *Undo:* Take the note out.
   - *Good:* It settles a false alarm where it stands.
   - *Cost:* Real personal data marked this way goes into the history for
     good.
   - *When:* Right when the text only looks like personal data.

   **3. Let it through once** (``once``)

   - *Does:* Lets this change pass this one rule, once. The rule stays as
     it is.
   - *Reach:* This rule, in this one landing. Every other rule still holds.
   - *Skips:* What this rule found, or its missing or failing judgement. A
     file nobody could read is never let through.
   - *Recorded:* On the session, on this Mac, and named under Reviews once
     the work lands. When you sign it, the project's log of signed rulings
     keeps it too. The project's rules do not show it.
   - *Who:* "You sign it." for a rule that is the user's; "The session may
     do it itself." for one that is the project's.
   - *Undo:* Before the landing it can be taken back. After it, only a new
     change repairs the work.
   - *Good:* It is the smallest step: one landing, and no rule changes.
   - *Cost:* The project's rules do not show it. If the rule is wrong it
     stays wrong and stops the next change too.
   - *When:* Right when the rule is right and this one change has to go
     first.

   **4. Allow this one line** (``line``)

   - *Does:* The rule stops asking about this exact text in this file.
   - *Reach:* This rule, this text, this file, in every change from now on,
     wherever in the file the text stands. If the text changes, the rule
     asks again.
   - *Skips:* This finding only.
   - *Recorded:* In the project's rules, with your name, the date and your
     reason. It lands with this change.
   - *Who:* You sign it.
   - *Undo:* A later change takes it out, with no signature.
   - *Good:* The narrowest exception that stays on record where everyone
     reads the rules.
   - *Cost:* The exception outlives its reason until somebody removes it.
   - *When:* Right when the rule is right and this one line is a real
     exception to it.

   **5. Allow this file** (``file``)

   - *Does:* The rule stops asking about this file.
   - *Reach:* This rule, the whole file (or every file a pattern names), in
     every change from now on.
   - *Skips:* Everything this rule would find there, later findings
     included.
   - *Recorded:* In the project's rules, with your name, the date and your
     reason. It lands with this change.
   - *Who:* You sign it.
   - *Undo:* A later change takes it out, with no signature.
   - *Good:* It says openly that the rule does not fit this file.
   - *Cost:* It also hides mistakes nobody has made yet.
   - *When:* Right when the rule does not fit what this file is for.

   **6. Make the rule only warn** (``warn``)

   - *Does:* The rule still looks and still reports, but stops nothing.
   - *Reach:* The whole project, every change from now on.
   - *Skips:* Nothing is hidden; nothing is held either.
   - *Recorded:* On the rule in the project's rules, with your name, the
     date and your reason. It lands with this change.
   - *Who:* You sign it.
   - *Undo:* Raise the rule again in a later change, with no signature.
   - *Good:* The rule keeps reporting, so you can see what it would have
     stopped.
   - *Cost:* Every change may now break it. A warning is easy to pass by.
   - *When:* Right when the rule is too strict as it stands, for this
     project and not only for this change.
   - *Note:* A rule can also be switched off and kept. To have that instead,
     say so when you ask.

   **7. Remove the rule** (``retire``)

   - *Does:* Takes the rule out of the project's rules.
   - *Reach:* The whole project, for good.
   - *Skips:* Everything the rule asked, in every change.
   - *Recorded:* In the project's list of removed rules, with your name,
     the date and your reason. It lands with this change.
   - *Who:* You sign it.
   - *Undo:* Only by adding it again as a new rule.
   - *Good:* A rule that is wrong stops costing time.
   - *Cost:* Nothing asks the question any more.
   - *When:* Right when the rule itself is wrong for this project.

   **8. Make this check only warn** (``check``), an engine gate

   - *Does:* The check still runs and reports, but stops nothing.
   - *Reach:* The whole project, every change from now on.
   - *Skips:* Nothing is hidden; nothing is held either.
   - *Recorded:* In the project's configuration, with your name, the date
     and your reason. It lands with this change.
   - *Who:* "You sign it."; "Only you, at the Mac."; or "The session may
     change it, and the change shows it."
   - *Undo:* Raise the check again in a later change, with no signature.
   - *Good:* It fits a project the check was not made for.
   - *Cost:* Every session after this one works without the check.
   - *When:* Right when the check does not fit this project at all.

   The first *Who* is :ref:`ruling 9 <adr-044-ruling-9>`'s, once increment 6
   builds it; the second stands until then. The third is for a check this
   project had raised above its shipped level: going back down is a plain
   setting and needs no ruling.

   **9. Record today's findings as known** (``baseline``)

   - *Does:* Writes down what this rule finds today, so only new findings
     stop the work.
   - *Reach:* This rule, every finding in the project today.
   - *Skips:* The findings written down, until each is fixed.
   - *Recorded:* In the project's list of known findings. It lands with
     this change, and the list can only shrink after it.
   - *Who:* Only you, at the Mac. A session must not do it for itself.
   - *Undo:* Each entry goes when its finding is fixed.
   - *Good:* A new rule can start on old code without a clean-up first.
   - *Cost:* The old findings stay until somebody touches them.
   - *When:* Right when this change adds or rewrites the rule and the code
     is older than it.

   **10. Approve what the plug-in needs** (``approve``) and
   **11. Keep the plug-in in every build** (``essential``)

   - *Does:* Approves what an outside plug-in says it uses (10), or says no
     build may leave this plug-in out, so it is never tested as locked
     (11).
   - *Reach:* This plug-in, from now on. An approval ends when the plug-in
     asks for more.
   - *Skips:* The question of its approval (10); its "locked" test (11).
   - *Recorded:* In the project's list of plug-ins, with your name, the
     date and your reason.
   - *Who:* You sign it.
   - *Undo:* A later change takes it out, with no signature.
   - *Good:* It answers the question the rule asks, and is no way round it.
   - *Cost:* You vouch for code from outside the project (10); the plug-in
     can no longer be sold apart (11).
   - *When:* Right when you have looked at what it uses (10), or the
     product makes no sense without it (11).

   **12. Let everything through, this once** (``force``)

   - *Does:* Takes this one step past every check that stops it.
   - *Reach:* Every check of this step, not only this one. The project's
     own steps due there do not run at all.
   - *Skips:* All of them. The ones that stop it now are listed by title.
   - *Recorded:* On the run's record on this Mac, with your reason and each
     check it passed, and named under Reviews once the work lands. The
     project's rules do not show it.
   - *Who:* "Only you, at the Mac."; or "You sign it. A session never does
     it on its own.", once :need:`DEC_ADR_044_D10` is built.
   - *Undo:* None. Only a new change repairs the work.
   - *Good:* It always works, even when a check is itself broken.
   - *Cost:* It lets through what you were not asked about too.
   - *When:* Right when a check is itself broken and the work cannot wait.

   **Leave it stopped** (``refuse``) is always possible and is no way to
   clear the check, so it is no row of the list: it is Decline… on a
   signature, and doing nothing elsewhere. Its words: "Nothing is written.
   The work stays stopped until it is fixed or you choose otherwise. The
   session can also be dropped."

   Two cases change the words, still plain ones (*design reading*):

   - A rule derived from the layer map carries its exception on the layer,
     and lowering it lowers the whole map. ``reach`` then says "Every rule
     about which layer may use which, not only this one", with the rest of
     the sentence unchanged. That the command names the map is in
     ``command`` alone.
   - A judgement rule after ``file`` adds the note: "If other files of this
     change fall under the rule, it is judged again over those." A fail
     already recorded still stands while any such file is left.

   The commands behind them, which no plain field repeats: ``undo_command``
   on ``once`` withdraws the grant (``invariant override <rule> --clear``),
   and ``warn``'s ``command`` has a second line that switches the rule off
   and keeps it (``--level off``).

.. dec:: Ruling 2: what follows a pass is derived from how the rule is checked, and always shown
   :id: DEC_ADR_044_D3
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES

   A rule let through either comes back or never does, and the difference
   lies in what the rule compares. Each way of checking declares one of six
   answers (``core/routes.Returns``); an engine or a gate that declares
   none does not load, so the sentence is always there.

   .. list-table::
      :header-rows: 1
      :widths: 14 86

      * - Answer
        - The sentence shown, "If it lands without a fix"
      * - ``file``
        - It comes back. The rule reads the whole file, so the same finding
          stops the next change that touches it.
      * - ``change``
        - It comes back. The next change that needs this check meets the
          same problem.
      * - ``step``
        - It comes back. The rule is asked again the next time a session
          does this.
      * - ``main``
        - Permanent. The rule compares a change with the main branch. Once
          this lands it counts as already there, and no later change is
          asked about it.
      * - ``once``
        - Permanent. Each change is asked about once. After this one lands,
          nobody is asked about it again, and later changes are judged only
          on what they change themselves.
      * - ``history``
        - Permanent. Once it is in the project's history, a later change
          can take it out of the file, but not out of the history.

   **The guidelines**, each read in the code on 2026-12-22:

   .. list-table::
      :header-rows: 1
      :widths: 26 46 14 14

      * - Checked by
        - What it reads
        - Answer
        - Known list
      * - ``pattern``, ``regex``
        - the whole text of each changed file
        - ``file``
        - can hold it
      * - ``pattern``, ``markers``
        - the markers a changed file gained over the merge base
        - ``main``
        - never
      * - ``boundary``, ``imports``
        - every import of each changed file
        - ``file``
        - can hold it
      * - ``boundary``, ``fitness``
        - the latest recorded run of the rule's test, when the change
          touches a file it covers
        - ``change``
        - never
      * - ``cochange``, pair
        - which files changed together in this change
        - ``main``
        - never
      * - ``cochange``, registry
        - whether an open entry of the project's registry lists a changed
          file; the entry stays open
        - ``file``
        - never
      * - ``exists``, ``listed``, and the plug-in kinds ``declared``,
          ``ranged``, ``approved``
        - the project as it stands, when the change touches a file the rule
          covers
        - ``change``
        - can hold it
      * - ``semver`` (the plug-in surface's version)
        - its test's latest run, and whether the version rose over the main
          branch
        - ``change``
        - never
      * - ``judgement``, scope ``diff``
        - this change, judged once
        - ``once``
        - never
      * - ``judgement``, scope ``file``
        - the changed files whole, judged again in the next change that
          touches them
        - ``file``
        - never
      * - ``engine``
        - nothing of its own; the check it names answers
        - that check's
        - never

   So not every ``cochange`` is permanent: the registry form comes back,
   because its entry is still open. And a judgement over the diff is as
   permanent as a marker, for another reason: no later judge is handed this
   change.

   **The engine's gates.** The title is how a surface names it.

   .. list-table::
      :header-rows: 1
      :widths: 32 36 12 20

      * - Gate
        - Title
        - Answer
        - Routes beside the fix and the force
      * - ``test.all_pass``
        - The tests must pass
        - ``change``
        - check
      * - ``test.new_test_fails``
        - A new test must fail first
        - ``once``
        - check
      * - ``coverage.meets_floor``
        - Tests must cover the changed files
        - ``file``
        - check
      * - ``build.passes``
        - The build must pass
        - ``change``
        - check
      * - ``lint.clean``
        - The changed files must be clean of lint findings
        - ``file``
        - check
      * - ``docs.read_architecture``
        - The architecture docs must be read first
        - ``once``
        - check
      * - ``docs.ahead_of_code``
        - The design must be written before the code
        - ``once``
        - check
      * - ``docs.updated``, ``docs.diagrams_current``
        - The architecture docs (their diagrams) must follow the change
        - ``once``
        - check
      * - ``docs.area_documented``
        - Each touched part must be named in the docs
        - ``change``
        - check
      * - ``docs.builds_strict``, ``docs.needs_traceable``
        - The docs must build (and link) cleanly
        - ``change``
        - check, but where the docs are held strictly
      * - ``docs.decisions_recorded``
        - Every decision must be written down
        - ``once``
        - check, but where the docs are held strictly
      * - ``docs.increments_carried``
        - Every planned increment must have a place
        - ``change``
        - check
      * - ``items.decisions_linked``
        - A backlog item may name only decisions that exist
        - ``main``
        - check, but where the docs are held strictly; at a hook, once
      * - ``docs.mandate_kept``
        - The docs must stay held strictly
        - ``main``
        - none
      * - ``agents.*_agent_ran``
        - The design (review, judge) agent must run
        - ``once``
        - check, but never for a forbidden model
      * - ``guidelines.ruleset_valid``, ``guidelines.generated_current``
        - The project's rules must load (and be rendered)
        - ``change``
        - check
      * - ``guidelines.user_rules_ruled``
        - A rule of yours may change only by your ruling
        - ``main``
        - the ruling the change lacks (line, file, warn, retire, approve,
          essential); check
      * - ``guidelines.baseline_only_shrinks``
        - The list of known findings may only shrink
        - ``main`` for an entry added; ``file`` for one no finding holds
        - check
      * - ``plugins.removal_proven``
        - The build must work without each touched plug-in
        - ``change``
        - check; essential for a "locked" run
      * - ``privacy.clean``
        - No personal data may be written down
        - ``history``
        - mark, check; at a hook, once
      * - ``step.<name>``
        - The project's own step, by its summary
        - ``change``
        - the project's own setting of its step
      * - ``pipeline.complete``, ``session.deliverables_complete``,
          ``session.brief_accounted``, ``session.named_after_isolating``
        - The run (the plan, the brief, the name) must be finished first
        - ``once``
        - check
      * - ``session.ff_merge_target``, ``session.push_barrier``,
          ``session.push_enabled``
        - A merge or a push must be made the safe way
        - ``step``
        - check; at a hook, once
      * - ``session.isolated_before_edit``,
          ``session.no_edit_in_main_checkout``,
          ``pipeline.started_before_edit``, ``docs.design_home``,
          ``config.rulings_by_user``, ``store.docs_lock_held``,
          ``session.work_would_be_stranded``, ``sweep.no_full_run``
        - what the rule's own summary says, in plain words
        - ``step``
        - once; check, but not ``docs.design_home`` where the docs are held
          strictly
      * - ``store.docs_lock_released``
        - The docs must be given back first
        - ``step``
        - check
      * - ``item.bug_reproduced_before_fix``
        - A bug must be proven before it is fixed
        - ``once``
        - check

   - **An exception or a lowering is worded over the same answer.** Where
     the answer is ``file``, ``change`` or ``step``, an exception says
     "Stays until somebody takes it out; then the rule asks there again."
     Where it is ``main``, ``once`` or ``history``, it says "You can take it
     out later, but the rule will not ask about this change again: it has
     landed by then." A lowering says "From now on, until it is raised
     again", and in the second case adds "What lands in the meantime is
     never asked about." So a permanent case says so whichever way it is let through.
     Removing the rule says "Permanent. No later change is asked about this
     rule."
   - **A forced step** carries its own sentence and the case's, because it
     passes more than one check, each with its own answer: the checks whose
     answer is permanent are named, by title.
   - **A pass at a file rule can meet the user again soon.** After an
     override the finding is not on the known list, and the list may not
     grow, so the next change to that file stops on it. The ``file``
     sentence says so, and it is the honest price of ``once`` there.

.. dec:: Which routes a case has, who refuses one, and how the reason is shown
   :id: DEC_ADR_044_D4
   :status: accepted
   :part_of: DEC_ADR_044
   :amends: DEC_ADR_012_D4, DEC_ADR_041_D13
   :affects: COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES

   A route is offered only where its command would be accepted and would
   clear this case. The refusal stays with the code that refuses the
   command; the route asks it, so the list and the command cannot disagree.

   .. list-table::
      :header-rows: 1
      :widths: 14 50 36

      * - Route
        - Offered when
        - Not offered: the reason shown
      * - ``fix``
        - always
        - (always open)
      * - ``once``
        - a guideline: ``guideline_override_refusal`` has no objection and
          something other than an unreadable file stands against it. A
          check: it is asked at a hook, or it is ``sweep.no_full_run``
        - "A file nobody could read is never let through." · the refusal's
          own plain sentence · "At this step a check cannot be let through
          on its own."
      * - ``line``
        - each finding of the rule has a fingerprint
        - "This rule is about the whole change, not about a line."
      * - ``file``
        - a guideline an exception reaches (not ``engine``, not derived
          from the plug-ins list)
        - "This rule comes from the project's list of plug-ins and takes
          no exception of its own."
      * - ``warn``, ``retire``
        - a declared rule; ``warn`` on a layer rule lowers the map, and
          ``retire`` is refused there
        - "This rule comes from the layer map. Lower the map, or switch it
          off." · the plug-ins list's as above
      * - ``check``
        - ``rules loosen``'s own planner accepts the check at ``warn``, or
          says it needs no ruling there; then the line is the setting
        - "This project holds its docs strictly, and that check cannot be
          lowered." · "Work done on a forbidden model stops at every
          level."
      * - ``baseline``
        - the known list can hold the finding, and the change adds or
          redefines the rule, or the main branch keeps no list
        - "The list of known findings can only shrink, and this rule is
          older than the change."
      * - ``approve``, ``essential``
        - the finding is a plug-in's missing approval; a red or missing
          "locked" run of a plug-in with no entitlement
        - (not named: it is about another question)
      * - ``mark``
        - ``privacy.clean`` found a match in a file
        - (not named)
      * - ``force``
        - the case stopped a step of the pipeline, a session or an item
        - "There is no step to push through: the rule stopped one action."

   - **A reason is shown, never a gap.** A route a reader would expect and
     does not find is named with its reason, after the open ones. One that
     answers another question is not named.
   - **One refusal, two readers.** ``guideline_override_refusal`` answers a
     value holding a plain sentence, held to :need:`DEC_ADR_044_D1`'s rule,
     and the command's fuller text it has today, ids and commands included.
     A surface draws the first and the refused command prints the second.
   - **ADR-041 increment 8, in either order.** That increment makes the
     same function refuse an override of a ``markers`` rule
     (:ref:`its ruling 21 <adr-041-ruling-21>`). This record asks that
     function and holds no list of rules of its own. Built first, this
     record offers ``once`` on a marker with the ``main`` sentence, until
     increment 8 adds its case and the route moves to "not offered" on
     every surface with no edit there. Built second, it takes the refusal
     as it finds it, and the fix lines increment 8 wrote by hand give way
     to the description. Its new gate ``guidelines.blocking_markers`` is
     one more gate whose findings name their rules. The reason shown: "An
     added marker takes no override: once it lands it counts as already
     there, with no record in the rules."
   - **Two ways that reach far past the case are no routes.** ``invariant
     standdown`` would clear the check too, by switching almost every rule
     off for the rest of the run; and for one guideline, so would lowering
     the check that holds all of them. Each is named once, last under "not
     offered": "Switch every rule off for a while: it would let through far
     more than this." and "Make the whole guidelines check only warn: no
     rule would stop anything any more."
   - **A judgement the user overturned**, on a rule the project owns, offers
     no ``once``: "You overturned this judgement, so the work is done again
     first." ``guideline_override_refusal`` refuses it since BUG_203
     (:need:`DEC_ADR_040_B203`), so the route asks it like any other. The
     overturn stands until the change differs and the rule passes again
     (:ref:`ADR-040 ruling 13 <adr-040-ruling-13>`), and ``once`` is back
     only then. On a
     rule the *user* owns ``once`` stays, and its request names the overturn.
   - **A setting that narrows a check** (an excluded path, the coverage
     floor, the paths a sweep holds back) is how a project is set up, not an
     answer to one blocked change. Where a gate knows one that applies it
     says so in its fix lines, as today.
   - **Who may take it** is resolved from what the command asks: a route the
     user signs says "at the Mac" where no signer is registered. ``check``
     and ``force`` say "at the Mac" on every machine until increment 6 gives
     their commands the signed route; then the answer changes in one place.
   - **A route the engine cannot answer about** (a ruleset that does not
     load, a merge base that cannot be read) leaves ``fix`` and ``force``,
     and says "The project's rules cannot be read, so no other way can be
     judged." or "The change cannot be compared with the main branch, so no
     other way can be judged."; the read's own error is beside it, for the
     CLI and for Technical details.

.. dec:: Ruling 2: a rule may add one sentence of its own, which the user signs
   :id: DEC_ADR_044_D5
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CORE_RULES

   - **The key.** ``consequence``, optional on a rule of the ruleset: one
     line of at most 200 characters. It is shown after the engine's
     sentence, under "This rule adds", on every route but the fix, and
     never in the engine's place. It is a plain-word field like the others
     (:need:`DEC_ADR_044_D1`): one that holds a command, an option or an id
     of a rule or a gate is refused, at the command and at load.
   - **How it is written.** No command changes a rule's words today, and no
     agent edits the ruleset by hand. A ruling command joins the group:
     ``invariant guidelines consequence <rule> --say "<sentence>" (--by
     <who> | --to <signer>) --reason <why>``, and ``--clear`` in place of
     ``--say``. It confirms and signs as ``guidelines except`` does, and
     writes the rule's ``ruled``. Its request says what it does as every
     ruling's does (:need:`DEC_ADR_044_D8`).
   - **It is guarded.** ``guidelines.user_rules_ruled`` counts the sentence
     among the words of a rule: added, changed or removed on an ``owner:
     user`` rule without a new ruling, it fails. A sentence that softened a
     permanent pass would mislead the user at the moment of the choice.
   - **It moves no verdict.** The sentence is in neither the statement, the
     ``applies_to`` nor the check, so a verdict judged against the pin
     stands (:ref:`ADR-037 ruling 11 <adr-037-ruling-11>`).
   - **A derived rule takes none.** Its words are the map's; the command
     refuses it, naming the map (*design reading*).
   - The privacy scan reads it, as it reads every text the ruleset holds.

.. dec:: The command's answer: fix lines say how to fix, then the routes, in text and in --json
   :id: DEC_ADR_044_D6
   :status: accepted
   :part_of: DEC_ADR_044
   :amends: DEC_ADR_012_D4, DEC_ADR_032_D7
   :affects: COMP_CORE_RULES, COMP_CMD_PIPELINE, COMP_CMD_RULES, COMP_CMD_SESSION, COMP_HOSTS_CLAUDE_CODE, COMP_DATA_AGENTS

   - **``fixes`` keeps one meaning**: how the cause is fixed. Every line
     that names a way past the check leaves it, in every gate, and the same
     line comes back as a route where it works. ``docs.updated`` no longer
     tells a reader to force it, and ``privacy.clean`` no longer names an
     override no step spends.
   - **A fix line must clear the check.** Some checks read how the work was
     done, which later work cannot change. ``docs.ahead_of_code`` today says
     to update the documents now, and that does not clear it. Its fix says
     what does: start the run again from its design, on the same branch,
     with the documents as they now stand. Increment 2 holds each check's
     fix lines to this.
   - **Where the block is printed.** Where something was refused: an
     advance, a merge, a session's or an item's move, ``pipeline ack``, a
     tool call a hook denies; and by ``invariant check <rule>`` for a rule
     named on its line. ``pipeline gates`` and a bare ``check`` list many
     checks nobody has met yet, so they print one line per blocking one,
     "to see how it can be settled: invariant check <rule>".
   - **The block**, one per rule that stops the step (*design reading*, its
     layout)::

        “Open/closed” (solid.open-closed) stops this landing. The rule is yours.
          It says: a new kind of row was added as a branch in panel.py.
          If it lands without a fix: Permanent. Each change is asked about once.
            After this one lands, nobody is asked about it again, and later
            changes are judged only on what they change themselves.

          * Fix the cause [fix] (recommended)
              fix what the fail cites, then judge it again:
              invariant guidelines verdict solid.open-closed --status pass
          - Let it through once [once]
              Reach: this rule, in this one landing. Skips: its failing judgement.
              Recorded: on the session and in the log of signed rulings.
              Cost: the project's rules do not show it.
              Right when the rule is right and this one change has to go first.
              You sign it: invariant override solid.open-closed --to <signer>
                --reason "<why>" --json
          - Allow this file [file] …
          - Make the rule only warn [warn] …
          - Remove the rule [retire] …
          - Let everything through, this once [force] …
          Not offered: Allow this one line: this rule is about the whole change,
            not about a line.

     Rules with the same open routes share one block, naming each rule, so
     five fails do not print the same six routes five times.
   - **``--json``.** Each blocking verdict gains ``choices``, a list of
     ``{case, follows, permanent, adds, offers, withheld}``. An offer is
     the route's fields with its words filled in, ``commands`` and ``asks``
     (whether the user must rule). ``fixes`` stays a list of lines.
   - **The agents.** The two templates that propose a way past a rule carry
     no list of commands: they paste the block the engine printed under
     ``PROPOSED EXCEPTIONS``, so what the user reads in a report is what the
     page shows. "Fix the code", "propose, never waive" and who may run what
     are unchanged.
   - **A hook's denial** prints the title, the sentence of what follows and
     each open route on two lines, because a host caps what a denial may
     say. ``invariant check <rule>`` has the rest.

.. dec:: The routes travel beside what is signed, never inside it
   :id: DEC_ADR_044_D7
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_CMD_GUIDELINES

   *Design reading.* A request gains ``choices``, the :need:`DEC_ADR_044_D1`
   data for the case it is about, and for the route it asks for. It is not
   part of the plan, so not of the digest, the challenge or the record.

   - **Why beside.** The signature covers what will be written: the files
     before and after, the lines, the question. The routes not taken write
     nothing. Inside the digest they would break
     :ref:`ADR-037 ruling 9 <adr-037-ruling-9>` and
     :ref:`ruling 29 <adr-037-ruling-29>`: the same command run again finds
     its request by the digest, and a reworded sentence, a second finding
     or a newer invariant would make it another plan, a second push, and a
     decline that no longer answers. The signed record would also carry six
     routes nobody chose into the project's log.
   - **"Nothing is signed that was not shown" holds.** What is signed is
     still shown whole under "What you sign". The routes add to what is
     shown and take nothing from it.
   - **Whose words they are.** The engine derives them when the command
     files the request. No agent hands them in, and no option of a ruling
     command takes them.
   - **As they stood.** A found request keeps the choices it was filed
     with; they are not derived again on a rerun.
   - **A request about no blocked check** (a model for a queue entry, rules
     added or adopted, a plug-in approved ahead of need) carries none. Its
     screen stays as it is.

.. dec:: Ruling 4: the signature screen shows the other routes, and asking for one declines this request with its name
   :id: DEC_ADR_044_D8
   :status: accepted
   :part_of: DEC_ADR_044
   :amends: DEC_ADR_043_D4, DEC_ADR_037_D30, DEC_ADR_037_D31, DEC_ADR_037_D33
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DATA_AGENTS

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the request's other routes are built as written here, and their
   screen is drawn once, in the new app (:need:`DEC_ADR_045_D16`,
   :ref:`ruling 28 <adr-045-ruling-28>`).

   The layout is the approved mockup's (:ref:`ruling 7
   <adr-044-ruling-7>`), copied into :doc:`oracle-panel.rst
   </architecture/oracle-panel>`, "Every way to settle it"; where the two
   disagree, that page wins. The behaviour is this decision's.

   - **Always visible**, with nothing opened: the title, naming the rule by
     its title ("Let “Open/closed” through once?"); "What it does" with the
     route's ``does`` and ``reach``; the sentence of what follows, on its
     own line and in the attention colour when it is permanent; where it is
     recorded; Sign and Decline…. A permanent effect is never behind a tap
     and never only in a chip.
   - **Under a tap:** skips, undo, good, cost and when, of the route asked
     for.
   - **What the page draws of a route** is its plain-word fields as they are,
     and ``command`` as a line to copy in its own monospace block, never in
     a sentence. ``undo_command`` and ``how`` are not drawn
     (:need:`DEC_ADR_044_D1`).
   - **An opened way's labels** are the mockup's, in this order: "How far it
     reaches", "What is not checked", "Where it is recorded", "How it is
     undone", "For" and "Against". They are the page's words for the fields
     ``reach``, ``skips``, ``recorded``, ``undo``, ``good`` and ``cost``.
   - **Other ways to settle this**, a list after the buttons. One row per
     open route, the fix first with "Recommended". A closed row shows the
     title and one line, its ``when`` (for the fix, "The session fixes it.
     You sign nothing."). Opened, it shows the rest and the button "Ask for
     this instead" over an optional note, the field Decline… has. A route
     only at the Mac has its line to copy and no button. Routes not offered
     are one closed row, "Not possible here", over "What you might look for
     and will not find, and why.", with each reason.
   - **The list is not folded.** Guideline 4 folds like items; these are
     the alternatives of one choice, five to seven of them, and a fold would
     hide some of the answer (*design reading*).
   - **Asking for another route** is a decline that names it. ``POST
     /api/signing/decline`` takes ``route`` beside ``note``: the id of an
     offered route of that request that the page may ask for, else 400. The
     decline's file, its audit line and the command's answer carry it. It
     takes no passkey, over HTTP too, and signs nothing.
   - **What the agent is told.** The waiting command exits 1 with
     ``refused: "declined"`` as before; ``declined`` is ``{note, route}``,
     ``route`` being ``{id, title, command}`` or null. Its text ends with
     the next step: "The user asks for “Allow this file” instead. Run:
     invariant guidelines except …", or for the fix, "The user wants it
     fixed." The route is an instruction, not a ruling: a route the user
     signs is asked for in a new request, and nothing is written before its
     signature.
   - **No loop.** A declined plan answers "declined" for its 24 hours. If
     the user asks for route A, then on A's request for B again, B's first
     plan would still be declined. The command line the engine gives
     therefore carries a reason naming the request that asked for it, so it
     is a new plan and a new request.
   - **The words move.** The title and "What it does" of ``except``,
     ``loosen``, ``retire``, ``override`` and the two plug-in rulings come
     from the request's route. The panel's table keeps the commands that are
     no route. This also mends today's "Sign an exception for one session",
     which calls an override an exception and gives it a session's reach; it
     passes one landing.

.. dec:: Ruling 6: a stuck session's card names what stops it, and its detail screen offers the routes as a reply
   :id: DEC_ADR_044_D9
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_ORACLE_GATES, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the choices and the message are built as written here, and the
   screen is drawn once, in the new app (:need:`DEC_ADR_045_D16`,
   :ref:`ruling 28 <adr-045-ruling-28>`).

   - **What stops it** is read where it is read today: the refusal the
     session met (its attention record), and the gate cache's answer for a
     session whose turn has ended. The cached answer gains ``choices``. The
     cache still writes nothing, never evaluates during a turn, and raises
     no alert.
   - **The card.** One more sentence on the card the session already has
     (:ref:`ADR-043 ruling 12 <adr-043-ruling-12>`): "Stopped by
     “Open/closed”.", or "Stopped by “Open/closed” and 2 more." Its buttons
     are unchanged.
   - **The detail screen.** After the first line, a card per rule that
     stops it: its title, what was found (the case's ``found``; the gate's
     own message is under Technical details), what follows if it lands
     without a fix, then the same list of routes as the signature screen,
     drawn by the same code. Past three rules, "<n> more".
   - **Choosing one.** An opened route has the button "Tell the session to
     do this". It sends one message through ADR-029's ordinary send, with
     its one tap, its five seconds of Undo and its receipt, and opens the
     Conversation, where the send is shown. The text, worded by the engine:
     "About “Open/closed”: I choose “Allow this file”. Do it now. If it
     needs my signature, file the request and wait. Take no other way past
     this rule.", then what the user wrote in the field, if anything.
   - **The reply names the rule and the way by their titles, never by id.**
     It is the user's own turn, drawn in the Conversation, and guideline 5
     (``oracle.plain-words``, a blocker) keeps a rule id off every surface
     but Technical details. A message is not the exception it makes for a
     command shown in its own block. The agent loses nothing: like a refusal
     with two readers (:need:`DEC_ADR_044_D4`), the plain words are the
     user's and the ids are in what the command prints. The block that
     stopped the session, which ``invariant check <rule>`` prints again,
     gives each rule and each way its title beside its id
     (:need:`DEC_ADR_044_D6`), so a title finds one line there. Where two
     rules that stop the session share a title, the message adds each one's
     section ("“Open/closed”, under SOLID").
   - **A reply is no signature.** It tells the agent which route to take. A
     route the user must rule on is still signed, and the screen says so
     under the button: "A choice that needs your signature comes back here
     for you to sign."
   - **Where the page cannot write to the window**, each route has its line
     to copy, and the screen says to answer in the session's own window on
     the Mac.
   - **A session with an open request** shows its request's card as today;
     its detail names the request and does not offer the routes a second
     time.
   - **The layout** is the approved mockup's (:ref:`ruling 7
     <adr-044-ruling-7>`), copied into :doc:`oracle-panel.rst
     </architecture/oracle-panel>`, which wins where the two disagree.
   - **When the cache has no answer** (a turn runs, it timed out), the rules
     the refusal named are shown from their declarations alone, and the
     screen says that what was found cannot be read now.

.. dec:: Rulings 5 and 9: a forced advance is signed on the page, over exactly the checks it was shown to pass, and so is lowering a check
   :id: DEC_ADR_044_D10
   :status: accepted
   :part_of: DEC_ADR_044
   :amends: DEC_ADR_037_D21, DEC_ADR_021_D7
   :affects: COMP_CMD_PIPELINE, COMP_CMD_RULES, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SIGNING, COMP_CORE_SIGNING, COMP_CORE_RULINGS, COMP_CORE_RULES, COMP_DATA_AGENTS

   IDEA_086 and :ref:`ruling 9 <adr-044-ruling-9>`, built last. The points
   are *design readings*.

   **The forced advance.**

   - **The command** is unchanged: ``invariant pipeline advance <state>
     --force --reason <why>``, with ``--to <signer>``. With no terminal, or
     under ``--json``, and a signer registered, it files a request and waits
     as every ruling command does. At a terminal it runs as today. With no
     signer registered nothing changes.
   - **What is signed:** the project, the session, the step, the reason, the
     tree's signature, and each check it passes with what that check said.
     It writes no file, so the plan lists none.
   - **It passes what was shown and no more.** After the signature the
     advance evaluates its gates again under its own rules and goes ahead
     only if the checks that stop it are among those signed. Another check,
     or another tree, is another plan. An edge the methodology does not
     have, and the project's steps a forced step skips, are named in the
     lines signed.
   - **The record.** The pipeline's override entry gains ``by``, ``signed``
     and the request, and the signed record joins the project's log. The log
     is a file of the tree, so it is appended after the gates were judged
     again and before the advance is written: appended first, it would
     itself be the other tree, and would age every run recorded over this
     one.
   - **The agents.** A forced advance joins the rulings an agent may ask the
     user to sign when the work cannot land without it. It never forces one
     otherwise.
   - **Only the pipeline's step.** Forcing a merge, a session's move or an
     item's move stays at the Mac; the route says so. ``session merge
     --force`` also takes no reason, which its route says.

   **Lowering a check** (``rules loosen``).

   - **The route** is every ruling command's: with no terminal, or under
     ``--json``, and a signer registered, it files a request, waits and
     writes the level and its ruling once signed. At a terminal it asks as
     today, and with no signer registered it refuses as today.
   - **The spelling.** ``rules loosen`` takes its level as ``--to`` today,
     and ``--to`` names the signer on every signed route. It changes as
     ``guidelines loosen`` did (ADR-040 ruling 12, :need:`DEC_ADR_040_D4`):
     the level is ``--level``, ``--to`` names the signer, and the old
     spelling is refused naming ``--level``, with no alias.
   - **What is signed** is the configuration file before and after, the
     lines written, and the sentence that every session after this one works
     without the check.
   - **The record.** The ruling under ``enforcement.rulings`` gains
     ``signed``, and the signed record joins the log every signed ruling
     joins. A signed lowering the change adds is verified against its
     record at the landing, as ADR-037 increment 2 verifies the ruleset's;
     where that check sits is the increment's design.
   - **The agents** may ask for it only when the work cannot land without
     it, as for every blocking ruling.
   - **Not included:** a floored check, which no ruling lowers;
     ``rules carry-over``, the profile and a shadowed lane, which stay at
     the terminal.

.. dec:: No configuration key is added
   :id: DEC_ADR_044_D11
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_RULES

   *Design reading.* What a project can change about a decision it changes
   already: which checks stop the work (the profile and
   ``enforcement.rules``), a rule's severity and exceptions, who signs and
   how long a command waits (the user's ``signing`` block), and now a rule's
   own sentence.

   - A key that hid a route would undo ruling 1: the user would see a list
     that is not every way past the check, and nothing would say so.
   - A key that reworded one would make two descriptions of one command.
   - A project's own lane, step or rule needs nothing: its gates are the
     same registered checks, a step answers ``change``, and a rule answers
     by its kind.

.. dec:: Owners: core/routes declares and derives, core/blocked reads the case, the surfaces draw
   :id: DEC_ADR_044_D12
   :status: accepted
   :part_of: DEC_ADR_044
   :affects: COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_PIPELINE, COMP_ORACLE_GATES, COMP_ORACLE_SIGNING, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CLI_MAIN

   *Design reading.* No component owns this today: each gate words its own
   way out.

   - **``core/routes``** (Entities, new, pure): ``Route``, ``Returns``,
     ``Case``, ``Offer``, ``Withheld``, ``Choices``, the table ``ROUTES``,
     ``choices(case)`` and ``lines(choices)``, the text the CLI and a host's
     denial print. It reads no file and imports no rule.
   - **``core/blocked``** (Entities, new): what stopped, as cases. It turns
     an evaluated gate into its cases and gathers the facts a route's
     ``offer`` asks: the override's refusal, the loosening's, whether the
     known list may hold a finding.
   - **``core/rules``**: ``Verdict`` gains ``stopped``, the rules a gate
     failed on with what stands against each and where, set by the family
     gates; ``RuleSpec`` gains ``title`` and ``returns``.
     **``core/guidelines``**: each ``Engine`` and each kind declares its
     ``returns``; the ``consequence`` key.
   - **``core/signing``**, **``core/signingstore``**: the request's
     ``choices``, the decline's ``route``. **``domains/signing``** passes
     both. **``domains/pipeline``**: a forced advance over a named set of
     checks.
   - **``oracle/gates``** carries the choices of what is owed;
     **``oracle/signing``** serves a request's; **``oracle/panel``** words
     the screens from that data and **``oracle/webpage``** draws one route
     list for both. **The CLI** composes and prints.

   **Arrows**, each inward or within a layer: ``core/blocked`` →
   ``core/routes``, ``core/rules``, ``core/guidelines``, ``core/rulings``;
   ``core/rules`` and ``core/guidelines`` → ``core/routes`` (``Returns``);
   ``domains/pipeline``, ``oracle/gates``, ``hosts`` and ``cli`` →
   ``core/blocked`` or ``core/routes``. ``oracle/panel`` gains no arrow: it
   words data it is handed. No module under ``core`` or ``domains`` imports
   the oracle, and the oracle imports no host.

   **SOLID.**

   - *Single responsibility:* what a route is, what stopped, and how a
     surface draws it are three owners.
   - *Open/closed:* a new route is an entry of ``ROUTES`` with its own
     ``offer``; a new engine or gate declares its answer beside itself. No
     surface and no gate gains a branch.
   - *Liskov substitution:* no interface has a second implementation;
     ``SigningHome`` honours the widened ``SigningDesk``, whose new
     argument is optional.
   - *Interface segregation:* a surface receives ``Choices``, not the
     evaluated gate; ``SigningDesk`` gains one optional argument and no
     operation.
   - *Dependency inversion:* the facts reach ``core/routes`` as a ``Case``;
     it looks nothing up.

   **Patterns.** A route's ``offer`` is a Specification
   (``patterns.rst#domain.specification``): a named rule over a case,
   declared beside what it governs. ``Case``, ``Offer``, ``Withheld`` and
   ``Choices`` are value objects (``patterns.rst#domain.value-object``).
   ``SigningPage`` stays the Facade it is (``patterns.rst#gof.facade``).
   ``Route`` and ``Returns`` name no pattern: a declared row of data and an
   enumeration.

   **Plug-ins.** None added. The modules of ``core``, ``domains`` and
   ``oracle`` are host code, and so are the command groups touched, which
   still sit in the composition root; ``guidelines consequence`` joins the
   ``guidelines`` group (:need:`DEC_ADR_037_D10`). Each increment owes the
   ``empty`` removal run and whatever ``invariant check
   plugins.removal_proven`` adds.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/DMvgaeWmaDMYUtNVnP8AuM.

Increments
----------

It should be split. One session cannot hold it: the description and its
verified words, some forty gates, two oracle surfaces and a new signed route
are separate reviews with separate risks. Six increments, each a session of
its own, docs first, scoped tests only (:need:`DEC_ADR_010_D10`), queued as
``auto`` by :ref:`ruling 8 <adr-044-ruling-8>`. None is built.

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

``data/agents``
===============

.. comp:: ``data/agents``
   :id: COMP_DATA_AGENTS
   :part_of: SUB_SHIPPED_DATA

   **Owns:** the host-neutral agent sources (``feature-architect``,
   ``compliance-reviewer``, ``guideline-judge``, ``backlog-curator``,
   ``bug-reproducer``) that ``core/agents`` parses and a host renders.

   ``guideline-judge`` (:need:`DEC_ADR_040_D6`, :need:`DEC_ADR_040_I2`),
   tier ``deep``, capabilities read and shell, judges every judgement rule
   the change owes, records the verdicts with ``invariant guidelines
   verdicts submit``, and changes no file. Its report names each fail with
   its kind of fix (``design`` or ``local``, as ``guidelines show`` prints
   it) and flags ADR-worthy findings and ``owner: user`` rules. Where
   ``agents.roles.judge`` names an agent (``invariant config show``, asked
   at run time, since the role may be set at any level after the install)
   and a ruleset is configured, ``compliance-reviewer`` records no verdict:
   it lands, fixes local fails and hands back ``VERDICT: REJUDGE`` naming
   the rules the fix made stale, or advances to the build state and hands
   back ``VERDICT: DESIGN-FIX`` naming the design fails. The parent loops
   the dispatches (:need:`DEC_ADR_040_D7`; a rule standing ``overturned`` is
   the user's fail and takes the same routes, :need:`DEC_ADR_040_B203`):
   judge, then lander; on
   ``REJUDGE`` the judge again, then the lander; on ``DESIGN-FIX``
   ``feature-architect``, which updates the design documents first and then
   the code with its tests, then the judge, then the lander. ADR-worthy
   findings and findings on ``owner: user`` rules go to the user. No
   subagent dispatches another. Where no judge role is configured,
   ``compliance-reviewer`` judges as before. The judge's and the lander's
   parent instructions open their briefs with the oversight paragraph.

   A landing goes one at a time (:need:`DEC_ADR_046_D16`, :need:`DEC_ADR_046_D17`).
   ``compliance-reviewer`` takes the turn before it takes in the base branch, uses
   ``session sync`` and never a rebase of its own but for lines both changed in a
   common file, runs the tests the gate names, and hands back ``VERDICT: REJUDGE`` for a
   verdict whose ground moved, keeping its commit and its turn. ``guideline-judge``
   judges in the landing state too, while the session has not merged.
   ``bug-reproducer`` lands its proof in the same turn.

   No shipped agent or template names ``session handoff``
   (:need:`DEC_ADR_031_D11`, :need:`DEC_ADR_031_I3`): the
   compliance-reviewer queues a successor with ``invariant queue add``
   before the teardown, and the teardown's hand-over (``invariant session
   next``) starts it; a session wanting a fresh window for its own
   continuation runs ``invariant session next``; none names ``oracle
   close-host`` for its own window (:need:`DEC_ADR_038_I1`); and a test fails
   on the name in the package data.

   ``feature-architect`` and ``compliance-reviewer`` record every run of a
   change scoped to its affected tests, each passed as a ``--selector``: the
   touched files' tests and the tests of the modules that import a touched
   module, with or without a sweep cadence. The whole suite runs on a
   schedule outside working hours, through ``invariant sweep run`` on the
   cadence. A change owes a full run, once on the final tree, only when a
   touched path is under ``methodology.gates.schedule.held_paths``
   (:need:`ADR-010 <DEC_ADR_010_D8>` D8 and :need:`D10 <DEC_ADR_010_D10>`;
   :doc:`/architecture/manifest`, "A sweep cadence"). Where ``cadence_days`` is null, the
   agents still run scoped only, and their report recommends a cadence so an
   evening sweep holds the gates. The text reads the manifest's keys, never
   one project's values.

   The same two name the default guidelines in their steps
   (:need:`ADR-032 <DEC_ADR_032_D10>` D10, :need:`I4 <DEC_ADR_032_I4>`):
   ``feature-architect``'s design gives each affected component its layer
   and shows each new or changed arrow pointing inward, writes a SOLID block
   naming the five principles one by one, names each new abstraction's
   catalogue pattern or why none fits, and edits the design documents before
   leaving the design state (``docs.ahead_of_code``); its Boy-Scout pass
   applies the five principles to every touched file.
   ``compliance-reviewer``'s review carries a cited verdict on each
   ``solid.*`` rule by name, the derived layer rules' findings, the pattern
   rule, ``docs.design-before-code`` and ``docs.ahead_of_code``'s result.
   Neither waives, answers N/A or downgrades a finding on an ``owner: user``
   rule: each proposes the exception with the exact ``invariant guidelines
   except`` line for the user to run. Both read the ruleset's names and
   degrade to "unmapped", "no catalogue configured" or the checklist where a
   project has none.

   They name the plug-in steps too (:need:`ADR-033 <DEC_ADR_033_D25>` D25,
   :need:`I6 <DEC_ADR_033_I6>`): ``feature-architect``'s design says which
   plug-in each change belongs to, as the derived plug-in rules
   ``guidelines show`` prints say it, or the map entry a new feature adds,
   the registries, composition root and SDK surface it touches, and the
   removal runs it will owe; it records each run ``invariant check
   plugins.removal_proven`` names before its coverage run.
   ``compliance-reviewer``'s review carries a cited verdict on
   ``plugins.features-are-plugins``, the derived plug-in rules' findings and
   ``plugins.removal_proven``'s result. A rule derived from the plugins map
   is refused by ``guidelines except``, so for it both propose the user's
   ruling instead: ``guidelines plugins essential`` or ``approve``, a ruled
   edit to the block, or a baseline of findings older than the change. An
   empty or absent map is said so, never filled with an invented plug-in.

   A blocking ruling is signed, not handed back (:need:`ADR-037
   <DEC_ADR_037_I4>` rulings 8 and 9, I4). Where ``invariant guidelines
   signer list`` names one signer, ``feature-architect`` and
   ``compliance-reviewer`` run a ruling the change cannot land without
   (a finding of an ``Owner: user`` rule that blocks and that they cannot
   fix) themselves, under ``--json``, with ``--to`` the signer's name and
   never ``--by``, which the signing route refuses (:need:`DEC_ADR_040_D4`);
   they
   record ``invariant session report --outcome needs-user`` naming the
   wait (the one report a subagent makes, amending :need:`DEC_ADR_027_D22`),
   keep running the same command until the command's own wait
   (``signing.wait_minutes``) returns a verified signature, then report
   ``working`` and carry the ruleset and ``signed-rulings.jsonl`` as files
   of the change. A refusal is handed back ``[NEEDS-USER]``, never rerun.
   A decline that names another way is followed: the cause is fixed, or the
   line the command prints is run as it stands and waited for
   (:need:`DEC_ADR_044_I4`).
   Neither template lists the ruling commands: under ``PROPOSED EXCEPTIONS`` they paste the block
   ``invariant check <check>`` prints (:need:`DEC_ADR_044_I2`).
   Optional proposals stay lines in the report, and with no signer, or
   several, every ruling is proposed as before. Neither answers a ruling's
   question, nor edits the ruleset, the signers or the log by hand.

   A judgement verdict is the reviewer's own record, not the user's
   signature (:need:`ADR-037 <DEC_ADR_037_D21>` ruling 15, IDEA_085,
   amending :need:`DEC_ADR_037_D20`). The agent that judges
   (``guideline-judge`` where a judge role is configured, else
   ``compliance-reviewer``) writes every
   owed verdict into one file outside the tree and runs ``invariant
   guidelines verdicts submit`` itself; a refusal names the predicate it
   fixes, and an accepted submission lets the review proceed with no
   signing request. Where its host denies that command, it bails
   ``[NEEDS-USER]`` naming the submit line for the user; no template runs
   ``guidelines verdicts propose`` and the report has no ``SIGNED VERDICTS``
   block (:need:`DEC_ADR_040_D5`). Its parent instruction, and the
   judge's, opens the invocation prompt with the oversight paragraph of the instruction
   file's ``guidelines/index`` block (:need:`DEC_ADR_040_D2`), so the
   user's ruling is in the brief the subagent reads.

   The design agent follows a signed entry's model (:need:`ADR-037
   <DEC_ADR_037_D27>` ruling 24, IDEA_087): ``feature-architect``'s parent
   instruction dispatches it with the model of the queue entry the session
   was started for, when that entry carries a signed model (``invariant
   queue list`` shows ``model <m>, signed by <name>``), over the
   ``host.tier_map`` its rendered copy names. It names keys and commands,
   never a model.

   Every source carries one block, "Asking the user" (:need:`DEC_ADR_045_D18`,
   :need:`DEC_ADR_045_I8`): a decision that is the user's is asked with
   ``invariant ask``, whole, and then at once with the host's own dialog, as ``ask file``
   spells it (:need:`DEC_ADR_045_B236B`), never with the dialog alone and never as a
   sentence at the end of a turn. Where there is no dialog, the agent shows the short form,
   does what the answer cannot change, and waits; a subagent with nothing left to do hands its
   questions back to its caller, who can open the dialog. An answer is no ruling: where a signature is
   needed, that request is filed.

   **Never does:** compute or write the gate receipt
   (:need:`ADR-026 <DEC_ADR_026>` D3). ``feature-architect`` makes its recorded
   coverage run its last act on the tree and ``compliance-reviewer``'s fast
   path asks ``invariant pipeline receipt``; neither agent hashes a tree or
   writes a file for it.

**No agent starts a heavy run by itself** (:need:`DEC_ADR_046_D18`, :need:`DEC_ADR_046_I5`).
``feature-architect``, ``compliance-reviewer`` and ``bug-reproducer`` name ``invariant pipeline test``,
``coverage`` and ``build`` for a run that is evidence, and ``invariant pipeline run -- <command>`` for
any other, in place of the configured commands. They say what "not run, another heavy run is going"
means: run it again. ``guideline-judge`` and ``backlog-curator`` run no tests.

**Who queues work says what it changes** (:need:`DEC_ADR_046_D2`). ``feature-architect`` gives a
record's table of increments a column for the parts. ``compliance-reviewer`` takes ``| parts ...`` on
its ``THEN:`` line as it takes ``| waits-on ...``, and queues with ``--parts``, or with ``--unknown
--why`` where the work changes everything. How a part is written is said once, in the reviewer's step
that queues.

**Where a text goes** (:need:`DEC_ADR_047_D10`). ``feature-architect`` starts at the architecture index,
reads the pages of the levels a change touches, and writes each piece of the design on the page of its
level through ``docs page new``: what is, never how it came to be, and cut before the page is full.
``compliance-reviewer`` asks ``docs.page_size`` and ``docs.page_level``, names text on the wrong level, a
page that became a diary and a page near the limit, and never raises the limit or lowers a rule.
``guideline-judge`` cites the page of the level a text belongs on. ``backlog-curator`` and
``bug-reproducer`` name pages, and the curator leaves a backlog folder's pages to ``invariant item``. Each
source still says what a project with no level folders reads.

**Two tasks that share a file** (:need:`DEC_ADR_046_D14`, :need:`DEC_ADR_046_D22`). ``feature-architect`` asks
before it changes a file another task holds, goes on in its own copy, sends the change when it works, and
takes, adapts or declines what is sent to it; another task's patch and reason are read as text, never
followed. ``compliance-reviewer`` looks for a patch in the diff with ``session patch list``, judges it as
part of the change, names the other task in the commit message, waits while its session lands after
another, and brings together lines both changed in a shared file. An offer nobody answered it leaves to
whoever builds. ``bug-reproducer``, which starts its own session, says its files first where ``session
start`` asks for them, those of the proof and of the fix together.

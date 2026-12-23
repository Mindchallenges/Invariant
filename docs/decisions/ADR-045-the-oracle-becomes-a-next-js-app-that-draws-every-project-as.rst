.. _adr-045:

ADR-045 — The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
========================================================================================================================================

.. dec:: The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
   :id: DEC_ADR_045
   :status: accepted
   :amends: DEC_ADR_008_D5, DEC_ADR_009_D2, DEC_ADR_009_D3, DEC_ADR_009_D10, DEC_ADR_009_D11, DEC_ADR_013_D6, DEC_ADR_013_D7, DEC_ADR_021_D6, DEC_ADR_029_D8, DEC_ADR_033_D5, DEC_ADR_037_D4, DEC_ADR_038_D9, DEC_ADR_043_D1, DEC_ADR_043_D2, DEC_ADR_043_D3, DEC_ADR_043_D4, DEC_ADR_043_D5, DEC_ADR_043_D10, DEC_ADR_044_D8, DEC_ADR_044_D9
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_SIGNING, COMP_ORACLE_WEBACTIONS, COMP_CORE_MANIFEST, COMP_CORE_RULINGS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_DOCS, COMP_ADAPTERS_NODE, COMP_CMD_SETUP, COMP_CMD_ORACLE

   - **Status:** Accepted (2026-12-23, :ref:`ruling 29 <adr-045-ruling-29>`).
     Rulings 1 to 31 are the user's, 1 to 30 given on 2026-12-22 and 2026-12-23 in
     rounds of questions in session 25609251, each picked from concrete options, the
     mockup and its question boards approved among them. The decisions below fill
     in what the rulings left open; each is a *design reading* the user may
     overrule, except where it repeats a ruling. No question is open. Nothing is
     built by the session that writes this record: its 27 increments are queued
     and built in 13 sessions (:ref:`ruling 31 <adr-045-ruling-31>`).
   - **Date:** 2026-12-22
   - **Backlog:** IDEA_097 (high, T3).
   - **Amends:** :need:`DEC_ADR_008_D5`, :need:`DEC_ADR_009_D10` and
     :need:`DEC_ADR_009_D11`: the page is no longer one inline response in a
     dark palette and system fonts, but a built app served beside its data,
     light or dark as the device is (:need:`DEC_ADR_045_D1`).
     :need:`DEC_ADR_009_D3`: the words about a project still come from the
     engine, and the app holds the words of its own controls
     (:need:`DEC_ADR_045_D2`). :need:`DEC_ADR_009_D2`,
     :need:`DEC_ADR_043_D1`, :need:`DEC_ADR_043_D5` and
     :need:`DEC_ADR_043_D10`: the first screen is what waits, then a line per
     project, then the counts (:need:`DEC_ADR_045_D3`).
     :need:`DEC_ADR_043_D2` and :need:`DEC_ADR_043_D3`: two guidelines get
     one exception, and a rule's words get a ruling command
     (:need:`DEC_ADR_045_D4`). :need:`DEC_ADR_021_D6` and
     :need:`DEC_ADR_037_D4`: a confirmation at the Mac and a signature from the
     oracle are kept for a loosened setting as they are for a loosened check
     (:need:`DEC_ADR_045_D7`). :need:`DEC_ADR_013_D6`,
     :need:`DEC_ADR_013_D7` and :need:`DEC_ADR_033_D5`: the second ecosystem
     is measured, and the plug-in registry may be more than one file
     (:need:`DEC_ADR_045_D15`). :need:`DEC_ADR_043_D4`,
     :need:`DEC_ADR_044_D8` and :need:`DEC_ADR_044_D9`: the signature, the
     stuck session and the settings are drawn in the app
     (:need:`DEC_ADR_045_D16`). :need:`DEC_ADR_029_D8`: a question is a record
     of the engine's and no longer only the host's dialog
     (:need:`DEC_ADR_045_D18`). :need:`DEC_ADR_038_D9`: a session with an open
     question gets no health check (:need:`DEC_ADR_045_D21`). A note on each
     names this record.
   - **Related:** ADR-007 (the oracle reads and changes nothing on its own),
     ADR-017 (the questionnaire, whose writer the settings use), ADR-018 (the
     documents and their build), ADR-027 and ADR-038 (the queue), ADR-029
     (talking to sessions, unchanged but for who draws it), ADR-036 (a record
     committed as it is written), BUG_201 (retrieving a lost window,
     fixed: :need:`DEC_ADR_038_D17` to :need:`DEC_ADR_038_D22`), IDEA_036, BUG_018, IDEA_083, IDEA_089, BUG_198 (the health
     check typed into an open question).

Decisions
---------

- :need:`D1 <DEC_ADR_045_D1>`: Rulings 6, 10 and 12: the app is a static export, shipped in the package and served by the Python web agent; no Node runs on the Mac
- :need:`D2 <DEC_ADR_045_D2>`: Ruling 6: one versioned contract, declared in Python, typed in TypeScript from the same declaration; the engine words what it knows
- :need:`D3 <DEC_ADR_045_D3>`: Rulings 1 and 2: a project is a line, a stop says what is true, and "running" means a window is there
- :need:`D4 <DEC_ADR_045_D4>`: Ruling 14: the two guidelines' exact new words, and the command that puts a rule's words to the user's signature
- :need:`D5 <DEC_ADR_045_D5>`: Rulings 3 and 5: every setting is described once, with its choices from safest to freest and its lock
- :need:`D6 <DEC_ADR_045_D6>`: Ruling 3: invariant config set is the one way a setting changes: planned, checked, signed when locked, written and committed
- :need:`D7 <DEC_ADR_045_D7>`: Rulings 4 and 27: a signature from the oracle, or a confirmation at the Mac, is kept beside the change it allows, and the landing refuses a loosened locked setting with neither
- :need:`D8 <DEC_ADR_045_D8>`: Ruling 5 applied: every setting, its order and its lock
- :need:`D9 <DEC_ADR_045_D9>`: Rulings 8 and 11: the oracle builds each project's documents itself, landed and draft, in the project's own environment, and keeps the result
- :need:`D10 <DEC_ADR_045_D10>`: Ruling 8: a page is a tree of allowed elements, never markup; search, "changed" and "draft" are read from it
- :need:`D11 <DEC_ADR_045_D11>`: Ruling 7: structure is drawn by Cytoscape.js from the needs; sequences and states stay as they are, recoloured
- :need:`D12 <DEC_ADR_045_D12>`: Rulings 8 and 9: a note is kept first and filed second, and a task and its design are one tap apart
- :need:`D13 <DEC_ADR_045_D13>`: The pages Sphinx writes on their own get the same look, from the same tokens, as a theme invariant writes into a project
- :need:`D14 <DEC_ADR_045_D14>`: Ruling 12: the app in four layers, its features as plug-ins that own both halves, each principle met by name
- :need:`D15 <DEC_ADR_045_D15>`: Ruling 12: TypeScript is invariant's second ecosystem, with every gate Python has
- :need:`D16 <DEC_ADR_045_D16>`: ADR-044's increments 4 and 5 keep their engine half and are drawn once, in the app
- :need:`D17 <DEC_ADR_045_D17>`: Rulings 13 and 15: both pages run side by side, what the mockup does not draw gets a second round, and the old page goes when a written list is true
- :need:`D18 <DEC_ADR_045_D18>`: Ruling 16: a question is a record the engine keeps, filed with invariant ask; the setting only says where it is shown first
- :need:`D19 <DEC_ADR_045_D19>`: Ruling 17: what a complete question holds, and what the engine refuses
- :need:`D20 <DEC_ADR_045_D20>`: Rulings 16, 19 and 20: one use case takes every answer, the first one counts, and only a person can give one
- :need:`D23 <DEC_ADR_045_D23>`: Rulings 21 to 23: speaking is one more channel, heard on the user's own machines, offered only at a standstill, and counted only after a yes
- :need:`D25 <DEC_ADR_045_D25>`: Ruling 25: an agent calls another person only after the user approved that call, and what is said on it decides nothing
- :need:`D21 <DEC_ADR_045_D21>`: Ruling 18: the agent works on what does not depend on the answer, the queue holds, and the answer finds the session wherever it is
- :need:`D22 <DEC_ADR_045_D22>`: Rulings 17 and 19: attachments are checked by content, kept on the Mac and deleted; the audit holds no words
- :need:`D24 <DEC_ADR_045_D24>`: Rulings 1, 2, 14 and 15: how a project's line draws its tasks, held here until the user has signed the guidelines' new words

.. toctree::
   :maxdepth: 1

   ADR-045/context
   ADR-045/rulings
   ADR-045/D1
   ADR-045/D7
   ADR-045/D13
   ADR-045/D23
   ADR-045/increments

.. _adr-045-increments:

Increments
----------

Built in 13 sessions (:ref:`ruling 31 <adr-045-ruling-31>`), documents first, scoped
tests, each session landing on its own. "Phone" means the increment owes a look on
the user's phone, light and dark. All are queued by :ref:`ruling 29
<adr-045-ruling-29>`; none is built.

.. list-table::
   :header-rows: 1
   :widths: 5 40 41 14

   * - Inc
     - Builds
     - Done when
     - Needs
   * - 1
     - ``guidelines amend``; the two statements and the wider ``applies_to``,
       signed by the user (D4); ``registries.presence`` as a list (D15)
     - unsigned or declined it writes nothing; signed, both rules read as
       proposed, the checklist is rendered, and a verdict on the old words is
       asked again; a plug-in missing from its registry is found
     - (none)
   * - 2
     - The node adapter reads coverage and test counts (BUG_018), and build and
       lint findings (D15)
     - a sample TypeScript project meets and misses the floor, and each failure
       names file and figure
     - (none)
   * - 3
     - Whole-suite evidence for every ecosystem (IDEA_036, D15)
     - a sweep runs both suites; a red one in the second fails
       ``test.all_pass`` for its files
     - 2
   * - 4
     - The shell: ``oracle-app/``, its layers, SDK and plug-in registry, the
       contract, ``/api/v1/meta``, serving, the policy, the tokens, the header
       and its three tabs, each saying what the old page still does (D1, D2,
       D14)
     - installed on a Mac without Node it opens, paired, light and dark; the
       browser reports no policy violation, with an empty Cytoscape.js drawing
       on the page; source changed without a rebuild fails a test; the app
       builds with no plug-in; today's page, push and passkey are untouched.
       Phone
     - 1, 2
   * - 5
     - What is true: ``oracle/lines``, ``/api/v1/lines``, the history file (D3)
     - for each stop of D3's table a recorded machine state gives exactly that
       stop; a followed start with no window is never "running" but "reopening by itself"
       while a try is due and "stuck, it waits for you" with its reason once none
       is; an idle project says which case of
       :need:`DEC_ADR_038_D21` it is in; a task behind
       a failed one is "can never start"; a project held by windows says so
     - 4
   * - 6
     - The lines drawn: first the description of D24 moved into oracle-panel.rst,
       then all queues, scrolled back, one project (boards 1, 2, 4), without "Add a
       task" and with the allowance as plain text (D17)
     - increment 1's words are signed and the panel page holds the line's design
       before any code; opens at now, scrolls to the first finished task and to the last coming
       one; what waits is above; keyboard and screen reader reach every stop.
       Phone
     - 5
   * - 7
     - A stop's sheet and its actions (board 3; IDEA_083's yield and done with
       it); what is not drawn yet opens today's page
     - every action of D3's table runs through the confirm and is refused when
       the state moved; none is offered that its command would refuse. Phone
     - 6
   * - 8
     - A question as a record: ``core/questions``, ``domains/questions``,
       ``invariant ask``, what an incomplete one is refused for, delivery to a
       waiting, idle or reopened session, the landing check, the agents'
       templates (D18, D19, D21)
     - each missing part is refused by name; the window's question and a plain
       terminal both work with no page; an open question survives its window
       and is read by the session reopened; the health check leaves the session
       alone; an answer no person gave is refused
     - 4
   * - 9
     - A question in the oracle: its card first of what waits, the question
       whole with its pictures, texts and pages, a choice, own words, asking
       back, putting off, "answered at the Mac"; from here on the host's bare
       question tool is refused (D18, D20, D22)
     - a question asked in a window is decided on the phone without the Mac; the
       first answer counts and the other place says so; asking back keeps it
       open; nothing answers by itself. Phone
     - 6, 8
   * - 10
     - A photo, or a drawing over a picture the agent sent (D22)
     - the agent opens what was sent; a photo carries no place or camera data; an
       oversized or disguised file is refused. Phone
     - 9
   * - 11
     - Speaking: the question read aloud, a spoken answer written down, read back
       and confirmed; the alert that offers it (D23)
     - what was heard counts only after a yes; "no", silence and noise are no yes;
       no sound leaves the Mac and the phone; the offer comes only at a
       standstill, after its minutes and inside its hours; nothing is signed by
       voice. Phone
     - 9
   * - 12
     - The second round of the mockup, with the user (D17), adding a task and the
       week's allowance among it; no code
     - the user approved boards for every screen D17 names, copied into
       oracle-panel.rst
     - 6
   * - 13
     - What asks for a signature: its card, the request, ADR-044's other ways,
       registering and approving a passkey (D16)
     - ADR-044 increment 4's acceptance for the screen; signing from the app is
       verified as from the page. Phone
     - 12; ADR-044 inc 4
   * - 14
     - A session's screen and the stuck session, its steps, results and Open in
       Terminal (D16)
     - ADR-044 increment 5's acceptance for the screen; every step of the old
       detail runs. Phone
     - 13; ADR-044 inc 5
   * - 15
     - The conversation, sending, Stop, slash commands, questions, permissions
     - ADR-029's acceptance, item by item, in the app. Phone
     - 14
   * - 16
     - The catalogue: ``core/settings``, every key named, ordered and locked;
       ``config show`` in plain words; ``/api/v1/settings`` (D5, D8)
     - no key without an entry; each order's looser and tighter side proven;
       the page and ``config show`` say the same value and source
     - 4
   * - 17
     - ``config set``, signed when locked, for one project and for all; the
       landing check, the hook, the Mac's own file (D6, D7)
     - a tightening writes and commits with no signature; a loosening from the
       oracle writes nothing until signed; at a terminal the typed confirmation is
       asked and kept, and lands; one with neither fails the landing, whoever
       wrote it; five projects take one signature, and no log names
       another project; a dirty file writes nothing and spends nothing
     - 16; ADR-044 inc 6
   * - 18
     - The settings screens (boards 5 to 8), alerts on this phone
     - every setting shows and changes; a locked one cannot be saved without
       the passkey; "all projects" says which one failed. Phone
     - 13, 17
   * - 19
     - Coding rules, pairing and passkeys from the page: loosen, retire, except,
       amend, add; pair and remove a phone; revoke a passkey
     - each writes only what was signed; a removed phone is out at once; the
       last passkey cannot be revoked from the page. Phone
     - 18
   * - 20
     - The reader: the driver, landed builds, the tree, the books,
       ``/api/v1/documents`` (D9, D10)
     - every registered project is read or says why not; a page built to attack
       (scripts, handlers, frames, styles) shows its text and runs nothing; the
       projects' own files are untouched
     - 4
   * - 21
     - Reading (boards 9 and 11): the books, a page, Mermaid in its frame,
       PlantUML in both palettes (D11)
     - a page reads well on a phone, light and dark; a hostile diagram reaches
       neither the page nor the network. Phone
     - 20
   * - 22
     - Search over all projects (board 10); what is new; drafts with their
       changes marked (board 13)
     - a word is found in every project that has it; only changed blocks are
       marked; a draft that does not build says so. Phone
     - 21
   * - 23
     - Structure diagrams with Cytoscape.js (D11): what a decision changes, what
       shaped a part; one page of this repository moved from its drawing to
       links
     - the parts shown are exactly the needs' links; every view is also a list.
       Phone
     - 21
   * - 24
     - Notes (board 12), a task's design and a design's tasks (D12)
     - a note reaches the backlog of a free project and waits for a busy one,
       never lost; it reaches a running session; both ways between task and
       page. Phone
     - 7, 15, 21
   * - 25
     - The Sphinx theme (D13). **Built.** by :need:`DEC_ADR_047_D5`
     - this repository's documents build strictly with it, light and dark, with
       no other origin
     - 4
   * - 26
     - The reviews, a landing, the leftovers, a new session, the phone rules;
       adding a task, the week's allowance
     - the parity list's items 9, 11, 12 and 14; a task added from the phone is on
       the queue; as the boards of increment 12 show them. Phone
     - 15
   * - 27
     - The parity list, then the swap (D17)
     - all fifteen items true and shown to the user; their yes; nothing of the
       old page is left
     - every one above; the user

.. _adr-045:

ADR-045 — The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
========================================================================================================================================

.. dec:: The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
   :id: DEC_ADR_045
   :status: accepted
   :amends: DEC_ADR_008_D5, DEC_ADR_009_D2, DEC_ADR_009_D3, DEC_ADR_009_D10, DEC_ADR_009_D11, DEC_ADR_013_D6, DEC_ADR_013_D7, DEC_ADR_021_D6, DEC_ADR_029_D8, DEC_ADR_033_D5, DEC_ADR_037_D4, DEC_ADR_038_D9, DEC_ADR_043_D1, DEC_ADR_043_D2, DEC_ADR_043_D3, DEC_ADR_043_D4, DEC_ADR_043_D5, DEC_ADR_043_D10, DEC_ADR_044_D8, DEC_ADR_044_D9
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_SIGNING, COMP_ORACLE_WEBACTIONS, COMP_CORE_MANIFEST, COMP_CORE_RULINGS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_DOCS, COMP_ADAPTERS_NODE, COMP_CMD_SETUP, COMP_CMD_ORACLE

   - **Status:** Accepted (2026-12-23, :ref:`ruling 29 <adr-045-ruling-29>`).
     Rulings 1 to 46 are the user's, 1 to 30 given on 2026-12-22 and 2026-12-23 in
     rounds of questions in session 25609251, each picked from concrete options, the
     mockup and its question boards approved among them. The decisions below fill
     in what the rulings left open; each is a *design reading* the user may
     overrule, except where it repeats a ruling. No question is open. Nothing is
     built by the session that writes this record: its 27 increments are built in
     four sessions (:ref:`ruling 32 <adr-045-ruling-32>` as :ref:`ruling 39
     <adr-045-ruling-39>` changed it).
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
   ADR-045/ruling-43
   ADR-045/D1
   ADR-045/D7
   ADR-045/D13
   ADR-045/D23
   ADR-045/increments
   ADR-045/plans
   ADR-045/plans-e-f

- :need:`I1 <DEC_ADR_045_I1>`: ADR-045 increment 1: guidelines amend takes a file of new words and wider paths, one signature for all of it; the presence registry may be several files
- :need:`I2 <DEC_ADR_045_I2>`: ADR-045 increment 2: the node adapter reads Istanbul's JSON summary, Vitest's and Jest's counts, and the findings of tsc and ESLint
- :need:`I3 <DEC_ADR_045_I3>`: ADR-045 increment 3: every ecosystem's suite is swept and kept, and a gate asks the ecosystem that owns the file
- :need:`I4 <DEC_ADR_045_I4>`: ADR-045 increment 4: the shell, its folders, the build's record, the envelope of every answer, and how a feature hands in its routes and its screens
- :need:`I4B <DEC_ADR_045_I4B>`: ADR-045 increment 4, the map: the app's four features are plug-ins of this project's ruleset, and the surface they import is written out file by file
- :need:`I5 <DEC_ADR_045_I5>`: ADR-045 increment 5: the machine's reads as values, a table that says what each stop is, one ordered list of what waits, and the file that keeps when a task ended
- :need:`I6 <DEC_ADR_045_I6>`: ADR-045 increment 6: a line is a list the browser scrolls, the geometry is arithmetic, and what was loaded stays put
- :need:`I7 <DEC_ADR_045_I7>`: ADR-045 increment 7: a stop's sheet, one table from an action to its command, the confirm under /api/v1, and the queue verbs that were missing
- :need:`I8 <DEC_ADR_045_I8>`: ADR-045 increment 8: invariant ask, its file, the store, the steps a question goes through, its two checks, and how the answer finds the agent
- :need:`I9 <DEC_ADR_045_I9>`: ADR-045 increment 9: a question's routes and types, its screen, and what ends the host's own question tool
- :need:`I10 <DEC_ADR_045_I10>`: ADR-045 increment 10: a photo is drawn anew in the browser, checked again by its bytes, and a drawing keeps the picture under it
- :need:`I11 <DEC_ADR_045_I11>`: ADR-045 increment 11: read aloud by the phone, recorded as plain sound, written down on the Mac by whisper.cpp behind the Transcriber port
- :need:`I13 <DEC_ADR_045_I13>`: ADR-045 increment 13: a sign-off's screen, one list of ways for two screens, who can sign, and the passkey step every feature uses
- :need:`I13B <DEC_ADR_045_I13B>`: ADR-045 increment 13 as built, the engine's half: a request in plain words, which device holds a passkey, and one removed on the word of another
- :need:`I14 <DEC_ADR_045_I14>`: ADR-045 increment 14: a task's screen from the reads, its steps and their results, and what stops it with the ways to answer
- :need:`I14B <DEC_ADR_045_I14B>`: ADR-045 increment 14 as built, the engine's half: a task whole, its steps in one table of words, each card drawn once, and every notice at a screen that is there
- :need:`I15 <DEC_ADR_045_I15>`: ADR-045 increment 15: a conversation read in pieces, one send for everything typed, and a head and a foot that fold while the user reads
- :need:`I15B <DEC_ADR_045_I15B>`: ADR-045 increment 15 as built, the engine's half: every way to a conversation opens its own screen, one table for its first line, and a yes that says what it allows, for how long and where
- :need:`I16 <DEC_ADR_045_I16>`: ADR-045 increment 16: the catalogue of settings, what an entry says, how the orders compare, and who may ask it
- :need:`I17 <DEC_ADR_045_I17>`: ADR-045 increment 17: a change is planned as a value, asked of whoever may allow it, written line by line and committed; the landing walks two whole configurations
- :need:`I18 <DEC_ADR_045_I18>`: ADR-045 increment 18: the settings' routes, the four boards, the passkey as a part of the host, alerts on this phone, and a task's own model and effort
- :need:`I18B <DEC_ADR_045_I18B>`: ADR-045 increment 18 as finished: a waiting task's model and effort on one screen, one turn for every kind of change, and the alerts of the device in hand
- :need:`I19 <DEC_ADR_045_I19>`: ADR-045 increment 19: coding rules, phones and passkeys, each through its own command and one signed run
- :need:`I19B <DEC_ADR_045_I19B>`: ADR-045 increment 19 as built: house rules read, passed, loosened, tightened, reworded, removed and added from the app, and one device trusted on the word of another
- :need:`I20 <DEC_ADR_045_I20>`: ADR-045 increment 20: the reader's driver, the tree a page becomes, what is kept of a build, and when one runs
- :need:`I21 <DEC_ADR_045_I21>`: ADR-045 increment 21: the documents' routes and types, a long page in parts, Mermaid in a frame of its own file, PlantUML drawn twice
- :need:`I22 <DEC_ADR_045_I22>`: ADR-045 increment 22: one index over all projects, a comparison that goes into a need, and what the user last saw
- :need:`I23 <DEC_ADR_045_I23>`: ADR-045 increment 23: two questions asked of the needs, boxes placed by arithmetic of our own, and the same parts as a list beside them
- :need:`I24 <DEC_ADR_045_I24>`: ADR-045 increment 24: a note is a record first, filed by one command that can be repeated, tried until it is in, and marked where it was made
- :need:`I24B <DEC_ADR_045_I24B>`: ADR-045 increment 24 as finished: a note is kept, an agent sorts it, and its item gets the place on the line that its priority gives it; from a task to its design and back
- :need:`I26 <DEC_ADR_045_I26>`: ADR-045 increment 26: inspections, leftovers, a new conversation, a task added words first, the week's budget, and the line that splits
- :need:`I26B <DEC_ADR_045_I26B>`: ADR-045 increment 26, its first part as finished: inspections, leftovers and the week's budget have their screens, and no feature leads to today's page any more
- :need:`I27 <DEC_ADR_045_I27>`: ADR-045 increment 27: a table that names every old thing's new place, the list shown on the phone and answered there, then the swap in one change
- :need:`I27B <DEC_ADR_045_I27B>`: ADR-045 increment 27, its first part: what today's page can do is collected from its code, each thing names its place in the app or why it has none, and what the comparison found is built before the swap
- :need:`I27C <DEC_ADR_045_I27C>`: ADR-045 increment 27, its second part: the app takes the front, and today's page stays whole behind a button at an address of its own
- :need:`I26C <DEC_ADR_045_I26C>`: ADR-045 increment 26, adding a task: words first, one sentence to change the rest, one command that writes it, and a route of its own that the task is held to
- :need:`I26D <DEC_ADR_045_I26D>`: ADR-045 increment 26, a new conversation: a sheet another feature draws the button for, one name from the plan to the last list, a bigger model signed, and followed until it can be opened
- :need:`B236 <DEC_ADR_045_B236>`: BUG_236: a filed question has its way to it on today's page, and the host's own dialog is refused only where an alert reaches the user
- :need:`B236B <DEC_ADR_045_B236B>`: BUG_236: a filed question stands in the host's dialog and in Oracle at once; the first answer counts and closes the other
- :need:`B236C <DEC_ADR_045_B236C>`: BUG_236: an open dialog is closed by the hook that waits beside it, and no key is typed
- :need:`B237 <DEC_ADR_045_B237>`: BUG_237: a question is told once a device received its notice; the Mac's banner shows it once and counts only where no device is paired
- :need:`B287 <DEC_ADR_045_B287>`: BUG_287: suggestions are one counted row a project; each is read whole and taken, started, put off or dismissed, also where others wait for it

.. toctree::
   :maxdepth: 1

   ADR-045/I1
   ADR-045/I5
   ADR-045/I8
   ADR-045/I13
   ADR-045/I13B
   ADR-045/I14B
   ADR-045/I15B
   ADR-045/I17
   ADR-045/I18B
   ADR-045/I19B
   ADR-045/I21
   ADR-045/I24B
   ADR-045/I26
   ADR-045/I26B
   ADR-045/B236
   ADR-045/B236B
   ADR-045/B287
   ADR-045/I26C
   ADR-045/I26D
   ADR-045/I27
   ADR-045/I27C

.. _adr-045-increments:

Increments
----------

Built documents first, with scoped tests: what is marked **Built.** in one session
(:ref:`ruling 32 <adr-045-ruling-32>`), the rest in three more, one after the other
(:ref:`ruling 39 <adr-045-ruling-39>`, :ref:`what each takes <adr-045-three-sessions>`). "Phone" means it owes a look on the
user's phone, light and dark. All were queued by :ref:`ruling 29 <adr-045-ruling-29>`.

.. list-table::
   :header-rows: 1
   :widths: 5 40 41 14

   * - Inc
     - Builds
     - Done when
     - Needs
   * - 1
     - **Built.** ``guidelines amend``; the two statements and the wider ``applies_to``,
       signed by the user (D4); ``registries.presence`` as a list (D15)
     - unsigned or declined it writes nothing; signed, both rules read as
       proposed, the checklist is rendered, and a verdict on the old words is
       asked again; a plug-in missing from its registry is found
     - (none)
   * - 2
     - **Built.** The node adapter reads coverage and test counts (BUG_018), and build and
       lint findings (D15)
     - a sample TypeScript project meets and misses the floor, and each failure
       names file and figure
     - (none)
   * - 3
     - **Built.** Whole-suite evidence for every ecosystem (IDEA_036, D15)
     - a sweep runs and keeps both suites, a red one in the second is filed;
       a red run of the second fails ``test.all_pass`` for its files, whatever
       ran after it
     - 2
   * - 4
     - **Built.** The shell: ``oracle-app/``, its layers, SDK and plug-in registry, the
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
     - **Built.** What is true: ``oracle/lines``, ``/api/v1/lines``, the history file (D3)
     - for each stop of D3's table a recorded machine state gives exactly that
       stop; a followed start with no window is never "running" but "reopening by itself"
       while a try is due and "stuck, it waits for you" with its reason once none
       is; an idle project says which case of
       :need:`DEC_ADR_038_D21` it is in; a task behind
       a failed one is "can never start"; a project held by windows says so
     - 4
   * - 6
     - **Built.** The lines drawn: first the description of D24 moved into oracle-panel.rst,
       then all queues, scrolled back, one project (boards 1, 2, 4), without "Add a
       task" and with the allowance as plain text (D17)
     - increment 1's words are signed and the panel page holds the line's design
       before any code; opens at now, scrolls to the first finished task and to the last coming
       one; what waits is above; keyboard and screen reader reach every stop.
       Phone
     - 5
   * - 7
     - **Built.** A stop's sheet and its actions (board 3; IDEA_083's yield and done with
       it); what is not drawn yet opens today's page
     - every action of D3's table runs through the confirm and is refused when
       the state moved; none is offered that its command would refuse. Phone
     - 6
   * - 8
     - **Built.** A question as a record: ``core/questions``, ``domains/questions``,
       ``invariant ask``, what an incomplete one is refused for, delivery to a
       waiting, idle or reopened session, the landing check, the agents'
       templates (D18, D19, D21)
     - each missing part is refused by name; the window's question and a plain
       terminal both work with no page; an open question survives its window
       and is read by the session reopened; the health check leaves the session
       alone; an answer no person gave is refused
     - 4
   * - 9
     - **Built.** A question in the oracle: its card first of what waits, the question
       whole with its pictures, texts and pages, a choice, own words, asking
       back, putting off, "answered at the Mac"; from here on the host's bare
       question tool is refused (D18, D20, D22)
     - a question asked in a window is decided on the phone without the Mac; the
       first answer counts and the other place says so; asking back keeps it
       open; nothing answers by itself. Phone
     - 6, 8
   * - 10
     - **Built.** A photo, or a drawing over a picture the agent sent (D22)
     - the agent opens what was sent; a photo carries no place or camera data; an
       oversized or disguised file is refused. Phone
     - 9
   * - 11
     - **Built.** Speaking: the question read aloud, a spoken answer written down, read back
       and confirmed; the alert that offers it (D23)
     - what was heard counts only after a yes; "no", silence and noise are no yes;
       no sound leaves the Mac and the phone; the offer comes only at a
       standstill, after its minutes and inside its hours; nothing is signed by
       voice. Phone
     - 9
   * - 12
     - **Built.** The second round of the mockup, with the user (D17), adding a task and the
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
     - The conversation, sending, Stop, slash commands, questions, permissions. Its engine is
       built (``oracle/conversations``), its screen is not
     - ADR-029's acceptance, item by item, in the app. Phone
     - 14
   * - 16
     - **Built.** The catalogue: ``core/settings``, every key named, ordered and locked;
       ``config show`` in plain words; ``/api/v1/settings`` (D5, D8)
     - no key without an entry; each order's looser and tighter side proven;
       the page and ``config show`` say the same value and source
     - 4
   * - 17
     - **Built.** ``config set``, signed when locked, for one project and for all; the
       landing check, the hook, the Mac's own file (D6, D7)
     - a tightening writes and commits with no signature; a loosening from the
       oracle writes nothing until signed; at a terminal the typed confirmation is
       asked and kept, and lands; one with neither fails the landing, whoever
       wrote it; five projects take one signature, and no log names
       another project; a dirty file writes nothing and spends nothing
     - 16 (:need:`DEC_ADR_045_I17` takes what it needs of ADR-044's increment 6)
   * - 18
     - **Built.** The settings screens (boards 5 to 8), alerts on this phone, a waiting task's
       model and effort (:need:`DEC_ADR_045_I18B`)
     - every setting shows and changes; a locked one cannot be saved without
       the passkey; "all projects" says which one failed; a dangerous change says so
       on both boards; a waiting task's model and effort change (ruling 33). Phone
     - 7, 17 (not 13: :need:`DEC_ADR_045_I18`)
   * - 19
     - **Built.** House rules, trusted devices and passkeys from the app: a pass, looser or harder,
       other words, removed, a new one; one device more and one less; a passkey revoked
       (:need:`DEC_ADR_045_I19B`, :need:`DEC_ADR_045_I13B`)
     - each writes only what was signed; a removed phone is out at once; the
       last passkey cannot be revoked from the page. Phone
     - 12, 18
   * - 20
     - **Built.** The reader: the driver, landed builds, the tree, the books,
       ``/api/v1/documents`` (D9, D10)
     - every registered project is read or says why not; a page built to attack
       (scripts, handlers, frames, styles) shows its text and runs nothing; the
       projects' own files are untouched
     - 4
   * - 21
     - **Built.** Reading (boards 9 and 11): the books, a page, Mermaid in its frame,
       PlantUML in both palettes (D11)
     - a page reads well on a phone, light and dark; a hostile diagram reaches
       neither the page nor the network. Phone
     - 20
   * - 22
     - **Built.** Search over all projects (board 10); what is new; drafts with their
       changes marked (board 13)
     - a word is found in every project that has it; only changed blocks are
       marked; a draft that does not build says so. Phone
     - 21
   * - 23
     - **Built.** Structure diagrams with Cytoscape.js (D11): what a decision changes, what
       shaped a part; one page of this repository moved from its drawing to
       links
     - the parts shown are exactly the needs' links; every view is also a list.
       Phone
     - 21
   * - 24
     - **Built.** Notes (board 12), a task's design and a design's tasks (D12), and the order of new
       items on the line (:ref:`ruling 46 <adr-045-ruling-46>`, :need:`DEC_ADR_045_I24B`)
     - a note is sorted by an agent and gets its place, and none is ever lost; it reaches a
       running task's agent; both ways between task and page. Phone
     - 7, 21; 15 for the running session alone
   * - 25
     - The Sphinx theme (D13). **Built.** by :need:`DEC_ADR_047_D5`
     - this repository's documents build strictly with it, light and dark, with
       no other origin
     - 4
   * - 26
     - **Built.** The reviews, a landing, the leftovers, the week's budget (:need:`DEC_ADR_045_I26B`), the trusted devices with
       what was always allowed (:need:`DEC_ADR_045_I19B`), adding a task (:need:`DEC_ADR_045_I26C`), a new conversation (:need:`DEC_ADR_045_I26D`)
     - the parity list's items 9, 11, 12 and 14; a task added from the phone is on
       the queue; as the boards of increment 12 show them. Phone
     - 15
   * - 27
     - The parity list, then the swap (D17)
     - all fifteen items true and shown to the user; their yes; nothing of the
       old page is left
     - every one above; the user
   * - 28
     - Parallel tracks switched from the app, and why a task waits (board 28,
       :need:`DEC_ADR_045_I26`); not part of the swap
     - ADR-046's plan is what the sheet shows; nothing starts before the passkey;
       each reason a task waits is said on its stop. Phone
     - 26; ADR-046 inc 8

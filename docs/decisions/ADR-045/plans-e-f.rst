.. _adr-045-plans-e-f:

ADR-045: Who builds what, stages E and F
========================================

The last two build plans of :need:`DEC_ADR_045`, after :doc:`those of stages B to D <plans>`.

.. _adr-045-stages-e-f:

Stages E and F: who builds what
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Increments 13, 14, 15 and 26 with the screens of 19, then 27 (:need:`DEC_ADR_045_I13` to
:need:`DEC_ADR_045_I15`, :need:`DEC_ADR_045_I26`, :need:`DEC_ADR_045_I27`), by at most four builders at
once in one worktree. The rules of the stages before hold: a file has one owner in a wave, who needs a
line in another's file hands it over, nobody runs the whole suite, one command at a time on this Mac.

**What of ADR-044 is built here.** None of it is there yet. Its texts are read through
:ref:`ruling 37 <adr-045-ruling-37>` (:need:`DEC_ADR_045_I13`).

.. list-table::
   :header-rows: 1
   :widths: 8 50 42

   * - Its inc
     - Built here
     - Left to its own entry
   * - 1
     - all: ``core/routes``, ``core/blocked``, what each kind of check says follows, the three guideline
       checks' cases, the block and ``choices`` in a refusal and in ``check <rule>``
     - nothing
   * - 2
     - all: a title and what follows for every check, no way past in ``fixes``, the refusals at a merge, a
       move and a hook, the agents' templates
     - nothing
   * - 3
     - nothing: 4 and 5 do not rest on it. ``Follows.adds`` is there and null
     - all of it
   * - 4
     - all: ``choices`` beside the plan, the decline's ``route``, what the waiting command answers, the
       templates. Its screen is increment 13
     - nothing
   * - 5
     - all: ``choices`` in the gate cache, the message the engine words. Its screen is increment 14
     - nothing
   * - 6
     - one point: the way "Make this checkpoint only warn" is signed. Its command is ``config set
       enforcement.rules.<check> warn --to <signer> --reason …``, which increment 17 built with its
       record and its proof at the landing, so ``who`` is "You sign it" where a signer is registered
     - the signed forced advance and ``rules loosen --level``. Until then "Pass every checkpoint, this
       once" says "Only at the Mac", as board 19 draws it

**Before the first wave:**

- Stage B whole; of stage C ``oracle/signedruns``, the settings' screens and increment 19's routes; stage
  D but for the notes' last button.
- The parent takes the entries of ADR-044's increments 1, 2, 4 and 5 and of this record's 12 to 15, 19, 26
  and 27 off the line, or marks them as carried by this session, **before** anybody begins: the chain would
  start a second builder on the same files. ADR-046's own steps change ``core/rules``, ``domains/pipeline``,
  ``oracle/chainstep`` and ``core/queue`` too: whoever lands second takes the main branch in first.
- The parent moves boards 19 to 31 into oracle-panel.rst in the words of ruling 37, adds the stops that
  split, and names the new parts in the overview.

**Owned by one hand through both stages:**

.. list-table::
   :header-rows: 1
   :widths: 62 38

   * - Files
     - Owner
   * - this record and ADR-044, the architecture pages, ``ruleset.yaml``, ``invariant.yaml``, the backlog
       and the line of this project
     - the parent
   * - ``cli/main.py``, ``cli/commands/oracle/**``, ``tests/conftest.py``, ``tests/test_plugin_removal.py``;
       ``oracle/contract/**`` with ``oracle-app/contract/**`` and the types made from it, all of stage E in
       the first step; ``oracle/{web,routes,slots,reads,sessionreads,appaddress,hostcards,webactions,
       actionroutes,stepwords,signedruns,devices,notify,push,watcher,panel}``
     - lane 1
   * - ``core/{routes,blocked,rules,guidelines,verdicts,signing,signingstore}``, ``domains/{guidelines,
       signing,pipeline}``, ``oracle/{gates,signing}``, ``cli/commands/{pipeline,config}/**``,
       ``hosts/claude_code``, the profiles, the agents' templates
     - lane 2
   * - ``oracle/{talk,talkdrift,talkreads,startsession,chainview,deeds,chain,chainstep,usage,
       lines,stopkinds,stopsheet,linecards,linescreens,linewords}``,
       ``hosts/claude_code_talk``, ``core/queue``, ``domains/queue``, ``cli/commands/queue/**``,
       ``cli/{signed_entries,session_next}``
     - lane 3
   * - the app's ``sdk/``, ``ui/``, ``use-cases/``, ``adapters/``, ``app/``, ``scripts/``, ``package.json``
       and its lock, ``plugins/registry.ts``, ``oracle/appfiles``
     - lane 4
   * - the built files
     - nobody by hand: lane 1 builds them at the end of a wave

**Wave 1: the grounds.** Lane 1's first step, the contract, comes before all; lanes 2 and 3 need only its
shared types.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files, besides those above
     - Proves
   * - 1, facts and words (14)
     - first the contract: ``signing``, ``tasks``, ``conversations``, ``reviews``, ``adding``, ``budget``,
       what increment 19's lacks, and what moves to ``shared``. Then ``sessionreads``, ``stepwords`` and the
       wording, ``appaddress`` and each notice's address, ``screens`` in ``slots``, ``hostcards``; their tests
     - the settings' schema keeps its bytes; each recorded row gives its facts; a sheet from the app has no
       word of the old page and the old page none of the app's; every notice leads somewhere that is there;
       an action to a screen nobody has is not drawn
   * - 2, the ways (ADR-044, 1 and 4)
     - ``tests/test_adr_044_{routes,blocked,signature_routes}.py``
     - its own acceptance of both, but for the screen
   * - 3, the entry and the talk (15, 26, engine)
     - ``methodology`` of an entry beside increment 18's ``effort``, ``--brief-file``, ``lane_for``, the launch's line;
       ``earlier`` and ``key`` of the seam, ``talkreads``, ``about``; ``opens`` of a stop and the lines' own
       actions on a task; ``tests/test_oracle_talk_pieces.py``,
       ``tests/test_queue_routes.py``
     - fewer checkpoints without a yes write nothing; a signature that no longer holds starts on the
       project's own; a weaker lane is refused at the start of a run; forty more entries join without a gap
       or a double, over a transcript that grows meanwhile; the old page's conversation reads the same
   * - 4, the app's ground (13, 15)
     - ``ui/parts/{Ways,Follows,PasskeyStep,Row}``, ``use-cases/change``, ``create`` of the passkey, taking
       both out of ``plugins/settings/``; the worker's move to an address; empty ``plugins/{signing,sessions,
       reviews}`` with their entries
     - the settings work as before on the host's step; a permanent effect is seen with nothing opened; a key
       is made only in the tap; the app builds without each of the three

**Wave 2: sign-offs, tasks, conversations.** Waits for wave 1 and one build of it.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, sign-offs (13)
     - ``oracle/signoffs``, ``plugins/signing/**``; ``tests/test_oracle_signoffs.py``
     - increment 13's row; board 19's six states; asking for another way writes nothing and reaches the
       waiting command; a table without a command shows its lines; "It is not mine" ends the key
   * - 2, every check and the stuck task (ADR-044, 2 and 5)
     - ``tests/test_adr_044_{engine_gates,stuck_session}.py``
     - its own acceptance of both, but for the screen
   * - 3, tasks and conversations, engine (14, 15)
     - ``oracle/{tasks,taskscreen,taskwords,taskcards,conversations}``; their tests
     - each recorded session gives its screen, its card and its step; ADR-029's acceptance over the routes;
       ``about`` names a rule and a way by title, and is refused when either is gone
   * - 4, tasks and conversations, the app (14, 15)
     - ``plugins/sessions/**`` but the files of wave 3; the app's half of ``opens`` in ``plugins/queues/``
     - the rows of 14 and 15; the table of folding, by finger, by keyboard and by screen reader; what is
       typed survives a refresh, a fold and a refused send; a reply with every mark of the format is text

**Stage E lands here a first time,** with 13 to 15 and ADR-044's four increments, after the phone. Removal
runs: ``oracle-signing``, ``oracle-sessions``, ``oracle-queues``, ``oracle-settings``, ``queue``, ``empty``.

**Wave 3: the rest of the screens.** Waits for wave 2.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, together, and inspections (26)
     - what is handed over; ``oracle/inspections``, ``plugins/reviews/**``; the end of ``todaycards`` and of
       ``today`` in the features; the whole app built; the phone's list for the user
     - a landing under a pass says so; a finding sent back puts its follow-up first; nothing in the app
       opens today's page but the header's button
   * - 2, house rules and trusted devices (19)
     - ``plugins/settings/``: ``ui/{DevicesScreen,PairSheet,RulesScreen,RuleScreen,RuleSheets}``,
       ``use-cases/{devices,rules}``; what ``oracle/{rulebook,phones}`` lack for the boards
     - increment 19's row; the code is on the screen five minutes and nowhere else; the device in the hand
       says so before it goes
   * - 3, leftovers and a new conversation (26)
     - ``oracle/{leftovers,newtalk}``, ``--sign`` of ``start-session``, ``POST /notes/tell``;
       ``plugins/sessions/``: ``ui/{LeftoversScreen,NewConversation}``, ``use-cases/opening``
     - one in use is left open; a bigger model asks; it is found and can be written to; one that never
       appears says why; a note reaches the agent once
   * - 4, the lines (26)
     - ``plugins/queues/``: ``entities/tracks``, ``ui/{Tracks,AddTask,AddPlace,AddChoice,BudgetScreen}``,
       ``use-cases/{adding,budget}``; ``oracle/{adding,budget}``
     - two to six tasks at once, drawn, by key and by voice; the task stands on the line with its words, its
       place, its route, its model and its effort; private words are marked and not kept; what is typed
       survives a refusal; the three states of the budget

**Stage E lands a second time.** Removal runs: ``oracle-reviews``, ``oracle-sessions``, ``oracle-settings``,
``oracle-queues``, ``oracle-documents``, ``oracle``, ``empty``.

**Wave 4: the proof (27, part one).** Waits for wave 3. Nothing is deleted. Its first step is the table with what it collects, the
documents and the lanes; :need:`DEC_ADR_045_I27B` has what the comparison found.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - A, the door
     - ``oracle/{frontdoor,web,webpage,appaddress,questionstep}``, ``cli/{main,alerts_wiring}``; ``tests/parity_door.py``,
       ``tests/test_oracle_{frontdoor,parity_door}.py``, and the cases that move out of a test file that goes
     - items 1, 2, 3, 13 and 15; the worker, the manifest and the icons are the same bytes from their new place
   * - B, the lines
     - ``oracle/{sheets,panel,stepwords,webactions,actionroutes,deedwords,signing,stopkinds,stopsheet,reads}``;
       ``tests/parity_lines.py``, ``tests/test_oracle_{sheets,parity_lines}.py``
     - items 6 and 8; every action the chain offers is in the app where it does something
   * - C, the tasks
     - ``oracle/{hostcards,sessionreads,taskscreen,taskwords,taskcards,talkwords,leftovers}``; ``tests/parity_tasks.py``,
       ``tests/test_oracle_parity_tasks.py``
     - items 4, 5, 7, 9 and 12; every kind of row the scan can find has its place
   * - D, the app and the rest
     - ``oracle-app/**``; ``tests/parity_rest.py``, ``tests/test_oracle_parity_{signing,reviews}.py``
     - items 10, 11 and 14; the app's pages are those of a home-screen app

**Then the user:** the list with what was checked and how, and their look at what only a phone proves. The yes is given
(:ref:`ruling 38 <adr-045-ruling-38>`). **Wave 5: the swap (27, part two),** one landing by two builders: one the Python half and the
tests that go, the other the app's address, the worker, the manifest and the SDK; each reads what the other wrote. It proves that no
name of what went is left in the sources, that ``/app/…`` leads on with its query, that a paired phone stays
paired, and all fifteen once more. **Stage F lands here.** Left after it: increment 28, behind ADR-046, and
ADR-044's 3 and 6.

.. _adr-045-three-sessions:

The three sessions that finish the app
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

What is left once the first session has landed (:ref:`ruling 39 <adr-045-ruling-39>`), one
session after the other. The waves above hold inside each of them.

.. list-table::
   :header-rows: 1
   :widths: 5 34 61

   * -
     - Session
     - Takes
   * - 1
     - Sign-offs, tasks, conversations
     - first the app's entries in the ruleset's map (below); then waves 1 and 2 of stage E:
       increments 13, 14 and 15 with increments 1, 2, 4 and 5 of :need:`DEC_ADR_044`, whose own
       entries on the line it closes when it lands
   * - 2
     - The remaining screens, the rest of the settings, notes
     - wave 3 of stage E: increments 19 and 26; what is left of 18 (a waiting task's model and
       effort, "Change model or effort" on its sheet, the routes of the alerts); increment 24 with
       the button to a running conversation
   * - 3
     - The comparison and the swap
     - waves 4 and 5: increment 27, a landing each. The user's yes is given (:ref:`ruling 38 <adr-045-ruling-38>`);
       :ref:`the list of fifteen <adr-045-parity-list>` is still shown to them, and what only a phone proves waits for their look

.. _adr-045-second-session:

**What of the second session has landed,** each increment by itself, so that nobody builds it twice:

- two more shared parts for all features (:ref:`ruling 42 <adr-045-ruling-42>`);
- increment 18: a waiting task's model and effort, and the alerts of the device in hand (:need:`DEC_ADR_045_I18B`);
- increment 19: the house rules and the trusted devices (:need:`DEC_ADR_045_I19B`);
- increment 24: the notes on a document, and from a task to its design and back (:need:`DEC_ADR_045_I24B`);
- increment 26, its first part: inspections, leftovers and the week's budget, and no feature leads to today's page
  any more (:need:`DEC_ADR_045_I26B`);
- its second part: a task is added to a line, words first, with a route, a model and an effort of its own
  (:need:`DEC_ADR_045_I26C`);
- its last part: a conversation is opened from a project's screen (:need:`DEC_ADR_045_I26D`).

**Nothing of the second session is left.** What comes next is the third, the comparison and the swap (increment 27).
Increment 28, parallel tracks switched on from the app, belongs to none of the three and has an entry of its own on the
line; the swap does not wait for it.

**The map, first of all.** The engine that lands a change is the one on the main branch, so what
the app's own features need of the ruleset comes after this first landing: ``registry.ts`` among the
presence registries, the app's composition root and SDK surface, its kit tests, and the features
``oracle-queues``, ``oracle-questions``, ``oracle-documents`` and ``oracle-settings`` with their files.
The user allowed these entries for features built here; there is no command for them yet
(:need:`BUG_213`). *Built* 2026-12-24, as :need:`DEC_ADR_045_I4B` reads it; a feature that comes
later brings its entry, its line in ``registry.ts`` and its removal runs with it.

**Known when it was handed over:**

- ``config set`` signs a value as it stands in the Mac's own file, and not yet one that stands in a
  project; it reads a block given for ``commands.node`` as text, and refuses a store project whose
  own block is empty. The app's sheet cannot sign a value as it stands: the card says "at the Mac".
- A test file that starts the web agent imports the two seams of ``tests/web_seams.py``; a test says
  so. ``tests/conftest.py`` is a held path: a change to it owes a run of the whole suite.
- ``node oracle-app/scripts/run.mjs`` is the one way to build, test and lint the app. The built files
  are checked against their source by a digest, so whoever changes the source builds last.
- Where the Mac's list of allowed settings cannot be read, the first screen's card says that a setting
  was loosened, though nobody knows it. Settings words that case rightly.
- A loosened setting of the Mac's own has one card, "Look at it", and Settings names it. Two buttons,
  "Sign it" and "Put it back" (:need:`DEC_ADR_045_I17`), are not built.
- **Owed on the user's phone:** the shell; the lines (a flick over a long one, the swipe from the
  edge, with the screen reader); a stop's sheet with the keyboard over its field; a question's eight
  steps (heard, answered by voice, interrupted, the microphone allowed again, a photo and a drawing,
  another app in between, with the screen reader, opened by its alert); the Library (a flick over
  the longest page, a Mermaid drawing); settings.

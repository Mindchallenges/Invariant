.. _adr-045-plans:

ADR-045: Who builds what
========================

The build plans of stages B to F of :need:`DEC_ADR_045`, written as each was designed: the
waves, the lanes with their files, one owner for every shared file, and what each lane proves.

.. _adr-045-stage-b:

Stage B: who builds what
~~~~~~~~~~~~~~~~~~~~~~~~

Increments 5 to 11 (:need:`DEC_ADR_045_I5` to :need:`DEC_ADR_045_I11`) by at most four
builders at once, in one worktree. A file has one owner in a wave; whoever needs a line in
another's file hands it over in their report, and the owner puts it in.

**Before the first wave:** stage A and the ledger with several starts
(:need:`DEC_ADR_046_D8`) have landed. The parent updates the architecture pages from these
seven decisions, without the stops of a line (:need:`DEC_ADR_045_D24`).

**Owned by one hand through all of stage B:**

.. list-table::
   :header-rows: 1
   :widths: 58 42

   * - Files
     - Owner
   * - this record, the architecture pages, ``ruleset.yaml``, ``invariant.yaml``, the backlog
     - the parent
   * - ``cli/main.py``, ``tests/conftest.py``, ``tests/test_plugin_removal.py``
     - lane 1. The others give a function to call and the line that calls it
   * - ``oracle/contract/**``, ``oracle-app/contract/**`` and the types made from it,
       ``oracle/routes``, ``oracle/slots``, ``oracle/reads``
     - lane 1, written whole in its first step from the tables above
   * - ``core/rules``, ``core/manifest``, the profiles, the session machine, the agents'
       templates, ``hosts/claude_code``
     - lane 2
   * - ``oracle/chainview``, ``oracle/panel``, ``oracle/webactions``
     - lane 3
   * - ``oracle/webpage``, ``oracle/push``, ``oracle/notify``, the app's ``sdk/``, ``ui/``,
       ``use-cases/``, ``adapters/``, ``app/``, ``scripts/``, ``plugins/registry.ts``
     - lane 4
   * - the built files, ``src/invariant/data/oracle_app/``
     - nobody by hand: lane 1 builds them at the end of a wave

**Wave 1: the four grounds.** Nobody waits for another, except that lane 4's
``ActionSheet`` and lane 3's routes use ``contract/actions`` once lane 1's first step is
there.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files, besides those above
     - Proves
   * - 1, what is true (5)
     - ``oracle/lines``, ``history``, ``todaycards``, ``chainstep`` (the history's writer,
       the health check's look at the signal); ``tests/test_oracle_{lines,reads,slots,
       history,todaycards,contract}.py``
     - increment 5's row of the table, one recorded state a kind; an end told twice counts
       once; no features: the web agent starts and answers ``/meta``
   * - 2, the question (8)
     - ``core/{questions,questionstore,plainwords,pictures}``, ``domains/questions``,
       ``cli/commands/ask/**``, ``cli/question_desk``, ``oracle/{attention,scan,signals,
       questionstep,watcher}``; their tests
     - increment 8's row; every part refused by its name, all at once; two answers at the
       same moment leave one
   * - 3, what may be done (7, engine)
     - ``core/queue``, ``domains/queue``, ``cli/commands/queue/**``,
       ``oracle/{actionroutes,actions,closehost}``; their tests. First of all:
       ``chainview._entry`` gains ``unmet`` (each wait with its state), ``model`` and
       ``signed``, which lane 1 reads
     - each action runs its command; each is refused once the state moved; each verb writes
       nothing on a refusal
   * - 4, the app's ground
     - ``Sender``, the query, ``use-cases/action``, ``ui/parts/{ActionSheet,Field,Choice,
       Ago}``; three slots out of ``definePlugin``; ``?open=`` and the notice's address; a
       lock in ``scripts/run.mjs``, so that two builders never write the made files at once
     - the shared tests hold the real and the recorded sender alike; a notice opens its
       address; today's page opens at a session

**Wave 2: the screens.** Waits for wave 1 and one build of it. Lane 1 also waits for the
user's signature on the two guidelines and for D24's move into the panel page.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, the lines (6)
     - ``plugins/queues/``: ``index.ts``, ``entities/**``, ``use-cases/lines``,
       ``ui/{QueuesScreen,ProjectScreen,Waits,Line,Stop,Rest,words}`` and their tests
     - increment 6's row; one, five and twenty projects
   * - 2, the question's routes (9, 10, 11, engine)
     - ``oracle/questions`` with all its routes, ``oracle/speech`` (the port alone),
       ``core/spoken``; their tests
     - first answer counts; a ``turn`` is good once; a disguised, broken off or too large
       file is refused; only a whole yes is one
   * - 3, the sheet (7)
     - ``plugins/queues/``: ``use-cases/stop``, ``ui/{StopSheet,Moves,sheet-words}`` and
       their tests
     - increment 7's row; nothing is drawn that the engine did not offer
   * - 4, the question (9)
     - ``plugins/questions/`` but the files of wave 3; for these an empty ``DrawSheet`` and
       ``SpeakSheet`` with their final properties
     - increment 9's row; what is typed survives a refresh, a reply and an answer given
       elsewhere

**Wave 3: picture and voice.** Waits for wave 2 and the user's word on the speech model.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, together
     - what is handed over; the whole app built; the removal runs
       (``absent``, ``locked``, ``empty``) of ``ask``, ``oracle-queues`` and
       ``oracle-questions``; the phone's list for the user
     - all rows, 5 to 11, on the built app
   * - 2, hearing (11, engine)
     - ``hosts/whisper_cpp``, ``cli/speech_install``, the offer in ``domains/questions``
       and ``oracle/questionstep``; their tests
     - the offer comes at a standstill, after its minutes, inside its hours, once; no sound
       is left behind; without the model the reason is said
   * - 3, photo and drawing (10)
     - ``plugins/questions/``: ``entities/marks``, ``use-cases/picture``,
       ``adapters/pictures``, ``ui/DrawSheet`` and their tests
     - increment 10's row; the sent file has no segment but the picture's own
   * - 4, speaking (11)
     - ``plugins/questions/``: ``use-cases/speaking``, ``adapters/{voice,recorder}``,
       ``ui/SpeakSheet`` and their tests
     - increment 11's row; a voice that is not on the device is never used

**Nobody runs the whole suite.** A lane runs its own tests, one command at a time on this
Mac. The parent runs the checks, the phone round and the landing.

.. _adr-045-stages-c-d:

Stages C and D: who builds what
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

What is left of increment 16, and 17 to 19 and 21 to 24 (:need:`DEC_ADR_045_I17` to
:need:`DEC_ADR_045_I19`, :need:`DEC_ADR_045_I21` to :need:`DEC_ADR_045_I24`), by at most four
builders at once in one worktree. The rules of stage B hold: a file has one owner in a wave,
and who needs a line in another's file hands it over. The two stages are built side by side
and land one after the other.

**What waits, and what does not:**

.. list-table::
   :header-rows: 1
   :widths: 8 42 50

   * - Inc
     - Waits for
     - Built before that
   * - 17
     - stage A. **Not** for ADR-044's increment 6: the two points it needs are built here
       (:need:`DEC_ADR_045_I17`)
     - all of it
   * - 18
     - stage B's wave 1 (``Sender``, ``Field``, ``Choice``, the slots) and 17. **Not** for 13: the
       passkey is the host's
     - all of it; the warning on boards 7 and 8 is shown again in the second round
   * - 19
     - 12, the second round, for every screen
     - its routes and commands
   * - 21 to 23
     - 20 and stage B's wave 1
     - ``core/needviews``, the index, the comparison, the frame and the placing need 20 alone
   * - 24
     - stage B's increment 7 for the stop's action, 15 for "Send to the running session"
     - all but that one button

**Owned by one hand through both stages:**

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Files
     - Owner
   * - this record, the architecture pages, ``ruleset.yaml``, ``invariant.yaml``, the backlog
     - the parent
   * - ``cli/main.py``, ``tests/conftest.py``, ``tests/test_plugin_removal.py``;
       ``oracle/contract/**`` with ``oracle-app/contract/**`` and the types made from it, both
       features' modules written whole in the first step; ``oracle/{web,routes,slots,reads}``
     - lane 1
   * - ``core/{rules,manifest,home,rulings,signing,signingstore}``, ``domains/signing``, the
       profiles, ``core/settings*`` and ``data/settings/catalogue.yaml`` once increment 16's own
       builder has handed them over
     - lane 2
   * - ``oracle/documents/**``, ``data/docs_reader/**``, ``core/needs`` once increment 20's
       builder has handed them over; ``core/items``, ``domains/{workitem,recordcommit}``, the
       ``item`` commands
     - lane 3
   * - the app's ``sdk/``, ``ui/``, ``use-cases/``, ``adapters/``, ``app/``, ``scripts/``,
       ``package.json`` and its lock, ``plugins/registry.ts``, ``oracle/appfiles``
     - lane 4
   * - the built files
     - nobody by hand: lane 1 builds them at the end of a wave

**Wave 1: the engines.** Begins when stage A has landed; lane 4's part needs stage B's wave 1.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files, besides those above
     - Proves
   * - 1, changing a setting (17)
     - the contract; ``domains/settings``, ``core/{inplace,settings_values}``,
       ``cli/commands/config/**``, ``cli/commands/configure/**``, ``cli/setting_facts``; their tests
     - a tightening commits with no signature; a loosening writes nothing until allowed; every
       comment and line end stays; five projects, one signature, no log with another's name; a
       busy project writes nothing and spends nothing; a refused commit puts both files back
   * - 2, what guards it (17)
     - ``core/{settings_walk,accepted}``, ``config.changes_signed``, the hook's question,
       ``part`` and ``ready`` in signing; its tests. First of all: ``Manifest.with_level``,
       ``floored`` and the signing values, which lane 1 uses
     - a loosening by hand fails the landing whoever wrote it, and lands with either of the
       two; a changed plan, part or key fails; the Mac's file and its ``defaults`` are found;
       the check cannot be lowered; one ecosystem's defaults are no change
   * - 3, the documents' engine (21 to 23)
     - ``documents/{routes,index,search,compare,looked}``, ``pages`` and ``tree`` (marks,
       ``dark``), the driver's PlantUML, ``core/needviews``; their tests
     - each query of a table of words finds its page, "Prüfung" by three spellings and
       ``oracle.chain.hours`` whole among them; one point more marks one point; the parts of a view
       are exactly the needs' links; a page is one part whatever its size
   * - 4, drawings and the passkey, the host's (18, 21)
     - ``Passkey``, ``use-cases/sign``, ``ui/parts/{Warning,DrawingFrame}``, ``scripts/frame.mjs``,
       ``drawing/mermaid.html``; their tests
     - a hostile drawing reaches neither the page nor the network, in a real browser; every
       Mermaid drawing of this repository is drawn; a warning is told without colour

**Wave 2: the screens.** Waits for wave 1 and one build of it, and for stage B's increment 7.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, the settings' routes, a task's model (18)
     - ``oracle/{settings,signedruns,signingroutes,alertroutes}``, ``config show``'s words;
       ``core/queue``, ``domains/queue``, ``cli/commands/queue/**``, ``cli/{signed_entries,
       session_next}``; their tests
     - the page and ``config show`` say the same; a run nobody here started always has its card;
       a bigger model or effort asks and a smaller does not; the window starts with both
   * - 2, the settings' screens (18)
     - ``plugins/settings/**``
     - increment 18's row; the warning stands on both boards; what is picked survives a refresh
   * - 3, notes and tasks (24, engine)
     - ``documents/{notebook,notes,tasks}``, ``item new --commit --once``; their tests
     - a crash at any step leaves one item; a busy project gets it later; a password is never
       kept; both ways between a task and a page
   * - 4, reading (21, 22, 23)
     - ``plugins/documents/**`` but the files of wave 3
     - the rows of 21 to 23; the longest page of this repository opens at its last item on a
       phone; drawing and list always mark the same part

**Stage C lands here** with 16 to 18. ``oracle-settings`` brings its removal runs.

**Wave 3: the rest.** Waits for wave 2.

.. list-table::
   :header-rows: 1
   :widths: 16 44 40

   * - Lane
     - Files
     - Proves
   * - 1, together
     - what is handed over; the whole app built; the removal runs of ``config``,
       ``configure``, ``queue``, ``item``, ``oracle-settings`` and ``oracle-documents``, and ``empty``;
       the phone's list for the user
     - all rows but 19's, on the built app
   * - 2, rules, phones, passkeys (19, engine)
     - ``oracle/{rulebook,phones}``, ``--dry-run`` and ``--commit`` on the ``guidelines`` commands,
       ``signer revoke --to``, ``web pair --to``; their tests
     - each writes only what was signed; the last passkey stays; a removed phone is out at
       its next request
   * - 3, the example page (23)
     - the links of the settings' parts, written with the parent, since the page is theirs; the
       index and the views over every registered project on this Mac
     - the page builds strictly and its view shows exactly its links; every project is
       searched or says why not
   * - 4, notes (24)
     - ``plugins/documents/``: ``use-cases/notes``, ``ui/{NoteSheet,Notes,TasksBehind}``
     - increment 24's row but the running session; what is typed survives a refusal

**Stage D lands here** with 20 to 24, but for one button. **Left for stage E,** behind the second
round: 19's screens, with 13; and "Send to the running session", with 15. Nobody runs the whole
suite; a lane runs its own tests, one command at a time on this Mac.

Stages E and F are on :doc:`the next page <plans-e-f>`.

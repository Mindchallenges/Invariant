The interface under ``/api/v1``
===============================

.. iface:: The app's interface
   :id: IF_APP_API
   :uses: COMP_ORACLE_CONTRACT, COMP_ORACLE_APPAPI, COMP_ORACLE_ROUTES
   :decided_by: DEC_ADR_045_D2, DEC_ADR_045_I4, DEC_ADR_045_I5, DEC_ADR_045_I7, DEC_ADR_045_I9, DEC_ADR_045_I13, DEC_ADR_045_I15, DEC_ADR_045_I18, DEC_ADR_045_I18B, DEC_ADR_045_I19B, DEC_ADR_045_I21, DEC_ADR_045_I24B, DEC_ADR_045_I26B, DEC_ADR_045_I26C, DEC_ADR_045_I26D, DEC_ADR_045_B287, DEC_ADR_050_D3, DEC_ADR_050_I6

   Where the app asks the Mac: HTTP on the web agent's own port, JSON in one envelope, every
   type declared once in ``oracle/contract`` and written as a JSON Schema into
   ``oracle-app/contract/``.

.. mermaid::

   flowchart LR
       APP["the app, on a paired device"] -- "a route, with its cookie" --> H{"our Host?"}
       H -- "no" --> E421["421"]
       H -- "yes" --> T{"a paired device's token?"}
       T -- "no" --> E401["401, not paired"]
       T -- "yes" --> P{"a POST?"}
       P -- "yes" --> O["our own origin, within the cap, as declared"]
       P -- "no" --> G["the feature's group"]
       O --> G
       G --> ENV["api, build, boot, and data with its age, or error"]

Who may call it
---------------

**A paired device, and nobody else.** Each request's ``Host`` must be the Mac's own name or
address, and its cookie a paired device's token, asked anew every time, so a removed device is
out at its next request. Anybody else gets the answer today's page gives, 421 or 401, and
learns neither which routes there are nor which build. A ``POST`` must come from the page's own
origin, carry JSON as its route declares it, and stay within the route's cap: 4096 bytes
unless the table says more. A larger body is refused before it is read.

Something that needs more than a paired device says so in its own row: an action needs a
nonce from ``/confirm``, a sending needs the ``turn`` it was last given, and a looser setting
needs the passkey. A turn is a seal, good for one sending by one device.

The answer
----------

``{"api": 1, "build": "…", "boot": "…"}`` with either ``data``, the declared type, or
``error``, one sentence shown as it is: for 404, 405, 409, 413 and 500 too. Beside ``data`` stands ``age``: how many seconds ago the
oldest read of the machine began that the answer rests on, null where it rests on none. ``build`` is the
digest of the built app, ``boot`` one a start of the web agent: the app loads itself again when
the first is another than its own, once nothing is being typed or signed. A picture or a file
comes without the envelope. Every field of a type is always there and says null where there is
nothing. Times are in seconds since 1970. Of these answers only the settings' list, the list of
house rules and the library's pages and searches may be compressed: the length of a compressed answer can give away a secret that
stands beside a text somebody else chose. So an answer with a turn, a nonce or the code for a new device never is, nor is a picture or a file.
The app's own files are not of this interface: they have no secret and are compressed (:doc:`/architecture/deployment/the-app-s-files`).

The host's own
--------------

.. list-table::
   :header-rows: 1
   :widths: 40 24 36

   * - Route
     - Sent
     - Answers
   * - ``GET /meta``
     - (none)
     - ``Meta``: the engine's version, the plug-ins built in, whether signing and alerts can be
       offered here, a warning
   * - ``GET /confirm?key=&note=``
     - (none)
     - ``Confirm``: what the action would do, and a nonce
   * - ``POST /act``
     - ``Act``: the key and the nonce
     - ``Job``
   * - ``GET /job?id=``
     - (none)
     - ``Job``: running, or how it ended

``oracle-queues``: the lines
----------------------------

.. list-table::
   :header-rows: 1
   :widths: 46 54

   * - Route
     - Answers
   * - ``GET /lines``
     - ``Lines``: what waits, a row for each project with suggestions, every project's line around now, the counts
   * - ``GET /line?project=``
     - ``Project``: one line, twenty stops each way, what its screen says, and what is technical of it
   * - ``GET /stops?project=&side=&from=``
     - ``Stops``: twenty more on ``past`` or ``next``; 409 where the line no longer has ``from``
   * - ``GET /stop?key=``
     - ``StopSheet``, with a ``Suggestion`` for one: its whole text, who waits for it, the times it can be put off for; 404 where no line has it any more
   * - ``GET /suggestions?project=``
     - ``Suggestions``: what is suggested in one project, those put off by themselves; 404 where it is gone
   * - ``GET /budget``
     - ``Budget``: which case holds, what is used where that is known, and the key of "Go ahead without it", or null

**A new task,** below ``/adding`` (:need:`DEC_ADR_045_I26C`). None of these answers is packed: they hold what the user wrote.

.. list-table::
   :header-rows: 1
   :widths: 32 28 40

   * - Route
     - Sent
     - Answers
   * - ``GET /adding?project=``
     - (none)
     - ``Adding``: the projects, where it can stand, and the routes, models and efforts of that project; without one, of the first that can be read. With ``unread`` where nothing can be put on its line now; 404 where it is gone
   * - ``POST /adding/plan``
     - ``NewTask``, at most 16 kB
     - ``AddingPlan``: a ``Planned`` with the title it will have, or why it cannot be added with the words that caused it. Nothing is written. 404 where the project is gone, 409 where it cannot be read
   * - ``POST /adding/apply``
     - ``RunTurn``
     - ``Added``. 404 for a turn nobody knows; 409 where what was shown does not hold any more, another change of this device is not over, or no passkey can be asked here
   * - ``GET /adding/added?turn=``
     - (none)
     - ``Added``: a ``Change``, and once it is on the line its stop and the key that takes it off again; 404 where the Mac does not know the turn (any more)
   * - ``POST /adding/sign``
     - ``RunSignature``: what the passkey gave
     - ``Added``; 409 where nothing waits for it, or it did not fit
   * - ``POST /adding/decline``
     - ``RunTurn``
     - ``Added``: "Go back"

``oracle-questions``: an agent's question
-----------------------------------------

Below ``/questions``; an id is 12 hex digits and a file its SHA-256.

.. list-table::
   :header-rows: 1
   :widths: 40 30 30

   * - Route
     - Sent
     - Answers
   * - ``GET /questions/<id>``
     - (none)
     - ``Question``, with its ``turn``
   * - ``GET /questions/<id>/files/<file>``
     - (none)
     - the bytes
   * - ``POST …/answer``
     - ``Answering``, with the turn
     - ``Question``
   * - ``POST …/ask-back``
     - ``Asking``, with the turn
     - ``Question``
   * - ``POST …/later``
     - ``Later``, with the turn
     - ``Question``
   * - ``POST …/files?over=``
     - a JPEG or PNG, at most 10 MB
     - ``Kept``
   * - ``POST …/speech?of=``
     - plain sound, at most 4 MB
     - ``Heard``, still being worked on
   * - ``GET …/speech/<heard>``
     - (none)
     - ``Heard``

``oracle-documents``: the library
---------------------------------

``draft=<task's session>`` on any read but the list and the search means that task's
documents.

.. list-table::
   :header-rows: 1
   :widths: 60 40

   * - Route
     - Answers
   * - ``GET /documents``
     - ``Books``: what's new, and every project's documents
   * - ``GET /documents/book?project=&draft=``
     - ``BookPages``
   * - ``GET /documents/page?project=&page=&need=&place=&draft=``
     - ``PageRead``, with the part that holds the place
   * - ``GET /documents/part?project=&page=&part=&edition=&draft=``
     - ``PartRead``; 409 where the documents are newer now
   * - ``GET /documents/picture?project=&name=&draft=``
     - the bytes
   * - ``GET /documents/search?words=&project=&page=``
     - ``Hits``
   * - ``GET /documents/view?project=&need=&group=``
     - ``View``: a structure drawing, as parts and groups
   * - ``POST /documents/looked``, with ``Looked``
     - (nothing): this page was in front for a while
   * - ``GET /documents/tasks?project=&page=``
     - ``TasksBehind``, what is open first; 503 where the project's line cannot be read
   * - ``GET /notes?project=&page=``
     - ``Notes``: the page's first line as they have it, the user's notes there in the order they are shown,
       what becomes of a new one, and the agents one can go to; 503 where they cannot be read
   * - ``POST /notes``, with ``NoteSent``
     - ``NoteKept``: the note, or why nothing was kept with the words that caused it. ``once`` twice is one note
   * - ``POST /notes/change``, with ``NoteChanged``
     - ``NoteKept``: other words, taken back, or tried again; 409 where it is sorted meanwhile
   * - ``POST /notes/tell``, with ``NoteTold``
     - ``Sent``: one message to a task's agent
   * - ``POST /notes/untell``, with ``NoteUntold``
     - ``Sent``: that message taken back, while it has not gone out

A body with a note takes at most 16 kB. The routes under ``/notes`` do not pack their answers: they hold what the user wrote.

``oracle-settings``: the settings
---------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 34 26

   * - Route
     - Sent
     - Answers
   * - ``GET /settings?project=``
     - (none)
     - ``Settings``
   * - ``GET /setting?project=&key=``
     - (none)
     - ``Setting``
   * - ``POST /settings/plan``
     - ``Planning``, at most 16 kB
     - ``Planned``, with a turn; nothing is written
   * - ``POST /settings/apply``
     - ``Applying``: the turn
     - ``Change``
   * - ``GET /settings/change?turn=``
     - (none)
     - ``Change``
   * - ``POST /settings/sign``
     - ``SettingSignature``: what the passkey gave
     - ``Change``
   * - ``POST /settings/decline``
     - ``Declining``: the turn
     - ``Change``: "Go back"
   * - ``GET /settings/task?stop=``
     - (none)
     - ``TaskModel``: what a waiting task works with, the titles of those joined into it, and the choices, or ``fixed``, why there
       are none; 404 where no line has it, 409 where it cannot be read
   * - ``POST /settings/task/plan``
     - ``TaskModelPlanning``: the stop, the model and the effort, null as the project has it
     - ``Planned``, with a turn; nothing is written. 404 as above; 409 where the task does not wait any more, a value
       is none of the choices, or it cannot be read
   * - ``GET /alerts``
     - (none)
     - ``Alerts``: how they stand for the device that asks, and what its browser subscribes with; 409 where that cannot
       be read, as for the three below
   * - ``POST /alerts``
     - ``Subscription``: what the browser gave
     - ``Alerts``; 409 where none can come to this device, or its browser's service is not one the Mac knows
   * - ``POST /alerts/off``
     - ``AlertsOff``: which subscription, or null for all this device has
     - ``Alerts``
   * - ``POST /alerts/test``
     - (nothing)
     - ``Alerts``, once a test went to this device; 409 with the reason where it did not, or where they are off
   * - ``GET /rulebook?project=``
     - (none)
     - ``Rulebook``: a project's house rules by topic, those changed by the user first, and how a new one can hold; where they cannot be
       read ``unread`` says why in the place of ``asked``; 404 where the project is not here any more
   * - ``GET /rulebook/rule?project=&id=``
     - (none)
     - ``Rule``: one rule whole, with what may be done to it and why not; 404 where it is gone, 409 where the rules cannot be read
   * - ``GET /rulebook/lines?project=&id=&path=``
     - (none)
     - ``FoundLines``: the lines of one file that break the rule now, fifty at most, or why there are none; 404 and 409 as above
   * - ``POST /rulebook/plan``
     - ``RulePlanning``: the act and its own fields; at most 16 kB
     - ``RulePlanned``: a ``Planned`` with the rule's name and the exact lines that are signed; 404 and 409 as above
   * - ``GET /devices``
     - (none)
     - ``Devices``: the trusted ones, this one first, what was always allowed from one, and who can sign
   * - ``POST /devices/plan``
     - ``DevicePlanning``: one more, or which one less
     - ``Planned``: locked for one more, free for one less; 404 where that one is not trusted any more
   * - ``GET /devices/code?turn=``
     - (none)
     - ``DeviceCode``: the link and the code while they work, for the device that asked for them alone; 404 where the Mac does not know
       it (any more), 409 while it is not signed and made
   * - ``POST /devices/code/stop``
     - ``CodeStopping``: the turn
     - ``DeviceCode``, over now, or used a moment before; 404 as above
   * - ``GET /devices/permission?id=``
     - (none)
     - ``PermissionAsked``: the line, and a nonce that is good once and for two minutes; 404 where it is gone
   * - ``POST /devices/permission/remove``
     - ``PermissionBack``: which one, with the nonce
     - ``Devices``, without it; 404 where it is gone, 409 with the reason where the nonce is not good any more or the line could not be taken
       out

A turn is a turn, whichever plan of the settings gave it: ``/settings/apply``, ``/settings/change``, ``/settings/sign`` and
``/settings/decline`` serve a setting's, a task's, a house rule's and a device's alike. ``/settings/apply`` answers 404 for a turn nobody knows and 409 where
what was shown does not hold any more, another change of this device is not over, or no passkey can be asked here.

``oracle-signing``: a sign-off, and who can sign
------------------------------------------------

Below ``/signing``. A request's id is 12 hex digits. What the passkey gave is ``Signature``: what it is for and the
assertion's four fields.

.. list-table::
   :header-rows: 1
   :widths: 42 34 24

   * - Route
     - Sent
     - Answers
   * - ``GET /signing/request?id=``
     - (none)
     - ``Signoff``
   * - ``POST /signing/sign``
     - ``Signature``, for the request
     - ``Signoff``
   * - ``POST /signing/decline``
     - ``Declining``: the note, and the way asked for instead, each or null. No passkey, over plain HTTP too
     - ``Signoff``
   * - ``GET /signing/signers``
     - (none)
     - ``Signers``
   * - ``POST /signing/signers/begin``
     - (nothing)
     - ``Making``: what a browser makes a passkey from, and until when
   * - ``POST /signing/signers/add``
     - ``Made``: the name, and what the browser gave
     - ``Signers``, the new one waiting
   * - ``POST /signing/signers/approve``
     - ``Signature``, for the waiting passkey
     - ``Signers``
   * - ``POST /signing/signers/refuse``
     - ``Refusing``: "It is not mine". No passkey
     - ``Signers``
   * - ``POST /signing/signers/remove``
     - ``Removing``: which one
     - ``Change``, with a turn
   * - ``GET /signing/signers/removal?turn=``
     - (none)
     - ``Change``, with what to sign once it asks
   * - ``POST /signing/signers/removal/sign``
     - ``Signature``, for the removal
     - ``Change``
   * - ``POST /signing/signers/removal/stop``
     - ``Stopping``: the turn
     - ``Change``: "Go back"

``oracle-sessions``: a task and its conversation
------------------------------------------------

``GET /leftovers`` answers ``Leftovers``: the tasks whose conversation is closed and those that have landed (``LeftTask``), each with how it stands, its own screen and the step it can have, or null where the sentence says why there is none (:need:`DEC_ADR_045_I27B`); the conversations without a task, each with the key of the step it can have or why there is none, and the folders no task uses. Its answer is not packed: it holds what agents said.

``GET /task?key=`` answers ``Task``: how it stands, what stops it with the ways past it, and what may be done. ``key``
is a stop's, or ``<project>|stop:session:<id>``, which finds a task by its session. 404 where no line has it any more.
A conversation's screen asks all of the below; the task's asks the first, ``/send`` and ``/undo``.
``of`` is the row's key as today's page has it, and a task's ``conversation``. One that had no task and gets one while it is open answers to the key it had, too.

.. list-table::
   :header-rows: 1
   :widths: 46 28 26

   * - Route
     - Sent
     - Answers
   * - ``GET /conversation?of=&after=&mark=``
     - (none)
     - ``Conversation``, whole or what is new
   * - ``GET /conversation/earlier?of=&before=``
     - (none)
     - ``Earlier``: at most forty more
   * - ``POST /conversation/send``, ``/answer``
     - ``Sending``, ``Answering``, with the turn; at most 32 kB
     - ``Sent``
   * - ``POST /conversation/stop``
     - ``Stopping``, with the turn
     - ``Sent``
   * - ``GET /conversation/choice?of=&choice=``
     - (none)
     - ``Asked``: the exact line, before it is allowed
   * - ``POST /conversation/choice``
     - ``Choosing``, with that turn
     - ``Sent``
   * - ``POST /conversation/undo``
     - ``Undoing``
     - ``Sent``

A ``Conversation`` says its first line whole (``says``), in a few words for a head that is folded (``short``), and whether it
calls (``tone``). ``answer`` is the way to what waits for the user outside of it, ``asks`` what is asked in it. ``Sent.text`` is
what is typed there, in the answer to a sending alone: the Mac keeps none, so a read has null.

**A new conversation,** below ``/conversation/new`` (:need:`DEC_ADR_045_I26D`). None of these answers is packed: they hold what the user wrote.

.. list-table::
   :header-rows: 1
   :widths: 32 28 40

   * - Route
     - Sent
     - Answers
   * - ``GET /conversation/new?project=``
     - (none)
     - ``NewTalk``: the first line, the models of that project and how long a message and a name may be; with ``unread`` where none can be opened there from here; 404 where the project is gone
   * - ``POST /conversation/new/plan``
     - ``Opening``, at most 40 kB
     - ``OpeningPlan``: a ``Planned`` with the name it will go by and what was looked at, or why it cannot be opened with the words that caused it. Nothing is opened. 404 where the project is gone, 409 where it cannot be read
   * - ``POST /conversation/new/open``
     - ``RunTurn``
     - ``Opened``. 404 for a turn nobody knows; 409 where what was shown does not hold any more, the name is taken, another change of this device is not over, or no passkey can be asked here
   * - ``GET /conversation/new/opened?turn=``
     - (none)
     - ``Opened``: a ``Change``, and once it is open its key; 404 where the Mac does not know the turn (any more)
   * - ``POST /conversation/new/sign``
     - ``RunSignature``: what the passkey gave
     - ``Opened``; 409 where nothing waits for it, or it did not fit
   * - ``POST /conversation/new/decline``
     - ``RunTurn``
     - ``Opened``: "Go back"

``oracle-reviews``: what the agents found
-----------------------------------------

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Route
     - Answers
   * - ``GET /inspections``
     - ``Inspections``: the landings of the last days, what is worth a look by name and the rest by its days. Where nothing can be read it says so itself
   * - ``GET /landing?id=``
     - ``Landing``: one of them with its findings, each with the key that sends it back or why there is none; 404 where it is not kept, 503 where it cannot be read now

``id`` is the landing's key as ``Inspections`` has it. A finding is sent back over the host's ``/confirm``, with the note, and ``/act``. Neither answer is packed: they hold what agents wrote.

Changing the interface
----------------------

A type is changed in ``oracle/contract`` and nowhere else; ``python -m
invariant.oracle.contract`` writes the schemas, and the app's next command writes its types
from them. ``--check`` and a Python test say what is stale. Two features that claim one route
stop the web agent's start.

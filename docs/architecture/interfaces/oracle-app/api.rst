The interface under ``/api/v1``
===============================

.. iface:: The app's interface
   :id: IF_APP_API
   :uses: COMP_ORACLE_CONTRACT, COMP_ORACLE_APPAPI, COMP_ORACLE_ROUTES
   :decided_by: DEC_ADR_045_D2, DEC_ADR_045_I4, DEC_ADR_045_I5, DEC_ADR_045_I7, DEC_ADR_045_I9, DEC_ADR_045_I13, DEC_ADR_045_I15, DEC_ADR_045_I18, DEC_ADR_045_I21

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
       G --> ENV["api, build, boot, and data or error"]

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
``error``, one sentence shown as it is: for 404, 405, 409, 413 and 500 too. ``build`` is the
digest of the built app, ``boot`` one a start of the web agent: the app loads itself again when
the first is another than its own, once nothing is being typed or signed. A picture or a file
comes without the envelope. Every field of a type is always there and says null where there is
nothing. Times are in seconds since 1970. Only the settings' list and the library's pages and
searches may be compressed: the length of a compressed answer can give away a secret that
stands beside a text somebody else chose.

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
     - ``Lines``: what waits, every project's line around now, the counts
   * - ``GET /line?project=``
     - ``Project``: one line, twenty stops each way, and what its screen says
   * - ``GET /stops?project=&side=&from=``
     - ``Stops``: twenty more on ``past`` or ``next``; 409 where the line no longer has ``from``
   * - ``GET /stop?key=``
     - ``StopSheet``; 404 where no line has it any more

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

``GET /task?key=`` answers ``Task``: how it stands, what stops it with the ways past it, and what may be done. ``key``
is a stop's, or ``<project>|stop:session:<id>``, which finds a task by its session. 404 where no line has it any more.
A conversation's screen asks all of the others; the task's asks the first, ``/send`` and ``/undo``.
``of`` is the row's key as today's page has it, and a task's ``conversation``.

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

``today``, the cards of what only today's page can act on, has no route of its own.

Changing the interface
----------------------

A type is changed in ``oracle/contract`` and nowhere else; ``python -m
invariant.oracle.contract`` writes the schemas, and the app's next command writes its types
from them. ``--check`` and a Python test say what is stale. Two features that claim one route
stop the web agent's start.

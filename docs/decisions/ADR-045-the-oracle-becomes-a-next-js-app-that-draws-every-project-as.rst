.. _adr-045:

ADR-045 — The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
========================================================================================================================================

.. dec:: The oracle becomes a Next.js app that draws every project as a line, changes every setting and reads every project's documents
   :id: DEC_ADR_045
   :status: accepted
   :amends: DEC_ADR_008_D5, DEC_ADR_009_D2, DEC_ADR_009_D3, DEC_ADR_009_D10, DEC_ADR_009_D11, DEC_ADR_013_D6, DEC_ADR_013_D7, DEC_ADR_021_D6, DEC_ADR_029_D8, DEC_ADR_033_D5, DEC_ADR_037_D4, DEC_ADR_038_D9, DEC_ADR_043_D1, DEC_ADR_043_D2, DEC_ADR_043_D3, DEC_ADR_043_D4, DEC_ADR_043_D5, DEC_ADR_043_D10, DEC_ADR_044_D8, DEC_ADR_044_D9
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_SIGNING, COMP_ORACLE_WEBACTIONS, COMP_CORE_MANIFEST, COMP_CORE_RULINGS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_DOCS, COMP_ADAPTERS_NODE, COMP_CMD_SETUP, COMP_CMD_ORACLE

   - **Status:** Accepted (2026-12-23, :ref:`ruling 29 <adr-045-ruling-29>`).
     Rulings 1 to 30 are the user's, given on 2026-12-22 and 2026-12-23 in rounds
     of questions in session 25609251, each picked from concrete options, the
     mockup and its question boards approved among them. The decisions below fill
     in what the rulings left open; each is a *design reading* the user may
     overrule, except where it repeats a ruling. No question is open. Nothing is
     built by the session that writes this record: its 27 increments are queued,
     each a session of its own.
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

Context
-------

On 2026-12-22 the user said that the oracle page is not informative, cannot
represent the data properly, and neither shows nor configures invariant
properly. They asked for a redesign, for each project's Sphinx documents to be
readable in it in the same style, for Cytoscape.js diagrams, and for all of it
to be a Next.js application that follows invariant's own guidelines.

What was measured that day, over the registered projects and in the code:

- **"Running" can be untrue.** The page calls a chain running whenever the
  ledger has a current record (``chainview._status``). It never asks whether
  that start still has a window. On that day two chains read as running for
  over an hour and a half with no window (BUG_201, fixed since: the page now says
  reopening or stuck).
- **The page is silent about what the engine knows.** ``invariant oracle
  next`` names the entries that can never start (they wait on one that failed
  with no retry left) and the projects held up by open windows or idle
  sessions. The page says neither.
- **Facts are read and dropped.** ``chainview._entry`` leaves out an entry's
  ``model`` and ``signed``. The snapshot carries each session's
  ``plan_done``, ``plan_total`` and ``gates.owed``, and nothing draws them.
- **The past is short.** The chain ledger keeps a project's last 100 starts
  (``STARTS_KEPT``), so older finished entries have no times. Token and time statistics exist for this project only and stop on
  2026-11-22, so no screen can rest on them.
- **Most settings have no command.** They are hand-edited YAML. ``rules
  loosen``, ``rules carry-over``, a forced advance, ``signer revoke`` and
  pairing have no way in from the page.
- **The documents build anywhere, and link little.** This repository's
  documents (73 pages) build in under a minute with the HTML builder and with
  the JSON builder, with no warning from either. Of its 149 component needs, 3
  name another component with ``uses``; the links that exist run from
  decisions to components (over 3000 ``affects``). Three registered projects
  draw with Mermaid and one with PlantUML.
- **A static Next.js export is possible under the page's rules.** A trial
  export (Next.js 16.5, React 19.3, Cytoscape.js 3.35) was 1.2 MB, came out
  byte for byte the same twice, loads its scripts from its own origin, and
  holds six inline scripts per page, which a policy can admit by their hashes.
- **An agent's question is tied to its window.** The page answers one by typing
  arrow keys into Terminal (ADR-029 increment 5) and shows only the words of the
  call: no picture, no page, no reason beyond what the agent put there. The open
  question is known only from the host's transcript, so it is lost with the
  window. The health check has typed its line into an open question, twice, and
  the line was taken as the user's answer (BUG_198).

Rulings
-------

All thirty are the user's, of 2026-12-22 and 2026-12-23. Rulings 16 to 25 answer the user's
last ask of that day: an agent that can ask a question in its window can be set
to file it to the oracle, with everything needed to decide, so that the user is
never forced to go to the Mac or to look into the agent's window.

.. _adr-045-ruling-1:

**Ruling 1 — the style.** "Line map", chosen from three: each project is a
line and each task a stop on it. Not chosen: "Control room" (time is the
picture) and "Daily brief" (words first).

.. _adr-045-ruling-2:

**Ruling 2 — the line moves in time.** It opens at now, scrolls back through
finished work and forward through what is to come.

.. _adr-045-ruling-3:

**Ruling 3 — every setting.** Every setting can be changed from the page. A
critical one is locked behind the user's signature.

.. _adr-045-ruling-4:

**Ruling 4 — signatures are kept everywhere,** settings included. An unsigned
change to a locked setting is refused before work lands. This replaced an
earlier remark that a signature need not be stored. :ref:`Ruling 27
<adr-045-ruling-27>` says which changes it asks this of: those made from the
oracle.

.. _adr-045-ruling-5:

**Ruling 5 — when the passkey is asked.** Only when a setting gets looser: it
loosens a check, spends more, or lets more run unattended. Tightening is free.
Coding rules, commands the Mac runs, where the queue is kept, paired phones
and passkeys always ask.

.. _adr-045-ruling-6:

**Ruling 6 — who does what.** Next.js draws everything the user sees: queues,
settings, documents. invariant's Python engine stays the only part that reads
and changes projects, verifies passkeys and starts sessions. The rules exist
once.

.. _adr-045-ruling-7:

**Ruling 7 — diagrams.** Structure first: diagrams of parts and their links
become interactive Cytoscape.js ones, generated from the documents' own data in
the Archviz language. Sequence and state drawings stay Mermaid or PlantUML,
recoloured to match.

.. _adr-045-ruling-8:

**Ruling 8 — documents.** The Sphinx documents of every registered project are
readable in the oracle, in its style: read like a book, search all projects, go
from a task to its design and back, see what changed since the last look.

.. _adr-045-ruling-9:

**Ruling 9 — notes.** A note on a section becomes an item in that project's
backlog, with a link back, or goes to its running session.

.. _adr-045-ruling-10:

**Ruling 10 — light and dark** follow the device, on every screen.

.. _adr-045-ruling-11:

**Ruling 11 — landed and draft.** Documents show the landed version. A page
that a running session is changing says so and shows the draft with its changes
marked.

.. _adr-045-ruling-12:

**Ruling 12 — where it lives.** Inside invariant's repository. invariant's
checks must then cover TypeScript as well as Python, and the app follows all of
invariant's guidelines: four layers, SOLID, patterns, features as plug-ins,
documents before code.

.. _adr-045-ruling-13:

**Ruling 13 — the order.** Queues, settings, documents. The current page keeps
running until the new one can do everything it does; then it is removed.

.. _adr-045-ruling-14:

**Ruling 14 — one exception to two signed guidelines.**
``oracle.information-is-counted`` and ``oracle.only-exceptions-are-named`` get
one: a project's line may show its tasks one by one. Everything else stays
counted. The user signs the exact wording before the first building step; this
record proposes it (:need:`DEC_ADR_045_D4`).

.. _adr-045-ruling-15:

**Ruling 15 — the mockup is approved** as the design to build. Its boards are
described in full in :doc:`oracle-panel.rst </architecture/oracle-panel>`,
"The line map: the design of record (ADR-045)", because the canvas is not in
the repository.

.. _adr-045-ruling-16:

**Ruling 16 — where a question appears.** By default the whole question is in
the oracle and the window shows it in short. The first answer counts and closes
the other place. It is a setting of each project; the other values are the
oracle only, and the window first with the oracle after some minutes.

.. _adr-045-ruling-17:

**Ruling 17 — an incomplete question is refused** by the engine before the user
sees it, naming what is missing. Complete means: what it is about in plain
words, why it is asked now, what each choice leads to, which one the agent
recommends and why, and every picture, text or page it refers to attached.

.. _adr-045-ruling-18:

**Ruling 18 — while it waits** the agent does everything that does not depend on
the answer, then waits. The queue still holds: no second task starts in that
project.

.. _adr-045-ruling-19:

**Ruling 19 — what the user can do with it.** Tap a choice; write their own
answer, alone or added to a choice; ask back in the same place while the
question stays open; add a photo, or draw on a picture the agent sent; put it
off with a reminder.

.. _adr-045-ruling-20:

**Ruling 20 — the agent never decides on its own.** The user can ask its
opinion, it replies, and the user still decides. There is no "you decide" and no
default after a time.

.. _adr-045-ruling-21:

**Ruling 21 — voice in two steps.** First, talking in the oracle: an alert opens
the question, the oracle reads it aloud, the user answers by speaking. No phone
company is involved. Later, as an extra that is off until it is switched on, a
real ringing call through a German internet-phone provider. What becomes
of the call is :ref:`ruling 25 <adr-045-ruling-25>`.

.. _adr-045-ruling-22:

**Ruling 22 — when it asks aloud.** Only when everything stands still. A normal
alert comes first. Voice comes only when the agent has nothing left to do
without the answer, 15 minutes have passed unanswered, and it is inside the
hours the user set. All three are settings.

.. _adr-045-ruling-23:

**Ruling 23 — a spoken answer is read back** and counts only after the user's
yes. The written text is in the oracle and can be corrected. Nothing that needs a
signature is ever settled by voice.

.. _adr-045-ruling-24:

**Ruling 24 — the question boards are approved** (2026-12-23): boards 14 to 18, as
drawn. The screens for agents' questions are built together with the queues.

.. _adr-045-ruling-25:

**Ruling 25 — phone calls come later, as ideas of their own** (2026-12-23). The
ringing call to the user is a later step with its own backlog idea: it would slow
the first version, since the queue runs one entry at a time and the call needs
the question channel first. Calling other people is a separate idea, also for
later, with every call approved by the user before it is made. Neither has an
increment here; this record gives only the port a call would use.

.. _adr-045-ruling-26:

**Ruling 26 — two more locks** (2026-12-23). "Hours it may start work" and "Reopen
a lost window" ask for the passkey when they get looser, though the board drew them
without a lock.

*Note of 2026-12-23: the second name was wrong, and the mistake was the board's, not
the user's.* The board drew "Reopen a lost window: Once" over
``oracle.chain.failover``. That key says something else: how many further entries are
tried after one does not start. The page now calls it "When a task does not start,
try others". The user ruled on the wrong name, so its lock rests on
:ref:`ruling 5 <adr-045-ruling-5>`: more tries let more run unattended. A lost window
is reopened up to three times (:need:`DEC_ADR_038_D19`); those three are fixed in the
code and are no setting today. The boards were corrected the same day, and show
the lock on "Hours it may start work" too.

.. _adr-045-ruling-27:

**Ruling 27 — the passkey is for the oracle** (2026-12-23). It is asked only for
changes made from the oracle. At the Mac's keyboard the typed confirmation works
as today. The user was told that agents type on that Mac too, and chose this. It
withdraws a design reading of the proposed record, by which the terminal asked for
the passkey as well.

.. _adr-045-ruling-28:

**Ruling 28 — ADR-044's two screens** (2026-12-23) are drawn once, in the new app.
The engine half of its increments 4 and 5 is built as queued.

.. _adr-045-ruling-29:

**Ruling 29 — acceptance** (2026-12-23). The record is accepted and all 27
increments are queued.

.. _adr-045-ruling-30:

**Ruling 30 — a parallel mode comes first** (2026-12-23), as an idea
(:need:`IDEA_098`) and a record of its own (:need:`DEC_ADR_046`, which holds the
user's rulings on it), before this work starts. One task at a time stays the normal
way; the user can switch a project to parallel, and the orchestrator decides which
entries can run together. This record only says which of its increments could
(:ref:`below <adr-045-parallel>`) and leaves room on the line for several running
tasks (:need:`DEC_ADR_045_D3`).

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/A77jp7GKt8FjrhXQ4CwZS7 (the canvas
"Oracle redesign: styles", page "The design").

The shape
---------

.. mermaid::

   flowchart LR
       subgraph phone["Phone or Mac browser"]
           APP["the app: a static Next.js export"]
       end
       subgraph mac["invariant on the Mac, Python"]
           WEB["the web agent: pairing, HTTPS, files, /api/v1"]
           READ["reads: lines, settings, documents"]
           CMD["invariant commands: the only writers"]
           SIGN["signing: requests and passkeys"]
       end
       PROJ[("the projects")]
       HOME[("~/.invariant: derived files, notes, audit")]
       APP -- "files, and /api/v1" --> WEB
       WEB --> READ
       WEB -- "a confirmed action" --> CMD
       WEB -- "the passkey's answer" --> SIGN
       READ -- "reads" --> PROJ
       READ -- "keeps what it built" --> HOME
       CMD -- "writes and commits" --> PROJ
       CMD -- "waits for" --> SIGN

Decisions
---------

.. dec:: Rulings 6, 10 and 12: the app is a static export, shipped in the package and served by the Python web agent; no Node runs on the Mac
   :id: DEC_ADR_045_D1
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_008_D5, DEC_ADR_009_D10, DEC_ADR_009_D11
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEBSERVICE, COMP_AGENT_ORACLE_WEB

   - **The choice.** ``next build`` with ``output: "export"`` writes plain
     files. They are kept in the package, ``src/invariant/data/oracle_app/``,
     and ``oracle/web`` serves them beside ``/api/v1``. The source is
     ``oracle-app/`` at the repository's root.
   - **What it leaves as it is.** One origin and one process, so:

     .. list-table::
        :header-rows: 1
        :widths: 26 74

        * - Today
          - With the app
        * - Pairing and its cookie (:need:`DEC_ADR_008_D3`)
          - unchanged: the same cookie on the same name. A paired phone stays
            paired.
        * - Without a token, nothing (:need:`DEC_ADR_008_D4`)
          - unchanged, and it covers the app's files too: an unpaired request
            gets the "not paired" page. That page and the pairing form stay in
            Python, since they must work before any file may be served.
        * - Certificate, HTTPS only, ``Host`` and ``Origin`` rules
            (:need:`DEC_ADR_008_D19` to :need:`DEC_ADR_008_D23`)
          - unchanged
        * - Passkeys, bound to the certificate's name
          - unchanged: same name, so every registered passkey still signs
        * - Web push and its worker, ``/sw.js`` over ``/``
          - unchanged; its tap opens the app after the swap
            (:need:`DEC_ADR_045_D17`)
        * - The home-screen icon
          - unchanged until the swap; after it the same icon opens the app
        * - Start after a reboot
          - unchanged: the one LaunchAgent (:need:`DEC_ADR_008_D15`)
        * - The plain-HTTP fallback and its warning
          - unchanged; the warning is a field of ``/api/v1/meta``

   - **Installing without Node.** The built files are committed, so ``uv tool
     install`` from the repository, a wheel and an editable install all serve
     the app with no Node. Node is needed only to change the app.
   - **Built files stay true to their source.** The build writes
     ``build.json`` with the digest of everything it was made from (the app's
     sources, its lock file, its configuration). A Python test recomputes that
     digest and needs no Node; a change to the source without a rebuild fails
     it. The build id is fixed, so the same source gives the same bytes. Two
     sessions that both rebuilt conflict on generated files, and the answer is
     to rebuild, never to merge them by hand. The files are declared generated
     and are no source for coverage.
   - **The security policy.** One per page, written by the build and served by
     ``oracle/web``: nothing by default; scripts from the page's own origin
     and the export's inline scripts by their SHA-256 hashes; styles, fonts,
     images, data and frames from the page's own origin; no ``unsafe-inline``,
     no ``eval``, no other origin. The app sets styles through its style
     sheets and the browser's own objects, never through markup. Cytoscape.js
     adds one style element of its own unless it finds one by that id, so the
     app keeps an empty element there and has the one rule in its own style
     sheet. One frame has a policy of its own (:need:`DEC_ADR_045_D11`).
   - **Speed.** The listener answers HTTP/1.0 today, one TLS connection per
     file. It moves to HTTP/1.1 with connections kept open, within the caps of
     :need:`DEC_ADR_008_D14`. Files named by their content are ``private`` and
     kept by the browser for good; pages and data stay ``no-store``.
   - **Pages.** An export knows no project or document name, so what a screen
     shows is in its query (``/app/documents?project=…&page=…``), read in the
     browser. The browser's Back button works because each screen is an
     address.
   - **Look.** The approved colours, light and dark, are one file of tokens
     the app's style sheets and the Sphinx style (:need:`DEC_ADR_045_D13`)
     are both made from. ``prefers-color-scheme`` picks between them; nothing
     is stored and there is no switch (ruling 10). The board's typeface,
     Overpass, is under the Open Font License and is shipped with the app, not
     fetched. This ends "no web font" and "dark first"
     (:need:`DEC_ADR_009_D11`) and keeps "no other origin".
   - **Refreshing** is :need:`DEC_ADR_008_D6`'s: the app polls, says how old
     its data is, and never stops trying.

   **Not chosen.** *A Node server beside the Python one*: two processes and
   two ports, or a proxy in between; a second agent to start after a reboot;
   the token check, the certificate and the ``Origin`` rules written twice,
   against "the rules exist once"; and Node 20 or later on every Mac that
   only wants to look. It would buy rendering on the server, which a page with
   one reader does not need. *Building on the user's Mac at
   install*: the same Node demand, and an install that can fail in a place
   nobody looks. *Publishing the built files elsewhere and fetching them*: a
   network call and a second version to keep in step.

.. dec:: Ruling 6: one versioned contract, declared in Python, typed in TypeScript from the same declaration; the engine words what it knows
   :id: DEC_ADR_045_D2
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_009_D3
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_PANEL, COMP_ORACLE_WEBACTIONS

   - **``/api/v1``.** New routes live under it. The routes of today's page keep
     their addresses and shapes until that page goes, so neither page can
     break the other.
   - **Declared once.** ``oracle/contract`` (new) declares each route's
     request and answer as Python types and writes them as a JSON Schema kept
     in the repository. Each feature has its own module and schema file in it, so two
     features never edit the same one. The app's types are generated from those
     schemas, never written by hand. A Python test holds every answer to the schema; a
     TypeScript test holds the app's readers to recorded answers of the same
     schema. A schema that changed without its generated types fails a test.
   - **What the version is for.** App and engine ship together, so they can
     disagree in one place only: a tab or a home-screen app left open over an
     update. Every answer carries ``api`` (the major), ``build`` (the app's
     digest) and ``boot``. A different ``build`` makes the app load itself
     again, once, when nothing is being typed or signed. A field added is no
     new major. A field removed or changed is, and then the old major goes in
     the same change: nobody outside this repository is promised the
     interface, and no shim is kept.
   - **The routes:**

     .. list-table::
        :header-rows: 1
        :widths: 44 56

        * - Route
          - Answers
        * - ``GET /api/v1/meta``
          - the version, the build, what is offered here (signing, push), the
            plain-HTTP warning, which plug-ins this server has
        * - ``GET /api/v1/lines``
          - what waits, a line per project around now, the counts
        * - ``GET /api/v1/lines/<project>?before=&after=``
          - more stops, back or forward
        * - ``GET /api/v1/stop?key=``
          - one stop: what it is, why, and what may be done
        * - ``GET /api/v1/confirm?key=``, ``POST /api/v1/act``, ``GET
            /api/v1/job?id=``
          - today's confirm, nonce, act and job
            (:need:`DEC_ADR_008_D8` to :need:`DEC_ADR_008_D10`), unchanged
        * - ``GET /api/v1/settings?project=``
          - every setting with its value, where it comes from, its choices and
            its lock
        * - ``POST /api/v1/settings/plan``, ``POST /api/v1/settings/apply``
          - what a change would write, then the change
            (:need:`DEC_ADR_045_D6`)
        * - ``GET /api/v1/signing``, ``POST /api/v1/signing/…``
          - the requests, and sign, decline, register, approve
        * - ``GET /api/v1/documents``, ``…/page``, ``…/search``,
            ``…/view``
          - the books, one page, a search, one diagram's data
        * - ``POST /api/v1/notes``
          - a note (:need:`DEC_ADR_045_D12`)
        * - ``GET /api/v1/questions``, ``…/<id>``, ``…/<id>/files/<file>``;
            ``POST …/<id>/answer``, ``…/ask-back``, ``…/later``, ``…/files``,
            ``…/speech``
          - the agents' questions (:need:`DEC_ADR_045_D20`,
            :need:`DEC_ADR_045_D22`, :need:`DEC_ADR_045_D23`)

     The talk routes of :need:`DEC_ADR_029_D5` and the reviews' move under
     ``/api/v1`` with the increments that draw them.
   - **Who may send.** Every route is behind the token. Every ``POST`` keeps
     the action rules: the page's own origin, a nonce where something runs, a
     body cap, one at a time, an audit line first.
   - **Words.** What is said about a project (a stop's title and state, why it
     cannot start, a setting's name and sentence, a refusal) is worded by the
     engine and sent as text, so the phone, the terminal and a notice cannot
     differ. The app holds only the words of its own controls ("Now", "Save",
     "All documents"), one file per plug-in. ``oracle.plain-words`` holds
     both. This narrows :need:`DEC_ADR_009_D3`, by which the page held no word
     at all.
   - **Routes are contributed.** ``oracle/web`` takes route groups the CLI
     injects (:need:`DEC_ADR_045_D14`); adding the documents adds no branch
     to it.

   **Not chosen.** *No version*: an open tab would fail in ways nobody can
   read. *GraphQL or a generated client*: one reader, a dozen routes. *Types
   written twice*: they drift, and nothing would say so.

.. dec:: Rulings 1 and 2: a project is a line, a stop says what is true, and "running" means a window is there
   :id: DEC_ADR_045_D3
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_009_D2, DEC_ADR_043_D1, DEC_ADR_043_D5, DEC_ADR_043_D10
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINSTEP, COMP_ORACLE_SCAN, COMP_ORACLE_PANEL

   - **The first screen,** top to bottom: the header with Queues, Documents
     and Settings; what waits for the user, each a card with its action
     (guidelines 1 and 2), or "Nothing waits for you."; one line per project;
     the counts (the landings with how many are worth a look, the leftovers, the
     week's allowance), each opening its own screen once that is drawn
     (:need:`DEC_ADR_045_D17`). What folds is in oracle-panel.rst, "Boards 1 and 2". The strip of tiles
     and the groups Problems, Working and Idle go: a problem is a card if the
     user must act on it and a red stop on its line otherwise.
   - **One owner.** ``oracle/lines`` (new) joins the queue, the ledger, the
     scan's rows and the walk of ``oracle/chain`` into lines. It decides what
     each stop is; it reads no file itself and writes nothing. ``chainview``
     keeps what may be done and each action's command.
   - **What a stop is** is decided in this order, the first that holds:

     .. list-table::
        :header-rows: 1
        :widths: 17 48 35

        * - Stop
          - True when
          - What may be done
        * - Asks you
          - its session has an open question (:need:`DEC_ADR_045_D18`), waits on
            a permission or an answer, or reported that it needs the user
          - open the question. A permission or an input asks through the session's
            own screen, on today's page until increment 14
        * - Reopening by itself
          - its window is gone and the chain's next try is due
            (:need:`DEC_ADR_038_D22`: ``reopening``)
          - nothing is asked; pause the chain to keep it closed
        * - Stuck, it waits for you
          - its window is gone and no try comes on its own (``stuck``), with the
            chain's reason: three tries spent, no conversation, no way to open a
            window, other work started after it, a window beside it, or it cannot
            be told
          - three tries spent: resume the chain, which tries three times more.
            Every other reason: no button, one sentence saying what to do on the
            Mac
        * - Running
          - the ledger follows this start **and** the scan sees a live window
            of its session, or the window is still opening
          - open the conversation, read its design, pause after this task
        * - Quiet
          - a live session nothing follows, idle for longer than
            ``oracle.chain.stall_after``
          - open the conversation, close the window
        * - Can never start
          - one of its waits can never be met (``core/queue.NEVER``), or a
            loop of waits holds it
          - try the failed task again, start it without the wait, take it off
        * - Held up
          - it is next, and the project's open windows or sessions keep the
            chain from starting it (:need:`DEC_ADR_038_D21`: the ledger's ``idle``
            names the window); it starts by itself ten minutes after they close
          - show the windows, close them
        * - Waits
          - a wait is not met yet
          - stop waiting, move, take off
        * - Offer
          - an entry of the ``propose`` mode, or a proposal
          - add to the queue, start now, dismiss
        * - Ready
          - queued with nothing in its way
          - start it next, move, change model or effort, take off, read its
            design
        * - Failed, Finished
          - the entry's own state
          - see why, try again; read its design, see what changed

     The line's own sentence is the worst of its stops ("Working", "Waits for
     your answer", "Held up by 2 open windows", "Working, 7 tasks can never
     start"). It never says "Working" with no window. Where nothing runs it says what
     the chain waits for, in the chain's own cases (:need:`DEC_ADR_038_D21`): "Starting soon",
     "Held up by 2 open windows", "Waiting for its hours" or another limit, "Not
     running", "Paused".
   - **More than one running stop.** A line's now is a list from the first version
     of the contract, with one stop in it while one task runs. Each start the
     ledger follows is judged on its own, so one can run, one ask the user and one
     have lost its window. The running stops stand next to each other, between
     what is finished and what is to come; the line opens at the first of them, and
     its sentence counts them ("Working on 3 tasks"). "Held up" is judged by the
     project's own mode, since open windows hold nothing up where several may run.
     How the ledger follows several starts is the parallel mode's record to say
     (:need:`DEC_ADR_046`). No board shows this: the user looks at
     it on their phone when it is built.
   - **A lost window is brought back by the chain,** not by this record
     (:need:`DEC_ADR_038_D17` to :need:`DEC_ADR_038_D22`): up to three tries, 60 s,
     5 minutes and 15 minutes after each loss. ``oracle/lines`` reads
     ``chainstep.standing`` and the ledger's ``current.lost``, asks nothing itself,
     and takes the reason's words from the table the page has today.
   - **Like stops fold.** Stops next to each other of the same kind that share
     the same cause are one ("7 tasks, can never start"); the ends of the
     drawn part are counts ("82 earlier", "120 more").
   - **Titles.** A stop goes by its work item's title, or the entry's own
     words where it has no item, never by an id (guideline 5). The ids are
     under Technical details. An entry's model and who signed it are on its
     sheet (IDEA_089).
   - **Times.** From now on each start's end is also appended to
     ``<oracle home>/oracle/history/<project>.jsonl``: the entry, when it
     started, when it ended, how. The ledger's cap of 100 stays. A stop from
     before has no time and says nothing in its place. Finished stops stand in
     the order they ended where that is known, else in the queue's order. The
     file is machine-local (:need:`DEC_ADR_007_D9`), and no time is written
     into a project. No screen shows tokens or cost: those records are not
     complete enough to rely on.
   - **How far.** The first answer holds the stops around now, some eight back
     and eight forward. Scrolling asks for more. A line's name opens the
     project top to bottom, which is the same data drawn down the page and,
     where a plan is on record, says how far the running task is ("5 of 7
     parts done").

.. dec:: Ruling 14: the two guidelines' exact new words, and the command that puts a rule's words to the user's signature
   :id: DEC_ADR_045_D4
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_043_D2, DEC_ADR_043_D3
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES

   - **``oracle.information-is-counted``**, proposed statement:

       It gets one row and its own screen, never a card per item, a strip tile
       or an alert. One exception: a project's line may show that project's
       tasks one by one, finished and coming ones included, as stops on the
       line and never as cards, tiles or alerts.

   - **``oracle.only-exceptions-are-named``**, proposed statement:

       A list of like items names the ones that differ and counts the rest;
       more than three like cards fold into one row. One exception: a
       project's line may name that project's tasks one by one, as stops on
       the line, with a count in place of the stops it does not draw.

   - **Why a command.** Nothing changes a rule's words today
     (:need:`DEC_ADR_044_D5` says so too), ``guidelines except`` works per
     path and would free the whole page, and no agent edits the ruleset by
     hand. So the ``guidelines`` group gains ``invariant guidelines amend
     <rule> --file <new words> (--by <who> | --to <signer>) --reason <why>``:
     the statement, ``applies_to`` or both. It confirms and signs as
     ``guidelines add`` does, writes ``ruled`` and the log's record, and adds
     an ``amended`` entry naming the decision. Verdicts already recorded on
     the rule are judged again, because its statement changed
     (:need:`DEC_ADR_037_D16`).
   - **The same request widens where the rules look.** The seven ``oracle.*``
     rules name today's page modules. Their ``applies_to`` gains the app's
     sources and the engine modules that word it, and the five ``solid.*``
     rules, ``patterns.named-or-declined``, ``docs.design-before-code`` and
     ``plugins.features-are-plugins`` gain ``**/*.ts`` and ``**/*.tsx``.
     Widening needs no ruling (:need:`DEC_ADR_032_D7`), and it is shown with
     the rest so that the user sees it.
   - **First.** This is increment 1. No screen is built before it is signed.

.. dec:: Rulings 3 and 5: every setting is described once, with its choices from safest to freest and its lock
   :id: DEC_ADR_045_D5
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CORE_MANIFEST, COMP_CORE_RULINGS, COMP_CORE_HOME, COMP_CORE_QUESTIONNAIRE, COMP_DATA_QUESTIONNAIRE

   - **One description.** ``core/settings`` (new, Entities) loads
     ``data/settings/catalogue.yaml``: for each key its name and one sentence
     in plain words, its group, the shape of its value, the words of its
     choices, its **order** and its **lock**. The page, ``config show``,
     ``config set``, the hook and the landing all ask it.
   - **The order** says which way is looser. There are few kinds:

     .. list-table::
        :header-rows: 1
        :widths: 22 78

        * - Order
          - Looser is
        * - ``list``
          - further along the listed choices, safest first (block, ask, warn,
            off)
        * - ``higher``, ``lower``
          - a larger number, or a smaller one. "No limit" is the loosest or
            the safest, as the entry says
        * - ``adding``, ``removing``
          - an item more, or an item fewer, in a list
        * - ``ladder``
          - a higher rung: the model ladder (:need:`DEC_ADR_037_D22`) or the
            host's effort levels. It spends more
        * - ``span``
          - hours not inside the ones before

     Two values that cannot be compared (one item added and one removed) are
     looser, so nothing slips through.
   - **The lock** is one of three: **free**, **looser** (the passkey is asked
     only that way) or **always**.
   - **Whether a check got looser** is answered by ``core/rulings`` today,
     for levels, the profile and shadowed lanes. ``core/settings`` asks it for
     those and holds no second list. What differs is the yardstick:
     ``core/rulings`` compares with the ``standard`` profile, at every load; a
     lock compares with the value before the change.
   - **No key without an entry.** A test walks every key the manifest and the
     user file accept and fails for one the catalogue does not hold. A new key
     cannot ship without a name, an order and a lock. The questionnaire keeps
     its questions; a test holds its choices to the catalogue's.
   - **A setting is never hidden.** A key the page cannot offer a control for
     (a mapping, a long list) shows its value and a text field checked as the
     command checks it.

.. dec:: Ruling 3: invariant config set is the one way a setting changes: planned, checked, signed when locked, written and committed
   :id: DEC_ADR_045_D6
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CMD_SETUP, COMP_CORE_MANIFEST, COMP_CORE_STORES, COMP_CORE_HOME, COMP_CORE_QUESTIONNAIRE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_RECORDCOMMIT

   .. mermaid::

      sequenceDiagram
          actor U as You
          participant A as The app
          participant W as Web agent
          participant C as invariant config set
          participant P as The project
          U->>A: pick a value
          A->>W: plan
          W-->>A: what changes, where, and whether it is looser
          alt free, or tighter
              U->>A: Save
              A->>W: apply (nonce)
              W->>C: run
          else locked and looser
              U->>A: Sign and save
              A->>W: apply (nonce)
              W->>C: run, the request filed
              W-->>A: the request and its challenge
              U->>A: Use my passkey
              A->>W: the signature
              W-->>C: verified, the wait ends
          end
          C->>P: write, log the signature, commit
          C-->>A: changed, from the next task on

   - **The command.** ``invariant config set <key> <value> [--project <p>]…
     [--level …] [--to <signer>]``, and ``--unset`` to let the value below
     show again. ``domains/settings`` (new, Use Cases) plans and writes;
     ``invariant configure`` keeps asking its questions and writes through the
     same use case where a lock applies.
   - **One project or all.** "This project" writes the project's own level,
     as :need:`DEC_ADR_017_D4` picks it: the repository's file, or the
     project's block in its store. "All projects" writes **each** project's
     own level, one commit each, under one signature. Not the user's
     defaults file: a project that sets the key itself would not follow it,
     and its other users would never see it. A project that cannot be written
     (a dirty file, a version that does not know the key) is named and the
     others go ahead. A setting that belongs to the Mac (the weekly allowance,
     the cap over all projects, the signing block, alerts) is written once, in
     ``~/.invariant/config.yaml``, and the page says "On this Mac".
   - **Provenance.** Each value says where it comes from in words: "Set in
     this project", "Your default on this Mac", "From its store", "Comes with
     invariant", and, where it is signed, by whom and on which day.
   - **Validation** is the load's own: the whole configuration with the new
     value is resolved and validated before anything is written
     (:need:`DEC_ADR_017_D6`), and the refusal's sentence is the answer. A
     check that cannot be lowered (a floored one) shows why in place of its
     choices.
   - **The write** keeps comments: it edits the lines of the key in place, as
     ``core/rulings``' writer does for a level, and writes nothing it cannot
     read back as meant.
   - **It commits.** A change from the page has nobody beside it to commit it,
     and a file left changed in the main checkout blocks the next landing. So,
     under a lock, the file and the log go into one commit of their own on
     the branch the main checkout is on ("Settings: <key>"), as a backlog
     write does (:need:`DEC_ADR_036_D4`), through the committer
     ``domains/recordcommit`` owns. If the file already has unsaved changes,
     or git is busy, nothing is written, the signature is not used up, and the
     page says so. In a session's worktree the command writes the worktree and
     commits nothing: the change lands with the session.
   - **A key whose change moves files** (``records.*``, ``paths.*``) is changed
     by the command that moves them. The page runs that command as a confirmed
     action where one exists and ``config set`` refuses the bare value,
     naming it.
   - **From the page** the request is filed by the command as for any ruling
     (:need:`DEC_ADR_037_D1`), marked as started by the user: no notification
     and no card, because the user is looking at it. The passkey is called on
     the tap of "Use my passkey", when the challenge is already there
     (:need:`DEC_ADR_037_B175`).
   - **When it holds:** from the next task on. A running session goes on with
     what it read at its start, and the page says so.

.. dec:: Rulings 4 and 27: a signature from the oracle, or a confirmation at the Mac, is kept beside the change it allows, and the landing refuses a loosened locked setting with neither
   :id: DEC_ADR_045_D7
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_021_D6, DEC_ADR_037_D4
   :affects: COMP_CORE_RULES, COMP_CORE_RULINGS, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_CMD_RULES, COMP_CMD_GUIDELINES

   .. list-table::
      :header-rows: 1
      :widths: 28 34 38

      * - Who loosens a locked setting
        - What is asked
        - What is kept, and the landing accepts
      * - the user, from the oracle
        - the passkey
        - the signed record
      * - an agent, with ``--to <signer>``
        - the user's passkey, on the oracle
        - the signed record
      * - a person at the Mac's keyboard
        - the typed confirmation and a name, as today
        - the confirmation: who, when, why, the key and its value
      * - anybody, by editing the file
        - nothing
        - nothing: the landing refuses it

   - **The signed record** is ADR-037's, in ``signed-rulings.jsonl``, which sits
     beside the ruleset, or beside the configuration in a project with no
     ruleset. Its plan holds the key, the level, the value before and after,
     and the file before and after. A lowered check also keeps its entry under
     ``enforcement.rulings``, now with ``signed`` (:need:`DEC_ADR_044_D10`).
   - **One signature over several projects.** Each project's log gets its own
     plan and the fingerprints of the others, never their names: a repository
     others can read must not list the user's other projects. The signature
     covers the list of fingerprints, so each record still verifies alone.
   - **The confirmation** is ADR-021's, under ``enforcement.rulings``: a loosened
     check as today, any other locked setting as ``setting.<key>`` with the value it
     allows beside ``by``, ``date`` and ``reason``. ``config set`` at a terminal
     shows what it would write, asks ``[y/N]``, needs ``--by`` and ``--reason``, and
     refuses without a terminal or under ``--json`` unless ``--to`` names a signer,
     as every ruling command does (:need:`DEC_ADR_021_D7`,
     :need:`DEC_ADR_037_D1`). ``rules loosen`` and the ``guidelines`` rulings keep
     the terminal route they have, and their signed one (:need:`DEC_ADR_044_D10`).
   - **The landing.** ``config.changes_signed`` (new, ``block`` in every
     profile, never lowered) resolves the configuration at the merge base and
     as the change leaves it, over the same lower levels, and asks
     ``core/settings`` which locked keys got looser. Each needs one of the two,
     new in the change and naming that key and that value: a signed record,
     verified as :need:`DEC_ADR_037_I2` verifies a ruling, or a confirmation. A tightening, a free key and a
     value that was already there need nothing.
   - **A hand edit by an agent.** ``config.rulings_by_user`` asks the same
     question of the text an edit would leave, and refuses one that loosens a
     locked key or writes a confirmation itself, naming ``invariant config set …
     --to <signer>``. An edit through the shell is not seen there, as today, and
     meets the landing.
   - **A hand edit by the user** is judged the same way when it lands with a
     change. The user's own commit straight onto the main branch passes no
     landing; the Settings screen then shows the value as "changed by hand".
     A value confirmed at the Mac reads "Confirmed at the Mac by <name>", one from
     the oracle "Signed by <name>".
   - **The Mac's own file** passes no landing. ``config set`` keeps the last
     accepted values of its locked keys beside it, with who confirmed or signed
     each. Before the chain starts a task, and at every landing, a looser value
     than the accepted one is a problem: "The weekly allowance was raised and
     nobody confirmed it", with "Sign it" and "Put it back". This finds a change; it
     does not prevent one, since whoever may write that folder may write both
     files, as is true of the list of signers today.
   - **What this leaves open,** by :ref:`ruling 27 <adr-045-ruling-27>`: whoever
     types at the Mac can confirm. An agent that gives itself a terminal, or writes
     a confirmation through the shell, is not told apart from the user by this
     check. The value and the name stand in the project's history and on the
     Settings screen, so it can be seen afterwards. A signature is the only proof
     that it was the user, and it is kept for every change made from the oracle.
   - **Fail closed.** A log that cannot be read, or a signer this Mac does not
     know, fails the check and says why.

.. dec:: Ruling 5 applied: every setting, its order and its lock
   :id: DEC_ADR_045_D8
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CORE_MANIFEST, COMP_CORE_HOME, COMP_CORE_RULINGS, COMP_MANIFEST_FILE

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): a new key,
   ``oracle.chain.common_files``, is locked when it gets looser, which is adding a
   file (:need:`DEC_ADR_046_D21`).

   "Looser" gives the direction that asks for the passkey in the oracle, and for the typed confirmation at the Mac. The hours are locked by :ref:`ruling 26 <adr-045-ruling-26>`, and
   ``oracle.chain.failover`` by ruling 5, as the note there says. The board leaves "Usual kind of
   work", the quiet and health times and alerts free, and so does this table.

   .. list-table::
      :header-rows: 1
      :widths: 50 12 38

      * - Key
        - Lock
        - Looser is
      * - **Queue**
        -
        -
      * - ``oracle.chain.queue``, ``oracle.chain.backlog``
        - looser
        - off, propose, auto
      * - ``oracle.chain.mirror``
        - looser
        - on
      * - ``oracle.chain.mirror_states``, ``.delivered_states``
        - looser
        - adding a state
      * - ``oracle.chain.reproduce_first``
        - looser
        - off: a bug is no longer proven first
      * - ``oracle.chain.daily_cap``, ``chain.machine_cap`` (Mac)
        - looser
        - higher; no limit is loosest
      * - ``chain.weekly_usage_max`` (Mac)
        - looser
        - higher
      * - ``oracle.chain.hours``
        - looser
        - hours not in the ones before; any time is loosest
      * - ``oracle.chain.failover`` ("When a task does not start, try others")
        - looser
        - higher. The three tries to reopen a lost window have no key
      * - ``oracle.chain.prompt``, ``.reproduce_prompt``
        - always
        - what a session is told to do with nobody there, so treated as a
          command
      * - ``oracle.chain.bind_wait``, ``.kill_after``, ``.stall_after``,
          ``.health_after``, ``.health_reply``, ``.end_window``,
          ``.end_window_wait``, ``oracle.reviews.days``
        - free
        -
      * - ``oracle.questions.where``, ``.window_minutes``, ``.keep_days``,
          ``.voice_when``, ``.voice_after``, ``.voice_hours``
        - free
        - (new, :need:`DEC_ADR_045_D18`, :need:`DEC_ADR_045_D23`); no value
          answers a question
      * - ``oracle.questions.incomplete``
        - looser
        - refuse, mark
      * - ``records.queue``, ``paths.queue``
        - always
        - where the queue is kept (ruling 5)
      * - **Checks before work lands**
        -
        -
      * - ``enforcement.profile``
        - looser
        - strict, standard, loose
      * - ``enforcement.rules.<check>``, each check
        - looser
        - block, ask, warn, off; a floored check cannot be lowered at all
      * - ``enforcement.rulings``
        - (none)
        - shown, never edited: a signature or a confirmation at the Mac writes it
      * - ``methodology.gates.coverage_min``
        - looser
        - lower
      * - ``methodology.gates.coverage_scope``
        - looser
        - all, affected, touched
      * - ``methodology.gates.coverage_exclude``, ``.non_source``,
          ``.coverage_advisory_paths``
        - looser
        - adding a path
      * - ``methodology.gates.coverage_baseline``, ``guidelines.baseline``
        - looser
        - naming a file, or another one
      * - ``methodology.gates.schedule.cadence_days``
        - looser
        - higher; not set is loosest
      * - ``methodology.gates.schedule.grace_days``
        - looser
        - higher
      * - ``methodology.gates.schedule.gates``
        - looser
        - adding a check: it leaves each change for the daily run
      * - ``methodology.gates.schedule.held_paths``
        - looser
        - removing a path
      * - ``methodology.gates.build_timeout``, ``methodology.pipeline``
        - free
        -
      * - ``methodology.extra_machines``
        - looser
        - adding a file: it may replace a built-in lane and its checks
      * - ``docs.needs.state``
        - looser
        - enforced, migrating
      * - ``docs.require_diagram_update``
        - looser
        - off
      * - ``docs.needs.types``, ``.require_links``, ``.refused_paths``,
          ``docs.assess.checks``, ``docs.assess.sections``
        - looser
        - removing an entry
      * - ``docs.needs.decision_statuses``, ``docs.assess.areas.exclude``
        - looser
        - adding an entry
      * - ``docs.onboarding``
        - looser
        - incremental, all at once, off
      * - ``docs.format``, ``.diagrams``, ``.index``, ``.adopt.*``,
          ``docs.assess.areas.from``, ``.globs``, ``.declared``
        - free
        -
      * - ``privacy.enabled``
        - looser
        - off
      * - ``privacy.patterns``, ``.extra``, ``.scope``
        - looser
        - removing an entry
      * - ``privacy.allow``
        - looser
        - adding an entry
      * - ``memory.managed``, ``memory.index_generated``
        - looser
        - off
      * - **Models and agents**
        -
        -
      * - ``host.window_model``, ``host.tier_map``, ``agents.tiers``
        - looser
        - a higher rung; a forbidden model is refused
      * - ``host.window_effort``, ``host.tier_effort``
        - looser
        - a higher effort
      * - ``host.forbidden_models``
        - looser
        - removing a model
      * - ``agents.library``, ``agents.roles.design``, ``.review``,
          ``.judge``
        - looser
        - removing an agent: a check on who did the work goes with it
      * - ``agents.local``, ``agents.overlays``, ``host.launch``
        - free
        -
      * - ``host.kind``
        - always
        - which program the Mac runs
      * - ``signing.minimum_model`` (Mac)
        - looser
        - a higher rung: fewer models ask
      * - ``signing.model_ladder`` (Mac)
        - always
        - it redraws the order itself
      * - ``signing.wait_minutes`` (Mac)
        - free
        -
      * - **Coding rules**
        -
        -
      * - a rule loosened, retired, reworded, excepted, added, or a plug-in
          ruling; ``guidelines.ruleset``
        - always
        - (ruling 5)
      * - ``guidelines.checklist``, ``.instruction_files``, ``.injection.*``,
          ``.verdicts.note_max_chars``
        - free
        -
      * - **Project**
        -
        -
      * - ``commands.*``, ``steps``, ``targets``, ``discover``, ``vars``
        - always
        - commands the Mac runs, or text put into them
      * - ``project.ecosystems``
        - looser
        - removing one
      * - ``project.name``, ``questionnaire.*``
        - free
        -
      * - ``session.push``
        - looser
        - on
      * - ``session.exempt_paths``, ``items.exempt``
        - looser
        - adding a path; on
      * - ``session.plan_stale_days``
        - looser
        - higher
      * - ``session.worktree_dir``, ``.worktree_prefix``, ``items.backend``,
          ``.path``, ``.closed_path``, ``.id_prefix``, ``.id_strategy``,
          ``.commit_on_write``
        - free
        -
      * - every other ``records.*`` and ``paths.*``, ``store_naming``,
          ``repos`` (Mac)
        - always
        - where a record is kept; the command that moves it does the change
      * - ``version``
        - (none)
        - the file's format, not a setting
      * - **Phones and signatures**
        -
        -
      * - alerts on this phone
        - free
        -
      * - paired phones: one more; one fewer
        - always; free
        - removing a phone is free, as the board says
      * - passkeys: add, revoke
        - always
        - (ruling 5); the first one is added at the Mac
      * - phone permission rules: remove one
        - free
        - giving one stays :need:`DEC_ADR_029_D9`'s

.. dec:: Rulings 8 and 11: the oracle builds each project's documents itself, landed and draft, in the project's own environment, and keeps the result
   :id: DEC_ADR_045_D9
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_DOMAINS_DOCS, COMP_ORACLE_WEB, COMP_CORE_NEEDS

   .. mermaid::

      flowchart LR
          M[The main branch moved] --> X[Its files, copied out of git]
          S[A draft is opened] --> T[The session's worktree]
          X --> B["Sphinx, in the project's own environment"]
          T --> B
          B --> P["pages, needs.json, drawings"]
          P --> C[Cleaned to plain elements]
          C --> K[("kept under ~/.invariant")]
          K --> R[Read, search, compare, draw]

   - **How a project becomes data.** The project's own ``.venv`` runs
     Sphinx's HTML builder through a small driver invariant ships, which
     listens to ``html-page-context`` and writes each page's title, body and
     table of contents; ``needs_build_json`` writes ``needs.json`` in the same
     run. Tried on this repository: 73 pages, no warning, under a minute.
   - **Why the HTML builder and not the JSON one.** Both gave the same pages
     here. But a ``needflow`` directive warns under any builder but HTML
     (:need:`DEC_ADR_018_D5`), and a project's own extensions are proven
     against the HTML build its landing already demands. The JSON builder
     would have been one more output nobody checks.
   - **Landed.** Built when a project's main branch has moved, from the files
     of that commit copied to a temporary folder, so an unfinished edit in the
     main checkout never shows and nothing in the project is touched. One
     build at a time, at low priority. While it runs, and when it fails, the
     last good one is shown with its age and the reason.
   - **Draft.** A running session's documents are built from its worktree,
     only when its branch changed files under the docs source and only once
     somebody opens the draft; built again when the files changed since. A
     draft that does not build says so.
   - **Not strict.** A warning does not hide a page from its reader. The
     strict build stays the landing's.
   - **Where it is kept.** Under ``<oracle home>/oracle/documents/``: derived,
     safe to delete, one landed build per project and the drafts in use.
   - **It runs project code.** ``conf.py`` is code, as it is for ``invariant
     docs build``, which this Mac runs for the same projects already. A
     project that is not registered is never built.
   - **Who runs it.** ``oracle/documents``, inside the web agent and off the
     request path. The watcher stays what it is, and a Mac without the page
     builds nothing.
   - **A project with no documents project** is listed and says it has none. A
     missing environment names ``invariant docs venv``.

   **Not chosen.** *Reading the strict build's own output*: it exists only
   where a session ran it, and a draft or an older landing has none.
   *Showing Sphinx's finished pages in a frame*: another look, other scripts,
   no change marks, no notes. *Reading the reStructuredText in the app*: a
   second Sphinx.

.. dec:: Ruling 8: a page is a tree of allowed elements, never markup; search, "changed" and "draft" are read from it
   :id: DEC_ADR_045_D10
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_WEB, COMP_CORE_NEEDS

   - **Untrusted.** A page's text is written by agents and by other people's
     tools, and it is shown on the origin that can sign. So the engine turns
     the built HTML into a tree of known elements (headings, paragraphs,
     lists, tables, code, links, images, needs, diagrams) with known
     attributes. Anything else is dropped, scripts and event handlers first,
     and what was dropped is counted and said ("1 part cannot be shown
     here"). The app draws the tree with its own components. It never sets
     markup from a string, which keeps :need:`DEC_ADR_008_D5`'s rule.
   - **Links** inside the documents become links of the app; a link to a need
     goes to its place; a link outside opens outside, with no referrer. Images
     are copied and served from the page's origin.
   - **Reading like a book:** the project's own table of contents, a page, the
     next and the one before, the place kept on return. A very long page
     (this repository's backlog is one) is sent in parts.
   - **Search** over every project is one full-text index in SQLite, the
     standard library's, filled as builds finish and asked by the engine. It
     answers per page how often and where. The phone downloads no index, and
     Sphinx's own is per project and has none of this.
   - **What changed.** Each block of a page has a fingerprint of its text.
     "New since you last looked" compares the landed blocks with those kept
     when the user last had the page open; a draft's marks compare the draft
     with the landed page. One comparison serves both, and it names words
     changed, not lines of source. The last look is one per user, shared by
     their devices, kept under ``<oracle home>/web/`` because it is a record
     and not derived. There is no count of unread pages anywhere: the list
     says what is new and stops there (guideline 3).
   - **What a paired phone can now see** is every registered project's
     documents, beside the conversations it can read since ADR-029. The gates
     are the same two, the private network and the pairing, and removing a
     lost phone is one free tap on any other. Nothing about documents asks for
     the passkey, which guards changes, not reading.

.. dec:: Ruling 7: structure is drawn by Cytoscape.js from the needs; sequences and states stay as they are, recoloured
   :id: DEC_ADR_045_D11
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CORE_NEEDS, COMP_DOMAINS_DOCS

   - **A view is a question asked of the needs.** ``core/needviews`` (new)
     answers one from ``needs.json``: its elements, its links, what nests in
     what. The app draws the answer. Nobody draws a box, as Archviz has it.
   - **What is drawn first.** The data has links where decisions name what
     they shape, so the first view is **what a decision changes**: the
     decision, its parts grouped by where the documents describe them, each
     saying how many of the decision's points touch it. Then **what shaped a
     part**: a component with the decisions on it. Both work for every project
     today.
   - **The map of parts needs more links.** Three of 149 components here name
     what they use. A map drawn now would be a scatter of boxes, and a derived
     one would show imports the documents do not state. So the view is drawn
     only from links that exist, and a page keeps its hand-drawn diagram until
     the needs it shows hold those links. Moving a diagram's arrows into
     ``uses`` links is work on the documents, page by page, each in the change
     that touches the page; the increment that builds the view does it for one
     page of this repository, as the example.
   - **The language is Archviz's:** colour says the layer, shape says the
     type, the line says the relation, from ``design/archviz/tokens.json``. A
     project's own need types are mapped by the roles it declares
     (``docs.needs.types``); a type with no shape is a plain box. The labels
     use the app's typeface. A view past some forty elements is split
     (Archviz's own limit), and says so.
   - **On the phone** a tap marks a part and its neighbours, says what it is
     and opens its page. Every view is also a list of the same parts, for a
     screen reader and for a view too large to tap. Moving parts about and
     keeping their places is not offered.
   - **Mermaid** is drawn in the browser by the library shipped with the app,
     in the token colours. It needs inline styles, which the page's policy
     forbids, and its input is untrusted. So it runs in a frame of its own: no
     access to the page, no network, its own policy, the whole frame one file.
     That file is the one path that may be framed, by this origin alone.
   - **PlantUML** is drawn during the build by the project's own PlantUML with
     a theme invariant hands it, once per palette. The app shows the pictures.
     Without Java the page shows the diagram's source and says why.
   - **A hand-drawn structure diagram** stays readable the same two ways until
     its page has a view.

   **Not chosen.** *Turning Mermaid's structure diagrams into Cytoscape ones
   by reading their source*: it would keep two sources of truth for the same
   picture. *Deriving the map from imports*: it is not the documents' data
   (ruling 7), and an import graph is not the design.

.. dec:: Rulings 8 and 9: a note is kept first and filed second, and a task and its design are one tap apart
   :id: DEC_ADR_045_D12
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_DOMAINS_WORKITEM, COMP_DOMAINS_RECORDCOMMIT, COMP_CMD_ITEMS, COMP_ORACLE_TALK, COMP_CORE_QUEUE

   - **Kept first.** A note, its page, its section and the sentence it is
     about are written to ``<oracle home>/web/notes.json`` before anything
     else, so a busy project never loses one.
   - **Then filed.** ``invariant item new idea`` runs in the project's main
     checkout, under the lock every item write takes, and commits that one
     file, whatever ``items.commit_on_write`` says: a note from the phone has
     nobody beside it to commit it, and a file left changed would block the
     next landing. The item says what the note says, quotes the sentence, and
     links to the page, or to the need when the section is one. It carries no
     design (``docs.items-carry-no-design``). A backlog kept in a store is
     written there as any item is, by the store's own rules and locks.
   - **Busy.** If the items file has unsaved changes, git is busy, or the lock
     is held, the note waits and is tried again. The section says "Not in the
     backlog yet: the project is busy." Nothing is forced.
   - **Privacy.** The note goes through the project's privacy scan before it
     is filed, as every item does. A finding is shown with the words that
     caused it, and the user changes them.
   - **Or to the running session**, offered only where one works on that page
     or that project: one message by ADR-029's ordinary send, with its Undo.
   - **The mark.** The section shows the note and what became of its item, and
     says when the work has landed. The mark is found by the section's
     heading; if the heading went, the note stands at the top of the page.
   - **From a task to its design:** the item's ``decided_by``, the entry's
     ``increment`` and the pages its session changed give "Read its design".
     It is offered only where one of them names a page. **Back:** a page lists
     the tasks behind it, by the same links read the other way.
   - Today 36 of 298 items here name their decision, so many tasks will not
     offer it. Linking more is the documents' work and not this record's.

.. dec:: The pages Sphinx writes on their own get the same look, from the same tokens, as a theme invariant writes into a project
   :id: DEC_ADR_045_D13
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_DOMAINS_DOCS, COMP_DATA_SCAFFOLD, COMP_CMD_SETUP

   The user asked that the Sphinx documents' own style follow the new design.

   - A theme of one style sheet, one template and the bundled font, light and
     dark by the device, made from the app's token file and the Archviz one.
   - ``invariant docs theme`` writes it into the docs project (``_theme/``)
     as managed files and says which two lines ``conf.py`` needs. It edits no
     ``conf.py``. A new project's starter has it from the start.
   - Files in the project and not a package: the docs environment is pinned
     and knows nothing of invariant (:need:`DEC_ADR_018_D4`), and it must
     build on a machine without it.
   - A Mermaid diagram on such a page keeps its own drawing, in the token
     colours. No Cytoscape there: that is the oracle's.
   - Each project takes it when its owner runs the command. No project is
     changed by this record.

.. dec:: Ruling 12: the app in four layers, its features as plug-ins that own both halves, each principle met by name
   :id: DEC_ADR_045_D14
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CORE_GUIDELINES, COMP_ORACLE_WEB, COMP_CLI_MAIN

   **The layers.** The ruleset's one map gains the app's paths; the four
   derived rules then hold in TypeScript as in Python, through
   ``adapters/node``'s import reader (:need:`DEC_ADR_032_D3`).

   .. list-table::
      :header-rows: 1
      :widths: 24 38 38

      * - Layer
        - In the app, under ``oracle-app/src/``
        - Holds
      * - Entities
        - ``entities/``, ``plugins/*/entities/``
        - the generated contract types and pure values: a line's geometry,
          a view's graph, a change mark
      * - Use Cases
        - ``use-cases/``, ``plugins/*/use-cases/``
        - polling, a confirmed action, signing, a note; each names the
          interfaces it needs
      * - Interface Adapters
        - ``adapters/``, ``plugins/*/adapters/``
        - the ``/api/v1`` client, the passkey call, the clock, what a screen
          shows of a use case's state
      * - Frameworks & Drivers
        - ``app/``, ``ui/``, ``plugins/*/ui/``
        - Next.js routes, React components, Cytoscape.js; ``app/`` is the
          composition root

   **The Python side** by layer: ``core/settings``, ``core/needviews``
   (Entities); ``domains/settings`` (Use Cases); ``oracle/contract``,
   ``oracle/lines``, ``oracle/appfiles`` (what files there are and their
   policy), ``oracle/documents`` (Frameworks & Drivers, as all of ``oracle/``
   is).

   **New arrows,** each inward or within a layer: ``core/settings →
   core/rulings``, ``core/modelline``; ``core/rules → core/settings``;
   ``core/needviews → core/needs``; ``domains/settings → core/settings``,
   ``core/manifest``, ``domains/signing``, ``domains/recordcommit``;
   ``oracle/lines → oracle/chain``, ``oracle/scan``, ``core/queue``;
   ``oracle/documents → core/needviews``, ``domains/docs``; ``cli →`` each of
   them, to compose. ``oracle/web`` gains only ``→ oracle/contract`` and ``→
   oracle/appfiles``: the reads reach it as injected route groups. No arrow
   reaches ``hosts/``. The app imports no Python and the engine no TypeScript;
   the schema file is all they share.

   **Plug-ins.** A feature owns its two halves, so taking it out takes out the
   screen and the reads behind it:

   .. list-table::
      :header-rows: 1
      :widths: 22 44 34

      * - Id
        - Paths
        - Requires
      * - ``oracle-queues``
        - ``oracle-app/src/plugins/queues/**``, ``src/invariant/oracle/lines.py``
        - (none)
      * - ``oracle-settings``
        - ``oracle-app/src/plugins/settings/**``,
          ``src/invariant/oracle/settings.py``
        - ``oracle-signing``
      * - ``oracle-documents``
        - ``oracle-app/src/plugins/documents/**``,
          ``src/invariant/oracle/documents/**``
        - (none)
      * - ``oracle-signing``
        - ``oracle-app/src/plugins/signing/**``
        - (none)
      * - ``oracle-sessions``
        - ``oracle-app/src/plugins/sessions/**``
        - (none)
      * - ``oracle-reviews``
        - ``oracle-app/src/plugins/reviews/**``
        - (none)

   Each entry has its ``root`` in the app, an ``entry`` file on each side, its
   words and tests with it, no entitlement, the capability ``network`` where
   it calls the API, and ``storage`` for ``oracle-documents``. The host offers
   these slots: a header tab, a screen, a card in what waits, a count under
   the lines, an action on a stop, a block beside a document, a group of API
   routes. "Read its design" is ``oracle-documents``' contribution to a stop,
   so without that plug-in the button is simply not there. ``src/sdk/`` is the
   app's SDK surface, with its version; a plug-in imports the host through it
   alone. ``src/plugins/registry.ts`` joins the map's composition root, as the
   one file of the app that imports a plug-in's entry. The Python modules of ``signing``, ``sessions`` and ``reviews`` stay
   host code, where today's page needs them, and move with the swap.

   **Owed for every plug-in:** its ``absent`` and ``locked`` runs, and
   ``empty``: the app builds and its tests pass with no plug-in at all, and
   ``/api/v1/meta`` says which are there.

   **SOLID.**

   - *Single responsibility:* ``oracle/lines`` says what a stop is,
     ``chainview`` what may be done to it, ``core/settings`` what a setting
     means, ``domains/settings`` how one changes, a plug-in what one feature
     shows.
   - *Open/closed:* a new kind of stop is an entry of the table that
     :need:`DEC_ADR_045_D3` lists, a new setting an entry of the catalogue, a
     new screen a plug-in in the registry, a new view a question for
     ``core/needviews``. No component tests a kind.
   - *Liskov substitution:* each port of the app has the real client and a
     recorded one for tests, held to one shared set of tests.
   - *Interface segregation:* a screen depends on the reads it draws; signing
     is a port of its own, not part of the client.
   - *Dependency inversion:* use cases name ports, ``app/`` injects them; on
     the Python side the CLI does. Nothing below ``adapters/`` calls
     ``fetch`` or ``navigator``.

   **Patterns.** The API client is an Adapter (``patterns.rst#gof.adapter``).
   Polling hands its state to the screens as an Observer
   (``patterns.rst#gof.observer``). An action, planned, confirmed and run, is a
   Command (``patterns.rst#gof.command``). Each order of a setting is a
   Strategy (``patterns.rst#gof.strategy``) and a lock a Specification
   (``patterns.rst#domain.specification``). A page's tree is a Composite
   (``patterns.rst#gof.composite``), and turning HTML into it a Builder
   (``patterns.rst#gof.builder``). The kept builds are a Repository
   (``patterns.rst#enterprise.repository``). Lines, stops, settings and views
   are value objects (``patterns.rst#domain.value-object``). A route group and
   a slot name no pattern: each is a declared list the composition root hands
   over, as the commands' parser is.

.. dec:: Ruling 12: TypeScript is invariant's second ecosystem, with every gate Python has
   :id: DEC_ADR_045_D15
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_013_D6, DEC_ADR_013_D7, DEC_ADR_033_D5
   :affects: COMP_ADAPTERS_NODE, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_SWEEP, COMP_CORE_SWEEP, COMP_CORE_GUIDELINES, COMP_CORE_LINTS, COMP_CORE_BUILDS

   ``project.ecosystems`` becomes ``[python, node]`` and ``commands.node``
   names the app's commands (:need:`DEC_ADR_013_D1`), each run in
   ``oracle-app/``: ``build`` (the export), ``test`` and ``test_one``
   (Vitest), ``lint`` (the type check and ESLint), ``coverage``,
   ``coverage_one`` and ``coverage_report``.

   What is missing today, and is built before any screen:

   - **Coverage can be read** (BUG_018). ``adapters/node`` gains
     ``parse_coverage`` over the JSON summary both Vitest and Jest write, and
     reads Vitest's counts of tests run.
   - **The whole suite of every ecosystem** (IDEA_036). A sweep runs each
     declared ecosystem's suite and keeps a record per ecosystem, and
     ``test.all_pass`` and ``coverage.meets_floor`` read the one that owns the
     file. Without it the daily run would never run the app's tests, and
     nothing would say so.
   - **Build and lint.** ``build.passes`` and ``lint.clean`` hold the app as
     they hold any ecosystem with a command (ADR-041); where the node adapter
     cannot read a tool's findings it gains the reader.
   - **A registry in more than one file.** ``registries.presence`` takes a
     list. Python's commands register in ``cli/main.py``; the app's plug-ins in
     ``oracle-app/src/plugins/registry.ts``. The ids of both together must
     equal the map's. A single mapping loads as a list of one.
   - **The removal proof** keeps its one selector
     (``tests/test_plugin_removal.py``). For a plug-in with a half in the app,
     that test also type-checks and builds the app from a registry without it.
   - **The floor** is the project's (85 per cent) for both. Drawing on a
     canvas is not measured by reading pixels; what is drawn is decided in
     Entities and tested there.
   - **On a phone.** Each increment that draws a screen owes a look on the
     user's phone in both palettes, as today.

   A Mac without Node runs every Python test, the freshness of the built files
   among them. Changing the app without Node is refused by its own gates, which
   find no run.

.. dec:: ADR-044's increments 4 and 5 keep their engine half and are drawn once, in the app
   :id: DEC_ADR_045_D16
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_043_D4, DEC_ADR_044_D8, DEC_ADR_044_D9
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_GATES

   :ref:`Ruling 28 <adr-045-ruling-28>`, the user's.

   - **As first queued** both increments draw on ``oracle/webpage``, which this
     record removes: the same two screens would be built twice.
   - **Increment 4** (queued) builds what is not drawing: the request's
     ``choices``, the decline's ``route``, the waiting command's answer, the
     agents' templates (:need:`DEC_ADR_044_D7` and the first half of
     :need:`DEC_ADR_044_D8`). Its screen is this record's increment 13.
   - **Increment 5** (queued) builds the choices in the gate cache and the
     message the engine words (:need:`DEC_ADR_044_D9`). Its screen is this
     record's increment 14.
   - **Increments 1, 2, 3 and 6** are unchanged and need nothing from here. 6
     waits on 4's engine half as it waited on 4. Its signed ``rules loosen``
     and the check on a configuration's ruling are what
     increment 17 here extends to every setting, so it waits on it.
   - **In the meantime** the page shows a request as it does today, and the
     terminal and the agents' reports show every way past a check from
     increments 1 and 2 on. Only the phone's list of them comes later.
   - **To keep "later" short,** the signature and the stuck session come
     directly after the queue screens, before the settings, which need the
     signature sheet anyway.
   - ADR-044's approved layout and words stand; only the look is the line
     map's, shown in the second round of the mockup
     (:need:`DEC_ADR_045_D17`).

.. dec:: Rulings 13 and 15: both pages run side by side, what the mockup does not draw gets a second round, and the old page goes when a written list is true
   :id: DEC_ADR_045_D17
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_PUSH

   *Amended 2026-12-23 by* :need:`DEC_ADR_046` (IDEA_098, accepted, not built): the second round of
   the mockup also draws the switch to side by side, and why an entry waits; both
   are built with increment 26 (:need:`DEC_ADR_046_D21`).

   - **Side by side.** The app is at ``/app/`` and today's page stays at
     ``/``. A button in the old page's header opens the app, and whatever the
     app cannot do yet opens the old page at the right place. So nothing is
     ever unreachable, and nothing is drawn half.
   - **A second round of the mockup.** The approved boards draw the queues,
     the settings and the documents. They do not draw, in the new look, the
     signature, a session, its conversation, a landing and the reviews, the
     leftovers, a new session or the phone rules. They draw no screen at all for
     adding a task, for the week's allowance, for pairing a phone, and for the
     lists of rules and passkeys. Guideline 7 asks for a mockup of each before it
     is built. Increment 12 makes that round with the user; increments 13 to 15,
     19 and 26 wait for its approval. Until then "Add a task" is not drawn and the
     allowance is a number without a link. The boards of a
     question are approved (:ref:`ruling 24 <adr-045-ruling-24>`) and need no
     second round.
   - **The parity list,** checked item by item, on a phone, before the old
     page goes:

     1. Pairing by link and by code; "not paired"; the plain-HTTP warning; a
        device removed is out at once.
     2. The home-screen app opens the app, full screen, with its icon, without
        pairing again; safe areas; Back.
     3. It refreshes by itself, says how old the data is, turns red when
        stale, recovers after a restart, and says when invariant itself is out
        of date.
     4. Every card under Needs you and Problems, with its action: a
        permission, a question, input, a finished session, a signing request,
        a proposal, a stuck session, free docs, an unknown weekly usage and its
        Go ahead, a failed check, a broken hook, an unreadable project.
     5. A session's detail: its last message, suggested step, more actions,
        recent events, technical details, copying a command, Open in Terminal.
     6. Every step the page confirms and runs, its result sheet with the
        reason of a failure and the full output, and a result found again
        after a reload.
     7. The conversation: reading, sending with Undo, queued sends, Stop, slash
        commands, answering a question, answering a permission and "always
        allow".
     8. The queue: move, take off, start, pause, resume, add a proposal,
        dismiss it, a loop of waits and the wait to drop, the waiting window,
        windows kept open, the day's starts.
     9. New session, with its model and first prompt, and the window appearing.
     10. Signing: sign, decline with a note, the other ways (ADR-044),
         register, approve a further passkey, who the signers are.
     11. Reviews and one landing, with the ruling it landed under, and an
         overturn.
     12. Leftovers, and closing one.
     13. Alerts on and off for this phone, a test alert, and where a tap leads.
     14. The phone rules, and removing one.
     15. Every audit line the old page wrote is still written.

   - **The swap** is the last increment: the app moves to ``/``, the worker
     and the manifest point at it, ``/app/`` leads there, and
     ``oracle/webpage``, its tests, the unversioned routes and the words only
     it used are deleted in the same change. No switch back is kept; the
     commit before it is the way back.
   - **The user's word.** The list is shown to the user with what was checked
     on the phone, and the swap waits for their yes.

.. dec:: Ruling 16: a question is a record the engine keeps, filed with invariant ask; the setting only says where it is shown first
   :id: DEC_ADR_045_D18
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_029_D8
   :affects: COMP_CORE_SIGNINGSTORE, COMP_CORE_HOME, COMP_CORE_RULES, COMP_CORE_MANIFEST, COMP_HOSTS_CLAUDE_CODE, COMP_DATA_AGENTS, COMP_CMD_SESSION

   .. mermaid::

      stateDiagram-v2
          [*] --> Refused: something is missing
          Refused --> [*]: the agent completes it and files again
          [*] --> Open: filed, whole
          Open --> Open: you ask back, the agent replies
          Open --> PutOff: ask me later
          PutOff --> Open: the reminder, or you open it
          Open --> Answered: the first answer, from any place
          Answered --> Answered: you change it, for one minute
          Answered --> Read: the agent has read it
          Open --> TakenBack: the agent no longer needs it, and says why
          Read --> [*]
          TakenBack --> [*]

   - **The record** holds the project and the session, the question's parts
     (:need:`DEC_ADR_045_D19`), what is attached, the talk back and forth, the
     answer with where it came from, and its state. It lives in
     ``<invariant home>/questions/<id>/``, owner-only, beside ``signing/``: a
     question comes from any project's worktree and is answered in one place, as
     a signing request is. Nothing of it is in the host's transcript only, so it
     outlives its window. No project file holds one, and none is committed.
   - **The command,** the same for every host:

     .. list-table::
        :header-rows: 1
        :widths: 42 58

        * - ``invariant ask``
          - Does
        * - ``file <questions.yaml>``
          - checks and files one question or several; prints each id and the
            short form to show in the window. Several are shown one after the
            other ("1 of 3") and answered one by one
        * - ``wait <id>…``
          - returns when there is an answer, or when the user asked back; when
            its time is over, exit 1 "not answered yet", and the same line is
            run again, as for a signature
        * - ``reply <id> --file``
          - the agent's answer to what the user asked back; it may add a choice
            or an attachment, never take one away
        * - ``answered <id>``
          - what the person typed in the window, checked
            (:need:`DEC_ADR_045_D20`)
        * - ``withdraw <id> --reason``
          - the question is no longer needed; the user is shown why
        * - ``list``, ``show``
          - what is open, and one whole

   - **The setting,** ``oracle.questions.where``: ``both`` (the default),
     ``oracle``, or ``window_first`` with ``oracle.questions.window_minutes``
     (10 by default). It moves only the showing: the agent always files the same way and
     the record is there from the first moment. Under ``window_first`` the card
     and the notice come once the minutes are over. Under ``oracle`` the window
     says only that a question waits there.
   - **In the window** the short form is text, not the host's dialog: the
     question, its choices numbered, the one recommended, and "whole in Oracle".
     A dialog would stop the agent from going on with the rest (ruling 18), and
     closing one from outside means typing into it.
   - **The host's own question tool.** A host adapter names it
     (``AskUserQuestion`` for Claude Code). A new check, ``questions.filed``,
     refuses a bare call before the tool runs and names ``invariant ask file``.
     It holds only where the page is set up with a paired device; elsewhere the
     host's tool works as today, answering by keys included, and ``ask`` prints
     the question whole. A host with no such tool has nothing to refuse.
   - **The agents** are told once, in the templates and the rule on interviewing
     the user (``conduct.interview-when-input-is-needed``): ask with ``invariant
     ask``. Any agent may file, a subagent too; the answer goes to whoever waits
     on its id.
   - **Limit.** A question an agent writes as plain prose at the end of a turn is
     no tool call, and nothing can refuse it. Its session then shows as waiting
     for input, with Reply, as today.

   **Not chosen.** *Reading the host's dialog and sending it on*: it holds a line
   per choice and no picture, and it lives in the transcript. *The project's
   state root*: two places to look, and a torn-down session would take its
   question along. *One signing request kind more*: a signature covers a plan
   that will be written; an answer covers nothing.

.. dec:: Ruling 17: what a complete question holds, and what the engine refuses
   :id: DEC_ADR_045_D19
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_CORE_PRIVACY, COMP_CORE_RULES, COMP_DATA_AGENTS

   .. list-table::
      :header-rows: 1
      :widths: 20 40 40

      * - Part
        - Holds
        - Refused when
      * - ``question``
        - the question, one sentence
        - empty, or more than one line
      * - ``about``
        - what this is about, for somebody who has not followed the work
        - empty
      * - ``why_now``
        - why it is asked now and what stands still without it
        - empty
      * - ``choices``
        - two or more, each with a title and ``leads_to``
        - fewer than two, one without ``leads_to``, or two that say the same
      * - ``open``
        - in place of choices, for an answer only the user can word: what kind of
          answer helps, and an example
        - neither this nor choices
      * - ``recommends``
        - the choice, or for an open question the proposed answer, and why
        - missing, naming no choice, or without a reason
      * - ``attached``
        - each picture, text or page it talks about, with a caption
        - a file that cannot be read, no caption, or a reference in the text that
          is not attached
      * - ``many``
        - whether several choices may be taken
        - (no by default)

   - **References.** The engine looks for paths, links, ids of needs and file
     names in every part. Each must be attached, and then the text says it by its
     caption. **A link is no attachment**: the page behind it may ask for a login
     the phone does not have, so a design canvas is attached as pictures. A page
     of the project's documents is attached by name and read in the app.
   - **Plain words.** The parts are held to :need:`DEC_ADR_044_D1`'s test: no
     command, option, id, path or commit outside an attachment
     (``oracle.plain-words``). Technical ids stay in the record and show under
     Technical details.
   - **The answer to a refusal** names every part that is missing or wrong at
     once, with what would do. Nothing is filed and the user sees nothing.
   - **A setting,** ``oracle.questions.incomplete``: ``refuse`` (the default) or
     ``mark``, which shows the question with "Not complete" and what is missing.
     ``mark`` is looser and asks for the passkey (the board draws it so).
   - **What the engine cannot judge** is whether the words are clear. The user's
     way out is asking back, and "I cannot decide from this" is offered as the
     first words of it.

.. dec:: Rulings 16, 19 and 20: one use case takes every answer, the first one counts, and only a person can give one
   :id: DEC_ADR_045_D20
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_ATTENTION, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_NOTIFY, COMP_ORACLE_PUSH

   - **One port for every place.** ``domains/questions`` owns
     ``AnswerChannel``: ``offer`` a question, and ``close`` it because it was
     answered elsewhere, taken back or put off. A channel hands an answer in
     through one call, ``answer(question, answer, channel, evidence)``. There are
     three: the oracle, the window, and speaking (:need:`DEC_ADR_045_D23`).
   - **The first answer counts.** The call holds the question's lock. A second
     one changes nothing and is told what was answered and where; the other place
     then says "Answered at the Mac" or "Answered in Oracle", with the answer.
   - **An answer** is any of: one or more choices, the user's own words, both, and
     attachments. Their own words alone are a full answer. For one minute the
     user may change it. The later one stands: an agent that has read the first is
     told, and cannot land before it has read the second. After that they write
     to the session.
   - **Asking back** keeps the question open. The waiting command returns with
     what was asked, the agent replies, and both stand under the question. Asking
     for the agent's opinion is this and nothing more: a reply is never an answer.
   - **Later.** The user picks when to be reminded: in an hour, this evening or
     tomorrow morning. The card stays among what waits, with its button, below
     those not put off, and moves up again with a notice at that hour. The question stays open and the agent keeps
     waiting.
   - **Only a person answers.** An answer from the page needs the device token,
     the page's own origin and a nonce, as every action does. An answer from the
     window is what the person typed: the agent hands in their words and the
     choice it reads in them, and the engine accepts it only if the prompt hook
     recorded those words from this window after the question was filed. A line
     the oracle typed itself never counts. The page shows the words beside the
     choice, so a wrong reading is seen.
   - **Nothing decides by itself.** There is no expiry, no default and no button
     that hands the decision over. The agent may take a question back only with a
     reason, which the user is shown.
   - **A ruling is not an answer.** Where the outcome needs the user's signature
     (an exception, a loosened setting, a rule), the answer tells the agent which
     way to go, and the agent then files the signing request
     (:need:`DEC_ADR_037_D1`). No gate takes a question's id as proof of a
     ruling, and the question says so under a choice that will ask for one.
   - **Its boards.** The card and the screens are new kinds of row, so the user
     approves a mockup first (``oracle.new-surface-gets-a-mockup``). Boards 14 to
     18 draw them (:doc:`oracle-panel.rst </architecture/oracle-panel>`,
     "Questions from agents"), and the user approved them
     (:ref:`ruling 24 <adr-045-ruling-24>`).

.. dec:: Rulings 21 to 23: speaking is one more channel, heard on the user's own machines, offered only at a standstill, and counted only after a yes
   :id: DEC_ADR_045_D23
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_WATCHER, COMP_ORACLE_NOTIFY, COMP_ORACLE_PUSH

   .. mermaid::

      stateDiagram-v2
          [*] --> Alert: a question is filed, a normal alert
          Alert --> Answered: answered anywhere
          Alert --> Offer: standstill, 15 minutes, inside the hours
          Offer --> Listening: you open it and tap Listen
          Listening --> Heard: you speak
          Heard --> ReadBack: written down and read aloud
          ReadBack --> Answered: yes, spoken or tapped
          ReadBack --> Listening: say it again
          ReadBack --> Typed: correct it by typing
          Typed --> Answered: Send

   - **When.** The engine knows a standstill: the session is in ``invariant ask
     wait``, or its turn has ended with the question open. From then the minutes
     run. A question put off, or one the user is answering, offers nothing. The
     offer is one alert more, once per question, that opens the spoken screen.
     Outside the hours only the silent alert comes.
   - **Settings:** ``oracle.questions.voice_when`` (``standstill``, the default, or
     ``waiting``: as soon as it is filed), ``.voice_after`` (15 minutes; null is
     never) and ``.voice_hours`` (whole hours, 8 to 21; null is any time). All are
     free: they let nothing run and loosen nothing.
   - **One tap before any sound.** A phone's browser plays no sound and opens no
     microphone without a tap, so an alert cannot start talking by itself. The
     screen has "Listen" ready. It also keeps a question from being read aloud in a
     room the user did not choose.
   - **Where it is heard.** The question is read by the phone's own voice. The
     answer is recorded in the page, sent to the Mac over the same connection, and
     turned into text there by a speech model that runs on the Mac, behind a port
     (``Transcriber``) the CLI fills. Browsers offer recognition of their own, but
     may send the sound to their maker, against the reason the user gave for
     putting the phone company off. The model is an optional install; without it
     "Speak" says so, and the keyboard's own dictation still works in the field.
     Whether an iPhone's home-screen app records reliably, and how well the model
     hears the user's languages, is tried first in increment 11.
   - **What is read aloud** is the question, the choices by title and the
     recommendation. Pictures and texts are not; the screen shows them.
   - **What was understood** is matched to a choice where it names one, with the
     user's additions as their own words, and is written out in full: "A line with
     every task. Finished tasks are drawn smaller." No agent takes part in this
     step, so nothing is added that was not said.
   - **The yes.** It is read back, and only a tap or a short clear yes counts.
     Anything else, silence included, leaves the question open. The text can be
     corrected by typing before the yes, and changed for a minute after it as any
     answer can.
   - **No signature by voice.** An answer that leads to one still ends in a
     signing request, which the passkey alone settles
     (:need:`DEC_ADR_045_D20`).
   - **The recording** is deleted once it is text. The audit says ``voice`` as the
     channel and holds no word.
   - **A call that rings is not part of this record**
     (:ref:`ruling 25 <adr-045-ruling-25>`, :need:`IDEA_099`). It comes after the
     question and speaking screens work, and the user chooses the provider after
     comparing them and their prices. What it finds here is the port: a call
     to the user would be one more adapter behind ``AnswerChannel``, with the same
     read-back, the same three conditions and no signature. A provider would then
     carry the question and the answer outside the user's own network, so it would
     be off until the user turns it on. No increment builds it and no setting for it
     exists. Calling anybody else is no answer channel
     (:need:`DEC_ADR_045_D25`).

   **Not chosen.** *The browser's recognition* (above). *A cloud speech service*:
   the same, with an account. *Treating what was heard as the answer*: ruling 23.

.. dec:: Ruling 25: an agent calls another person only after the user approved that call, and what is said on it decides nothing
   :id: DEC_ADR_045_D25
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_NOTIFY

   The user's, of 2026-12-23, for :need:`IDEA_100`. Recorded here because it was
   ruled with the ringing call; it is an idea of its own and nothing in this record
   builds it.

   - Every call to another person is approved by the user before it is made, each
     one by itself.
   - Only the user decides what an agent does. What the called person says is
     brought to the user and is never an instruction or an answer.
   - A record of its own designs it when it is taken up, within the legal limits
     its item names.

.. dec:: Ruling 18: the agent works on what does not depend on the answer, the queue holds, and the answer finds the session wherever it is
   :id: DEC_ADR_045_D21
   :status: accepted
   :part_of: DEC_ADR_045
   :amends: DEC_ADR_038_D9
   :affects: COMP_ORACLE_CHAINSTEP, COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_TALK, COMP_CMD_SESSION, COMP_CORE_RULES, COMP_DATA_AGENTS

   .. mermaid::

      flowchart TD
          A[An answer is kept] --> Q{Where is the session?}
          Q -- "it runs ask wait" --> W[The command returns the answer]
          Q -- "it works on the rest" --> R[Its next ask wait returns at once]
          Q -- "its turn has ended" --> T[One line is typed: your question is answered, read it]
          Q -- "its window is gone" --> G[It stays kept; the reopened session is told first thing]
          W --> S[Read by the agent, and the page says so]
          R --> S
          T --> S
          G --> S

   - **Going on.** The template's order is: file, do everything the answer cannot
     change, then wait. What was left standing is said in ``why_now``.
   - **The queue holds** (ruling 18): the session is alive, so nothing else
     starts. That is for one task at a time; what goes on beside an open question
     when several run is ruled in :need:`DEC_ADR_046`. The stop on the line is "Asks you" (:need:`DEC_ADR_045_D3`), and
     the card says that the project stands still until the answer.
   - **The typed line carries no answer.** It is a pointer, sent by ADR-029's
     ordinary send to a window whose turn has ended. The answer itself always
     comes from the record, so no typed text can pass for the user's word.
   - **A window that is gone.** The question stays open and can be answered.
     ``session resume`` and the first line of a reopened session
     (:need:`DEC_ADR_038_D10`, :need:`DEC_ADR_038_D19`) name what is open and what is
     answered and unread. Once it is stuck (:need:`DEC_ADR_038_D22`), the card says that the
     answer is kept and the window is gone.
   - **The health check** leaves a session alone while a question of its own is
     open. BUG_198's fix, that nothing types into an open dialog, is its own and
     is still needed for a host's bare question.
   - **At the landing.** ``questions.settled`` (new, ``block``) refuses the
     landing of a session with an open question or an answer it never read, so
     an agent cannot pass one by. A question taken back is named among the
     landing's facts. Abandoning a session closes its questions.

.. dec:: Rulings 17 and 19: attachments are checked by content, kept on the Mac and deleted; the audit holds no words
   :id: DEC_ADR_045_D22
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_WEB, COMP_CORE_PRIVACY, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_HOME

   .. list-table::
      :header-rows: 1
      :widths: 24 38 38

      * - Attached
        - What is taken
        - How it is shown
      * - a picture, from the agent
        - PNG, JPEG, WebP; up to 10 MB
        - as an image, full screen on a tap, two beside each other to compare
      * - a text
        - plain text, Markdown or a change, up to 200 kB
        - as the documents' tree (:need:`DEC_ADR_045_D10`), never as markup
      * - a page of the documents
        - a page and its section
        - in the reader, landed or draft
      * - a photo or a drawing, from the user
        - PNG or JPEG, up to 10 MB
        - beside the answer; a drawing also keeps the picture it is on

   - **At most** ten attachments and 40 MB for a question and as much again for
     its answers. An upload has a route and a cap of its own; every other body
     keeps today's 4096 bytes.
   - **By content.** The type is read from the file's first bytes, never its
     name. Files are named by their fingerprint and served only past the token.
     No SVG, no HTML and no PDF: a mockup or a drawing is attached as a picture.
   - **The user's photo** is drawn anew in the browser before it leaves the
     phone: made smaller, turned upright, and without the place and camera data a
     photo carries. The engine drops any such block that is still there. The
     agent gets a file path in the answer.
   - **Privacy.** A question stays on the Mac and the paired devices, and is never
     committed. Its text still goes through the scan: a key or a token in it is
     refused, as on every surface that keeps text. A picture cannot be read by the
     scan, and the template tells the agent to look at what it attaches. When an
     agent writes the outcome into a project, that project's own scan applies.
   - **A notice** says the project and that it asks a question, never the question.
   - **Deleted** with everything attached ``oracle.questions.keep_days`` (30)
     after the question closed. What was decided is in the project by then, where
     the agent wrote it.
   - **Receipts.** The page shows each step: kept, read by the agent. "Kept" is
     said only once it is on disk.
   - **The audit** gains ``question-filed``, ``-refused``, ``-answered``,
     ``-asked-back``, ``-replied``, ``-put-off``, ``-taken-back`` and ``-read``:
     the id, the project, the channel and the device, which choice by number, the
     length and fingerprint of words. Never the words, a caption or a picture. An
     answer whose line cannot be written is not taken
     (:need:`DEC_ADR_008_D13`).
   - **By name:** ``core/questions`` (Entities) says what a question is and what is
     missing; ``core/questionstore`` keeps it; ``domains/questions`` (Use Cases)
     owns the steps and the channel port; ``oracle/questions`` is the page's half,
     and ``cli/commands/ask`` the command. ``core/questions`` imports only
     ``core/privacy``; every other arrow points inward to these; the window's
     channel is a host's and injected by the CLI. Two plug-ins join the map:
     ``ask`` (the command group) and ``oracle-questions``
     (``oracle-app/src/plugins/questions/**``, ``src/invariant/oracle/questions.py``),
     which contributes a card to what waits and an action to a stop.
   - **Patterns.** The channel is a Strategy (``patterns.rst#gof.strategy``), one
     interface held by every place an answer can come from. What makes a question
     complete is a Specification (``patterns.rst#domain.specification``), a list
     of named parts, so a new part is an entry. The store is a Repository
     (``patterns.rst#enterprise.repository``); a question and an answer are value
     objects.

.. dec:: Rulings 1, 2, 14 and 15: how a project's line draws its tasks, held here until the user has signed the guidelines' new words
   :id: DEC_ADR_045_D24
   :status: accepted
   :part_of: DEC_ADR_045
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_CHAINVIEW

   The approved boards 1, 2 and 4 show a project's tasks one by one. The two
   guidelines in force forbid that on the page, and the exception the user ruled
   (:ref:`ruling 14 <adr-045-ruling-14>`) is not signed yet. So the drawing is
   described here and not in :doc:`oracle-panel.rst </architecture/oracle-panel>`,
   and nothing is built from it before the signature:

   - increment 1 puts the words of :need:`DEC_ADR_045_D4` to the user's signature;
   - increment 6 moves this description into oracle-panel.rst, in its own pipeline
     and so under the signed words, before it writes code. From then on that page
     is the design of record, and this decision says so;
   - if the user does not sign, increment 6 does not start, and the line is asked
     about again.

   The colours, sizes and type named here are that page's "Tokens of the line map".

   **The line.** Stops stand 124 px apart on a phone and 148 on a Mac. The rail
   is 8 px thick through what is finished and 4 px through what is to come, in the
   project's colour, and changes at now. It opens with now near the left edge, so
   that one finished stop is still in view on a phone and more on a Mac. Board 2
   is the same screen scrolled back some six stops.
   The line scrolls sideways by itself, without the page, and "Now" in its head
   brings it back to now.

   **A stop** is a mark over its title (15 px; bold for running, asking and cannot
   start) over one line saying how it stands (13 px).

   .. list-table::
      :header-rows: 1
      :widths: 18 46 36

      * - Stop
        - Mark
        - Its line, for example
      * - Finished
        - a filled disc, 22 px
        - "12 Dec, 21 h"
      * - Failed
        - a hollow diamond in ``stop``
        - "10 Dec, failed"
      * - Running
        - a disc of 36 px with a white centre
        - "running for 8 days"
      * - Asks you
        - a yellow disc of 38 px with "?"
        - "asks you since this morning", in ``warn``
      * - Ready
        - a ring
        - "ready, next"
      * - Waits
        - a dashed ring
        - "after the import"
      * - Cannot start
        - a square in ``stop``
        - "can never start", or "held by 2 open windows", in ``bad``
      * - Quiet
        - a ring in ``dim``
        - "idle for 10 days"
      * - Offer
        - a dotted ring in ``dim``
        - "an offer: your yes starts it"
      * - A count
        - a dot of 12 px in ``dim``
        - "82 earlier", "120 more", "open the full list"

   The two states of a gone window (:need:`DEC_ADR_045_D3`) have no mark on the
   boards (*design readings*). "Reopening by itself" keeps the running disc, its
   centre dimmed, with "its window closed, reopening by itself" in ``dim``. "Stuck, it waits
   for you" takes the square of "Cannot start", with "its window is gone, it waits
   for you" in ``bad``. The
   marks differ in shape as well as colour, so nothing is said by colour alone.

   **One project, top to bottom (board 4).** The name, the line's sentence and
   its counts; one line saying whether anything is asked (oracle-panel.rst,
   "Corrected on purpose"); the buttons "Add a task" (main), "Pause" and
   "Settings"; then the same stops down the page, the rail at the left of 38
   px, each stop's title beside its mark at 17 px. At most 760 px wide. What
   "Add a task" opens is on no board, so the button is not drawn until the
   second round of the mockup has shown it.

   **More than one running task.** With the parallel mode a project may run several
   (:need:`DEC_ADR_045_D3`, :ref:`ruling 30 <adr-045-ruling-30>`). Their running
   stops stand next to each other, the line opens at the first, and its sentence
   counts them ("Working on 3 tasks"); "Held up" does not speak of one at a time
   there. No board draws it, and the user looks at it on their phone when it is
   built.

.. _adr-045-increments:

Increments
----------

Each is a session of its own, documents first, scoped tests, landing on its
own. "Phone" means it owes a look on the user's phone, light and dark. All are
queued by :ref:`ruling 29 <adr-045-ruling-29>`; none is built.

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
     - The Sphinx theme (D13)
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

Order: the table's, one at a time. 4 to 11 are "queues", 12 to 15 finish what the
queue screens open, 16 to 19 are "settings", 20 to 24 "documents", 25 to 27
close. 3 may come at any time after 2 and before 27. IDEA_097's acceptance is
met by 27.

**Why the questions stand with the queues.** A waiting question is the first
thing the first screen shows, and it holds its project's queue until it is
answered, so every day without it costs work. It needs the shell (4) and the
place where cards stand (6), and nothing of the settings or the documents. The
engine half (8) comes before the screen because agents can use it at once: until
9 lands the window prints the question whole. The user approved the boards of 9 to
11 and ruled that they are built with the queues
(:ref:`ruling 24 <adr-045-ruling-24>`).

.. _adr-045-parallel:

Which increments could run side by side
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

For the parallel mode (:ref:`ruling 30 <adr-045-ruling-30>`). Two increments are
listed together when neither needs the other, directly or through a third, and they
work on different parts. "Beside" is judged by pair: three that go in pairs go
together. Whether they do is that mode's decision, not this record's. "app: x" is
the plug-in's folder under ``oracle-app/src/plugins/``. The needs are those above.

.. list-table::
   :header-rows: 1
   :widths: 5 24 47 24

   * - Inc
     - Title
     - Parts it works on
     - Could run beside
   * - 1
     - Rule wording, plug-in registry list
     - ``core/guidelines``, the ``guidelines`` commands, the ruleset
     - 2, 3
   * - 2
     - TypeScript measured
     - ``adapters/node``
     - 1
   * - 3
     - Every ecosystem's whole suite
     - ``domains/pipeline``, ``domains/sweep``, ``core/rules``
     - 1, 4 to 7, 9 to 16, 18 to 26
   * - 4
     - The shell
     - ``oracle-app/`` host and SDK, ``oracle/web``, ``oracle/appfiles``,
       the ruleset's maps, the manifest
     - 3
   * - 5
     - What is true
     - ``oracle/lines``, ``oracle/chainstep`` (history)
     - 3, 16, 17, 20 to 23, 25
   * - 6
     - The lines drawn
     - app: queues
     - 3, 8, 16, 17, 20 to 23, 25
   * - 7
     - A stop's actions
     - app: queues; ``oracle/chainview``, the ``queue`` commands
     - 3, 8 to 23, 25
   * - 8
     - The question record
     - ``core/questions``, ``domains/questions``, ``invariant ask``,
       ``core/rules``, ``oracle/chainstep``, hosts, session commands, agent
       templates
     - 6, 7, 12 to 16, 18 to 26
   * - 9
     - Questions in the oracle
     - app: questions; ``oracle/questions``, the host's hook
     - 3, 7, 12 to 26
   * - 10
     - Photo and drawing
     - app: questions; ``oracle/questions``
     - 3, 7, 12 to 26
   * - 11
     - Speaking
     - app: questions; ``oracle/speech``, ``oracle/notify``
     - 3, 7, 12 to 26
   * - 12
     - Second mockup round
     - oracle-panel.rst
     - 3, 7 to 11, 16, 17, 20 to 23, 25
   * - 13
     - Signatures
     - app: signing; ``oracle/signing``
     - 3, 7 to 11, 16, 17, 20 to 23, 25
   * - 14
     - A session, a stuck session
     - app: sessions; ``oracle/webactions``
     - 3, 7 to 11, 16 to 23, 25
   * - 15
     - The conversation
     - app: sessions; ``oracle/talk``
     - 3, 7 to 11, 16 to 23, 25
   * - 16
     - The settings catalogue
     - ``core/settings``, ``core/manifest``
     - 3, 5 to 15, 20 to 26
   * - 17
     - Changing a setting
     - ``domains/settings``, ``core/rules``, ``core/rulings``,
       ``core/manifest``, ``domains/signing``
     - 5 to 7, 9 to 15, 20 to 26
   * - 18
     - Settings screens
     - app: settings; ``oracle/settings``, ``oracle/push``
     - 3, 7 to 11, 14, 15, 20 to 26
   * - 19
     - Rules, phones, passkeys
     - app: settings; the ``guidelines`` commands, ``oracle/devices``,
       ``oracle/signing``
     - 3, 7 to 11, 14, 15, 20 to 26
   * - 20
     - The reader
     - ``oracle/documents``, ``domains/docs``
     - 3, 5 to 19, 26
   * - 21
     - Reading
     - app: documents
     - 3, 5 to 19, 25, 26
   * - 22
     - Search, news, drafts
     - app: documents; ``oracle/documents``
     - 3, 5 to 19, 25, 26
   * - 23
     - Structure diagrams
     - app: documents; ``core/needviews``
     - 3, 5 to 19, 25, 26
   * - 24
     - Notes, task and design
     - app: documents, queues; ``oracle/documents``, ``domains/workitem``
     - 3, 8 to 11, 16 to 19, 25
   * - 25
     - The Sphinx theme
     - ``domains/docs``, the ``docs`` commands, the starter
     - 3, 5 to 19, 21 to 24, 26
   * - 26
     - The remaining screens
     - app: reviews, sessions, queues
     - 3, 8 to 11, 16 to 23, 25
   * - 27
     - The swap
     - everything
     - none

**What all of them share,** so no pair is free of it:

- *The built files* (``src/invariant/data/oracle_app/``). Two increments that change
  the app always conflict there. The second to land takes the main branch and
  builds again; nobody merges these files by hand (:need:`DEC_ADR_045_D1`).
- *The registries*: ``cli/main.py``, ``src/plugins/registry.ts`` and the ruleset's
  map gain a line per plug-in. *The app's own parts* (``ui/``, the tokens, the SDK)
  gain an entry now and then.
- *The documents*: overview.rst and oracle-panel.rst are edited by most of them, in
  different sections.
- *The user*: each "Phone" waits for the same person to look.

**Beside ADR-044's own increments.** They work on ``core/guidelines``,
``core/rules``, the signing store, the gate cache and the agents' templates, so none
of them goes beside 1, 3, 8 or 17 here.

After 4 there are three lanes that hardly meet: the queues (5 to 11, then 12 to 15),
the settings (16, 17) and the documents (20 to 23). 3 fits beside almost anything.
5 and 8 are the exception inside the first lane: both change the chain step.

Consequences
------------

- The page shows five things it knew and never said: a chain with no window, a
  task that can never start, a project held up, how far a task is, and what it
  runs on.
- A person who only uses invariant needs nothing new. A person who changes the
  app needs Node, and the repository gains built files that change with it.
- Two languages must meet the same rules. That is paid for once, in increments
  2 and 3, and every Python-and-web project invariant manages gains it.
- From the oracle, loosening anything asks for the passkey. At the Mac nothing
  changes: a typed confirmation is enough and is kept.
- **Limit, chosen by the user** (:ref:`ruling 27 <adr-045-ruling-27>`). Whoever types
  at the Mac can confirm, and agents type there. What is confirmed at the Mac is
  recorded and shown, not proven to be the user's.
- Tightening a check from a phone is one tap. A stolen, still paired phone can
  therefore make a project stricter or pause it, read its documents and talk to
  its sessions as before, and loosen nothing.
- Building the documents costs the Mac about a minute per landing and project,
  at low priority; more where PlantUML draws.
- A question can be decided anywhere, with everything it takes in front of the
  user, and it outlives the window that asked it. Agents spend more on asking:
  a question that is not worth writing down whole is not asked.
- A project stands still while its question is open, however long that is. That is
  the price of rulings 18 and 20, and the page says it.
- **Limit.** Whether a question is clear, and whether an attached picture shows
  something private, only its reader can tell.
- **Limit.** The Mac's own settings file is watched, not guarded.
- **Limit.** Old finished tasks have no times, and many tasks have no link to a
  design.
- **Limit.** The map of parts is as good as the links in the documents.

Questions
---------

All answered on 2026-12-23.

.. _adr-045-question-1:

**Question 1 — the two settings the board left open:** locked when they get looser
(:ref:`ruling 26 <adr-045-ruling-26>`, whose note corrects the second one's name). Not chosen: the hours only; both free, as
drawn.

.. _adr-045-question-2:

**Question 2 — the other ways to settle a request, on the phone:** once, in the new
app (:ref:`ruling 28 <adr-045-ruling-28>`). Not chosen: on today's page now and
again in the app; holding all of ADR-044.

.. _adr-045-question-3:

**Question 3 — acceptance:** accepted, with all 27 increments queued
(:ref:`ruling 29 <adr-045-ruling-29>`), after the parallel mode
(:ref:`ruling 30 <adr-045-ruling-30>`). Not chosen: queueing 1 to 11 only; queueing
nothing yet; changing something first.

Alternatives rejected
---------------------

- **Keep the page and restyle it.** One inline script of some 3400 lines
  holds every screen. Settings and documents would double it, and the user
  asked for Next.js.
- **A native app, or a hosted site.** Session data would leave the Mac, or a
  second product would need shipping; the user settled the hosting in ADR-008.
- **One lock for everything, or a passkey on every change.** The user ruled
  that only the loose direction asks (ruling 5). A sheet that always comes up
  is soon approved without reading.
- **Settings as a form over the YAML file.** It would show keys and not say
  what they do, and could not tell looser from tighter.
- **The passkey at the Mac's terminal as well.** The record proposed it, because a
  typed yes cannot show who typed it. The user ruled against it (ruling 27).
- **A lock's order kept in the app.** The hook and the landing need it too, and
  the rules exist once (ruling 6).
- **An answer typed into the agent's window by the oracle.** It is how it works
  today: it needs the window, one version of the host's dialog and nobody at the
  keyboard, and it cannot carry a picture.
- **A default when nobody answers.** The user ruled it out (ruling 20).
- **Reuse Sphinx's own search and theme pages inside the app.** Per project, in
  another look, with scripts of their own.

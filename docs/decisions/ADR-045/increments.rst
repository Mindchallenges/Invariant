ADR-045: Increments (continued) to Alternatives rejected
========================================================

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
---------------------------------------

For the parallel mode (:ref:`ruling 30 <adr-045-ruling-30>`). Two increments are
listed together when neither needs the other, directly or through a third, and they
work on different parts. "Beside" is judged by pair: three that go in pairs go
together. Whether they do is that mode's decision, not this record's. "app: x" is
the plug-in's folder under ``oracle-app/src/plugins/``. The needs are those above. What each
of the 13 sessions has on the queue is in :ref:`ADR-046 <adr-046-app-sessions>`.

.. list-table::
   :header-rows: 1
   :widths: 5 24 47 24

   * - Inc
     - Title
     - Parts it works on
     - Could run beside
   * - 1
     - Rule wording, plug-in registry list
     - ``core/guidelines``, ``core/findings``, ``domains/guidelines``, the ``guidelines``
       commands, the ruleset
     - 2, 3
   * - 2
     - TypeScript measured
     - ``adapters/node``
     - 1
   * - 3
     - Every ecosystem's whole suite
     - ``domains/pipeline``, ``domains/sweep``, ``core/sweep``, ``core/rules``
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
     - app: queues; ``oracle/chainview``, ``core/queue``, ``domains/queue``, the ``queue``
       commands
     - 3, 8 to 23, 25
   * - 8
     - The question record
     - ``core/questions``, ``domains/questions``, ``invariant ask``,
       ``core/rules``, ``oracle/chainstep``, ``hosts/claude_code``, the session's
       machine, agent templates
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
     - the pages of ``interfaces/oracle-app/``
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
- *The documents*: the architecture pages are edited by most of them, in different
  sections.
- *The user*: each "Phone" waits for the same person to look.

**Beside ADR-044's own increments.** They work on ``core/guidelines``,
``core/rules``, the signing store, the gate cache and the agents' templates, so none
of them goes beside 1, 3, 8 or 17 here.

After 4 there are three lanes that hardly meet: the queues (5 to 11, then 12 to 15),
the settings (16, 17) and the documents (20 to 23). 3 fits beside almost anything.
5 and 8 are the exception inside the first lane: both change the chain step.

Who builds what, stage by stage, is on :doc:`a page of its own <plans>`.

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

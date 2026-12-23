The oracle's app (accepted, not built)
======================================

:need:`DEC_ADR_045` brings a second language in this repository: a Next.js
app, ``oracle-app/``, whose static export is kept in
``src/invariant/data/oracle_app/`` and served by ``oracle/web``. The Python
engine stays the only part that reads and changes projects
(:need:`DEC_ADR_045_D1`). The app has the same four layers and is held to the
same map (:need:`DEC_ADR_045_D14`). What would be added, by layer; every arrow
points inward or stays in its layer:

.. mermaid::

   graph TD
       subgraph ent["Entities"]
           CSET["core/settings: each setting's name, order and lock"]
           CVIEW["core/needviews: a diagram's elements and links, from the needs"]
           CRULINGS["core/rulings"]
           CNEEDS["core/needs"]
           CQUEUE["core/queue"]
           CRULES["core/rules: config.changes_signed"]
       end
       subgraph use["Use Cases"]
           DSET["domains/settings: plans, signs, writes, commits a change"]
           DDOCS["domains/docs: builds a project's pages for reading"]
           DSIGN["domains/signing"]
           DREC["domains/recordcommit"]
       end
       subgraph drv["Frameworks and Drivers"]
           CLI["cli: composes all of it"]
           WEB["oracle/web"]
           CONTRACT["oracle/contract: /api/v1, declared once"]
           FILES["oracle/appfiles: the export and its policy"]
           LINES["oracle/lines: what each stop is"]
           ODOCS["oracle/documents: kept builds, search, changes, notes"]
           CHAIN["oracle/chain"]
           SCAN["oracle/scan"]
           APP["oracle-app: the Next.js app"]
       end
       CSET --> CRULINGS
       CRULES --> CSET
       CVIEW --> CNEEDS
       DSET --> CSET
       DSET --> DSIGN
       DSET --> DREC
       ODOCS --> CVIEW
       ODOCS --> DDOCS
       LINES --> CHAIN
       LINES --> SCAN
       LINES --> CQUEUE
       WEB --> CONTRACT
       WEB --> FILES
       CLI -. injects the route groups into .-> WEB
       CLI --> LINES
       CLI --> ODOCS
       CLI --> DSET
       APP -- "HTTP only, typed from the contract's schema" --> WEB
       CQUEST["core/questions, core/questionstore: an agent's question, whole or refused"] --> CPRIV["core/privacy"]
       DQUEST["domains/questions: file, ask back, answer once; the AnswerChannel port"] --> CQUEST
       OQUEST["oracle/questions: the page's half"] --> DQUEST
       CASK["cli/commands/ask: invariant ask"] --> DQUEST
       HWIN["hosts: the window as a channel"] -. "implements AnswerChannel" .-> DQUEST
       OSPEECH["oracle/speech: a spoken answer, written down and read back (ADR-045 D23)"] -. "implements AnswerChannel" .-> DQUEST
       CLI -. injects the channels into .-> DQUEST

The queues, the questions, the settings, the documents, the signature, the
sessions and the reviews would each be a plug-in that owns its screen and the read behind it.
``oracle/webpage`` would go once the app can do everything today's page does
(:need:`DEC_ADR_045_D17`). The increment that builds a module adds its
component here.

The page as a Next.js app (ADR-045, accepted, not built)
--------------------------------------------------------

The web page above is to be replaced by a Next.js app that shows every project
as a line of tasks, changes every setting and reads every project's documents
(:need:`DEC_ADR_045`, IDEA_097). Its boards are in :doc:`oracle-panel.rst
</architecture/oracle-panel>`, "The line map: the design of record (ADR-045)".
What it would change on this page's ground:

- **The server stays this one.** The app is built ahead of time into plain
  files that ``oracle/web`` serves past the token, with its data under
  ``/api/v1``. Pairing, the certificate, ``Host`` and ``Origin``, the passkeys'
  name, web push and the one LaunchAgent do not change, and no Node runs on
  the Mac (:need:`DEC_ADR_045_D1`, :need:`DEC_ADR_045_D2`).
- **"Running" means a window is there.** A line is made from the queue, the
  ledger, the scan's rows and the chain's own walk, so it says when a start's
  window is gone, when a task can never start and when open windows hold a
  project up (:need:`DEC_ADR_045_D3`). A lost window is brought back by
  the chain step ("The oracle only keeps the queue" above,
  :need:`DEC_ADR_038_D19`).
- **Documents.** The web agent builds each registered project's documents from
  its main branch, and a running session's draft when somebody opens it, in the
  project's own environment; it keeps them under the oracle home as a tree of
  allowed elements, with one search index over all projects
  (:need:`DEC_ADR_045_D9`, :need:`DEC_ADR_045_D10`).

.. mermaid::

   sequenceDiagram
       participant R as Reader
       participant W as Web agent
       participant B as Documents builder
       participant P as The project
       W->>P: has the main branch moved?
       P-->>W: yes
       W->>B: build, one at a time
       B->>P: copy that commit's files, run Sphinx in its own environment
       B-->>W: pages, needs, drawings, cleaned
       R->>W: open a page
       W-->>R: the landed page, and whether a session is changing it
       R->>W: show the draft
       W->>B: build from the session's worktree
       B-->>W: the draft
       W-->>R: the draft, with what differs marked
       R->>W: a note on a section
       W->>W: keep the note
       W->>P: file it as a backlog item, once the project is free

- **Settings** change through ``invariant config set`` alone
  (:doc:`manifest.rst </architecture/manifest>`, "Every setting, its order and
  its lock").

- **An agent's question** is a record of the engine's, filed whole with
  ``invariant ask``, answered from the oracle or the window, whichever comes
  first, and found again by its session wherever that is
  (:need:`DEC_ADR_045_D18` to :need:`DEC_ADR_045_D22`). When everything stands
  still it may offer to ask aloud, and a spoken answer counts only after a yes
  (:need:`DEC_ADR_045_D23`):

.. mermaid::

   sequenceDiagram
       participant A as Agent
       participant E as Engine
       participant W as Its window
       participant O as Oracle
       actor U as You
       A->>E: ask file
       alt something is missing
           E-->>A: refused, naming all of it
       else complete
           E->>O: the question whole, and a notice
           E-->>A: the short form
           A->>W: shows it as text
       end
       A->>A: does what the answer cannot change
       A->>E: ask wait
       U->>O: asks back
       E-->>A: what you asked
       A->>E: ask reply
       U->>O: answers
       O->>E: the first answer counts
       E->>W: closed there
       E-->>A: the answer

Today's page is served beside the app until the list in
:need:`DEC_ADR_045_D17` is true, and then removed.

The new app's files (ADR-045, accepted, not built)
--------------------------------------------------

:need:`DEC_ADR_045` would add, under the oracle home:

.. list-table::
   :header-rows: 1
   :widths: 40 16 44

   * - File
     - Kind
     - Holds
   * - ``oracle/history/<project>.jsonl``
     - record
     - each start's entry, begin, end and outcome, since the ledger keeps only
       the last 100 (:need:`DEC_ADR_045_D3`)
   * - ``oracle/documents/``
     - derived
     - each project's landed pages, the drafts in use and the search index;
       safe to delete (:need:`DEC_ADR_045_D9`)
   * - ``web/documents-seen.json``
     - record
     - the fingerprints of each page's blocks as the user last saw them
       (:need:`DEC_ADR_045_D10`)
   * - ``web/notes.json``
     - record
     - each note and what became of it (:need:`DEC_ADR_045_D12`)
   * - ``questions/<id>/``, beside ``signing/``
     - record
     - an agent's question, its talk, its answer and its files; deleted
       ``oracle.questions.keep_days`` after it closed
       (:need:`DEC_ADR_045_D18`, :need:`DEC_ADR_045_D22`)
   * - ``signed-rulings.jsonl``, ``settings-accepted.json``, beside
       ``config.yaml``
     - record
     - the signatures of the Mac's own settings, and the values last accepted with
       who confirmed or signed each
       (:need:`DEC_ADR_045_D7`)

All are machine-local, owner-only and never committed. No clock time enters a
project (:need:`DEC_ADR_007_D9`).

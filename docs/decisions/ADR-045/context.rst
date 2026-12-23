ADR-045: Context and The shape
==============================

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

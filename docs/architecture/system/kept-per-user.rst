User-level state
================

Everything above is per repository. The Session Oracle (IDEA_012, ADR-007)
needs one thing no repository can hold — the list of every invariant project on
the machine — so it keeps a directory per USER:

::

   $INVARIANT_HOME, else ~/.invariant/
     config.yaml           the user level of the config, when written (ADR-014
                           D3): configuration, not state; manifest.md, "The user
                           level"
     stores/<name>/        stores `store init` created or `store clone`
                           cloned there: git repositories holding records,
                           not state (D2, D7)
     stores/.clone-<hex>/  a clone staged for review; removed whether it is
                           declined or moved into place (D7, inc 5a)
     projects.json         the project index
     accepted.json         what the user last said yes to in config.yaml: each
                           locked value, how, by whom and when (0600;
                           ADR-045 I17); no derived state
     signed-rulings.jsonl  the signatures of config.yaml's own settings
                           (ADR-045 D7)
     signing/              signing requests, passkeys being registered, spent
                           nonces (0700; ADR-037 D8)
     questions/            the questions of agents; NOT derived (0700;
                           ADR-045 I8)
       <id>/question.json  one question: its parts, talk, answers (0600)
       <id>/files/         what it shows and what the user sent, each named by
                           its SHA-256 (0600)
       locks/<id>.lock     one lock a question
     speech/               whisper-cli and one model, where `oracle speech
                           install` put them (ADR-045 I11)
     locks/projects.lock   advisory lock for its read-modify-write
     locks/alerts.lock     advisory lock for the ledger's read-modify-write
     locks/chain.lock      advisory lock for the chain ledger (ADR-027 inc 2)
     oracle/               the watcher's derived state; safe to delete
       snapshot.json       the last tick's assessed view of every project
       alerts.json         the rising-edge de-dup ledger
       chain.json          the chain ledger: pauses, the start each project
                           follows, its starts and owed notices (ADR-027);
                           derived, but NOT replaced when unreadable;
                           since inc 2b also the usage hold, the greenlight,
                           a chained start's stall and released sessions
       usage.json          the plan's last usage reading, as the opt-in
                           status line recorded it (ADR-027 ruling 10)
       typed.json          fingerprints of the lines the oracle typed by
                           itself, so none counts as an answer (0600;
                           ADR-045 I8)
       history/<name>.jsonl  when each chained start of a project ended, one
                           line an end; losing it loses times (0600;
                           ADR-045 I5)
       documents/          the library (0700; ADR-045 I20); safe to delete
         <project>/        a fingerprint of the project's key
           state.json      what is shown, and what failed last
           landed/<commit>/  the one landed build, as pages, needs, pictures
           draft/<session>/  the drafts of tasks under way
           drawings/       PlantUML's, for the next build
         search.sqlite     the words of every landed page, all projects
       watcher.log         the launchd agent's stdout and stderr
       web.json            the web page loop's report: waiting or serving, where
       web.log             the web page agent's stdout and stderr
     web/                  the web page's records; NOT derived (0700)
       devices.json        token hashes, each device's passkeys, pairing codes (0600)
       push.json           web push: the VAPID key pair and each paired
                           device's subscriptions (0600; ADR-027 inc 4)
       actions.log         what the page ran: a start and an end line each, and
                           each end the watcher's reaper asked for (0600)
       phone-rules.json    every "always allow" given from a phone (0600;
                           ADR-029 inc 6)
       looked/<project>.json  when the user last looked at each page of a
                           project's documents, and its marks then (0600;
                           ADR-045 I22)
       tls/                the page's certificate (0700)
         oracle.pem        Tailscale's certificate chain, then its key (0600)
     locks/devices.lock    advisory lock for its read-modify-write
     locks/push.lock       advisory lock for web/push.json's (ADR-027 inc 4)
     locks/phone-rules.lock  advisory lock for web/phone-rules.json's (ADR-029 inc 6)
     storage/              what was found of storage (0700; ADR-051)
       open-folders.json   the open conversations whose temporary folder is over
                           the limit: how much it holds and how far each was
                           told (0600); ids and numbers, no path; safe to delete
     locks/looking.lock    held by the look at those folders, one at a time
     heavy-turn/           the turn all heavy runs of this machine share
                           (ADR-046 D18); safe to delete while none is going
       turn                the lock, held by the run that is going, and what
                           that run is
       door                a second lock, held for one look at it
       waiting/<word>      one per command that waits, locked while it lives

.. code:: json

   {"version": 1,
    "projects": [{"key": "<state root>", "root": "<main checkout>",
                  "name": "<project.name>", "via": "init|session-start|manual"}]}

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Keyed by                       | A project is the place its       |
| ``Manifest.state_root``**        | sessions are recorded. Every     |
|                                  | linked worktree resolves the     |
|                                  | same git common directory, so    |
|                                  | keying by it collapses a         |
|                                  | repository's worktrees — and     |
|                                  | several manifests sharing one    |
|                                  | repository — to one entry. Keyed |
|                                  | by root, each would list the     |
|                                  | same sessions again. A project   |
|                                  | that sets a relative             |
|                                  | ``paths.state`` has a state root |
|                                  | per checkout and is, honestly,   |
|                                  | one entry per checkout.          |
+----------------------------------+----------------------------------+
| **``root`` is the main           | A worktree is torn down; the     |
| checkout's spelling**            | main checkout is where a person  |
|                                  | would ``cd``. A registration     |
|                                  | made from inside a worktree      |
|                                  | records the same relative        |
|                                  | position in the main checkout    |
|                                  | when a manifest is there, else   |
|                                  | the root as found.               |
+----------------------------------+----------------------------------+
| **No clock times**               | An entry says what a project is  |
|                                  | and how it arrived, never when — |
|                                  | the same rule as "Storing what   |
|                                  | was measured, not when".         |
+----------------------------------+----------------------------------+
| **Locked writes, read-first      | Several hosts can start in       |
| registration**                   | several projects at once, so a   |
|                                  | write is a read-modify-write     |
|                                  | under ``JsonStore.locked``. The  |
|                                  | automatic route reads first and  |
|                                  | locks only when the project is   |
|                                  | missing; a race lost inside the  |
|                                  | lock keeps the first             |
|                                  | registration.                    |
+----------------------------------+----------------------------------+
| **Unknown keys survive**         | Entries and the document are     |
|                                  | mutated in place, never rebuilt, |
|                                  | so a field a later build adds is |
|                                  | written back by this one (the    |
|                                  | BUG_061 lesson, applied to a     |
|                                  | store that is not per-session).  |
+----------------------------------+----------------------------------+
| **A newer ``version`` is         | Rewriting would drop whatever    |
| refused, not rewritten**         | the new version means, in the    |
|                                  | one file every project's         |
|                                  | registration goes through.       |
+----------------------------------+----------------------------------+

Three routes add an entry: ``init`` (``via: init``), the first ``SessionStart`` in a
project (``via: session-start``), and ``invariant oracle projects add``
(``via: manual``). An existing entry is never rewritten by a later route, so
``via`` records how the project first arrived. ``remove`` and ``prune`` change only
this index — nothing under any project is touched — and ``prune`` drops an entry
only when its ``root`` no longer carries a manifest.

``doctor``'s probe writes nothing here either: the registration is skipped
wherever the hook's store is the inert one (BUG_059). The test suite points
``INVARIANT_HOME`` at a temporary directory for every test, so no test can add to
the index on the machine running it.

A task is added
===============

.. func:: A task is added from the app
   :id: FUNC_APP_TASK_ADDED
   :uses: COMP_ORACLE_ADDING, COMP_ORACLE_SIGNEDRUNS, COMP_CLI_ADDING_WIRING, COMP_CLI_RUN_WIRING, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CORE_SETTINGS, COMP_APP_QUEUES
   :decided_by: DEC_ADR_045_I26, DEC_ADR_045_I26C, DEC_ADR_027_D2, DEC_ADR_037_D23

   Words typed on a phone become the first prompt of a task on a project's line, on the route, the model and the effort that were picked, and with the user's
   passkey where one of them asks for it.

What the sheet says in each state is :doc:`/architecture/interfaces/oracle-app/new-task`; what an entry keeps, :doc:`/architecture/domains/queue`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant A as oracle/adding
       participant R as oracle/signedruns
       participant C as invariant queue add
       participant L as The line
       U->>P: Add a task
       P->>A: GET /adding: projects, places, routes, models, efforts
       loop each pause in typing, each pick
           P->>A: POST /adding/plan: the words, the place, what is picked
           A->>A: private? too long? there already? fewer checkpoints? bigger?
           A-->>P: why not, with the words to mark, or a turn
       end
       U->>P: Put it on the line
       P->>A: POST /adding/apply: the turn
       A->>A: is it still what was shown?
       A->>R: begin: the words go into a private file
       R->>C: --brief-file, --next or --after, --methodology, --model, --effort, --sign
       opt it asks for the passkey
           C->>R: a request, with this run's number
           U->>P: Use my passkey
           P->>R: POST /adding/sign
       end
       C->>L: under the line's lock: find the place, write the entry
       C-->>R: written, and the entry
       R->>R: the private file is deleted, the reads are made anew
       P->>A: GET /adding/added
       A-->>P: where it stands, its stop, "Take it off again"

Where the words are
-------------------

In the app's memory, and in its tab once the Mac has found nothing private in them. In the web agent's memory from the plan on, for as long as it remembers that plan. In a file of the user's alone under ``~/.invariant/web/handed/`` from right before the command starts until somebody asks how it went, this device begins its next change, or
Oracle starts anew: with the app closed right after the tap it can lie there for a while. Then in the line, which is the project's record, and in a signing request where one was filed. They are in no argument of the
command that writes them, so in no line of the audit, and in no notice. When its turn comes they are part of the first prompt its conversation is opened with, as every task's are.

Whose yes a route needs
-----------------------

.. mermaid::

   flowchart LR
       ADD["queue add --methodology"] --> CHK{"fewer checkpoints than the project's own?"}
       CHK -- "no" --> E["the entry"]
       CHK -- "yes, from the app or with --sign" --> S["the passkey: signed"]
       CHK -- "yes, at a terminal" --> T["a typed yes: confirmed"]
       CHK -- "yes, and neither" --> X["refused, nothing written"]
       S --> E
       T --> E
       E --> L{"at the launch: does that yes still hold?"}
       L -- "no: the project's own, and one notice says why" --> P["pipeline start"]
       L -- "yes: the first prompt names the route" --> P
       P -- "no route named" --> R["the entry's"]
       P -- "one with no fewer checkpoints" --> R2["that one, and it is said"]
       P -- "one with fewer" --> X2["refused"]

A signature holds as long as it verifies with a passkey the Mac still knows, no other entry carries it, and the entry is what was signed: its words, route, model and effort. A typed yes holds as long as the
entry has it. Whoever can edit the line by hand can write one: that is the limit the user chose (:ref:`ruling 27 <adr-045-ruling-27>`).

A retry and a continuation have the route too. Where it needs a yes they name the entry whose it is (``confirmed.of``), and it holds where that entry is on the line's record and its own yes holds.

What the agent gets
-------------------

The project's own first prompt for a task (``oracle.chain.prompt``), which tells it to begin as a task and how to end; the route, where one was picked and holds: "Your user chose the route bugfix: invariant pipeline start --methodology bugfix."; and last, on a line of its own, "What your
user asks for, in their own words:" with the words as they were typed.

When it goes wrong
------------------

- **The line moved while you typed or signed:** the place is looked for once the lock is held. Next is next then, and the end is the end.
- **Another task took its name before the tap:** where nothing is signed it gets a number. Where a passkey is asked it is shown anew first, since the name is part of what is signed.
- **The task it was to stand behind has ended:** nothing is written, and the signature, if there was one, is not spent.
- **Oracle starts anew between the tap and the answer:** the command goes on, but nobody remembers its turn. The app says that the Mac knows of no new task and asks to look on the line; the very same words are refused while they are there.
- **Nobody signs in three minutes, or "Go back":** the request is declined, the command ends, the file is deleted. The three minutes are looked at when the app asks.
- **The line cannot be written** (another write holds it for long, the record cannot be read): nothing was put on it, and the words are still in the sheet.

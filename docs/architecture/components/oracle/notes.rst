The notes, and the tasks behind a page
======================================

The part of the Library that is the user's own (:need:`DEC_ADR_045_I24B`): what they left on a section, and which tasks a page is the design of. Beside it stands
:doc:`what is read of a project's documents <documents>`. The way of a note is
:doc:`/architecture/functions/oracle-app/a-note-finds-its-way`, what each state says :doc:`/architecture/interfaces/oracle-app/notes`.

.. comp:: ``documents/notebook``
   :id: COMP_ORACLE_DOCUMENTS_NOTEBOOK
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_HOME, COMP_ORACLE_READS, COMP_ORACLE_EXCHANGE

   **Owns:** the user's notes in ``<oracle home>/web/notes.json``, a Repository (``patterns.rst#enterprise.repository``), under a file lock, since the web agent and a
   command both write it. ``KeptNote`` is one as it is kept. Handing notes over: ``Sorter``, the port it asks for the task that sorts a project's notes (an Adapter's,
   ``patterns.rst#gof.adapter``), and a thread that does so at once after a note and looks each minute: one whose sorting ended without it once more, then it is stopped. It lets a note go 90
   days after it was over.

   **Never does:** hold its lock while the line is asked or written; say how a note stands in words; keep what the line or the item says.

.. comp:: ``documents/notes``
   :id: COMP_ORACLE_DOCUMENTS_NOTES
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_NOTEBOOK, COMP_ORACLE_DOCUMENTS_ROUTES, COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_DOCUMENTS_PAGES, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_TALKREADS, COMP_ORACLE_TALK, COMP_ORACLE_EXCHANGE

   **Owns:** the five routes under ``/notes`` (``NotePages``): how each note stands, by one table of states over the note, its project's line and its item, where who starts a task is asked of the task: the backlog's setting for what the backlog put
   on the line, the line's for any other; where on the page it stands
   now; the page's first line, where one of them asks for something; what becomes of a new one, by one table over the project's ``Course``; the card for one whose sorting did not finish; and a note sent to an agent as one message, with its Undo.

   **Never does:** keep a note with private text in it, or offer the task that sorts the notes as one a note can be sent to; ask the queue's use case, a scanner or a project's settings itself: each is lent (``Lent``).

.. comp:: ``documents/tasks``
   :id: COMP_ORACLE_DOCUMENTS_TASKS
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_SOURCES, COMP_ORACLE_DOCUMENTS_ROUTES, COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS, COMP_CORE_GIT

   **Owns:** which pages a task's work is designed on, by one table of three ways, read both ways (``TaskPages``): "Read its design" on a stop's sheet and on a task's screen, and
   ``/documents/tasks``, the tasks behind a page. What a landing changed is kept, since a commit never changes, and git is asked once a look about all landings that are not
   kept yet, those it has no more among them (:need:`DEC_ADR_050_I3`). Where the documents lie is asked once for each build that is shown. A page that only leads to others, or that holds items, is none of it.

   **Never does:** name a page the landed documents do not have; build one; ask git task by task.

How it works
------------

.. mermaid::

   flowchart LR
       ROUTES["documents/routes: Library"]:::component --> NOTES["notes: NotePages"]:::component
       ROUTES --> TASKS["tasks: TaskPages"]:::component
       ROUTES -- "makes it" --> BOOK
       NOTES --> BOOK["notebook: Notebook"]:::component
       TASKS -- "where the documents lie" --> SRC["sources"]:::component
       BOOK -- "Sorter" --> WIRE["cli/note_wiring"]:::component
       NOTES --> READS["oracle/reads"]:::component
       TASKS --> READS
       NOTES -- "to an agent" --> TALK["oracle/talk: Talker"]:::component
       NOTES -- "one read of a conversation" --> TREADS["oracle/talkreads"]:::component
       TASKS -- "pages the landings changed, asked once" --> GIT["core/git"]:::component
       CMD["invariant oracle notes"]:::component --> BOOK

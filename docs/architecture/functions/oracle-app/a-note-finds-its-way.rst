A note finds its way
====================

.. func:: A note finds its way
   :id: FUNC_APP_NOTE
   :uses: COMP_ORACLE_DOCUMENTS_NOTES, COMP_ORACLE_DOCUMENTS_NOTEBOOK, COMP_CLI_NOTE_WIRING, COMP_CLI_ORACLE_NOTES, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_APP_DOCUMENTS
   :decided_by: DEC_ADR_045_D12, DEC_ADR_045_I24, DEC_ADR_045_I24B, DEC_ADR_027_D47

   What the user writes beside a section of a document becomes an item of that project's backlog, with a place on its line by how important it is.

What each step says on the screen is :doc:`/architecture/interfaces/oracle-app/notes`, what is kept of it :doc:`/architecture/domains/note`; how an item gets its place is :doc:`/architecture/functions/queue/backlog`.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant A as The app
       participant W as The web agent: notes, notebook
       participant L as The project's line
       participant G as The agent of "Sort your notes"
       participant B as The backlog
       U->>A: a note on a section, Add to the backlog
       A->>W: POST /notes
       W->>W: private text in it? then nothing is kept
       W-->>A: kept
       W->>L: the open entry "Sort your notes", or a new one, first of what is queued
       Note over L: its turn comes, after the task under way
       L->>G: the first prompt
       G->>W: oracle notes list
       G->>B: item new, for each: idea or bug, how important, a link back
       G->>W: oracle notes sorted, with the item
       W->>L: the mirror: before the first task from the backlog that is less important
       G->>W: oracle notes list, until nothing is left
       Note over G: ends as any task does, and the next one starts
       A->>W: GET /notes
       W-->>A: "In the backlog, and on the line. 4 tasks are before it."

Kept first
----------

The note is in the user's own file before the app hears that it was kept, and the app makes its name (``once``) as the sheet opens. So a second tap, or sending it again after an answer that never came, is
the same note. Nothing after that can lose it: a line that cannot be written is tried again each minute, and an agent that dies leaves it unsorted.

One task sorts them all
-----------------------

It is an entry of the line like any other, so there is one conversation at a time where the line is so, and every hold holds it. It stands before all that is queued, because it takes minutes and an item can only get its place once it is
there. It moves no other task. Its agent does what the backlog's curator does, and asks nobody: what a note leaves open is written into the item. It changes no file of the project; its empty worktree goes through the
merge and the teardown like any other, and the next task starts.

.. _oracle-app-note-place:

The place
---------

*An item from a note goes on the line before the first task from the backlog that is less important, else at the end.* The agent says how important it is, the engine finds the place from that, by the
one order there is (:ref:`the rank <queue-rank>`). It never goes before the task under way, never moves another entry, never passes one the user moved up, and never puts back what the user took off. An item that was
there already keeps its place and its priority. A bug is proven before it is fixed when its turn comes.

When it goes wrong
------------------

- **The line cannot be written:** the note says so and is handed over a minute later, for as long as that lasts.
- **The sorting ends with a note unsorted,** since it came too late or was overlooked: it is asked for once more, and after a second time the note says so and there is a card.
- **The sorting fails, or never starts:** the note says so, and "Try again", other words or the next note asks for a new one. Started once more on the line itself, that task sorts them too.
- **The agent filed the item and ended before it said so:** the item has the note's mark, and the next run finds it by that.
- **The mirror fails after a note was sorted:** the item is in the backlog, and the oracle's next quiet minute puts it on the line.
- **The user takes "Sort your notes" off the line:** their notes stay and say so.
- **Its section is gone:** the note stands on top of the notes of its page.

To the agent instead
--------------------

"Send to the agent" is for what cannot wait: one message in the conversation of a task that is under way, with the place, the sentence and the words, typed when the agent is done. The task that sorts the notes is not offered: it works on no document
(:doc:`a-conversation-is-read-and-answered`). Nothing of it is in the backlog.

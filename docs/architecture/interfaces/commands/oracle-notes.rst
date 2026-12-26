invariant oracle notes
======================

What the agent of "Sort your notes" runs (:need:`DEC_ADR_045_I24B`): which notes are not sorted yet, and what came of each. A person can run
them too. Both read and write the user's own file of notes, so they run from any directory; without ``--project`` they mean the project governing the
directory they run in.

.. iface:: ``invariant oracle notes``
   :id: IF_CMD_ORACLE_NOTES
   :uses: COMP_CLI_ORACLE_NOTES, COMP_CLI_NOTE_WIRING
   :decided_by: DEC_ADR_045_I24B

   An agent meets the notes here, and says what it made of each.

::

   invariant oracle notes list [--project <name|key|root>] [--json]
       Every note of the project that is not sorted, oldest first: its id, the
       user's words, the sentence it is about, the section's heading, the page and
       the need, and `found`, the item whose body has "Oracle note <id>", when a run
       ended between filing it and saying so. Nothing is written. Exit 0, also with
       none. JSON: {"project": {"key", "name", "root"}, "notes": [{"id",
       "words", "quote", "heading", "page", "need", "place", "found"}]}. The
       backlog is read once, however many notes there are.
       Refused (exit 2): a project the oracle does not know; an oracle without its
       Library ("This Oracle keeps no notes.").

   invariant oracle notes sorted ID --item ITEM | --covered-by ITEM
                                    | --nothing "<why>" [--json]
       What came of one note: the item that was filed for it, an item that was
       there and covers it, or none, with the reason in one line, which the user
       reads. Then the backlog is mirrored onto the queue, as `queue mirror` does,
       so the item gets its place by rank, and the place is printed: "Q390, 4 before
       it", or why it has none. A mirror that fails is said and changes nothing of
       what was recorded; the oracle's next quiet minute makes up for it.
       The same answer a second time writes nothing of the note and mirrors once
       more (exit 0), so a place that could not be given is given then. `--item X`
       after `--covered-by X` is another answer: it says other things to the user.
       Refused (exit 2), writing nothing: none of the three or two of them; an ID
       there is no note for, one that was taken back too; an item that is not in the
       project's backlog; another answer for a note that has one. Refused (exit 1),
       writing nothing: private text in the reason.
       JSON: {"note", "item", "covered", "nothing", "placed": {"entry", "before",
       "why"} | null}; entry and before are null where it is not on the queue, and
       why then says so; placed is null where no item came of it.

.. mermaid::

   flowchart LR
       AGENT["the agent of Sort your notes"]:::external -- "notes list" --> THIS(("oracle notes")):::interface
       AGENT -- "item new, as ever" --> BACKLOG["the backlog"]:::component
       AGENT -- "notes sorted ID --item" --> THIS
       THIS --> BOOK["the notes' file"]:::component
       THIS -- "queue mirror" --> LINE["the queue"]:::component

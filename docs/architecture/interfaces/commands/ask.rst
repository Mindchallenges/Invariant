invariant ask
=============

An agent's question to its user, filed whole, answered from the oracle or in the window it
came from (:need:`DEC_ADR_045_D18`, :need:`DEC_ADR_045_I8`). The way a question takes is
:doc:`/architecture/functions/oracle-app/a-question-finds-its-answer`.

::

   invariant ask file <questions.yaml> [--json]
       Check every question in the file and file them, or name everything that is
       missing or wrong and file none (exit 1). Prints each id and, first, the
       call of the host's own question tool that asks it in a dialog, to be
       made word for word (`dialogs` with --json); then the form to show in the
       window where there is no dialog: the short one where a paired device can
       open the question, else the whole one. A path in the file is read from the
       file's own folder.
   invariant ask wait <id>... [--minutes <n>] [--json]
       Wait for the answer, or for what the user asks back: ten minutes, at most
       120. Exit 0 with either; exit 1 "not answered yet: run it again".
       Printing an answer is what makes it read. An answer's pictures are
       printed as paths, only to be read: they go with the question.
   invariant ask reply <id> --file <reply.yaml>
       Answer what the user asked back: `words`, and where it adds some,
       `choices` and `attached`. The question stays open, and the dialog is
       printed that asks it again, with whatever else was filed with it and is
       still open. Where the user asked back about another of those too, that
       one is named first.
   invariant ask answered <id> [--choice <n>]... --words "<exactly what they typed>"
       Hand in what the user typed in this window. It counts only where the
       window's prompt hook heard those words after the question was asked and
       the oracle did not type them; anything else is refused. Exit 1 where the
       question was answered already, with the answer that counts.
   invariant ask withdraw <id> --reason "<why>"
       Take an open question back; the user is shown why.
   invariant ask list | show <id>
       Every question that is open, or answered and not read; one question
       whole, with the dialog that asks it while it is open. An answer nobody
       has read is not shown: only a wait reads one.

The file
--------

.. code:: yaml

   questions:
     - question: How should the finished tasks be drawn?
       about: The page draws each project as a line of tasks.
       why_now: The line is built next. The history goes on without it.
       choices:
         - title: Smaller
           leads_to: More of them fit on a phone.
           picture: small
         - title: As large as the others
           leads_to: Easier to tap, and only two fit.
           signature: false
       recommends: {choice: 1, why: You look for what comes, not for what is done.}
       many: false
       language: en
       attached:
         - {name: small, file: shots/small.png, caption: Finished tasks drawn smaller}
         - {name: notes, file: notes.md, caption: What was tried}
         - {name: page, page: architecture/oracle-panel, section: Tokens, caption: The colours}

In place of ``choices`` stands ``open: {helps, example}`` where only the user can word the
answer, and ``recommends`` then has ``answer`` for ``choice``. ``signature: true`` says that a
choice will ask for one afterwards. Another key is refused by name. At most ten attachments and
40 MB together; a picture 10 MB, a text 200 kB. Its words hold no command, path, link, id, file
name or commit, and no secret.

What holds an agent to it
-------------------------

``questions.filed`` lets the host's own question tool ask what was filed, and refuses it bare
where an alert reaches the user (:need:`DEC_ADR_045_B236B`). The turn's lines name each question that is open, or answered and not read.
``questions.settled`` refuses a session's merge while one of its questions is
open, or answered and not read. Both are ``block`` in every profile. The five agent templates say the
same in one block, "Asking the user".

.. comp:: The ask commands
   :id: COMP_CMD_ASK
   :part_of: COMP_CLI_MAIN
   :uses: COMP_CLI_ASK

   The command group ``invariant ask``; each command's contract is on this page.

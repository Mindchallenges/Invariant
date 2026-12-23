``core/numbers``
================

.. comp:: ``core/numbers``
   :id: COMP_CORE_NUMBERS
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D11, DEC_ADR_046_I2
   :uses: COMP_CORE_STORE, COMP_CORE_GIT, COMP_CORE_DOCLOCK

   **Owns:** the last number given of each kind of record (``BUG``, ``IDEA``, a decision
   record's ``DEC_ADR``; with the project's prefix), so that no two worktrees of a
   repository are given the same one: the file ``numbers.json``, its lock, which copies of a
   record are looked at before a number is given, and the refusal when the file cannot be
   trusted.

   **Never does:** know what an item or a decision record is, or read one (a ``Kind`` brings
   the reader); write the record that gets the number; count a queue entry, whose number
   lies in the queue's own file.

   **Uses:** ``core/store`` for the file and its lock, ``core/git`` for the worktrees of a
   repository, ``core/doclock`` for the folder a store keeps beside its docs lock.

How a number is given
---------------------

.. mermaid::

   flowchart TD
       ASK["item new, or docs decision new"] --> LINE{"Does numbers.json have a line for the kind?"}
       LINE -- "it cannot be read" --> NO["Refused: no number, nothing written"]
       LINE -- yes --> TWO["Look at this checkout's files and the main checkout's"]
       LINE -- "no, the first time" --> ALL["Look at the files of every worktree"]
       ALL -- "one cannot be read" --> NO
       TWO -- "one cannot be read" --> NO
       TWO --> TAKE["Under the lock: one past the highest of the line and the files, written as the new line"]
       ALL --> TAKE
       TAKE --> WRITE["The lock is free. The caller writes its entry or page"]
       WRITE -- "that fails" --> GAP["The number stays used: a gap"]

- **Two functions.** ``take`` gives a number and writes it down. ``following`` says which one
  would be given and writes nothing, for ``--dry-run``.
- **A kind is a value** (``Kind``): its name, which record it belongs to, the highest number
  this checkout's files have spent, where they lie, and how the numbers of another copy are
  read. ``core/items`` makes the one of a work item, ``domains/docs`` the one of a decision
  record. Its name and three digits are the id.
- **The base branch's files are those in the main checkout,** which has that branch checked
  out. An entry written there and not committed yet counts too.
- **The files are read before the lock is taken,** so nobody waits for another's reading. What
  was given meanwhile is in the line.
- **One line per kind,** in the state root all worktrees share:

  .. code-block:: json

     {
       "BUG": 220,
       "DEC_ADR": 47,
       "IDEA": 102
     }

- **A record kept in a store** has its ``numbers.json`` in that store's git folder, under
  ``invariant/``, since several repositories may use one store.
- **A file that is damaged or cannot be opened stops the command.** It never counts as a new
  one, which would start again at a low number. The message names the file and the two ways
  on: write the line right, or remove the file, after which the next command looks at every
  worktree again. A number given on a branch that has no worktree any more is not found that
  way, so the first way is the better one.
- **Not seen:** a number typed by hand (``item new --field id=``, a record moved in by
  ``docs migrate adr``) before it is in the main checkout, another clone, and an unlanded
  copy that lies under another path the first time a kind is counted.

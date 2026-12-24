``core/sharing``
================

.. comp:: ``core/sharing``
   :id: COMP_CORE_SHARING
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D13, DEC_ADR_046_D14, DEC_ADR_046_D15, DEC_ADR_046_D22, DEC_ADR_046_I7
   :uses: COMP_CORE_PARTS, COMP_CORE_STORE, COMP_CORE_MACHINES, COMP_CORE_ERRORS

   **Owns:** the record ``sharing.json`` of one project's batch, and every judgement over it: who holds
   a file, who lands after whom, which moves a patch may make, whether what a look names is free, and what
   is left when a task is over. A refusal says why, with it whose a file is and whom a task waits for.

   **Never does:** take a lock or write (``domains/sharing`` does both); run git; read the queue; look at
   a window; print; word what the two sides of a patch are told (``domains/telling``). Whether a session
   has landed, ended or waits is handed in as ``Sign``, which ``sign_of`` reads off the session's own
   record.

   **Uses:** ``core/parts`` for whether two parts meet; ``core/store`` to read the record for a rule;
   ``core/machines`` for the states in which a session has landed.

- **The record:**

  .. code-block:: json

     {"version": 1, "next": 2,
      "batch": {"since": 0.0, "folder": "", "common": [], "strict": []},
      "tasks": {"Q5": {"name": "Parts on entries", "session": "a1b2c3d4", "entry": "Q5",
                       "parts": ["src/core/queue.py"], "place": 1, "since": 0.0}},
      "files": {"src/core/rules.py": "Q5"},
      "after": [["Q7", "Q5"]],
      "kept": {"Q9": {"name": "The look", "parts": ["src/core/queue.py"], "place": 3}},
      "patches": {"P1": {"asker": "Q7", "holder": "Q5", "files": ["src/core/queue.py"],
                         "tests": [], "why": "one more field", "state": "asked"}}}

  A task is named by its queue entry, or by its session where it was started by hand. ``parts: null`` is
  a task that has not said them: with ``looking`` one that looks, without it one that runs by itself.
  Files are kept as they are spelled and compared as a Mac's disk compares them.
- **No batch, no answer.** Without the file, or without ``batch`` in it, there is no record to judge.
- **Settled when it is read.** Tasks whose session is over are taken out on the way in, with what D14 says
  of their patches and files. A reader sees that without writing it.
- **A place in the walk** (:need:`DEC_ADR_046_I8`) orders tasks and what is kept: first the batch's own by their
  place on the queue, then what one of them needs that cannot run yet (``NEEDED_PLACE``), then the backlog's
  (``BACKLOG_PLACE``). Something is kept only from what stands behind it. A backlog task that cannot say its files is
  put back and keeps nothing.
- **The moves of a patch** are a table (``MOVES``), the drawing's and none beside it.
- **Values** (``patterns.rst#domain.value-object``): ``Sign``, ``Task``, ``Taken`` (a part, who has
  it, and what that one waits for), ``Reached`` (what an edit comes to), ``Asked`` (what an ask came to) and ``Answer`` (what a look
  comes to).
- **No catalogue pattern fits two things** (:need:`DEC_ADR_046_D20`). ``Patch`` changes as it moves: it is a
  record with a table of moves. The record itself is a record under a lock.
- **An older build** neither reads nor writes it. A key this build does not know is kept.

How it goes, step by step: :doc:`/architecture/functions/a-file-two-tasks-need`.

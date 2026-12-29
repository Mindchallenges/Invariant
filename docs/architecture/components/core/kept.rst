``core/kept``
=============

.. comp:: ``core/kept``
   :id: COMP_CORE_KEPT
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_050_D7
   :uses: COMP_CORE_STORE

   **Owns:** what was made of a text or a file, for as long as that is the same:

   - ``Kept``: what a function makes of a text, kept by the *text itself*. The function must need nothing but the text. A Proxy
     (``patterns.rst#gof.proxy``).
   - ``stamp``: what a file is known again by, ``None`` where there is none, and ``settled``, whether it can be told from a later one.
   - ``KeptStore``: an ``InertStore`` that reads a record again only where its stamp changed. A Proxy too, with the store's own contract.
     ``KeptStores`` has one for each project of a reader. Where little is needed of many records it keeps that little instead (``made``).

   **Never does:** keep an error; hand the same object out twice; keep something by its age.

Kept by the text, or by the stamp
---------------------------------

.. list-table::
   :header-rows: 1
   :widths: 20 40 40

   * -
     - By the text (``Kept``)
     - By the stamp (``KeptStore``)
   * - Each time
     - The file is read, and what it says is taken from what is kept
     - The file is looked at (one ``stat``), and not opened
   * - Can it miss a change?
     - No: another text is another key
     - Not one the clock of the disk can tell. See below
   * - For
     - YAML, a machine of states, a page of the backlog: small files that take long to read into values
     - A project's records: hundreds of small files, each quick to read
   * - Who has it
     - Everybody, a gate and a landing too, since the answer is the same as without it
     - The long-lived readers of Oracle alone, which are handed it. A command has the plain store

**The stamp** is the file's device and number, its size, and when its content and its entry last changed, in nanoseconds. A record is always
replaced whole, so another record is another file. The time of the entry is set by the system alone, so a file put back with an older time is seen too.

- **It is taken before the file is read.** What is written meanwhile gives the next look another stamp.
- **A file that changed in the last two seconds is read each time.** A second write of the same size within one tick of a coarse clock would have the same
  stamp. So would one under a clock that was set back, so a time in the future is not trusted either.

**A value of its own for each caller.** What is kept is kept packed (``pickle``), and each asking unpacks it. So what one caller
does to it no other sees, and no caller has to promise anything.

**What is let go of.** ``Kept`` holds a number of texts and of characters at most and lets go of those not asked for longest, and of any that 20 000
later askings did not want. ``KeptStore`` lets go of every record that two looks in a row did not ask for (``looked``). So a project that is gone goes
with its records. A pause lets go of nothing, since no clock is asked.

**How it was tried.** Six writers changed six records as badly as they could, in place, replaced, put back with an old time, copied, gone, some 15 000 times in fifteen
seconds, beside one ``KeptStore``. It never gave a record that was not the last one written, also with no waiting for two seconds.

**Several threads.** Each has a lock around what it holds, and none while a file is read or a text is parsed. Two threads that ask for the same at
once both read it.

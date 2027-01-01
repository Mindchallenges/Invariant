The free space, wired
=====================

.. comp:: ``cli/space_wiring``
   :id: COMP_CLI_SPACE_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D11, DEC_ADR_051_I1
   :uses: COMP_CORE_SPACE, COMP_CORE_HOME, COMP_CORE_HEAVYTURN, COMP_DOMAINS_LARGETASKS, COMP_HOSTS_DISK, COMP_HOSTS_CLAUDE_CODE_FOLDERS, COMP_ORACLE_SPACESTEP

   **Owns:** what the commands, the hook, the watcher and the page need of the free space, put together once:
   the reading with the limits of the user's file (``standing``), what a heavy run waits for, the watcher's step, the look at the open
   conversations' folders with the program it runs in, and the sentence a conversation is owed.

   **Never does:** judge or word anything; give an agent a command: the look is begun as
   ``python -m invariant.cli.space_wiring``, as the hand-over's own program is, and takes no argument.

**The look is one at a time, and nobody waits for it.** ``FolderLook`` is what the watcher's step begins it through, an *Adapter* (``patterns.rst#gof.adapter``): the system's programs behind one question, "begin a look, if none is going".

.. list-table::
   :header-rows: 1
   :widths: 44 56

   * - What it finds
     - What it does
   * - none it began is going
     - begins one
   * - one is going, an hour old at most
     - leaves it alone, and says that the step has to ask again
   * - one is going for longer
     - ends it by the number it was begun with, and says the same. It never waits for its end: that is asked at the next step
   * - none can be begun
     - says so on the watcher's log, and the next is due in an hour

**A look outlives the watcher that began it.** The watcher runs itself anew after each update (:need:`COMP_ORACLE_WATCHER`), in the same process, so a look that is going is still its own child and somebody has to collect it. It hands the number on in its environment (``LOOK_ENV``), at that moment
alone, and the next ``FolderLook`` takes it out before anything else is begun, asks after that one number and no other, and treats it as its own (``_Handed``, an *Adapter* too: a number behind the two questions ``FolderLook`` asks a program).

A watcher that was ended and begun by the system knows no such number. So the program itself holds a lock while it looks (``domains/largetasks``), and a second one ends at once, having done nothing. And it
ends itself after an hour, by the system's own alarm. A read that is stuck inside the system itself outlasts that alarm; the watcher waits for neither.

``disk()`` is the one place where the real file system is named. The suite replaces it for every test, so none depends on how much is free
where it runs.

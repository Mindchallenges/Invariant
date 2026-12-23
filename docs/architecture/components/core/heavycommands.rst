``core/heavycommands``
======================

.. comp:: ``core/heavycommands``
   :id: COMP_CORE_HEAVYCOMMANDS
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D18, DEC_ADR_046_I5
   :uses: COMP_CORE_SHELL

   **Owns:** whether the text of one shell call starts a project's own test, coverage or build
   command: ``started``, a pure function from the text and the project's commands
   (``OwnCommand``) to the one it starts (``Started``) or none.

   **Never does:** read the configuration (it is handed the commands); split a shell text itself
   (``core/shell`` does); decide the level or word the refusal (``core/rules`` does); run
   anything.

``RULES --> CHEAVYCMD --> CSHELL`` is ``session.heavy_run_in_turn``. ``OwnCommand`` and ``Started``
are *Value Objects* (``patterns.rst#domain.value-object``); a pure function needs no other pattern.

- **What counts.** A command of the call that *begins with* the words of ``commands.test``,
  ``commands.coverage`` or ``commands.build``, for each declared ecosystem. A word with a
  placeholder in it matches any word that fits around the placeholder.
- **The form for one test** (``test_one``, ``coverage_one``) counts where it asks for as much as
  the whole form does: all its words must be there, in order, with one word or more in the place
  of ``{selector}``, wherever that stands. Where the project's form for one test leaves out words
  of the whole form, as one without the parallel options does, it is free.
- **What it looks through:** what stands in front (variables, ``env``, ``nohup``, ``timeout`` and
  the like), ``sh -c '...'``, ``eval``, ``$(...)`` and every command of a line, in the call as in
  the configured command. A change of directory is left out on both sides.
- **A configured command of several commands** (``a && b``) is started by a call that has all of
  them in a row.
- **Free:** a command that is only named (in quotes, a heredoc, a search, a commit message), one
  that only asks for help or a version, everything behind ``invariant pipeline run --``, a
  command that is not set, and an ecosystem whose adapter says its runs do not use every core
  (documents).
- **Cheap.** The text is read as shell only when it has the name of one of the programs in it.
- **Not seen:** a script, a make target, the same tests started with other words, another
  project's command.

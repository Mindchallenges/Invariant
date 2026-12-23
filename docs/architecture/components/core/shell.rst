``core/shell``
==============

.. comp:: ``core/shell``
   :id: COMP_CORE_SHELL
   :part_of: SUB_ENGINE

   **Owns:** Reading a shell command as bash would, without running it
   (ADR-025 D2): ``lex``, the words and operators of a command with quotes
   removed and expansions kept literal (BUG_132, BUG_136); ``git_options``,
   git's own options for one invocation, ``-C`` cumulative, the subcommand
   where they stop and a ``--git-dir`` or ``--work-tree`` held;
   ``working_directories``, the directory each command of a line runs in,
   moved only by a top-level ``cd`` or ``pushd`` in sequence and by
   ``git -C`` (ADR-025 D1); and ``commands``, the simple commands of a
   script (``SimpleCommand``, ``patterns.rst#domain.value-object``: its words
   with assignments, reserved words and redirections taken off, the
   substitutions its words hold, and whether it reads the one before through
   a pipe), a newline ending a command, comments and heredoc bodies left out
   (:need:`DEC_ADR_042_D13`). Since ADR-046 increment 5 (:need:`DEC_ADR_046_I5`)
   also what a command runs in the end: ``program_of``, the program behind
   every wrapper (``env``, ``nohup``, ``timeout`` and the like, a table keyed
   by the program's name, ``patterns.rst#gof.strategy``), as a ``Program``
   (``patterns.rst#domain.value-object``: its name, its arguments, and
   whether ``xargs`` feeds it); ``scripts_of``, the script text a program is
   given (``sh -c``, ``eval``, ``trap``); and ``program_lines``, every script
   of a text, those inside it included, each as its programs in order

   **Never does:** Run, expand or read anything; guess where bash's reading
   cannot be told from the text, which is answered as ``None``; decide what
   a directory means (placing a call is the host's, the commit route the
   rule's); know what a program's arguments mean, git's own options, the
   wrappers' and the shells' aside (the kill programs' are ``core/kills``', a
   project's own commands ``core/heavycommands``')

``CC --> CSHELL`` and ``RULES --> CSHELL`` are one shell reader with two
callers (ADR-025 D2, BUG_125). ``core/shell`` is the lexer BUG_132 built for
the commit route of ``privacy.clean``, lifted out of ``core/rules`` with the
reading of git's own options, and ``working_directories``, the directories a
command's commands run in. The host reads that to place a subagent's shell
call for an actor row (ADR-025 D1; ``state_model.rst``, "Attribution"), and
the rule reads the same lexer for which ``git commit`` a command runs and
where, so the two cannot disagree about how bash splits a line.
``core/shell`` imports nothing of the library.

``CKILLS --> CSHELL`` and ``CHEAVYCMD --> CSHELL`` are the two rules that ask what a call runs in the
end. The reader of what stands in front was ``core/kills``' own until the second rule needed it; what
it reads did not change with the move (:need:`DEC_ADR_046_D18`).

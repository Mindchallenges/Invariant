``cli/main``
============

.. comp:: ``cli/main``
   :id: COMP_CLI_MAIN
   :part_of: SUB_COMMAND_LINE

   **Owns:** the ``invariant`` command line, every command group of :doc:`/architecture/cli`,
   the one route into the engine for hooks, agents and people alike; building
   each command's context and injecting host and oracle seams into the layers
   below. It is the plugins map's composition root and presence registry
   (:need:`DEC_ADR_033_I7`): ``build_parser(without=...)`` builds the parser
   with the named top-level groups left out, which only the removal harness
   asks for; ``main`` builds every group. ``cmd_pipeline_build`` and
   ``cmd_pipeline_lint`` import the ``pipeline`` plug-in's entry only when
   they run and inject the domain's ``run_builds`` and ``run_lints`` into its
   handlers (ADR-041 D11, :need:`DEC_ADR_041_I1`, :need:`DEC_ADR_041_I2`).
   ``doctor``'s ``commands.build`` and ``commands.lint`` rows are one
   function asked by command name (``armed_command_row``). ``oracle web``
   composes the Recent reviews reader (``_oracle_review_reader``), and
   ``session merge`` records the landed commit in the session's pipeline
   (:need:`DEC_ADR_040_I3`).
   The launch hosts (:need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`):
   ``LAUNCH_HOSTS``, one ``LaunchHost`` entry per value of ``host.launch``
   (``tmux``, ``terminal``), each the family a launch host makes
   (``patterns.rst#gof.abstract-factory``: the launcher, the plan's
   terminal-app port, whether the window closes itself with nothing armed,
   the words for where it runs); ``_launch_host``, the entry for a root, an
   unknown name refused naming them; ``ConfiguredLauncher``
   (``patterns.rst#gof.proxy``), the real launcher behind
   ``_handoff_launcher``, which stands in for the launcher until a plan
   names its root and then launches it with that root's;
   and the tmux typer and reader composed in front of Terminal's for the
   chain's lines (``_real_chain_typer``, which puts ``hosts/claude_code_line``'s
   ``LineTyper``, a ``patterns.rst#gof.proxy``, before them, :need:`DEC_ADR_038_B198`) and the page's talk path
   (``_real_oracle_talk``, whose tmux reader is handed ``claude_code_talk``'s ``as_typed``,
   :need:`DEC_ADR_029_B248`). Since ADR-042 increment 7
   (:need:`DEC_ADR_042_I7`) a ``LaunchHost`` also names the program it needs
   on this machine (``program``: ``tmux``'s ``TmuxProgram``, handed
   ``hosts/homebrew``'s ``Homebrew``; none for ``terminal``);
   ``_launch_host_named`` is the one lookup by name, an unknown name refused;
   ``_launch_program`` (a seam over ``_real_launch_program``) answers the
   program for a ``host.launch`` value, for ``doctor``'s row and ``init``'s
   offer; ``_program_install_prompter`` is the offer's prompter seam.
   Since ADR-042 increment 5 (:need:`DEC_ADR_042_I5`), ``oracle attach``:
   ``_oracle_windows`` (a seam over ``hosts/tmux``'s ``TmuxPanes``), the
   scan's ``WindowProbe`` in ``_oracle_cache`` and the lookup by name, and
   ``_oracle_attach`` (a seam over ``tmux.attach`` with
   ``terminal_tabs.open_window`` handed in). Since ADR-042 increment 6
   (:need:`DEC_ADR_042_I6`), ``_oracle_reaper`` (a seam over
   ``_real_oracle_reaper``): the watcher's reaper with ``hosts/tmux``'s
   ``TmuxSessions``, ``host_close.ReapEnder`` over ``_oracle_host_seams`` and
   ``AuditLog.record``; ``oracle watch`` prints each of its actions as a
   ``REAP`` line. Since ADR-046 increment 5 (:need:`DEC_ADR_046_I5`),
   ``_heavy_turn``: the ``HeavyTurn`` of ``core/heavyturn`` in invariant's
   own folder, saying on stderr what it waits for, which the pipeline domain
   and, with no end to its wait, the sweep are handed; ``_run_in_turn``,
   ``pipeline run``'s join, which first asks ``sweep.no_full_run`` about every
   program the command runs (``_full_run_among``) and works with no managed
   project; and ``_heavy_runs``, who has the turn and who waits, for the
   lines of ``session status`` and ``oracle chain status``. Since ADR-046 increment 6
   (:need:`DEC_ADR_046_I6`), ``Context.landing``: ``domains/landing`` with
   ``_landing_window``, which reads the oracle's attention record for whether a
   session's window is gone or at work; the joins of ``session turn`` and ``session sync``; and ``_land_repo``,
   the merge, run inside the turn. Since increment 7 (:need:`DEC_ADR_046_I7`):
   ``Context.sharing``, ``Context.patches`` and ``Context.looks``; the joins of ``session patch`` and
   ``session parts``; the entry a session took up, noted at ``session start``; and the step's hand to the
   shared files, which answers only while a batch is on. Since increment 8 (:need:`DEC_ADR_046_I8`): the
   step's hands ``room`` (``hosts/machine``) and ``share``; the joins of ``oracle chain parallel`` and ``queue join``, whose yes
   is ``_confirmed``'s with a log kept in hand (who asks for a yes names the log; the project's own is a session's, and these two are of none, so they take no ``--id``); and what stands beside a passed-over entry in ``queue list``.

   ``oracle web`` puts the app together (:need:`DEC_ADR_045_I4`,
   :need:`DEC_ADR_045_I5`): ``_ORACLE_FEATURES``, one table from a feature's id to
   what makes its ``Contribution`` and to ``doctor``'s rows about it, the one place
   that leads to a feature's modules (:need:`DEC_ADR_045_I4B`); the reads' ``Reader``,
   whose last document the features share; the talk seam, the talker and the signing
   desk they lend. ``_working`` begins what a feature does in the background when the
   page is served and ends it after: the library's builds, a thread of the web agent,
   made with the library (``_oracle_builds``).
   ``oracle watch`` is given the questions' step, and the chain's step the
   history it tells each end. ``ask``, ``config`` and ``queue``'s verbs are handed
   their ports (:need:`DEC_ADR_045_I7`, :need:`DEC_ADR_045_I8`,
   :need:`DEC_ADR_045_I17`).

   For the settings it hands ``_setting_facts`` and ``_mac_settings_watched`` to every
   ``RuleContext`` and to ``SessionDomain``, and ``unallowed`` to the chain's step, the
   limits of a hand-over and ``oracle next`` (:need:`DEC_ADR_045_I17`).

   What tasks side by side share (``_sharing_of``) is told by the question desk whether a session
   waits on a question it filed (:need:`DEC_ADR_046_I8`).

   **Never does:** hold policy of its own; a command asks a domain or a rule.

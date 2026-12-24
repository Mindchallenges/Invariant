``core/kills``
==============

.. comp:: ``core/kills``
   :id: COMP_CORE_KILLS
   :part_of: SUB_ENGINE

   **Owns:** Whether a shell command signals processes picked by name or
   command line rather than by a number (:need:`DEC_ADR_042_D13`, BUG_202):
   ``machine_wide``, a pure function from the command's text to a
   ``WideKill`` (``patterns.rst#domain.value-object``: the command, what it
   would reach in words, and a note where an option stands after the first
   pattern) or none. What the arguments of ``pkill``, ``killall`` and
   ``kill`` mean, what bounds a pick (a parent, a pid file, a process group or
   a session), which forms signal nothing, the listings a kill can be fed from
   (``pgrep``, ``pidof``, ``ps``), each a table keyed by the program's name
   (``patterns.rst#gof.strategy``)

   ``closes_a_session`` finds ``invariant oracle close-host --session`` in a
   command, by whatever name invariant is run, for the rule
   ``session.no_window_close`` (:need:`DEC_ADR_045_I7`)

   **Never does:** Run, list or signal a process; split a command itself
   or take off what stands in front of it (``core/shell`` does both); ask which system it is on; decide the level or word
   the refusal (the rule in ``core/rules`` does); claim to see what the text
   does not say (a script, a variable, another language)

``RULES --> CKILLS --> CSHELL`` is ``session.no_machine_wide_kill``
(:need:`DEC_ADR_042_D13`, BUG_202), the ``pre-tool-use`` rule that refuses a
kill picking its processes by name or command line. ``core/kills`` knows what
``pkill``, ``killall``, ``kill`` and the listings before them mean, and asks
``core/shell`` for the simple commands of the text and for the program each runs
in the end. It is pure: nothing is run, listed or signalled. The
host evaluates the rule as it evaluates every ``pre-tool-use`` rule, so no
arrow leaves ``hosts/`` for it.

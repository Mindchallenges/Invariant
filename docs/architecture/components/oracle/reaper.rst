``oracle/reaper``
=================

.. comp:: ``oracle/reaper``
   :id: COMP_ORACLE_REAPER
   :part_of: SUB_ORACLE

   **Owns:** the watcher's reaper (ADR-042 increment 6,
   :need:`DEC_ADR_042_D5`, :need:`DEC_ADR_042_I6`): which live Claude in a
   tmux session invariant named is a candidate, read from the tick's
   ``assess`` document (an idle orphan host whose ``previous_session`` names
   an ended session, its pid vouched for, its ``attach`` an ``invariant-``
   session the ``ReapWindows`` port still names); ``read_ending``, what the
   ended session's record says (ended, abandoned, its final landing, its
   heartbeat, ``oracle.chain.end_window``, ``oracle.chain.kill_after``,
   whether a queue entry names it), read through an inert store; ``judge``,
   the pure verdict, which ends a torn-down session's window only where the
   project's own end of a window would end it, an abandoned session's
   whatever ``end_window`` says (ADR-042 ruling 10), and keeps every window
   a ruling or a doubt keeps; the two ports
   the CLI injects (``patterns.rst#enterprise.dependency-injection``),
   ``ReapWindows`` (``attachable()``, ``close(name)``) and ``WindowEnder``
   (``end(window, prompts, force_after)``); the values ``Window`` and
   ``Ending`` (``patterns.rst#domain.value-object``); the one audit line per
   window it asked to end, through the ``audit`` it is handed; and
   ``RETRY_SECONDS``, the rest before a window is asked again.

   **Never does:** import ``hosts/``; read a tmux session or a process other
   than through its ports; end a window a live session lists, one the person
   typed into after its session ended or was abandoned, the waiting window,
   a torn-down session's window an ``oracle.chain.end_window`` setting or
   ``--keep-open`` keeps, or one whose record is gone or cannot be read;
   end the tmux session before its Claude has
   ended; write a project's record or the chain ledger.

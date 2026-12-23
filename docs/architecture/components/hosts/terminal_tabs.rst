``hosts/terminal_tabs``
=======================

.. comp:: ``hosts/terminal_tabs``
   :id: COMP_HOSTS_TERMINAL_TABS
   :part_of: SUB_HOSTS

   **Owns:** the terminal-app port (ADR-031 increment 6,
   :need:`DEC_ADR_031_D16`, :need:`DEC_ADR_031_I6`): ``TerminalTabs``
   (``patterns.rst#gof.strategy``), with ``arm_lines`` (what a launch file
   runs after ``claude`` returns) and ``close`` (close the tab on a tty, the
   closers' fallback); ``TerminalAppTabs``, Terminal.app's adapter, whose
   close is ``TerminalTabCloser``; the arm helper (``python -m
   invariant.hosts.terminal_tabs arm``), which, while the launch file holds
   its tty and only for a launch file Terminal runs, asks Terminal for the
   ``id`` of the window whose tab is on that tty and starts the detached
   settle; the settle, which closes that tab only in that window, on that
   tty, with no process left; and ``self_closing``, which reads
   ``INVARIANT_TAB`` from a live process's environment. Since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), ``open_window``: a new Terminal
   window running one line, the line an ``on run argv`` argument, never
   script text, ``osascript`` run without the host markers and bounded, a
   refusal raised with the line to run by hand.

   **Never does:** import the oracle or the CLI; close a tab by tty alone
   from a launch file; touch the person's Terminal profiles; raise into the
   launch file.

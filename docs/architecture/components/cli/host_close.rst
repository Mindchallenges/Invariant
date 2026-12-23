``cli/host_close``
==================

.. comp:: ``cli/host_close``
   :id: COMP_CLI_HOST_CLOSE
   :part_of: SUB_COMMAND_LINE

   **Owns:** ending a Claude window: the seams ``oracle close-host`` and the
   handoff's detached closer inject into ``oracle/closehost``, the
   self-closing reader among them (``terminal_tabs.self_closing``, ADR-031
   increment 6). Since ADR-031 increment 1 (:need:`DEC_ADR_031_D4`,
   :need:`DEC_ADR_031_D5`, :need:`DEC_ADR_031_I1`), the landing closer too:
   ``LandingCloser``, the strategy ``LANDING_CLOSERS`` keys by ``host.kind``
   (Claude Code's, which accepts ``CLAUDE_PID`` only for the landing's own
   host, is the only one), its ``LandingOrder``, and the detached landing
   mode (``watch_landing``). Since increment 6 (:need:`DEC_ADR_031_D15`,
   :need:`DEC_ADR_031_I6`) that mode waits ``CLOSE_DELAY_SECONDS``, reads
   the stamp and the window's attention record once, and ends the same
   ``claude`` through ``end_then_close_tab`` unless a prompt came since the
   landing, writing the one outcome through ``domains/session``.

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_D1`,
   :need:`DEC_ADR_038_D6`, :need:`DEC_ADR_038_I1`) the landing closer no
   longer has a detached mode of its own: ``LandingCloser.schedule`` starts
   the hand-over (``DetachedCloser.hand_over``, ``python -m
   invariant.cli.session_next``), and ``end_landed_window`` is the end the
   hand-over asks once its successor is bound: the prompt count against the
   stamp, the same ``claude`` (pid, start, tty), then ``end_then_close_tab``.

   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`, :need:`DEC_ADR_042_I1`)
   that end is forced: ``end_landed_window`` takes ``force_after``
   (``oracle.chain.kill_after``, which the composition root passes) and
   hands it to ``end_then_close_tab``; ``claude_code_seams`` carries
   ``send_sigkill`` as the seams' ``kill``. A window the person typed into
   is still ``users``, never forced (ADR-042 ruling 3).

   Since ADR-042 increment 6 (:need:`DEC_ADR_042_I6`), ``ReapEnder``, the
   reaper's ``WindowEnder`` (``patterns.rst#gof.adapter`` over
   ``end_landed_window``): ``ps`` asked first that the pid is still the
   Claude the scan saw (start and tty), then ``end_landed_window`` over the
   host seams it is handed and the attention records under the window's
   state root (``attention_reader``, which ``window_seams`` shares), forced
   after the bound the reaper passes.

   **Never does:** decide which window may close; the close guards do. End
   a window on a doubt: an unreadable stamp or record, a changed process.
   Wait on the background ledger, the carrier or the turn; launch a
   successor (``cli/session_next`` does).

``oracle/closehost``
====================

.. comp:: ``oracle/closehost``
   :id: COMP_ORACLE_CLOSEHOST
   :part_of: SUB_ORACLE

   **Owns:** ``oracle close-host`` (IDEA_027 increment 6, ADR-009 D15): every fact of a
   leftover host checked again at the moment it runs, one SIGTERM and a bounded
   wait, then its Terminal tab closed when only its shell is left;
   ``HostSeams``, the record reader, ``ps``, ``kill 0``, the signal and the tab
   closer, all injected. Since ADR-031 increment 6 (:need:`DEC_ADR_031_D16`),
   ``HostSeams.self_closing``, read before the signal: a window invariant
   launched closes itself, so its tab is not closed and the last line says so.
   Since ADR-042 increment 1 (:need:`DEC_ADR_042_D2`, :need:`DEC_ADR_042_I1`),
   the forced end ``end_then_close_tab`` takes when its caller passes
   ``force_after``: the one SIGTERM, that many seconds, then SIGKILL to the
   one pid through ``HostSeams.kill`` (``send_sigkill``) and
   ``KILL_WAIT_SECONDS``; a seam set with no ``kill`` keeps the grace.
   ``close_host`` takes the same ``force_after`` and hands it on after its
   checks: ``oracle close-host``, the page's confirmed Close, passes
   ``oracle.chain.kill_after`` from the project it runs in (ADR-042 ruling 9).
   Since ADR-042 increment 4 (:need:`DEC_ADR_042_I4`) the self-closing mark
   is read for any window with a tty, not only one Terminal owns, so a
   window in a tmux session, which ends with its launch file, gets no tab
   close and its last line says the window closes itself.

   ``close_session`` (``oracle close-host --session``) closes the window of a
   session that is still open, by the same path: ``window_of`` says from a fresh
   scan whether it may go, and one the chain follows is refused
   (:need:`DEC_ADR_045_I7`)

   **Never does:** Import ``hosts/``; read a setting (the bound is its
   caller's); send SIGKILL unless its caller passed ``force_after`` (the
   hand-over's end and ``oracle close-host`` do), or any signal to a group;
   close a tab before Claude has exited

``OCLOSE`` is ``oracle close-host``, the oracle's first destructive power
(IDEA_027 increment 6, ADR-009 D1, D15): the step a closeable leftover host
recommends, run like any other through ``OACT``. ``CLI --> OCLOSE`` is the
subcommand, and since BUG_100 also the handoff's detached closer
(``cli/host_close``), which ends its own host through the same
``end_then_close_tab``; ``OCLOSE --> OSCAN`` is the process shapes it checks and the
session row kind its binding check reads from a fresh ``scan_all`` and
``assess``. Every host fact and effect it needs, Claude Code's per-process
records and ``ps``, the signal, which app owns the window and the AppleScript
that closes the tab, arrives as ``HostSeams`` (``CLI -. injects the record reader, ps, SIGTERM and the Terminal tab closer from .-> CCLAUNCH``), the probe's shape once more, so still no ``oracle → hosts`` arrow.
Since ADR-042 (:need:`DEC_ADR_042_D2`, ruling 9) the seams carry SIGKILL too,
and the subcommand passes ``close_host`` the forced end's bound,
``oracle.chain.kill_after`` read from the project it runs in; the oracle reads
no setting for it, and no arrow changes.

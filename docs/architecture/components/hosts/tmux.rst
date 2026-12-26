``hosts/tmux``
==============

.. comp:: ``hosts/tmux``
   :id: COMP_HOSTS_TMUX
   :part_of: SUB_HOSTS

   **Owns:** the tmux launch host (ADR-042 increment 4,
   :need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`): ``TmuxLauncher``, the
   ``Launcher`` that runs a plan's typed line as the command of ``tmux
   new-session -d -s invariant-<name> -x COLUMNS -y ROWS -c <cwd>``, run
   without ``LAUNCH_UNSET``, and its refusals (no ``tmux`` on ``PATH``, naming
   ``brew install tmux``, :need:`DEC_ADR_042_D6`; a session tmux would not
   start); ``session_name``, the ``invariant-`` prefix that marks a session
   as invariant's own (ruling 4) and the characters tmux takes in a name;
   ``TmuxPanes``, a tty found among the panes of those sessions (``tmux
   list-panes -a``), a ``Pane`` or none: one read query the two links
   share, which stores nothing (since increment 5 also the adapter of the
   scan's ``WindowProbe``, below); ``TmuxTyper``
   and ``TmuxReader``, the typer and reader of such a pane (``send-keys``,
   its text's trailing ``;`` escaped by ``literal``, ``capture-pane``), each
   a link of a chain (``patterns.rst#gof.chain-of-responsibility``) that
   hands any other tty to the one behind it; ``Tmux``, the one runner every
   ``tmux`` call goes through (``patterns.rst#gof.facade``: finding
   ``tmux`` on ``PATH``, the environment less ``LAUNCH_UNSET`` and the
   timeout behind one call, ``tmux <args>``), injected, its answer a ``Ran``
   (``patterns.rst#domain.value-object``, as is ``Pane``); ``where``, the
   words a start prints for where its window runs. Since ADR-042 increment
   7 (:need:`DEC_ADR_042_D6`, :need:`DEC_ADR_042_I7`): ``Tmux.version``,
   ``tmux -V``'s line; and ``TmuxProgram`` (``patterns.rst#gof.adapter``),
   the program the tmux launch host needs, as ``doctor``'s probe and
   ``init``'s install ask after it (the ``ProgramProbe`` and
   ``ProgramInstall`` roles ``cli/onboarding`` owns): ``tmux`` found
   through the ``Tmux`` runner, a ``(path, version)`` pair or none; the
   fix line ``brew install tmux`` (``INSTALL_FIX``), the question ``Install
   tmux with Homebrew now?`` and the manual step for a machine without
   Homebrew; the install itself through the Homebrew facade it is handed.
   Since ADR-042 increment 5 (:need:`DEC_ADR_042_D4`,
   :need:`DEC_ADR_042_I5`): ``TmuxPanes.attachable``, each live pane's tty
   to its ``invariant-`` session, which makes ``TmuxPanes`` the adapter
   (``patterns.rst#gof.adapter``) of the scan's ``WindowProbe``;
   ``TmuxPanes.named``, one of those sessions by its name or its launch
   name; and ``attach``, which refuses a name not ``invariant-``, checks the
   session exists (``has-session -t =<name>``) and has the opener it is
   handed run ``exec env -u TMUX <tmux> attach-session -t =<name>`` in a new
   Terminal window. Since ADR-042 increment 6 (:need:`DEC_ADR_042_D5`,
   :need:`DEC_ADR_042_I6`): ``TmuxSessions`` (``patterns.rst#gof.adapter``),
   the reaper's ``ReapWindows`` over ``TmuxPanes`` and the ``Tmux`` runner:
   ``attachable`` as ``TmuxPanes`` answers it, and ``close``, which ends one
   session named ``invariant-`` by its exact name (``kill-session -t
   =<name>``), answering whether one was ended. ``TmuxTyper.draft`` puts a text
   into a pane without its Return, in one call of tmux and only while the cursor stands in the
   empty input line it is told of: ``drafted``, or ``changed`` where nothing was typed
   (:need:`DEC_ADR_038_B198`). ``TmuxReader`` may be handed a function for a styled text: it then
   captures with the styles (``capture-pane -e``) and answers with what the function makes of them.
   Without one it answers with the plain text (:need:`DEC_ADR_029_B248`).

   **Never does:** import the oracle or the CLI; touch a tmux session not
   named ``invariant-``; end a session but when the reaper asks
   (``TmuxSessions.close``), or signal a process; import ``hosts/terminal_tabs`` (the
   CLI hands its opener in); decide
   which launch host a project uses (the CLI reads ``host.launch``); import
   ``hosts/homebrew`` (the CLI hands it in); ask the person anything.

**Since ADR-042 increment 4 a window runs in tmux by default**
(:need:`DEC_ADR_042_D3`, :need:`DEC_ADR_042_I4`). ``hosts/tmux`` is a fourth
module for the launch, a second ``Launcher`` beside ``TerminalLauncher``
(``patterns.rst#gof.strategy``): ``TmuxLauncher`` runs the plan's own typed
line as the command of ``tmux new-session -d -s invariant-<name>``, so the
launch file, the token, the markers and the successor watch are the
Terminal launch's, and the session ends with the launch file, which ends
with Claude. The manifest's ``host.launch`` (``tmux`` or ``terminal``,
default ``tmux``) picks the launch host at the root the window opens in,
through the composition root's ``LAUNCH_HOSTS``; ``terminal`` keeps the
Terminal window and its self-closing tab. A tmux window is marked
``INVARIANT_TAB=self_closing`` with nothing armed (``plan_launch``'s
``self_closing``), and ``closehost`` reads the mark whatever owns the
window, so no closer asks Terminal about it. The tab-bound seams stay keyed
by the tty, which the process facts give a ``claude`` in a pane as in a
tab: ``TmuxTyper`` and ``TmuxReader`` (``patterns.rst#gof.chain-of-responsibility``)
find the tty among the panes of the sessions named ``invariant-`` and
address that pane (``send-keys``, ``capture-pane``), and hand any other tty
to Terminal's typer and reader behind them. Typing into a tmux pane needs no
Apple Events permission. ``tmux`` runs through one injected runner, so the
suite asserts its argv and never starts it. Since increment 7
(:need:`DEC_ADR_042_I7`) ``doctor`` and ``init`` ask the launch host's entry
for the program it needs (``LaunchHost.program``): ``hosts/tmux``'s
``TmuxProgram`` finds ``tmux`` and its version, and installs it through
``hosts/homebrew``'s ``Homebrew``, which the CLI hands it; ``terminal``
needs none. Since increment 5 (:need:`DEC_ADR_042_I5`) such a window is
opened at the Mac on demand: ``TmuxPanes`` answers the scan's
``WindowProbe`` (which live window runs in an ``invariant-`` session, by its
tty), and ``invariant oracle attach`` has ``tmux.attach`` open a Terminal
window running ``tmux attach-session -t =<name>`` through
``terminal_tabs.open_window``, which the CLI hands it. Closing that window
detaches the client; nothing signals Claude.

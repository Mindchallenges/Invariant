Open in Terminal
================

A window invariant launched runs in a detached tmux session named
``invariant-<name>`` (ADR-042 increment 4). ``invariant oracle attach
<session or host>`` and the page's "Open in Terminal…" put it on the Mac's
screen (:need:`DEC_ADR_042_D4`, :need:`DEC_ADR_042_I5`); closing that window
only detaches it.

**Which windows are attachable.** The scan asks a port the oracle owns,
``scan.WindowProbe`` (``attachable()``: each attachable window's tty to the
name it is attached by), once per cache ``ttl`` and only when a live host
has a tty. The CLI injects ``hosts/tmux``'s ``TmuxPanes`` as it, over the
same ``tmux list-panes -a`` the typer and reader read, answering only the
live panes of sessions named ``invariant-`` (ruling 4). The host's view
gains ``attach``: that name, or ``None`` for a Terminal tab, another tmux
session, no tty, a gone host, no tmux or a listing that fails. It is in the
``assess`` document, so ``oracle list --json`` and the snapshot carry it.

.. mermaid::

   flowchart TD
       T["oracle attach TARGET"] --> S["scan every registered project (attach.find)"]
       S -->|"a live row's window: session id or name, host id"| W{"its host carries attach?"}
       S -->|"two rows answer"| R1["exit 1, naming each"]
       S -->|"no row answers"| N{"an invariant- tmux session by that name? (TmuxPanes.named)"}
       N -->|no| R2["exit 2: nothing to attach by that name"]
       N -->|yes| A
       W -->|no| R3["exit 1: names the window, its project and where it runs; only invariant's own tmux sessions are attached"]
       W -->|yes| A["tmux.attach: has-session -t =name"]
       A -->|gone| R4["exit 1: the session ended"]
       A -->|there| O["Terminal opens: exec env -u TMUX tmux attach-session -t =name"]
       O --> D["closing the window detaches; Claude goes on"]

**What runs.** ``tmux.attach`` refuses a name not ``invariant-``, asks
``tmux has-session -t =<name>`` (exact), then hands the line ``exec env -u
TMUX <tmux> attach-session -t =<name>`` to the opener the CLI gives it,
``terminal_tabs.open_window``: one AppleScript ``do script`` of the line,
passed as its ``on run argv`` argument, with the host markers removed from
``osascript``'s environment. Nothing signals a process. A refused or
unanswered Automation prompt is the command's error, with the line to run by
hand.

**On the page.** A session's detail offers it where the page may act and
the row's current window carries ``attach``; its key is the row's key with
``|attach`` after it, derived again on the server from a fresh read
(``oracle/attach.derive``), its job keyed by the row (:doc:`oracle-panel.md
</architecture/oracle-panel>`, "As built for ADR-042 increment 5").

As built for ADR-042 increment 5: Open in Terminal
--------------------------------------------------

A window invariant launched runs in a detached tmux session (ADR-042
increment 4); this puts it on the Mac's screen when the user wants to take
over there (:ref:`ruling 1 <adr-042-ruling-1>`, :need:`DEC_ADR_042_D4`,
:need:`DEC_ADR_042_I5`). Drawn from this page's tokens and components with
no mockup round: the detail's secondary button, as "Open conversation" is,
and the safe confirm sheet. It runs a CLI step on the Mac, ``invariant
oracle attach``; the oracle opens nothing itself and imports nothing of
``hosts/``.

.. mermaid::

   sequenceDiagram
       participant Phone as Page (detail)
       participant Server as webactions
       participant CLI as invariant oracle attach
       participant Tmux as tmux
       participant Term as Terminal (Mac)
       Phone->>Server: confirm <row key>|attach
       Server->>Server: fresh scan; attach.derive (live window, attach set)
       Server-->>Phone: "Open it in Terminal?" + nonce
       Phone->>Server: act (key, nonce)
       Server->>CLI: invariant oracle attach <host id>, in the project root
       CLI->>CLI: scan again; attach.find (refuses any window not in an invariant- session)
       CLI->>Tmux: has-session -t =invariant-<name>
       CLI->>Term: open_window "exec env -u TMUX tmux attach-session -t =invariant-<name>"
       Note over Term,Tmux: closing the window detaches the client; Claude goes on

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | A session's detail, under "Open conversation": "Open  |
|                                  | in Terminal…", a secondary button, where the page may |
|                                  | act and the row's current window is alive in a tmux   |
|                                  | session invariant named (the host's ``attach``). A    |
|                                  | row waiting on a prompt offers it too: the Mac's      |
|                                  | window is where that prompt is answered. A Terminal   |
|                                  | window, a gone one and a leftover on the leftovers    |
|                                  | screen (one pill per row) offer nothing; the CLI      |
|                                  | attaches a leftover                                   |
+----------------------------------+-------------------------------------------------------+
| The confirm                      | Screen 3's safe sheet: "Open it in Terminal?", the    |
|                                  | sentence "Opens a Terminal window on the Mac showing  |
|                                  | this Claude window ({window}). Closing that window    |
|                                  | only detaches it; Claude keeps running.", the Command |
|                                  | block (``invariant oracle attach <host id>``) in the  |
|                                  | project's main checkout, and "Open in Terminal"       |
+----------------------------------+-------------------------------------------------------+
| What the server binds            | The key, the row's own key with ``|attach`` after it, |
|                                  | goes to ``/api/confirm``; the server reads the        |
|                                  | machine again and derives the step itself. ``/api/    |
|                                  | act`` carries the key and the nonce only; a step      |
|                                  | derived differently at the press (the window gone,    |
|                                  | another window bound) is not run. The job is keyed by |
|                                  | the row: one action on the row at a time              |
+----------------------------------+-------------------------------------------------------+
| The result                       | Screen 5's sheet, its deed "Open in Terminal", and a  |
|                                  | line in the row's Recent; a refusal (the window not   |
|                                  | in an invariant- tmux session any more, Terminal's    |
|                                  | Automation prompt refused) is the command's own line  |
|                                  | under "Why". Audited in the actions log, as every     |
|                                  | action is                                             |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS`` and the step table: "Open in Terminal…",
"Open it in Terminal?", "Open in Terminal".

Owed on a phone: opening a running tmux session from the home-screen app and
seeing the Terminal window on the Mac.

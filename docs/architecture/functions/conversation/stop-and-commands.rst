Stop a turn, and slash commands
===============================

The interrupt (:need:`DEC_ADR_029_D34` to D36): a paired device stops a
running turn from the Conversation's Stop, which the oracle types into the
window's Terminal tab as Esc. Slash commands (:need:`DEC_ADR_029_D37` to D39,
ADR-029 ruling 15): a message opening with ``/`` is typed as a message,
except a command that opens a menu when given no arguments, which is refused
at the tap. The screen and its words are :doc:`oracle-panel.md
</architecture/oracle-panel>`'s "As built for ADR-029 increment 4".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 4)                    | Never does                |
+================================+=======================================+===========================+
| ``talk``                       | the ``interrupt`` kind: offered while | Queue an interrupt; type  |
|                                | a turn runs with no prompt open, held | it into an ended turn, an |
|                                | for Undo, then the fresh check, one   | open prompt or text left  |
|                                | look, the key and the transcript's    | on the line; import       |
|                                | receipt (``Fingerprint.asking``); a   | ``hosts/``                |
|                                | message's receipt from the window's   |                           |
|                                | evidence where no hook answered;      |                           |
|                                | ``TalkHost.pid``                      |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | the talk nonce whenever send or Stop  | Take a stop with text     |
|                                | is offered; ``kind: interrupt`` on    |                           |
|                                | ``POST /api/talk``                    |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``, ``webpage``         | Stop beside Send, alone when send is  | Touch the draft           |
|                                | off; a stop's card and line; the      |                           |
|                                | words                                 |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | ``interrupt`` (the ``escape`` key),   | Import the oracle; read a |
|                                | ``receipt`` (``first_after``: the     | line it cannot read as    |
|                                | person's next entry, Claude Code's    | evidence                  |
|                                | interrupt marker its digest, a        |                           |
|                                | command's echo, the new session after |                           |
|                                | ``/clear``, the process ending for    |                           |
|                                | ``/exit``); ``MENU_COMMANDS``;        |                           |
|                                | ``command_text``, a command as the    |                           |
|                                | person's turn                         |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_launch``   | ``TerminalTyper.key`` and             | Type a key it does not    |
|                                | ``TERMINAL_KEY_SCRIPT``: Esc as       | name; put a key's bytes   |
|                                | ``ESC [ 27 u``, built in the script   | in an argument            |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Conversation, a turn running)
       participant Web as web
       participant Talk as talk.Talker
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       Page->>Web: GET /api/session: offered.interrupt, nonce (bound to the running turn)
       Page->>Web: POST /api/talk {row, nonce, kind: interrupt}
       Web->>Talk: post: spend the nonce, refuse an ended turn or an open prompt, hold
       Web-->>Page: 202: "Stop", "Sending… · Undo" for 5 s
       Talk->>Talk: due: typed at once, never queued
       Talk->>Talk: take locks/type-TTY.lock; fresh scan: same window, process, terminal, the same turn running, no prompt
       Talk->>Host: quiet(host): one look, the input line must be empty
       Talk->>Host: interrupt(host): the escape key, ESC [27u, into the tab found by its tty
       Talk->>Host: receipt(host, interrupt, since): the person's next entry in the transcript
       Talk->>Talk: Claude Code's interrupt marker: Delivered; a prompt or nothing in 5 s: Not confirmed and one alert

**When it is offered and typed.** While the turn runs in a Terminal tab
where Claude runs, with no question or permission prompt open; it stays when
the session cannot be read. It is typed at the end of the Undo window, never
queued and with no wait for quiet, after the fresh scan finds the same turn
still running and one look finds Claude's input line empty
(:need:`DEC_ADR_029_D35`). The key is Esc as Claude Code reads it, ``ESC [
27 u``, since Terminal ends everything it types with a Return
(:need:`DEC_ADR_029_D34`).

**The receipt.** No hook fires for an interrupt, so the evidence is the
transcript's first entry of the person's after the key: Claude Code's
"[Request interrupted by user]" marker is "Delivered", anything else or
nothing within 5 seconds "Not confirmed", with one alert
(:need:`DEC_ADR_029_D36`). What is written is the audit lines, of the kind
``interrupt`` with length 0; nothing else.

**Slash commands.** A message opening with ``/`` is typed as any message
(:need:`DEC_ADR_029_D37`). One that Claude Code opens a menu for when given
no arguments, on the host layer's list with the version it was seen on, is
refused at the tap, "This command opens a menu — use it on the Mac." (ADR-029
ruling 15). A custom command or skill fires ``UserPromptSubmit`` and is
confirmed by the hook's receipt; a built-in fires none, and while no hook
has answered the oracle asks the host for the window's evidence: the
command's echo, ``/compact``'s plain entry, the echo in the new session the
same process runs after ``/clear``, or the process ending after ``/exit``
(:need:`DEC_ADR_029_D38`). In the conversation a command is the person's
turn, ``/name args``, and its output is not shown (:need:`DEC_ADR_029_D39`).

As built for ADR-029 increment 4: Stop and slash commands
---------------------------------------------------------

Screen 9's Stop (:need:`DEC_ADR_029_D35`, :need:`DEC_ADR_029_D36`) and slash
commands sent from the composer (:need:`DEC_ADR_029_D37` to D39), from this
page's tokens and components. The answers and the confirm sheet for a
permission are increments 5 and 6. The server side is :doc:`oracle.md
</architecture/oracle>`, "Shipped: stopping a turn and slash commands".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| 5 · Stop                         | A 44 px round secondary button               |
|                                  | (``surface-button``, a filled square icon in |
|                                  | ``text``, labelled "Stop") in the composer   |
|                                  | row between the text area and Send, while    |
|                                  | the server offers it: a turn runs in a       |
|                                  | Terminal tab where Claude runs, with no      |
|                                  | question or permission prompt open           |
+----------------------------------+----------------------------------------------+
| Stop alone                       | Where send is off and Stop is offered (a     |
|                                  | session the page cannot read, ruling 11),    |
|                                  | the composer shows Stop alone, with no text  |
|                                  | area and no Send                             |
+----------------------------------+----------------------------------------------+
| A tap                            | One tap, no sheet; the draft in the text     |
|                                  | area stays as it is. The stop shows after    |
|                                  | the turns as a "You" quiet card reading      |
|                                  | "Stop" with a send's state line: "Sending… · |
|                                  | Undo" for 5 s, then "Sent · checking",       |
|                                  | "Delivered" (its line alone) or "Not         |
|                                  | confirmed — check the session on the Mac".   |
|                                  | Undo removes it and leaves the draft alone   |
+----------------------------------+----------------------------------------------+
| Refused                          | "Not sent: ``<reason>``" as for a send, at   |
|                                  | the tap above the text area, or on the       |
|                                  | stop's card: "Claude's turn had already      |
|                                  | ended.", "Claude is waiting on a prompt —    |
|                                  | answer it on the Mac.", "Someone is typing   |
|                                  | on the Mac.", "The session changed since you |
|                                  | looked." with what changed                   |
+----------------------------------+----------------------------------------------+
| After it                         | The turns show Claude Code's own "[Request   |
|                                  | interrupted by user]" as the person's turn,  |
|                                  | as written in the transcript                 |
+----------------------------------+----------------------------------------------+
| A slash command                  | Typed in the composer and sent as a message: |
|                                  | the same card, Undo and state lines. A       |
|                                  | command that opens a menu when given no      |
|                                  | arguments is refused at the tap, "Not sent:  |
|                                  | This command opens a menu — use it on the    |
|                                  | Mac.", and stays in the text area            |
+----------------------------------+----------------------------------------------+
| A command in the turns           | A command, from the phone or the Mac, shows  |
|                                  | as the person's turn, ``/name args``; its    |
|                                  | output is not shown                          |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Stop", "Claude's turn had already ended.",
"Claude is waiting on a prompt — answer it on the Mac." and "This command
opens a menu — use it on the Mac."; "Slash commands are sent from the Mac for
now." is gone.

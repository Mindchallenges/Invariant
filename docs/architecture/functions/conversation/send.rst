Send to a window
================

The oracle's second power beside the confirmed action
(:need:`DEC_ADR_029_D1`): a paired device sends a live Claude window a
message, which the oracle types into its Terminal tab. Messages only; the
interrupt, slash commands and the answers are increments 4 to 6. The screen
and its words are :doc:`oracle-panel.md </architecture/oracle-panel>`'s "As
built for ADR-029 increment 3".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 3)                    | Never does                |
+================================+=======================================+===========================+
| ``talk``                       | ``Talker``: the one-tap nonce, the    | Import ``hosts/``; keep   |
|                                | Undo hold, the ``Fingerprint`` and    | the text past its typing; |
|                                | its check, readiness, the ring, the   | retry a send; type while  |
|                                | delivery loop, the quiet wait, the    | Claude waits on a prompt; |
|                                | receipt; ``typist`` (the per-tab file | log the text              |
|                                | lock); ``read_attention``;            |                           |
|                                | ``RecordingTalk``                     |                           |
|                                | (:need:`DEC_ADR_029_D25` to D33)      |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | ``POST /api/talk``,                   | Take a talk post from     |
|                                | ``/api/talk/cancel``; ``/api/session``| another origin, or a body |
|                                | adds what is offered, this device's   | past 32 KiB               |
|                                | sends and the nonce; ``boot`` on      |                           |
|                                | ``/api/state``                        |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``, ``webpage``         | "Reply…" on a card waiting for input; | Render the text as markup |
|                                | the composer, a send's line, Undo and |                           |
|                                | Cancel, the off lines; the words      |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``attention``                  | ``received: {kind, hash, at}``,       | Hold the text             |
|                                | written with the turn a prompt starts |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``chainstep``                  | the chain's nudge under the same      | Nudge a tab another       |
|                                | typist lock                           | typist holds              |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | ``quiet`` (Claude Code's input box),  | Import the oracle; read a |
|                                | ``deliver``, ``digest``               | box it does not know as   |
|                                | (``prompt_digest``), ``refuses``      | anything but              |
|                                | (``MODE_PREFIXES``)                   | ``Unreadable``            |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_launch``   | ``TerminalReader``, the tab's visible | Put text or a tty inside  |
|                                | text; ``run_tab_script``, shared with | a script                  |
|                                | the typer and the closer              |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code``          | the prompt signal's ``received``      | Pass the prompt's text on |
|                                | digest                                |                           |
+--------------------------------+---------------------------------------+---------------------------+
| CLI                            | ``_oracle_talker`` (the audit log,    | Decide anything ``talk``  |
|                                | the lock, the alert, the device       | decides                   |
|                                | check); ``_apply_signal`` records the |                           |
|                                | receipt                               |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Conversation)
       participant Web as web
       participant Talk as talk.Talker
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       participant Hook as invariant hook (UserPromptSubmit)
       Page->>Web: GET /api/session?row=K: turns, offered, sends, nonce (bound to the fingerprint)
       Page->>Web: POST /api/talk {row, nonce, kind: message, text}
       Web->>Talk: post: spend the nonce, refuse what is not a message, hold
       Talk->>Talk: talk-held (no record, no send: 503)
       Web-->>Page: 202, the send: "Sending… · Undo" for 5 s
       Note over Talk: Undo in the window: cancelled, nothing typed
       Talk->>Talk: each second: due, or queued while the turn runs (ring of 8 per window, 64 in all)
       loop until quiet 3 s, refused when busy 60 s
           Talk->>Host: quiet(host): the input box's digest, empty or not
       end
       Talk->>Talk: take locks/type-TTY.lock
       Talk->>Talk: fresh scan: same window, process, terminal; ready (and the same turn, for a send read while ready)
       Talk->>Host: deliver(host, text): typed into the tab found by its tty
       Talk->>Talk: half a second, then release the lock
       Hook->>Hook: attention received {kind, hash, at}
       Talk->>Talk: received, new and within 5 s, with the digest: Delivered; else Not confirmed and one alert
       Page->>Web: GET /api/session again: the send's state

.. mermaid::

   stateDiagram-v2
       [*] --> held: one tap (refused at the tap: not a message, a mode, no tab)
       held --> cancelled: Undo
       held --> queued: the turn still runs, or the window has a send under way
       held --> due: the window ended, Claude waits for input
       queued --> due: the turn ended (one send per turn end)
       queued --> cancelled: Cancel
       queued --> dropped: the ring overflowed, the device was unpaired, or the server restarted
       due --> queued: the fresh scan finds the turn running
       due --> refused: busy past 60 s, the window changed, no tab, shell only, unreadable
       due --> typed: typed into the tab
       typed --> delivered: a new receipt carries the digest
       typed --> not_confirmed: no receipt in 5 s, or another hash (one alert)
       delivered --> [*]
       not_confirmed --> [*]
       refused --> [*]
       cancelled --> [*]
       dropped --> [*]

**The routes.** ``POST /api/talk`` takes ``{row, nonce, kind, text}`` as JSON
or a form, behind the token, from the page's own origin (``Origin`` naming
this server, ``Sec-Fetch-Site`` same-origin where sent), with a body of at
most 32 KiB, which only the talk routes take. It answers 202 with the send,
409 with one reason for a refusal, 403 for a nonce that is unknown, spent,
expired or another device's or row's, and 503 when the ``talk-held`` line
cannot be written. ``POST /api/talk/cancel`` takes ``{id}`` from the device
that sent it. ``GET /api/session`` gains ``offered`` (``send``, ``why``
``gone``, ``unreadable``, ``no_tab`` or ``no_claude``, and ``running``),
``sends`` (this device's to the row: ``id``, ``state``, ``reason``,
``what``, ``at``, ``length``, never the text), ``boot`` and ``nonce``, a new
one on every read while a send is offered (:need:`DEC_ADR_029_D32`).

**What may be sent.** A message of text and line breaks, at most 8000
characters. One opening with ``!``, ``#`` or ``&`` is a command to Claude
Code and is refused (:need:`DEC_ADR_029_D26`); one opening with ``/`` is a
slash command, typed since increment 4 unless it opens a menu (below). A window with no tty, in another terminal, or
whose tab holds only a shell, is not typed into.

**What a tab answered is remembered** for the window's process and turns sending off
(:need:`DEC_ADR_029_D29`). That no Claude runs in it holds only until something newer is known
(:need:`DEC_ADR_045_I15B`): Claude Code's own status says it is at work or asks, or the
window's record has a turn or a wait that began later. A prompt that could not be read
when an answer was due turns answering off until then, not for good.

**When it is typed.** Only while Claude waits for input
(:need:`DEC_ADR_029_D28`), after its input box has been unchanged and empty
for 3 seconds (:need:`DEC_ADR_029_D29`; a suggestion Claude Code wrote there is
nobody's text, :need:`DEC_ADR_029_B248`), and after a fresh scan finds the
same window, process and terminal. A send read while Claude waited must also
find the same waiting identity; one read mid-turn, or queued, waits for the
turn to end. The typist's lock, ``locks/type-<tty>.lock`` in the oracle
home, is held for the fresh scan, the typing and half a second after; the
chain's nudge takes it too.

**The receipt.** The hook path records ``received`` on the sidecar for every
prompt: the SHA-256 of the prompt, normalised (:need:`DEC_ADR_029_D27`). A
new one within 5 seconds carrying the message's digest is "Delivered";
anything else is "Not confirmed", with one alert through the watcher's
notifier (Mac banner and push) naming the project and the session, which opens
that conversation in the app (:need:`DEC_ADR_045_I15B`). Nothing is ever typed
twice.

**What is written.** The talk audit lines in ``web/actions.log`` (``event``,
``send``, ``device``, ``device_name``, ``row``, ``host``, ``kind``,
``length``, ``hash`` of the text as typed, and a refusal's ``reason`` and
``what``), never the text; and ``received`` on the sidecar, written by the
hook. The server holds a send's text in memory until it is typed or gone; a
restart drops every waiting send, and the page shows it dropped from the
boot id.

**The seams.** ``_oracle_talk`` now types, so the suite installs
``oracle/talk.RecordingTalk`` for every test; ``_oracle_talker`` builds the
``Talker`` with the audit log, the typist's lock, the notifier and the device
store. The delivery loop is a thread of the web server that starts with the
first tap (:need:`DEC_ADR_029_D33`).

As built for ADR-029 increment 3: sending
-----------------------------------------

Screen 9's composer and a send's states, and the waiting card's "Reply…"
(:need:`DEC_ADR_029_D2`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D30`,
:need:`DEC_ADR_029_D31`), from this page's tokens and components; Stop, the
answers and the confirm sheet for a permission are increments 4 to 6 and are
not drawn. The server side is :doc:`oracle.md </architecture/oracle>`,
"Shipped: sending to a window".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting for       | A primary button, "Reply…", before Details,  |
| input, **Reply…**                | where the page sends and the row has a live  |
|                                  | window it reads; it opens the Conversation   |
|                                  | with the composer focused. A card waiting on |
|                                  | a question or a permission keeps ADR-009     |
|                                  | D8's card ("Answer…" is increment 5's)       |
+----------------------------------+----------------------------------------------+
| 5 · The composer                 | Fixed above the bottom safe area on          |
|                                  | ``surface-sheet`` (radius 18 at the top),    |
|                                  | outside the screen the 2-second read         |
|                                  | redraws, so the draft is never taken: a text |
|                                  | area (16 px, radius 22, ``surface-inset``,   |
|                                  | 44 px tall, growing to five lines) and a 44  |
|                                  | px round primary Send button (an up arrow,   |
|                                  | labelled "Send"). Its placeholder is         |
|                                  | "Message Claude", or "Message Claude — sent  |
|                                  | when this turn ends" while a turn runs. The  |
|                                  | turns keep 96 px clear above it, and "New    |
|                                  | messages" floats above it                    |
+----------------------------------+----------------------------------------------+
| A refusal at the tap             | "Not sent: ``<reason>``", 13 px in           |
|                                  | ``accent-problem`` above the text area; the  |
|                                  | text stays in it                             |
+----------------------------------+----------------------------------------------+
| A send                           | After the turns, a "You" quiet card with the |
|                                  | text the page holds and its state line under |
|                                  | it: 13 px, ``text-secondary``, ``working``   |
|                                  | or ``problem`` by its tone, and its one      |
|                                  | action as a link button with a 44 px hit     |
|                                  | area after a "·": Undo while held, Cancel    |
|                                  | while queued. Undo gives the text back to an |
|                                  | empty composer. The wait for quiet and the   |
|                                  | typing read "Sending…" with no action. A     |
|                                  | delivered send shows its line alone, as its  |
|                                  | turn arrives above                           |
+----------------------------------+----------------------------------------------+
| Off                              | In the composer's place, 14 px               |
|                                  | ``text-secondary`` under the turns: "Send    |
|                                  | from here works for Terminal windows only."  |
|                                  | or "Claude is not running in this window."   |
|                                  | A session the page cannot read, or a gone    |
|                                  | window, shows its card (increment 2) and no  |
|                                  | composer                                     |
+----------------------------------+----------------------------------------------+
| Restarted                        | A send of this page the server under a new   |
|                                  | boot does not list reads "Dropped, not       |
|                                  | delivered: the oracle restarted"             |
+----------------------------------+----------------------------------------------+
| In the background                | After 60 s hidden the sends' texts go with   |
|                                  | every other session text; their lines stay.  |
|                                  | The draft stays in the composer              |
+----------------------------------+----------------------------------------------+

A send's lines are the state table below (screen 9), with "Not sent:" worded
by its reason ("The session changed since you looked." followed by what
changed: "A new turn began.", "Claude restarted in it.", "It moved to another
terminal.", "It is another Claude window now."). The labels join
``panel.WORDS``: "Reply…", "Message Claude", "Message Claude — sent when
this turn ends", "Send", "Undo", each state's line, each reason, and the
alert's "A message from the phone was not confirmed".

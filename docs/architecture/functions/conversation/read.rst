Read a window's conversation
============================

IDEA_029's Read half (:need:`DEC_ADR_009_D17`, :need:`DEC_ADR_029_D11`'s
excerpt). Each live Claude window's last message reaches its card, its row on
the Leftovers screen and its detail, on a paired device only; the screens and
words are :doc:`oracle-panel.md </architecture/oracle-panel>`'s "As built for
ADR-029 increment 1".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 1)                    | Never does                |
+================================+=======================================+===========================+
| ``talk`` (new)                 | ``SessionTalk`` with ``conversation`` | Import ``hosts/``; write  |
|                                | only, ``TalkHost``, the shapes it     | a session's text          |
|                                | reads, ``last_message``               | anywhere                  |
|                                | (:need:`DEC_ADR_029_D14`)             |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | ``excerpts``: on ``/api/state``, once | Read for an unpaired      |
|                                | the token verifies, each live window  | request; put the text in  |
|                                | read through the injected seam, one   | the ``assess`` document   |
|                                | failure costing only its own window   |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``                      | ``excerpt_hosts``, which window each  | Read a transcript; word   |
|                                | row's text is read from; the card's,  | the text                  |
|                                | row's and detail's excerpt and fold   |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``webpage``                    | the inset blocks, "Show all"; the     | Render the text as markup |
|                                | text set with ``textContent``         |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | ``ClaudeCodeTalk.conversation``: the  | Import the oracle; write  |
| (new)                          | transcript read, fail closed, capped, | anything; read a shape it |
|                                | kept in memory per transcript         | does not know as anything |
|                                | (:need:`DEC_ADR_029_D15` to D17)      | but ``Unreadable``        |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_telemetry``| ``scan_tail`` and ``parse_timestamp``,| Stop at a shape it does   |
|                                | public now for the talk reader        | not know (its own readers |
|                                |                                       | skip)                     |
+--------------------------------+---------------------------------------+---------------------------+
| CLI                            | ``_oracle_talk``, handed to           | Decide anything ``talk``  |
|                                | ``WebApp`` by ``oracle web``          | decides                   |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (paired)
       participant Web as web
       participant Panel as panel
       participant Talk as talk.last_message
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       Page->>Web: GET /api/state (token checked first)
       Web->>Web: load: the assess document (snapshot or scan)
       Web->>Panel: excerpt_hosts(document): row key to live window
       loop each live window
           Web->>Host: conversation(TalkHost(id))
           Host->>Host: <id>.jsonl under the Claude home, read back at most 2 MiB, stop at an unknown shape
           Host-->>Web: entries (oldest first), unreadable or none
           Web->>Talk: last_message: Claude's newest text, the prompt before it
       end
       Web->>Panel: view(document, excerpts)
       Web-->>Page: {document (no text), view (cards, rows, details with the text)}, no-store

**Which windows.** ``panel.excerpt_hosts`` names, for each ``session`` and
``host`` row, its current window (else its first) while its liveness is
``True``; a gone window, one of unknown liveness, a worktree row and an error
row are not read. The reader finds ``<host id>.jsonl`` under any directory of
the Claude home's ``projects/``, so a window BUG_040 files under the wrong
project still shows its own text (:need:`DEC_ADR_029_D17`).

**What is read.** The newest entries with text, read backwards from the end
of the transcript under the tail reader's rules (the open last line left out,
at most 2 MiB): at most 512 KiB of text, each entry cut at 20 000
characters, ending once 40 entries and Claude's newest text are held. Since
increment 2 Claude's tool calls are entries too, one line each, and the read
goes on past a run of them to Claude's text (:need:`DEC_ADR_029_D19`).
Claude Code's own ``user`` entries, tool results, a subagent's entries,
bookkeeping and entries without text are skipped; any other shape stops the
read, and only what is newer stands (:need:`DEC_ADR_029_D15`,
:need:`DEC_ADR_029_D16`). ``last_message`` takes Claude's newest text and the
newest prompt before it (:need:`DEC_ADR_029_D14`).

**What is kept.** Nothing on disk, nothing in the document: the
``assess`` document, so the watcher's snapshot, ``oracle list`` and the TUI,
never carry it, and the response is ``no-store`` like every other. The reader
keeps each read in memory against the transcript's size and modification
time, for at most 64 transcripts, so a quiet window is not read again on the
next refresh. The page drops the text after 60 seconds in the background, as
built with increment 2 (below, :need:`DEC_ADR_029_D24`).

**The seam** is ``_oracle_talk``, read-only in this increment like
``_oracle_cache``: a test that serves the state from the app ``oracle web``
built replaces it with a recorder. The suite-wide recorder ADR-029 D4 names
comes with ``deliver``, in increment 3.

Shipped: a window's conversation (ADR-029 increment 2)
------------------------------------------------------

The live conversation view (:need:`DEC_ADR_029_D11`'s second bullet,
:need:`DEC_ADR_009_D17`). A paired device opens a live window's recent
conversation from its session's detail and watches it as it grows. Reading
only: nothing is sent, offered or answered, and no talk nonce is issued. The
screen and its words are :doc:`oracle-panel.md </architecture/oracle-panel>`'s
"As built for ADR-029 increment 2".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 2)                    | Never does                |
+================================+=======================================+===========================+
| ``talk``                       | ``turns`` (the newest 40, capped      | Import ``hosts/``; write  |
|                                | again, a stop among them said),       | a session's text          |
|                                | ``read_turns`` (a read that raises is | anywhere; offer anything  |
|                                | unreadable), ``cursor``, ``offered``  | in this increment         |
|                                | (:need:`DEC_ADR_029_D21`,             |                           |
|                                | :need:`DEC_ADR_029_D22`)              |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | ``GET /api/session``: the token first,| Read a window that is not |
|                                | the row's live window read through    | live; serve more than     |
|                                | the seam, ``unchanged`` on the same   | 512 KiB                   |
|                                | cursor, the oldest turns dropped to   |                           |
|                                | 512 KiB                               |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``                      | ``conversation_head`` (kicker, title, | Read a transcript; word   |
|                                | chips); a detail's ``conversation``   | the text                  |
|                                | (:need:`DEC_ADR_029_D23`); the words  |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``webpage``                    | the Conversation screen, its 2-second | Render the text as        |
|                                | read, the bottom and the pill, the    | markup; keep any session  |
|                                | 60-second background drop of every    | text past a minute in the |
|                                | text (:need:`DEC_ADR_029_D24`)        | background                |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | each tool call as one line            | Import the oracle; word a |
|                                | (``tool_line``,                       | tool call it cannot read  |
|                                | :need:`DEC_ADR_029_D20`); the read    | (it is ``Unreadable``)    |
|                                | that goes on to Claude's newest text  |                           |
|                                | (:need:`DEC_ADR_029_D19`)             |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Conversation, open and visible)
       participant Web as web
       participant Panel as panel
       participant Talk as talk
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       Page->>Web: GET /api/session?row=K[&after=C] (token checked first)
       Web->>Web: load: the assess document (snapshot or scan)
       Web->>Panel: conversation_head(document, K), excerpt_hosts(document)
       alt no such row
           Web-->>Page: 404
       else the row's window is not live
           Web-->>Page: live false, no turns, offered why gone
       else a live window
           Web->>Talk: read_turns(talk, TalkHost(id))
           Talk->>Host: conversation(TalkHost(id))
           Host-->>Talk: entries with tool lines (kept in memory per transcript), unreadable or none
           Talk-->>Web: the newest 40, capped, unreadable when the stop is among them
           Web->>Web: drop the oldest turns to 512 KiB, the cursor of what is served
           Web-->>Page: head, turns, unreadable, offered (all off, why), cursor, or unchanged when it equals C
       end
       Note over Page: again 2 s after each answer, and hidden 60 s every text is dropped

**The route.** ``GET /api/session?row=<key>[&after=<cursor>]``, behind the
token as every route is, checked before anything is read; an unpaired request
gets "not paired" and reads no transcript. It loads the document as
``/api/state`` does and reads only the row's live window, the one
``panel.excerpt_hosts`` names for the excerpt. The answer is ``no-store``,
at most 512 KiB as encoded, and holds ``row``, ``head`` (kicker, title,
chips), ``live``, ``turns`` (each ``role`` ``user``, ``assistant`` or
``tool``, ``text``, ``at``, ``cut``), ``unreadable``, ``offered`` (send,
answer and interrupt off, with ``why`` ``reading_only``, ``unreadable`` or
``gone``) and ``cursor``. Given the cursor of the same read as ``after``, it
is ``unchanged: true`` with no turns and no text (:need:`DEC_ADR_029_D21`).
A row the document does not have is 404; a load that fails is 503.

**Fail closed.** A stop the host met among the newest 40 is ``unreadable``,
and the page shows "Can't read this session here — use the Mac." above the
newer turns; a read that raises is unreadable with no turns; a window no
longer live reads nothing (:need:`DEC_ADR_029_D22`).

**What is kept.** As for the excerpt: nothing on disk, nothing in the
``assess`` document, the watcher's snapshot, ``oracle list`` or the TUI,
nothing in a log, a notification or a push. The server holds only the
request's read and the reader's in-memory tail; the page holds the last
answer while the screen is open and drops it, with every other text, after a
minute in the background (:need:`DEC_ADR_029_D24`).

As built for ADR-029 increment 1: a window's last message
---------------------------------------------------------

IDEA_029's Read half (:need:`DEC_ADR_009_D17`, :need:`DEC_ADR_029_D11`). A
live Claude window's last message is drawn on its card, its row on the
Leftovers screen and its detail, from this page's tokens and components with
no new screen. The server side is :doc:`oracle.md </architecture/oracle>`,
"Shipped: a window's last message".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Full card (Needs you, Problems)  | Under the chips and before the note, an      |
|                                  | inset block (``surface-inset``, radius 14,   |
|                                  | padding 12 × 14, 4 px gap) holding the label |
|                                  | "Claude" (13 px semibold ``text-tertiary``)  |
|                                  | over Claude's last text in 15 px             |
|                                  | ``text-secondary``, at most three lines, cut |
|                                  | with an ellipsis (``-webkit-line-clamp:      |
|                                  | 3``). The card carries at most the text's    |
|                                  | first 600 characters                         |
+----------------------------------+----------------------------------------------+
| Compact card (Working, Idle)     | One line of the text under its phase line,   |
|                                  | 13 px ``text-tertiary``, cut with an         |
|                                  | ellipsis                                     |
+----------------------------------+----------------------------------------------+
| Leftovers, a window's row        | The compact card's one line, under the row's |
|                                  | state line (:need:`DEC_ADR_029_D18`): the    |
|                                  | person reads it to decide on Close…          |
+----------------------------------+----------------------------------------------+
| Session detail, **Last message** | A section after "What is going on": its      |
|                                  | section label, then the prompt Claude's text |
|                                  | answers under "You" when the read has it,    |
|                                  | then the text under "Claude", each in its    |
|                                  | own inset block. Past 1200 characters the    |
|                                  | text shows its first 1200 and an ellipsis,   |
|                                  | and a "Show all" link button (44 px) opens   |
|                                  | the rest in place; it stays open across      |
|                                  | refreshes until the person leaves the        |
|                                  | detail. "Open conversation" ends it since    |
|                                  | increment 2 (below)                          |
+----------------------------------+----------------------------------------------+
| Text                             | The session's own, set with ``textContent``, |
|                                  | never markup: a ``<script>`` or a markdown   |
|                                  | link shows as its characters. Its line       |
|                                  | breaks are kept (``pre-wrap``), and a word   |
|                                  | too long for the line breaks rather than     |
|                                  | pushing the screen sideways, unlike the      |
|                                  | panel's own words. It is not a label, so it  |
|                                  | is outside the wording table (ADR-029 D11)   |
+----------------------------------+----------------------------------------------+
| None                             | A row with no text from Claude, a gone       |
|                                  | window, or a read that stopped at a shape    |
|                                  | the host does not know draws no block and no |
|                                  | placeholder                                  |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Claude", "You", "Last message" and "Show
all". The page drops the text after 60 seconds in the background, as built
with increment 2 (below).

As built for ADR-029 increment 2: the Conversation
--------------------------------------------------

Screen 9's reading parts (:need:`DEC_ADR_029_D11`, :need:`DEC_ADR_009_D17`),
from this page's tokens and components; the composer, Stop, the answers and a
send's states are increments 3 to 6 and are not drawn. The server side is
:doc:`oracle.md </architecture/oracle>`, "Shipped: a window's conversation".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Session detail, **Open           | A 48 px secondary button, full width, ending |
| conversation**                   | the Last message section; with no last       |
|                                  | message it stands alone in the same place.   |
|                                  | Drawn when the server reads conversations    |
|                                  | and the row has a live window                |
|                                  | (:need:`DEC_ADR_029_D23`). A leftover        |
|                                  | window's row has no detail, so no way in     |
+----------------------------------+----------------------------------------------+
| 1 · Top                          | The freshness line (the page's own, as on    |
|                                  | every screen), then the back link "‹         |
|                                  | ``<title>``", 44 px, back to the detail      |
+----------------------------------+----------------------------------------------+
| 2 · Head                         | The kicker "``<project>`` · Conversation"    |
|                                  | (uppercase), the title (22 px bold), the     |
|                                  | state chips with their ages, as the detail's |
+----------------------------------+----------------------------------------------+
| 3 · The turns                    | Oldest first, newest at the bottom, 12 px    |
|                                  | apart. The person's turn a quiet card        |
|                                  | (``surface-quiet``, ``border``) under "You", |
|                                  | Claude's a card (``surface-card``) under     |
|                                  | "Claude", each label 13 px semibold          |
|                                  | ``text-tertiary`` over the text in 15 px,    |
|                                  | line breaks kept, a long word broken. A tool |
|                                  | call is one line of 13 px monospace in       |
|                                  | ``text-tertiary``, no card, in a single-line |
|                                  | scroller ("Ran git status"). A text cut at   |
|                                  | the cap ends with "Cut here: the rest is on  |
|                                  | the Mac" (13 px ``text-tertiary``). A live   |
|                                  | window with no turns yet shows none, and no  |
|                                  | placeholder                                  |
+----------------------------------+----------------------------------------------+
| Bottom and "New messages"        | It opens scrolled to the bottom and stays    |
|                                  | there as turns arrive while the view is      |
|                                  | within 48 px of it. Scrolled up, a changed   |
|                                  | read leaves the scroll alone and floats the  |
|                                  | pill "New messages" at the foot (44 px,      |
|                                  | radius 22, ``surface-button``, 15 px         |
|                                  | semibold in ``link``, 24 px above the bottom |
|                                  | safe area): a tap scrolls down and puts it   |
|                                  | away, as scrolling to the bottom does        |
+----------------------------------+----------------------------------------------+
| Refresh                          | Asked when the screen opens and 2 s after    |
|                                  | each answer, with the last cursor, only      |
|                                  | while it is open and the page visible; at    |
|                                  | once when the page is seen again. An         |
|                                  | unchanged read redraws nothing new; a failed |
|                                  | one keeps what is shown and waits twice as   |
|                                  | long each time, up to 60 s                   |
|                                  | (:need:`DEC_ADR_029_D24`)                    |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this session here  |
|                                  | — use the Mac.", at the top of the turns, in |
|                                  | place of anything older; the newer turns     |
|                                  | stand under it (:need:`DEC_ADR_029_D22`)     |
+----------------------------------+----------------------------------------------+
| Off: gone                        | A quiet card, "The Claude window is gone.",  |
|                                  | in place of the turns                        |
+----------------------------------+----------------------------------------------+
| In the background                | Hidden for 60 s, the page clears every       |
|                                  | session text it holds, the overview's        |
|                                  | excerpts with the conversation, from the     |
|                                  | screen and from memory; coming back shows    |
|                                  | "Reading again…" (14 px ``text-secondary``)  |
|                                  | until the next read                          |
+----------------------------------+----------------------------------------------+
| Text                             | Set with ``textContent``, never markup, as   |
|                                  | for the excerpt                              |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Open conversation", "Conversation", "New
messages", "Cut here: the rest is on the Mac", "Reading again…", "Can't read
this session here — use the Mac." and "The Claude window is gone.".

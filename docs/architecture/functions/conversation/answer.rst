Answer a question
=================

A paired device answers the question a live Claude window waits on
(:need:`DEC_ADR_029_D8`, :need:`DEC_ADR_029_D40` to D46): a choice, several
for a multi-select, "Other" with its text, and several questions in one
send. The Needs you card waiting on a question offers "Answer…"
(:need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D45`). Permission prompts are
increment 6's. The screen and its words are :doc:`oracle-panel.md
</architecture/oracle-panel>`'s "As built for ADR-029 increment 5".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 5)                    | Never does                |
+================================+=======================================+===========================+
| ``talk``                       | the ``question`` kind:                | Import ``hosts/``; queue  |
|                                | ``read_question``, ``pending_view``,  | an answer; type one into  |
|                                | ``picks`` (each question's choices by | a question that changed;  |
|                                | index and an "Other"), the nonce      | log a label or an "Other" |
|                                | bound to the question read, the       | text                      |
|                                | fresh check and read before the host  |                           |
|                                | types, the receipt; ``offered``'s     |                           |
|                                | ``answer``; ``Look.shows``            |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | ``pending`` on ``/api/session`` and   | Read a question for an    |
|                                | in its cursor; ``answers`` on         | unpaired request; put it  |
|                                | ``POST /api/talk``; ``prompts`` on    | in the ``assess``         |
|                                | ``/api/state``, each waiting          | document                  |
|                                | question's read for its card          |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``, ``webpage``         | "Answer…" and the card's note; the    | Render the question as    |
|                                | question block, its toggles, "Other…" | markup                    |
|                                | and "Send answer"; the words          |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``attention``                  | ``received`` of the kind ``question`` | Hold the answers          |
|                                | with the write that clears            |                           |
|                                | ``waiting``                           |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | ``pending`` (``read_pending``,        | Import the oracle; type a |
|                                | ``question_call``),                   | step the tab did not      |
|                                | ``question_screen``, ``answer`` (one  | follow from; read a call  |
|                                | step a script, the tab read after     | or a view it does not     |
|                                | each), ``answer_digest``,             | know as anything but      |
|                                | ``answer_receipt``,                   | ``Unreadable``            |
|                                | ``answered_after``                    |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_launch``   | ``TerminalTyper.keys`` and            | Put a move's bytes or the |
|                                | ``TERMINAL_KEYS_SCRIPT``: arrow keys  | text inside a script      |
|                                | (``MOVE_KEYS``) and a text, one       |                           |
|                                | ``do script``                         |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code``, CLI     | ``PostToolUse`` of                    | Pass the answers on       |
|                                | ``AskUserQuestion`` carries the       |                           |
|                                | answers' digest; ``_apply_signal``    |                           |
|                                | records it                            |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Conversation, a question waiting)
       participant Web as web
       participant Talk as talk.Talker
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       participant Hook as invariant hook (PostToolUse)
       Page->>Web: GET /api/session?row=K
       Web->>Host: pending(host): the open AskUserQuestion call in the transcript
       Web-->>Page: turns, pending (the question's words), offered.answer, nonce (bound to the question)
       Page->>Web: POST /api/talk {row, nonce, kind: question, answers: [{choices, other}]}
       Web->>Talk: post: spend the nonce, check the indexes against the read, hold
       Web-->>Page: 202: the "You" card, "Sending… · Undo" for 5 s
       Talk->>Talk: due: never queued
       loop until untouched and unchanged 3 s, refused when busy 60 s
           Talk->>Host: quiet(host): shows question, nothing chosen
       end
       Talk->>Talk: take locks/type-TTY.lock; fresh scan: same window, process, terminal, the same question since
       Talk->>Host: pending(host) again: the same call, the same words
       Talk->>Host: answer(host, question, picks)
       loop each step
           Host->>Host: one do script: arrow keys, "Other" text, Terminal's Return
           Host->>Host: read the tab until it shows the step's effect, else stop
       end
       Hook->>Hook: attention received {kind: question, hash, at}
       Talk->>Talk: the answers' digest, new and within 5 s: Delivered; else Not confirmed and one alert

**When it is offered and typed.** While the attention record says a question
waits, in a Terminal tab where Claude runs, when the session and the question
both read (:need:`DEC_ADR_029_D44`). An answer is held for its Undo window,
never queued, typed after the question on the tab has been untouched and
unchanged for 3 seconds, and only if the fresh scan finds the same question
waiting and a fresh read the same call; otherwise "Claude is no longer
waiting on that question.".

**What may be sent.** One entry per question, its choices by index and an
optional "Other" of one line; a single-select question takes one answer, a
multi-select one at least one. The indexes are checked against the question
the read served with the nonce (:need:`DEC_ADR_029_D42`).

**The keys** (:need:`DEC_ADR_029_D40`). Each step is one Terminal script of
arrow keys and, for "Other", its text, whose own Return picks, ticks, moves
on or submits, as Claude Code 2.1.330 was seen to take them; the tab is read
after every step and typing stops at one it did not follow.

**The receipt** (:need:`DEC_ADR_029_D43`). ``PostToolUse`` of
``AskUserQuestion`` records the hash of the call's id and its answers on the
sidecar, ``received`` of the kind ``question``; while none has come, the
transcript's tool result for the call is the window's evidence. What is
written is the audit lines, with each question's choice indexes (``choice``)
and never a label, and the receipt's hash.

**On the cards.** ``/api/state`` reads each waiting question: its first line
is the card's note and the page offers "Answer…"; one that cannot be read
says so (:need:`DEC_ADR_029_D45`).

As built for ADR-029 increment 5: answering a question
------------------------------------------------------

Screen 9's question block and the waiting card's "Answer…"
(:need:`DEC_ADR_029_D8`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D45`,
:need:`DEC_ADR_029_D46`), from this page's tokens and components. A
permission prompt's block and its confirm sheet are increment 6. The server
side is :doc:`oracle.md </architecture/oracle>`, "Shipped: answering a
question".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting on a      | A primary button, "Answer…", before Details, |
| question, **Answer…**            | where the page answers, the row has a live   |
|                                  | window and the server read its question; it  |
|                                  | opens the Conversation at the question. The  |
|                                  | card's note is the question's first line     |
|                                  | (the session's text, at most 200 characters, |
|                                  | set as text). A question that cannot be read |
|                                  | keeps ADR-009 D8's card, its note "Can't     |
|                                  | read this prompt here — use the Mac."        |
+----------------------------------+----------------------------------------------+
| 4 · What Claude is waiting on    | After the turns and the sends, a card on     |
|                                  | ``tile-needs`` (16 px between questions):    |
|                                  | each question's text in 17 px semibold, then |
|                                  | one 48 px secondary button per choice, full  |
|                                  | width, its label over its description (13 px |
|                                  | ``text-secondary``) when it has one          |
+----------------------------------+----------------------------------------------+
| A lone single-select question    | A tap on a choice sends it at once (one tap, |
|                                  | Undo). "Other…", a 48 px secondary button,   |
|                                  | opens a one-line 16 px field and a 48 px     |
|                                  | primary "Send"                               |
+----------------------------------+----------------------------------------------+
| Several questions, or a          | Each choice is a toggle (``aria-pressed``,   |
| multi-select                     | ``accent-primary`` when on): one per         |
|                                  | single-select question, any number for a     |
|                                  | multi-select. "Other…" opens the question's  |
|                                  | field. One 48 px primary "Send answer" ends  |
|                                  | the block, enabled once every question has   |
|                                  | an answer, and sends them together           |
+----------------------------------+----------------------------------------------+
| While it is chosen               | The block keeps the choices and the "Other"  |
|                                  | text across the 2-second reads; a read waits |
|                                  | while the person types in "Other". A new     |
|                                  | question starts afresh                       |
+----------------------------------+----------------------------------------------+
| A send                           | The block goes, and the answer shows as a    |
|                                  | "You" quiet card with the chosen labels (one |
|                                  | line per question) and a send's state line,  |
|                                  | as a message's; Undo brings the block back   |
|                                  | as it was                                    |
+----------------------------------+----------------------------------------------+
| Refused                          | "Not sent: ``<reason>``", 13 px in           |
|                                  | ``accent-problem`` at the foot of the block, |
|                                  | or on the answer's card: "Claude is no       |
|                                  | longer waiting on that question.", "Someone  |
|                                  | is typing on the Mac.", "The session changed |
|                                  | since you looked." with what changed         |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this question here |
|                                  | — use the Mac.", in the block's place        |
+----------------------------------+----------------------------------------------+
| Text                             | Every question, label, description and       |
|                                  | "Other" set with ``textContent``, never      |
|                                  | markup. "Chat about this" is not offered     |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Answer…", "Send answer", "Other…", "Your
answer", "Can't read this question here — use the Mac.", "Can't read this
prompt here — use the Mac.", "Claude is no longer waiting on that question."
and "That answer does not fit the question."; the waiting sentences are
those of "States" above.

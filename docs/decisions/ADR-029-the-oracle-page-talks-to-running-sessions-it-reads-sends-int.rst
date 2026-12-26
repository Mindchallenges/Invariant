.. _adr-029:

ADR-029 — The oracle page talks to running sessions: it reads, sends, interrupts and answers prompts
====================================================================================================

.. dec:: The oracle page talks to running sessions: it reads, sends, interrupts and answers prompts
   :id: DEC_ADR_029
   :status: accepted
   :amends: DEC_ADR_007, DEC_ADR_008, DEC_ADR_009
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_SCAN, COMP_ORACLE_ATTENTION, COMP_ORACLE_DEVICES, COMP_ORACLE_PHONERULES, COMP_ORACLE_NOTIFY, COMP_ORACLE_TALK, COMP_ORACLE_TALKDRIFT, COMP_ORACLE_WEBSERVICE, COMP_HOSTS_CLAUDE_CODE, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_CLAUDE_CODE_TELEMETRY, COMP_HOSTS_CLAUDE_CODE_TALK, COMP_CMD_ORACLE, COMP_CLI_MAIN

   - **Status:** Accepted, implemented (ruling: user, 2026-11-20).
     The rulings below are the user's: the scope of IDEA_060, settled on
     2026-11-19, and the answers to its open questions, given on 2026-11-20.
     The user approved the plan on 2026-11-20, with the numbers it names (a
     card's three lines, the "Show all" fold past 1200 characters, the 2 MiB
     walk-back, the 20 000-character entry cap and the rest), and its
     increments were queued that day. Increment 1, the last-message excerpt
     (D11's first bullet, ADR-009 D17), is built, with D14 to D18 recording
     how; increment 2, the live conversation view (D11's second bullet), is
     built, with D19 to D24 recording how; increment 3, sending a message
     (D1 to D7, and the Needs you row's "Reply…" of D10), is built, with D25
     to D33 recording how; increment 4, the interrupt (Stop) and slash
     commands sent as messages, is built, with D34 to D39 recording how and
     ruling 15 the user's answer on commands that open a menu; increment 5,
     answering a question (D8, and the Needs you row's "Answer…" of D10), is
     built, with D40 to D46 recording how; increment 6, answering a
     permission prompt through the confirm sheet and the phone-rule list
     (D9, the permission row's "Answer…" of D10, and D12's listing on
     revoke), is built, with D47 to D56 recording how and ruling 16 the
     user's answer on choices that last for the session; and increment 7,
     Claude Code drift in ``doctor`` (D11's last bullet), is built, with D57
     to D59 recording how. All seven increments are built.
   - **Date:** 2026-11-20
   - **Supersedes:** nothing. It amends three accepted records, each in the
     decision that says otherwise, and says so there (D1 to D3, D5, and D10
     to D12):

     - ADR-007 D18, "the oracle never answers a prompt", and ADR-009 D8, "a
       row waiting on a permission prompt has no run button … this panel
       never answers prompts". A paired device may now type into a live
       Claude window and answer what it waits on (D1, D7, D8).
     - ADR-009 D2, the attention groups. The user named it; IDEA_060 labels
       it "every action is confirmed first", which is not what D2 says. D2
       is the grouping of the first screen. What changes in it is the Needs
       you rows that wait on a prompt: they now carry an answer (D10). The
       confirm-first rule lives in ADR-007 D18, ADR-009 D1 and D6 and
       ADR-008 D8 to D10, and ADR-027 ruling 14 used the same "D2" label for
       it. This record amends those decisions where one tap with Undo departs
       from them (D2), and amends D2 for what it does say.
     - ADR-009 D3, whose rule that nothing on the default view carries a
       path or an engine name cannot hold for a session's own text (D11), and
       ADR-009 D16, whose bound on a stolen token said "the oracle answers
       none" (D12).
     - ADR-008 D9 (the client names only a row), D10 (the nonce), and D13
       (the audit line), for the talk path's own forms of each (D2, D5).
     - ADR-007 D5, the attention sidecar's fields, which gain the receipt's
       hash (D3).

     It also writes ADR-009 D17, the transcript decision IDEA_029 reserved
     there (:need:`DEC_ADR_009_D17`), and leaves ADR-027 D28's chain nudge as
     it is, sharing only the typist's lock with it (D6).

Context
-------

The user drives Claude sessions from the phone through Claude Code's Remote
Control, which needs a claude.ai login on the device. Without that login
there is no way to read or answer a running session from the phone. The
oracle's page (ADR-008, ADR-009) shows each session's state and never its
conversation, and it has no route into a session on purpose: ADR-007 D18 and
ADR-009 D8 say the oracle never answers a prompt, and ADR-008 D8 says no
route can reach one. The only text the oracle has ever typed into a session
is the chain's one "continue" for a stalled chained session (ADR-027 D28),
through ``TerminalTyper`` in ``hosts/claude_code_launch``.

On 2026-11-19 the user asked for the page to "communicate with the running
sessions, basically similar to what I can do with Claude Code remote control,
but just over the web", and settled its scope with IDEA_060 the same day.
IDEA_060 takes in IDEA_029's Read half (a session's last message on its card
and detail, and the transcript decision ADR-009 reserved as D17) as its
first increment; IDEA_029 keeps its Hand-off half.

Typing into a terminal is the oracle's riskiest power yet: a keystroke can
reach the wrong tab, answer a prompt that changed, or collide with the
person typing on the Mac. IDEA_060 asked that a misdelivered keystroke be
impossible or detectable, not just unlikely, and that a read the oracle
cannot interpret show nothing rather than something wrong. The user answered
those questions on 2026-11-20 (rulings 9 to 14).

Rulings
-------

Settled with the user on 2026-11-19 (IDEA_060):

.. _adr-029-ruling-1:

**Ruling 1 — why.** No dependence on claude.ai at all. The oracle page is
the main remote route, so it covers what Remote Control is used for, not
only the times Remote Control is unavailable.

.. _adr-029-ruling-2:

**Ruling 2 — reading.** Opening a session shows a live conversation view:
the recent turns (the user's messages and Claude's text replies), tool calls
as one-line summaries, newest at the bottom, refreshing on its own. Cards
show only a last-message excerpt. IDEA_029's Read half, the excerpt and its
transcript decision, is the first increment.

.. _adr-029-ruling-3:

**Ruling 3 — sending.** To any live Claude window the oracle sees:
invariant sessions and orphan windows alike. When Claude waits for input,
the message is delivered at once. Mid-turn, the oracle queues it and
delivers it when the turn ends. A tab where only a shell runs is always
refused.

.. _adr-029-ruling-4:

**Ruling 4 — also in v1.** Interrupting Claude mid-turn (the Esc key), and
slash commands sent as messages (for example ``/compact``). Out of v1:
expanding a tool call's input and output, launching new sessions without
Remote Control, and attachments.

.. _adr-029-ruling-5:

**Ruling 5 — answering.** Both interactive questions (multiple choice,
including the free-text "Other") and permission prompts, with every choice
the prompt offers, "allow always" included. This reverses "This panel never
answers prompts".

.. _adr-029-ruling-6:

**Ruling 6 — confirmation.** Free messages and question answers send on one
tap, with a few seconds of Undo before delivery. A permission answer always
goes through a confirm sheet that names the exact choice and the session.

.. _adr-029-ruling-7:

**Ruling 7 — privacy and record.** The conversation is shown as it is, to
paired devices only, as plain text. The oracle stores none of it beyond the
live read. The audit log records each send's device, session, time, length
and hash, never the text.

.. _adr-029-ruling-8:

**Ruling 8 — priority.** Tier 1, high: built right after IDEA_057's
increment 4 (ADR-027), which has shipped.

Answered by the user on 2026-11-20:

.. _adr-029-ruling-9:

**Ruling 9 — misdelivery and a stale answer: fingerprint and receipt.**
Each send, answer and interrupt is bound to the host id, the pid, the
process start token, the tty and the waiting record's identity (its kind
and since). A fresh read just before typing refuses on any difference.
After typing, the next hook (prompt submitted, prompt answered) must arrive
carrying the matching hash within a few seconds; otherwise the send shows
"not confirmed" and alerts the user. Never an automatic retry, which would
risk double delivery.

.. _adr-029-ruling-10:

**Ruling 10 — typing on the Mac: hold, then refuse.** A due send waits until
the tab has been quiet for a few seconds. If it stays busy past about a
minute, it is refused with "Someone is typing on the Mac", and nothing is
typed.

.. _adr-029-ruling-11:

**Ruling 11 — Claude Code's transcript and prompt UI drift: fail closed per
session.** The host layer recognises the shapes it knows. Anything it cannot
read shows "Can't read this session here — use the Mac"; send and answer are
off for that session, and interrupt stays. ``doctor`` flags the drift with
the Claude Code version. Never show something wrong.

.. _adr-029-ruling-12:

**Ruling 12 — "allow always" from the phone: revocation plus a phone-rule
list.** Every "allow always" given from the phone is recorded (device,
session, rule) and listed on the page and in the CLI, each removable. The
confirm sheet for an allow-always names the exact rule it adds. Device
revocation stays the main control.

.. _adr-029-ruling-13:

**Ruling 13 — secrets in the shown conversation.** No masking, and no
storage anywhere: served with ``no-store`` so the browser keeps no copy,
never put in a web push payload or a notification, dropped from the page
after it has been in the background for a while. The server holds only the
live read.

.. _adr-029-ruling-14:

**Ruling 14 — the mid-turn queue.** Memory only, in a bounded ring buffer,
so heavy traffic cannot grow memory without bound. A server restart drops
the queued sends, and the page shows each as "dropped, not delivered". The
conversation itself is pulled on demand from the host's transcript whenever
the user opens a session or reloads, and never retained.

Answered by the user on 2026-11-20, during increment 4:

.. _adr-029-ruling-15:

**Ruling 15 — a slash command that opens a menu: refused at the tap.** A
slash command Claude Code opens a menu for when it is given no arguments is
refused at the tap with "This command opens a menu — use it on the Mac." The
list of such commands lives in the host layer with the Claude Code version it
was seen on. Every other slash command is typed. Its receipt is the
transcript's echo or the plain entry; ``/clear`` is confirmed by the new
session in the same process, and ``/exit`` by the process ending.

Answered by the user on 2026-11-27, during increment 6:

.. _adr-029-ruling-16:

**Ruling 16 — a choice that lasts for the session: offered, audited, not
listed.** A permission prompt's choices that widen what the running window
allows until it ends, saving nothing (switching to auto mode, accepting edits
for this session, allowing reads during this session), are offered from the
phone like every other choice, through the confirm sheet that names them.
Each answer is an audit line with its kind; none is a phone rule, since
nothing is kept to remove.

Decisions recorded
------------------

- :need:`D1 <DEC_ADR_029_D1>`: Typing into a live Claude window is a second power beside the confirmed action
- :need:`D2 <DEC_ADR_029_D2>`: One tap with Undo for messages, answers to questions and interrupts; a confirm sheet for permission answers
- :need:`D3 <DEC_ADR_029_D3>`: A fingerprint checked just before typing, and a receipt the next hook must carry
- :need:`D4 <DEC_ADR_029_D4>`: The oracle defines the talk seams; Claude Code's reading and typing live in the host layer
- :need:`D5 <DEC_ADR_029_D5>`: Talk routes beside the action routes, and audit lines without the text
- :need:`D6 <DEC_ADR_029_D6>`: Hold while the Mac is in use, then refuse; one typist per tab
- :need:`D7 <DEC_ADR_029_D7>`: Mid-turn sends wait in a bounded ring in memory and go out one per turn end
- :need:`D8 <DEC_ADR_029_D8>`: A question is answered by its choice; "Other" is a message to the question
- :need:`D9 <DEC_ADR_029_D9>`: A permission answer names its choice on a sheet; every allow-always from the phone is listed and removable
- :need:`D10 <DEC_ADR_029_D10>`: The Needs you rows that wait on a prompt carry their answer
- :need:`D11 <DEC_ADR_029_D11>`: The conversation and the excerpt: read on demand, capped, plain text, never stored; fail closed
- :need:`D12 <DEC_ADR_029_D12>`: What a stolen paired token can now do
- :need:`D13 <DEC_ADR_029_D13>`: The talk path ships in seven increments, the read first
- :need:`D14 <DEC_ADR_029_D14>`: The last message is Claude's newest text and the prompt it answers
- :need:`D15 <DEC_ADR_029_D15>`: A user entry Claude Code wrote itself is not the person's prompt
- :need:`D16 <DEC_ADR_029_D16>`: The read stops at the first shape it does not know, and keeps only what is newer
- :need:`D17 <DEC_ADR_029_D17>`: A window's transcript is found by its host id, and an unchanged one is not read again
- :need:`D18 <DEC_ADR_029_D18>`: Where the excerpt is drawn: full and compact cards, a leftover window's row, and the detail
- :need:`D19 <DEC_ADR_029_D19>`: One host read serves the excerpt and the conversation; the screen shows the newest 40
- :need:`D20 <DEC_ADR_029_D20>`: A tool call's one line: a verb per Claude Code tool, "Used <name>" for the rest
- :need:`D21 <DEC_ADR_029_D21>`: ``after`` names what was served; the same read answers "unchanged"
- :need:`D22 <DEC_ADR_029_D22>`: A stop shows its notice above the newer turns; a gone window says so in their place
- :need:`D23 <DEC_ADR_029_D23>`: "Open conversation" on every detail whose window the page reads
- :need:`D24 <DEC_ADR_029_D24>`: The screen asks every 2 s while it is open and seen, keeps to the bottom, and drops every text after a minute away
- :need:`D25 <DEC_ADR_029_D25>`: The seam grows four methods for a message; the oracle reads the receipt itself
- :need:`D26 <DEC_ADR_029_D26>`: A message is text and line breaks; one that would switch Claude's input mode is refused at the tap
- :need:`D27 <DEC_ADR_029_D27>`: The receipt is the prompt's normalised hash, new since the typing, within five seconds
- :need:`D28 <DEC_ADR_029_D28>`: A message is typed only while Claude waits for input; a turn's end is read from the record, the fresh scan decides
- :need:`D29 <DEC_ADR_029_D29>`: Quiet is Claude Code's input box, unchanged and empty; the lock is taken after it
- :need:`D30 <DEC_ADR_029_D30>`: The page keeps its draft, its sends' text and their states, and nothing after a minute away
- :need:`D31 <DEC_ADR_029_D31>`: "Reply…" is increment 3's: a Needs you card waiting for input opens the composer
- :need:`D32 <DEC_ADR_029_D32>`: The ring holds at the tap too; a revoked device's waiting sends are dropped at the next beat
- :need:`D33 <DEC_ADR_029_D33>`: The suite's talk seam types nothing; the delivery loop starts with the first tap
- :need:`D34 <DEC_ADR_029_D34>`: The interrupt is Esc in the form Claude Code reads it, typed as a named key
- :need:`D35 <DEC_ADR_029_D35>`: Stop types only into the running turn the person saw, with no prompt open and an empty input line
- :need:`D36 <DEC_ADR_029_D36>`: The interrupt's receipt is the transcript's next entry of the person's; the seam grows interrupt and receipt
- :need:`D37 <DEC_ADR_029_D37>`: Slash commands are messages; one that opens a menu is refused at the tap
- :need:`D38 <DEC_ADR_029_D38>`: A command's receipt: the hook where one fires, else the window's evidence, followed past /clear and /exit
- :need:`D39 <DEC_ADR_029_D39>`: A command reads in the conversation as the person's turn, its output not shown
- :need:`D40 <DEC_ADR_029_D40>`: A question is answered by arrow keys and Terminal's own Return, one step a script, the tab read after each
- :need:`D41 <DEC_ADR_029_D41>`: ``pending`` reads the open call from the transcript; the tab must show that question, nothing chosen
- :need:`D42 <DEC_ADR_029_D42>`: An answer names choices by index and an optional one-line "Other"; audited by index
- :need:`D43 <DEC_ADR_029_D43>`: The answer's receipt is the PostToolUse of AskUserQuestion; the transcript's result is the window's evidence
- :need:`D44 <DEC_ADR_029_D44>`: An answer is due at the end of its Undo, never queued, typed only while the same question waits
- :need:`D45 <DEC_ADR_029_D45>`: "Answer…" is built for a question in increment 5; a permission row keeps its card until increment 6
- :need:`D46 <DEC_ADR_029_D46>`: The page's question block: choices as 48 px buttons, one tap for a lone single-select, toggles and Send answer otherwise
- :need:`D47 <DEC_ADR_029_D47>`: A permission prompt is answered by arrow keys and Terminal's own Return, in one step, the tab read until it closes
- :need:`D48 <DEC_ADR_029_D48>`: Every choice is offered, named by what it does: once, always, for this session, or deny
- :need:`D49 <DEC_ADR_029_D49>`: ``pending`` reads a permission prompt from the tab, tied to the transcript's open tool call by what it asks
- :need:`D50 <DEC_ADR_029_D50>`: A permission choice opens a confirm sheet whose nonce binds the choice; the answer is due at once
- :need:`D51 <DEC_ADR_029_D51>`: A permission answer is never queued, waits for the prompt to sit untouched, and is typed only while the same prompt waits
- :need:`D52 <DEC_ADR_029_D52>`: The answer's receipt is the window's evidence: the call's result in the transcript, or Claude Code's own status
- :need:`D53 <DEC_ADR_029_D53>`: An always is confirmed by the one rule that appeared in the project's Claude settings, and recorded
- :need:`D54 <DEC_ADR_029_D54>`: The phone-rule list is ``oracle/phonerules``, removed through the host layer, listed on revoke
- :need:`D55 <DEC_ADR_029_D55>`: The page: "Answer…" on a permission card, the prompt's block, and the Phone rules row and screen
- :need:`D56 <DEC_ADR_029_D56>`: Each input kind is a strategy the Talker dispatches to
- :need:`D57 <DEC_ADR_029_D57>`: What the page could not read is noted in memory, by a decorator on the seam
- :need:`D58 <DEC_ADR_029_D58>`: ``oracle/web.json`` carries what the page could not read, written on a change
- :need:`D59 <DEC_ADR_029_D59>`: ``doctor``'s ``oracle talk`` row warns, naming each Claude Code version and what it could not read

.. toctree::
   :maxdepth: 1

   ADR-029/D1
   ADR-029/D15
   ADR-029/D35
   ADR-029/D51
   ADR-029/B248

Increments
----------

+-----+------------------------------------------------------------+-------------+
| Inc | Builds                                                     | Waits for   |
+=====+============================================================+=============+
| 1   | IDEA_029's Read half: the last-message excerpt on cards    | this        |
|     | and in the detail, read by the web server, never in the    | record's    |
|     | ``assess`` document (ADR-009 D17, D11's excerpt). The      | approval;   |
|     | ``SessionTalk`` seam with ``conversation`` only, and       | **built**   |
|     | ``hosts/claude_code_talk``'s transcript reader, fail       | (D14 to     |
|     | closed.                                                    | D18)        |
+-----+------------------------------------------------------------+-------------+
| 2   | The live conversation view: ``GET /api/session``, the      | 1;          |
|     | Conversation screen, its 2-second refresh, the drop after  | **built**   |
|     | the page is in the background (D11, ADR-009 D17).          | (D19 to     |
|     | Reading only.                                              | D24)        |
+-----+------------------------------------------------------------+-------------+
| 3   | Send: the composer, Undo held on the server, the talk      | 2;          |
|     | nonce, the fingerprint and the receipt (``received`` on    | **built**   |
|     | the sidecar), "not confirmed" and its alert, quiet and the | (D25 to     |
|     | one-minute refusal, the typist's lock, the mid-turn ring,  | D33)        |
|     | the shell-only refusal, the audit lines (D1 to D7); the    |             |
|     | Needs you row's "Reply…" (D10, D31).                       |             |
+-----+------------------------------------------------------------+-------------+
| 4   | Interrupt and slash commands: the Esc key and the receipts | 3;          |
|     | for inputs that fire no hook (D2, D3); a command that      | **built**   |
|     | opens a menu refused at the tap (ruling 15).               | (D34 to     |
|     |                                                            | D39)        |
+-----+------------------------------------------------------------+-------------+
| 5   | Question answers: ``pending`` for a question, the choices, | 3;          |
|     | multi-select and "Other"; the Needs you row's "Answer…"    | **built**   |
|     | (D8, D10).                                                 | (D40 to     |
|     |                                                            | D46)        |
+-----+------------------------------------------------------------+-------------+
| 6   | Permission answers: ``pending`` for a prompt, the confirm  | 5;          |
|     | sheet, the allow-always receipt, ``web/phone-rules.json``, | **built**   |
|     | the Phone rules screen, ``oracle web rules`` and its       | (D47 to     |
|     | removal, revoke's listing (D9, D10, D12).                  | D56)        |
+-----+------------------------------------------------------------+-------------+
| 7   | Drift in ``doctor``: the ``oracle talk`` row with the      | 3;          |
|     | Claude Code version and what could not be read (D11).      | **built**   |
|     |                                                            | (D57 to     |
|     |                                                            | D59)        |
+-----+------------------------------------------------------------+-------------+

Consequences
------------

- The oracle types into running sessions at a phone's request, for the first
  time beyond the chain's one "continue". Its second power is session input,
  next to confirmed actions, with its own routes, fingerprint, receipt and
  audit lines.
- The page carries the sessions' own text for the first time. It is the
  most sensitive thing the oracle serves, and it is never written anywhere by
  the oracle: not on the Mac, not in the browser, not in a push.
- A misdelivered keystroke is prevented by the fingerprint and the quiet
  wait, and detected by the receipt; a send that cannot be confirmed is said,
  never retried.
- Claude Code's internals are read in one host module, by named shapes. A
  Claude Code update that changes them turns send and answer off for the
  affected sessions until the module learns the new shape; the person sees
  why on the page and in ``doctor``.
- A lost phone is a bigger loss than before (D12). Revocation ends it, and
  the phone-rule list shows what it changed.
- Remote Control stays usable beside the page: an input from either arrives
  as the user's turn, and the fingerprint refuses a page input that a Remote
  Control input overtook.

Alternatives rejected
---------------------

- **Drive Claude Code through a programmatic interface instead of the tab.**
  A session the user started in Terminal has no such interface open; the
  oracle would have to own every session's process, which ADR-007's
  read-only scan and the user's own windows rule out.
- **Mask secrets in the conversation.** The user chose no masking
  (ruling 13). The exposure is bounded by pairing and by keeping nothing.
- **Keep the conversation in the snapshot** so the page reads it without a
  transcript read per request. It would put the sessions' text on disk in
  the oracle home (ruling 13).
- **Keep the mid-turn queue on disk** to survive a restart. The user chose
  memory only (ruling 14); a queued send outliving its context could arrive
  in a turn it no longer fits.
- **A per-send approval on the Mac, or a second factor for permission
  answers.** It would defeat the remote route; the user chose revocation and
  the phone-rule list (ruling 12).

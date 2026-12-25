Answer a permission prompt
==========================

A paired device answers the permission prompt a live Claude window waits on,
with any choice the prompt offers, each through a confirm sheet that names
it (:need:`DEC_ADR_029_D9`, :need:`DEC_ADR_029_D47` to D55, ADR-029 rulings
5, 6 and 12). Every "always allow" given this way is on the phone-rule list,
on the page and in ``invariant oracle web rules``, each removable; revoking
a device lists its rules. The Needs you card waiting on a permission prompt
offers "Answer…" (:need:`DEC_ADR_029_D10`). The screens and words are
:doc:`oracle-panel.md </architecture/oracle-panel>`'s "As built for ADR-029
increment 6".

+--------------------------------+---------------------------------------+---------------------------+
| Module                         | Owns (increment 6)                    | Never does                |
+================================+=======================================+===========================+
| ``talk``                       | ``INPUTS``, one strategy per input    | Import ``hosts/``; branch |
|                                | kind (D56); the ``permission`` kind:  | on an input's kind; queue |
|                                | ``read_prompt``, the prompt's view    | or retry an answer; type  |
|                                | and card line, ``offered``'s answer   | one into a prompt that    |
|                                | for it, the confirm nonce bound to    | changed; log a label or a |
|                                | the choice (``Talker.confirm``), no   | rule                      |
|                                | hold, the fresh check and read, the   |                           |
|                                | window's receipt, an always's rule    |                           |
|                                | found by the settings' diff           |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``phonerules`` (new)           | ``web/phone-rules.json``: add, list,  | Import ``hosts/``; edit a |
|                                | a device's rules, remove through the  | settings file itself;     |
|                                | injected ``remove_rule``; the page's  | log a rule's text         |
|                                | removal nonce                         |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``web``                        | ``GET /api/talk/confirm``, ``choice`` | Read anything for an      |
|                                | on ``POST /api/talk``; ``GET          | unpaired request; take a  |
|                                | /api/rules``, ``POST                  | removal from another      |
|                                | /api/rules/remove``; ``prompts``      | origin                    |
|                                | reads a waiting permission prompt for |                           |
|                                | its card; the view's phone-rule count |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``panel``, ``webpage``         | "Answer…" and the note on a           | Render the prompt or a    |
|                                | permission card; the prompt's block,  | rule as markup            |
|                                | the confirm sheet, the Phone rules    |                           |
|                                | row and screen and its removal sheet; |                           |
|                                | the words                             |                           |
+--------------------------------+---------------------------------------+---------------------------+
| ``hosts/claude_code_talk``     | ``permission_screen`` (the prompt in  | Import the oracle; name a |
|                                | the tab), ``PERMISSION_CHOICES``,     | choice it does not know;  |
|                                | ``open_calls`` and                    | read a subagent's prompt; |
|                                | ``permission_prompt``, the keys       | write a settings file but |
|                                | (``answer_permission``),              | to remove a phone rule    |
|                                | ``permission_digest``, the receipt    |                           |
|                                | (``permission_after``, Claude Code's  |                           |
|                                | status), ``rules`` and                |                           |
|                                | ``remove_rule``                       |                           |
+--------------------------------+---------------------------------------+---------------------------+
| CLI                            | ``_oracle_talker`` hands ``talk`` the | Decide anything ``talk``  |
|                                | phone-rule book; ``oracle web rules`` | decides                   |
|                                | and ``rules remove``; ``revoke``'s    |                           |
|                                | listing                               |                           |
+--------------------------------+---------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Page as Phone (Conversation, a permission prompt waiting)
       participant Web as web
       participant Talk as talk.Talker
       participant Host as SessionTalk (ClaudeCodeTalk, injected)
       participant Rules as phonerules
       Page->>Web: GET /api/session?row=K
       Web->>Host: pending(host): the open tool call in the transcript, the prompt in the tab
       Web-->>Page: turns, pending (tool, what it asks, each choice and its kind), offered.answer
       Page->>Web: GET /api/talk/confirm?row=K&choice=N
       Web->>Host: pending(host) again, fresh
       Web-->>Page: the sheet's words, a confirm nonce bound to device, row, choice and prompt (120 s)
       Page->>Web: POST /api/talk {row, nonce, kind: permission, choice: N}
       Web->>Talk: post: spend the nonce, the same choice, no Undo
       Talk->>Talk: due at the next beat, never queued
       loop until unchanged 3 s with the highlight on the first choice, refused when busy 60 s
           Talk->>Host: quiet(host): shows permission
       end
       Talk->>Talk: take locks/type-TTY.lock; fresh scan: same window, process, terminal, the same permission since
       Talk->>Host: pending(host): the same call, the same choices
       Talk->>Host: rules(host): an always's settings before
       Talk->>Host: answer_permission(host, prompt, N): arrow keys and Return, read until it closes
       Talk->>Host: receipt(host, permission, since): the call's result, or Claude Code's status busy
       Talk->>Talk: the call's id and verdict: Delivered; else Not confirmed and one alert
       Talk->>Host: rules(host) after, for an always: the one rule that appeared
       Talk->>Rules: add {device, project, session, host, rule, settings, at}

**When it is offered and typed.** While the attention record says a
permission prompt waits, in a Terminal tab where Claude runs, when the
session and the prompt both read (:need:`DEC_ADR_029_D51`). A choice opens a
confirm sheet; its deed posts the answer, which is due at once with no Undo,
typed after the prompt on the tab has sat unchanged with its first choice
highlighted for 3 seconds, and only if the fresh scan finds the same prompt
waiting and a fresh read the same call and choices; otherwise "Claude is no
longer waiting on that prompt.".

**What is read** (:need:`DEC_ADR_029_D49`). The window's own open tool call
in its transcript, tied to the prompt drawn at the bottom of its tab by what
it asks; the prompt's choices from the tab, each named once, always, for
this session or deny by its words (:need:`DEC_ADR_029_D48`). A prompt for a
tool the host layer has no field for, a subagent's prompt, or a choice of
words it does not know is unreadable, and the page sends the person to the
Mac. With no open call of the window's own the tab is read all the same: Claude's
input box says that nothing is asked, and a prompt there is a subagent's, so
unreadable (:need:`DEC_ADR_045_I15B`). A transcript that is not found or cannot be
opened, or a tab that cannot be read, says nothing about what is asked, so that is
unreadable too.

**The keys and the receipt** (:need:`DEC_ADR_029_D47`,
:need:`DEC_ADR_029_D52`). One Terminal script of arrow keys whose Return
picks the choice, as Claude Code 2.1.332 was seen to take them; the tab is
read until the prompt closes. No hook fires when a permission is answered,
so the receipt is the window's evidence: the call's result in the transcript
(a deny's at once), or Claude Code's own status moving to busy (an allow's,
while its tool runs).

**An always's rule** (:need:`DEC_ADR_029_D53`). The rules in the window's
project's Claude settings and the Claude home's are read before the keys and
after the receipt: the one rule that appeared, of the call's tool, is added
to ``web/phone-rules.json`` (``phonerules``, :doc:`state_model.md
</architecture/state_model>`). None or several is "Not confirmed", the
several recorded all the same.

**The phone-rule list** (:need:`DEC_ADR_029_D54`). ``invariant oracle web
rules`` lists every entry with its ``rules remove`` line; ``invariant oracle
web rules remove <id>`` and the page's "Remove…" take the rule out of the
settings file through ``SessionTalk.remove_rule`` and drop the entry, or
report it gone. ``invariant oracle web revoke <id>`` prints the device's
rules with their remove lines and removes none.

**Each input is a strategy** (:need:`DEC_ADR_029_D56`, patterns.rst
``gof.strategy``). ``talk.INPUTS`` maps each kind to its strategy
(``MessageInput``, ``InterruptInput``, ``QuestionInput``,
``PermissionInput``): ``prepare`` checks the tap and builds the send or its
refusal, ``attempt`` delivers it, and ``queued`` and ``undo`` say whether it
may wait for a turn's end and whether it can be undone. ``Talker.post``,
``tick``, ``cancel`` and the delivery dispatch through it with no branch on the
kind; the ring, the hold, the audit lines and the receipt stay ``Talker``'s.

**What is written.** The talk audit lines in ``web/actions.log`` with the
choice's index and kind (``choice``, ``choice_kind``), never a label or a
rule; ``rule-removed`` lines for a removal from the page, with the entry's
id and the outcome; ``web/phone-rules.json``; and, through the host, the
removal of a rule from a Claude settings file. Nothing of the prompt is kept.

As built for ADR-029 increment 6: answering a permission prompt
---------------------------------------------------------------

Screen 9's permission block, the sheet "Confirm a permission answer", screen
10 · Phone rules and the waiting card's "Answer…" on a permission prompt
(:need:`DEC_ADR_029_D9`, :need:`DEC_ADR_029_D10`, :need:`DEC_ADR_029_D48`,
:need:`DEC_ADR_029_D50`, :need:`DEC_ADR_029_D54`, :need:`DEC_ADR_029_D55`),
from this page's tokens and components. The server side is :doc:`oracle.md
</architecture/oracle>`, "Shipped: answering a permission prompt".

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs you card waiting on a      | A primary button, "Answer…", before Details, |
| permission, **Answer…**          | where the page answers, the row has a live   |
|                                  | window and the server read its prompt; it    |
|                                  | opens the Conversation at the prompt. The    |
|                                  | card's note is the first line of what the    |
|                                  | prompt asks (the session's text, at most 200 |
|                                  | characters, set as text). A prompt that      |
|                                  | cannot be read keeps ADR-009 D8's card, its  |
|                                  | note "Can't read this prompt here — use the  |
|                                  | Mac."                                        |
+----------------------------------+----------------------------------------------+
| 4 · What Claude is waiting on    | After the turns and the sends, a card on     |
|                                  | ``tile-needs``: "Claude asks to use          |
|                                  | ``<tool>``" in 17 px semibold, what it asks  |
|                                  | in a 13 px monospace inset scroller, then    |
|                                  | one 48 px secondary button per choice, full  |
|                                  | width, in the prompt's order, its words as   |
|                                  | the prompt has them. A tap opens the sheet   |
+----------------------------------+----------------------------------------------+
| The sheet                        | Screen 3's bottom sheet: the title by the    |
|                                  | choice's kind ("Allow Claude to run this     |
|                                  | once?", "Always allow this?", "Allow this    |
|                                  | for this session?", "Deny this?"), "In       |
|                                  | ``<project>`` › ``<title>``.", an inset with |
|                                  | the tool and what it asks in monospace, an   |
|                                  | inset **Your choice** with the choice's      |
|                                  | words, and for an always an inset **Adds     |
|                                  | this rule** (the rule in monospace, "Kept in |
|                                  | this project's Claude settings. Listed under |
|                                  | Phone rules, where you can remove it."), for |
|                                  | a session choice "Lasts until this Claude    |
|                                  | window ends. Nothing is saved." The deed     |
|                                  | ("Allow once", "Always allow", "Allow for    |
|                                  | this session" primary, "Deny" secondary)     |
|                                  | over Cancel, which holds focus, and the      |
|                                  | expiry line. No Copy                         |
+----------------------------------+----------------------------------------------+
| A send                           | The block goes, and the answer shows as a    |
|                                  | "You" quiet card with the choice's words and |
|                                  | a send's state line, as a message's, with no |
|                                  | Undo and no Cancel                           |
+----------------------------------+----------------------------------------------+
| Refused                          | On the sheet, or on the answer's card: "Not  |
|                                  | sent: ``<reason>``": "Claude is no longer    |
|                                  | waiting on that prompt.", "Someone is typing |
|                                  | on the Mac.", "The session changed since you |
|                                  | looked." with what changed                   |
+----------------------------------+----------------------------------------------+
| Off: cannot read                 | A quiet card, "Can't read this prompt here — |
|                                  | use the Mac.", in the block's place          |
+----------------------------------+----------------------------------------------+
| Overview, **Phone rules**        | A 64 px list row in its own section after    |
|                                  | Notifications, "Phone rules" over "N rules   |
|                                  | added from phones", with a chevron; no row   |
|                                  | while there are none                         |
+----------------------------------+----------------------------------------------+
| 10 · Phone rules                 | The back link "‹ Sessions", the title "Phone |
|                                  | rules", "Every 'always allow' given from a   |
|                                  | phone. Rules added at the Mac are not listed |
|                                  | here.", then one 64 px row per rule: the     |
|                                  | rule in 15 px monospace (a scroller) over    |
|                                  | "``<project>`` · from ``<device>`` ·         |
|                                  | ``<date>``", with a "Remove…" pill           |
+----------------------------------+----------------------------------------------+
| Remove…                          | Screen 4's destructive sheet: "Remove this   |
|                                  | rule?", **This deletes** "The rule           |
|                                  | ``<rule>`` from ``<project>``'s Claude       |
|                                  | settings", Cancel first and focused, then    |
|                                  | "Remove rule". Its result says "Removed." or |
|                                  | "It was already gone from the Mac's          |
|                                  | settings." and the row goes; a failure says  |
|                                  | why and the row stays                        |
+----------------------------------+----------------------------------------------+
| Text                             | What the prompt asks, each choice's words    |
|                                  | and each rule set with ``textContent``,      |
|                                  | never markup                                 |
+----------------------------------+----------------------------------------------+

The labels join ``panel.WORDS``: "Claude asks to use {tool}", "Allow Claude
to run this once?", "Always allow this?", "Allow this for this session?",
"Deny this?", "Your choice", "Adds this rule", the two notes above, "Allow
once", "Always allow", "Allow for this session", "Deny", "Phone rules", "N
rules added from phones", the screen's intro, "Remove…", "Remove this
rule?", "Remove rule", the removal's results, "Claude is no longer waiting
on that prompt.", "The Mac could not read this project's Claude settings.",
and the three reasons an always is not confirmed (no rule appeared, several
did, one of another tool did); the waiting sentence for a permission is the
design's, "Claude asked for permission N min ago. Answer it here or on the
Mac." (States above).

Phone rules
-----------

``<oracle home>/web/phone-rules.json`` lists every "always allow" a paired
device gave from the page (ADR-029 ruling 12, :need:`DEC_ADR_029_D9`,
:need:`DEC_ADR_029_D54`): the exact rule Claude Code wrote, found by reading
the window's project's permission settings before and after the answer
(:need:`DEC_ADR_029_D53`), and the file it is in. It lives in ``web/``
beside ``devices.json`` because it is a record: nothing else can say which
rules came from a phone. A rule added at the Mac is never in it.

.. code:: json

   {"version": 1,
    "rules": [{"id": "<8 hex>", "device": "<8 hex>", "device_name": "<--name>",
               "project": "<project.name>", "session": "<the row's subject>",
               "host": "<host session id>", "rule": "Bash(python3 *)",
               "settings": "<project>/.claude/settings.local.json", "at": "<iso>"}]}

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **The phone's, and only the      | An entry is written when an      |
| phone's**                        | always answered from the page    |
|                                  | left a rule in a settings file;  |
|                                  | the same rule in the same file   |
|                                  | again keeps one entry, the       |
|                                  | newest.                          |
+----------------------------------+----------------------------------+
| **Removed through Claude's       | ``oracle web rules remove <id>`` |
| settings first**                 | and the page's "Remove…" take    |
|                                  | the rule out of ``settings`` and |
|                                  | then drop the entry; a rule      |
|                                  | already gone there is reported   |
|                                  | and its entry dropped. Revoking  |
|                                  | a device lists its entries and   |
|                                  | removes none.                    |
+----------------------------------+----------------------------------+
| **Owner-only, locked, refused    | As ``devices.json``: ``web/`` is |
| shapes**                         | ``0700`` and every write's       |
|                                  | temporary file ``0600`` from     |
|                                  | creation; writes hold            |
|                                  | ``locks/phone-rules.lock``; a    |
|                                  | newer ``version`` or a malformed |
|                                  | shape is refused, and unknown    |
|                                  | keys survive.                    |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``at`` is UTC ISO to the second: |
|                                  | ADR-007's D14 exception, never   |
|                                  | committed.                       |
+----------------------------------+----------------------------------+

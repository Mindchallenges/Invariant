The conversation screens
========================

**Built, increments 1 to 7.** ADR-029 (IDEA_060) is accepted (2026-11-20);
the screens below are all built (the "As built" sections above say how), and
its increment 7, ``doctor``'s ``oracle talk`` row (:need:`DEC_ADR_029_D59`),
is built and draws nothing on the page: a session the page cannot read
already shows the cannot-read card here, and ``doctor`` names the shape and
its Claude Code version on the Mac. The
screens are built from this page's tokens and components, with no mockup
round, as ADR-027 ruling 16 did for the chain, and the user reviewed them
with the plan (:need:`DEC_ADR_029_D13`). The server side is :doc:`oracle.md
</architecture/oracle>`, from "Shipped: a window's last message" to
"Shipped: answering a permission prompt". "Inc" below is ADR-029's
increment.

.. mermaid::

   stateDiagram-v2
       Overview --> Detail: tap a card
       Overview --> Conversation: Reply… (inc 3, built), Answer… on a question (inc 5, built) or on a permission (inc 6, built)
       Detail --> Conversation: Open conversation (inc 2, built)
       Conversation --> Conversation: Send and Undo (inc 3, built), Stop (inc 4, built), a question's answer (inc 5, built)
       Conversation --> Confirm: a permission choice (inc 6, built)
       Confirm --> Conversation: Allow or Deny, or Cancel
       Conversation --> Detail: back
       Overview --> PhoneRules: Phone rules row (inc 6, built)
       PhoneRules --> Destructive: Remove…
       Destructive --> PhoneRules: Cancel, or Done after the result
       PhoneRules --> Overview: back

9 · Conversation (inc 2 to 6)
-----------------------------

A view inside the page, like the detail, opened from a session's detail or
from a waiting card's "Answer…" or "Reply…". Items 1 to 3, "In the
background" and the cannot-read card are built (increment 2, "As built for
ADR-029 increment 2" above); item 5 without Stop, "Reply…", a send's states
and "Off, and why" are built (increment 3, "As built for ADR-029 increment
3" above); Stop is built (increment 4, "As built for ADR-029 increment 4"
above); a question's block and "Answer…" are built (increment 5, "As built
for ADR-029 increment 5" above); a permission prompt's block is built
(increment 6, "As built for ADR-029 increment 6" above). Top to bottom:

1. The freshness line, then the back link "‹ ``<title>``" to the detail,
   44 px.
2. The kicker "``<project>`` · Conversation" (uppercase), the title (22 px
   bold) and the state chips.
3. **The turns**, oldest first, newest at the bottom, 12 px apart. The
   user's turn is a quiet card (``surface-quiet``) under the label "You";
   Claude's text a card (``surface-card``) under "Claude"; a tool call one
   line of 13 px monospace in ``text-tertiary`` with no card, in a
   single-line scroller ("Ran ``git status``"). A text cut at the cap ends
   with "Cut here: the rest is on the Mac". The screen opens scrolled to
   the bottom and stays there as turns arrive, unless the person scrolled
   up; then a pill, "New messages", floats above the composer and scrolls
   down.
4. **What Claude is waiting on** (inc 5 and 6, built), the
   last block, with the needs tone (``tile-needs`` ground):

   - A question (built, "As built for ADR-029 increment 5" above): its text
     (17 px semibold), then one 48 px secondary button per choice, full
     width. A multi-select shows its choices as toggles and one primary
     "Send answer". "Other…" opens a 16 px text field and "Send". Several
     questions in one prompt are stacked, and one "Send answer" sends them
     together.
   - A permission prompt (built, "As built for ADR-029 increment 6" above):
     "Claude asks to use ``<tool>``", what it asks in a monospace inset block
     (a scroller), and one 48 px button per choice the prompt offers, in its
     order. Each opens the confirm sheet below.

5. **The composer** (inc 3, built), fixed above the bottom safe area on
   ``surface-sheet``: a text area (16 px, so iOS does not zoom; 44 px tall,
   growing to five lines) and a 44 px round primary Send button. While a
   turn runs, a 44 px round secondary Stop button (a filled square icon,
   inc 4, built) stands beside it, and the placeholder reads "Message Claude
   — sent when this turn ends".

**A send's state** (inc 3, built) shows under its own turn in 13 px, with
the link colour for its one action (a 44 px hit area):

+-----------------------+---------------------------------------------+---------+
| State                 | Line                                        | Tone    |
+=======================+=============================================+=========+
| held (5 s)            | Sending… · Undo                             | idle    |
+-----------------------+---------------------------------------------+---------+
| queued                | Queued: sent when Claude's turn ends ·      | working |
|                       | Cancel                                      |         |
+-----------------------+---------------------------------------------+---------+
| typed, waiting for    | Sent · checking                             | idle    |
| the receipt           |                                             |         |
+-----------------------+---------------------------------------------+---------+
| delivered             | Delivered                                   | idle    |
+-----------------------+---------------------------------------------+---------+
| not confirmed         | Not confirmed — check the session on the    | problem |
|                       | Mac                                         |         |
+-----------------------+---------------------------------------------+---------+
| refused               | Not sent: ``<one plain reason>``            | problem |
+-----------------------+---------------------------------------------+---------+
| dropped               | Dropped, not delivered (the oracle          | problem |
|                       | restarted, or too many were queued)         |         |
+-----------------------+---------------------------------------------+---------+

A held or queued send keeps its text on the page, in memory only, until it
is delivered or gone; a reload forgets it (ADR-009 D17).

**Off, and why** (inc 3, built). Each in place of what it turns off:

- A session the host layer cannot read: one quiet card, "Can't read this
  session here — use the Mac." No composer and no answers; Stop stays while
  a turn runs.
- A window with no Terminal tab (Remote Control, an editor, another
  terminal): the composer is replaced by "Send from here works for Terminal
  windows only." The turns still show.
- A tab where only a shell runs: "Claude is not running in this window."
- **In the background.** Once the page has been hidden for 60 seconds the
  turns are cleared from the screen and from memory; coming back shows
  "Reading again…" until the next read.

Confirm a permission answer (inc 6, built)
------------------------------------------

Screen 3's sheet, over the Conversation:

1. The title, the choice's question: "Allow Claude to run this once?",
   "Always allow this?", "Deny this?", and, for a choice that lasts until the
   window ends (:need:`DEC_ADR_029_D48`), "Allow this for this session?".
   The sentence names the session: "In ``<project>`` › ``<title>``."
2. What it asks: the tool and its input in a monospace inset block.
3. For an allow-always, an inset block **Adds this rule**: the rule as the
   prompt words it in monospace, and "Kept in this project's Claude
   settings. Listed under Phone rules, where you can remove it."
4. The deed button, named for the choice: "Allow once", "Always allow",
   "Allow for this session", "Deny" (primary; Deny secondary), over Cancel,
   which holds focus, and the expiry line. There is no Copy: nothing here
   is a command.

The result returns to the Conversation, where the answer's state shows as a
send's does.

10 · Phone rules (inc 6, built)
-------------------------------

Reached from a 64 px list row after **Notifications** on the overview,
"Phone rules" over "N rules added from phones" (no row while there are
none):

1. The back link "‹ Sessions", the title "Phone rules", and "Every 'always
   allow' given from a phone. Rules added at the Mac are not listed here."
2. One 64 px row per rule: the rule in 15 px monospace (a scroller) over
   "``<project>`` · from ``<device>`` · ``<date>``", with a "Remove…" pill.
3. "Remove…" opens screen 4's destructive sheet: "Remove this rule?", **This
   deletes** "The rule ``<rule>`` from ``<project>``'s Claude settings",
   Cancel first, then "Remove rule". A rule already gone at the Mac is
   reported as gone, and its row goes.

Words
-----

Every fixed string below is built and in ``panel.WORDS``; each increment's
are listed under its "As built" section above.

+----------------------------------+-----------------------------------+
| Where                            | Text                              |
+==================================+===================================+
| Waiting card button (inc 6,      | Answer… (a permission)            |
| built)                           |                                   |
+----------------------------------+-----------------------------------+
| Waiting sentence, replacing the  | Claude asked for permission N min |
| one before it (inc 6, built)     | ago. Answer it here or on the     |
|                                  | Mac.                              |
+----------------------------------+-----------------------------------+
| Permission block (inc 6, built)  | Claude asks to use ``<tool>``     |
+----------------------------------+-----------------------------------+
| Permission sheet                 | Allow Claude to run this once? ·  |
|                                  | Always allow this? · Allow this   |
|                                  | for this session? · Deny this? ·  |
|                                  | Your choice · Adds this rule ·    |
|                                  | Allow once · Always allow · Allow |
|                                  | for this session · Deny           |
+----------------------------------+-----------------------------------+
| Phone rules                      | Phone rules · N rules added from  |
|                                  | phones · Remove this rule? ·      |
|                                  | Remove rule                       |
+----------------------------------+-----------------------------------+

The redesign's rows and screens
===============================

A proposal's card, its fold row and the Chain screen's Proposed rows
(:need:`DEC_ADR_043_I5`), drawn from this page's tokens and components and
the approved mockup's board 1: the card's button grid is the stall card's
two-column grid, the fold row is the 64 px list row with a chevron, and the
rows' pills wrap as a queue row's controls do. Where the build decided what
the design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| The queue's new verb             | ``invariant queue accept Q<n> [--if-queued-at N]``:   |
|                                  | a queued entry of the ``propose`` mode loses its mode |
|                                  | where it stands; nothing else of it changes. Refused, |
|                                  | writing nothing, for an entry that is not queued, not |
|                                  | a proposal, or no longer at the position the confirm  |
|                                  | saw                                                   |
+----------------------------------+-------------------------------------------------------+
| What a proposed entry runs       | Add to queue…: ``queue accept Q<n> --if-queued-at     |
|                                  | <position>``. Start now…: ``oracle chain start        |
|                                  | <project> --entry Q<n>``. Dismiss…: ``queue dismiss   |
|                                  | Q<n> --if-unchanged <digest>``, which lets go of what |
|                                  | waits for it (:need:`DEC_ADR_045_B287`)               |
+----------------------------------+-------------------------------------------------------+
| A backlog proposal (no entry)    | Add to queue…: ``queue add <item>``, the user's add,  |
|                                  | at the end of the queue. Start now…: ``--item``.      |
|                                  | Dismiss… is not offered: no entry to take off, and    |
|                                  | the item stays open on the backlog as it would        |
+----------------------------------+-------------------------------------------------------+
| A proposal the chain setting     | Under ``oracle.chain.queue`` or ``oracle.chain.       |
| makes                            | backlog`` ``propose``, an ordinary or mirrored entry: |
|                                  | on the queue already, so no Add to queue… (``accept`` |
|                                  | refuses it), where D9 reads that every proposal has   |
|                                  | it; its note is "It is on the queue, but <project>    |
|                                  | starts it only when you do."                          |
+----------------------------------+-------------------------------------------------------+
| A proposal with nothing to press | None any more: Dismiss… is on every one that has an   |
|                                  | entry (:need:`DEC_ADR_045_B287`), and a backlog       |
|                                  | proposal always has Add to queue…                     |
+----------------------------------+-------------------------------------------------------+
| A proposal that is put off       | No card, and in no count: not in the fold row, the    |
|                                  | Need you tile or its project's chain line. Its Chain  |
|                                  | screen row stays, its note ending "You put it off     |
|                                  | until 7 January." or "You put it off until you look   |
|                                  | for it." Putting off is done in the app               |
|                                  | (:need:`DEC_ADR_045_B287`)                            |
+----------------------------------+-------------------------------------------------------+
| When each is offered             | Add to queue… and Dismiss… whatever the chain does;   |
|                                  | Start now… only while the chain follows no start      |
+----------------------------------+-------------------------------------------------------+
| The card                         | The project and age, the ref or the item's title, the |
|                                  | chip (needs tone), the note, and the grid "Add to     |
|                                  | queue…" (primary), "Start now…", "Dismiss…", Details. |
|                                  | The chip is "Proposed by a session" on an entry of    |
|                                  | the ``propose`` mode; on what the chain setting       |
|                                  | offers, "Proposed from the queue" for an entry and    |
|                                  | "Proposed from the backlog" for an item               |
+----------------------------------+-------------------------------------------------------+
| The note                         | "Not on the queue. It runs only if you take it.";     |
|                                  | while the chain follows a start, then "It cannot      |
|                                  | start now: <project> is running other work."          |
+----------------------------------+-------------------------------------------------------+
| Folding                          | A project's first three proposals with an action, the |
|                                  | queue's order then the backlog's, are cards; the rest |
|                                  | of those one row,                                     |
|                                  | "<n> more proposals from sessions" ("1 more proposal  |
|                                  | from a session") over the project's name, with a      |
|                                  | chevron, opening its Chain screen; counted once in    |
|                                  | the Need you tile and the title. "from sessions" is   |
|                                  | left out ("<n> more proposals", "1 more proposal")    |
|                                  | when the chain setting made any of them               |
+----------------------------------+-------------------------------------------------------+
| How the page picks a drawing     | A table by the card's ``kind``: ``signing``, ``fold`` |
|                                  | and ``start`` are entries; any other card is the full |
|                                  | card, or the compact one in a compact group           |
+----------------------------------+-------------------------------------------------------+
| The Chain screen's rows          | The title over the card's note, then the pills "Add   |
|                                  | to queue…", "Start now…", "Dismiss…" where offered,   |
|                                  | wrapping under the text; every queued proposed entry, |
|                                  | not folded                                            |
+----------------------------------+-------------------------------------------------------+
| The sheets                       | "Add Q<n> to the queue?" ("Add <item> to the          |
|                                  | queue?"), button "Add to queue"; "Dismiss Q<n>?",     |
|                                  | button "Remove from queue", Remove…'s deed, since it  |
|                                  | runs Remove…'s command; Start now… opens Start's      |
|                                  | sheet                                                 |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Proposed by a session", "Proposed
from the queue", "Proposed from the backlog", "Not on the
queue. It runs only if you take it.", "It is on the queue, but {project}
starts it only when you do.", "It cannot start now: {project} is running
other work.", "You can start it here once that work ends.", "Add to queue…",
"Start now…", "Dismiss…", "{n} more proposals from sessions", "1 more
proposal from a session", "{n} more proposals" and "1 more proposal". They left the
chain's table: the chip "Proposed", and the Proposed rows' lines "From the
queue: it starts only when you start it." and "The backlog's first ready
item, offered because nothing is queued.". The Proposed rows' "Start…" pill
went; "Start…" stays on the Now card.

Owed on a phone: Add to queue…, Start now… and Dismiss… from a card and from
the Chain screen, and the fold row opening the Chain screen.

As built in ADR-043 increment 6
-------------------------------

Every remaining row and screen read against the seven guidelines
(:need:`DEC_ADR_043_I6`, rulings 12 to 15 of ADR-043). No section, screen,
component or kind of row is new: each fix is a sentence, the "<n> more" fold
row of Worth a look, the "Show <n> more" row of Leftovers, or a closed
Technical details disclosure.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| A session that reported it is    | One card, its own, under Needs you (``Group.causes``  |
| stuck (ruling 12)                | takes ``stuck`` with cause ``reported`` before        |
|                                  | Problems): the chip "Stuck", the note "It reported    |
|                                  | that it needs you: <note>" ("…that it is blocked",    |
|                                  | "…that it is stuck"), and Reply… with Details where   |
|                                  | the page sends to its window. No step button on the   |
|                                  | card, with Reply… or without: the step stays the      |
|                                  | detail's Suggested next step. Without Reply… the note |
|                                  | ends "Answer it in its own window on the Mac." The    |
|                                  | chain's stuck card is gone; the chain line keeps " ·  |
|                                  | 1 stuck"                                              |
+----------------------------------+-------------------------------------------------------+
| What a card asks                 | One table keyed by signal kind and cause (``_ASKS``): |
|                                  | each entry's note words, whether it offers Reply…,    |
|                                  | whether its step is withheld from the card, and where |
|                                  | to act without an action. A question or permission    |
|                                  | prompt read but not answerable here ends "Answer it   |
|                                  | in its own window on the Mac."                        |
+----------------------------------+-------------------------------------------------------+
| Docs free (ruling 13)            | Reply… where the page sends, the note "Tell Claude to |
|                                  | go on."; without an action, "Tell Claude to go on, in |
|                                  | its own window on the Mac."                           |
+----------------------------------+-------------------------------------------------------+
| The usage over its cap (ruling   | No card. A held project's chain line reads "Chain:    |
| 14)                              | held until the week's usage falls", or "Chain: held   |
|                                  | until the week's usage can be read", whose card stays |
|                                  | with Go ahead…. Each status, and each hold of a held  |
|                                  | chain, is one entry keyed by (status, hold)           |
|                                  | (``_CHAIN_WORDS``): its line's word, its Chain        |
|                                  | screen's first line and Start suffix, and whether the |
|                                  | hold is a card                                        |
+----------------------------------+-------------------------------------------------------+
| Folding (ruling 15)              | Problems, Working and Idle show three cards, then     |
|                                  | "<n> more", which shows the rest in place and stays   |
|                                  | shown across a refresh and the way back. Needs you is |
|                                  | not folded beyond its proposals and loops. The tiles  |
|                                  | count every card                                      |
+----------------------------------+-------------------------------------------------------+
| A card with nothing to press     | Its note ends with one sentence, by the first that    |
| (guideline 1)                    | holds: "Write it in its own window on the Mac."       |
|                                  | (waiting for input); "This page cannot re-run these   |
|                                  | tests. Run them from the session's own window on the  |
|                                  | Mac."; "Fix it on the Mac: Technical details, under   |
|                                  | Details, says what stops the read."; "This page       |
|                                  | cannot run it. Details has the command to run on the  |
|                                  | Mac."; "Go on with it in its own window on the Mac."  |
+----------------------------------+-------------------------------------------------------+
| One unreadable record            | "Cannot read this record", "invariant cannot read     |
|                                  | this session's record.", by the ``error`` signal's    |
|                                  | cause ``record``, which ``oracle/signals`` gives a    |
|                                  | row that names a session                              |
+----------------------------------+-------------------------------------------------------+
| The oracle out of date           | "It restarts itself within a minute. If this is still |
|                                  | here after that, restart it on the Mac: Details has   |
|                                  | the command." or "Restart it on the Mac: Details has  |
|                                  | the command.", then "Not read: <names>."              |
+----------------------------------+-------------------------------------------------------+
| A screen's first line            | Under the chips of a session's detail and its         |
| (guideline 6)                    | Conversation: "Claude waits for you. Nothing more     |
|                                  | happens here until you answer." (waiting, or a stuck  |
|                                  | report); "It waits for you to merge it. Until you do, |
|                                  | its work stays off the main branch."; "It waits for   |
|                                  | you to run the review. …"; "It waits for you to say   |
|                                  | go on. Until you do, it keeps the docs from other     |
|                                  | sessions."; "Nothing is asked of you while Claude     |
|                                  | works on it. If you do nothing, it goes on." (tests   |
|                                  | or a check failed while it works); "It needs you to   |
|                                  | look. If you do nothing, Claude may go on by itself   |
|                                  | or stay stuck." (no progress); "It needs you to look. |
|                                  | If you do nothing, it stays as it is."; "Nothing      |
|                                  | happens here until you resume it. If you leave it, it |
|                                  | stays as it is." (paused); "Nothing is asked of you.  |
|                                  | If you leave it, its folder and branch stay."         |
|                                  | (merged); "Nothing is asked of you. It takes its turn |
|                                  | when the docs are free."; "Nothing is asked of you.   |
|                                  | Claude goes on by itself." (working); else "Nothing   |
|                                  | is asked of you, and nothing happens here until you   |
|                                  | write to Claude." The Chain screen's, by status:      |
|                                  | "Nothing is asked of you. Leave it and the chain goes |
|                                  | on by itself." (running, starting, while no task asks |
|                                  | and no loop holds the queue: else as                  |
|                                  | :doc:`/architecture/functions/queue/lost-window` says |
|                                  | it); "Nothing is asked                                |
|                                  | of you. If you do nothing, the queued work waits for  |
|                                  | a session here to finish." with " You can start it    |
|                                  | yourself below." where Start… is drawn (waiting);     |
|                                  | "Nothing is asked of you. Nothing starts until work   |
|                                  | is queued." (idle); "It waits for you to resume it.   |
|                                  | Until you do, no finished session hands over."        |
|                                  | (paused); "It waits for you to drop one wait in the   |
|                                  | loop. Until you do, nothing here starts on its own."; |
|                                  | "If you do nothing, the chain waits for a fresh       |
|                                  | reading." (held, unknown); "Nothing is asked of you.  |
|                                  | The chain goes on when the week's figure falls."      |
|                                  | (held, over); "Nothing can be done here until         |
|                                  | invariant can read it. Technical details says why.";  |
|                                  | where the user's own settings cannot be read: "Your   |
|                                  | call: your own settings on this Mac cannot be         |
|                                  | checked, so nothing starts by itself. Look at it on   |
|                                  | the Mac."                                             |
+----------------------------------+-------------------------------------------------------+
| Sheets                           | The expiry line: "Nothing happens unless you confirm  |
|                                  | it. This expires in M:SS". The phone rule's removal:  |
|                                  | "If you cancel, the rule stays and Claude goes on     |
|                                  | using it."                                            |
+----------------------------------+-------------------------------------------------------+
| Plain words on sheets            | The place "In <project> › this session's folder";     |
| (guideline 5)                    | "The folder of <title>", "The branch of <title>";     |
|                                  | "The Claude window in <project>, idle <age>". The     |
|                                  | folder, branch, window and process by name sit in the |
|                                  | closed "Exact command" toggle                         |
+----------------------------------+-------------------------------------------------------+
| Leftovers                        | Intro ends "Left alone, they stay as they are.";      |
|                                  | "Nothing is left over." when empty. A window's line   |
|                                  | is its state ("Cannot tell whether it is still open", |
|                                  | "Two processes claim it" in place of "Process id not  |
|                                  | recorded" and "Its process ids disagree"), and a      |
|                                  | folder is "<project> · left-over folder" over "No     |
|                                  | session uses it. Technical details has its name." A   |
|                                  | closed Technical details ends the screen: "<project>  |
|                                  | · window <id>" and "<project> · folder <name> ·       |
|                                  | branch <branch>"                                      |
+----------------------------------+-------------------------------------------------------+
| The Chain screen's queue         | Its first three entries and every entry in a loop,    |
| (guideline 4)                    | then "Show <n> more". The waiting window's line "It   |
|                                  | starts the next queued work by itself when there is   |
|                                  | some.", its name under Technical details. The loop    |
|                                  | fold card's note ends "The Chain screen marks each    |
|                                  | entry in a loop; its Technical details has the        |
|                                  | command for each."                                    |
+----------------------------------+-------------------------------------------------------+
| The header's notices             | The watcher's banner: "The oracle on the Mac is not   |
|                                  | keeping this page up to date, so the page reads the   |
|                                  | Mac itself. To fix it, run on the Mac: invariant      |
|                                  | oracle install." Plain HTTP: "This page is not over   |
|                                  | HTTPS, so signing and alerts are off. The Mac has no  |
|                                  | certificate from Tailscale yet. To see why, run on    |
|                                  | the Mac: invariant oracle status." An unpaired        |
|                                  | device: "This device is not paired any more, so       |
|                                  | nothing here is up to date. On the Mac, run invariant |
|                                  | oracle web pair and open the link it prints."         |
+----------------------------------+-------------------------------------------------------+
| Phone rules                      | Intro ends "Nothing here waits for you: left alone,   |
|                                  | each rule stays."; back link "Settings"; a failed     |
|                                  | read "The phone rules cannot be read: <why>", with no |
|                                  | claim that there are none                             |
+----------------------------------+-------------------------------------------------------+
| Conversation                     | "Send from here works for Terminal windows only.      |
|                                  | Write to this one where it runs."; an unconfirmed     |
|                                  | "always" adds its reason ("Several rules appeared in  |
|                                  | the Mac's settings; each is under Phone rules.")      |
+----------------------------------+-------------------------------------------------------+
| Pairing pages                    | "Until you do, this device sees nothing."             |
+----------------------------------+-------------------------------------------------------+
| An overturn refused              | Names the rule by its title                           |
+----------------------------------+-------------------------------------------------------+

Not changed, by reading: a wait or a signing request is never folded
(guideline 2); the overview's first line is the strip; "invariant said: …"
quotes a command's own line; queue numbers and work item ids are not among
guideline 5's kinds.

Owed on a phone: Reply… on a stuck session's card and on a docs-free card, a
folded Idle group opened, and the Chain screen's queue unfolded.

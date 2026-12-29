A loop on the queue
===================

A loop of waits on a project's queue (BUG_194, BUG_195) holds every entry
in it for good, and since ADR-038 ruling 14 one above the would-be start
holds the chain for the user (:need:`DEC_ADR_027_D81`,
:need:`DEC_ADR_038_D13`). Built from the approved redesign of record
(ADR-043 ruling 9, :need:`DEC_ADR_043_D10`), whose Needs-you chain card is
"as today": the loop's card is that card, as the stuck session's is drawn,
folded past three in a project as a project's proposals fold (ADR-043
ruling 6, :need:`DEC_ADR_043_D9`, guideline 4); the Chain screen gains one
status, chip and sentence of its existing kind; a queue row's line gains one
part. No new section, screen or kind of row (guideline 7). Every word below
is ``panel``'s chain set.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| Needs-you chain card             | One per loop on a project's queue, for its   |
|                                  | first three loops (the one that holds the    |
|                                  | chain first, then the queue's order): kicker |
|                                  | the project's name, title "A loop holds      |
|                                  | <entries>", the needs chip "Loop", and the   |
|                                  | note "<loop words>. None of them can start   |
|                                  | until one wait in it is dropped" with, when  |
|                                  | it holds the chain, "; nothing below it      |
|                                  | starts on its own", then "On the Mac, run:   |
|                                  | <the queue wait-on that drops the suggested  |
|                                  | wait>." No button: the fix is a queue edit   |
|                                  | the user chooses. Ranked first, with a       |
|                                  | stuck session; it opens the project's Chain  |
|                                  | screen                                       |
+----------------------------------+----------------------------------------------+
| Needs-you chain card, folded     | Past three loops in a project, the rest are  |
|                                  | one counted card after the three: title      |
|                                  | "<n> more loops hold queued work" ("1 more   |
|                                  | loop holds queued work"), the chip "Loop",   |
|                                  | the note "None of their entries can start    |
|                                  | until one wait in each loop is dropped. The  |
|                                  | Chain screen names each loop and the wait to |
|                                  | drop." No button; it opens the project's     |
|                                  | Chain screen                                 |
+----------------------------------+----------------------------------------------+
| Queue row, secondary line        | "In a loop: <loop words>" on each entry in   |
|                                  | one, after "Waits on <ids>"                  |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | "Chain: held by a loop" while a loop holds   |
|                                  | the chain and nothing runs; " · a loop holds |
|                                  | it" after any other status while one does    |
+----------------------------------+----------------------------------------------+
| Chain screen, status             | While a loop holds the chain and no start    |
|                                  | runs or opens and the chain is not paused:   |
|                                  | the status "held by a loop", its chip "Held  |
|                                  | by a loop" (needs tone), ahead of the weekly |
|                                  | usage's "Held". Its first line says what is  |
|                                  | asked and what doing nothing means: "A loop  |
|                                  | holds <entry>, <ref>: <loop words>. Until    |
|                                  | one wait in it is dropped, nothing in        |
|                                  | <project>'s queue starts on its own. To drop |
|                                  | <entry>'s wait on <dependency>, run on the   |
|                                  | Mac: <command>." Under any other status the  |
|                                  | same sentence follows the status sentence    |
+----------------------------------+----------------------------------------------+
| Chain screen, Technical details  | One line per loop on the queue: "<loop       |
|                                  | words>: drop <entry>'s wait on <dependency>  |
|                                  | (<command>)"                                 |
+----------------------------------+----------------------------------------------+
| Chain screen, Start              | Offered on what ``oracle chain start``       |
|                                  | would take: never below an entry a loop      |
|                                  | holds; for an entry that waits only on lower |
|                                  | entries, its first runnable dependency       |
+----------------------------------+----------------------------------------------+
| The chain read                   | ``loops``, ``hold`` and each entry's         |
|                                  | ``loop``, ``held`` and ``needs`` are judged  |
|                                  | under the project's own ``oracle.chain``     |
|                                  | settings (read with each read while an entry |
|                                  | waits),                                      |
|                                  | as the hand-over judges them; ``status`` is  |
|                                  | ``loop_held`` as the screen row above says   |
+----------------------------------+----------------------------------------------+

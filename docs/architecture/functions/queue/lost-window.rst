A job whose window is gone
==========================

BUG_201 (:need:`DEC_ADR_038_D21`, :need:`DEC_ADR_038_D22`). The page said
"running Q1" of a job with no window. It now says that the chain is reopening
it, or that it is stuck and why; and, since ruling 16, what an idle chain
waits for before it starts its next work itself. No section, screen,
component or kind of row is new: a session's existing card carries one more
cause of an existing signal, and the chain line and the Chain screen carry six more statuses of
the kind they have, so no mockup is owed (guideline 7). Nothing here is a
second alert: the step's notice is the one (guideline 3). Every word is
``panel``'s; the reasons are one table, ``_LOST``, keyed by the chain's own.

+----------------------------------+----------------------------------------------+
| Where                            | As built                                     |
+==================================+==============================================+
| A session's row and card         | The ``stuck`` signal with cause ``window``,  |
|                                  | on the session of a followed job that        |
|                                  | nothing reopens on its own: under Problems,  |
|                                  | the first chip "Window gone", and its        |
|                                  | reason's sentence, which ends in where to    |
|                                  | act (guideline 1). It has no button; the     |
|                                  | detail's first line is the paused one. A job |
|                                  | whose next try is due keeps its "Paused"     |
|                                  | card: nobody is asked for anything           |
+----------------------------------+----------------------------------------------+
| The reasons                      | Tries spent: "Its Claude window closed, and  |
|                                  | three tries to reopen it did not hold.       |
|                                  | Resume the chain on its Chain screen to have |
|                                  | it tried again."                             |
|                                  | No conversation, no way to open a window, or |
|                                  | its work was started again: "Its Claude      |
|                                  | window closed, and …. On the Mac, resume the |
|                                  | session in a new window."                    |
|                                  | Beside: "Its window is on another            |
|                                  | conversation, or another window is open in   |
|                                  | its folder. On the Mac, go on in that window |
|                                  | or close it."                                |
|                                  | Unknown: "invariant cannot tell whether its  |
|                                  | window is still open. Look on the Mac: if it |
|                                  | is closed, resume the session in a new       |
|                                  | window."                                     |
+----------------------------------+----------------------------------------------+
| Projects row, the chain line     | "Chain: reopening <entry>" while a try is    |
|                                  | due and "Chain: stuck on <entry>" once none  |
|                                  | is.                                          |
|                                  | An idle chain (ruling 16): "Chain: starting  |
|                                  | soon" while its ten minutes run, "Chain:     |
|                                  | waiting for a window to close" while an open |
|                                  | window holds it, "Chain: not running" once   |
|                                  | its starts did not come up. The counts       |
|                                  | follow as before                             |
+----------------------------------+----------------------------------------------+
| Chain screen, chip               | "Reopening <entry>" and "Stuck on <entry>"   |
|                                  | (problem tone); "Starting soon" and "Waiting |
|                                  | for a window" (idle tone); "Not running"     |
|                                  | (needs tone)                                 |
+----------------------------------+----------------------------------------------+
| Chain screen, first line         | Reopening: "Nothing is asked of you. The     |
|                                  | chain reopens the window by itself."         |
|                                  | Stuck: "It waits for you. Until its window   |
|                                  | is back, this work does not go on and no     |
|                                  | other starts."                               |
|                                  | Starting soon: "Nothing is asked of you. The |
|                                  | next work starts by itself after ten quiet   |
|                                  | minutes."                                    |
|                                  | Waiting for a window: "Nothing is asked of   |
|                                  | you. If you leave that window open, the      |
|                                  | queued work waits."                          |
|                                  | Both add " You can start it yourself below." |
|                                  | where Start… is drawn.                       |
|                                  | Not running: "It waits for you to start it.  |
|                                  | Until you do, nothing here runs."            |
+----------------------------------+----------------------------------------------+
| Chain screen, going on           | The reason's sentence; a try due: "Its       |
|                                  | Claude window closed before the work was     |
|                                  | done. The chain reopens it by itself in a    |
|                                  | few minutes; pause the chain to keep it      |
|                                  | closed."                                     |
|                                  | Starting soon: "Nothing is running in        |
|                                  | <project>, so the next work in its queue     |
|                                  | starts by itself. Pause the chain to keep it |
|                                  | from starting."                              |
|                                  | A window: "The window <name> is open in      |
|                                  | <project>, so the queued work waits. It      |
|                                  | starts by itself ten minutes after that      |
|                                  | window closes." Its name is the session's,   |
|                                  | without its id, or the one it was launched   |
|                                  | with; without one, "A Claude window".        |
|                                  | Not running: "Nothing is running in          |
|                                  | <project>. <n> entries in a row did not      |
|                                  | start, so nothing more starts by itself      |
|                                  | until you start one."                        |
+----------------------------------+----------------------------------------------+
| A limit the user set holds it    | An idle chain that ``oracle.chain.hours``,   |
|                                  | ``oracle.chain.daily_cap`` or                |
|                                  | ``chain.machine_cap`` holds. The chip        |
|                                  | "Waiting for a limit" (idle tone), and by    |
|                                  | the limit:                                   |
|                                  | Hours: the line "Chain: waiting for its      |
|                                  | hours"; the first line "Nothing is asked of  |
|                                  | you. The queued work waits for the hours     |
|                                  | work may start in here, then starts by       |
|                                  | itself."                                     |
|                                  | Daily cap: "Chain: done starting for today"; |
|                                  | "Nothing is asked of you. This project has   |
|                                  | had its starts for today; the queued work    |
|                                  | starts by itself tomorrow."                  |
|                                  | Machine cap: "Chain: waiting for a session   |
|                                  | to end"; "Nothing is asked of you. As many   |
|                                  | sessions run on the Mac as you allow; the    |
|                                  | queued work starts by itself once one ends." |
|                                  | A setting on this Mac loosened with nobody's |
|                                  | word: "Chain: waiting for your word on a     |
|                                  | setting"; "One of your settings on this Mac  |
|                                  | was loosened, and nobody allowed it. Until   |
|                                  | you put it back, or sign it at the Mac,      |
|                                  | nothing here starts by itself."              |
|                                  | Each adds " You can start it yourself        |
|                                  | below." where Start… is drawn. Going on:     |
|                                  | "Nothing is running in <project>. A limit    |
|                                  | you set holds its queued work; Technical     |
|                                  | details names it." Technical details has the |
|                                  | setting and its figures. The weekly usage    |
|                                  | keeps its own words ("held …")               |
+----------------------------------+----------------------------------------------+
| Chain screen, Now card           | The entry's title as today, its line "It has |
|                                  | no window on the Mac"; an idle chain keeps   |
|                                  | its "Nothing is running" card with Start…,   |
|                                  | its line now "No session runs in <project>.  |
|                                  | You can start the queued work now."          |
+----------------------------------+----------------------------------------------+
| What the tasks ask, one or more  | The Now card once per task. Each task is     |
| :need:`DEC_ADR_046_D21`,         | filed as this page files its session's row   |
| :need:`BUG_209`, :need:`BUG_210` | (``GROUPS``). It waits for the user: filed   |
|                                  | under Needs you, or its window is gone and   |
|                                  | nothing reopens it. It is reopening, or      |
|                                  | starting for its first ten minutes, or       |
|                                  | running: filed under Working. Any other may  |
|                                  | need a look: a silence, no row, a signal     |
|                                  | added later, and a problem, also one Claude  |
|                                  | works on. Doubt is never called progress. A  |
|                                  | card whose session has not started yet says  |
|                                  | "Its window is open on the Mac, and its      |
|                                  | session has not started yet".                |
|                                  | The cards come in that order, waits, look,   |
|                                  | the rest; past three that are alike the rest |
|                                  | are "Show <n> more", in place (guideline 4). |
|                                  | Of several the line and the chip count them: |
|                                  | "Chain: 3 tasks running", "Chain: 1 task     |
|                                  | waits for you, 1 may need a look, 2          |
|                                  | running".                                    |
|                                  | The first line says the same: "1 task waits  |
|                                  | for you. It may not go on until you see to   |
|                                  | it. The others go on.", the last only where  |
|                                  | every other one is running or reopening.     |
|                                  | Nobody waits: "No task asks you anything. 1  |
|                                  | task may need a look: it may have stopped."; |
|                                  | where Claude works on every one of them, "1  |
|                                  | task may need a look, though Claude works on |
|                                  | it."; where on some, "2 tasks may need a     |
|                                  | look: 1 may have stopped."                   |
|                                  | One task alone: "It waits for you. Until you |
|                                  | see to it, this work may not go on and no    |
|                                  | other starts." where its session asks, and   |
|                                  | "It may need a look: Claude may have         |
|                                  | stopped. Until it goes on, no other work     |
|                                  | starts." where it stopped. In a batch one    |
|                                  | task alone is counted as several are, since  |
|                                  | others start beside it. The chip and the     |
|                                  | Projects line name the entry as above; the   |
|                                  | session's own card says what it asks.        |
|                                  | Going on: "The chain follows 3 tasks, each   |
|                                  | until its session ends.", then each reason a |
|                                  | window is gone, once, after the titles it    |
|                                  | holds for.                                   |
+----------------------------------+----------------------------------------------+
| A loop while tasks run           | The first line says it after what the tasks  |
| :need:`BUG_209`                  | ask: "One wait in the loop is yours to drop: |
|                                  | until you do, nothing more starts here on    |
|                                  | its own.", with " What runs goes on." where  |
|                                  | no task asks anything. In a batch a loop     |
|                                  | holds its own entries only, and the line     |
|                                  | leaves it to the loop's card.                |
+----------------------------------+----------------------------------------------+
| A batch that runs nothing just   | The chip "Starting soon" (idle tone); the    |
| now                              | first line "Nothing is asked of you. The     |
| :need:`DEC_ADR_046_I8`           | next work starts by itself as soon as it     |
|                                  | can." Going on: "Nothing is running in       |
|                                  | <project> just now. The next work in its     |
|                                  | queue starts by itself as soon as it can.    |
|                                  | Pause the chain to keep it from starting."   |
|                                  | No Start… is drawn.                          |
|                                  | No entry can start, since a session started  |
|                                  | by hand has it or its files: "Waiting" (idle |
|                                  | tone), "Nothing is asked of you. The queued  |
|                                  | work waits for a session that was started by |
|                                  | hand, and starts by itself once that has     |
|                                  | landed or was ended."                        |
|                                  | For another reason, as one whose start was   |
|                                  | just refused: "Waiting", "Nothing is asked   |
|                                  | of you. No queued work can start just now;   |
|                                  | it starts once what holds it is over."       |
|                                  | Its end is tried again: "Ending", "Nothing   |
|                                  | is asked of you. The tasks that ran side by  |
|                                  | side are finished, and one runs at a time    |
|                                  | again in a moment."                          |
|                                  | Held by the hours or a cap the user set, or  |
|                                  | by a loosened setting: "Waiting for a limit" |
|                                  | and the words of an idle chain so held.      |
|                                  | Too many of its entries did not come up:     |
|                                  | "Not running" (needs tone), the first line,  |
|                                  | "2 entries in a row did not start. Until you |
|                                  | resume the chain, no other starts by         |
|                                  | itself.", for one "1 entry did not start.",  |
|                                  | and Resume chain… beside Pause chain….       |
|                                  | While others run: "Until you resume the      |
|                                  | chain, a free place stays empty; a task that |
|                                  | finishes may still go on to the next."       |
+----------------------------------+----------------------------------------------+
| Chain screen, the controls       | Resume chain… once the three tries of a job  |
| :need:`BUG_210`                  | are spent, and only then (``renew``), first  |
|                                  | and primary. Pause chain… stands beside it   |
|                                  | while any other task goes on, and alone      |
|                                  | while no tries are spent. With nothing else  |
|                                  | running Resume chain… stands alone.          |
|                                  | Its sheet: "Reopen the window of <entry>?",  |
|                                  | "The chain tries three times more to reopen  |
|                                  | it, on its own conversation. Nothing that    |
|                                  | failed is retried." For two jobs: "Reopen    |
|                                  | the windows of <entry>, <entry>?" and "to    |
|                                  | reopen each of them". It runs invariant      |
|                                  | oracle chain resume <project>.               |
|                                  | For every other reason only Pause chain…     |
|                                  | stands: resuming would open nothing, so the  |
|                                  | page does not offer it                       |
+----------------------------------+----------------------------------------------+
| Paused with its window gone      | The paused words as today, then "Its Claude  |
|                                  | window closed before the work was done. It   |
|                                  | is reopened once you resume the chain.",     |
|                                  | from the moment of the pause                 |
|                                  | (:need:`BUG_209`)                            |
+----------------------------------+----------------------------------------------+
| Technical details                | One line: since when the window is gone, the |
|                                  | ledger's own word for why, the tries made    |
|                                  | and when the next one is                     |
+----------------------------------+----------------------------------------------+

Owed on a phone: a stuck job's card and Chain screen, Resume chain… from it,
and an idle chain's lines, a limit's among them.

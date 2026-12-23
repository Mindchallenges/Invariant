Its words for steps
===================

+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| Recommended command                                | Card button   | Confirm     | Confirm         | Run button  |
|                                                    |               | title       | sentence        |             |
+====================================================+===============+=============+=================+=============+
| ``pipeline test --id … --selector …`` (the         | Re-run tests… | Re-run the  | Runs the tests  | Run tests   |
| session's last scoped run, BUG_093)                |               | tests?      | this session    |             |
|                                                    |               |             | last ran in     |             |
|                                                    |               |             | ``<project>``,  |             |
|                                                    |               |             | in its own      |             |
|                                                    |               |             | folder and with |             |
|                                                    |               |             | its own         |             |
|                                                    |               |             | settings, and   |             |
|                                                    |               |             | records the     |             |
|                                                    |               |             | result. Nothing |             |
|                                                    |               |             | is changed or   |             |
|                                                    |               |             | deleted.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``pipeline gates --id``                            | Show          | Show what   | Lists the       | Show        |
|                                                    | blockers…     | is blocking | checks this     | blockers    |
|                                                    |               | it?         | session still   |             |
|                                                    |               |             | owes and what   |             |
|                                                    |               |             | clears each.    |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``context --id``                                   | Show its      | Show what   | Prints the      | Show        |
|                                                    | instructions… | the session | session's       |             |
|                                                    |               | is being    | current         |             |
|                                                    |               | told?       | instructions.   |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session review --id``                            | Review…       | Run the     | Runs the review | Run review  |
|                                                    |               | review      | checks and      |             |
|                                                    |               | checks?     | marks the       |             |
|                                                    |               |             | session         |             |
|                                                    |               |             | reviewed if     |             |
|                                                    |               |             | they pass.      |             |
|                                                    |               |             | Nothing is      |             |
|                                                    |               |             | merged.         |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session merge --id``                             | Merge…        | Merge this  | Merges the      | Merge       |
|                                                    |               | session?    | session's       |             |
|                                                    |               |             | branch from the |             |
|                                                    |               |             | main checkout.  |             |
|                                                    |               |             | Its folder and  |             |
|                                                    |               |             | branch stay     |             |
|                                                    |               |             | until clean-up. |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session teardown --id``                          | Clean up…     | Remove the  | Removes the     | Remove      |
|                                                    |               | folder and  | merged          | folder and  |
|                                                    |               | branch?     | session's       | branch      |
|                                                    |               |             | folder and      |             |
|                                                    |               |             | branch.         |             |
|                                                    |               |             | (Destructive    |             |
|                                                    |               |             | sheet: lists    |             |
|                                                    |               |             | the folder and  |             |
|                                                    |               |             | the branch.)    |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session reap --dry-run``                         | Check         | See what    | Lists the       | Show        |
|                                                    | clean-up…     | clean-up    | sessions whose  |             |
|                                                    |               | would       | folder and      |             |
|                                                    |               | abandon?    | branch are both |             |
|                                                    |               |             | gone. Nothing   |             |
|                                                    |               |             | is changed.     |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session resume --id`` (terminal)                 | Resume…       | Resume in a | Opens Terminal  | Open window |
|                                                    |               | new Claude  | on your Mac and |             |
|                                                    |               | window?     | starts Claude   |             |
|                                                    |               |             | in this         |             |
|                                                    |               |             | session's       |             |
|                                                    |               |             | folder. You can |             |
|                                                    |               |             | pick it up from |             |
|                                                    |               |             | Remote Control  |             |
|                                                    |               |             | on your phone.  |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session resume --id --force`` (terminal)         | Resume…       | Take over   | Its last Claude | Open window |
|                                                    |               | in a new    | window closed   |             |
|                                                    |               | Claude      | without saying  |             |
|                                                    |               | window?     | so. Opens       |             |
|                                                    |               |             | Terminal on     |             |
|                                                    |               |             | your Mac and    |             |
|                                                    |               |             | starts Claude   |             |
|                                                    |               |             | there to take   |             |
|                                                    |               |             | over.           |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``session adopt <host> --id``                      | Attach…       | Attach this | Binds the open  | Attach      |
|                                                    |               | window to   | Claude window   |             |
|                                                    |               | its         | to the one      |             |
|                                                    |               | session?    | session here    |             |
|                                                    |               |             | that has none.  |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``oracle close-host <host> --pid --start [--tty]`` | Close…        | Close this  | Ends Claude in  | Close       |
|                                                    |               | Claude      | this window,    | window      |
|                                                    |               | window?     | then closes the |             |
|                                                    |               |             | Terminal tab.   |             |
|                                                    |               |             | You can reopen  |             |
|                                                    |               |             | the             |             |
|                                                    |               |             | conversation    |             |
|                                                    |               |             | later with      |             |
|                                                    |               |             | claude          |             |
|                                                    |               |             | --resume.       |             |
|                                                    |               |             | (Destructive    |             |
|                                                    |               |             | sheet: "This    |             |
|                                                    |               |             | ends" lists the |             |
|                                                    |               |             | window and its  |             |
|                                                    |               |             | process.)       |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``doctor``                                         | Check setup…  | Run         | Checks this     | Run check   |
|                                                    |               | invariant's | project's hooks |             |
|                                                    |               | setup       | and settings.   |             |
|                                                    |               | check?      | Nothing is      |             |
|                                                    |               |             | changed.        |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| a start (``oracle start-session``, IDEA_030)       | New session…  | Start a new | A new Terminal  | Start       |
|                                                    |               | session?    | window on the   | session     |
|                                                    |               |             | Mac runs Claude |             |
|                                                    |               |             | with Remote     |             |
|                                                    |               |             | Control in      |             |
|                                                    |               |             | ``<project>``'s |             |
|                                                    |               |             | main folder.    |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| ``info`` step, or waiting                          | (no button)   | —           | —               | —           |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+
| failing tests with nothing to replay (``info``,    | (no button;   | —           | —               | —           |
| ``reason`` ``rerun_unscoped`` or                   | the detail's  |             |                 |             |
| ``rerun_unrecorded``, BUG_093)                     | "What is      |             |                 |             |
|                                                    | going on"     |             |                 |             |
|                                                    | says why)     |             |                 |             |
+----------------------------------------------------+---------------+-------------+-----------------+-------------+

Increment 6 added close host. Increment 7 adds rows here for kill a leaked
process, abandon a session, remove an orphaned worktree, and nudge or
re-dispatch a stuck agent, each with its "This deletes" lines.

The chain's actions (ADR-027 increment 3, ``panel._CHAIN_STEPS``). A title
or sentence names the entry, its ref, the neighbour a move passes and the
project:

+-------------------+---------------+------------------+-----------------------------+--------------+
| Command           | Button        | Confirm title    | Confirm sentence            | Run button   |
+===================+===============+==================+=============================+==============+
| ``queue move Qn   | (up chevron,  | Move Q5 up?      | Puts Q5, <ref>, before Q4,  | Move up      |
| --to N            | "Move Q5      |                  | <ref>, in <project>'s       |              |
| --if-queued-at    | up…")         |                  | queue. Nothing starts and   |              |
| P``, N before P   |               |                  | nothing else moves.         |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| the same, N after | (down         | Move Q5 down?    | Puts Q5, <ref>, after Q6,   | Move down    |
| P                 | chevron)      |                  | <ref>, …                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``queue remove Qn | Remove…       | Take Q5 off the  | Removes Q5, <ref>, from     | Remove from  |
| --if-queued-at    |               | queue?           | <project>'s queue, so the   | queue        |
| P``               |               |                  | chain never starts it. The  |              |
|                   |               |                  | work item itself is not     |              |
|                   |               |                  | touched; queue it again to  |              |
|                   |               |                  | bring it back.              |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Start…        | Start Q5 now?    | A new Terminal window on    | Start        |
| start <key>       |               | (or the item's   | the Mac runs Claude with    | session      |
| --entry Qn`` or   |               | id)              | Remote Control in           |              |
| ``--item <id>``   |               |                  | <project>'s main folder, on |              |
|                   |               |                  | <ref or title>. The chain   |              |
|                   |               |                  | follows it as its next      |              |
|                   |               |                  | session.                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Pause chain…  | Pause the chain  | Nothing more starts on its  | Pause chain  |
| pause <key>``     |               | in <project>?    | own in <project> until you  |              |
|                   |               |                  | resume it. A session        |              |
|                   |               |                  | already running goes on.    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Resume chain… | Resume the chain | The chain starts queued     | Resume chain |
| resume <key>``    |               | in <project>?    | work in <project> again.    |              |
|                   |               |                  | Nothing that failed is      |              |
|                   |               |                  | retried.                    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Go ahead…     | Let the chain go | The plan's weekly usage     | Go ahead     |
| greenlight``      |               | ahead?           | cannot be read, so nothing  |              |
|                   |               |                  | starts on its own. Go ahead |              |
|                   |               |                  | lets every project's chain  |              |
|                   |               |                  | start queued work until a   |              |
|                   |               |                  | fresh reading arrives,      |              |
|                   |               |                  | which judges again.         |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Continue…     | Type continue    | Types one more "continue"   | Type         |
| continue <key>``  |               | again?           | into the Claude window      | continue     |
|                   |               |                  | working on <ref> and        |              |
|                   |               |                  | watches it again from now.  |              |
|                   |               |                  | Nothing is closed.          |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Retry…        | Close the window | Ends Claude in the stalled  | Close and    |
| retry <key>``     |               | and start Q5     | window and closes its       | retry        |
|                   |               | afresh?          | Terminal tab, then puts Q5, |              |
|                   |               |                  | <ref>, back at the head of  |              |
|                   |               |                  | <project>'s queue to start  |              |
|                   |               |                  | in a new window. The        |              |
|                   |               |                  | session stays parked for    |              |
|                   |               |                  | you to land or abandon.     |              |
|                   |               |                  | (Destructive sheet: "This   |              |
|                   |               |                  | ends" names the window and  |              |
|                   |               |                  | its process.)               |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Close…        | Close the        | Ends Claude in the window   | Close and    |
| close <key>``     |               | stalled window?  | working on <ref> and closes | mark failed  |
|                   |               |                  | its Terminal tab, then      |              |
|                   |               |                  | marks Q5 failed, closed by  |              |
|                   |               |                  | you. Nothing is retried;    |              |
|                   |               |                  | the chain goes on to the    |              |
|                   |               |                  | next queued work. The       |              |
|                   |               |                  | session stays parked for    |              |
|                   |               |                  | you to land or abandon.     |              |
|                   |               |                  | (Destructive sheet.)        |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Close…        | Close Q5's       | Ends Claude in the window   | Close window |
| close-window      |               | window?          | where <ref> landed and      |              |
| <key>``           |               |                  | closes its Terminal tab.    |              |
| (ruling 21)       |               |                  | Its work is merged; the     |              |
|                   |               |                  | chain in <project> goes on  |              |
|                   |               |                  | to the next queued work.    |              |
|                   |               |                  | (Destructive sheet: "This   |              |
|                   |               |                  | ends" names the window and  |              |
|                   |               |                  | its process.)               |              |
+-------------------+---------------+------------------+-----------------------------+--------------+
| ``oracle chain    | Leave open…   | Leave Q5's       | Keeps the window where      | Leave open   |
| leave-open        |               | window open?     | <ref> landed open. The      |              |
| <key>``           |               |                  | oracle does not ask it      |              |
| (ruling 21)       |               |                  | again. The chain goes on    |              |
|                   |               |                  | beside it. (ADR-031 D13)    |              |
+-------------------+---------------+------------------+-----------------------------+--------------+

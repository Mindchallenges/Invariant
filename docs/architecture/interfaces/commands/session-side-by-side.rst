invariant session: tasks side by side
=====================================

The commands of a session that runs in a batch (ADR-046 D13 to D15, D22, increment 7). With no batch on
``session patch`` has nothing to do and says so, and nothing else changes.

::

   invariant session parts <part>... [--wait <minutes>] [--id <id>] [--json]
   invariant session parts --unknown --why "<one line>" [--wait <minutes>]
       Say which files this session's task changes, once, before it makes a
       worktree. The parts are written as `queue add --parts` takes them.
       Prints one of:
         keep       the files are this task's: go on (exit 0)
         put back   which file is taken and by which task. The files are kept
                    for this task, its entry goes back to its place, and the
                    session is ended: stop (exit 1)
         by itself  to --unknown, when no other task of the queue works: go on,
                    and run this again as soon as the files are known (exit 0)
         not yet    a task above on the queue is still looking. Run it again;
                    --wait looks every 2 seconds for that many minutes first,
                    9 when it is left out (exit 1)
       A second use is refused (exit 2), but for a task that runs by itself:
       it takes what is free and names what to ask for with `session patch`.
       Outside a batch the parts are written on the session's queue entry, and
       a session with no entry is refused. --json: {answer, entry, parts,
       taken, waits_for, told}.

   invariant session patch ask <path>... --why "<one line>"
       Say that this session needs files another running task holds. They may
       then be changed, in this session's own copy. One need is noted for each
       task that holds some of them (P1, P2, ...), and each is told. A file
       nobody holds is this session's from now on; a common file needs no
       asking. If the other task already lands after this one, this session
       takes the file over and the other one is told to send its change.
   invariant session patch offer [<id>] [--tests <path>...]
       Send the change: the files asked for and the tests named, as they are in
       this session's copy, against the commit its branch left the base at.
       Again sends a newer version, until it is taken. <id> may be left out
       while only one need is open. Refused: a link, a mode, a binary, more
       than 400 KB, private content, a file every task is judged by, a test
       file another task holds. If the other task is landing already the offer
       is declined at once and this session lands its change after it.
   invariant session patch apply <id> [--adapted]
       Take the change into this session's copy, whole or not at all, and add
       its files to this session's. What does not fit is shown and nothing is
       changed (exit 1). In review the pipeline goes back to its build state
       first. --adapted only notes that this session made the same change in
       its own words.
   invariant session patch decline <id> --why "<one line>"
       The other task lands its change itself, after this one.
   invariant session patch withdraw <id>
       This session does not need it any more. Refused once it was taken.
   invariant session patch list [--json]      Who asked for what, and how it stands.
   invariant session patch show <id> [--json] One need whole, with the patch as sent.

`session status` says whom this session lands after, and what that one waits for.

.. code-block:: text

   lands after  Numbers without doubles, which waits for you

``invariant check session.patches_settled`` says what still holds the landing.

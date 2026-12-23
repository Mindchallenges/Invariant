invariant state
===============

::

   invariant state show [--session <sid>]
   invariant state repair [--dry-run]
       Reconcile the registry against session files and the worktrees actually on
       disk. Marks entries with no live worktree as abandoned rather than deleting
       them.
   invariant state gc [--older-than <days>]

.. comp:: The state maintenance commands
   :id: COMP_CMD_STATE
   :part_of: COMP_CLI_MAIN

   The command group for pruning and repairing the state root; each command's
   contract is in this section.

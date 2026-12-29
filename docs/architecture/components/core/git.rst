``core/git``
============

.. comp:: ``core/git``
   :id: COMP_CORE_GIT
   :part_of: SUB_ENGINE

   **Owns:** Queries about the repository — worktrees, branches, the staged set and the
   bytes staged for a path, the tracked changes, the files committed under a
   directory at a ref, the commit a revision names, and for the cochange kind
   the merge base (``merge_base``), whether a path was a file at a revision
   (``exists_at``, absent kept apart from unreadable), its exact bytes there
   (``blob_at``, which the queue move's plan also reads, ADR-035 increment 5),
   both asked of git once for a revision named by its whole id, since what a
   commit holds never changes (BUG_212),
   and the lines a change added from the merge base to the
   working tree with untracked files counted whole (``changed_lines``), and
   one digest of those same files by path, content and executable bit, the
   change itself whatever is committed (``change_digest``,
   :need:`DEC_ADR_040_B203`); every
   file the index tracks (``tracked_files``), for ``guidelines baseline
   --record``; every rename git detects from the merge base to the working tree
   (``renamed_files``), which a baseline entry follows (DN-7) — plus three
   writes, each named as such: ``commit_only``, the sweep's own commit of
   exactly the paths it wrote; ``commit_changed``, ``commit_only`` of only
   those of the given paths ``changed_under`` reports, answering why not as
   a value and never raising (a data store's queue commit and a backlog
   write's commit in the main checkout, ADR-035 D6, :need:`DEC_ADR_036_D2`); ``set_local_config``, one key of the local git
   config (``invariant.id``, ADR-014 D4); and ``init_repository``, a new store
   (ADR-014 D2). For a store's sync (ADR-014 D7, increment 5a), four more
   writes, each named as such and each run with no prompt
   (``GIT_TERMINAL_PROMPT=0``, a batch-mode ssh) and, where it reaches a
   remote, a time limit that counts as unreachable: ``fetch``, ``clone``,
   ``fast_forward`` (never a merge) and ``rebase`` (aborted when it stops);
   and the reads they need, ``config_value``, ``remotes``, ``ahead_behind``
   and ``diff_text``. For a landing (ADR-014 D6, increment 5b), two reads:
   whether one commit is in another's history (``is_ancestor``, ``None`` when
   either names no commit), which checks a landing record against the store,
   and the commits of a range on given paths (``commit_lines``), which name
   what a forced abandon leaves landed. For a folder no task uses, how much in it never landed
   (``unlanded``, :need:`DEC_ADR_045_I26B`): the commits another branch has neither as they are nor as the same
   change, and the files nobody committed. For a store's privacy screen
   (ADR-014 D8, increment 6): ``push``, the one write that publishes, with no
   prompt and the time limit, called only after the screen passed; the
   commits a push of a tip publishes (``commits_to_publish``, what the
   remote's tracking refs reach left out), the paths a commit adds or
   changes (``commit_paths``), the same for many commits asked of one program, which leaves out those git cannot
   read (``paths_of_commits``, :need:`DEC_ADR_050_I3`), its message (``commit_message``) and one
   value of the local config alone (``local_config_value``). For a move
   between homes (ADR-014 D12, increment 7a): the files under given paths,
   tracked, untracked or ignored (``files_under``), every path ``git status``
   reports under them (``changed_under``), the history of those paths alone
   (``fast_export``), and two writes named as such, ``fast_import`` and
   ``delete_ref``; and, for ``--to repo`` (increment 7b), ``commit_only``'s
   ``force``, which adds a path ``.git/info/exclude`` lists, the local
   wiring committed. For a queue move's carry (ADR-035 increment 4), two
   writes named as such: ``reset_soft``, which moves the checked-out branch
   to a commit and leaves the working tree alone, and ``restore_paths``,
   which puts given paths back as a commit holds them in the index and the
   working tree, removing those it does not hold. For a landing over a moved base branch
   (:need:`DEC_ADR_046_D17`): what a change does to each file, the lines it
   removes and adds in their order (``own_change``), where the lines of a file
   went between two commits (``line_moves``), the content of each uncommitted
   file by git's own name for it (``uncommitted_blobs``) and which files differ
   between two commits, with both names (``changed_blobs``); and one write named as
   such, ``replay``, a rebase that is undone when it stops and answers which files
   stopped it (``Replayed``), which ``rebase`` asks. The signature of a tree by content (``tree_signature``,
   ADR-021 D3, hardened by ADR-026 D1): the commit, ``git diff HEAD``, every
   untracked file git does not ignore by path, content and executable bit, an
   untracked symlink by its target, a submodule or an embedded repository by
   its own signature, and a tracked file git is told not to look at
   (``--assume-unchanged``, ``--skip-worktree``) hashed from disk. The
   environment every invariant git call runs with (``repository_env``,
   :need:`DEC_ADR_007_B174`): the caller's, without the variables that locate
   a repository (``REPOSITORY_ENV``), the hook's own temporary index kept
   when it lies in ``cwd``'s git directory, plus ``GIT_OPTIONAL_LOCKS=0``
   inside ``without_optional_locks``; the remote calls add no prompt and a
   batch-mode ssh on top

   ``Commit``: one commit of a checkout with what a sentence calls it, a value
   (``patterns.rst#domain.value-object``), which says where a check read what was
   there before

   ``under_way``: whether a merge, a rebase or another git command is under way
   in a checkout, ``None`` where git cannot answer (:need:`DEC_ADR_045_I17`)

   Where a folder belongs (``toplevel``, ``common_dir``, ``main_checkout``, ``current_branch``, ``worktrees``) is asked once in a look
   (:need:`COMP_CORE_ONELOOK`, :need:`DEC_ADR_050_D9`), and each time where none is open, as for every command and gate. In a look git is started without a copy of the whole process
   (``_run_beside``), since that copy stops every other thread for some milliseconds; both ways answer alike

   **Never does:** Decide what an answer means; a question it cannot answer
   returns ``None`` and relaxes nothing; push anything a caller has not
   screened (``storesync`` screens first); let a caller's ``GIT_DIR``,
   ``GIT_WORK_TREE`` or their kin pick the repository instead of the ``cwd``
   it is given

``RULES --> GIT`` carries the cochange kind's reads (A3 increment 4), each a
thin query that answers ``None`` when git cannot: ``merge_base``, the commit the
branch left its base at; ``exists_at``, whether a path was a file there, which
keeps "absent" apart from "unreadable", the two answers ``file_at`` merges;
``blob_at``, a path's exact bytes there, unstripped; and ``changed_lines``, every
file the change touched from the merge base to the working tree, with the
lines it added, untracked files counted whole. ``core/rules`` makes every one of
these calls, from the tree in hand, and hands the answers to ``core/findings``
as ``History``. A3 increment 5 adds one more, ``tracked_files``, every file the
index tracks, which ``guidelines baseline --record`` scans, and A3 increment 6
another, ``renamed_files``, every rename git detects from the merge base to the
working tree (old path to new), which ``baseline_only_shrinks`` and ``guidelines baseline --prune`` follow an entry through. ADR-032 increment 5 adds ``tree_signature`` of the tree in hand, asked once
and only when a ``fitness`` rule is evaluated, so its test's recorded runs
are read against the tree they ran over.

``WORKITEM --> GIT`` is the newest arrow into ``git`` and carries one call,
``resolve_commit``. A ruled closure (``item transition --ruling --evidence``)
records the commit a maintainer's ruling rests on, and a plain transition
(``--evidence`` alone, IDEA_052) the commit it rests on; the domain resolves it
to a full hash before anything is written: a name that is no commit here is
refused, because evidence nothing can check is an assertion with a field name
(IDEA_019). Like every other reader of the module it treats "git could not
answer" as a refusal, never as a pass.

The four arrows into ``git`` before it were drawn late. The module has been imported by
``core/rules``, ``core/manifest``, ``domains/session`` and the telemetry host since
long before this document named it — the narrowing discussion below even
appeals to "``core/git`` for the worktrees placed beside it" — while the diagram
and the component table, which this document calls the authoritative map, left
it out. A dependency a reader cannot see is one a design argues from without
being checked.

``RULES → GIT`` is the newest of them and carries the most weight, because it is
how a gate screens **what landed rather than what announced itself**.
``privacy.clean`` used to read only the payload of an edit tool, so a write made
through a shell — a heredoc, a ``sed -i``, a ``cp``, a generator emitting a
document — reached history unscreened while the gate reported that nothing in
scope had been written (BUG_027). Widening the list of tool names could not fix
that, because the next route is not a tool name either. Reading the *staged
content* at the commit does fix it, for every route at once, including the ones
nobody has enumerated: nothing in a staged blob records which tool produced it.
The same asymmetry as everywhere else governs the unanswerable case — a commit
whose staged content cannot be read FAILS, because this is the one gate whose
subject cannot be recovered afterwards. Nothing un-writes an identifier out of
a published history.

The dependency carries two later corrections of the same shape, both of them
about asking git the RIGHT question rather than a plausible one. ``git -C <other> commit`` names a different repository's index, and the gate read the
call's own and vouched for the commit anyway, so the repository is now resolved
from the command before either half of the rule runs (BUG_048). And a
transition hands the rule an empty payload, so at the review boundary named by
six machines it had no subject at all and screened nothing — it now reads what
this session would put into its base branch, through the same ``_changed_set``
union three other end-of-phase gates already use (BUG_047).

**A change sent from one worktree to another** (:need:`DEC_ADR_046_D14`). ``patch_of`` is what some files of
a working tree differ by from a commit, new and deleted ones included. It reads them through an index of
its own in the git folder, which it removes, so the session's index is never touched.
``patch_touches`` asks ``git apply`` which files a patch touches, and what else than lines it does to
each of them: so what is checked is what git will do, and a refusal names the right file. ``apply_patch``
puts it into the working tree, whole or not at all, or only says whether it fits. ``lines_added`` are its
added lines by file, for the privacy scan. ``changed_since`` names every file a session changed since its
branch left the base, committed or not.

Conventions every command keeps
===============================

The CLI is the whole API. Hooks are shims that call it, agents are instructed
to call it, and a human debugging a wedged state calls the same commands.
Nothing reaches the engine another way.

Conventions
-----------

- Every command accepts ``--json`` and prints a machine-readable result.

- **Every command that resolves a session takes it as ``--id <id>``** (IDEA_042).
  One flag, inherited from one shared parent parser, so the synopses below
  leave it out. "Resolves a session" is decided by the code path, not the
  name: the ``session`` and ``pipeline`` subcommands that act on one session,
  ``check``, ``context``, ``doctor``, ``override``, ``standdown``, and every
  ``guidelines`` subcommand, since each reads the session's worktree as the
  tree in hand. ``session start --id`` (the id a new session registers under)
  and ``session resume --id`` (the session to pick up) are their own flags; the
  ``hook`` command takes none, because a hook is identified by its payload.
  ``--id`` outranks ``INVARIANT_SESSION_ID``, which stays a silent working
  fallback for scripts that export it, and the variable outranks the host
  binding and the working directory as before (state_model.md,
  "Attribution"). Both given and naming different sessions is REFUSED with
  exit 2, naming both, before anything is read or recorded. No message,
  oracle step or shipped agent text offers the variable as a command line to
  copy: a Claude Code permission rule matches a command by its prefix, and
  ``Bash(invariant:*)`` covers ``invariant <command> --id <id>`` where a line
  starting with an assignment raises a prompt on every call. A test walks the
  parser and fails when a command whose code path resolves a session lacks
  the shared flag.

- Exit codes: ``0`` clean, ``1`` a gate failed or a transition is illegal, ``2``
  usage error, ``3`` state store problem, ``75`` not run: another heavy run had
  the turn all the while, so run it again (:need:`DEC_ADR_046_D18`). ``pipeline
  run`` answers with its command's own code. A gate failure and a crash are never
  the same code, because a shim must be able to tell them apart.

- Every command that mutates state is idempotent where that is meaningful, and
  says so in ``--help`` where it is not.

- **A blocking gate that did not apply is reported; a gate that passed is
  not.** Without ``--verbose`` the verdict stream carries failures and
  ``block``-level skips, and drops plain passes and advisory skips. A skip and a
  pass are different facts — a pass has vouched for something and a skip has
  not — and collapsing them is how a blocking gate going inert stayed
  invisible (BUG_020). A ``block``-level skip renders as ``[skip:BLOCK]`` and is
  counted separately in the transition summary, because a rule the project
  chose to enforce going inapplicable is news about that project's own
  enforcement. Advisory skips stay behind ``--verbose``, where there is nothing
  to act on.

  **A skip states the limit that applies to the call it is answering about.**
  Rendering it separately is only half the job: a skip carrying a reason that
  is untrue of this call, or no reason at all, reads as a pass to the one
  reader who could act on it. ``privacy.clean`` returned one sentence — "nothing
  in privacy scope was written here" — on every route including the
  shell-mediated write it was false about, and the three rules keyed on the
  same "is this an edit tool" predicate returned a bare N/A whose default text
  is "not applicable here" (BUG_027). Both are now route-specific.

- No command ever writes to the repository outside the state root, **the
  stores the manifest declares** (``items.path``, ``paths.memory``,
  ``paths.reports``, ``paths.sweeps``), the generated files the manifest declares
  and the host assets the host adapter installs (both classes below). One
  command commits what it wrote: ``sweep run``, its own record and the items it
  filed, and nothing else.

  This was once a flat list of three exceptions. ADR-002 D4 generalised it
  rather than adding a fourth, and the reason is worth stating: an enumeration
  grows on every feature, and the second exception is always easier to justify
  than the first. Expressed this way, a feature that needs a writable location
  adds a manifest key — which is visible in ``config show``, reviewable in the
  manifest diff, and exempt from session isolation by the same mechanism that
  already exempts the backlog — instead of quietly widening a guarantee.

  **A third class: generated files the manifest declares** (ADR-012 ruling
  13). The guidelines domain renders files from the project's ruleset, and
  those files are neither state nor a store: ``guidelines.checklist``, the
  managed blocks in ``guidelines.instruction_files``, and the ratchet baseline
  ``guidelines.baseline``. Only the commands that generate them write them:
  ``guidelines render`` the first two, and ``guidelines baseline --record`` and
  ``--prune`` the baseline. The engine never writes one at the landing; the
  gates only read them. In an instruction file the class is only the text
  between a block's markers; every other line is the project's, and render
  never rewrites it.
  Unlike a declared store, a generated file is **never exempt from session
  isolation**. A render goes through the session's branch and its review
  like any edit, and ``guidelines render`` and ``guidelines baseline`` refuse a
  target that ``session.exempt_paths`` or a declared store would exempt. A store is exempt
  because it holds data every session touches. A generated file is a
  projection of policy, and an unreviewed write to it is a policy change
  nobody reviewed. The two other ways to do this were rejected (ADR-012,
  Alternatives). Printing the text for an agent to write would make fixing
  drift a model's act. Declaring the files as stores would land them
  unreviewed.

  **A fourth class: host assets.** The host adapter installs files where
  its host reads them: for Claude Code, the hook shims under
  ``.claude/hooks/``, this library's entries in ``.claude/settings.json``
  (``records.hooks: repo``) or ``.claude/settings.local.json`` (``local``),
  and the managed agents, commands and skills under ``.claude/``. Only
  ``init`` (when the user says yes), ``hooks install``, ``agents install`` and
  ``assets install`` write them, and ``uninstall`` removes them. Under
  ``local`` each file is listed in the clone's ``.git/info/exclude`` and
  recorded in a receipt in the state root (ADR-014 D11). In the settings file
  the class is only the entries the library wired; every other key is the
  project's. A managed
  asset an operator has edited is the operator's and is never rewritten
  unasked ("A managed file the operator has edited", below). Unlike a
  generated file, a host asset is a host's own wiring rather than a
  projection of the project's policy, so it stays exempt from session
  isolation under the default ``session.exempt_paths`` (``.claude/*``), as
  ADR-012's A6 ruling 3 keeps it.
  Which host, and so which locations, is the manifest's ``host.kind``.

  One store sits outside every repository and so outside this rule: the
  oracle's user-level directory (``$INVARIANT_HOME``, else ``~/.invariant``;
  ADR-007). It holds which projects exist, plus the watcher's derived
  snapshot, alert ledger and log, and nothing of any project's. Only ``init``,
  the SessionStart hook and the ``oracle`` commands write it. Two files lie
  outside both: ``oracle install`` writes, and ``oracle uninstall`` removes, the
  LaunchAgent plists under ``~/Library/LaunchAgents``, the watcher's and,
  with ``--web``, the web page's (ADR-007 D17, ADR-008 D15).

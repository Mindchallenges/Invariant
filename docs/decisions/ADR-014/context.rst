ADR-014: Context
================

Adopting invariant commits its files to the repository it governs. The
manifest and host assets go under ``.claude/``, and the docs and backlog go
under the configured paths. Four documentation repositories (Sphinx,
sphinx-needs) must keep their content their own, so none of that may land in
them. IDEA_040 records the requirement, the two layouts already tested and
rejected, and the open questions this record settles.

What was run to write this
--------------------------

Every claim below is labelled in one of three ways. **Run** means it was
exercised on 2026-11-05 in throwaway repositories in a scratch directory,
with ``INVARIANT_HOME`` pointed at that directory so the real index was never
written. **Read** means it was read in the code at a3171c7. **Reasoned**
means it was neither run nor read.

- **A store spike.** The engine at this commit, unmodified, with two
  functions replaced from outside: ``Manifest.find_root`` and ``Manifest.load``.
  The manifest was read from a separate git repository, and the store-owned
  path keys were rewritten to absolute paths at load. Run in the spike: ``config show``, ``doctor``, session start and isolate, the read-first gate, ``item new``,
  a landing in the docs lane, merge and teardown. Afterwards the repository's
  history held only the project's own commit, its tree held only its own
  files, and no worktree remained.
- **Git probes.** These covered root commits under moves, worktrees, shallow
  clones and merged histories. They checked whether a local config value
  survives a move, is shared by worktrees and is copied by a clone. They
  covered origin URL spellings and pull states (behind, diverged, unreachable).
  They tested a fast-forward over a moved base, store git hooks firing from a
  linked worktree, and a path-filtered history export.
- **Host probes.** Claude Code 2.1.291 in print mode, with hooks from
  ``--settings``, from project settings, from a user config directory and from
  ``--plugin-dir``.

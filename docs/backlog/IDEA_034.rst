Ideas from IDEA_034
===================

.. idea:: A sweep can opt in to filing its baseline's reds, grouped and capped
   :id: IDEA_034
   :status: proposed
   :priority: low
   :effort: M
   :area: domains/sweep

   ADR-010 ruling 7 makes the first sweep on a branch a baseline that records
   and files nothing, and that stays the default. Its consequence: a project
   that adopts the sweep with a large pre-existing red set never sees those reds
   as items — only reds that are new after the baseline are filed. Observed
   2026-10-27 on a downstream iOS project whose baseline held 845 failing
   tests; that set is now triaged by hand, outside the backlog the sweep keeps
   for everything after it. The proposal: an opt-in — a manifest setting under
   the sweep's schedule, or a ``sweep run`` flag — that files the baseline's reds,
   grouped and capped so hundreds of reds do not flood the backlog, and keyed
   by ``sweep_key`` so later sweeps never double-file them.

   **Acceptance:**

   - With the opt-in off (the default), a baseline sweep files nothing,
     exactly as today.
   - With it on, a baseline sweep with N failing tests files a bounded number of
     items: one per test class or suite (each listing its failing tests), or one
     umbrella item with a checklist — never one item per test once N is large.
   - Every failing test in the baseline is claimed by exactly one filed item's
     ``sweep_key`` set, so the next sweep reports it as still broken and files
     nothing new for it.
   - Re-running a baseline sweep with the opt-in on, against open items that
     already claim those keys, files nothing.
   - The sweep record's ``filed`` list names every item the baseline filed.

   **Architecture sketch:**

   - ``domains/sweep`` — a baseline branch of the filing step that groups failing
     ids (by class/suite from the test identity, else one umbrella) and caps the
     item count; reuses the existing dedup against open items.
   - ``core/sweep`` — the grouping and cap as a pure function beside the diff.
   - Manifest / CLI — one documented key (docs/architecture/manifest.md) or one
     flag (docs/architecture/cli.md); an ADR-010 amendment recording that ruling
     7 gained an opt-in.

   **Risks / open questions:**

   - ``sweep_key`` today is one key per item (``test:<id>``, ``flaky:<id>``,
     ``suite:red``); a grouped item must claim many keys. Decide whether an item
     carries a key list, or the group gets its own key (``class:<name>``) and the
     dedup learns that it claims its members.
   - Grouping depends on the adapter exposing a class/suite from a test id;
     where ``failing`` is null (adapter cannot read identities) only the umbrella
     form is possible.
   - Cap shape: a fixed limit with the overflow folded into the umbrella, like
     ruling 8's ``suite:red`` past the re-run cap.
   - Setting or flag: a flag is one-shot and fits a one-time baseline; a setting
     would also apply to a new branch's baseline.

   **Why now / why this tier:**

   Parked by the user's call: the default stays, the pain is one-time per
   adopting project and has a manual workaround, and the dedup-shape question
   should be settled before anyone builds it.

   **Related.** :need:`IDEA_032 <IDEA_032>` (the sweep, done) and ADR-010
   (docs/adr/ADR-010-whole-suite-evidence-moves-to-a-scheduled-sweep.md),
   rulings 7 and 8; the sweep's filing and dedup in docs/architecture/state_model.md,
   "Domain: sweep".

.. idea:: Launched windows end with Claude, and invariant flags hosts in a polluted environment
   :id: IDEA_035
   :status: done
   :priority: medium
   :effort: M
   :tier: 5
   :area: hosts/claude_code_launch, cli/main, oracle/scan, oracle/signals

   **Shipped 2026-10-28** (commit e3baef8).

   Two leftovers of how Claude windows get started cost the user every day.
   First, a window invariant launches (``session handoff``, ``oracle start-session``, the dashboard's terminal step) types ``cd <main> && env -u … /bin/sh <launch file>`` into a Terminal ``do script`` login shell, so when
   Claude exits the shell remains and the window stays at a prompt (BUG_100's
   leftover, for every launched window). Second, a host started under a
   polluted environment, from a Terminal.app that was itself started from a
   Claude tool shell before BUG_068 and BUG_069's scrub fix, inherits
   ``COLORTERM=truecolor`` and ``CLAUDE_CODE_CHILD_SESSION=1``. Observed on such
   hosts: Terminal.app, which has no 24-bit colour, renders large white or
   inverse blocks; Claude says "Transcript saving is off"; Claude Code writes
   no per-process record, so the panel cannot offer Close (BUG_099) and
   activity and transcript tracking degrade (BUG_096). Nothing in invariant
   tells the user, and the cure is simple: quit Terminal.app fully and
   relaunch it from the Dock. The proposal: (a) make the typed launch line
   ``exec env -u … /bin/sh <launch file>``, so the tab's shell is replaced and
   the window ends when Claude exits; (b) a ``doctor`` row and/or an oracle
   signal that names a host running with an inherited ``COLORTERM=truecolor``
   or ``CLAUDE_CODE_CHILD_SESSION``, with that remedy.

   **Acceptance:**

   - A window opened by ``session handoff``, ``oracle start-session`` or the
     dashboard's terminal step closes (or reports itself finished, per the
     user's Terminal profile) when its Claude exits; no shell prompt remains.
   - A launch that fails before Claude starts still leaves the by-hand line
     usable, and the existing successor watch still reports the failure.
   - On a machine with a Claude host whose own environment carries
     ``CLAUDE_CODE_CHILD_SESSION`` or ``COLORTERM=truecolor`` inherited from its
     terminal, ``invariant doctor`` prints a ``warn`` row naming the host and the
     remedy (quit Terminal.app fully, relaunch from the Dock); with no such
     host the row passes. The row never sets the exit code.
   - The oracle shows the same finding on that host's row (an info-level
     signal or a reason line on its card), so the user sees it from the phone.
   - Variables Claude Code sets for its own tool shells never trip the check:
     ``doctor`` run from a clean host's tool shell reports clean.

   **Architecture sketch:**

   - ``hosts/claude_code_launch`` — the typed line (``plan_launch``, docs/architecture/oracle.md "Start a session
     (IDEA_030)"; the line cli.md shows under ``session handoff``), now
     ``exec``-ed.
   - ``doctor`` (docs/architecture/cli.md "Setup") — one warn row.
   - ``oracle/scan`` / ``oracle/signals`` — read the host process's environment
     once per verified pid (with the 60 s fact cache) and carry a flag the
     panel words.

   **Risks / open questions:**

   - The colour cause is inference, not proven read-only: the correlation
     between ``COLORTERM=truecolor`` under Terminal.app and the white blocks was
     exact across the open windows, but no controlled toggle was run.
   - Reading another process's environment on macOS (``ps eww``) may be limited
     to the user's own processes and may be truncated; the check must judge
     the ``claude`` process's own environment, never ``doctor``'s, since Claude
     sets markers on its tool shells.
   - ``exec`` changes what a user sees when Claude crashes at start: the window
     vanishes with the error. The launch file may need to pause on a
     non-zero exit.
   - Whether a Terminal profile set to "don't close" keeps a finished window;
     that is the user's setting and fine to leave.

   **Why now / why this tier:**

   Medium value (every launched window, and the hidden cause of BUG_099 and
   part of BUG_096), small to medium effort in two known places; T5, scheduled
   by the user after the current oracle batch.

   **Related:** BUG_098 (Close leaves the tab open), BUG_099 (no record, no
   Close), BUG_100 (handoff leaves a prompt), BUG_092, BUG_093, BUG_094,
   BUG_095, BUG_096 (current oracle batch), BUG_068 and BUG_069 (launcher
   environment scrub, fixed: the source of the polluted Terminal.app),
   IDEA_027 (control panel), IDEA_030 (start a session, the launcher).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: built in session 675189e4
        forced: false
      - from: accepted
        to: in_progress
        reason: built in session 675189e4
        forced: false
      - from: in_progress
        to: done
        reason: shipped in e3baef8 (session 675189e4)
        forced: false

.. idea:: Whole-suite and sweep evidence for every declared ecosystem, not only the primary
   :id: IDEA_036
   :status: proposed
   :area: domains/pipeline,domains/sweep,core/rules
   :priority: medium

   **Context:** ADR-013 (BUG_097's fix) routes a scoped ``pipeline test`` or
   ``pipeline coverage`` to the declared ecosystem that owns its selectors, so a
   second ecosystem's red and scoped runs can be recorded and read by their own
   adapter. It deliberately leaves the WHOLE-suite surfaces with the primary
   ecosystem (ADR-013 D6):

   - ``pipeline test`` and ``pipeline coverage`` with no ``--selector`` run the
     primary's ``commands.test`` / ``commands.coverage`` only.
   - ``invariant sweep run`` runs, re-runs and reads the primary's suite only
     (``domains/sweep.py``, the adapter from ``manifest.primary_ecosystem``).
   - ``test.all_pass`` reads the last recorded run, whichever ecosystem it was.

   So in a ``[python, node]`` project nothing ever demands, or records, that the
   node suite is green as a whole, and under a sweep cadence a node file's
   advisory coverage row is "held by the sweep" that never measures it. Nothing
   here is lowered by ADR-013 (before it, the second ecosystem could not be run
   at all), but the gap is real.

   **Proposal:** whole-suite evidence for every declared ecosystem. Open
   questions: one record per ecosystem in ``test_runs`` and how ``test.all_pass``
   reads several (every declared ecosystem's last full run green, not the last
   run alone); whether ``pipeline test`` with no selector runs each ecosystem in
   turn or takes ``--ecosystem``; how a sweep record keys findings per ecosystem
   and which adapter re-runs a red alone. Node coverage stays unreadable until
   :need:`BUG_018 <BUG_018>`.

   **Related:** :need:`BUG_097 <BUG_097>`, ADR-013, ADR-010, :need:`BUG_031 <BUG_031>`.

.. idea:: The oracle closes background-work count-downs from the host transcript
   :id: IDEA_037
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 5
   :area: oracle/scan, oracle/signals, oracle/attention, hosts/claude_code

   **Context:** :need:`BUG_094 <BUG_094>`'s fix (session 980e0254, not yet merged)
   adds a per-host background ledger to the oracle attention record. It counts
   up when Claude Code launches an async Agent or a background Bash command
   (PostToolUse) and counts down when a UserPromptSubmit starts with the
   task-notification tag. Measured on local transcripts, about 56% of task
   notifications (334 of 594) arrive while a turn is already running, as
   queued-command attachments, and fire no UserPromptSubmit, so the ledger
   misses roughly half its count-downs. The user therefore ruled that the
   ledger lapses after ``stuck_minutes`` (20) without host activity. The
   accepted cost: a hung background agent is never flagged ``stuck``; it falls
   back to idle after 20 minutes of silence. Hung background commands are
   still flagged through Claude Code's per-process status "shell".

   **Proposal:** the oracle scan closes ledger entries from the host's
   transcript. A new ``HostProbe`` method, used by ``oracle/scan``, checks the
   ledger's open ids against the task-notification text in the tail of the
   host's main transcript and closes the entries it finds there. Once
   count-downs are reliable, the ledger can lapse at ``orphan_idle_minutes``
   instead of ``stuck_minutes``, and a background agent silent past the stuck
   threshold is flagged ``stuck`` like a mid-turn host.

   **Acceptance:**

   - A background agent whose task notification arrives mid-turn (queued, no
     UserPromptSubmit) no longer counts as in flight on the next scan.
   - A host whose only remaining work is a background agent silent for more
     than 20 minutes is flagged ``stuck``, not idle.
   - A background agent that finishes normally never produces a ``stuck`` flag.
   - A scan with no probe, or a transcript that cannot be read, behaves as
     today (ledger lapse at ``stuck_minutes``), never worse.

   **Architecture sketch:**

   - ``HostProbe`` (ADR-007 D11) gains a transcript-tail read for notification
     ids; the Claude Code host implements it, the scan only joins.
   - ``oracle/scan`` and ``oracle/signals`` (docs/architecture/oracle.md, "the scan,
     the signals and the recommendations", "Mid-turn").
   - The attention ledger from BUG_094 (``oracle/attention``).

   **Risks / open questions:**

   - New probe contract: needs an ADR amending ADR-007's probe/scan contract
     (D11).
   - How far back the tail read must go, and its cost per scan across many
     hosts.
   - The task-notification text format is Claude Code's, not ours; a format
     change silently reverts to today's lapse behaviour.
   - Depends on BUG_094's ledger landing first.

   **Why now / why this tier:**

   Closes the one cost the user accepted in BUG_094's fix; medium value
   (hung background agents are a real but occasional case), M effort with an
   ADR, so tier 5.

   **Related:** :need:`BUG_094 <BUG_094>` (parent), :need:`BUG_096 <BUG_096>`
   (subagent transcripts, same session), ADR-007.

.. idea:: The node adapter reads JS/TS for guideline pattern and boundary checks
   :id: IDEA_038
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 5
   :area: adapters/node, domains/guidelines

   **Context:** IDEA_031 A3 adds the guideline checkers per ecosystem adapter: the pattern kind, which matches within a chosen region of a file (``in: code``, ``comments`` or ``strings``), and the boundary kind (import layering). Both need the adapter to know the language: the pattern kind needs a lexical mask that separates code, comments and string literals, and the boundary kind needs the file's import references. By user ruling (IDEA_031 A3, DN-9), A3 does not build these for the node adapter, so on a node file neither check kind can give a verdict.

   **Proposal:** the node adapter gains a JS/TS lexical mask (line and block comments; single-, double- and template-literal strings, including template substitutions; regular-expression literals where they can be told from division) and relative-import references (``import ... from './x'``, ``export ... from``, ``require('./x')``, dynamic ``import('./x')``), resolved to project paths. With them, a guideline pattern scoped to ``code``, ``comments`` or ``strings`` and a boundary rule both work on ``.js``/``.ts`` files.

   **Acceptance:**

   - A pattern rule with ``in: comments`` matches text inside a ``//`` or ``/* */`` comment in a ``.ts`` file and not the same text inside a string or code.
   - A pattern rule with ``in: strings`` matches inside single-quoted, double-quoted and template-literal strings, and not inside a ``${...}`` substitution's code.
   - A boundary rule forbidding one directory from importing another reports a relative ``import``, ``export ... from``, ``require`` or dynamic ``import()`` that crosses it, naming the file and line.
   - A file the lexer cannot read confidently gets no verdict that reads as a pass; the check reports it as unchecked.

   **Risks / open questions:**

   - Regular-expression literals versus division is the classic JS lexing trap; a regex-first lexer may need a conservative fallback.
   - Whether bare package specifiers or path aliases (tsconfig ``paths``) count as references in v1, or only relative paths.
   - Node coverage is still unreadable until BUG_018; this idea does not depend on it, but a node-heavy adopter will want both.

   **Why now / why this tier:** Low-to-medium value and not scheduled: it matters only to projects that declare node and write guideline rules for it (Heap's web side, per ADR-013). A follow-up to IDEA_031 A3, filed so the gap DN-9 leaves is on record.

   **Related:** IDEA_031 (A3), ADR-013, ADR-012, BUG_018, BUG_103 (the stacked-ecosystem lexer mismatch on the coverage floor).

.. idea:: Draft an agent overlay from a hand-edited installed copy
   :id: IDEA_039
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 5
   :area: cli/agents, agents overlays

   **Context:** Since IDEA_031 A6.1, ``agents install`` skips a hand-edited installed agent copy and names it, with the fix "move the edit into an overlay" (BUG_106 keeps the edit; BUG_051 stopped assets install destroying it). Moving the edit is manual today: the operator has to compare the copy with the current render, find which anchored sections changed, and hand-write a ``version: 1`` overlay against those anchors. That is tedious and easy to get wrong, and downstream adopters carrying edited copies (Heap B4, unblocked by A6) hit it first. By A6 ruling 13 no migration helper shipped in A6; the ruling asked for it to be filed as its own idea.

   **Proposal:** a command that drafts an ``agents.overlays`` file from an edited installed copy, for example ``invariant agents overlay --draft <name>``. It diffs the installed copy against what ``agents install`` would render now (source plus any existing overlay), maps each difference to the section anchors ``invariant agents show <name> --sections`` lists, and prints one operation per changed section in overlay schema v1: ``replace`` for a changed section, ``append`` where the edit only adds text at a section's end, ``insert_after`` (with a new id) for a section the copy adds, and ``description_append`` for a description that only grew. It writes nothing to the manifest. The operator reviews the draft, saves it under the ``docs/agents/<name>.yaml`` convention and names it in ``agents.overlays``; the next install then renders the same text and the copy stops reading as edited.

   **Acceptance:**

   - On an installed copy whose one section was edited, the draft holds exactly one operation, against that section's anchor, and saving it as the agent's overlay makes ``agents install --dry-run`` report the agent current, not edited.
   - An edit that only adds text at a section's end drafts as ``append``; a new heading between two sections drafts as ``insert_after`` with an id that is not already a section.
   - An edit the schema cannot express (a changed ``tools``, ``model`` or other front-matter key, or text outside any anchored section) is named in the output as not carried over, and the command does not report the draft as complete.
   - An agent with no local edits drafts nothing and says so; an agent that is not in ``agents.library`` is refused by name.
   - The draft passes the same overlay validation and privacy screen the install applies before it is shown.

   **Risks / open questions:**

   - Whether the command only prints the draft or can also write it to the conventional path when asked; v1 printing only keeps it out of the manifest and policy files.
   - How an edit to a copy that already has an overlay is drafted: a fresh full overlay, or only the delta on top of the existing one.
   - An edit that straddles a section boundary may only be expressible as two ``replace`` operations; the draft should prefer correctness over the smallest overlay.

   **Why now / why this tier:** Medium value for a narrow group: adopters with edited copies, Heap B4 the first of them, once each per agent. Effort S to M, inside the agents install plan and renderer that A6 built, so tier 5. It is the follow-up A6 ruling 13 asked for.

   **Related:** IDEA_031 (A6 ruling 13; Heap B4), BUG_106, BUG_051, ADR-012 D8 and its A6 as-built notes, cli.md (agents install, agents show), manifest.md ("Agents: the library, the project's own, and overlays").

.. idea:: A project's records can live in a home store, outside its repository
   :id: IDEA_040
   :status: proposed
   :priority: high
   :effort: XL
   :tier: 3
   :area: core/manifest, hosts/claude_code, core/rules, session landing

   **Context:** Adopting invariant commits its files to the repository it governs: the manifest and host assets under ``.claude/``, and docs and backlog under the configured paths. That is wrong for a repository whose content must stay its own. The user wants invariant on four cloned git repositories that are themselves documentation projects (Sphinx, sphinx-needs), with invariant's own documents kept out of them entirely.

   **Status 2026-11-10: the store is init's default.** The user directed that the store becomes ``init``'s default home for a project's configuration and records, and that committing the configuration into the repository is the opt-in for sharing it (teammates, CI, pull-request review); sharing moves everything, one home at a time. The rulings and the design are :need:`DEC_ADR_020`: :need:`DEC_ADR_020_D1` the default, :need:`DEC_ADR_020_D3` sharing by ``store migrate`` and back, :need:`DEC_ADR_020_D8` invariant's docs project in ``invariant-docs/`` for new projects (removing :need:`BUG_118 <BUG_118>`'s second cause), :need:`DEC_ADR_020_D9` hooks and agents installed only when the user says so, per project, locally in a store project (nothing at user level; this amends ADR-014 D11 and its increment 3), and :need:`DEC_ADR_020_D7` the order: the switch lands after ADR-014's increments 3 to 7. invariant and Heap keep their in-repo layout as their choice to share (:need:`DEC_ADR_020_D2`). :need:`IDEA_048 <IDEA_048>` (a git-ignored ``.claude/``) is merged into this item: the store covers keeping the configuration out of git (:need:`DEC_ADR_020_D6`). The Proposal below is the original filing; where it says "opt in", ADR-020 supersedes it.

   **Proposal:** opt in per project to keep its invariant records in a store under ``~/.invariant``, the way a host keeps per-project data under its own home directory. invariant and Heap keep their in-repo layout.

   - One folder per project under ``~/.invariant`` (which already holds ``projects.json`` and oracle state), keyed on repo identity, because a path key breaks when the repo moves.
   - Each store is its own git repo. A remote is optional, so the user can link and share it or not; publishing stays off by default.
   - An optional pointer in the repo names the docs remote, so the store can be pulled at start. It is the one small file that lands in the repo. A repo that must stay untouched links from the home side instead.
   - Pull at start: an offline or failed pull starts from the local copy with a clear warning; a diverged local copy stops and asks the user, with no automatic merge.

   Out of v1: one home project listing several repos (see the shared-parent option below). It stays a possible later extension.

   **Interview rulings (2026-11-05):** the user wants the design fully configurable and generically designed. The design is split over two ADRs, both being drafted as Proposed: ADR-014 for the store (this entry) and ADR-015 for docs-repo gates (IDEA_041). These rulings supersede the Proposal above where they differ.

   - **Per-type locations.** Each record type gets its own location setting: manifest, architecture docs, backlog, guidelines, memory, reports, sweeps, hooks and agents. In-repo stays the default for every one.
   - **Repo-to-store mapping.** Any mapping: a store can serve one repo or many, and a repo names its store.
   - **Store location.** Any path, with ``~/.invariant`` as the default. Git is the only sync mechanism, with an optional remote. No pluggable backend.
   - **Config levels.** User defaults, overridden by the store, overridden by an optional repo pointer, with provenance reported for each setting. The repo level is never required.
   - **Repo identity.** The normalised origin URL, falling back to a generated ID kept in the repo's local git config (not committed).
   - **Multi-repo sessions.** Designed now so nothing blocks them, built later. The first build is one repo per session plus its store.
   - **Sync.** Configurable. Defaults: pull at start on, push after landing off, warn and continue when offline, stop on divergence.
   - **Landing.** The store lands first, then the repo. A half-landed state is recorded and finished on resume, with no rollback.
   - **Team use.** Before landing, the session's store changes are replayed on top of the remote; a same-file conflict stops the landing and is never auto-resolved.
   - **Privacy.** Every store commit is scanned before push, with the store's own config. A store with no remote may relax this.
   - **Migration.** One command moves a project's records into a store or back, keeping history.
   - **Hosts.** Host-neutral design; each host adapter wires itself. Claude Code first.

   **Options compared and rejected (tested 2026-11-05 on throwaway repos):**

   - Each repo separately, with invariant's paths moved to a hidden ``.invariant`` folder. This works today: doctor passed, session start and isolate worked, the docs folder was untouched; the full pipeline to merge and a real Sphinx build were not run. But ``.claude/`` and ``.invariant/`` still get committed to each repo, and init always scaffolds ``docs/architecture/overview.md`` into the Sphinx folder. Keeping those files out of git fails: the session worktree reports no ``.claude/invariant.yaml``.
   - A shared parent directory with the repos nested inside. Unsupported. Init and doctor succeed in a non-git folder, but session start cannot derive a base branch, and with ``--base`` given, isolate fails with "not a git repository". From inside a nested clone the walk-up finds the parent's manifest and fails the same way. Making the parent a git repo lets sessions run, but the worktree holds none of the clones. It would redefine what a project is across session and gate code.

   **Acceptance:**

   - A project linked from the home side, with no invariant file in its repo, runs a session from start through isolate, gates and merge. Afterwards its git history and working tree hold only the project's own changes, init has scaffolded nothing into its docs folder, and moving the repo to another path finds the same store.
   - The store is a git repo that works with no remote. Linking a remote makes it shareable, and nothing is pushed unless publishing was turned on.
   - With the pointer set, a fresh machine pulls the store before work starts. An offline or failed pull starts from the local copy and warns; a diverged local copy stops and asks, leaving both sides unchanged.
   - A session that changes the project and owes a doc update is held by the docs gate until the store carries that update, and clears it once it does. If only one of the project repo and the store lands, the operator is told which, and can finish the other without redoing the work.
   - Added 2026-11-05 from the interview rulings. The migrate command moves a project's records into a store and back again, and both directions keep each file's git history. Every record type's location can be set on its own, and the effective value of each setting is reported with the level it came from (user, store or repo pointer), with no repo pointer required.
   - Added 2026-11-05. A landing that stops after the store lands and before the repo does is recorded, and the next resume finishes the repo side without redoing or rolling back the store side. With a store remote, a same-file conflict while replaying the session's store changes stops the landing and changes neither side.
   - A project with the in-repo layout behaves as it does today, with each hook firing once. A repo that is not registered sees no output from any user-level hook.

   **Engine work known so far (from reading code, not run, unless noted):**

   - Manifest location is fixed at ``.claude/invariant.yaml``: ``MANIFEST_RELPATH`` in ``core/manifest.py`` and ``Manifest.find_root``, 28 references across core, CLI and oracle. Absolute store paths already resolve (``Manifest.path_for``; tested).
   - Hooks and agents: ``hosts/claude_code.py`` wires ``$CLAUDE_PROJECT_DIR/.claude/hooks`` and installs agents into the repo's ``.claude``. They would move to user-level host settings.
   - Gates that read the branch: ``_docs_updated`` in ``core/rules.py`` looks for changes under the docs root in the session diff, which a home store never appears in. The baseline gate's base-copy reader, also in ``core/rules.py``, reads the manifest from the base branch through ``MANIFEST_RELPATH``.
   - A session changes a project repo and a docs repo, so landing has to handle one succeeding without the other.
   - Docs-only projects: doctor fails on unset ``commands.build`` and ``commands.test``. Moved to IDEA_041 (docs ecosystem adapter, commands derived from CI) on 2026-11-05.

   **Build order agreed:** (1) an ADR (now ADR-014; docs-repo gates split out to ADR-015 and IDEA_041) settling manifest lookup, the docs gate over a home store, pull rules and partial landing, before any code; (2) manifest lookup and host wiring, proven on one of the four repos; (3) move stores and adapt gates; (4) later, multi-repo sessions over one store, which ADR-014 designs for but the first build does not ship.

   **Risks / open questions (for ADR-014):**

   - Resolved 2026-11-05: repo identity is the normalised origin URL, falling back to a generated ID in the repo's local git config. Still for ADR-014: the store folder is any configured path, so a derived default folder name must not carry the URL or a username.
   - Resolved 2026-11-05, moved to IDEA_041: the docs adapter declares coverage not applicable, explicitly. BUG_002 and BUG_064 handled gates inapplicable to a docs-only change, not to a docs-only project.
   - Added at filing, still open after the 2026-11-05 interview (the team-use replay ruling covers landing, not in-session isolation). How sessions isolate inside a store: one store serves parallel sessions, but it is not checked out per worktree, so the isolation gates and the own-file-set check have no tree to judge.
   - Added at filing, still open. Attribution: ADR-011 re-roots a hook only for a path matching a registered live worktree, so a read or edit in a store path names no session. ``docs.read_architecture`` depends on this.
   - Resolved 2026-11-05: every store commit is scanned before push with the store's own config; a store with no remote may relax this. Still for ADR-014: where that scan sits relative to the project's commit and review-boundary screening.
   - Added at filing, still open. Whether ``items.exempt`` (BUG_032) and "Declared stores are writable stores" still hold for a store outside the repo, and whether the oracle's index, keyed by state root, is affected. Runtime state already sits in the git common directory, outside the tree.

   **Why now / why this tier:** The user prioritised this as the next work, to adopt invariant on the four repos. Tier 3 because it redefines where a project's records live across manifest, hosts, gates and landing: effort XL and multi-phase.

   **Related:** :need:`DEC_ADR_020` (the store as init's default, sharing by commit), :need:`IDEA_048 <IDEA_048>` (merged here), ADR-014 (the store, being drafted), ADR-015 and IDEA_041 (docs-repo gates, same adopters), ADR-011 and BUG_040 (cross-project recording), ADR-013 (per-ecosystem commands; the Sphinx build is now IDEA_041's adapter), BUG_032, BUG_072 (exempt stores), installation.md ("Several projects, one machine"), overview.md ("Where things live at rest"), manifest.md ("Declared stores are writable stores", "Resolution order"), state_model.md ("Attribution"), oracle.md (``ProjectIndex``).

.. idea:: Docs repositories get gates: a Sphinx adapter, commands derived from CI
   :id: IDEA_041
   :status: proposed
   :priority: high
   :effort: L
   :tier: 2
   :area: adapters, core/manifest, domains/sweep, core/rules, setup

   **Context:** invariant's gates assume a code project. A documentation repository has no test suite or coverage in that sense: doctor fails on unset ``commands.build`` and ``commands.test`` (IDEA_040, "Engine work known so far"), and no adapter knows what a build or a test means for a Sphinx project. The first adopters are the user's four Sphinx and sphinx-needs documentation repositories, the same ones IDEA_040 moves records out of. Their CI already defines how each one is built and checked, but invariant has no way to read that and has to be told by hand.

   **Proposal:** a docs ecosystem adapter, gate commands proposed from the repo's own CI and kept current, and a time budget that moves a heavy full run to the scheduled sweep. Rulings from the user interview of 2026-11-05; the design is settled in ADR-015 (being drafted, Proposed), alongside ADR-014 for IDEA_040's store.

   - **A docs/Sphinx ecosystem adapter** (ADR-013's adapter contract). Build is a strict ``sphinx-build`` (warnings as errors). Test is a link check plus sphinx-needs validation. Coverage is not applicable, and the adapter says so explicitly, so the coverage gates report "not applicable" rather than failing or passing silently.
   - **CI derivation at setup.** invariant reads the repo's CI definition (GitHub Actions, GitLab CI, a Jenkinsfile and so on), proposes build and test commands, and the user accepts them into config. Gates run only accepted commands, never a derived one the user has not seen.
   - **An update command** reruns the derivation when the pipeline, setup or scripts change, and proposes the differences for acceptance. The user asked for this explicitly. The engine also detects drift between the CI inputs and what was last derived, and says so, so a stale derivation does not go unnoticed.
   - **Heavy tests.** Derivation measures how long the full run takes and judges whether a full run is needed per change. Above a configurable budget, the session gate runs only change-related tests and the full suite moves to the scheduled sweep. This generalises ADR-010's split from coverage to any suite past the budget.

   **Acceptance:**

   - One of the four documentation repos, with the docs ecosystem declared, passes doctor with no hand-written build or test command, and a session through gates and merge runs the strict build, the link check and sphinx-needs validation. Coverage gates report "not applicable, by the adapter", not a pass or a failure.
   - Setup on a repo with a CI definition proposes build and test commands drawn from it, and nothing is written to config or run by a gate until the user accepts. A rejected proposal leaves config unchanged.
   - After a change to the CI definition or a script it calls, invariant reports that the derivation is stale. The update command shows the proposed differences and applies only what the user accepts.
   - A suite whose measured full run exceeds the configured budget gates each session on change-related tests only and runs in full on the sweep; one under the budget keeps running in full per session. The budget and the measured time are both visible in config or status.
   - A warning-producing Sphinx build fails the build gate; a broken link or an invalid need fails the test gate, naming what failed.

   **Architecture sketch:**

   - A new adapter under ``adapters/`` implementing ADR-013's contract: ``default_commands``, ``parse_test_output`` for the link check and needs validation, and an explicit "not applicable" for coverage.
   - A CI reader per CI format feeding a proposal; accepted commands land in the manifest's ``commands.*`` (or ``commands.<eco>.*`` when the docs ecosystem is not the primary).
   - A record of what was last derived and from which inputs, so drift is a comparison, not a re-derivation.
   - Change-related test selection for docs (pages, needs and links touched by the diff), and the budget wired into ADR-010's cadence split.

   **Risks / open questions (for ADR-015):**

   - How generic CI reading can be: CI files call scripts, matrices and reusable actions. The ADR should say what is read, what is only reported as "could not derive", and that a partial derivation is a proposal, never a silent default.
   - What counts as a change-related test for docs: a link check is cheap per page, but sphinx-needs validation may need the whole project. Derivation has to judge this per repo.
   - How "coverage not applicable" sits with the coverage gates and ``sweep.no_full_run`` without becoming a general bypass for code projects.
   - Whether the docs ecosystem is ever a secondary one (``commands.<eco>.*``) or, in the first adopters, always the primary.
   - Measuring the full run's duration needs a full run at setup; on a heavy suite that is itself slow.

   **Why now / why this tier:** part of the same adoption as IDEA_040: the four repos cannot pass doctor or gate a session without it. High value; effort L because it spans a new adapter, CI reading across several formats with an accept-and-update flow, drift detection, and a generalisation of ADR-010. Tier 2 rather than 3 because it extends existing frameworks (adapters, the sweep) rather than redefining where records live.

   **Related:** IDEA_040 (home store; same adopters, sibling ADR-014), ADR-015 (being drafted), ADR-010 (whole-suite evidence moves to a scheduled sweep), ADR-013 (each declared ecosystem runs through its own adapter), IDEA_032, IDEA_036 (whole-suite evidence per ecosystem), manifest.md ("Adapters", "Several ecosystems", "A sweep cadence"), BUG_002, BUG_064 (gates inapplicable to a docs-only change).

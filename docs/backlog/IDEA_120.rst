Ideas from IDEA_120
===================

.. idea:: Oracle takes care of wasted storage and warns before the disk is full
   :id: IDEA_120
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: oracle,domains/session,hosts,oracle-app
   :affects: COMP_ORACLE_LEFTOVERS,COMP_ORACLE_WATCHER,COMP_ORACLE_SCAN,COMP_DOMAINS_SESSION,COMP_ORACLE_STARTPOLICY,COMP_CORE_SETTINGS_CATALOGUE,COMP_APP_SESSIONS
   :residue: Found after filing, 2026-12-30: one language tool's analysis cache in the user's home held about 118 GB in 11 million files, by a sample of 5 of its 256 folders, and grew for seven weeks. A size count of it ran for 25 minutes without an end, so the design measures by sampling or in the background. Cleared with the user's yes: files neither written nor read for a day, which was 97 percent in a trial. Files a running tool uses today were kept.

   **Ahead of the rest of the backlog** by the user's word of 2026-12-30, who gave it HIGH priority.

   **Problem:** on 2026-12-30 the computer's disk ran full in the middle of a task. From then on every command of every open conversation was refused. Nothing had warned, and the task stood still until the user freed space.

   **Found that day:**

   - The temporary folders of agent conversations held 38 GB in 259 folders, going back four weeks. Nothing clears them when a task ends.
   - Two folders held 22 GB of that, by size, as test copies of code and records. Deleting them gave back only 3 GB, since the copies shared their blocks (APFS clones). A size that is shown must therefore not promise what comes free.
   - Headless browsers that ended tasks had started were still running after three days.
   - Most of the disk in use (about 460 GB) lay where the user's own programs may not look.

   **User ruling (2026-12-30, given by question dialog):** Oracle deletes BY ITSELF the leftovers of ended tasks (test copies, temporary folders, worktrees) AND build caches, meaning what can be built or downloaded again (build data, old simulator files, package caches). Anything else that is large it only shows, with a button for each. It warns before the disk is full.

   **Proposed shape:** Oracle measures the free space and what the known places hold, tells which of them belong to ended tasks or can be made again, removes those by itself, lists the other large things with a button each, and warns in time.

   **What is there today:** ``session teardown`` removes a task's worktree; the app lists conversations and folders that outlived their task (``oracle/leftovers``, ADR-045 ruling 47); the reaper (ADR-042) ends invariant's own leftover windows. Nothing measures the disk, clears a temporary folder or deletes a cache.

   **Acceptance (draft):**

   - After a task has ended and the set time has passed, its temporary folders, test copies and worktree are gone with nothing asked, and what was removed can be read afterwards.
   - A build cache inside the agreed line is deleted by itself.
   - Anything else that is large is listed with a button for each and is never deleted without the press.
   - Nothing of an open conversation, no unsaved work and no record of invariant is deleted.
   - The user is warned at the agreed free space, before commands start to be refused.
   - A shown size is never presented as the space that will come free; what did come free is measured after.

   **Risks / open questions (to be settled by interview with the user in its design):**

   - Where the line of "a build cache" runs.
   - How long after a task's end its leftovers stay.
   - What is never touched: open conversations, unsaved work, anything outside the user's own account, and what else.
   - At what free space it warns, holds new starts, or cleans.
   - How agents are kept from filling the disk while they measure or test.
   - Whether processes that ended tasks left running (the headless browsers) are ended too. The ruling names files. A process may only be ended by its recorded id (:need:`DEC_ADR_042_D12`).
   - Deleting with nothing asked departs from the rule that every Oracle action is confirmed first (ADR-007, :need:`IDEA_012 <IDEA_012>`). The design record has to amend it for exactly what the ruling covers.
   - A wrong deletion cannot be undone, so what counts as a leftover must be proved, never guessed.

   **Design first:** an ADR, and a mockup the user approves for the new surface in the app (``oracle.new-surface-gets-a-mockup``).

   **Related:** :need:`IDEA_012 <IDEA_012>` (shows leaked worktrees and processes, with no alert), :need:`IDEA_027 <IDEA_027>` (the panel's clean-up controls; it took over :need:`IDEA_017 <IDEA_017>`), :need:`IDEA_118 <IDEA_118>` (the engine ends a session, the natural moment to mark leftovers), :need:`BUG_286 <BUG_286>` (a list that recommends closing a window in use: the kind of mistake that must not reach deletion), :need:`IDEA_121 <IDEA_121>` (the other idea of the same day; a conversation to be reopened must keep what it needs).

   **Why now / why this tier:** High value: a full disk stops every task of every project at once, without warning. Effort L: it needs new measuring and deleting, a record of what each task made, a new surface and a design record that amends an accepted rule (tier 2).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'the user, 2026-12-30: ''two ideas that I want to work on them with higher priority''; order chosen by dialog the same day'
        forced: false

Ideas from IDEA_121
===================

.. idea:: After a restart, Oracle runs again every task that was open
   :id: IDEA_121
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: oracle,hosts,domains/session
   :affects: COMP_ORACLE_CHAINSTEP,COMP_ORACLE_CHAIN,COMP_ORACLE_STARTSESSION,COMP_ORACLE_SCAN,COMP_ORACLE_WATCHER,COMP_HOSTS_CLAUDE_CODE_LAUNCH,COMP_HOSTS_MACHINE

   **Ahead of the rest of the backlog** by the user's word of 2026-12-30, who gave it HIGH priority.

   **Problem:** after the computer restarts, only part of the work that was open and running goes on. The rest stays where it was cut off until the user finds it and opens it again.

   **Proposed shape:** Oracle keeps a record of which tasks are open and running, and after a restart brings ALL of them back: queue jobs, those that ran side by side, and those opened by hand or in another way.

   **What is there today:**

   - The watcher and, where installed, the web page are user LaunchAgents with ``RunAtLoad`` and ``KeepAlive`` (ADR-007 D17, ADR-008 D15): they start again at login, not before it.
   - A start the queue's chain follows whose window is gone is reopened by itself with ``claude --resume``, at most three tries, 60 s, 5 minutes and 15 minutes after the loss (BUG_201, :need:`DEC_ADR_038_D19`). This is done for each followed start by itself, side-by-side tasks of a batch included, and a batch is kept on the ledger across a restart (ADR-046).
   - It is not done: for a session opened by hand or otherwise outside what the chain follows; while the chain is paused (the try is withheld, not spent); where no conversation id is recorded; or after the three tries.
   - The rule is about one lost window, not about a restart: nothing records what was open when the computer went down, and no window that the chain does not follow brings its own task back.
   - A chain that follows nothing and sees no open window starts the next queue entry after ten idle minutes (:need:`DEC_ADR_038_D21`), so after a restart new work can start in a project whose hand-opened task was cut off.

   **Acceptance (draft):**

   - After a restart and login, every task that was open and running before it goes on again, or opens, as the design settles, whether the queue started it or not.
   - A task that was not open before the restart (ended, closed by the user) is not brought back.
   - Each task brought back is told what it lost (background work, test runs, subagents), so it does not wait for a result that will never come.
   - The user is told what was brought back and what was not, and why.
   - No task is brought back twice, and nothing new starts in place of one that is still to be brought back.

   **Risks / open questions (to be settled by interview with the user in its design):**

   - What counts as open and running.
   - Whether each goes on by itself or only opens.
   - Several at once or in turn (memory, usage limits).
   - What happens to a task that waited on the user or on a dialog.
   - What of its background work and tests is lost and must be told to it.
   - How a planned restart is told from a crash.
   - What is said to the user.
   - What holds before login.
   - To verify in design: that process ids reused after a restart cannot make a lost window read as open.

   **Design first:** an ADR amending the lost-window rules of ADR-038; a mockup if the app gets a new surface (``oracle.new-surface-gets-a-mockup``).

   **Related:** :need:`BUG_201 <BUG_201>` (reopens a followed job; this widens it), :need:`IDEA_064 <IDEA_064>`, :need:`IDEA_098 <IDEA_098>` (tasks side by side), :need:`IDEA_060 <IDEA_060>` (the page reads and answers sessions), :need:`IDEA_078 <IDEA_078>` (only the user pauses the queue), :need:`IDEA_120 <IDEA_120>` (the other idea of the same day; its cleaning must not delete what a task to be brought back needs). Decisions: :need:`DEC_ADR_038_D10`, :need:`DEC_ADR_038_D17`, :need:`DEC_ADR_038_D18`, :need:`DEC_ADR_038_D19`, :need:`DEC_ADR_038_D21`.

   **Why now / why this tier:** High value: a restart today silently leaves part of the work standing. Effort L: it needs a new record of open tasks, restart detection, changes to the chain step, the host launch and what the app says, and a design record (tier 2).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'the user, 2026-12-30: ''two ideas that I want to work on them with higher priority''; order chosen by dialog the same day'
        forced: false

.. idea:: A terminal on the computer from Oracle, opened with a passkey
   :id: IDEA_122
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: oracle,oracle-app,hosts
   :affects: COMP_ORACLE_WEB,COMP_ORACLE_WEBSERVICE,COMP_ORACLE_DEVICES,COMP_ORACLE_SIGNERKEYS,COMP_HOSTS_TMUX,COMP_HOSTS_MACHINE,COMP_CORE_SETTINGS_CATALOGUE,COMP_APP_ADAPTERS,COMP_APP_SDK

   **Third in line**, behind :need:`IDEA_120 <IDEA_120>` (wasted storage) and :need:`IDEA_121 <IDEA_121>` (restart), by the user's choice of 2026-12-30, who gave it HIGH priority.

   **Problem:** away from the computer, the user has no terminal on it. Oracle shows the tasks and takes messages to open conversations, but anything that needs a command waits until the user is back at the desk.

   **The user's ask (2026-12-30):** "I needed terminal access on Oracle. It should ideally be able to set a public key on my host machine [...] and keep a private key on my phone or the remote device. Ideally in a password manager [...]. Then SSH to the host machine. I'm not sure about the technical difficulties of this on different operating systems, but we need to work on this, and it should keep everything on Tailscale network."

   **User rulings (2026-12-30, given by question dialog):**

   - The terminal is IN ORACLE and is opened with a passkey. The private key stays in the device's password manager (a synced keychain); the computer keeps the public key only.
   - Not a separate SSH app. Helping such apps with keys was offered as a second step and was not chosen.

   **Proposed shape:** the user registers a passkey for the terminal, opens a terminal from the Oracle app on a paired device over the private network, says yes with the passkey, and works in it. It can be left out as a unit and is off until the user switches it on.

   **Found on 2026-12-30, checked on the computer:**

   - The SSH that ships with its system (OpenSSH 9.9p2) lists the signature type made for passkeys in a browser, ``webauthn-sk-ecdsa-sha2-nistp256`` (``ssh -Q key-sig``), for a key of type ``sk-ecdsa-sha2-nistp256`` (both written here without their OpenSSH vendor suffix).
   - Nothing answers on port 22, so remote login appears to be off. Going through SSH would mean switching it on, for the private network only.
   - The installed Tailscale is the app from the store.

   **Found on 2026-12-30, reported and NOT tested:**

   - A web app cannot open a plain network connection and cannot read an SSH key from a password manager. A passkey it can use, but only to sign; the private key never leaves the password manager.
   - Whether the SSH server accepts a passkey's signature made in a browser, end to end. An unofficial guide says its settings must allow the type by name (``PubkeyAcceptedAlgorithms``). Sources named: OpenSSH's ``PROTOCOL.u2f``; its mailing list, September 2022.
   - Tailscale's own SSH server runs on a Mac only with the open source ``tailscaled``, not with the app from the store or the standalone app (tailscale.com/docs/concepts/macos-variants).

   **What is there today:** paired devices (:need:`DEC_ADR_008_D3`, :need:`DEC_ADR_008_D4`), a server that listens on the private network only (:need:`DEC_ADR_008_D1`) over HTTPS, and passkeys that sign (:need:`ADR-037 <DEC_ADR_037>`). Oracle opens no terminal and no shell.

   **Two ways to weigh:** a shell that Oracle's own program opens after the passkey's yes, or SSH behind the page with the passkey as its key.

   **Acceptance (draft):**

   - From a paired device on the private network, a passkey's yes opens a terminal on the computer, and commands typed there run and show their output.
   - The private key is never on the computer and never read by the app; the computer keeps the public key only.
   - Without the passkey no terminal opens, a paired device's access alone included; a request from outside the private network is refused.
   - Every open terminal can be shut at once, from any paired device and at the computer.
   - No agent can open a terminal or type into one.
   - With the feature off or left out, nothing listens for it and no screen offers it.

   **Risks / open questions (to be settled in its design, by a test first and by interview with the user):**

   - Which of the two ways, by what the test shows on each operating system of the computer and of the device.
   - A full shell can do everything the user can, so it goes around every rule that asks for a signature first (:need:`ADR-037 <DEC_ADR_037>`).
   - Today's design says that Oracle opens no shell: typing goes only into a window where an agent runs, and a shell-only tab is refused (:need:`DEC_ADR_029_D1`); the dashboard's run step is a subprocess with no shell and no stdin (:need:`DEC_ADR_007_D18`). The design record must amend this on purpose.
   - What limits it: a passkey at each opening; how long an idle one stays open; what the audit log keeps and what it must not (what is typed can hold secrets); one device at a time or several; how it is shut at once from anywhere.
   - How agents are kept from reaching it, given that they run as the same user on the same computer, and who may register or replace its passkey.
   - Only over the private network, never the open internet, and what refuses it otherwise.
   - What it opens: a new shell, or also a task's own window that runs already (tmux, :need:`DEC_ADR_042_D3`).
   - What stays when the phone sleeps or loses the network.
   - On a phone: keys such as Escape, Control and the arrows, copying and pasting, the size of the text.

   **Design first:** an ADR that amends the decisions above; a mockup the user approves before the new surface is built (``oracle.new-surface-gets-a-mockup``). Built as a plug-in feature.

   **Related:** :need:`IDEA_060 <IDEA_060>` (the page reads and answers sessions, never a shell), :need:`IDEA_121 <IDEA_121>` (what is open after a restart), :need:`IDEA_120 <IDEA_120>`.

   **Why now / why this tier:** High value: it lets the user act on the computer from anywhere on the private network instead of waiting to be at it. Effort L: a new surface in the app, a live two-way channel on the server, a passkey check of its own, support that differs by operating system, and a design record that amends a safety bound (tier 2).

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: 'the user, 2026-12-30, by dialog: a terminal in Oracle opened with a passkey, third in line behind IDEA_120 and IDEA_121'
        forced: false

.. idea:: One session carries a design change and the text that records it
   :id: IDEA_123
   :status: proposed
   :priority: medium
   :effort: M
   :tier: 5
   :area: domains/session,domains/pipeline

   A ruling made while designing has to be written down, and where a project's design lane may change design files only, one session cannot do both. That lane (a route of the project's own) has a step that refuses a session branch that differs from the main branch outside its design folder, and a session lands once. So a design change, and the plan or decision text that records its ruling, take two sessions. A managed project reported that one deliverable took it six sessions (proposal of 2026-12-05). Read from that proposal, not reproduced.

   **Proposed shape (not ruled):** one session carries a docs-lane increment and a design-lane increment, each under its own gates; or the step leaves out the paths that a recorded docs increment covers.

   **Interview owed before any design.** Nothing here is the user's ruling.

   **Acceptance (draft):**

   * A design change and the text that records its ruling land from one session, in one landing, with no force.
   * Each part still meets the gates of its own lane.
   * A path that neither the design increment nor a recorded increment of another lane covers is still refused, and named.

   **Open questions (for the interview):**

   * Which of the two shapes: increments of two lanes in one session, or a step that leaves out covered paths.
   * Whether the engine owes something, or only the project's own step does: what a step can learn today about which increment changed which path.
   * What "covers" means, so that a docs increment cannot be used to let any path through.
   * Whether it holds for any lane with a narrow path scope, not the design lane alone.

   **Why now / why this tier:** Medium value: it affects projects with a lane of narrow path scope, which pay an extra session for each such ruling (tier 5). Effort M is a guess.

   **Related:** :need:`IDEA_093 <IDEA_093>` (a multi-session item on one delivery branch), :need:`IDEA_107 <IDEA_107>` (another lane with a path scope), :need:`IDEA_105 <IDEA_105>` (parts with their own checks).

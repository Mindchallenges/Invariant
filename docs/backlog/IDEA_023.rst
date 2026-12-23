Ideas from IDEA_023
===================

.. idea:: Session Oracle web dashboard over Tailscale, with confirm-first actions
   :id: IDEA_023
   :status: done
   :priority: high
   :effort: L
   :tier: 3
   :area: oracle, cli/main

   **Shipped 2026-10-23** (commits 19be448, 33bdf8b, ccec29d; HTTPS via IDEA_026,
   commit 888af9b; fixes BUG_079, BUG_083, BUG_084). Verified live the same day: a
   phone paired over HTTPS on the Mac's tailnet name (the two older http-era
   pairings were revoked). The page auto-refreshed ("updated 6s ago"). From
   mobile Safari a confirm on a session row showed the exact argv, cwd and env,
   with Cancel first and a 120 s expiry; Run it returned the output page (exit 2
   in 3.2 s). The exit 2 came from the target project's own destination
   discovery (several simulators booted, no INVARIANT_DESTINATION_ID), not from
   the oracle.

   **The want.** You can watch and steer the Session Oracle (IDEA_012) from your
   phone while you are away from the Mac. Today the only dashboard is ``invariant oracle tui``, a terminal on the Mac itself, so a session that needs you while you
   are away is invisible until you get back. The shape is a small web page served
   from the Mac by the watcher, or by a sibling process under the same launchd
   agent (:doc:`oracle.md </architecture/oracle>`, "Shipped: the launchd agent").
   You reach it from your phone over your private Tailscale network. It shows
   everything the TUI shows and offers the same confirm-first actions (ADR-007
   D18), confirmed on the page.

   **Settled with the user (2026-10-22):**

   - **Hosting.** Local plus Tailscale. The page is served from the Mac, and
     session data never leaves your devices. Nothing on the public internet can
     reach it. This is the route chosen over a hosted site (IDEA_015) for now.
   - **Remote power.** View plus confirmed actions: the rows, states, signals and
     recommended commands of ``oracle tui``, and the same action kinds the
     recommendations produce (``info``, ``run``, ``terminal``, each confirmed on the
     page). It NEVER answers a Claude Code permission prompt. Those are still
     answered in Claude Code itself, for example through Remote Control.
   - **Auth.** The network is the gate: only devices on your tailnet can reach
     the page. On top of that, each device holds a token it stores on its first
     visit.

   **Acceptance:**

   - From your phone, over Tailscale, the page shows the same rows as ``oracle tui``, and a change shows up within 5 s.
   - A session waiting on you (a permission prompt or a question) is drawn red,
     as in the TUI.
   - Acting on a row shows the exact command, its cwd and the variables it adds
     before anything runs. A confirmed action runs exactly once, even if the
     confirm is sent twice, and the page then shows its output and exit status.
   - The page refuses the same steps the TUI refuses: a step on a row waiting
     on a prompt, a command that is not an ``invariant`` command, a cwd that does
     not exist, or a kind it does not know.
   - A device without the token gets nothing: no rows and no actions. A device
     off the tailnet cannot connect at all.
   - There is no path from the page that answers or approves a permission
     prompt.

   **Architecture sketch:**

   - The page reads the same ``assess`` document the TUI's ``dashboard.load``
     reads, and acts through the same ``actions`` refusal and dispatch. It adds a
     transport, not new rules.
   - A ``terminal`` step from the page opens a new host on the Mac through the
     handoff launcher, exactly as it does from the TUI.
   - This is the first network listener invariant runs, and the first time an
     action can be confirmed from outside the Mac's own terminal. ADR-007 calls
     the oracle read-only, and D18 assumes the person is at the Mac. This idea
     needs its own ADR, or a new decision in ADR-007, for the listener, the
     token and the remote confirm.

   **Related:**

   - IDEA_012 (parent): the oracle, the snapshot, the watcher, the launchd agent
     and the confirm-first actions this builds on.
   - IDEA_017 (sibling): extended actions (clean up, unstick). Once they ship,
     they should be offered from the page under the same confirm rules.
   - IDEA_015 (alternative, not chosen for now): a hosted website. It sends a
     redacted snapshot off the machine and is read-only. This idea keeps the
     data on your devices and adds actions.
   - IDEA_016 (alternative): a Claude artifact dashboard. It is also read-only
     and also off the machine.
   - IDEA_013 (possibly overlapping): phone push. The page shows a waiting
     session only while it is open on the phone, so push may still be wanted.

   **Risks / open questions:**

   - **Bind address.** Should the server listen only on the Tailscale
     interface, or on all interfaces (the wildcard address) and rely on the
     firewall plus the token? Binding to the tailnet address alone is the safer
     default, but it must survive the interface coming up after the launchd
     agent starts.
   - **Token issue and revoke.** How is a device's token issued (for example a
     one-time pairing code shown by an ``oracle`` command on the Mac), where is it
     kept on the Mac, and how is one device revoked without resetting the rest?
   - **CSRF and replay on action POSTs.** An action must carry proof that it
     came from the page's own confirm (a per-render nonce, single use, with a
     short expiry), so that a replayed or forged request runs nothing.
   - **Phone push.** Is IDEA_013-style push still wanted once the page exists?
     (Note: the brief named IDEA_014 here, but IDEA_014 is the status line;
     phone push is IDEA_013.)
   - A ``terminal`` step opens a window on a Mac nobody is sitting at. That is the
     point, but its successor watch and its failure output must reach the page.

   **Why now / why this tier:**

   The user asked for remote management directly, and the sessions are already
   driven remotely, so this is high value. It is L effort because of the trust
   boundary (listener, token, remote confirm), not the rendering. It is Tier 3
   because it adds a new external surface, a network listener, to the oracle.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: built in 19be448, 33bdf8b, ccec29d
        forced: false
      - from: accepted
        to: in_progress
        reason: built in 19be448, 33bdf8b, ccec29d; HTTPS via IDEA_026 (888af9b)
        forced: false
      - from: in_progress
        to: done
        reason: 'Shipped 2026-10-23: 19be448, 33bdf8b, ccec29d, HTTPS via IDEA_026 (888af9b), fixes BUG_079, BUG_083, BUG_084; used live from a phone over the tailnet'
        forced: false

.. idea:: Session Oracle knows every live host's pid from Claude Code's records
   :id: IDEA_024
   :status: done
   :priority: high
   :effort: S
   :tier: 2
   :area: oracle/scan, hosts/claude_code_launch

   **The want.** The oracle knows whether every running Claude Code host is
   alive, not only the ones that have written an attention record. Today a
   host's liveness comes from the pid in its attention record, and a host that
   has not written one since the Notification hook was installed has no pid, so
   it reads ``alive = null`` (oracle.md, "Host liveness"). On 2026-10-22 that was
   most of the orphan hosts on this Mac, some with up to 16 days of uptime. With
   liveness unknown, the oracle cannot offer adopt (it requires a known-alive
   host), cannot tell a leftover host from a closed one, and cannot safely offer
   any action that signals a process.

   Claude Code keeps a per-process record, ``~/.claude/sessions/<pid>.json``,
   carrying the pid, the Claude session id, the cwd, the session name and its
   start time. Joining it with the oracle's host ids gives an authoritative
   pid-to-session map for every live host, whatever hooks it ran. It is
   undocumented Claude Code internals, so it must be optional: read it when it
   is there and parses, and fall back to today's behaviour when it is not.

   **Acceptance:**

   - A live Claude Code host that never wrote an attention record shows as
     alive, with its pid, in ``oracle list``, the TUI and the snapshot.
   - A host whose per-process record names a pid that is gone, or a pid that is
     no longer a ``claude`` process, shows as not alive.
   - With the per-process records missing, unreadable, or in an unexpected
     shape, the oracle behaves exactly as it does today (attention-record pid,
     else ``null``), and ``invariant doctor`` or the scan says the source was not
     used. Nothing crashes.
   - When both sources name a pid for one host, the attention record and the
     per-process record agree, or the row says they disagree; the oracle never
     silently picks one.
   - The oracle still imports nothing from ``hosts/``, and no scan writes
     anything.

   **Architecture sketch:**

   - Extend ``HostProbe`` (ADR-007 D11) with a host-process read, for example
     ``host_processes()`` returning ``{session_id: (pid, name, cwd, started)}``.
     ``hosts/claude_code_launch.ClaudeCodeProbe`` implements it; the scan only
     joins. The suite injects a fake probe as it does today.
   - The pid check keeps today's guard: ``os.kill(pid, 0)`` plus the
     ``is_host_process`` name check, cached as now.
   - The record's start time and name are kept on the row, so the dashboard can
     show uptime and the name the host was launched with.

   **Related:**

   - IDEA_025 (orphan management) depends on this: its classification and its
     close-host action need trustworthy liveness.
   - IDEA_017's own risk note says the liveness check must be trustworthy
     before any destructive action ships. This is that check for hosts.
   - BUG_078 (last activity from transcript mtime) is the sibling read. Both go
     through the same probe and are cheapest built together.
   - BUG_040: a host rooted in another repository is still attributed by its
     hooks' project; this idea gives it a pid, not a different project.

   **Risks / open questions:**

   - The file format is not a Claude Code contract and can change in any
     release. The fallback must be the tested default, and a shape change must
     read as "source not used", never as "host gone".
   - Is the cwd in the record good enough to attribute a host with no attention
     record to a project, or does attribution stay transcript-based?

   **Why now / why this tier:**

   It makes the oracle's host rows true for every live host, and it unblocks
   IDEA_025, which the user approved to build after IDEA_023. S effort, one
   probe method plus its fallback. Tier 2: medium value on its own, with a strong
   unlock.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: Shipped in 32b104a
        forced: false
      - from: accepted
        to: in_progress
        reason: Implemented in 32b104a
        forced: false
      - from: in_progress
        to: done
        reason: Shipped in 32b104a
        forced: false

.. idea:: Session Oracle sorts orphan hosts and closes a leftover on confirm
   :id: IDEA_025
   :status: dropped
   :priority: high
   :effort: M
   :tier: 2
   :area: oracle, cli/main, hosts/claude_code_launch

   **Dropped 2026-10-23:** folded into IDEA_027 (the mobile-first control panel), which builds this scope v1 unchanged as its orphan-host and close-host increment. The body below stays the spec of record.

   **The want.** The oracle tells you which orphan hosts are leftovers you can
   close, and lets you close one safely, instead of listing every orphan as the
   same undifferentiated ``orphan host`` row. On 2026-10-22 this Mac showed 15
   orphan rows across two projects. Joined with Claude Code's per-process
   records, they were three different things: 3 had no process at all (old
   transcripts only); 9 were live Claude Code hosts whose invariant session was
   already ``torn_down``, idle from 1.4 h to 10 days, with up to 16 days of
   uptime; and 3 were live hosts that never had an invariant session. The user
   closed 7 of the leftover hosts by hand that day, after checking each one.
   That checking is what this idea does for you.

   **Settled with the user (2026-10-22):**

   - Build it after IDEA_023 (the web dashboard).
   - Everything here is show-only: no orphan class raises an alert. An alert
     for a long-idle leftover host is an open question below.
   - Closing a host is confirm-first, like every oracle action (ADR-007 D18).

   **Scope v1:**

   - **Classify orphans** into four classes:

     - *gone*: no process. Hidden 24 h after its last activity.
     - *leftover host*: alive, its session ended, idle. Recommended action:
       close host.
     - *unmanaged host*: alive, never had an invariant session, idle.
       Recommended: start a session here, or close host.
     - *recently active unmanaged*: alive, no session, active recently. Shown
       only, with no action.

   - **Close host**, a new confirm-first action. Before sending SIGTERM it
     verifies, at confirm time, that the pid is still a ``claude`` process and that
     its Claude session id matches the row's. It reuses the handoff closer
     (``HostCloser`` / ``DetachedCloser``, overview.md and ADR-005), whose kill-time
     ``ps -p`` check already guards against a reused pid. The confirm modal says
     that ``claude --resume`` can reopen the conversation.
   - **Collapse orphans** into one expandable summary line per project in ``oracle list``, the TUI and the IDEA_023 web page, e.g. "12 orphan hosts: 9
     leftover, 3 unmanaged". Expanding it shows the rows.

   Out of scope: closing a host whose session is live, any action on a *gone*
   row, and any alert.

   **Acceptance:**

   - Each orphan row is labelled gone, leftover, unmanaged or recently active
     unmanaged, and the label matches the host's real process and session
     state.
   - A gone row is not shown once 24 h have passed since its last activity.
   - Close host on a leftover row shows the pid, the session id and the
     ``claude --resume`` note, and does nothing unless confirmed. Once confirmed,
     that host's process exits, and nothing else is signalled.
   - If at confirm time the pid is gone, is not ``claude``, or carries a
     different session id, close host refuses and says why.
   - Orphans show as one summary line per project by default in ``oracle list``,
     the TUI and the web page, and can be expanded to the individual rows.
   - No orphan class raises an alert or a notification.

   **Architecture sketch:**

   - Classification sits in ``oracle/scan`` and ``oracle/signals``, from facts the
     probe provides (IDEA_024's per-process records, BUG_078's real last
     activity). ``oracle/recommend`` gains the leftover and unmanaged rows.
   - The action layer runs only ``invariant`` commands (oracle.md, "Confirm-first
     actions"), so close host needs either a new ``invariant`` subcommand that the
     ``run`` kind calls (e.g. ``invariant oracle close-host``) or a new action kind.
     The subcommand keeps the existing refusal rules intact.
   - ADR-007 calls the oracle read-only. Sending a signal to a host is a new
     power and needs a decision recorded in ADR-007, or folded into IDEA_023's
     ADR.

   **Relation to IDEA_017 (decided: kept separate).** IDEA_017 is the general
   clean-up and unstick action set: stranded sessions, leaked background
   processes, orphaned worktrees, stuck agents. This idea is narrower and
   ready to build now: the orphan host classes, the summary line, and one
   action, close host. It is the first IDEA_017 action to ship. Its
   confirm-time process check is the pattern IDEA_017's process kill should
   reuse. IDEA_017 keeps the rest of its list.

   **Depends on:** IDEA_024 (liveness for every live host; without it most
   leftovers read ``alive = null``) and BUG_078 (last activity from the
   transcript's last real entry; without it no orphan ever reads idle).

   **Related:** IDEA_012 (parent), IDEA_017 (sibling, above), IDEA_023 (the web
   page shows the summary line and offers close host under its confirm rules),
   BUG_040 (a host rooted in another repository must never be offered close
   host on a misattributed row).

   **Risks / open questions:**

   - **Alert for a long-idle leftover?** Optionally raise a low alert for a
     leftover host idle for more than 24 h. Left open; v1 is show-only.
   - Closing the wrong host loses an in-flight turn. The pid, process name and
     session id check at confirm time is the guard; it must be tested against a
     reused pid and a mismatched session id.
   - An unmanaged host may belong to a different project (BUG_040). The class
     should be "unmanaged here", not "unmanaged anywhere".

   **Leftovers found on 2026-10-22, for the user to decide (nothing was
   removed):** these are invariant sessions and worktrees in the other
   registered project, not hosts, so they belong to IDEA_017's clean-up list
   rather than this idea's scope.

   - Session 4b7b00c1: isolated for 6 weeks. Its branch is 2 commits ahead of
     master (one is a failing repro test), 297 behind, and its worktree has 13
     uncommitted files.
   - Abandoned session 0c269de4: its leftover worktree holds 1 unmerged commit,
     "Ruling recorded - the browser always stays in Debug builds".
   - Abandoned session 292ad87d: its leftover worktree holds no commits and 1
     uncommitted edit to ADR-071.

   **Why now / why this tier:**

   Leftover hosts pile up on every machine that runs the oracle, and the user
   closed seven by hand in one sitting. Medium-high value. M effort, mostly the
   classification and the safety checks. Tier 2, because the user approved it
   next after IDEA_023 and it is the first destructive action to ship.

   .. invariant-history:
      - from: proposed
        to: dropped
        reason: 'Folded into IDEA_027 (2026-10-23): its scope v1 is built there unchanged as the orphan-host and close-host increment'
        forced: false

.. idea:: Session Oracle web page over HTTPS with a Let's Encrypt certificate from Tailscale
   :id: IDEA_026
   :status: done
   :priority: high
   :effort: M
   :tier: 2
   :area: oracle/web

   **The want.** The Session Oracle's web page (IDEA_023) is served over HTTPS,
   with a Let's Encrypt certificate that Tailscale issues for the Mac's MagicDNS
   name (``<host>.<tailnet>.ts.net``). Today the page is plain HTTP over the
   tailnet. WireGuard already encrypts the transport, but the phone's browser
   marks the page as not secure, and the pairing cookie ``invariant_oracle`` is
   ``HttpOnly`` and ``SameSite=Strict`` but not ``Secure``. ADR-008 D3 deferred HTTPS
   to a later decision; this is that decision. The user asked for it on
   2026-10-22: "You should also set it up an SSL key using Let's encrypt."

   **Settled with the user (2026-10-22):**

   - **The certificate comes from Tailscale.** Tailscale's cert command issues a
     Let's Encrypt certificate for the machine's MagicDNS name. MagicDNS is
     already on. The user must enable "HTTPS Certificates" on the DNS page of the
     Tailscale admin console. That is a manual step, and it goes in the guide
     (:doc:`The oracle on your phone </guide/oracle-web>`).
   - **The oracle's own listener serves TLS.** It keeps binding only the Mac's
     tailnet addresses (ADR-008 D1, D2).
   - **Rejected: ``tailscale serve`` as a TLS front.** It would proxy from
     loopback, which weakens the tailnet-only bind rule and the ``Host`` and
     ``Origin`` checks. (ADR-008 already lists it under "Alternatives rejected" as
     open for later; this closes it.)
   - **Renewal.** Certificates last 90 days. The page's LaunchAgent
     (``dev.invariant.oracle.web``) renews ahead of expiry and loads the new
     certificate without a restart.
   - **HTTPS only.** Once HTTPS works, plain HTTP is no longer served, and the
     cookie gains ``Secure``.
   - **Checks.** The ``Host`` and ``Origin`` checks accept the ``https`` scheme and the
     ts.net name. The pairing link printed by ``oracle web pair`` uses the https
     name.
   - **Visibility.** ``oracle status`` and ``doctor`` show the certificate's expiry.
   - **Missing certificate.** If no certificate can be had (HTTPS Certificates
     not enabled in the console), the page either refuses clearly or keeps HTTP
     with a visible warning. The architect decides which and records it in the
     ADR.
   - **Trade-off, told to the user.** Certificate Transparency logs publicly
     record the machine's ts.net name. The name is unreachable off the tailnet,
     and no session data is exposed. The ADR records this.
   - **Tests never run tailscale.** Certificate issuance goes through a seam,
     like discovery and the server today (ADR-008 D7; the ``conftest.py`` program
     guard already refuses ``tailscale``).

   **Acceptance:**

   - With HTTPS Certificates enabled for the tailnet, the phone opens the page at its
     https address on the ts.net name with no certificate warning, and
     the browser reports the connection as secure.
   - A plain-HTTP request to the listener gets no page once HTTPS is serving.
   - After pairing, the ``invariant_oracle`` cookie carries ``Secure``, ``HttpOnly``
     and ``SameSite=Strict``, and the pairing form, confirms and actions all work
     over https (the ``Origin`` check accepts the https origin of the ts.net name).
   - ``oracle web pair`` prints an https link on the ts.net name.
   - ``oracle status`` and ``doctor`` show when the certificate expires. A
     certificate within its renewal window is renewed by the running agent, and
     the next connection is served the new certificate with no restart.
   - With no certificate available, the outcome the ADR chose (a clear refusal,
     or HTTP with a visible warning) happens, and ``status`` and ``doctor`` say why.
   - The suite issues no certificate and runs no ``tailscale`` command.

   **Architecture sketch:**

   - A certificate seam next to ``_oracle_web_addresses`` and
     ``_oracle_web_server``: issue or fetch the certificate and key for the
     MagicDNS name into a private file under the oracle home (born owner-only,
     ADR-008 D14). The suite replaces it with a recorder and a test certificate.
   - ``web.WebServer`` wraps each tailnet listener in an ``ssl.SSLContext``. Reload
     without a restart means swapping the context's certificate chain (or the
     context) for new connections.
   - ``webservice.WebService``'s loop already wakes every 30 s while serving. It
     is the natural place to check expiry and renew ahead of it, and to record
     the expiry in ``oracle/web.json`` for ``web_status``.
   - ``web`` ``Host`` and ``Origin`` rules: add the https scheme and the ts.net name;
     the cookie gains ``Secure``.
   - A new ADR-008 decision (or a successor ADR) replaces D3's "Not ``Secure``"
     note: the certificate's source, the HTTPS-only rule, renewal, the
     missing-certificate behaviour and the Certificate Transparency trade-off.
   - Guide: the admin-console step, and what the expiry line in ``status`` means.

   **Depends on:** BUG_079 (the page refuses its own pairing form and actions
   because browsers send ``Origin: null``). It is being fixed first, and this
   idea's ``Origin`` change builds on that fix.

   **Related:** IDEA_023 (the web page this hardens), ADR-008 (D1, D2, D3, D7,
   D14, D15, D16, D17).

   **Risks / open questions:**

   - Missing certificate: refuse, or HTTP with a warning? The architect decides
     and records it.
   - Whether the agent can run Tailscale's cert command under launchd: the CLI
     may need privileges or the GUI app's helper on macOS, and the issued files'
     location and permissions differ by install. The seam must report a failure
     clearly rather than serve nothing silently.
   - Hot reload: ``ssl.SSLContext.load_cert_chain`` on a live context affects new
     handshakes only; confirm that is enough, or swap the context per listener.
   - The certificate names the ts.net host, not the 100.x address, so the page
     and pairing link must use the name; a phone reaching the Mac by address
     would get a name mismatch.
   - Certificate Transparency publishes the machine's ts.net name (recorded,
     accepted by the user).

   **Why now / why this tier:**

   It makes the phone page read as secure and puts ``Secure`` on the pairing
   cookie, closing the gap ADR-008 D3 left open, right after IDEA_023 shipped and
   BUG_079 makes the page usable. Value medium-high for every phone use of the
   page; effort M, within the oracle's web layer plus one seam. Tier 2.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: Designed in ADR-008 D19-D24
        forced: false
      - from: accepted
        to: in_progress
        reason: null
        forced: false
      - from: in_progress
        to: done
        reason: Shipped in the IDEA_026 commit
        forced: false

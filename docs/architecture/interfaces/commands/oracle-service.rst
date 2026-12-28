invariant oracle: install and serve
===================================

::

   invariant oracle install [--interval 5] [--dry-run] [--json]
   invariant oracle install --web [--port 7341] [--dry-run] [--json]
       Install the LaunchAgent that keeps `oracle watch --interval N` running
       (macOS): write ~/Library/LaunchAgents/dev.invariant.oracle.plist, then
       `launchctl bootstrap gui/<uid> <plist>`. The plist runs this
       interpreter (absolute) with `-m invariant`, at load and kept alive, logs
       both streams to <oracle home>/oracle/watcher.log, and carries an explicit
       PATH that finds git, osascript and claude (the chain step opens it),
       plus INVARIANT_HOME only if it is set. A program this process's PATH
       cannot find is looked for in /opt/homebrew/bin, /usr/local/bin,
       ~/.local/bin and ~/.claude/local, and a note names where; one found
       nowhere is a warning naming it and the remedy, and the install still
       goes ahead (ADR-028).
       An agent already loaded is booted out first, and install waits for it to
       go, so a second install replaces the first cleanly. --dry-run prints the
       plist and the launchctl calls it would make, and changes nothing; it asks
       `launchctl print` whether the agent is loaded so the calls are exact. A
       non-positive --interval exits 2; a launchctl refusal exits 1 and names
       the plist. JSON: {"plist_path", "plist", "steps": [[argv]...],
       "was_loaded", "dry_run", "wrote", "removed", "programs": {"path",
       "fallback": {program: where}, "missing": [program]}}.
       --web installs the web page's agent instead, and only it (ADR-008 D15):
       ~/Library/LaunchAgents/dev.invariant.oracle.web.plist, running `oracle
       web --port N --wait`, kept alive, logging to <oracle home>/oracle/web.log,
       with a PATH that also finds invariant (an action runs it), claude (a
       start from the page opens it; the folder `claude` resolves to in the
       shell that runs the install), git, osascript, tailscale and the
       interpreter's own directory, with the same fallback and warning. After an upgrade that adds a program to that
       list, run `install --web` again so the plist carries it. A second --web install replaces it. It
       says so when the watcher's agent is not installed. --port without --web,
       --interval with it, and a port outside 1-65535 exit 2. JSON: as above.

   invariant oracle uninstall [--web] [--dry-run] [--json]
       `launchctl bootout gui/<uid>/dev.invariant.oracle` if it is loaded, then
       remove the plist; the same for dev.invariant.oracle.web, whose loop's
       report, <oracle home>/oracle/web.json, is removed too. --web removes the
       web page's agent only. Nothing installed is nothing to do (exit 0).
       --dry-run prints what it would run and changes nothing. The logs and the
       snapshot are left; they are derived and safe to delete. The paired
       devices and the audit log under web/ are records and are left too.
       JSON: as install, for the watcher, plus "web": the same for the page;
       with --web, the page's alone.

   invariant oracle status [--json]
       Is the agent installed and loaded, does the interpreter its plist names
       still exist, and how old is the watcher's snapshot. A `programs` line
       (`web programs` for the page) appears when the plist's PATH cannot find
       a program the agent needs, naming it and the remedy (BUG_155). The snapshot is
       STALE when it is older than three of its own intervals, or missing: no
       watcher is writing it. Then the web page's half: its agent, installed
       and loaded, its port and interpreter; where the page serves, or that it
       waits for Tailscale, and whether the process reporting it is alive; its
       certificate (the name, when it expires and in how many days, "renewing"
       inside the last 30, a failed renewal; or NONE and why, over plain
       HTTP); the paired device count; and the last action from the audit
       log. With no
       web agent and no report, one line says how to install it. Under a fresh
       snapshot, `build` says whether the watcher runs the installed invariant
       (`current (<digest>)`, or OLDER, which a snapshot with no stamp, or one
       whose document reports a skew, is too); `web build` says the same of a
       running page (BUG_089). Exit 0
       whatever it finds: it is a query. JSON:
       {"agent": {"plist_path", "installed", "loaded", "interpreter",
       "interpreter_exists", "interval", "error", "label", "port",
       "missing_programs"}, "snapshot":
       {"path", "exists", "age", "interval", "stale", "watcher_pid"}, "web":
       {"agent": <as agent>, "page": {"path", "exists", "state", "pid",
       "running", "addresses", "port", "urls", "since", "error", "unreadable",
       "scheme", "certificate", "devices", "devices_error", "last_action",
       "build"}}, "build": {"installed": {"version", "digest", "files"},
       "watcher": {"older", "text"}, "web": {"older", "text"}}}; "older" is
       null when no process is behind the report. The snapshot also carries
       "build" and "skew".

Serve the page
--------------

::

   invariant oracle web [--port 7341] [--allow-loopback | --wait]
       Serve the dashboard to paired devices, with the TUI's confirm-first
       actions, in the foreground until Ctrl-C (ADR-008). It listens only on
       this Mac's Tailscale addresses, found with `tailscale ip`, else on
       ifconfig's tunnel interfaces, and never on the wildcard. With no
       Tailscale address it exits 1, unless --allow-loopback, which then serves
       on loopback alone. GET /old is the old page; GET /api/state is {"document":
       <oracle list --json>, "view", "freshness": {"source", "age", "interval",
       "stale_after", "stale", "text", "served_at", "banner"}, "jobs"}. A
       request without a paired device's token gets only a "not paired" page
       (401), and one whose Host is not this server gets 421. The page
       refreshes itself on the snapshot's interval, backs off after a failed
       fetch, and flags its rows STALE after three intervals.
       A row whose step is run or terminal has a button. GET
       /api/confirm?row=<key> shows exactly what the TUI's confirm shows (argv,
       cwd, added environment; for a terminal the launch line and the Remote
       Control name) and a nonce: single use, 120 s, bound to this device and
       this row. POST /api/act {"row", "nonce"} (JSON or a form, at most 4096
       bytes) runs it only with a same-origin Origin header, which is required
       here: 202 with a job, polled at GET /api/job?id=<id> for its exit
       status, output and elapsed time. The server scans afresh and derives the
       step itself; nothing the client sends but the row key and the nonce is
       read. It refuses what the TUI refuses (a row waiting on a prompt, an
       argv that is not invariant, a missing cwd, an unknown kind) and a step
       that changed since the confirm (409). It runs one action at a time per
       row, four at most, and audits each in <oracle home>/web/actions.log. It
       never answers a permission prompt. Each connection reads with a 10 s
       timeout and at most 40 headers (431), and at most 32 are served at once.

       The oracle's app is served by the same process, to the same paired
       devices (ADR-045 D2, DEC_ADR_045_I4, DEC_ADR_045_I27C): its built files at
       the front, /, read once at the start, and its interface under /api/v1, a
       route group per feature. A feature that cannot be made is named on stderr
       and left out; with no built app the old page stands at /. While
       it serves, a thread of it builds each registered project's documents,
       one at a time at low priority. A connection is kept between requests
       for 15 idle seconds. GET /old takes ?open=<screen>&key=<key>, which opens
       the old page at the right place. /app and below, and /?open=..., lead on
       with their query (307).
       A --port outside 1-65535 exits 2; an address it cannot bind exits 1.
       macOS may ask once for Local Network permission for the Python that
       serves it.
       Over HTTPS (IDEA_026, ADR-008 D19-D24): it asks Tailscale's CLI for the
       Let's Encrypt certificate of the Mac's MagicDNS name (`status --json`,
       then `cert --cert-file - --key-file - <name>`, through stdout), keeps it
       in <oracle home>/web/tls/oracle.pem, owner-only, and serves HTTPS on the
       same port at that name: https://<host>.<tailnet>.ts.net:<port>/. Then
       only that name is a Host (others get 421 naming the https URL), the
       Origin must be https, the cookie is Secure, and a plain-HTTP request gets
       only a 307 to the https name. With no certificate to be had it serves
       plain HTTP as before and says so: "PLAIN HTTP: ..." here, and a red line
       on the page and the pairing form. --allow-loopback is always plain HTTP
       and asks Tailscale nothing.
       --wait is the mode the web agent runs (ADR-008 D16): with no Tailscale
       address it waits, looking every 10 s, instead of exiting; it binds when
       one appears, looks again every 30 s while serving, listens again when
       the addresses change and closes when they go. A failed bind is retried
       every 10 s. It never binds anything outside Tailscale's ranges, and
       --wait with --allow-loopback exits 2. Each change is one line on stdout
       and in <oracle home>/oracle/web.json, which it removes when it stops.
       Under --wait the certificate is kept by the loop: it asks Tailscale again
       once fewer than 30 days remain (hourly until a newer one comes), or
       every 10 minutes while it has none, and swaps a renewal into the running
       listener with no restart. A first certificate, a lost one or a new name
       makes it listen again, over HTTPS or plain HTTP.
       Under --wait it also restarts itself when invariant changes under it
       (BUG_089): once the installed tree has changed and held still for 5 s,
       new actions and starts are refused (409, "the oracle is restarting to
       pick up an updated invariant; nothing ran"), the running ones finish,
       and then it closes, removes its report and runs the same command again
       in the same process (exit 75 if that exec fails, for launchd to start it
       again). The report carries "build", the stamp it started from.

   invariant oracle web pair [--name NAME] [--ttl 300] [--port PORT] [--allow-loopback] [--to SIGNER] [--json]
       Issue a one-time pairing code, valid --ttl seconds, and print it with its
       link: https://<host>.<tailnet>.ts.net:<port>/pair?code=<code> when a
       valid certificate is kept (read from the file; Tailscale is not asked),
       else one per Tailscale address (http://<address>:<port>/pair?code=<code>).
       The port is --port, else the one the page reports serving on, else the
       one its agent was installed with, else 7341.
       Opening the link shows a form; its button pairs the device, which keeps
       an HttpOnly, SameSite=Strict cookie, Secure over HTTPS. Only the code's
       hash is stored.
       Without a Tailscale address it still issues the code and says so.
       Without --name the device goes by what its browser says it is when it
       uses the code ("iPhone", "iPhone 2").
       --to (ADR-045 increment 19; DEC_ADR_045_I19B) asks a signer on the
       oracle page first and needs no terminal: the request says "Trust one
       more device" and "WARNING: That device can then read every project and
       talk to its agents.", and the code is made once it is signed. The
       record goes into this Mac's own signed-rulings.jsonl, without the code
       or the link. Refused, exit 1, before anybody is asked: no such signer;
       no address in the private network. The oracle's app begins this for
       "Trust another device". Exit 1 too where it was not signed.
       JSON: {"id", "code", "name", "expires", "links"}, with --to also
       "written", "refused", "signed" and, where the Mac has no address,
       "blocked": "no-address". "name" is null without --name.

   invariant oracle web devices [--json]
       The paired devices and the count of unused codes, each with when it was
       last here where that is known; a device with web
       push on says "notifications on". JSON: {"devices": [{"id", "name",
       "paired", "seen", "push"}], "pending"}, "push" the device's push subscriptions
       (null when web/push.json cannot be read).

   invariant oracle web revoke ID [--json]
       Forget one device; its next request gets nothing, its web push
       subscriptions are dropped, and the others are untouched. An unknown ID
       exits 2. JSON: {"written": true, "revoked", "push_dropped",
       "phone_rules"}. The oracle's app begins this for "Remove".

The other two routes into the index are automatic: ``init`` (above) and the
first SessionStart in a project, which ``invariant hook session-start``
registers after computing its response — reading first, locking only for a
missing project, skipped for ``doctor``'s probe, and swallowing any failure so
the hook's output cannot change.

``oracle list`` writes nothing anywhere: not to any project's state root, and
not to the oracle home. Neither does ``oracle tui`` itself; what a confirmed
action changes is what that command changes. ``oracle watch`` writes only its two derived files and
their lock under the oracle home (and, with web push on, each push's result in
``web/push.json``, and each end its reaper asks for in ``web/actions.log``,
ADR-042 increment 6), never under a project's state root; both derived files
are safe to delete. ``oracle web`` writes nothing
but ``web/devices.json`` under the oracle home, when a device pairs and, every ten minutes at most, when one is here, and
``web/actions.log``, one line when an action from the page starts and one when
it ends, and ``web/push.json`` when a device turns web push on or off and when
push is first offered (its VAPID key); what a confirmed action changes is what
that command changes. ``pair`` and
``revoke`` write ``web/devices.json`` too, and ``revoke`` ``web/push.json``.
These files are created owner-only, and so is ``web/tls/oracle.pem``, the HTTPS certificate and its
key, which ``oracle web`` writes when Tailscale hands it one. ``oracle web --wait`` also writes its report, ``oracle/web.json``,
derived and removed when it stops. ``oracle install`` and ``uninstall`` are the
only commands that write outside a repository and the oracle home: the two
plists under ~/Library/LaunchAgents. The signal and recommendation tables it prints from
are in :doc:`oracle.md </architecture/oracle>`.

A gate refusal from ``pipeline advance``, ``session transition``, ``session review`` or ``session merge`` is also recorded for the oracle. The refused
rule ids go into the attention sidecar of the host bound to the session
(``blocked``, ``surface: cli``), when it has a live one. A later success from
one of those commands clears it. The command's output and exit status are
unchanged, and a failure to record is swallowed.

.. _adr-008:

ADR-008 — The oracle listens on the tailnet only, to paired devices
===================================================================

.. dec:: The oracle listens on the tailnet only, to paired devices
   :id: DEC_ADR_008
   :status: accepted
   :amends: DEC_ADR_007
   :affects: COMP_ORACLE_WEB, COMP_ORACLE_DEVICES, COMP_ORACLE_WEBSERVICE

   - **Status:** Accepted. D1–D7 are implemented by IDEA_023 increment 1 (the
     read-only page). D8, the remote confirm, and D9–D14, its details and the
     listener's hardening, are implemented by increment 2. D15–D18, the page
     served always by a LaunchAgent, are implemented by increment 3. D19–D24,
     the page over HTTPS with Tailscale's certificate, are implemented by
     IDEA_026; D22 replaces D3's "Not ``Secure``" note.
   - **Date:** 2026-10-22
   - **Supersedes:** nothing. It amends ADR-007 in two places: the oracle gains a
     network listener, and D18's confirm-first actions will gain a second surface
     that is not the Mac's own terminal.

Context
-------

The Session Oracle (IDEA_012, ADR-007) tells you which session needs you, but
only on the Mac: ``oracle tui`` is a terminal and the notifications are macOS
banners. Sessions are often driven remotely, so a session that needs you
while you are away from the Mac goes unseen until you get back. IDEA_023 asks
for the dashboard on the phone.

The user settled three things on 2026-10-22:

- **Hosting.** The page is served from the Mac and reached over the user's
  private Tailscale network. Session data never leaves the user's devices,
  and nothing on the public internet can reach it. A hosted site (IDEA_015)
  and a Claude artifact (IDEA_016) were not chosen.
- **Remote power.** View, plus the same confirm-first actions as the TUI,
  confirmed on the page. It never answers a Claude Code permission prompt.
- **Auth.** The network is the gate, plus a token per device, stored on its
  first visit.

That makes ``oracle web`` the first network listener this library runs. ADR-007
calls the oracle read-only, and its D18 assumes the person confirming an
action sits at the Mac. This record holds the decisions the listener, the
token and the remote confirm need.

Decisions recorded
------------------

- :need:`D1 <DEC_ADR_008_D1>`: Bind only the Mac's Tailscale addresses; never the wildcard
- :need:`D2 <DEC_ADR_008_D2>`: The Host header must name this server
- :need:`D3 <DEC_ADR_008_D3>`: A device pairs once, with a one-time code, and keeps a hashed token
- :need:`D4 <DEC_ADR_008_D4>`: Without a valid token, nothing
- :need:`D5 <DEC_ADR_008_D5>`: Read-only in this increment; the page reads the same document
- :need:`D6 <DEC_ADR_008_D6>`: Every dashboard refreshes itself and says how old it is
- :need:`D7 <DEC_ADR_008_D7>`: The server, its discovery and the network are seams; the suite stays on loopback
- :need:`D8 <DEC_ADR_008_D8>`: The remote confirm adds a transport, not a rule
- :need:`D9 <DEC_ADR_008_D9>`: The server derives the step; the client names only a row
- :need:`D10 <DEC_ADR_008_D10>`: The nonce, the origin and one action at a time
- :need:`D11 <DEC_ADR_008_D11>`: /pair keeps its no-Origin allowance; an action does not
- :need:`D12 <DEC_ADR_008_D12>`: A terminal step is offered from the page
- :need:`D13 <DEC_ADR_008_D13>`: An audit line per action, as a record
- :need:`D14 <DEC_ADR_008_D14>`: The listener resists slow and greedy clients; private files are born private
- :need:`D15 <DEC_ADR_008_D15>`: A second LaunchAgent serves the page, and only on request
- :need:`D16 <DEC_ADR_008_D16>`: Under launchd, no tailnet is a wait, never an exit and never a fallback
- :need:`D17 <DEC_ADR_008_D17>`: The loop reports what it is doing; status and doctor read that report
- :need:`D18 <DEC_ADR_008_D18>`: The page recovers when the server comes back
- :need:`D19 <DEC_ADR_008_D19>`: The certificate is Tailscale's, fetched through stdout and kept owner-only
- :need:`D20 <DEC_ADR_008_D20>`: Once there is a certificate, HTTPS only
- :need:`D21 <DEC_ADR_008_D21>`: No certificate: plain HTTP, said loudly, never a locked-out phone
- :need:`D22 <DEC_ADR_008_D22>`: The name is the page: Host, Origin, the pairing link and the cookie
- :need:`D23 <DEC_ADR_008_D23>`: Renewal runs inside the loop and reaches the next connection
- :need:`D24 <DEC_ADR_008_D24>`: The machine's name is published in Certificate Transparency logs
- :need:`D25 <DEC_ADR_008_D25>`: A request whose handling raises is answered 500 with its reason; a client gone is let go quietly

.. toctree::
   :maxdepth: 1

   ADR-008/D1
   ADR-008/D19

Alternatives rejected
---------------------

- **Wildcard plus firewall plus token.** See D1. The token would be the only
  gate on every network the Mac joins.
- **``tailscale serve`` in front of a loopback server.** It brings HTTPS and
  tailnet identity headers, but it reconfigures the user's Tailscale node,
  depends on that feature being enabled for the tailnet, and leaves a proxy
  rule behind when invariant is gone. It would also proxy from loopback, which
  weakens D1's tailnet-only bind and D2's ``Host`` check. IDEA_026 closed it:
  the oracle's own listener serves TLS (D19–D23).
- **Refusing to serve without a certificate.** See D21: a console setting
  would lock the phone out of the page.
- **Writing the certificate through ``tailscale cert``'s own file paths.** The
  sandboxed app's CLI cannot write outside its container (D19).
- **``load_cert_chain`` on the live context, or a listener rebuilt per
  renewal.** See D23.
- **Redirecting a bare tailnet address to the name.** See D22: the request
  arrives only after a certificate warning was clicked through.
- **A web framework (Flask, FastAPI, aiohttp).** Not needed: one page, one
  JSON route and one form. ``http.server.ThreadingHTTPServer`` does it, and the
  core install stays PyYAML-only. The page needs no extra either, unlike the
  TUI (ADR-007 D19).
- **A token in the URL.** It would end up in history, in screenshots and in
  any ``Referer``. A cookie the script cannot read (``HttpOnly``) is the smaller
  exposure.
- **Trusting the snapshot for an action.** It is a file anybody with the
  user's rights can write, and it can be 15 seconds old. The confirm and the
  action read the machine afresh (D9).
- **Running the argv the page sent.** It would make the page's script, and
  anything that can forge a request, the authority on what runs. The page
  names a row, and the server decides (D9).
- **A synchronous action.** A merge or a test run can take minutes, and the
  phone's request would time out first. The 202-and-poll design (D10) keeps
  every request short.
- **The watcher's agent also serving the page.** See D15: one process
  would make a listener failure a notification failure, and the agent
  everybody installs a network listener.
- **Exiting when there is no tailnet, and letting launchd restart it.** See
  D16: a crash loop, throttled to one restart every ten seconds, for as long
  as Tailscale is down.
- **Falling back to the wildcard or loopback under the agent.** D1 stands:
  the network is the first gate, and an unattended process has nobody to
  notice that it widened.
- **Long-lived codes or reusable links.** A code copied once into a chat would
  pair any device later. Single use and 5 minutes bound that exposure.

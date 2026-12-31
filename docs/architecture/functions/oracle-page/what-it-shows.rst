What the page shows
===================

``invariant oracle web`` serves the dashboard to a phone over the person's
tailnet, with the TUI's confirm-first actions, each confirmed on the page
(increment 2), and ``oracle install --web`` keeps it served by a second
LaunchAgent (increment 3, "The page, always on" below). The decisions are
ADR-008's. The person-facing setup is the guide's
:doc:`The oracle on your phone </guide/oracle-web>`. This page is the old one: since the app took the front it stands at ``/old``
(:need:`DEC_ADR_045_I27C`), with its interface under ``/api/`` where it was.

+----------------+-------------------------------------+--------------------------+
| Module         | Owns                                | Never does               |
+================+=====================================+==========================+
| ``web``        | Which addresses to bind             | Bind the wildcard; read  |
|                | (``discover_addresses``,            | anything for an unpaired |
|                | ``choose_bind``), the ``Host``      | request; decide what may |
|                | check, the page's view of the       | run; import ``hosts/``   |
|                | ``assess`` document (``view``,      | or Textual               |
|                | which is ``panel.view``, with the   |                          |
|                | device's recent jobs) and its       |                          |
|                | freshness fields, ``WebApp``        |                          |
|                | (request in, response out, no       |                          |
|                | socket: the routes, the token, the  |                          |
|                | ``Origin`` rules, the action body), |                          |
|                | ``WebServer`` (one                  |                          |
|                | ``ThreadingHTTPServer`` per         |                          |
|                | address, with its timeout and caps; |                          |
|                | with a ``Served``, TLS per          |                          |
|                | connection in that connection's     |                          |
|                | thread, and a ``307`` to the https  |                          |
|                | name for plain HTTP), the HTTPS     |                          |
|                | rules (only the certificate's name  |                          |
|                | as ``Host``, the ``https`` origin,  |                          |
|                | the ``Secure`` cookie), the         |                          |
|                | plain-HTTP warning, the 500 that    |                          |
|                | answers a request whose handling    |                          |
|                | raised (its reason in ``error``,    |                          |
|                | the traceback to the web log), the  |                          |
|                | quiet end of a connection whose     |                          |
|                | client has gone, and                |                          |
|                | ``RecordingWeb`` for tests          |                          |
+----------------+-------------------------------------+--------------------------+
| ``panel``      | The control panel's view model      | Import ``actions``,      |
|                | (IDEA_027, ADR-009): the attention  | ``webactions`` or        |
|                | groups and their order, the summary | ``hosts/``; show an      |
|                | strip's counts, the leftovers, each | engine name, a path, an  |
|                | session's detail, and the one       | argv, a pid or a host id |
|                | wording table (``WORDS``, chips,    | outside a detail's       |
|                | sentences, lanes and phases,        | "Technical details";     |
|                | ``step_words``, ``confirm_words``,  | give a fact it does not  |
|                | ``result_words``, ``why_words``,    | know a phrase            |
|                | ``copy_line``). Pure: the           |                          |
|                | ``assess`` document in, words out   |                          |
+----------------+-------------------------------------+--------------------------+
| ``webactions`` | The remote confirm on top of        | Run a step the server    |
|                | ``actions``: ``RemoteActions`` (the | did not derive itself;   |
|                | confirm view, with the sheet's      | add a refusal of its     |
|                | words from ``panel``, the action,   | own; read anything a     |
|                | the job with its result's words,    | client sends but the row |
|                | and its polling), ``Confirms`` (the | key and the nonce;       |
|                | nonce book), ``AuditLog``           | import ``hosts/``; name  |
|                | (``web/actions.log``),              | a cause the output does  |
|                | ``find_row``; the failure summary   | not state                |
|                | (``evidence``, ``summarise``): a    |                          |
|                | failed job's invariant-written line |                          |
|                | and last meaningful line, worded by |                          |
|                | ``panel.why_words``                 |                          |
+----------------+-------------------------------------+--------------------------+
| ``webpage``    | The HTML: the self-contained        | Fetch anything from      |
|                | control panel with its token CSS    | another origin; build an |
|                | and its script (the overview,       | element from markup;     |
|                | detail and leftovers screens, the   | post anything but a row  |
|                | confirm and result bottom sheets,   | key and a nonce; hold a  |
|                | copy), ``WORDS`` embedded from      | word of its own          |
|                | ``panel``, and the "not paired",    |                          |
|                | pairing-form and message pages; the |                          |
|                | home-screen app's ``<head>``, its   |                          |
|                | manifest (``manifest``) and its     |                          |
|                | icons (``icon``, PNGs drawn from    |                          |
|                | the tokens)                         |                          |
+----------------+-------------------------------------+--------------------------+
| ``devices``    | ``<oracle home>/web/devices.json``: | Keep a token or a code   |
|                | one-time pairing codes and paired   | in the clear; let a      |
|                | devices' token hashes; issue,       | device in when the file  |
|                | redeem, verify, list, revoke        | cannot be read; create   |
|                |                                     | the file readable by     |
|                |                                     | anyone else              |
+----------------+-------------------------------------+--------------------------+
| ``webservice`` | ``WebService``, the loop behind     | Bind an address outside  |
|                | ``oracle web --wait``: wait for a   | Tailscale's ranges; exit |
|                | tailnet address, bind it, follow    | for a missing tailnet;   |
|                | it, retry a failed bind; keep the   | ask launchd anything;    |
|                | certificate due, swap a renewal     | cut off a running action |
|                | into the listener, listen again     | to restart               |
|                | over HTTPS or plain HTTP when that  |                          |
|                | changes; restart once invariant     |                          |
|                | changes under it, after the running |                          |
|                | actions finish (BUG_089); its       |                          |
|                | report, ``oracle/web.json``, with   |                          |
|                | what the page could not read        |                          |
|                | (ADR-029 inc 7);                    |                          |
|                | ``web_status``, ``cert_text``,      |                          |
|                | ``talk_text`` and their wording,    |                          |
|                | which                               |                          |
|                | ``oracle status`` and ``doctor``    |                          |
|                | read                                |                          |
+----------------+-------------------------------------+--------------------------+
| ``tls``        | The page's certificate (IDEA_026):  | Run ``tailscale`` except |
|                | ``issue``, Tailscale's CLI asked    | through its injected     |
|                | through stdout; ``split_pem`` and   | runner; write the key    |
|                | ``cert_info``, the chain, the key,  | anywhere but its         |
|                | the names and the expiry, read with | owner-only file; replace |
|                | the standard library;               | a good pair with one     |
|                | ``Certificates``, the kept          | that does not load       |
|                | ``web/tls/oracle.pem`` and when to  |                          |
|                | ask again; ``Served``, the          |                          |
|                | certificate and context a listener  |                          |
|                | serves, swapped together;           |                          |
|                | ``RecordingIssuer`` for tests       |                          |
+----------------+-------------------------------------+--------------------------+

What the page shows
-------------------

``document`` is ``oracle list --json``'s, read through ``dashboard.load`` (the
snapshot while fresh, else a scan, behind its banner). One read runs at a
time. ``view`` is ``panel.view`` of it, the control panel's view model
(IDEA_027 increment 3, ADR-009 D2–D5, D8): the summary strip's four tiles,
the groups in attention order (needs you, problems, working, idle) with
their cards, the leftovers card and screen, and each session's detail,
keyed by its row key. ``jobs`` are the device's last 20 actions, each with its
result in words. ``freshness`` is ``{source, age, interval, stale_after, stale, text, served_at, banner}``. The screens, components, tokens and every word are
specified in :doc:`oracle-panel.md </architecture/oracle-panel>`; this section says how they
are served.

.. mermaid::

   graph LR
       DOC["assess document"] --> PV["panel.view"]
       JOBS["device's jobs"] --> PV
       CHAINS["ChainReader.read: ledger, queues, usage hold (ADR-027 inc 3)"] --> PV
       REV["Reviews.read: the landings, newest first (ADR-040 inc 3); each one's standing counts, why it is named, its commit kept (ADR-043 inc 3)"] --> PV
       PV --> STATE["/api/state: view"]
       WORDS["panel.WORDS"] --> PAGE["GET /old: the page, WORDS embedded"]
       STATE --> SCRIPT["ORACLE.screen: overview, detail, leftovers, chain, reviews (ADR-043 inc 3), a landing (inc 4) or another screen"]
       PAGE --> SCRIPT

**The page holds no vocabulary** (ADR-009 D3). The fixed strings are
``panel.WORDS``, embedded in the script as JSON when ``GET /old`` is served,
and ``GET /`` where no app is built (with ``<``, ``>`` and ``&`` escaped, so no word can end the script). Every other word,
the chips, sentences, button labels, ages and the leftovers' lines, arrives
in ``view``. The default view, the strip, the cards and the "Nothing here needs you" list,
holds no path, argv, pid, host id or engine state name, which a test checks
against the machine fixture. Those live in a detail's "Technical details".

**Drawing.** The script's ``ORACLE`` object owns the loop and every screen's
drawing: ``ORACLE.screen(view, ui, h, on, now)`` takes an element builder ``h``
and the actions ``on``, so the suite runs it, and the whole script against a
fake document, under ``node`` or macOS's ``jsc`` (``tests/test_oracle_webpage.py``).
The detail and leftovers screens are views inside the page, not routes, and
``history.pushState`` makes the phone's back gesture return to the overview at
the scroll position it left; a landing's returns to the Reviews screen as it
was left (ADR-043 increment 4). A detail whose session has gone falls back to
the overview; a landing that left the read says so where it was.

**Refresh.** The script fetches ``/api/state`` on a timer at the snapshot's
interval, with no meta refresh. After a failure it waits the interval
doubled per failure, up to 60 s, says so under the header, and never stops.
The freshness line says ``Live · updated N s ago`` and turns red, ``Stale · updated N s ago``, once the rows are older than ``stale_after``, three
intervals. A refresh redraws the screen the person is on and keeps the open
detail, every open disclosure and the scroll position. An open sheet is not
redrawn by a refresh.

**Recent reviews** (ADR-040 increment 3, :need:`DEC_ADR_040_I3`). The CLI
composes ``oracle/reviews.ReviewReader`` and hands it to ``WebApp`` as its
``reviews``, the read-only port ``Reviews``. Every ``/api/state`` reads it
with the document: each registered project's landings (sessions whose
history reached ``merged``) inside its ``oracle.reviews.days``, read from
its state root through an ``InertStore``, with no verdicts. ``panel.view``
words them as ``view.reviews``: since ADR-043 increment 3
(:need:`DEC_ADR_043_I3`), the Reviews row of "Nothing here needs you" and
the Reviews screen, where the Reviews tile, its cards and the browser's
count of unopened ones were. A read that raises becomes
``view.reviews.error`` and the rest of the view is as before.
``GET /api/review?id=<landing>`` answers one landing's verdicts, worded by
``panel.landing_verdicts``, or 404 when the landing is not in the window; the
page asks it when a landing's screen is opened. Since ADR-043 increment 4
(:need:`DEC_ADR_043_I4`) the answer is that screen's: ``failed`` (Did not
pass), ``passed`` (Passed and not applicable), ``offered`` (whether any can
be overturned) and ``technical``, while the screen's head comes with the
state, in ``view.reviews.landings`` by the landing's id. Each verdict comes
with its rule's title, which the reader read from the project's ruleset, so
the screen names the rule by title and its id is a line of the landing's
Technical details (the user's ruling of 2026-12-11). The Mac writes nothing for the feed. The
words, screens and tokens are :doc:`oracle-panel.md
</architecture/oracle-panel>`'s.

The seams
---------

The CLI reaches discovery through ``_oracle_web_addresses``, the server
through ``_oracle_web_server`` and the certificate through
``_oracle_web_certificates``, and the suite replaces all three for every test
(``RecordingWeb``, and a ``RecordingIssuer`` that refuses until a test hands it a
self-signed fixture from ``tests/fixtures/tls``). The server seam is
``WebServer``'s constructor, ``(app, addresses, port, *, served, request_timeout, max_connections)``: everything after the port is
keyword-only, the CLI passes ``served=`` by name, and ``RecordingWeb``'s factory
takes the same signature, which a test holds equal to the real one. Before
that, the CLI passed the certificate holder fourth, it landed in
``request_timeout``, and every HTTPS connection raised while the recorder
accepted the call (BUG_083). The one TLS test that opens a
socket serves a fixture on loopback. An action leaves through the TUI's own seams,
``_oracle_runner`` and ``_handoff_launcher``, which the suite replaces with
recorders, so no test runs a command or opens a window. The ``conftest.py`` program guard refuses ``tailscale``. Its
socket guard refuses any ``bind``, ``connect``, ``connect_ex`` or ``sendto`` past
loopback, and any reverse lookup, because macOS asks for Local Network
permission the first time a process reaches past loopback. The server's bind
skips the standard library's ``getfqdn`` for the same reason. A real serve on
the tailnet may need that permission granted to the Python interpreter that
serves it, in System Settings > Privacy & Security > Local Network (ADR-008
D7).

The control panel (IDEA_027)
----------------------------

The web page above is being redesigned as a mobile control panel. The
decisions are ADR-009's, and the design of record (screens, components,
tokens, wording, the increment plan) is
:doc:`oracle-panel.md </architecture/oracle-panel>`.

- **Increment 3 has shipped**: the plain-language panel. ``oracle/panel``
  groups the rows by attention, counts them for the summary strip, and words
  every label from one table; ``web.view`` is its view, ``webactions`` reads its
  confirm and result words, and ``webpage`` draws the overview, the session
  detail, the leftovers screen and the bottom sheets ("What the page shows"
  and "Actions from the page" above).
- **Increment 4 has shipped**: the home-screen app, a manifest and icons
  served under the same token and a CSP that adds only ``manifest-src 'self'``
  and ``img-src 'self'``, the iOS standalone tags, and safe-area padding
  ("Who gets an answer" above). Both iOS behaviours D10 named were
  verified on an iPhone on 2026-10-25 (:doc:`oracle-panel.md </architecture/oracle-panel>`).
- **Increment 5 has shipped**: a one-line reason for a failed action
  (ADR-009 D9). When a job ends, ``webactions.summarise`` reads its kept
  output for the line invariant's CLI writes for its own errors
  (``invariant: <message>``) and for the last meaningful line, skipping blank
  lines, traceback frames, progress bars and rules; ``panel.why_words`` words
  them. A cause is named only from invariant's own line ("invariant could
  not find a value for destination_id."); anything else reads "Failed, exit
  N. ``<last line>``". The job's dict gains only ``words.why``, and the output is
  unchanged behind "Show full output".
- **Increment 6 has shipped**: orphan classes and close host (IDEA_025,
  ADR-009 D15), the oracle's first destructive power. This amends ADR-007's
  read-only premise (ADR-009 D1): the scan, the watcher and the gate cache
  stay read-only, and only a confirmed ``invariant oracle close-host`` signals
  anything ("Close host" below). *Decided and not built:* what ended tasks left
  and what can be made again goes by itself after one yes
  (:need:`DEC_ADR_051_D1`).
- **IDEA_030 increment 2 has shipped**: "New session…" in the top bar and a
  shortcut per project open a confirm sheet that starts a new Claude window,
  Remote Control on, in a registered project's main checkout, through
  ``oracle start-session``'s own path; the start is a "Starting…" card under
  Working until a scan sees its window ("Start a session" below, ADR-009
  D16).
- **ADR-027 increment 3 has shipped**: the chain on the phone. Its cards
  join Needs you, each project's row gains a chain line that opens its Chain
  screen, and every chain action runs the CLI's own verb through the confirm
  and the action above ("The chain on the phone" below).
- **IDEA_060's increments 1 to 7 have shipped** (ADR-029, accepted): each
  live window's last message, its conversation, sending, interrupting, and
  answering its questions and permission prompts, with the phone-rule list
  ("Shipped: a window's last message" and the sections after it below), and
  ``doctor``'s ``oracle talk`` row, what the page could not read with the
  Claude Code version ("Shipped: Claude Code drift in doctor" below).
- **Increment 7** adds the clean-up and unstick actions (IDEA_017). Each
  destructive action is confirmed, re-checks its precondition at confirm
  time, runs as an ``invariant`` command with no refusal override, and is
  never offered on a row BUG_040 (below) may have misattributed. Both facts
  they waited for have shipped: BUG_078 (true last activity) and IDEA_024
  (every live host's pid, its start token and its terminal, "Host liveness"
  above).

This section and the graph in "Where it sits" are updated as each increment
ships.

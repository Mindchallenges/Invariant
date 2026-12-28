``oracle/web``
==============

.. comp:: ``oracle/web``
   :id: COMP_ORACLE_WEB
   :part_of: SUB_ORACLE

   **Owns:** ``oracle web``: the Tailscale-only bind and its discovery, the ``Host``
   check, the page's view and freshness, ``WebApp`` (requests to responses, the
   ``Origin`` rules) and ``WebServer`` (the stdlib server, one per address,
   with a socket timeout and caps on headers and connections; over HTTPS, TLS
   per connection with the certificate ``tls`` keeps, and only a redirect for
   plain HTTP). Since ADR-027 increment 4, the service worker's route and a
   device's push subscribe and unsubscribe, through ``push``'s book
   (:need:`DEC_ADR_027_D41`). Since ADR-029 increment 1, each live window's
   last message, read through the injected ``SessionTalk`` on a paired
   device's state read and handed to the panel (:need:`DEC_ADR_009_D17`).
   Since increment 2, ``GET /api/session``: one row's live window read on
   demand, ``unchanged`` on the same cursor, at most 512 KiB
   (:need:`DEC_ADR_029_D21`). Since ADR-040 increment 3, the landings read
   through the injected ``Reviews`` on every state read, a failed read
   handed to the panel as an error, and ``GET /api/review``: one landing's
   verdicts (:need:`DEC_ADR_040_I3`), sorted and worded by the panel as that
   landing's screen since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`); since
   ADR-040 increment 4, each verdict's
   overturn key where the page may act, and ``/api/confirm``'s ``note``
   handed on with an overturn's key (:need:`DEC_ADR_040_I4`)

   What each session has asked its user, and how the paired devices stand with alerts, read with
   every state and handed to the panel; a read that fails costs its own part of the page alone
   (:need:`DEC_ADR_045_B236`, :need:`DEC_ADR_027_B237`)

   The app at the front (:need:`DEC_ADR_045_D2`, :need:`DEC_ADR_045_I4`, :need:`DEC_ADR_045_I27C`):
   ``/api/v1`` and every address nobody else has are answered by ``oracle/appapi``, which is called
   only once the ``Host`` and the token have been checked here. The old page is served at ``/old``,
   and at ``/`` where no app is built; ``/app`` and below, and ``/?open=…``, lead on with their query.
   The order in which an address is looked at is drawn in :need:`DEC_ADR_045_I27C`. It speaks HTTP/1.1
   and keeps a connection between requests by the rules of ``oracle/keepalive``;
   the token, the ``Host`` and the origin are asked on every one. A route's own
   body cap counts for a paired device only. A read of a conversation is
   ``oracle/talkreads``', the same for both pages (:need:`DEC_ADR_045_I15`).

   Once a device's token held, the store is told that it is here, and what the browser says it is goes with the code
   it uses, for its name. A device that is not trusted gets one page with the field for the code, in the words of
   :doc:`/architecture/interfaces/oracle-app/trusted-devices` (:need:`DEC_ADR_045_I19B`).

   **Never does:** Bind the wildcard; answer an unpaired device with anything
   but "not paired"; decide what may run; offer push over plain HTTP; read a
   transcript before the token verifies, or put its text in the document

``OWEB`` is the oracle's web page (IDEA_023, ADR-008), the first network
listener in the library. ``CLI --> OWEB`` serves it in the foreground. The
server binds only the Mac's Tailscale addresses and answers only paired
devices, every request with an answer: one whose handling raises gets a 500
naming the exception, its traceback goes to the web log, and a client gone
mid-answer is let go quietly (:need:`DEC_ADR_008_D25`). ``OWEB --> ODASH`` reads the document exactly as the TUI does
(``dashboard.load``) and draws its rows with ``dashboard.lines`` and its
``freshness`` rule. ``OWEB --> OSCAN`` is the row kinds it folds into a summary,
and ``OWEB --> OWATCH`` and ``OPAGE --> OWATCH`` are the staleness constants.
``OPAGE`` is the self-contained HTML. ``ODEV`` is the paired-device store under
the home: ``ODEV --> OINDEX`` is ``HomeStore``, the home's locked store, again.
``CLI --> ODEV`` is ``oracle web pair``, ``devices`` and ``revoke``. Address discovery
and the server are reached through two CLI seams the suite replaces, and the
web modules import neither ``hosts/`` nor Textual. ``OWEB --> OWACT`` is the
page's confirm-first actions (increment 2). ``OWACT --> OACT`` is the TUI's own
``step_for``, ``refusal``, ``describe`` and ``perform``, so the page adds a transport
and no rule. ``OWACT --> OSCAN`` is the stable row key the page names a row by.
``OWACT --> OHOME`` and ``ODEV --> OHOME`` are the owner-only files under the home:
the audit log and the paired devices, created private (ADR-008 D9–D14). The
action reaches the runner and the terminal launcher through the ``Actions`` the
CLI builds, so still no ``oracle → hosts`` arrow appears.

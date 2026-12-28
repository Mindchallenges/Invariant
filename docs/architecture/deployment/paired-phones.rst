Paired phones
=============

+--------------------------------+----------------------+---------------------------------------------------------------------+
| Request                        | Unpaired             | Paired                                                              |
+================================+======================+=====================================================================+
| ``GET /pair?code=…``           | the pairing form,    | the same                                                            |
|                                | code filled in;      |                                                                     |
|                                | spends nothing       |                                                                     |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``POST /pair`` (form, same     | redeems the code: a  | the same                                                            |
| origin)                        | 303 to ``/`` with    |                                                                     |
|                                | the cookie, else 403 |                                                                     |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /`` and every address    | 401, a minimal "not  | the app's page or file, or its own 404. Where no app is built       |
| nobody else has                | paired" page         | ``/`` is the old page (:need:`DEC_ADR_045_I27C`)                    |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /old``                   | 401, the same page   | the old page                                                        |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /app`` and below,        | 401, the same page   | 307 to the address without ``/app``, or to ``/old?open=…``, with    |
| ``/?open=…``                   |                      | its query                                                           |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /api/state``             | 401, the same page   | ``{document, view, freshness, jobs}``; a read that raises is a 503  |
|                                |                      | with its error, and the next read runs                              |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /api/confirm?row=<key>`` | 401                  | what the confirm shows:                                             |
|                                |                      | ``{row, subject, kind, lines, words, refused, nonce, expires_in}``; |
|                                |                      | no ``row`` is a 400, a row not there a 404                          |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``POST /api/act`` (JSON or     | 401                  | needs a same-origin ``Origin``: 202 with the job, else 403 (origin, |
| form: ``row``, ``nonce``)      |                      | nonce), 409 (refused, changed, busy), 503 (no read, no audit)       |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /api/job?id=<id>``       | 401                  | the job, to the device that started it; else 404                    |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /manifest.webmanifest``  | 401                  | the home-screen app's manifest, ``application/manifest+json``       |
|                                |                      | (IDEA_027 inc 4, ADR-009 D10); reads nothing                        |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /icon-180.png``,         | 401                  | the app's icon at that size, ``image/png``, drawn by                |
| ``/icon-192.png``,             |                      | ``frontdoor.icon``; reads nothing                                   |
| ``/icon-512.png``              |                      |                                                                     |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``GET /sw.js``                 | 401                  | the service worker (ADR-027 inc 4), ``text/javascript``, under its  |
|                                |                      | own ``default-src 'none'; img-src 'self'``; while push is offered,  |
|                                |                      | else 404                                                            |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``POST /api/push/subscribe``   | 401                  | needs a same-origin ``Origin``: keeps the browser's subscription    |
| (JSON)                         |                      | for this device, 200 ``{on}``; 403 (origin), 400 (not one the       |
|                                |                      | oracle keeps), 409 (push not offered now), 413, 503 (cannot write)  |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| ``POST /api/push/unsubscribe`` | 401                  | needs a same-origin ``Origin``: drops ``endpoint``, or every one    |
| (JSON ``{endpoint}``)          |                      | of this device's; 200 ``{removed}``, over HTTP too                  |
+--------------------------------+----------------------+---------------------------------------------------------------------+
| another address below ``/api`` | 401                  | 404; any address: 405 for a method that is not ``GET``              |
+--------------------------------+----------------------+---------------------------------------------------------------------+

**A request that raises** (:need:`DEC_ADR_008_D25`). Whatever a route's
handling raises past its own answers, ``WebApp.handle`` answers 500 with
``{"error": "<exception type>: <message>"}``, for example
``ModuleNotFoundError: No module named 'cryptography'`` from a passkey
registration on a Mac without the ``extra``, so the page's ``body.error``
names the reason instead of the browser's bare "Load failed". The traceback
goes to standard error, the web log under ``oracle install --web``, with no
request line, path or query (a ``/pair?code=`` is never logged). The reason
reaches only a paired device: the token is checked before any route runs. A
client that has gone while the answer is written (a broken pipe, a reset, a
TLS write on a closed connection) ends that connection quietly: no
traceback, and no second answer on a connection whose headers were sent.

The token is the ``invariant_oracle`` cookie (``HttpOnly; SameSite=Strict``, and
``Secure`` over HTTPS), or an ``Authorization: Bearer`` header. The token is checked before anything is
read, so an unpaired request costs no scan. Every response is ``no-store``,
``nosniff`` and ``Referrer-Policy: same-origin``: a referrer, and a ``?code=`` in
it, never leaves the origin, while the page's own form ``POST`` keeps its real
``Origin``. Under ``no-referrer`` a browser sent that ``POST`` with ``Origin: null``
and the pairing form refused itself (BUG_079, ADR-008 D5). The page's
Content-Security-Policy admits only its own nonce-tagged script and style,
``connect-src 'self'``, and, for the home-screen app, ``manifest-src 'self'``
and ``img-src 'self'`` (ADR-009 D10), and, for web push, ``worker-src 'self'``
(ADR-027 increment 4).

**The home-screen app** (IDEA_027 increment 4, ADR-009 D10). The panel's
``<head>`` links the manifest with ``crossorigin="use-credentials"``, so the
browser sends the device's cookie with that fetch, and ``/icon-180.png`` as
the ``apple-touch-icon``, and carries ``apple-mobile-web-app-capable``, a
``black-translucent`` status bar, the app's title and a ``theme-color``. The
manifest (``frontdoor.manifest``) names the app ("Session
Oracle", short name "Oracle"), opens ``/`` standalone within scope ``/``, takes
its background and theme colour from the ``bg`` token, and lists the 192- and
512-pixel icons. The icons are PNGs ``frontdoor.icon`` writes with ``zlib`` from the
tokens, the summary strip's four accents as a two-by-two grid on the page's
ground, inside a maskable icon's safe circle; nothing is fetched or shipped
as a file. All four routes sit behind the token like every other (ADR-008
D4), so an unpaired device gets the "not paired" page for them too. Every
page sets ``viewport-fit=cover`` and pads by ``env(safe-area-inset-*)``, and the
bottom sheet pads by the bottom and side insets. The "not paired" page links
``/pair``, so a home-screen app that does not share the browser's cookie can be
paired from inside itself. On an iPhone (2026-10-25) iOS sent the
cookie when it fetched the touch icon, and the home-screen app kept Safari's
pairing, so the token rule needs no exception (:doc:`oracle-panel.md </architecture/oracle-panel>`).

Pairing
-------

A device that is trusted can ask for the code too, from Settings in the app, with a passkey
(:doc:`/architecture/functions/oracle-app/a-device-is-trusted`). What the page for a device that is not trusted says, in each
state, is on :doc:`/architecture/interfaces/oracle-app/trusted-devices`: it has the field for the code itself.

``oracle web pair`` issues a 10-character code that lives 5 minutes
(``--ttl``) and works once, and prints it as two groups of five,
``ABCDE-FGHJK`` (``devices.display_code``), in the text and in its link
(``/pair?code=ABCDE-FGHJK``; redeeming drops the dash). It prints the link: the https name once a valid
certificate is kept, else a plain-HTTP link per tailnet address. Ten wrong
codes in a row cancel every pending one. The pairing form's ``POST`` refuses a
foreign ``Origin`` and lets a missing one through: the code, not the cookie, is
its credential (ADR-008 D11). ``oracle web devices`` lists the
paired devices and ``oracle web revoke <id>`` forgets one. The store is
specified in :doc:`state_model.md </architecture/state_model>`, "User-level state".

The paired devices
------------------

``invariant oracle web`` (IDEA_023, ADR-008) answers only a device that holds a
token, and ``<oracle home>/web/devices.json`` is where those devices are
recorded. It lives in ``web/`` rather than ``oracle/`` because it is not derived:
deleting it unpairs every device, and only ``oracle web pair`` and a phone can
make it again.

.. code:: json

   {"version": 1,
    "devices":  [{"id": "<8 hex>", "name": "iPhone 2", "hash": "sha256:<hex>",
                  "paired": "<iso>", "pairing": "<16 hex>", "seen": 1792640900.0}],
    "pairings": [{"id": "<16 hex>", "hash": "sha256:<hex>", "name": null, "expires": 1792640300.0}],
    "failed": 0}

**What it goes by** (:need:`DEC_ADR_045_I19B`). ``name`` is the one ``--name`` gave with the code; where that is null, what the
browser says it is when it uses the code: "iPhone", "iPad", "Mac", "Android device", "Windows computer", "Linux computer",
else "Device", with a number from the second on. It is read once and only to name the device; nothing is allowed or refused by it.

**Which code it used** is ``pairing``, the code's id, by which whoever asked for the code learns that it was used, or ends it before.
A device from before has none.

**When it was last here** is ``seen``, written after its token held and at most every ten minutes a device. It is a note: where it
cannot be written, the request is answered all the same. A device that was not here since has none.

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **Hashes only**                  | A device's token (256 random     |
|                                  | bits) and a pairing code are     |
|                                  | stored as their SHA-256, so the  |
|                                  | file is not a credential. The    |
|                                  | token is shown to nobody; the    |
|                                  | code only to the person who ran  |
|                                  | ``pair``.                        |
+----------------------------------+----------------------------------+
| **Single-use, short-lived        | A code is removed by the redeem  |
| codes**                          | that spends it, and expired ones |
|                                  | are dropped on every write.      |
|                                  | ``failed`` counts wrong codes in |
|                                  | a row; at ten every pending code |
|                                  | is cancelled, and a good redeem  |
|                                  | resets it.                       |
+----------------------------------+----------------------------------+
| **Owner-only from creation**     | ``web/`` is created ``0700``     |
|                                  | (and narrowed first if an older  |
|                                  | build made it wider), and each   |
|                                  | write's temporary file is        |
|                                  | created ``0600``, exclusively,   |
|                                  | before it is renamed over the    |
|                                  | file. Nothing is created with    |
|                                  | the process default and narrowed |
|                                  | afterwards, so the file is never |
|                                  | readable by anyone else, not     |
|                                  | even briefly (ADR-008 D14).      |
+----------------------------------+----------------------------------+
| **Locked writes, refused         | ``issue``, ``redeem`` and        |
| shapes**                         | ``revoke`` take                  |
|                                  | ``locks/devices.lock`` through   |
|                                  | ``HomeStore``. Like the index, a |
|                                  | newer ``version``, a non-object  |
|                                  | or a malformed list is refused   |
|                                  | rather than rewritten, and       |
|                                  | unknown keys survive.            |
+----------------------------------+----------------------------------+
| **Fails closed**                 | ``verify``, the one read on      |
|                                  | every request, answers "nobody"  |
|                                  | when the file cannot be read, so |
|                                  | a broken store locks devices out |
|                                  | rather than letting one in.      |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``paired`` (UTC ISO, to the      |
|                                  | second) and ``expires`` (epoch   |
|                                  | seconds) are the D14 exception   |
|                                  | again: under the home, never     |
|                                  | committed or rendered.           |
+----------------------------------+----------------------------------+

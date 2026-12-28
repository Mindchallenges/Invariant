Web push
========

Every oracle alert and every chain notice also reaches each phone that turned
push on, under the same rising-edge de-dup and owed-until-delivered ledgers
(:ref:`ruling 17 <adr-027-ruling-17>`, IDEA_013, :need:`DEC_ADR_027_D38` to
:need:`DEC_ADR_027_D43`). Push is one more notifier behind the seam: the
watcher and the chain step are unchanged, and push has no filter of its own.

+------------------+----------------------------------------+---------------------------+
| Module           | Owns                                   | Never does                |
+==================+========================================+===========================+
| ``push``         | ``PushBook`` (``web/push.json``: the   | Reach the network but     |
|                  | VAPID key pair, each paired device's   | through the injected      |
|                  | subscriptions), ``check_subscription``,| POST; send to an unpaired |
|                  | ``payload``, ``encrypt`` (RFC 8291),   | device; send more than    |
|                  | ``vapid_authorization`` (RFC 8292),    | the banner's text; import |
|                  | ``PushNotifier``, ``urllib_post``      | ``hosts/``                |
+------------------+----------------------------------------+---------------------------+
| ``notify``       | ``FanOutNotifier``, ``Outcome``,       | Decide what deserves a    |
|                  | ``NobodyToNotify``                     | notification              |
+------------------+----------------------------------------+---------------------------+
| ``web``          | ``/sw.js``, ``/api/push/subscribe``    | Offer push over plain     |
|                  | and ``unsubscribe``; this device's     | HTTP or without           |
|                  | push in ``/api/state``'s view          | ``cryptography``          |
+------------------+----------------------------------------+---------------------------+
| ``frontdoor``    | the service worker, for both pages     | Read a push's words       |
+------------------+----------------------------------------+---------------------------+
| ``webpage``,     | the old page's Notifications row and   | Hold the worker           |
| ``panel``        | its words                              |                           |
+------------------+----------------------------------------+---------------------------+
| CLI              | ``_oracle_notifier`` (the fan-out),    | Send a push itself        |
|                  | ``_oracle_push_post`` (a seam);        |                           |
|                  | ``oracle web`` hands the page the      |                           |
|                  | book; ``web revoke`` drops a device's  |                           |
|                  | subscriptions; ``notify-test``         |                           |
+------------------+----------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant Phone as Phone (the page, then its service worker)
       participant Web as oracle web
       participant Book as web/push.json
       participant W as oracle watch (a tick)
       participant Fan as FanOutNotifier
       participant PS as push service (Apple, Google, Mozilla, Windows)
       Phone->>Web: GET /api/state: the VAPID key, made on first need
       Phone->>Phone: register /sw.js, Turn on: pushManager.subscribe (the browser asks)
       Phone->>Web: POST /api/push/subscribe {endpoint, keys}, same origin
       Web->>Book: check_subscription, keep it for this device
       W->>Fan: notify(title, subtitle, message): a rising edge or an owed notice
       Fan->>Fan: the Mac banner (osascript), first
       Fan->>Book: the subscriptions of devices still paired
       Fan->>PS: POST aes128gcm ciphertext, VAPID, TTL 12 h, 5 s timeout
       PS-->>Fan: 201, 404 or 410 (pruned), a failure (reported, the endpoint rests 60 s)
       PS->>Phone: the ciphertext, which the browser decrypts
       Phone->>Phone: showNotification(title, subtitle and message), a tap opens the app

**What is sent** (:need:`DEC_ADR_027_D40`). The banner's own text, as JSON
``{title, subtitle, message, silent}``, cut to 120, 160 and 600 characters:
the title ``invariant: <project>``, the row's label or ``chain <action>``,
and the notice's one line. Never a brief, a prompt, a transcript or a path.
It is sealed for the browser's key and auth secret (RFC 8291, one
``aes128gcm`` record of 4096 bytes), so the push service relays ciphertext.
Each POST carries ``TTL: 43200`` (a phone that is off gets it within 12
hours), ``Urgency: high`` for an alert that sounds and ``normal`` for a silent
one, and a VAPID token (ES256, 12 hours) whose ``aud`` is the push service and
whose ``sub`` is the page's own https origin, the one the device subscribed
from.

**Where it is kept** (:need:`DEC_ADR_027_D39`). ``<oracle home>/web/push.json``,
beside ``devices.json``: a record, owner-only from creation, under
``locks/push.lock``, never in a manifest (:doc:`state_model.md
</architecture/state_model>`, "Web push"). The VAPID key is made the first
time the page offers push. A subscription belongs to the device whose token
posted it, at most four per device; ``oracle web revoke`` drops it, a send
skips any subscription whose device is no longer paired, and nothing is sent
when the paired devices cannot be read.

**When it is offered** (:need:`DEC_ADR_027_D41`). Only over HTTPS (a service
worker and the Push API need a secure context) and only where
``cryptography`` (a core dependency since ADR-037 ruling 3) is installed on the Mac.
Otherwise the page's Notifications row says why and offers nothing. An
endpoint is kept only when it is https on port 443 at one of the push services
browsers use (``push.apple.com``, ``fcm.googleapis.com``,
``push.services.mozilla.com``, ``notify.windows.com``, or a host below one),
so a paired device cannot point the oracle's POSTs elsewhere. Opting in is the
device's own setting, not an oracle action: it runs nothing on the Mac, and
the browser's own permission prompt is its confirm, so it has no confirm
sheet. On an iPhone, push works in the home-screen app (ADR-009 D10).

**The app is a second way to the same book** (:need:`DEC_ADR_045_I18B`). Its settings have the row "Alerts on this
device", for the device in hand alone: ``GET /api/v1/alerts`` says how it stands, ``POST /alerts``, ``/alerts/off`` and
``/alerts/test`` turn them on and off and send one test there. It subscribes with the same key and the same worker, so a
device that turned them on on one page has them on on the other. ``sub`` is then the page's name with no port.

**When a subscription ends** (:need:`DEC_ADR_027_B237`). The push service drops it (404 or 410),
the user turns alerts off, the device is revoked, its browser is paired anew, or a fifth one
takes the oldest's place. Each leaves one line in the audit log (:doc:`audit-log`), and the
book keeps why a device's last one ended. ``oracle/alerts`` reads from that how each paired
device stands:

.. mermaid::

   stateDiagram-v2
       [*] --> Never: paired
       Never --> On: Turn on
       On --> Failing: the last alert did not arrive
       Failing --> On: one arrived
       On --> Lost: the push service dropped it
       Failing --> Lost: the push service dropped it
       On --> Off: Turn off
       Failing --> Off: Turn off
       Lost --> On: Turn on
       Off --> On: Turn on
       On --> Moved: its browser is paired anew
       Moved --> On: Turn on

While no paired device is on, the page says so: under Problems with a button to Settings where one
lost them, else in one quiet row; where the Mac cannot offer them, with that reason instead. ``doctor`` says it in ``oracle alerts``. A loss from before
2026-12-25 has no record and reads as never.

**When a channel fails** (:need:`DEC_ADR_027_D38`). The Mac banner goes first,
so push never delays it. A POST takes at most 5 s; an endpoint that could not
be reached, or answered 429 or a 5xx, rests 60 s, so a slow push service costs
one timeout per device a minute, not one per notification. A 404 or 410
removes the subscription, as above. One device failing never stops another. The
fan-out counts a notification delivered once any channel delivered it (a question's notice
counts otherwise, :need:`DEC_ADR_045_B237`): the
ledger does not owe it again, the failure is a line in ``oracle watch``'s
output (``oracle watch: push to iPhone could not notify: …``), and that
device's row reads "On, but the last one did not arrive". A notification no
channel delivered stays owed, as before.

**The seams.** ``_oracle_push_post`` is the POST; ``conftest.py`` replaces it
for every test with one that refuses, and the socket guard refuses anything
past loopback besides. The tests run the real cryptography: RFC 8291's
example reproduced byte for byte, a round trip through a browser key made in
the test, and the VAPID signature verified with the public key the page is
given. The page's script and the service worker run whole under ``node`` or
``jsc`` against fakes of the push API.

As built for ADR-027 increment 4: web push
------------------------------------------

The Notifications row (ruling 17, :need:`DEC_ADR_027_D41`,
:need:`DEC_ADR_027_D42`), drawn from this page's tokens and components with
no mockup round, as ruling 16 has it. Where the build decided what the
ruling left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview's last block, after Projects: a section  |
|                                  | label and one list row with a row pill, the           |
|                                  | components the Projects section already uses. It is   |
|                                  | this device's setting, so it is not a card and never  |
|                                  | joins Needs you                                       |
+----------------------------------+-------------------------------------------------------+
| Confirm                          | None. Turning push on runs nothing on the Mac; the    |
|                                  | browser's own permission prompt is the confirm, and   |
|                                  | it must come from the tap itself, which a sheet's     |
|                                  | second tap would not keep on every browser. The pill  |
|                                  | is named for the deed, without "…"                    |
+----------------------------------+-------------------------------------------------------+
| What the server knows            | ``view.push``: whether the Mac offers push now, why   |
|                                  | not (``line``), the VAPID public key, whether this    |
|                                  | device has a subscription, and the row's line while   |
|                                  | it is on (``line_on``, with the last delivery error   |
|                                  | when there was one). ``null`` from a server built     |
|                                  | without push, and then no row                         |
+----------------------------------+-------------------------------------------------------+
| What only the browser knows      | Whether it has the push API (none: "This browser      |
|                                  | cannot receive them", or, on an iPhone outside the    |
|                                  | home-screen app, "Add this page to your Home          |
|                                  | Screen…"), whether the permission is blocked, and     |
|                                  | whether this browser holds a subscription, read again |
|                                  | on every refresh. The row says On only when the Mac   |
|                                  | has this device's subscription and this browser holds |
|                                  | one; the words are ``WORDS``'                         |
+----------------------------------+-------------------------------------------------------+
| The service worker               | Registered once the Mac offers push, from             |
|                                  | ``/sw.js`` (scope ``/``). It shows a push's title,    |
|                                  | its subtitle and message as the body, silent when the |
|                                  | Mac's banner is, with the 192-pixel icon; a tap       |
|                                  | focuses the open app, which is told the address of a  |
|                                  | screen and goes there itself, else opens it; the old  |
|                                  | page is left alone (:need:`DEC_ADR_045_I27C`)         |
+----------------------------------+-------------------------------------------------------+
| A key the browser subscribed     | Subscribing again with the Mac's key fails; the       |
| with before                      | script drops the old subscription and subscribes once |
|                                  | more                                                  |
+----------------------------------+-------------------------------------------------------+
| Turn off                         | Unsubscribes this browser and asks the Mac to drop    |
|                                  | that endpoint (every one of the device's when the     |
|                                  | browser holds none); allowed over plain HTTP too, so  |
|                                  | a device can always leave                             |
+----------------------------------+-------------------------------------------------------+

What could not be checked here, and is owed on a phone: that iOS sends the
device's cookie when it fetches ``/sw.js`` (the service worker sits behind the
token, ADR-008 D4, as the manifest and icons do), and that a push reaches the
home-screen app and shows its text.

Web push
--------

``<oracle home>/web/push.json`` holds what web push needs (ADR-027 increment
4, ruling 17, :need:`DEC_ADR_027_D39`): the oracle's VAPID key pair and each
paired device's push subscriptions. It lives in ``web/`` beside
``devices.json`` because it is a record, not derived: deleting it turns push
off for every device and makes a new key the next time the page offers push,
which every phone must subscribe to again.

.. code:: json

   {"version": 1,
    "vapid": {"private": "<base64url P-256 scalar>", "public": "<base64url point>",
              "created": "<iso>"},
    "subscriptions": [{"device": "<8 hex>", "endpoint": "<the push service's URL>",
                       "p256dh": "<base64url>", "auth": "<base64url>",
                       "origin": "https://<mac>.<tailnet>.ts.net:7341", "added": "<iso>",
                       "last_ok": "<iso>", "last_error": "<why>", "last_error_at": "<iso>"}],
    "ended": {"<8 hex>": {"why": "gone", "at": "<iso>"}}}

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **The key never leaves it**      | The VAPID private key signs      |
|                                  | every push; it is kept here and  |
|                                  | nowhere else, never in a         |
|                                  | manifest or a project, and only  |
|                                  | its public half is shown to a    |
|                                  | paired device.                   |
+----------------------------------+----------------------------------+
| **A subscription is a device's** | ``device`` is the paired device  |
|                                  | whose token posted it, at most   |
|                                  | four each, one endpoint to one   |
|                                  | device. ``oracle web revoke``    |
|                                  | drops the device's, and a send   |
|                                  | skips any whose device is no     |
|                                  | longer in ``devices.json``.      |
+----------------------------------+----------------------------------+
| **Only a push service's          | ``endpoint`` is https, port 443, |
| endpoint**                       | at ``push.apple.com``,           |
|                                  | ``fcm.googleapis.com``,          |
|                                  | ``push.services.mozilla.com`` or |
|                                  | ``notify.windows.com`` or below; |
|                                  | ``p256dh`` must be a P-256 point |
|                                  | and ``auth`` 16 bytes.           |
+----------------------------------+----------------------------------+
| **What the last send did**       | ``last_ok``, or ``last_error``   |
|                                  | and when, written by the watcher |
|                                  | after each push, so the page can |
|                                  | say "the last one did not        |
|                                  | arrive". A 404 or 410 removes    |
|                                  | the subscription.                |
+----------------------------------+----------------------------------+
| **Why it ended**                 | ``ended`` has, per device with   |
|                                  | none left, why its last one went |
|                                  | (``gone``, ``off``, ``moved``)   |
|                                  | and when. It goes when the       |
|                                  | device subscribes again or is    |
|                                  | revoked; a file without it reads |
|                                  | as before.                       |
+----------------------------------+----------------------------------+
| **Owner-only, locked, refused    | As ``devices.json``: ``web/`` is |
| shapes**                         | ``0700`` and every write's       |
|                                  | temporary file ``0600`` from     |
|                                  | creation; writes hold            |
|                                  | ``locks/push.lock``; a newer     |
|                                  | ``version`` or a malformed shape |
|                                  | is refused, and unknown keys     |
|                                  | survive.                         |
+----------------------------------+----------------------------------+
| **Clock times, machine-local**   | ``created``, ``added`` and the   |
|                                  | ``last_*`` times are UTC ISO to  |
|                                  | the second: ADR-007's D14        |
|                                  | exception, never committed.      |
+----------------------------------+----------------------------------+

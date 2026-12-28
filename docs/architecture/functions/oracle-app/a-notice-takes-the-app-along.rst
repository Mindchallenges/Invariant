A notice takes the app along
============================

.. func:: A notice takes the app along
   :id: FUNC_APP_NOTICE_TAPPED
   :uses: COMP_ORACLE_PUSH, COMP_APP_USE_CASES, COMP_APP_UI
   :decided_by: DEC_ADR_045_I14, DEC_ADR_045_I27C, DEC_ADR_027_D41

   A tap on a notice opens what it is about, in the app that is open already, and takes nobody away
   from what they are typing.

.. mermaid::

   flowchart TD
       TAP["a notice is tapped"] --> APP{"does it name /?open=…, from before?"}
       APP -- "yes" --> OLD["the old page, in a new window"]
       APP -- "no: without /app, if it begins so" --> OPEN{"is the app open?"}
       OPEN -- "no" --> NEW["a new window, at that address"]
       OPEN -- "yes" --> FRONT["the worker brings it forward, and hands it the address of a screen"]
       FRONT --> KNOWN{"a screen this app has, and not the one that is open?"}
       KNOWN -- "no" --> STAY["it stays as it is"]
       KNOWN -- "yes" --> BUSY{"is something typed, signed or asked?"}
       BUSY -- "no" --> GO["the app goes there"]
       BUSY -- "yes" --> SAY["Something else asks for you, with a link, and it stays"]

The two halves
--------------

**The service worker** (``/sw.js``, :doc:`/architecture/functions/oracle-page/web-push`) knows only which
windows there are, and by their addresses which one is the old page, at ``/old``, and which one stands at ``/pair``. Neither is ever moved. It hands an open app the notice's address in one message, ``{opens: "/task/…"}``, and
decides nothing. A notice kept from before the app took the front may name ``/app/…``: the worker takes that off. A window that still stands at ``/app/…`` is told the address as it knows it.

**The app** decides, because it alone knows what is half done: a text, a passkey, a question that waits
for its yes, or a field that has the keyboard. ``adapters/worker.ts`` hears the message,
``use-cases/calls.ts`` goes there or keeps it, and the frame shows what was kept, on every screen: it
stands under the header and stays in sight while the page is scrolled. A later one takes its place. It goes with a tap on "Look at it", with "Not now", and once
the screen it names is opened in another way.

When it goes wrong
------------------

- The address is not the app's, or names a screen the app was built without: the app stays where it is.
- The only window is the old page: it stays as it is, and the app opens beside it. One that was loaded at ``/`` before the app was there looks like the app by its
  address: it comes forward and shows the same call, until it is loaded again.
- The browser has no service worker, or the page came over plain HTTP: there are no notices then
  either.
- A sheet lies over the page: the line stands under it, and is read once the sheet is put away.

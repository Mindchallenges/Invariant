Trusted devices and standing permissions
========================================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I19` and :need:`DEC_ADR_045_I26`. Until then a device is
trusted and removed at the Mac, and today's page lists the permissions given from a phone.

.. ui:: The app's screen for trusted devices
   :id: UI_APP_DEVICES
   :uses: COMP_ORACLE_DEVICES, COMP_ORACLE_PHONERULES
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I26

   Which devices see Oracle, the alerts of the one in hand, what was always allowed from a phone, and
   trusting one more.

Board 29 · The list
-------------------

1. "Settings", back. "Trusted devices and passkeys". "No calls for you here, and nothing changes by itself."
2. **Trusted devices, 3,** this one first: "Ada's iPhone", "In your hand now. Trusted since 2 December.", with "Remove";
   the others with when they were last here. Then "Trust another device" (main).
3. **On this device:** "Alerts", "Your calls, and what the lines report. Never for an inspection.", "On"; "Send a test
   alert".
4. **Standing permissions, 2:** the line itself, "In Billing, from Ada's iPhone, today.", with "Remove". "What was allowed
   at the Mac is not listed here. Left alone, each permission stays."
5. **Signing:** "Who can sign", "2 devices, both Ada's.", which opens board 20 (:doc:`sign-off`). Technical details.

On a Mac it is the same column.

Trusting one more
-----------------

.. mermaid::

   sequenceDiagram
       participant H as The device in hand
       participant M as The Mac
       participant N as The new device
       H->>M: Trust another device, with a passkey
       M-->>H: a link and a code, once, for five minutes
       N->>M: opens the link, or types the code
       M-->>N: Oracle

- **The passkey first:** a sheet, "Trust another device?", "You get a link and a code. They work once, for five minutes.",
  the warning "**Be careful.** That device can then read every project and talk to its agents.", "Use my passkey" (main),
  "Go back".
- **The code:** how long it still works, "Open Oracle there", "On the other device, open this link, or type the code where
  Oracle asks for it. The device must be in your own private network.", the code in large letters, "Copy the link" (main),
  "Stop, trust nothing", "If you do nothing, the code ends by itself and no device is added."
- **On the new device:** "This device is not trusted yet", "Until you add it, it sees nothing. On a device that is
  trusted, open Settings, Trusted devices, and tap “Trust another device”.", the field "The code", "Trust this device"
  (main), "No other device at hand? The Mac can make a code too.", with the row "How, at the Mac".

Taking something back
---------------------

- **A permission:** "In Billing", "Ask me again for this?", the line, "The agent asks you again before it runs this line in
  Billing. If you go back, the permission stays and the agent goes on using it.", "Remove the permission" (main), "Go
  back". No passkey: it makes things stricter.
- **A device:** "Ada's iPad", "Remove this device?", "It is out at once: it sees nothing any more and gets no alerts. If it
  can sign, remove its passkey too, under “Who can sign”.", "The 1 permission it gave stays. You can remove it in the
  list.", "Remove the device" (main), "Go back", "It makes things safer, so it needs no passkey."
- **The one in hand:** "This device", "Remove the device in your hand?", "Oracle closes here at once. To see it again you must
  trust this device anew from another one or the Mac.", "Remove this device" (main), "Go back".

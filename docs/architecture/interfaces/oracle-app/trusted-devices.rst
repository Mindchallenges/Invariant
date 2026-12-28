Trusted devices and standing permissions
========================================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`. The design behind it is :need:`DEC_ADR_045_I19`, and :need:`DEC_ADR_045_I19B` as it is built. What happens
when one more is trusted is :doc:`/architecture/functions/oracle-app/a-device-is-trusted`. The old page lists the permissions given from
a phone too, for as long as it is there.

.. ui:: The app's screen for trusted devices
   :id: UI_APP_DEVICES
   :uses: COMP_APP_SETTINGS, COMP_ORACLE_PHONES, COMP_ORACLE_DEVICES, COMP_ORACLE_PHONERULES
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I19B, DEC_ADR_045_I26

   Which devices see Oracle, the alerts of the one in hand, what was always allowed from a phone, and
   trusting one more.

It is the screen ``devices`` of the settings' feature, behind the row "Trusted devices" on the settings' board (:doc:`screens`), without a tab.
It is the same for every project.

.. _oracle-app-devices:

Board 29 · The list
-------------------

1. "Settings", back. "Trusted devices and passkeys". "No calls for you here, and nothing changes by itself."
2. **Trusted devices, 3,** this one first: "Ada's iPhone", "In your hand now. Trusted since 2 December.", with "Remove";
   the others with when they were last here. Then "Trust another device" (main).
3. **On this device:** "Alerts", "Your calls, and what the lines report. Never for an inspection.", "On"; "Send a test
   alert".
4. **Standing permissions, 2:** the line itself, "In Billing, from Ada's iPhone, today.", with "Remove". "What was allowed
   at the Mac is not listed here. Left alone, each permission stays."
5. **Signing:** "Who can sign", "2 passkeys, both Ada's.", which opens board 20 (:doc:`sign-off`). Technical details.

On a Mac it is the same column.

*Where the board says nothing* (*design readings*):

- **A device goes by what its browser says it is,** "iPhone", "iPad", "Mac", "Android device", "Windows computer", "Linux computer", else
  "Device", with a number for a second one, "iPhone 2". An iPad may say that it is a Mac. One trusted at the Mac with ``--name`` has that
  name. A name is given once and never changes by itself.
- **Last here** is "Here a moment ago.", "Last here today.", "Last here yesterday.", "Last here on 2 December.", then "Trusted since 2
  December." The Mac notes it every ten minutes at most. A device that was not here since that is kept says only since when it is trusted.
- **"Alerts" opens the sheet it has in the settings;** "Send a test alert" is there while they are on, and what came of it stands under it, in the
  sheet's words. Row, sheet and button say how they stand after each of these, since all of them read it anew.
- **Passkeys are counted,** not devices: that is what the Mac knows. "1 passkey, Ada's.", "2 passkeys, both Ada's.", "3 passkeys, all
  Ada's.", "3 passkeys, of Ada and Bo.", "Nobody can sign yet."
- Of the permissions the newest is first. Three stand, the rest behind "<n> more".
- **The devices do not fold:** each stands there, however many there are, since seeing every one that can open Oracle is what the screen is for.

.. list-table:: The list, state by state
   :header-rows: 1
   :widths: 24 46 30

   * - State
     - What it says
     - What can be done
   * - It is there
     - the first line above
     - trust another, remove one, the alerts, take back a permission, who can sign
   * - The devices cannot be read
     - in the place of the first line: "Which devices are trusted cannot be read now. Look at it on the Mac. Until then none can be added or removed
       here." A list that was read before stays under it as it was
     - it is asked again by itself; at the Mac the line ``invariant oracle web devices``, which stands under Technical details where the list was
       read before
   * - This is the only device
     - the part has one row
     - "Remove" warns that only the Mac can trust one again
   * - No permission was given
     - in the part: "None was given from a device. What was allowed at the Mac is not listed here."
     - nothing is asked
   * - The permissions cannot be read
     - in the part: "They cannot be read now. Look at them on the Mac."
     - the line ``invariant oracle web rules`` under Technical details
   * - The alerts cannot be read, or none can come here
     - the row says "Cannot be read", or "Off"; its sheet says why, as in the settings
     - as there
   * - The app is built without the sign-offs
     - the part "Signing" says who can sign and leads nowhere; "It is done at the Mac."
     - the line under Technical details
   * - This device was removed meanwhile
     - the page for a device that is not trusted, below
     - as there

Trusting one more
-----------------

.. mermaid::

   stateDiagram-v2
       [*] --> Asked: Trust another device
       Asked --> [*]: Go back
       Asked --> Making: Use my passkey
       Making --> Asked: not signed, or it could not be made
       Making --> Open: signed
       Open --> Used: the other device used it
       Open --> Over: five minutes, or ten wrong codes
       Open --> Over: Stop, trust nothing
       Used --> [*]: Done
       Over --> [*]: Done

- **The passkey first:** a sheet, "Trust another device?", "You get a link and a code. They work once, for five minutes.",
  the warning "**Be careful.** That device can then read every project and talk to its agents.", "Use my passkey" (main),
  "Go back".
- **The code:** how long it still works, "Open Oracle there", "On the other device, open this link, or type the code where
  Oracle asks for it. The device must be in your own private network.", the code in large letters, "Copy the link" (main),
  "Stop, trust nothing", "If you do nothing, the code ends by itself and no device is added." The request for the passkey is filed as the sheet
  opens, since a browser asks for a passkey only inside a tap; "Go back" declines it, and after a failure one tap asks for a new one and the next
  one signs it.
- **On the new device:** "This device is not trusted yet", "Until you add it, it sees nothing. On a device that is
  trusted, open Settings, Trusted devices, and tap “Trust another device”.", the field "The code", "Trust this device"
  (main), "No other device at hand? The Mac can make a code too.", with the row "How, at the Mac". Where the page has no secure connection its warning
  of that stands above them, in every state below.

.. list-table:: The sheet, state by state
   :header-rows: 1
   :widths: 24 48 28

   * - State
     - What it says
     - What can be done
   * - Asked
     - the board's own words
     - "Use my passkey", "Go back"
   * - The passkey cannot be asked here
     - why, in the button's place, then "Run this line at the Mac:", ``invariant oracle web pair``; with no passkey for this page: "No passkey is
       registered for this page yet. Make one under “Who can sign”."
     - the line, with "Copy"
   * - Under way
     - "Getting it ready to sign.", then "Writing it down."
     - "Go back" while it is not signed
   * - It could not be made
     - "No code was made, and no device is trusted. Try again, or make one at the Mac."; went back or too late, as with every change
     - "Use my passkey" again
   * - The Mac has no address in your private network
     - "This Mac has no address in your private network now, so no other device could open Oracle. Connect it, then try again."
     - "Use my passkey" again
   * - The code is open
     - "It works for 4 minutes and 10 seconds more.", counted down, at its end "It is about to end.", since this device's clock may be a little off;
       and the board's words
     - "Copy the link", "Stop, trust nothing". Where nothing can be copied by itself, the link is marked to be copied by hand
   * - It was used
     - "“iPad” is trusted now. It sees every project." No code any more
     - "Done": the list, with it in it
   * - It is over
     - "The code has ended. No device can use it any more." No code any more. Whether one used it and was removed again since, the Mac does not say
     - "Done"; trusting another begins anew
   * - Stopped, and it was used a moment before
     - "It was used already: “iPad” is trusted now. If that is not yours, remove it in the list."
     - "Done"
   * - The Mac does not know it any more
     - "This code cannot be shown any more. If nobody used it, it ends by itself within five minutes." It is so after Oracle began anew
     - "Done"
   * - The Mac does not answer
     - the code stays, with its time, and the host's own sentence under it
     - it is asked again by itself
   * - The sheet is closed, or the page loaded again
     - the code is not shown a second time: it is in nothing that is kept. It ends by itself
     - trusting another begins anew

.. list-table:: On the device that is not trusted
   :header-rows: 1
   :widths: 24 48 28

   * - State
     - What it says
     - What can be done
   * - It opens Oracle, or was removed
     - the board's words, with an empty field
     - type the code, or "How, at the Mac": the line ``invariant oracle web pair``
   * - It opens the link
     - the same, with the code in the field. Nothing is used up by opening it
     - "Trust this device"
   * - The code does not work
     - "This code does not work. It is wrong, it was used before, or it has ended. Make a new one on a device that is trusted, or at the Mac."
     - type another
   * - The code was sent from another page
     - "This code did not come from this page, so nothing was changed. Type it here."
     - type it
   * - The Mac cannot keep it
     - "The Mac could not keep this device. Nothing was changed. Look at it on the Mac."
     - try again
   * - It worked
     - Oracle opens
     - everything
   * - It is trusted already
     - Oracle opens; the link's page can be used again and makes a second entry
     - remove the older one in the list

Taking something back
---------------------

- **A permission:** "In Billing", "Ask me again for this?", the line, "The agent asks you again before it runs this line in
  Billing. If you go back, the permission stays and the agent goes on using it.", "Remove the permission" (main), "Go
  back". No passkey: it makes things stricter.
- **A device:** "Ada's iPad", "Remove this device?", "It is out at once: it sees nothing any more and gets no alerts. If it
  can sign, remove its passkey too, under “Who can sign”.", "The 1 permission it gave stays. You can remove it in the
  list.", "Remove the device" (main), "Go back", "It makes things safer, so it needs no passkey."
- **The one in hand:** "This device", "Remove the device in your hand?", "Oracle closes here at once. To see it again you must
  trust this device anew from another one or the Mac.", where it gave one "The 1 permission it gave stays. If you do not want that, remove it in the
  list first.", "Remove this device" (main), "Go back".

.. list-table:: State by state
   :header-rows: 1
   :widths: 28 46 26

   * - State
     - What it says
     - What can be done
   * - A permission, asked about
     - the board's words
     - the two buttons
   * - It was open for more than two minutes, or the list was opened elsewhere
     - "This was open for a while. Nothing was removed. Look again."
     - "Remove the permission" again, which the sheet has asked for anew by then
   * - It is not there any more
     - "This permission is not there any more. The agent asks you already."
     - "Done"
   * - The Mac could not take it out
     - "It could not be taken out, so the agent goes on using it. Take it out at the Mac."
     - try again; the line under Technical details
   * - A permission, removed
     - "Removed. The agent asks you again from now on."
     - "Done": the list without it
   * - A device that gave none
     - without the sentence on what it gave; for one "The 1 permission it gave stays. You can remove it in the list."; for several "The 3 permissions it gave stay. You can remove them in the list."; where they
       cannot be read "What it was always allowed stays."
     - the two buttons
   * - It is not in the list any more
     - "This device is not trusted any more."
     - "Done"
   * - It could not be removed
     - "It could not be removed, so it still sees Oracle. Try again, or remove it at the Mac."
     - try again; the line under Technical details
   * - A device, removed
     - "“iPad” is out. It sees nothing any more."
     - "Done": the list without it
   * - The one in hand, and it is the only one
     - "Oracle closes here at once. To see it again you must trust this device anew from the Mac."
     - the two buttons
   * - The one in hand, removed
     - "Oracle is closed here now."; the header says that this device is not trusted any more, and where it can be trusted again. It is no failure:
       the Mac does not answer it from then on
     - "Trust it again", which opens the page of a device that is not trusted

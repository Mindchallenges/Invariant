A sign-off, and who can sign
============================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I13`. Until then today's page has both.

.. ui:: The app's screens for a sign-off
   :id: UI_APP_SIGNOFF
   :decided_by: DEC_ADR_045_I13, DEC_ADR_044_D8

   What an agent wants the user to allow, what follows from it, and every other way through; and the
   devices that can sign.

.. mermaid::

   stateDiagram-v2
       Lines --> SignOff: Look at it, on its card
       SignOff --> Passkey: Sign with your passkey
       Passkey --> Signed: the passkey was given
       SignOff --> Declining: Decline
       Declining --> Declined: Decline, with or without a note
       Declining --> SignOff: Go back
       SignOff --> AskedInstead: Ask for this instead, on another way
       Settings --> Signers: Who can sign
       Signers --> Make: Make a passkey on this device
       Make --> Approve: it is made, and signs nothing yet

Board 19 · What you are asked to allow
--------------------------------------

Its card is the first of all: "**Billing asks for your sign-off:** a one-time pass for “Open/closed”.",
with "Look at it". The screen, top to bottom:

1. "All lines", back to the front. Then "**Billing** asks for your sign-off, 12 minutes ago" and the
   title, "Give “Open/closed” a one-time pass?" (27 px on a phone, 36 on a Mac).
2. Its first line: "The agent waits for your yes or no. Nothing is written until you answer, and the
   request ends in 23 hours if you do not."
3. **What it does.** "This change may pass this one rule, once. The rule stays as it is, and every other
   rule still holds."
4. **What follows,** in a frame of its own when it cannot be undone, the first word in ``warn``:
   "**Permanent.** Each change is asked about once. After this one lands, nobody is asked about it again,
   and later changes are judged only on what they change themselves."
5. "It is written down with the task and named under Inspections once the work lands. The project's list
   of signed rulings keeps it too." Then the row **More about this choice**, "When it is right, what is
   not checked, and how it is undone.", which opens in place.
6. **Who asks, and why.** "An agent working in Billing asks you to sign this as Ada.", and its reason in
   its own words, quoted.
7. **What you sign,** a table: Rule, Pass ("one-time, for this one landing"), Project, Task, Signed by.
   Under it, not on the board (*design reading*), the row "The exact lines you sign", which opens the
   plan's own lines whole, as the house rules have it.
8. "Sign with your passkey" (main) and "Decline".
9. **Other ways through,** a row each, what it is and when it is right under it, opening in place:

   .. list-table::
      :header-rows: 1
      :widths: 36 64

      * - Way
        - Says
      * - Fix the cause, marked "Recommended"
        - "The agent fixes it. You sign nothing."
      * - Give this file a standing pass
        - "Right when the rule does not fit what this file is for."
      * - Make the rule only warn
        - "Right when the rule is too strict for this project, and not only for this change."
      * - Remove the rule
        - "Right when the rule itself is wrong for this project."
      * - Pass every checkpoint, this once, marked "Only at the Mac"
        - "Right when a checkpoint is itself broken and the work cannot wait."
      * - Not possible here
        - "What you might look for and will not find, and why."

10. What each answer means, in ``dim``: "If you sign, what is shown above is written and the agent carries
    on." "If you decline, nothing is written: the work stops and the agent reads your note." "If you do
    neither, nothing is written, and the request ends in 23 hours."
11. Technical details.

**A way, opened:** what it does ("The rule stops asking about this file."); what follows, framed; How far
it reaches; What is not checked; Where it is recorded; How it is undone; For; Against; the field "Say more
to the agent, if you like", with an example in it; and "Ask for this instead". Under it: "This declines the
request above. The agent then asks you to sign this one." Asking needs no passkey. After it the button
gives way to "Asked for “Give this file a standing pass” instead. The agent will send you a new request."
A way that is only at the Mac has the line to copy in place of the button.

**After it,** a sheet:

- *Signed.* "Signed as Ada", "A one-time pass", "What you signed is written now, and the agent carries on.
  You need do nothing more.", the rule and the task, "Once the work has landed it is named under
  Inspections.", "Done".
- *Declining.* "Nothing is signed", "Decline this request?", "The work stops there, and the agent reads what
  you write. Leave the note empty to decline without one.", the field "Why, for the agent, if you like"
  ("At most 280 letters."), "Decline" (main) and "Go back".
- *Declined.* "Nothing was written", "Declined", "The agent reads your note and goes on from there. You need
  do nothing more.", the note, "Done".

**Where signing is not possible** the button gives way to a block: "Sign it at the Mac", why in ``bad`` ("This
page has no secure connection, so it cannot ask for your passkey."), "Decline works here. To sign, run this
line at the Mac:", the line, "Copy the line" and "Decline".

**On a Mac** the request stands at the left and the other ways, what each answer means and the technical
details at the right.

Board 20 · Who can sign
-----------------------

Opened from the settings, and from a card when a passkey waits. Top to bottom:

1. "Settings", back. "Who can sign". "One device waits for your yes. Everything else here stays as it is
   until you change it."
2. **A new passkey,** in a block: "**A new device wants to sign as Ada:** Ada's iPad, 3 minutes ago. If it is
   not yours, say no. Until you answer it cannot sign anything.", with "Approve with my passkey" (main) and
   "It is not mine", which drops it at once and asks for nothing.
3. A block a signer, by name: each device, "This device. Added on 2 December.", with "Remove".
4. "A passkey is kept by the device and opened with your face, your finger or its code. Only the devices
   named here can sign for you."
5. "Make a passkey on this device", and Technical details.

**Making one:** a sheet, "This device cannot sign yet", "Make a passkey", "With it you can sign from this
device. Nothing is made until you tap the button, and it signs nothing until one of your other devices has
approved it.", the field "Your name, as it stands on what you sign", "Make a passkey" (main), "Go back".

**After it:** "Ada's iPad", "Now approve it", "This device has its passkey. Open Oracle on a device that
already signs as Ada and tap “Approve with my passkey”.", "No other device at hand? The Mac can approve it
too." with the line, "If nobody approves it, it signs nothing.", "Done".

**Removing one:** "Remove this passkey?", "It can sign nothing any more, from the moment you sign this. What it
signed before stays signed.", "Another device of yours has to sign the removal: this iPhone can. The last
passkey cannot be removed here, because without one nothing could be signed.", "Sign and remove" (main), "Go
back".

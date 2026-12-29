A sign-off, and who can sign
============================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built: the feature ``oracle-signing``. The design behind it is
:need:`DEC_ADR_045_I13`, how an answer travels is
:doc:`/architecture/functions/oracle-app/a-sign-off-is-answered`. The old page has both too, for as long as it is there.

.. ui:: The app's screens for a sign-off
   :id: UI_APP_SIGNOFF
   :uses: COMP_APP_SIGNING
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
       SignOff --> Over: it ended, or was answered elsewhere
       Settings --> Signers: Who can sign
       Signers --> Make: Make a passkey on this device
       Make --> Approve: it is made, and signs nothing yet
       Signers --> Remove: Remove
       Remove --> Signers: Sign and remove, or Go back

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
   For what a task works with (:need:`DEC_ADR_045_I18B`) the table has Task, or Tasks with the title of every one that is
   done with it, then Model and Effort, each where it is signed; and the title says both, "Let “Round the sums” work
   with Fable, high effort?".
   A new task (:need:`DEC_ADR_045_I26C`) has Task, by the name it gets on the line, then Place ("Next on the line", "At the end of the line",
   "Behind “The new report”") and Route before the two, each where it is signed. A route with fewer checkpoints has its warning above the button.
   A new conversation (:need:`DEC_ADR_045_I26D`), asked for from the app whose Oracle started anew meanwhile, has Conversation, by the name it will go by, Model, Effort and, where there is one, First message, whole. Its title is "Open “Billing look at the slow report” with Fable, high effort?".
   What it does: "Opens it on the Mac, in the project’s main folder.", then "Its agent begins with the message below." or "Its agent does nothing before you write to it." Where this page cannot ask for the passkey: "Without a passkey a conversation is opened at the Mac."
   Where a task named there has no title here, there is no table and the exact lines are shown instead.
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
gives way to "Asked for “Give this file a standing pass” instead." and what the agent does then (below).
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

Where the boards say nothing
----------------------------

Each a *design reading*, the smallest that fits.

**The sign-off:**

- *A warning,* where the engine has one, stands directly above "Sign with your passkey" and is read out with it, as
  :doc:`be-careful` has it.
- *The engine has no words for what is signed:* the exact lines stand open under "What you sign", in place of the table
  and its row. The title, the card and the table say what the signed plan is about, never what stopped the work.
- *More than one thing at once* is said to be more (*design reading*): "Give every file that lib/** names a standing pass from
  “Open/closed”?", "Give everything under app a standing pass …", "Give one exact text in one file …", "Make all the rules about
  which layer may use which only warn?" "One file" stands only where it is known to be one.
- *The Mac itself asks,* and no project: "**This Mac** asks for your sign-off".
- *On its way:* the button says "One moment" and nothing can be tapped twice.
- *No passkey was given:* "No passkey was given, so nothing is signed. Try again, or decline." One that could not be used:
  "The passkey could not be used, so nothing is signed. Try again, or decline."
- *The Mac did not answer* a yes or a no: "The Mac did not answer. Looking whether your answer arrived there." It looks until it
  knows, and sends nothing again by itself. Then the answer's own sheet, or "The Mac did not answer, and knows of no answer of
  yours. Nothing is written. Try again."
- *It ended, or was answered elsewhere,* while it was open: what became of it stands in a block in the place of the buttons, in
  the engine's words, and the keyboard goes there. The other ways and what each answer means go. What was typed and not sent is
  shown under it: "You had written this, and it was not sent:".
- *What comes after another way was asked for* is the engine's to say (*design reading*), since not every way brings a new request: "Asked for “Fix
  the cause” instead. The agent fixes it now."
- *The way asked for* is a row of what stands there after it, "Asked for instead" (*design reading*).
- *After another way was asked for* nothing else can be asked for: the other ways say "This request is over, so nothing can be
  asked for here."
- *On a Mac, once it is over,* the technical details stand under what became of it, since the right side is empty then.
- *"Done"* leads to the lines; closing the sheet leaves the screen, which says what became of it.
- *What is typed,* for the agent or to a way, outlives a refresh, a refusal and a reload of the tab. It goes once it is sent.

**Who can sign:**

- *"All lines" and "Settings"* are there where the app was built with them.
- *A key of its row* is named by the devices known to hold it, else "A passkey". Under it, once it has signed, "Last signed 3 days
  ago."
- *A waiting passkey whose device is not known* has "it was made" in its place, before how long ago (*design reading*).
- *Approved:* "Ada's iPad can sign now." *Refused:* "It is gone, and it never signed anything." Both are read out.
- *A yes, or "It is not mine", before the Mac has said how the list stands now,* where the screen was open before and stands there at once (:need:`DEC_ADR_050_D10`): "The Mac has not
  said yet whether this passkey still waits, so nothing was sent. Try again in a moment.", in the passkey's own block. No passkey is asked for. The sentence goes when the Mac has said it.
- *The Mac did not answer* one of the two: it is looked for, as with a sign-off. Then what came of it is told from that passkey: that it can sign now only where one signs that could not before, with its
  name and on its device; that it is gone only where none does. Where it waits no more and the other was done, elsewhere, nothing is said of it, and the list shows how it is. Where it still waits: "The Mac did not answer, and it waits as before. Try again."
- *One this page cannot approve* has its line in place of the button: "It is approved at the Mac, with this line:". "It is not mine"
  stays.
- *Your name* is filled in where all passkeys sign with one name. An empty name makes nothing.
- *This device signs already:* it can make another all the same; the sheet then says "This device can sign already".
- *This device can make none:* why, in place of the button.
- *After it, with nobody there who could approve it:* "No device signs as Ada yet, so the Mac approves it, with this line:".
- *Removing the only passkey:* no "Remove" on its row, and under it "The last passkey cannot be removed here, because without one
  nothing could be signed."
- *Which device signs a removal:* "Another device of yours has to sign the removal: this one can.", or, where this device holds no
  other passkey, "Another device of yours has to sign the removal. Your browser asks for it."
- *After a removal:* "It is removed", "It can sign nothing any more. What it signed before stays signed.", "Done".

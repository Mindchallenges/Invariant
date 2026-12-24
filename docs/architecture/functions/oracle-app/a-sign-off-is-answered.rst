A sign-off is answered
======================

.. func:: A sign-off is answered
   :id: FUNC_APP_SIGNOFF
   :uses: COMP_ORACLE_SIGNING, COMP_ORACLE_SIGNOFFS, COMP_APP_SIGNING, COMP_APP_USE_CASES
   :decided_by: DEC_ADR_045_I13, DEC_ADR_044_D8

   What an agent needs the user's word for is shown whole, and the user signs it, says no, or asks
   for another way, once, from any device they trust.

What a command files, and what it does with the answer: :doc:`/architecture/functions/signing/sign`.
What the screen shows: :doc:`/architecture/interfaces/oracle-app/sign-off`.

.. mermaid::

   sequenceDiagram
       participant C as The agent's command
       participant M as The Mac
       participant P as The app
       actor U as You
       C->>M: a request: the plan, and the ways beside it
       U->>P: opens its card
       P->>M: GET /signing/request, every five seconds
       alt you sign
           U->>P: Sign with your passkey
           P->>P: the passkey, asked in the tap itself
           P->>M: POST /signing/sign
           M->>M: checks the signature, and keeps it
       else you say no, or ask for another way
           U->>P: Decline, or Ask for this instead
           P->>M: POST /signing/decline, with your words and the way
       end
       M-->>P: what became of it
       C->>M: reads the answer: writes it, or stops and reads your words

One answer
----------

A yes, a no and another way are one answer in the app: while one is on its way none of the others
can be tapped. **No answer from the Mac is not a no.** The app then reads the request until it knows
how it stands: answered, or still open, and only then offers the buttons again. It never sends one
twice by itself. A read that began before an answer came is thrown away, so nothing old covers it.

What is typed is kept for its request in the tab's own store until it is sent, so a refresh, a refusal
and a reload leave it. While something is typed or signed the app does not load itself again.

A passkey for this device
-------------------------

.. mermaid::

   sequenceDiagram
       actor U as You
       participant N as The new device
       participant M as The Mac
       participant O as A device that signs
       U->>N: Make a passkey on this device
       N->>M: POST /signing/signers/begin
       M-->>N: a challenge, good for five minutes
       U->>N: a name, and the tap
       N->>N: the browser makes it, in the tap itself
       N->>M: POST /signing/signers/add
       M-->>N: it waits, and signs nothing
       U->>O: Approve with my passkey
       O->>M: POST /signing/signers/approve
       M-->>O: it can sign now

A browser makes a passkey only inside the tap, so what it needs is fetched when the sheet opens and
anew every two minutes, well before it runs out. Where the Mac did not answer after one was made, the
app looks among those that wait for the new one. **Removing** one is a change like a setting's: tapping
"Remove" makes the Mac file the request, and "Sign and remove" signs it with another passkey, on the same
sheet. "Go back" ends it, and so do three minutes.

When it goes wrong
------------------

- The page has no secure connection, or the browser no passkeys: declining and asking for another
  way still work, and signing has its line for the Mac.
- Another device answered first, or the request ended: the screen says so and offers nothing.
- The Mac refuses a signature: its sentence stands above the button, and it can be tried again.
- A passkey was made and the Mac knows of none: it can sign nothing. The app says so, and one more can
  be made.

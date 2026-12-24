Sign a ruling on the phone
==========================

A ruling command run with no terminal (an agent's, in a chained session)
files a signing request instead of only refusing, once the user has
registered a passkey (:need:`DEC_ADR_037`, rulings 1 to 4). The page is where
the passkey is made and where each request is signed; the command verifies
the signature itself before it writes.

+------------------------+----------------------------------------+---------------------------+
| Module                 | Owns                                   | Never does                |
+========================+========================================+===========================+
| ``signing``            | ``SigningPage``: the Signatures view,  | Write a ruling; write a   |
|                        | the creation options, the attestation  | signer but by an approval |
|                        | and the assertion, each checked with   | that verified; revoke a   |
|                        | ``core/signing`` before it is kept;    | key; offer signing over   |
|                        | since increment 3 a further key's      | plain HTTP; import        |
|                        | approval, asked of                     | ``hosts/``; record a      |
|                        | ``domains/signing.SignerApproval``;    | verdict                   |
|                        | since increment 8 a ruling's request   |                           |
|                        | declined, with an optional note and    |                           |
|                        | no passkey, audited. Increment 5's     |                           |
|                        | verdict card was retired by ADR-040    |                           |
|                        | increment 5                            |                           |
+------------------------+----------------------------------------+---------------------------+
| ``web``                | ``GET`` and ``POST                     | Accept a POST from        |
|                        | /api/signing/register``, ``POST        | another origin            |
|                        | /api/signing/sign`` and ``POST         |                           |
|                        | /api/signing/approve``; since          |                           |
|                        | increment 8 ``POST                     |                           |
|                        | /api/signing/decline``;                |                           |
|                        | ``view.signing`` in ``/api/state``     |                           |
+------------------------+----------------------------------------+---------------------------+
| ``webpage``, ``panel`` | the Signatures section, its words      | Hold a word of its own    |
+------------------------+----------------------------------------+---------------------------+
| CLI                    | the request, its push and the wait     | Trust the page's check:   |
|                        | (``_confirmed``); ``guidelines signer  | it verifies again         |
|                        | add``, ``list`` and ``revoke``;        |                           |
|                        | ``oracle web`` hands the page its      |                           |
|                        | ``SigningPage`` with the signer writer |                           |
|                        | and the audit; ``doctor``'s two rows   |                           |
+------------------------+----------------------------------------+---------------------------+

.. mermaid::

   sequenceDiagram
       participant A as agent's command (no terminal)
       participant H as <home>/signing/
       participant N as notifier (Mac banner, web push)
       participant P as Phone (the page)
       participant W as oracle web
       participant U as the user, at a terminal (once)
       P->>W: GET /api/signing/register, before the tap (a name being typed): options, a challenge, its seconds
       W->>H: issue_challenge: expired challenges dropped, the new one kept
       P->>P: the tap: navigator.credentials.create first (Face ID), with the held options
       P->>W: POST /api/signing/register {attestation, client data, name}
       W->>H: read_registration checks it, a pending registration
       U->>H: invariant guidelines signer add <id>: the key into the user config
       A->>A: plan the ruling, the digest of the planned confirmation
       A->>H: find the open request for the digest, else file one (nonce, who, when)
       A->>N: "signature wanted": project, command
       P->>W: GET /api/state: view.signing, the request, its lines and challenge
       P->>P: navigator.credentials.get (Face ID)
       P->>W: POST /api/signing/sign {request, assertion}
       W->>H: verify_assertion with the signer's key, the signature kept
       A->>H: the signature, read every 2 s for up to 10 min
       A->>A: verify again, spend the nonce, append the record to signed-rulings.jsonl
       A->>A: write the ruling, ruled: {..., signed: <record id>}
       Note over P,A: or, since increment 8, the user declines instead
       P->>W: Decline…: POST /api/signing/decline {request, note, way} (no passkey)
       W->>H: the decline kept beside the request (declines/<id>.json), audit signing-declined
       A->>H: the decline, read with the signature every 2 s
       A->>A: nothing written, exit 1, refused "declined", the note and the way asked for instead

**What the page shows** (:need:`DEC_ADR_037_D9`). ``view.signing`` is
``null`` from a server built without a ``SigningPage``. Otherwise it says
whether this server offers signing now and why not (plain HTTP has no RP id
and no secure context), each open request with its project, command, signer,
shown lines, question, challenge, RP id and allowed key ids, and each pending
registration with the line to run. The words are ``panel.WORDS``'.

**What is checked where.** The page's POSTs come from its own origin and carry
the device token, as every action does. The Mac checks an attestation's client
data (``webauthn.create``, the challenge it issued within 5 minutes, an
``https`` origin on its own name), the RP id hash, the user present, user
verified and attested-data flags, and the COSE key (EC2, ES256, P-256); the
attestation statement is not checked, since a key is trusted only once the
user adds it at a terminal. It checks an assertion against the request's
challenge and the signer's key before keeping it, so a bad one is refused at
once, and the command checks it again before it writes.

**Declining a ruling** (ADR-037 increment 8, rulings 25 to 31,
:need:`DEC_ADR_037_D29`, :need:`DEC_ADR_037_D30`). A ruling's card (every
request, since ADR-040 increment 5 retired the verdict request: a guideline
ruling, ``queue add --model``, ``queue model``, a ``session next``
continuation) has "Decline…" beside
"Sign…": an optional note of at most 280 characters, then ``POST
/api/signing/decline`` ``{request, note}``, guarded as ``sign`` is and
taking no passkey. The signing home keeps ``{at, note}`` in
``signing/declines/<id>.json`` under its lock: whichever of a signature and
a decline reaches the lock first holds, and a request signed, spent,
expired or declined answers 409. The page audits
``signing-declined`` with the device, the request, its command and project,
and the note. The request is neither spent nor open: the card goes, and the
waiting command, which reads the decline with the signature, ends its wait
with ``refused: "declined"`` and the note, writing nothing; the same plan
meets the same declined request until it expires (24 h), so nothing is
filed or pushed again.

**Asking for another way** (:need:`DEC_ADR_044_I4`). ``way`` beside the note is the id of a way the
request offers. The decline keeps that way's title and the line to run, and the command answers with
them: :doc:`/architecture/functions/signing/ways-to-settle`, "What a request carries".

**A further device's key** (ADR-037 increment 3, :need:`DEC_ADR_037_D12`,
:need:`DEC_ADR_037_D15`). A pending registration under a name that already
has a signer is approved on the page by a key of that name, with no
terminal: the registration was filed with a nonce, and the view carries the
approval's challenge (``sha256(digest | nonce | name | created)``, the digest
over ``{approve, name, key_id, public_key, rp_id}``), the name's keys bound
to this RP id and the expiry (24 h), never the new key. ``POST
/api/signing/approve`` ``{pending, assertion}`` is guarded as ``sign`` is.
``SignerApproval`` checks the registration (filed with a nonce, not expired,
its key neither revoked nor registered), that the assertion's key is one of
the name's and verifies over the challenge, spends the nonce, writes the
signer with ``core/home.add_signer`` (the writer the CLI injects) and drops
the registration; the approval is audited as a confirmed action
(``signer-approved``, amending :need:`DEC_ADR_009_D1`). A user config
holding comments is not written: the answer names ``invariant guidelines
signer add <id>``, and the registration stays for it. A first key, or a key
under a new name, is still added at a terminal (ruling 6).

.. mermaid::

   sequenceDiagram
       participant P as Phone, already a signer of the name
       participant N as New device (the page)
       participant W as oracle web
       participant S as SigningPage, SignerApproval
       participant H as <home>/signing/
       participant C as user config
       N->>W: POST /api/signing/register {attestation, name}
       W->>H: a pending registration with a nonce and its created time
       P->>W: GET /api/state: the registration approvable, its challenge, the name's keys
       P->>P: Approve…: navigator.credentials.get first (Face ID)
       P->>W: POST /api/signing/approve {pending, assertion}
       W->>S: approve: the registration, the name's key, verify_assertion
       S->>H: spend_nonce (one use)
       S->>C: add_signer: the new key under signing.signers
       S->>H: drop the registration, audit signer-approved

**A revoked key** (:need:`DEC_ADR_037_D13`) is no longer among the signers,
so it signs and approves nothing here, and the view drops it from a request's
allowed keys.

**The tap's user activation** (BUG_175, :need:`DEC_ADR_037_B175`). WebKit
opens the passkey sheet only when the credential call runs inside the tap's
transient user activation, so the page fetches a registration's options before
the tap and holds them while they can outlast the sheet; the options carry
the challenge's ``seconds`` (``CHALLENGE_SECONDS``). A challenge is single
use, and one an attempt left behind is never taken; each issue drops every
expired one, so prefetching keeps at most the live few in
``signing/challenges/``.

**Signed verdicts, retired** (ADR-040 increment 5, :need:`DEC_ADR_040_D10`,
:need:`DEC_ADR_040_I5`). ADR-037 increment 5 (:need:`DEC_ADR_037_D17`,
:need:`DEC_ADR_037_D18`) let a review agent file its verdicts as one request
the owner signed for the verdicts kept, rejecting any with a note. The
command, the request's kind, its card and its two routes (``POST
/api/signing/reject``, ``POST /api/signing/return``) are gone, with no shim:
every request the page shows is a ruling's, and a judgement verdict reaches
the user only after the fact, in the Recent reviews feed
(:need:`DEC_ADR_040_D8`). A request file an earlier version wrote with
``kind: verdicts`` reads as a request, the key ignored; none was still open,
and an expired request is never shown, signed or declined.

As built for ADR-037 increment 1: Signatures
--------------------------------------------

The Signatures section (:need:`DEC_ADR_037_D9`), drawn from this page's
tokens and components with no mockup round, as the Notifications row was.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview, after Projects and before               |
|                                  | Notifications: a section label, one card per open     |
|                                  | request, then a list row for this device's passkey    |
+----------------------------------+-------------------------------------------------------+
| A request's card                 | The project as the kicker, the command as the title,  |
|                                  | every shown line in the inset block (monospace, set   |
|                                  | with ``textContent``), the question as the note, the  |
|                                  | signer, and a primary "Sign…" button. The passkey's   |
|                                  | own sheet (Face ID) is the confirm, so there is no    |
|                                  | second sheet. The tap's first deed is                 |
|                                  | ``navigator.credentials.get``: the request's          |
|                                  | challenge is already in the view                      |
+----------------------------------+-------------------------------------------------------+
| The tap's user activation        | WebKit opens the passkey sheet only for a             |
|                                  | ``navigator.credentials`` call made inside the tap's  |
|                                  | transient user activation; a modal prompt, an awaited |
|                                  | round trip or a ``.then`` before it spends it, and    |
|                                  | then no sheet appears (BUG_175,                       |
|                                  | :need:`DEC_ADR_037_B175`). So neither handler asks,   |
|                                  | fetches or waits before its credential call           |
+----------------------------------+-------------------------------------------------------+
| Register                         | Under the passkey row, a row with a field for the     |
|                                  | signer's name (as rulings are given, ``--by``; 1 to   |
|                                  | 64 characters) and the "Register…" pill. No modal     |
|                                  | prompt. The creation options, and with them one       |
|                                  | challenge, are fetched before the tap: when the field |
|                                  | takes focus or a name is typed, and again on a        |
|                                  | refresh once those held could not outlast the         |
|                                  | passkey sheet (the challenge lives the ``seconds``    |
|                                  | the options carry, 5 minutes; the sheet up to 2, so   |
|                                  | options are held for at most 2½ minutes). A tap takes |
|                                  | the held options, once, so its first deed is          |
|                                  | ``navigator.credentials.create``, and the next        |
|                                  | attempt fetches a new challenge. With no name, or no  |
|                                  | fresh options yet, the tap says so under the field    |
|                                  | and creates nothing. The row then says the line to    |
|                                  | run at a terminal: ``invariant guidelines signer add  |
|                                  | <id>``                                                |
+----------------------------------+-------------------------------------------------------+
| The name field and the refresh   | While the field has focus a refresh does not redraw   |
|                                  | the overview, as an "Other" answer's field, so the    |
|                                  | caret stays; leaving the field draws nothing at once  |
|                                  | (the tap that left it must still find its pill), the  |
|                                  | next refresh does. A tap on Register… ends the hold.  |
|                                  | iOS leaves focus on a field when a button is tapped,  |
|                                  | so any touch or pointer-down off the field also ends  |
|                                  | the hold, with no redraw at that moment: the overview |
|                                  | cannot stay frozen                                    |
+----------------------------------+-------------------------------------------------------+
| Registered signers               | Once a signer is added at the terminal, its pending   |
|                                  | registration's line goes, and the passkey row's line  |
|                                  | names every registered signer instead of inviting a   |
|                                  | first registration: "Signs as Ada (added 2026-12-02). |
|                                  | Register… adds another device." The view carries      |
|                                  | each signer's name and date (``registered``), never   |
|                                  | its key (:need:`DEC_ADR_037_S1`)                      |
+----------------------------------+-------------------------------------------------------+
| Not offered                      | Over plain HTTP the row says why and offers nothing;  |
|                                  | a browser without WebAuthn says so                    |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Signed" in the card's note; the card goes once the   |
|                                  | command has spent the request                         |
+----------------------------------+-------------------------------------------------------+
| A failure                        | Shown prominently with its reason, never only in a    |
|                                  | row's line: a problem-coloured inset (``role=alert``) |
|                                  | in the request's card for a signature ("Not signed:   |
|                                  | …"), and under the passkey's rows for a registration  |
|                                  | ("No passkey was made: …"), the browser's error name  |
|                                  | with its message (``NotAllowedError: …``) or the      |
|                                  | Mac's refusal                                         |
+----------------------------------+-------------------------------------------------------+

What could not be checked here, and is owed on a phone: creating a passkey in
iCloud Keychain from the page on the Mac's Tailscale name, and signing a
request with Face ID.

As built for ADR-037 increment 3: Approve…
------------------------------------------

A further device's passkey approved by a device that already signs under the
same name (:need:`DEC_ADR_037_D12`, :need:`DEC_ADR_037_D15`), drawn from the
same tokens and components, with no mockup round.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The pending registration's row in the Signatures      |
|                                  | section, under the passkey rows                       |
+----------------------------------+-------------------------------------------------------+
| An approvable registration       | Its line reads "Approve on a device that signs as     |
|                                  | {name}, or run this at a terminal on the Mac:" above  |
|                                  | the terminal line, with an "Approve…" pill. Only a    |
|                                  | device holding one of the name's keys can sign it;    |
|                                  | the passkey sheet offers only those keys              |
+----------------------------------+-------------------------------------------------------+
| Any other registration           | A new name, an expired or spent registration, or one  |
|                                  | filed before increment 3 keeps "Run this at a         |
|                                  | terminal on the Mac to add {name}'s key:" and no pill |
+----------------------------------+-------------------------------------------------------+
| The tap                          | Its first deed is ``navigator.credentials.get`` with  |
|                                  | the challenge already in the view (BUG_175's rule)    |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Approved: {name}'s new key signs from now on." as a  |
|                                  | note; the row goes on the next refresh, and the       |
|                                  | passkey row then names the signer's date as before    |
+----------------------------------+-------------------------------------------------------+
| A failure                        | A problem inset (``role=alert``) under the passkey    |
|                                  | rows: "Not approved: …", the browser's error or the   |
|                                  | Mac's refusal, which names the terminal line where    |
|                                  | the Mac cannot write the user config                  |
+----------------------------------+-------------------------------------------------------+

Owed on a phone, as for increment 1: approving a second device's passkey with
the first device's Face ID.

ADR-037 increment 5: a verdict request's card (retired)
-------------------------------------------------------

The "Verdicts to sign" card (rulings 12 and 13, :need:`DEC_ADR_037_D18`)
listed a review agent's verdicts in one request, each with Reject… and a
note, Keep, one "Sign {n} kept…" and Send back. ADR-040 increment 5 retired
it with its command and routes (:need:`DEC_ADR_040_D10`,
:need:`DEC_ADR_040_I5`), with its twelve words: the Signatures section shows
only rulings' cards. Its inset (``verdictInset``) lives on as the Recent
reviews feed's, where the user sees every recorded verdict after the fact.

ADR-037 increment 8: Decline… on a ruling's card
------------------------------------------------

A ruling the user will not give is declined on the page, ending the
command's wait (rulings 25 to 27, :need:`DEC_ADR_037_D30`), drawn from the
same tokens and components with no mockup round, as Approve… and Reject…
were.

+----------------------------------+-------------------------------------------------------+
| Question                         | Design                                                |
+==================================+=======================================================+
| Where it lives                   | Every ruling's card in the Signatures section: a      |
|                                  | guideline ruling, ``queue add --model``, ``queue      |
|                                  | model`` and a ``session next`` continuation. A        |
|                                  | pending registration's row gets nothing               |
+----------------------------------+-------------------------------------------------------+
| Decline…                         | A secondary button ("btn") beside the primary         |
|                                  | "Sign…", in the same button row, while the request is |
|                                  | unsigned and the section offers signing. It needs no  |
|                                  | passkey, so it shows where the browser cannot use     |
|                                  | passkeys too                                          |
+----------------------------------+-------------------------------------------------------+
| The note                         | The tap opens an inline field under the card ("Why,   |
|                                  | for the agent (optional)", at most 280 characters)    |
|                                  | with a "Decline" pill. An empty note declines with    |
|                                  | none. While the field has focus a refresh does not    |
|                                  | redraw the overview, as the rejection's field; a      |
|                                  | touch off it ends the hold                            |
+----------------------------------+-------------------------------------------------------+
| After a tap                      | "Declined. The command stops and the agent reads your |
|                                  | note." as the card's note; the card goes on the next  |
|                                  | refresh, since a declined request is no longer open   |
+----------------------------------+-------------------------------------------------------+
| A failure                        | A problem inset (``role=alert``) in the card: "Not    |
|                                  | declined: …", the Mac's refusal (signed, expired or   |
|                                  | declined already)                                     |
+----------------------------------+-------------------------------------------------------+

Owed on a phone: declining a waiting ruling with a note, and seeing the agent
quote it.

11 · A signature (built, increment 2)
-------------------------------------

The detail screen's spacing. Top to bottom: the back link "‹ Sessions";
the kicker "Signature · <project>"; the question as the 28 px title ("Sign
an exception for one session?"); the chip "Waiting for your signature ·
<age>"; under it one line saying what is asked and what follows doing
nothing ("The agent that asked is waiting. Nothing is written until you
answer, and the request ends in <time> if you do not.", or "Signed. The
command writes it now." once signed; a design reading made to meet
guideline 6 that board 2 of the mockup does not draw, :need:`DEC_ADR_043_I2`);
a card "What it does", one or two plain sentences; a card "Who
asks, and why", a sentence and the agent's own note as its note line; the
label "What you sign" over an inset block of the signed lines in monospace;
"Sign with your passkey" (primary, 52 px) and "Decline…" (secondary,
52 px), stacked; a quiet card of three sentences beginning "If you sign",
"If you decline" and "If you do neither", the last with the time the
request has left; "Technical details", closed. Decline… opens, under the
buttons, the note field of today's card ("ADR-037 increment 8" above). A
failure is the problem-coloured inset of "As built for ADR-037 increment
1".

.. ui:: Panel screen: A signature
   :id: UI_PANEL_SIGNATURE
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for one open signing request: what it does,
   who asks, what the signature covers, Sign and Decline, and what follows
   each. ``oracle/panel`` words it from ``oracle/signing``'s read and
   ``oracle/webpage`` draws it (:need:`DEC_ADR_043_D4`).

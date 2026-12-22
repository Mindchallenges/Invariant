.. _adr-037:

ADR-037 — Signed rulings: a ruling the user confirms with a passkey on the oracle page
======================================================================================

.. dec:: A ruling that asks the user at a terminal may instead be signed with the user's passkey on the oracle page, and invariant verifies the signature before it writes
   :id: DEC_ADR_037
   :status: accepted
   :amends: DEC_ADR_032_D7, DEC_ADR_033_I5, DEC_ADR_021_D7
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING, COMP_CORE_HOME, COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SESSION, COMP_CMD_GUIDELINES, COMP_CMD_RULES, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_ORACLE_PUSH, COMP_CORE_RULES, COMP_CORE_RULINGS, COMP_CMD_SETUP

   - **Status:** Accepted (ruling: user, 2026-11-30). The design was put to
     the user as one proposal and approved, with four interview answers,
     recorded below as rulings :ref:`1 <adr-037-ruling-1>` to
     :ref:`4 <adr-037-ruling-4>`. Decisions marked *design reading* fill
     in what the rulings left open; the user may overrule any of them.
     Increment 3's interview (the user, 2026-12-04) gave rulings
     :ref:`5 <adr-037-ruling-5>` to :ref:`7 <adr-037-ruling-7>`, and
     increment 4's (the user, 2026-12-04) rulings :ref:`8 <adr-037-ruling-8>`
     to :ref:`10 <adr-037-ruling-10>`.
   - **Amended 2026-12-04** (increment 5, signed guideline verdicts): the
     user's interview gave rulings :ref:`11 <adr-037-ruling-11>` to
     :ref:`14 <adr-037-ruling-14>`, designed by :need:`DEC_ADR_037_D16` to
     :need:`DEC_ADR_037_D20`. A judgement verdict a review agent proposes is
     signed by the owner on the oracle page, one request per landing, and a
     ruling that moved only exceptions, baselines or ruled entries no longer
     takes the pin away from the verdicts. This amends ADR-012's DN-6 as
     :need:`DEC_ADR_012_B115` amended it.
   - **Amended 2026-12-04** (IDEA_085, agents record their verdicts): the
     user's ruling :ref:`15 <adr-037-ruling-15>`, designed by
     :need:`DEC_ADR_037_D21`. A review agent judges its guideline verdicts,
     records them itself with ``guidelines verdicts submit`` and proceeds.
     A signing request is filed only for what an agent cannot run itself: its
     own command refused for permission, a ruling that is terminal-only or
     user-run, or a forced advance. This amends ruling
     :ref:`14 <adr-037-ruling-14>` and :need:`DEC_ADR_037_D20`; the verdict
     request, its card and rulings 12 and 13 stay, for the exception.
   - **Amended 2026-12-06** (IDEA_087, an entry on a costly model is
     signed): the item's rulings of 2026-12-05, recorded here as rulings
     :ref:`16 <adr-037-ruling-16>` to :ref:`20 <adr-037-ruling-20>`, and the
     design interview of 2026-12-06, rulings :ref:`21 <adr-037-ruling-21>`
     to :ref:`24 <adr-037-ruling-24>`, designed by :need:`DEC_ADR_037_D22`
     to :need:`DEC_ADR_037_D28`. A queue entry on a model at or above a
     configured minimum model is added, or switched to it, only once the
     user signs it; the chain then runs it on that model. This amends
     ADR-030 D3 and D6 (:need:`DEC_ADR_030_D3`, :need:`DEC_ADR_030_D6`). The
     same route is what BUG_182 and IDEA_086 would use; their scope stays
     theirs.
   - **Amended 2026-12-06** (IDEA_084, a Decline on the page): the user's
     answers of 2026-12-06, recorded here as rulings
     :ref:`25 <adr-037-ruling-25>` to :ref:`31 <adr-037-ruling-31>`,
     designed by :need:`DEC_ADR_037_D29` to :need:`DEC_ADR_037_D34`. A
     ruling's signing request may be declined on the oracle page, with an
     optional note and no passkey; the waiting command answers
     ``declined`` at once, writes nothing, and answers so again to the same
     plan until the request expires. This amends ruling
     :ref:`10 <adr-037-ruling-10>`, :need:`DEC_ADR_037_I4`'s "Declining",
     :need:`DEC_ADR_037_D1`'s wait, :need:`DEC_ADR_037_D23`'s exits and
     :need:`DEC_ADR_037_D25`'s continuation.
   - **Amended 2026-12-06** (ADR-040, agents' judgements overseen after
     the fact): the user's rulings of 2026-12-06, recorded there. On the
     signing route ``--to`` names the signer asked and ``--by`` is refused
     (:need:`DEC_ADR_040_D4`, amending D7); the reviewer's propose
     fallback leaves its template (:need:`DEC_ADR_040_D5`, amending D20
     and D21); ``verdicts propose`` and its card retire in ADR-040's last
     increment (:need:`DEC_ADR_040_D10`, amending D17 to D19).
   - **Date:** 2026-11-30
   - **Backlog:** none; the work is queue entry Q238 (a free label), an
     emergency the user raised.
   - **Amends:** ADR-032 D7 (:need:`DEC_ADR_032_D7`): the user's ruling on
     a guideline is still the user's, and may now be given with a signature
     as well as at a terminal. ADR-033 increment 5
     (:need:`DEC_ADR_033_I5`): ``guidelines plugins essential`` and
     ``approve`` take the same second route. ADR-021 D7
     (:need:`DEC_ADR_021_D7`), the terminal record they lean on: a signed
     record is a second proof that the user, not the agent, gave the
     ruling. ``rules loosen`` and ``rules carry-over`` are not changed.

Context
-------

Every command that records the user's ruling on a guideline asks at a
terminal and refuses without one: ``guidelines except``, ``loosen``,
``retire``, ``adopt``, ``guidelines plugins essential`` and ``approve``, and
``invariant override`` naming an ``owner: user`` guideline. They share one
helper in the CLI, ``_confirmed``, and its refusal ("a ruling on a guideline
is the user's to record ... at a terminal"). A chained session runs with no
terminal, so a ruling it needs stops the chain until the user comes to the
Mac and runs the line by hand.

The oracle page is already on the user's phone, over HTTPS on the Mac's
Tailscale name (ADR-008 D19 to D24), and can reach the phone by web push
(ADR-027 increment 4). A passkey (WebAuthn, ES256 over P-256) created by that
page lives in the user's keychain, is never exported, and each use asks the
user to verify (Face ID, Touch ID or the passcode). A signature made with it
is something no agent can produce, and anyone holding the public key can
check it.

Rulings
-------

.. _adr-037-ruling-1:

**Ruling 1 — the flow** (the user, 2026-11-30): with no terminal, or under
``--json``, a ruling command no longer only refuses when a signer is
registered. It files a signing request in the oracle home, the oracle pushes
it to the user's phone where web push is on, and the command waits up to
10 minutes (configurable in the user config) for the signed record. On
arrival it verifies it and continues in the same call. On timeout it exits
non-zero naming the request; running the same command again picks up a
signature given later for the same digest. With no signer registered, the
terminal refusal stands unchanged, and at a terminal the question is asked
exactly as before.

.. _adr-037-ruling-2:

**Ruling 2 — registration** (the user, 2026-11-30): the page creates the
passkey and files a pending registration. The user confirms the first
registration once, at a terminal, with a terminal-only command, which writes
the public key, its credential id, the signer's name and the date under a new
key of the user config. Approving later keys by a signature is increment 3.

.. _adr-037-ruling-3:

**Ruling 3 — the cryptography** (the user, 2026-11-30): ``cryptography``
becomes a core dependency. Nothing cryptographic is written by hand.

.. _adr-037-ruling-4:

**Ruling 4 — the proof** (the user, 2026-11-30): the full signed record goes
to an append-only log in the project's records, committed with the change,
and the ruled entry the command writes gains one key, ``signed: <record
id>``. A ``ruled`` carrying ``signed`` counts exactly as one recorded at a
terminal. Re-verifying the record at the landing is increment 2.

.. _adr-037-ruling-5:

**Ruling 5 — approval is page-only** (the user, 2026-12-04): a pending
registration on the page gets an "Approve…" action. The user taps it on a
device that already holds a registered key; that key signs (WebAuthn get,
user verification required) over a challenge binding the pending
registration (its id, the new key's id, its public key, its name and its RP
id, digested as D5 digests a plan). The Mac verifies the assertion and itself
adds the new key under ``signing.signers`` in the user config, then removes
the pending registration. No terminal and no command is needed. The nonce is
one-use and the expiry is D5's. The comment rule of ``write_user_defaults``
still applies: a user config holding comments is not written, and the page
says so and names the terminal line instead.

.. _adr-037-ruling-6:

**Ruling 6 — same signer only** (the user, 2026-12-04): a key may approve a
pending registration only for its own signer name. A pending registration
under a new name still needs ``guidelines signer add`` at a terminal (ruling
2 unchanged), and so does the first registration.

.. _adr-037-ruling-7:

**Ruling 7 — revoke is terminal-only and remembered** (the user,
2026-12-04): ``invariant guidelines signer revoke <key-id>`` refuses with no
terminal or under ``--json`` and writes nothing. At a terminal it shows the
signer and the key and asks ``[y/N]``; it removes the key from
``signing.signers`` and records its key id and the date under a revoked list
in the signing block. A revoked key id is refused by ``signer add``, by the
page's approval and by verification: a revoked key verifies nothing.
Revoking the last key is allowed; rulings then fall back to the terminal
refusal. Exit codes are D2's.

.. _adr-037-ruling-8:

**Ruling 8 — the agents sign only what blocks** (the user, 2026-12-04): an
agent runs a ruling command itself, to be signed, only for a ruling the run
cannot land without: ``compliance-reviewer``'s ``[NEEDS-USER]`` bail on a
finding of an ``owner: user`` rule, and a ``feature-architect`` finding it
cannot fix that would block. Every optional proposal stays a line in the
report for the user to run, as before.

.. _adr-037-ruling-9:

**Ruling 9 — the agents wait, never without the signature** (the user,
2026-12-04): an agent never proceeds without the user's signature and never
stops to hand back while one is owed: it waits. It runs the command with a
shell timeout above ``signing.wait_minutes``; where the host's shell timeout
cannot be that long, or the wait ends unsigned, it runs the same command
again, so the same request is found by its digest and nothing is pushed a
second time, until it is signed. Nothing is written without a verified
signature, and the agent never edits the ruleset or the records by hand to
get round it.

.. _adr-037-ruling-10:

**Ruling 10 — the waiting agent reports** (the user, 2026-12-04): while an
agent waits for a signature it reports the session ``needs-user``, naming
what it waits for, and ``working`` once signed. This is the one exception to
:need:`DEC_ADR_027_D22`'s "subagents never report". A Decline action on the
page is a later idea, filed on the backlog; until then the user declines by
interrupting the session. *Amended by ruling* :ref:`25 <adr-037-ruling-25>`:
every ruling's request now has a Decline on the page (IDEA_084), which ends
the wait; interrupting the session still works.

.. _adr-037-ruling-11:

**Ruling 11 — the pin survives a ruling that changes no rule's obligation**
(the user, 2026-12-04): keep the pin. A rule whose statement, applies_to and
check are unchanged from the pinned ruleset is judged against the pin, even
when exceptions, baselines or ruled entries moved the ruleset's digest. Each
such judgement is recorded in the session's log. Verdicts already recorded
stay valid. A rule whose statement, applies_to or check changed is still
refused, as before. The turn hook's message agrees with the verdict check: it
names only the rules a verdict is actually refused on, or says that untouched
rules are judged against the pin; the two share one judgement so they cannot
drift. Not chosen: an automatic repin.

.. _adr-037-ruling-12:

**Ruling 12 — a verdict request is signed for the verdicts the owner kept**
(the user, 2026-12-04): a review agent's verdicts go to the owner as one
signing request per landing listing every verdict. One passkey signature
covers the verdicts the owner kept, and those are recorded carrying
``signed: <record id>``. The ones the owner rejected go back to the agent,
each with the owner's note. Not chosen: any rejection returns the whole
request.

.. _adr-037-ruling-13:

**Ruling 13 — after a rejection the agent reworks and asks again** (the
user, 2026-12-04): ``compliance-reviewer`` acts on the note (fixes the code,
or changes the verdict's status or citations), files a new request covering
only the reworked verdicts, and waits again. It hands back ``needs-user``
only when it cannot act on the note.

.. _adr-037-ruling-14:

**Ruling 14 — enforcement is the instructions'** (the user, 2026-12-04): the
agents file every verdict (pass, fail, na) through the signing request. The
direct ``guidelines verdict`` command keeps working for a person or a script,
and the gate still judges evidence, not who filed it (invariant is
model-agnostic). Not chosen: the engine refuses unsigned verdicts.
*Amended by ruling* :ref:`15 <adr-037-ruling-15>`: the agents no longer
file every verdict through the request; they record them themselves.

.. _adr-037-ruling-15:

**Ruling 15 — the agents record their verdicts; a signature only where they
cannot run the command** (the user, 2026-12-04, IDEA_085): "Do not force me
to sign any single verdict. You only ask me for a signature if you cannot run
the command yourself, and for some permission issue it doesn't allow you."
The user cannot check every judgement an agent makes, so a review agent
judges its guideline verdicts, records them itself and proceeds. A signing
request is filed only where the agent cannot run the command itself: its own
command is refused for permission, the ruling is terminal-only or user-run,
or the advance is forced. There the oracle page's signature is how the user
authorises it without typing at the Mac's terminal. Not chosen: a signature
on every verdict (ruling 14's instructions, which held a landing for about 25
minutes on nine passing verdicts during BUG_144).

Rulings 16 to 20 are the user's, given on 2026-12-05 when IDEA_087 was filed
("a queue entry on a model at or above the minimum model is added only once
the user signs it").

.. _adr-037-ruling-16:

**Ruling 16 — who picks the model** (the user, 2026-12-05): the queuing
session judges, per entry, which model the entry runs on. Nothing is pinned
by default; the stated purpose is to run design tasks on Fable.

.. _adr-037-ruling-17:

**Ruling 17 — what gets signed** (the user, 2026-12-05): only an entry whose
model is at or above the minimum model. Every other entry is added with no
signature. Each such entry is signed on its own; there is no standing ruling
for a class of entries.

.. _adr-037-ruling-18:

**Ruling 18 — the line is a minimum** (the user, 2026-12-05): a signature is
required for any entry whose model is at or above a configured minimum model,
a threshold in capability or cost order, not a list. Its value is Fable for
now ("a minimum required model for the signature, which we set it to Fable
for now").

.. _adr-037-ruling-19:

**Ruling 19 — the flow** (the user, 2026-12-05): the session's judgement that
an entry needs a model at or above the minimum files a signing request; the
user signs; the entry is then added as an ordinary auto entry, and the chain
runs it on that model with no further signature.

.. _adr-037-ruling-20:

**Ruling 20 — a switch is the same** (the user, 2026-12-05): switching an
existing entry to a model at or above the minimum is the same judgement and
needs the same signature ("if you want to switch to Fable, you need to ask
for signature").

Rulings 21 to 24 are the user's answers in the design interview of
2026-12-06 (session 1fa2c3e3), each picked from concrete options.

.. _adr-037-ruling-21:

**Ruling 21 — where the line lives** (the user, 2026-12-06): the minimum
model is a key of the user config's ``signing`` block, machine-wide, so
``config.rulings_by_user``, which refuses an agent's change to that block
(:need:`DEC_ADR_037_I2`), already stops a session from moving the line
unsigned. Its value is Fable for now.

.. _adr-037-ruling-22:

**Ruling 22 — the order of models** (the user, 2026-12-06): a configured
ladder kept beside the minimum in the same block, its default the host
adapter's (Claude Code: haiku, sonnet, opus, fable, lowest first). A model
is matched to a rung as ADR-030 D3 matches a forbidden model, as
case-insensitive text. A model on no rung counts as at or above the minimum,
so it needs a signature: here an unknown model fails closed. Raising or
lowering the minimum moves the line with no code change.

.. _adr-037-ruling-23:

**Ruling 23 — copies** (the user, 2026-12-06): strictly one signature per
entry. ``session next``, continuing a session that ran on a signed model,
files its own signing request and waits. A retry or a triage the oracle adds,
with nobody there to sign, is queued on the default model, with a note saying
so.

.. _adr-037-ruling-24:

**Ruling 24 — the design agent follows** (the user, 2026-12-06): the window
dispatches its design agent (``feature-architect``, the deep-tier agent) on
the signed entry's model, over ``host.tier_map``; one signature covers the
window and its design agent. The agent templates' parent instructions say
how, naming configuration keys and never a model (ADR-012, ADR-030 and
ADR-039's model-agnostic stance).

Rulings 25 to 31 are the user's answers of 2026-12-06 to the design
interview of IDEA_084 (a Decline on the oracle page), each the option the
interview recommended.

.. _adr-037-ruling-25:

**Ruling 25 — what may be declined** (the user, 2026-12-06): every request
of the ruling kind gets a Decline on the page: the guideline rulings
(``except``, ``loosen``, ``retire``, ``plugins essential`` and ``approve``,
``adopt``, ``override``), ``queue add --model``, ``queue model`` and the
``session next`` continuation. A verdict request keeps its Reject… and Send
back (rulings 12 and 13). A pending registration gets nothing.

.. _adr-037-ruling-26:

**Ruling 26 — no passkey** (the user, 2026-12-06): a decline takes no
passkey. It only ends a wait, as a rejection and a sending back take none
(:need:`DEC_ADR_037_D18`). Any paired device may decline, and each decline
is written to the oracle's audit log.

.. _adr-037-ruling-27:

**Ruling 27 — the note** (the user, 2026-12-06): a decline carries an
optional note of 0 to 280 characters, the same field a rejected verdict
has. The waiting command prints it and carries it under ``--json``; the
agent quotes it in its session report and its hand-back; the audit log
keeps it. It is never written into the project.

.. _adr-037-ruling-28:

**Ruling 28 — the exit** (the user, 2026-12-06): a declined command exits
1, as "not signed yet" does, and is told apart by its words. Under
``--json``: ``{written: false, refused: "declined", request, declined:
{note}, signed: null}``. Its text: "declined on the oracle page: <note>.
Nothing was written."

.. _adr-037-ruling-29:

**Ruling 29 — no re-filing for the request's life** (the user, 2026-12-06):
until the declined request expires (24 h), the same command over the same
plan answers "declined" at once: no new request, no push. A changed plan is
a new request, as today. After the expiry the command files afresh.

.. _adr-037-ruling-30:

**Ruling 30 — the agents act on the note** (the user, 2026-12-06), as
ruling :ref:`13 <adr-037-ruling-13>` has them act on a rejected verdict's:
fix the code or change the proposal, and file only a changed request, never
the same command again. Where they cannot act on it, or there is no note,
they report ``needs-user`` "declined: <command> <rule>: <note>" and hand
back ``[NEEDS-USER]`` quoting the note.

.. _adr-037-ruling-31:

**Ruling 31 — a declined costly model** (the user, 2026-12-06): on a
declined ``queue add --model`` or ``queue model`` nothing is written on
that model; the queuing session may add the entry, or keep it, with no
model (the default model), and says so in its report. A declined ``session
next`` continuation is queued on the default model with a note saying so,
as ruling :ref:`23 <adr-037-ruling-23>` does for an unsigned copy, and the
hand-over goes ahead.

Decisions
---------

.. dec:: Ruling 1: with no terminal and a signer registered, a ruling command files a signing request, pushes it, waits for the signature and continues
   :id: DEC_ADR_037_D1
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CMD_GUIDELINES, COMP_CMD_RULES, COMP_DOMAINS_SIGNING, COMP_ORACLE_PUSH

   Ruling :ref:`1 <adr-037-ruling-1>`, the user's.

   - **At a terminal**, and not under ``--json``, nothing changes: the
     command prints what it would write and asks ``[y/N]``.
   - **With no terminal, or under ``--json``, and no signer registered**,
     the refusal is the one printed today, word for word, and nothing is
     written.
   - **With a signer registered**, the command builds the planned
     confirmation (:need:`DEC_ADR_037_D5`), asks the signing home for an
     open request carrying its digest, and files one when there is none.
     A new request is pushed to the phone (the oracle's notifier, the Mac
     banner and web push). The command then waits, printing on stderr what
     it waits for, and reads the signing home every
     ``POLL_SECONDS`` (2 s) until the signature is there or the wait ends.
   - **The wait** is ``signing.wait_minutes`` in the user config, 10 by
     default.
   - **On a signature**, the command verifies it (:need:`DEC_ADR_037_D5`),
     spends its nonce, appends the record to the log and writes, in the
     same call. A signature that does not verify is refused, exit 1,
     naming why, and nothing is written.
   - **On timeout**, exit 1 naming the request and what to do: sign it on
     the oracle page, then run the same command again. The request stays
     open for ``REQUEST_HOURS`` (24 h); a run of the same command over the
     same files finds it by its digest and uses a signature given since.

.. dec:: Ruling 2: the page files a pending registration; the user adds the signer once at a terminal with guidelines signer add
   :id: DEC_ADR_037_D2
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CMD_GUIDELINES, COMP_CORE_HOME, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING

   Ruling :ref:`2 <adr-037-ruling-2>`, the user's; the command's place is a
   *design reading* (:need:`DEC_ADR_037_D10`).

   - The page's "Register this device's passkey" asks the Mac for creation
     options, calls ``navigator.credentials.create`` and posts the
     attestation back. The Mac checks it (:need:`DEC_ADR_037_D9`) and files
     a pending registration in the signing home. The page shows its id and
     the line to run.
   - ``invariant guidelines signer add <pending-id>`` is terminal-only: with
     no terminal, or under ``--json``, it refuses and writes nothing. It
     shows the signer's name, the key's id and the host name it is bound to,
     asks ``[y/N]``, and writes the signer under ``signing.signers`` in the
     user config: ``name``, ``key_id`` (the credential id), ``public_key``
     (the stored form, :need:`DEC_ADR_037_D5`), ``rp_id`` and ``added`` (the
     date). The pending registration is then removed.
   - ``invariant guidelines signer list`` prints the signers and the pending
     registrations, anywhere, ``--json`` included.
   - Refused, exit 2: a pending id there is none of, a key already
     registered, and a user config holding comments (the block to add by
     hand is printed instead, as ``write_user_defaults`` does).

.. dec:: Ruling 3: cryptography is a core dependency, and every cryptographic step is its own
   :id: DEC_ADR_037_D3
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING

   Ruling :ref:`3 <adr-037-ruling-3>`, the user's. ``pyproject.toml``
   moves ``cryptography>=44`` from the ``oracle`` extra into
   ``dependencies``; the extra keeps ``textual``. SHA-256 is the standard
   library's ``hashlib``; ECDSA P-256 verification is ``cryptography``'s.
   The CBOR the authenticator writes is read by a small decoder in
   ``core/signing``, which parses and verifies nothing cryptographic itself.

.. dec:: Ruling 4: the signed record is appended to signed-rulings.jsonl beside the ruleset, and the ruled entry names it as signed
   :id: DEC_ADR_037_D4
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNINGSTORE, COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SESSION, COMP_CMD_GUIDELINES

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the log also keeps the signature of a setting loosened from the
   oracle (:need:`DEC_ADR_045_D7`).

   Ruling :ref:`4 <adr-037-ruling-4>`, the user's; the log's place is a
   *design reading*.

   - **The log** is ``signed-rulings.jsonl`` beside the configured ruleset
     (beside the one ``adopt`` writes, for an adoption), in the guidelines
     tree: the repository's under ``records.guidelines: repo``, the store's
     main checkout under ``store`` (ADR-014 D9, ADR-020 D10). One JSON object
     per line, appended, never rewritten, admitted by the docs lock as the
     ruleset's writes are. It is committed with the change that wrote the
     ruling.
   - **The ruled entry** a ruling command writes is ``ruled: {by, date,
     reason, signed}`` when it was signed: ``guidelines except``,
     ``loosen``, ``retire``, ``plugins essential`` and ``approve``. An
     ``override`` grant records ``signed`` beside ``by``. ``adopt`` writes
     no ruled entry, so its record is in the log alone.
   - **Accepted as a terminal ruling.** The ruleset loader takes ``signed``
     as an optional fourth key of ``ruled``, a non-empty string;
     ``guidelines.user_rules_ruled`` compares rulings with it as one more
     field, so a ruling that gained or changed ``signed`` is new as any
     other change of ``ruled`` is; ``config.rulings_by_user`` still refuses
     an agent's edit that adds or changes a ``ruled`` entry, ``signed``
     included.

.. dec:: The signed record: a digest over the planned confirmation, a challenge over the digest, a one-use nonce, its time and the signer
   :id: DEC_ADR_037_D5
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE

   The user-approved design, with its encoding as a *design reading*.

   - **The planned confirmation** is the command (``guidelines except``),
     the project's identity (``core/identity``'s key, else the project
     folder's name), each file the command writes, spelled relative to the
     working directory, with the SHA-256 of its text before (``null`` where
     it does not exist) and after the write as planned, the lines shown, the
     question and the payload the command prints. ``after`` is the file as
     the plan writes it before ``signed`` is added; the written file is that
     plan with ``signed: <record id>`` in its ruled entry, and nothing else.
   - **The digest** is the SHA-256, in hex, of the canonical JSON of that
     plan: keys sorted, no whitespace, UTF-8. A changed plan (another file
     text, another reason, another path) is another digest, so a signature
     given for one plan never writes another.
   - **The challenge** the passkey signs is ``sha256(digest | nonce | who |
     when)``, the four joined by ``|`` as UTF-8, with ``nonce`` 32 random
     bytes in base64url issued with the request, ``who`` the registered
     signer's name and ``when`` the request's issue time in whole seconds
     since the epoch (no clock time is written into a record).
   - **One use.** A nonce is spent once: the signing home's ledger refuses
     one already spent, so a record cannot be replayed into a second write.
     A request expires ``REQUEST_HOURS`` after issue; the page refuses to
     sign an expired one, and a signature stored after the expiry does not
     verify.
   - **Verification** checks the assertion as WebAuthn defines it: the
     client data's type is ``webauthn.get``, its challenge is the request's,
     its origin is ``https`` on the signer's ``rp_id`` host; the
     authenticator data's RP id hash is SHA-256 of ``rp_id``; the user
     present and user verified flags are set; and the ECDSA P-256 SHA-256
     signature over the authenticator data and the SHA-256 of the client
     data verifies with the public key registered for the key id used, which
     must be one of the signer's.
   - **The record** is ``{id, digest, who, when, nonce, key_id,
     authenticator_data, client_data_json, signature, plan}``, the binary
     fields in base64url, ``id`` ``sr-`` and the request's twelve hex digits.
     It carries the plan whole, so the record verifies on its own with the
     signer's public key.
   - **The stored public key** is the uncompressed P-256 point (``0x04``,
     x, y) in base64url, read from the COSE key of the attestation, which
     must be EC2, ES256 (``-7``), on P-256.

.. dec:: Owners: core/signing verifies, core/signingstore keeps, domains/signing runs the flow, oracle/signing serves the page, the CLI composes
   :id: DEC_ADR_037_D6
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING, COMP_CORE_HOME, COMP_CMD_GUIDELINES

   *Design reading.* No component owns signing today; four new modules do,
   one per layer the work touches, and every other behaviour stays with its
   owner.

   - **``core/signing``** (Entities, new, pure): ``Confirmation`` (the
     planned confirmation, its canonical JSON and digest), ``challenge``,
     ``Signer`` and ``SignedRecord``, the CBOR reader, ``read_registration``
     (an attestation checked into a credential) and ``verify_assertion``;
     ``SigningRefused``.
   - **``core/signingstore``** (Entities, new): the file stores.
     ``SigningHome``, a ``JsonStore`` over ``<invariant home>/signing/``,
     owner-only: requests, their signatures, pending registrations, the
     page's registration challenges and the spent-nonce ledger, under one
     lock. ``RulingLog``, the append-only ``signed-rulings.jsonl`` writer
     with an injected admission.
   - **``core/home``** (Entities) keeps the user config: it reads and checks
     the new ``signing`` block and writes a signer into it
     (``add_signer``), with the comment rule ``write_user_defaults`` keeps.
   - **``domains/signing``** (Use Cases, new): ``RulingSigning`` runs ruling
     1's flow over ports it owns (``SigningDesk``, ``SignedLog``) with the
     clock, the sleep and the notice injected; ``SignerEnrolment`` turns a
     pending registration into a signer through an injected writer.
   - **``oracle/signing``** (Frameworks & Drivers, new): ``SigningPage``,
     what the page reads and posts: the view of open requests and pending
     registrations, the creation options, the attestation and the
     assertion, each checked with ``core/signing`` before it is stored in
     the signing home.
   - **``oracle/web``** routes four paths to it; ``oracle/webpage`` draws the
     section; ``oracle/panel`` holds its words.
   - **The CLI** composes: ``_confirmed`` asks the terminal or the domain,
     ``_signing`` builds the domain, the notice is ``_oracle_notifier``'s,
     ``guidelines signer add|list`` are its commands, and each ruling
     command passes ``signed`` to its planner.

   **Arrows**, each inward or within a layer: ``domains/signing`` →
   ``core/signing``; ``core/signingstore`` → ``core/signing``,
   ``core/store``, ``core/home``; ``oracle/signing`` → ``core/signing``,
   ``core/signingstore``, ``core/home``; ``oracle/web`` →
   ``oracle/signing``; ``cli`` → ``domains/signing``, ``core/signingstore``,
   ``core/signing``, ``oracle/signing``, ``oracle/notify``. No module under
   ``core`` or ``domains`` imports the oracle, and the oracle imports no host.

   **SOLID.**

   - *Single responsibility:* verifying, keeping, running the flow and
     serving the page are four modules with four owners; ``_confirmed``
     only chooses between the terminal and a signature.
   - *Open/closed:* each ruling command is unchanged but for passing
     ``signed`` to its planner; the second route arrives behind the one
     helper they share, and a new ruling command gets it by calling that
     helper.
   - *Liskov substitution:* ``SigningHome`` is the one desk; the suite's
     fakes honour the same ports, and the domain never asks which it holds.
   - *Interface segregation:* ``SigningDesk`` is the four operations the flow
     needs (find, file, signature, spend); the page's registration and
     signing calls are ``SigningHome``'s own, used only by
     ``oracle/signing``.
   - *Dependency inversion:* the domain owns its ports; the file store, the
     notice, the clock and the sleep are injected by the CLI.

   **Patterns.** ``SigningDesk`` and ``SignedLog`` are ports of the
   Repository pattern (``patterns.rst#enterprise.repository``), implemented
   by ``SigningHome`` and ``RulingLog`` and injected by the composition root
   (``patterns.rst#enterprise.dependency-injection``). ``Confirmation``
   and ``SignedRecord`` are value objects
   (``patterns.rst#domain.value-object``). ``SigningPage`` is a Facade over
   the store and the verifier for the web routes
   (``patterns.rst#gof.facade``).

.. dec:: Who signs: the signer the command names with --by, else the only signer
   :id: DEC_ADR_037_D7
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_DOMAINS_SIGNING

   *Design reading.* ``who`` is in the challenge, so it is fixed when the
   request is filed. *Amended 2026-12-06 by* :need:`DEC_ADR_040_D4`
   (ADR-040 ruling 9, the user's): on the signing route ``--by`` is
   refused and ``--to`` names the signer asked, else the only one;
   ``--by`` stays the person's own name at a terminal. ``adopt`` takes
   ``--to`` too, and so does ``loosen``, whose severity is ``--level``
   (ADR-040 ruling 12). The ruling's ``by`` is the signer's.

   - A command carrying ``--by`` (``except``, ``loosen``, ``retire``,
     ``plugins essential``, ``approve``, ``override``) is signed by the
     registered signer of that name; ``--by`` naming no registered signer
     is refused, naming the signers, so a ruling never says one name and
     carries another's signature.
   - ``adopt`` names nobody; it is signed by the only registered signer,
     and refused, naming them, when there are several.
   - Every key registered under the signer's name may sign; the request
     lists them to the page as the allowed credentials.

.. dec:: Where the signing state lives: <invariant home>/signing/, owner-only, machine-wide
   :id: DEC_ADR_037_D8
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNINGSTORE

   *Design reading.* The oracle answers for the whole machine, and a ruling
   may be asked from any project's worktree, so the requests live beside
   the oracle's own records, under the home ``core/home`` resolves.

   - ``signing/requests/<id>.json``: the request, its plan, nonce, who,
     when, expiry and the allowed key ids; ``signing/signatures/<id>.json``:
     the assertion the page stored; ``signing/registrations/<id>.json``: a
     pending registration; ``signing/challenges/<id>.json``: a creation
     challenge the page issued, good for ``CHALLENGE_SECONDS`` (5 minutes);
     ``signing/spent.json``: the spent nonces; ``signing/locks/``.
   - Files are created ``0600`` in a ``0700`` directory, as the oracle's
     private records are. A spent request is kept, marked with its record
     id, so a rerun after the write finds nothing open.

.. dec:: The page: a Signatures section with Register and Sign, WebAuthn with user verification required, the attestation statement not checked
   :id: DEC_ADR_037_D9
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL

   *Design reading*, drawn from the panel's tokens and components with no
   mockup round, as the Notifications row was (ADR-027 ruling 16).

   - **Where.** The overview gains a "Signatures" section above
     Notifications: one card per open request, showing the project, the
     command, every shown line, the question and the signer, with a primary
     "Sign…" button; then a list row "This device's passkey" with a
     "Register…" pill, and each pending registration's id and the line to
     run at a terminal. Only over HTTPS (a passkey needs a secure context
     and an RP id); over plain HTTP the section says why and offers nothing.
   - **Routes.** ``GET /api/signing/register`` (creation options and a
     challenge id), ``POST /api/signing/register`` (the attestation),
     ``POST /api/signing/sign`` (the assertion for a request), each behind
     the device token, the POSTs from the page's own origin only. The open
     requests and registrations travel in ``/api/state``'s view.
   - **Creation.** ``rp: {id: <the certificate's host name>, name:
     "invariant"}``, a random 16-byte user id, the signer's name typed on
     the page, ``pubKeyCredParams: [ES256]``, ``residentKey: required``,
     ``userVerification: required``, ``attestation: none``. The attestation
     statement is not verified: the trust in a key comes from the user
     adding it at a terminal, not from its maker; the client data, the RP id
     hash, the flags (user present, user verified, attested data) and the
     COSE key are.
   - **Signing.** ``navigator.credentials.get`` with the request's
     challenge, ``rpId``, its allowed credentials and ``userVerification:
     required``. The Mac verifies the assertion before storing it, so the
     page says at once whether it was accepted; the command verifies it
     again before it writes.
   - *Amended by* :need:`DEC_ADR_043_D4` (ADR-043 ruling 5, the user's,
     2026-12-09, built by its increment 2, :need:`DEC_ADR_043_I2`): an open request is a card
     of the Needs you group with a screen of its own, and the passkey's
     rows move to a Settings screen; the signature, its checks and its
     routes are unchanged. Over plain HTTP the request's card still
     shows, with why it cannot be signed there and Decline….

.. dec:: Plug-in: the code is host; guidelines signer sits in the guidelines group, so no map entry is added
   :id: DEC_ADR_037_D10
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_CMD_GUIDELINES

   ADR-033's rule (:need:`DEC_ADR_033_D8`), read as
   :need:`DEC_ADR_036_D8` reads it.

   - Every signed ruling is a ruling on the guidelines, so the signer
     commands are ``guidelines signer add`` and ``list``: the ``guidelines``
     group's code is still in ``cli/main.py``, host and the composition
     root, and no new top-level command (no new plug-in, no presence
     registry entry) is added.
   - ``core/signing``, ``core/signingstore``, ``domains/signing`` and
     ``oracle/signing`` are shared modules and so host. Each increment owes
     the ``empty`` removal run.

.. dec:: Later increments: re-verification at the landing, more keys and revocation, the agents wait
   :id: DEC_ADR_037_D11
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_RULES, COMP_DATA_AGENTS, COMP_CMD_GUIDELINES

   Planned with the user's design, not built in increment 1.

   - **Increment 2.** ``guidelines.user_rules_ruled`` re-verifies each
     ruled entry that names ``signed``: the record is in the log, its
     signature verifies with the signer's key, and its plan's digest is the
     change's own. The ``config.rulings_by_user`` hook guards the
     ``signing`` block of the user config and the log, so an agent's edit
     of either is refused.
   - **Increment 3.** A new device's key is approved by a signature from an
     existing key, on the page; ``guidelines signer revoke``; ``doctor``
     rows for the signers and the open requests. Designed with rulings
     5 to 7 by :need:`DEC_ADR_037_D12` to :need:`DEC_ADR_037_D15`.
   - **Increment 4.** The agent templates wait for the signature (the
     command's own wait) instead of handing back, and a guide page tells the
     user how to register and sign. Designed with rulings 8 and 9 by
     :need:`DEC_ADR_037_I4`.

.. dec:: Ruling 5: a further device's key is approved on the page by a signature from a key already registered under the same name
   :id: DEC_ADR_037_D12
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D2, DEC_ADR_037_D9, DEC_ADR_009_D1
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING, COMP_CORE_HOME, COMP_CMD_GUIDELINES

   Rulings :ref:`5 <adr-037-ruling-5>` and :ref:`6 <adr-037-ruling-6>`,
   the user's; the encoding and the owners are *design readings*.

   - **What is signed.** A pending registration is filed with what an
     approval needs: a ``nonce`` (32 random bytes, base64url) and its
     ``created`` time, as a request carries them (D5). The *approval plan*
     is ``{approve: <pending id>, name, key_id, public_key, rp_id}`` of the
     registration; its digest is the SHA-256 of its canonical JSON, exactly
     as D5 digests a planned confirmation, and the challenge is D5's
     ``sha256(digest | nonce | who | when)`` with ``who`` the registration's
     name and ``when`` its ``created``. An approval of another registration,
     key or name is another challenge.
   - **One use, D5's expiry.** The nonce is spent in the signing home's
     ledger (``spent.json``) before the signer is written, so a second
     approval of the same registration is refused. A registration is
     approvable for ``REQUEST_HOURS`` (24 h) after it is filed; later only
     ``guidelines signer add`` takes it, which has no expiry (ruling 2 is
     unchanged). A registration filed before increment 3 carries no nonce
     and is not approvable; the terminal line still adds it.
   - **Who may approve** (ruling 6). Only a key registered under the
     registration's own name, bound to the RP id this page serves. A
     registration whose name no signer holds offers no Approve…: the first
     key of a name is added at a terminal.
   - **What the Mac checks, in order:** the registration exists, carries a
     nonce and has not expired; its key is neither revoked
     (:need:`DEC_ADR_037_D13`) nor registered already; the assertion's key
     is one of the name's; the assertion verifies over the approval's
     challenge with that key (``core/signing.verify_assertion``, D5's
     checks); the nonce is spent; then the signer ``{name, key_id,
     public_key, rp_id, added: today}`` is written with
     ``core/home.add_signer`` and the registration dropped. ``add_signer``
     itself refuses a revoked key or one registered already, before it
     writes.
   - **A user config holding comments** is not written: the answer is a
     refusal naming the terminal line, ``invariant guidelines signer add
     <id>``, and the registration stays for it. Its nonce is spent, so the
     page offers no second Approve… for it.
   - **Owners.** ``core/signing`` gains ``Registration``, the pending
     registration as a value (its approval plan, digest, challenge, expiry
     and the signer it becomes); ``core/signingstore`` files the nonce and
     keeps the ledger (``spend_nonce``, ``nonce_spent``);
     ``domains/signing`` gains ``SignerApproval``, the flow above over the
     ports it owns, the signer writer injected; ``oracle/signing``'s
     ``SigningPage.approve`` reads the POST and asks it; the CLI composes
     the page with the writer (``core/home.add_signer``) and the audit.
   - **The oracle writes the user config** (*design reading*, amending
     :need:`DEC_ADR_009_D1`). ADR-009 already ended ADR-007's read-only
     premise for a confirmed action, so ADR-007 gains no note. An approval
     is a second kind of confirmed action: its confirm is a verified
     signature from a registered key instead of the sheet's nonce, it runs
     in the page's process rather than as an ``invariant`` command, and it
     writes one thing, a signer appended to ``signing.signers``. It is
     written to the audit log as ADR-009 D1 asks
     (``{event: "signer-approved", device, device_name, name, key_id}``),
     and an audit line that cannot be written does not undo the approval.
     ``config.rulings_by_user`` screens an agent's edits; the oracle's write
     is no agent's edit.

   **Arrows**, each inward or within a layer: ``oracle/signing`` →
   ``domains/signing`` (``SignerApproval``), the one new arrow;
   ``domains/signing`` → ``core/signing`` gains ``Registration``; the CLI's
   arrows to ``core/home`` (``revoke_signer``, ``revoked_of``) and
   ``core/signingstore`` (the doctor rows' reads) carry more. No module
   under ``core`` or ``domains`` imports the oracle, and the oracle imports
   no host.

   **SOLID.** *Single responsibility:* ``SignerApproval`` approves a key by
   a signature, ``SignerEnrolment`` adds one at a terminal, ``revocable``
   judges a revocation, ``SigningPage.approve`` only reads the POST.
   *Open/closed:* the approval is a new operation behind the existing
   Facade and route set; ``verify_assertion`` and ``challenge`` are
   unchanged and reused. *Liskov substitution:* ``SigningHome`` and the
   suite's fakes honour the same ports, and the domain never asks which it
   holds. *Interface segregation:* the ledger is its own one-operation port
   (``NonceLedger``), so the terminal enrolment never sees it.
   *Dependency inversion:* the domain owns its ports; the store, the signer
   writer, the clock and the audit are injected by the CLI.

   **Patterns.** ``Registration`` is a value object
   (``patterns.rst#domain.value-object``); ``NonceLedger`` is a port of the
   Repository pattern (``patterns.rst#enterprise.repository``) implemented
   by ``SigningHome``; ``SignerApproval`` names no pattern of its own: it
   is one use case with one caller (the page), as ``SignerEnrolment`` is,
   and a Service Layer would only wrap it; its writer is injected
   (``patterns.rst#enterprise.dependency-injection``).

.. dec:: Ruling 7: guidelines signer revoke removes a key at a terminal and remembers it, and a revoked key verifies nothing
   :id: DEC_ADR_037_D13
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D2
   :affects: COMP_CORE_HOME, COMP_DOMAINS_SIGNING, COMP_CMD_GUIDELINES, COMP_ORACLE_SIGNING, COMP_CORE_RULES

   Ruling :ref:`7 <adr-037-ruling-7>`, the user's; the readings below are
   *design readings*.

   - **The argument is a key id**, never a name (*design reading*): a name
     holds one key per device, and revoking is per device, so a name would
     either be ambiguous or revoke every device at once. An unknown key id
     is refused naming each registered key with its signer; ``signer list``
     prints them.
   - **The command.** ``invariant guidelines signer revoke <key-id>``. With
     no terminal, or under ``--json``, it refuses and writes nothing, exit
     1, exactly as ``signer add`` does (D2). At a terminal it shows the
     signer's name, the key id, the host it is bound to and the date it was
     added, says when it is the name's last key or the last key of all
     (rulings with no terminal then fall back to the refusal), and asks
     ``Revoke this key? [y/N]``; a decline writes nothing, exit 1. Refused,
     exit 2: a key id no signer holds, a key already revoked (naming the
     date), and a user config holding comments (the change to make by hand
     is printed instead).
   - **The record.** ``signing.revoked`` in the user config, a list of
     ``{key_id, revoked}`` (the date), appended; the signer entry is
     removed. ``core/home`` refuses at load a revoked entry of another
     shape, a key revoked twice, and a key both a signer and revoked, so the
     signers ``signers_of`` answers never hold a revoked key.
   - **A revoked key verifies nothing.** Every verifier reads its keys from
     ``signing.signers`` (the page's ``sign`` and ``approve``, the command's
     wait, the landing's ``verify_record``), so a revoked key is no key to
     any of them; the page also drops it from a request's allowed keys.
     ``signer add``, the page's approval and ``add_signer`` refuse a revoked
     key id, naming the date.
   - **Landed rulings are not re-verified** (:need:`DEC_ADR_037_I2`), so a
     revocation never fails a change that does not touch a ruling the key
     signed. A ruling signed with the key and not yet landed fails its
     landing, which is what revoking a key means.
   - **The hook.** ``config.rulings_by_user`` still refuses an agent's edit
     of the ``signing`` block in any way, ``revoked`` included
     (``core/rulings.changed_signing`` compares the whole block); its
     message names the three ways a signer changes: ``signer add``, ``signer
     revoke`` and the page's Approve….

.. dec:: Doctor's signers and signing requests rows: informational, warning only while the user owes a step or the state cannot be read
   :id: DEC_ADR_037_D14
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CMD_SETUP

   *Design reading*, the D11 increment 3 row's ``doctor`` rows. Both are
   machine-wide (the signing state is), so they show in every project and
   outside one, and neither ever fails: no signer, or a request waiting, is
   a state the design allows, not a broken installation.

   - **``signers``** names each signer with how many keys it holds and the
     host they are bound to, and how many keys are revoked, naming
     ``invariant guidelines signer list``. With none it says so: a ruling
     with no terminal is refused until a passkey is registered on the
     oracle page and added at a terminal. It warns only when the user
     config's signing block cannot be read, naming why.
   - **``signing requests``** names each open request (its id, command and
     project, signed or not) and each pending registration (its id and
     name, and whether the page can approve it). It warns while an open
     request is unsigned or a registration waits, since each is the user's
     step (sign or approve it on the oracle page, or run the terminal line),
     and when the signing home cannot be read. With neither it passes,
     "none open".
   - **The words are generic**: the rows name the oracle page and the
     commands, never a device kind or a host.

.. dec:: The page: Approve… on a pending registration a registered key of its name can approve, one more route, the same guards
   :id: DEC_ADR_037_D15
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D9
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL

   *Design reading*, drawn from the panel's tokens and components as D9 was.

   - **The view.** Each pending registration carries ``approvable``; an
     approvable one also carries what the tap needs and nothing more: the
     approval's ``challenge``, the allowed key ids (the name's keys bound to
     this RP id), the ``rp_id`` and when it ``expires``. Never the new key,
     its id or its public key: the challenge binds them on the Mac. A
     request's allowed keys are those still registered, so a revoked key is
     not offered.
   - **The route.** ``POST /api/signing/approve`` ``{pending, assertion}``:
     behind the device token, from the page's own origin only, over HTTPS
     only, at most 16 KiB, as ``/api/signing/sign``. 200 ``{approved: true,
     pending, name}``; 404 for no such registration; 409 for one that is no
     longer approvable (expired, spent, filed before increment 3, its key
     revoked or registered already) or a user config holding comments, each
     naming the terminal line; 400 for an assertion that does not verify or
     a key not of the name.
   - **The page.** An approvable registration's row reads
     ``signing_approve_line`` ("Approve on a device that signs as {name},
     or run this at a terminal on the Mac:") above the terminal line, with
     an "Approve…" pill; any other keeps ``signing_pending_line``. The tap's
     first deed is ``navigator.credentials.get`` with the view's challenge
     (BUG_175's rule, :need:`DEC_ADR_037_B175`). Success says
     ``signing_approved`` ("Approved: {name}'s new key signs from now on.")
     as a note; a failure is a problem inset with its reason
     (``signing_approve_failed``, "Not approved: {error}").
   - *Amended by* :need:`DEC_ADR_043_D4` (ADR-043 ruling 5, built by its
     increment 2, :need:`DEC_ADR_043_I2`): the pending registration's row and its
     Approve… are drawn on the Settings screen.

.. dec:: Ruling 11: a rule whose statement, applies_to and check the pin holds unchanged is judged against the pin, by one judgement the verdict check and the turn hook share
   :id: DEC_ADR_037_D16
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_012_B115
   :affects: COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_DOMAINS_GUIDELINES

   Ruling :ref:`11 <adr-037-ruling-11>`, the user's; the readings below are
   *design readings*.

   - **What "unchanged" compares.** A rule the pin holds is judged against
     the pin when its ``statement``, its ``applies_to`` (with ``exclude``,
     the globs a derived rule takes back out of it) and its ``check`` equal
     the pinned rule's (``core/verdicts.judged_alike``). Its exceptions, its
     ``ruled`` entry, its severity, phases, rationale, links, amendments and
     origin are not compared: a signed exception, loosen or layer exception
     moves the digest and changes no obligation a verdict answers. Before,
     the whole ``Guideline`` was compared, so a layer exception the user
     signed refused every verdict on the derived layer rules.
   - **One judgement.** ``core/verdicts.pinned_judgement(rule, pin,
     tree_digest, pinned_rules)`` is the one reading: the digest a verdict
     on the rule is judged against, or ``None``. ``judged_against`` (P1, at
     submission and at the gate) asks it over its ``Facts``;
     ``refused_on_pin(rules, ...)`` asks it over every judgement rule of the
     tree and answers the ids refused, or ``None`` when the pinned rules
     cannot be read (every verdict is refused then, as before). The turn
     index asks ``refused_on_pin`` with the pinned rules read exactly as
     ``plan_verdicts`` reads them (``core/rules._pinned_rules``), so the two
     cannot disagree.
   - **The hook's words** (``core/guidelines.render_turn_index``), only when
     the tree moved off the pin: with rules refused, "a verdict is refused on
     <ids> (their statement, applies_to or check changed since the pin);
     every other rule is judged against the pin"; with none, "no rule's
     statement, applies_to or check changed, so every verdict is judged
     against the pin"; with the pinned rules unreadable, the refusal it
     printed before, naming why.
   - **The log.** "The session's log" is read as the session's pipeline
     record: each recorded verdict whose ``ruleset`` is the pin while the
     tree's digest is another appends ``{rule, pin, tree, state}`` to
     ``evidence["pin_judgements"]``, in the same write as the verdicts
     (``PipelineDomain.record_verdicts``). Append-only, read by no gate,
     printed by ``pipeline status --json``.
   - **Recorded verdicts stay valid** without a migration: the gate checks a
     recorded verdict through the same judgement, so a verdict judged
     against the pin before a signed exception still holds after it.
   - **Not chosen:** a repin, automatic or by a command (the ruling).

.. dec:: Rulings 12 to 14: guidelines verdicts propose files every verdict as one signing request, waits, and records the verdicts the owner kept, each carrying signed
   :id: DEC_ADR_037_D17
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D1, DEC_ADR_037_D5
   :affects: COMP_CMD_GUIDELINES, COMP_CLI_SIGNED_VERDICTS, COMP_DOMAINS_SIGNING, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_VERDICTS

   Rulings :ref:`12 <adr-037-ruling-12>` and :ref:`14 <adr-037-ruling-14>`,
   the user's; the command, the plan, the binding, the exits and the place
   of the record are *design readings*. *Amended 2026-12-06 by*
   :need:`DEC_ADR_040_D4` and :need:`DEC_ADR_040_D10` (ADR-040 rulings 9
   and 10): the signer is named with ``--to``, not ``--by``; the command is
   retired in ADR-040 increment 5, after-the-fact review taking its place.

   - **The command.** ``invariant guidelines verdicts propose <file.json>
     [--by <signer>]``, ``--json`` as everywhere. The file is
     ``verdicts submit``'s JSON list of D5 objects; each object may also
     carry ``read``, a list of 1 to 20 texts of at most 200 characters each
     naming what the agent read to judge the rule, privacy-scanned as a note
     is (P6). ``read`` is shown and signed, and kept in the signed record; it
     never enters ``evidence["verdicts"]``. A sibling of ``submit`` rather
     than a flag on it, so the route that records at once and the route
     that waits for the owner are two commands, each with one outcome
     shape.
   - **Checked before filing.** The list (``read`` set aside) is checked by
     ``plan_verdicts``, P1 to P6, one rule twice, the review role, exactly as
     ``submit`` checks it; any refusal refuses the whole (DN-11), exit 1,
     nothing filed, with ``submit``'s lines and ``--json`` document. So the
     owner never signs a verdict the engine would refuse. With no signer
     registered it is refused, exit 1, nothing filed, naming ``guidelines
     signer list``.
   - **The planned confirmation** (D5's ``Confirmation``): the command
     ``guidelines verdicts propose``, the project, no files (a verdict writes
     nothing into the tree), the lines shown (one per verdict, then its
     citations, tests, N/A condition, note and ``read``), the question "Sign
     the verdicts you keep?", and the payload ``{session, state, verdicts}``,
     each verdict as it would be recorded (rule, status, citations with
     their blobs, tests, na_condition, note, ruleset) with its ``read``. The
     submission token and the clock are not in it, so the same file over the
     same tree is the same digest and a rerun finds the request (D1).
   - **What the passkey signs.** A request gains ``kind``: ``ruling`` (a
     request filed before this increment reads as one) or ``verdicts``. A
     verdicts request's challenge is D5's ``sha256(digest | nonce | who |
     when)`` with ``digest`` the *kept digest*: the SHA-256 of the canonical
     JSON ``{"digest": <the plan's digest>, "kept": [<kept rule ids,
     sorted>]}``. The page's choice of kept verdicts is thereby inside the
     signature: another choice is another challenge, and an assertion over
     one never verifies for another.
   - **The wait** is D1's: the request found by its digest or filed and
     announced through the oracle's notifier, ``signing.wait_minutes``, the
     same stderr line, the same ``not signed yet`` exit 1 naming the request,
     and a rerun of the same command picking up a decision made since.
   - **Signed.** The command verifies the assertion over the kept challenge
     with a key of the signer's that the request allows, refusing one stored
     after the expiry; checks the file again with ``plan_verdicts`` and
     rebuilds the confirmation. A plan that no longer passes is refused,
     exit 1, naming each predicate; a plan whose digest is not the
     request's (a cited file edited, the pipeline moved, the file changed)
     is refused, exit 2, "the plan changed since it was signed", nothing
     recorded and the nonce not spent: that signature cannot write another
     plan. Then the nonce is spent (a spent one is refused, exit 1, nothing
     recorded) and the kept verdicts are recorded, each carrying ``signed:
     sr-<request id>``, with one submission token, in one write.
   - **Rejected.** Each verdict the owner rejected is named with the owner's
     note: ``rejected: [{rule, note}]`` under ``--json``, and "returned by
     the owner:" lines in the text. A request whose every verdict was
     rejected is sent back without a signature: nothing is recorded, its
     nonce is spent so it leaves the page, and the command answers at once.
   - **Exits.** 0 when every proposed verdict was kept and recorded; 1 when
     any was rejected (the kept ones recorded and named), when not signed
     yet, and for every refusal above but the changed plan's 2. ``--json``
     carries ``recorded``, ``rejected``, ``request``, ``signed`` (the record
     id or null), ``ruleset``, ``state`` and ``token``; the token is printed
     as ``submit`` prints it, so the host stamps the acting agent as before.
   - **Where the record goes.** Not ``signed-rulings.jsonl``, and not the
     tree: verdicts are evidence in the pipeline's record (D5), and a log in
     the tree would be a changed file the judgement rules' ``applies_to``
     could meet, owing verdicts on itself. The full signed record, D5's
     ``{id, digest, who, when, nonce, key_id, authenticator_data,
     client_data_json, signature, plan}`` with ``kept`` and ``rejected``,
     is appended to ``evidence["signatures"]`` in the same write as the
     verdicts, and verifies on its own (``core/signing.verify_record``
     derives the kept digest when the record carries ``kept``).
   - **``signed`` on a verdict** is the engine's key, as ``token`` is: a
     submission naming it is refused as an unknown key, and ``resubmitted``
     drops it, so a signed verdict goes stale exactly as any other.
   - **Ruling 14.** ``guidelines.verdicts_complete`` reads no ``signed``,
     and ``guidelines verdict`` and ``verdicts submit`` are unchanged: the
     gate judges evidence, not who filed it.

.. dec:: The page: one card per verdict request, a Reject… with a note on each verdict, one Sign for the kept ones, Send back when none is kept; a rejection takes no passkey
   :id: DEC_ADR_037_D18
   :status: proposed
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D9
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CORE_SIGNINGSTORE

   *Design reading*, drawn from the panel's tokens and components as D9 and
   D15 were, with no mockup round (the brief). *Amended 2026-12-06 by*
   :need:`DEC_ADR_040_D10` (ADR-040 ruling 10): the verdict card is retired
   in ADR-040 increment 5; the Recent reviews feed of
   :need:`DEC_ADR_040_D8` shows recorded verdicts after the fact.

   - **The view.** A request carries ``kind``. A verdicts request also
     carries ``verdicts``, each ``{rule, status, evidence, note, read,
     rejected}`` (``evidence`` the citations as ``path first-last``, the
     tests and the N/A condition as lines; ``rejected`` the owner's note or
     null), ``kept`` (the rule ids not rejected) and its ``challenge`` over
     the kept set (D17), so the tap's first deed is still the credential
     call (BUG_175's rule).
   - **The card.** The project and the command as a ruling's card shows
     them, then one inset per verdict: ``<rule> · <status>``, its evidence
     lines in mono, its note and what it read. A kept verdict has a
     "Reject…" pill that opens an inline note field with a "Reject" button;
     a rejected one is drawn in the problem inset's colours with "Rejected:
     <note>" and a "Keep" pill that withdraws the rejection. Under them one
     primary "Sign {n} kept…" button, or, with every verdict rejected,
     "Send back", which takes no passkey. While the note field has focus a
     refresh does not redraw the overview, as the name field.
   - **The routes.** ``POST /api/signing/reject`` ``{request, rule,
     note}``: a note of 1 to 280 characters rejects the verdict, ``note:
     null`` keeps it again; 200 ``{request, rule, rejected}``. ``POST
     /api/signing/return`` ``{request}``: only when every verdict is
     rejected; 200 ``{returned: true, request}``. Each behind the device
     token, from the page's own origin, over HTTPS, at most 16 KiB, as
     ``/api/signing/sign``: 404 no such request; 409 a ruling's request, one
     signed, returned, spent or expired, or (``return``) a verdict still
     kept; 400 a rule the request does not hold, or a note empty or too
     long. ``/api/signing/sign`` on a verdicts request verifies over the
     kept challenge and keeps the kept set beside the assertion; with
     nothing kept it answers 409, naming Send back.
   - **The signing home** keeps the rejections and the sending back beside
     the request (``signing/rejections/<id>.json``: ``{rejected: {rule:
     note}, returned}``), owner-only, under the signing lock. A rejection
     is refused once the request is signed, returned, spent or expired.
   - **No passkey for a rejection** or a sending back: neither writes into
     any project or record; its only effect is that the agent reworks the
     verdict (ruling 13). Only what is recorded needs the owner's signature.
   - **New words** in ``WORDS``: ``signing_verdicts`` ("Verdicts to sign"),
     ``signing_reject`` ("Reject…"), ``signing_reject_note`` ("Why, for the
     agent"), ``signing_reject_send`` ("Reject"), ``signing_rejected``
     ("Rejected: {note}"), ``signing_keep`` ("Keep"), ``signing_sign_kept``
     ("Sign {n} kept…"), ``signing_return`` ("Send back"),
     ``signing_returned`` ("Sent back. The agent reads each note."),
     ``signing_note_needed`` ("Write why, so the agent can act on it."),
     ``signing_reject_failed`` ("Not rejected: {error}"),
     ``signing_read`` ("Read: {what}").

.. dec:: Owners of increment 5: the verdict request is a second flow in domains/signing, composed by a new cli/signed_verdicts
   :id: DEC_ADR_037_D19
   :status: proposed
   :part_of: DEC_ADR_037
   :affects: COMP_CLI_SIGNED_VERDICTS, COMP_CLI_MAIN, COMP_DOMAINS_SIGNING, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB

   *Design reading.* Each behaviour stays with the owner D6 gave its kind.
   *Amended 2026-12-06 by* :need:`DEC_ADR_040_D10`: ``cli/signed_verdicts``
   and the verdict flow of ``domains/signing`` are retired in ADR-040
   increment 5.

   - **``core/verdicts``** (Entities): ``judged_alike``,
     ``pinned_judgement`` and ``refused_on_pin`` (D16); ``signed`` on
     ``VerdictRecord``, an engine-only key.
   - **``core/rules``** (Entities): the turn index reads the pinned rules
     when the tree moved and asks ``refused_on_pin``; ``VerdictPlan``
     carries the tree's digest, and its ``pin_judgements`` (D16).
   - **``core/guidelines``** (Entities): ``TurnIndex.pin_refused`` and
     ``pin_problem``, and ``render_turn_index``'s words.
   - **``core/signing``** (Entities): ``kept_digest``; ``SigningRequest.kind``
     and its ``challenge(kept)``; ``SignedRecord``'s ``kept`` and
     ``rejected``; ``verify_record`` over the kept digest.
   - **``core/signingstore``** (Entities): ``file(kind=...)``; the
     rejections, the sending back and the signature's kept set
     (``reject``, ``rejections``, ``send_back``, ``put_signature(kept=)``,
     ``decision``).
   - **``domains/signing``** (Use Cases): ``VerdictSigning`` runs D17's
     flow over its port ``VerdictDesk`` (find, file, decision, spend), with
     the clock, the sleep, the notice and the wait line injected as
     ``RulingSigning`` has them; ``Decided`` and ``Returned`` are its
     outcomes beside ``Waiting``; ``commit(decided, current)`` refuses a
     changed plan (``PlanChanged``, exit 2) and spends the nonce;
     ``pick_signer`` is D7's choice, now shared by both flows.
   - **``domains/guidelines``** (Use Cases): ``propose_verdicts`` (the
     check before filing and again at the write, refusing whole) and
     ``record_signed`` (the kept records with ``signed``, the signed record
     and the pin judgements, through the pipeline domain).
   - **``domains/pipeline``** (Use Cases): ``record_verdicts`` also appends
     the signed records and the pin judgements in its one write.
   - **``oracle/signing``** (Frameworks & Drivers): the verdict request's
     view, ``reject`` and ``send_back``, and ``sign`` over the kept
     challenge; ``oracle/web`` routes the two new paths;
     ``oracle/webpage`` and ``oracle/panel`` draw and word the card.
   - **``cli/signed_verdicts``** (new, Frameworks & Drivers, host):
     the ``propose`` command's body, composing the domains, the signing home,
     the notice and the seams ``cli/main`` already offers
     (``_signing_clock``, ``_signing_sleep``, ``_signing_announce``), so
     ``cli/main`` gains only the parser entry and a one-line delegate.

   **Arrows**, each inward or within a layer: ``cli/main`` →
   ``cli/signed_verdicts``; ``cli/signed_verdicts`` → ``domains/signing``,
   ``domains/guidelines``, ``core/signing``, ``core/signingstore``,
   ``core/home``; ``domains/guidelines`` → ``core/verdicts`` (exists);
   ``core/rules`` → ``core/verdicts`` (exists). No module under ``core`` or
   ``domains`` imports the oracle, and the oracle imports no host.

   **SOLID.** *Single responsibility:* ``VerdictSigning`` waits for and
   commits a verdict request; ``RulingSigning`` is unchanged but for asking
   ``pick_signer``; the guidelines domain checks and records; the page only
   reads and posts. *Open/closed:* the verdict request is a new flow and
   new routes behind the existing signing home and page Facade; the ruling
   route's code paths are untouched, and a request with no ``kind`` reads
   as a ruling. *Liskov substitution:* ``SigningHome`` and the suite's
   fakes honour ``VerdictDesk`` as they honour ``SigningDesk``.
   *Interface segregation:* ``VerdictDesk`` is the four operations the
   flow needs; the page's ``reject`` and ``send_back`` are
   ``SigningHome``'s own, used only by ``oracle/signing``.
   *Dependency inversion:* the domain owns its port; the store, the notice,
   the clock and the sleep are injected by the CLI.

   **Patterns.** ``VerdictDesk`` is a port of the Repository pattern
   (``patterns.rst#enterprise.repository``) implemented by
   ``SigningHome``; ``Decided`` and ``Returned`` are value objects
   (``patterns.rst#domain.value-object``); ``VerdictSigning`` names no
   pattern of its own, one use case with one caller, as ``RulingSigning``
   is. ``cli/signed_verdicts`` adds no abstraction.

   **Plug-in.** None added (:need:`DEC_ADR_037_D10`): ``guidelines
   verdicts propose`` is in the ``guidelines`` group, and every module above
   is host; the change owes the ``empty`` removal run.

.. dec:: Rulings 13 and 14: compliance-reviewer files its verdicts for signing, waits, and reworks what the owner returned
   :id: DEC_ADR_037_D20
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_I4
   :affects: COMP_DATA_AGENTS

   Rulings :ref:`13 <adr-037-ruling-13>` and :ref:`14 <adr-037-ruling-14>`,
   the user's; where the file lives and the no-signer case are *design
   readings*. *Amended 2026-12-06 by* :need:`DEC_ADR_040_D5` (ADR-040
   ruling 10): the fallback below leaves the template. *Amended by*
   :need:`DEC_ADR_037_D21` (ruling
   :ref:`15 <adr-037-ruling-15>`): the reviewer records its verdicts with
   ``verdicts submit`` and proceeds; what follows holds only for the
   exception, a submission its host refused for permission.

   - **Every verdict through the request.** Phase 2 step 4 of
     ``compliance-reviewer`` writes every owed verdict standing ``missing``
     or ``stale`` (pass, fail and na) into one JSON file, each with what it
     read, outside the project tree (a file in the tree would be a changed
     file), and runs ``invariant guidelines verdicts propose <file> --by
     <signer> --json``. It never runs ``guidelines verdict`` or ``verdicts
     submit`` for a verdict on its own review.
   - **The wait** is increment 4's: ``session report --outcome needs-user``
     naming the request before the first run, the shell timeout above
     ``signing.wait_minutes``, the same command again after a ``not signed
     yet``, ``working`` once signed. Exit 2 (the plan changed since it was
     signed) means a cited file moved: the agent writes the file again over
     the current tree and proposes it again.
   - **A rejection** (ruling 13): for each returned verdict the agent acts on
     the note (fixes the code in Phase 3, or changes the status or the
     citations), writes a new file with only the reworked verdicts, proposes
     it and waits again. It hands back ``[NEEDS-USER]`` only for a note it
     cannot act on, quoting it.
   - **No signer registered.** Nothing can be signed, so the agent records
     its verdicts with ``verdicts submit`` as before and says so in the
     report; ``guidelines signer list`` decides, read once per run.
   - **Words.** Host-neutral, as increment 4's.

.. dec:: Ruling 15: a review agent records its verdicts with verdicts submit and proceeds; it files a signing request only for a command it cannot run itself
   :id: DEC_ADR_037_D21
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D20
   :affects: COMP_DATA_AGENTS, COMP_CLI_SIGNED_VERDICTS, COMP_CMD_GUIDELINES

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D10` (ADR-044 ruling 5, the
   user's, IDEA_086; its increment 6, not built): "A forced advance" below
   gets a signed route.

   Ruling :ref:`15 <adr-037-ruling-15>`, the user's (IDEA_085). What
   "refused for permission" means for a verdict, and that the engine is
   left as it is, are *design readings*. *Amended 2026-12-06 by*
   :need:`DEC_ADR_040_D5` (ADR-040 ruling 10): "The exception" below
   leaves the template; a submission the host denies bails
   ``[NEEDS-USER]`` naming the submit line, and the report's ``SIGNED
   VERDICTS`` block goes. From ADR-040 increment 2 a judge records the
   verdicts and the reviewer lands (:need:`DEC_ADR_040_D6`).

   - **The reviewer records its own verdicts.** Phase 2 step 4 of
     ``compliance-reviewer`` writes every owed verdict standing ``missing``
     or ``stale`` (pass, fail and na) into one JSON file outside the project
     tree, as before, and runs ``invariant guidelines verdicts submit
     <file.json> --json`` itself. A refusal (exit 1, ``refused`` naming each
     entry's predicate and fix) is the engine checking the evidence, not a
     permission: the agent fixes the file, or the code in Phase 3, and
     submits again. Accepted, it proceeds; it files no signing request and
     waits on nobody. It no longer reads ``guidelines signer list`` for its
     verdicts.
   - **The exception.** Only where the host refuses to run the reviewer's
     own ``verdicts submit`` for permission (a denied call, not a refused
     verdict) does it take :need:`DEC_ADR_037_D20`'s route: each entry
     gains its ``read``, ``invariant guidelines verdicts propose <file.json>
     --by <signer> --json`` with ``signer list`` naming one signer, the
     ``needs-user`` report, the wait, the rerun, a rejection reworked
     (ruling 13), and ``[NEEDS-USER]`` with no signer or several. The
     propose command is an agent's command too: where it is refused for
     permission as well, the run bails ``[NEEDS-USER]`` naming both
     commands for the user to run.
   - **Rulings are unchanged.** The commands that record the user's ruling
     on a guideline (``except``, ``loosen``, ``retire``, ``plugins
     essential``, ``approve``, ``adopt``, an ``override`` of an ``owner:
     user`` guideline) are terminal-only or user-run, and stay increment
     4's: signed only where the run cannot land without them (rulings 8 to
     10). Every other proposal stays a line in the report.
   - **A forced advance** is the user's: an agent never forces a gate. No
     command offers a signed route for ``--force`` today, so a run that
     cannot land without one bails ``[NEEDS-USER]`` with the exact line;
     a signed route for it would be the request's next use, not this
     change's.
   - **The engine already allows it** (ruling 14 kept the enforcement in
     the instructions): ``guidelines verdict`` and ``verdicts submit`` refuse
     no caller by role or agent, the host's stamp (``_VERDICT_SUBMISSION``)
     only records who submitted, ``guidelines.verdicts_complete`` and
     ``guidelines.blocking_verdicts`` read no ``signed``, and no landing
     gate reads ``evidence["signatures"]``. So nothing in ``core``,
     ``domains``, ``cli`` or ``oracle`` changes. A test holds it: with a
     signer registered, a submission files no signing request, records no
     ``signed`` and passes ``verdicts_complete``.
   - **The report.** The reviewer's ``SIGNED VERDICTS`` block reads "none:
     recorded with verdicts submit" on every run but the exception, which
     lists the request's record id, the kept verdicts and each returned one.
   - **Every managed project.** The source is package data
     (``src/invariant/data/agents/compliance-reviewer.md``); each project
     carries it once it runs ``invariant agents install`` on an invariant
     that holds this change (``agents.rendered_current`` warns until then).
     This repository's copy is re-rendered in the same change.
   - **Plug-in.** None added; the agent sources are host package data, so
     the change owes the ``empty`` removal run.

.. dec:: Rulings 18, 21 and 22: the model line is the signing block's minimum_model and model_ladder, null for the host adapter's, judged by ModelLine and failing closed
   :id: DEC_ADR_037_D22
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_030_D3
   :affects: COMP_CORE_MODELLINE, COMP_CORE_HOME, COMP_HOSTS_CLAUDE_CODE, COMP_CLI_SIGNED_ENTRIES

   Rulings :ref:`18 <adr-037-ruling-18>`, :ref:`21 <adr-037-ruling-21>`
   and :ref:`22 <adr-037-ruling-22>`, the user's; the key names, the
   shapes and the owners are *design readings*.

   - **The keys.** The user config's ``signing`` block gains
     ``minimum_model`` (one line of text) and ``model_ladder`` (a list of
     distinct lines of text, lowest first). Each absent or ``null`` means the
     host adapter's own, as ``host.window_model`` does
     (:need:`DEC_ADR_030_D2`): Claude Code's adapter ships ``MODEL_LADDER``
     (``haiku``, ``sonnet``, ``opus``, ``fable``) and
     ``SIGNED_MINIMUM_MODEL`` (``fable``) in ``hosts/claude_code``, so the
     line stands at Fable with nothing written (ruling 21's "for now"). A
     host kind with no adapter has neither: only the user config draws a
     line there. ``core/home`` checks the shapes at load, as it checks
     ``wait_minutes``: a minimum that is not one non-empty line, and a
     ladder that is not a list of non-empty lines with no rung twice
     (ignoring case), are refused naming the file. ``config.rulings_by_user``
     refuses an agent's edit of the block as before (:need:`DEC_ADR_037_I2`):
     moving the line is the user's.
   - **Not a project key.** The line lives in the user config alone, never
     in a manifest level, so no project's configuration (which a session may
     edit) can move it.
   - **The judgement** is ``core/modelline.ModelLine(ladder, minimum)``, a
     value. A text's *rung* is the highest rung of the ladder it holds,
     matched by ADR-030 D3's one comparison (``core/rules.forbidden_entry``:
     a case-insensitive substring), so ``claude-fable-5`` stands on
     ``fable``. ``needs_signature(model)``: no model (blank or ``None``)
     needs none, and nor does any model where no minimum is in force;
     otherwise a model needs one when its rung is at or above the
     minimum's, when it stands on no rung (ruling 22, failing closed), or
     when the minimum itself stands on no rung (every named model, failing
     closed). ``why(model)`` words the judgement for the signing request.
   - **ADR-030 D3, as amended.** "An unknown model is no fact" still holds
     for the gates and the forbidden list; for the model line an unknown
     model needs a signature (ruling 22).
   - **The forbidden list stands** (ADR-030 ruling 4): a model it holds is
     refused at the add and at the switch, signed or not, and at the launch
     as before.

.. dec:: Rulings 16, 17 and 19: queue add --model files a signing request for an entry at or above the line, waits, and writes the entry with its model and the signed record
   :id: DEC_ADR_037_D23
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D1
   :affects: COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CLI_SIGNED_ENTRIES, COMP_DOMAINS_SIGNING

   Rulings :ref:`16 <adr-037-ruling-16>`, :ref:`17 <adr-037-ruling-17>` and
   :ref:`19 <adr-037-ruling-19>`, the user's; the field, the plan and the
   exits are *design readings*.

   - **The field.** An entry gains ``model``, one word of the host's own
     text (as a ``host.tier_map`` value is), written with ``invariant queue
     add REF --model <text>``; an older build keeps it as an unknown key
     (BUG_061), as ADR-039 D2 reads ``kind``. An entry with no ``model``
     runs on ``host.window_model`` as before and needs no signature. A
     model that is blank, holds a space or a line break, or starts with
     ``-`` is refused (exit 2), as the launch refuses it.
   - **The gate keys on the recorded model** (the item's first risk): the
     engine cannot judge that the work needed the model, only what the
     entry names.
   - **The signed route, never the terminal question.** An add the line
     says needs a signature takes ``_signed``'s route (D1) at a terminal
     too: ``_confirmed``'s ``[y/N]`` is not offered. A yes at a terminal
     leaves no signed record, and the launch verifies the record
     (:need:`DEC_ADR_037_D26`), so a terminal yes would launch nothing on
     the model; ruling 17 names a signature. The user adding such an entry
     by hand signs on the oracle page while the command waits, as an agent's
     add does.
   - **Checked before filing.** Everything the add checks without writing
     runs first (the ref and the brief vetted, a work item open, the ref not
     held by an open entry, a retry's failed entry, the model's shape and
     the forbidden list), so the user never signs an add the queue would
     refuse. The checks under the lock run again at the write; a refusal
     there writes nothing, and the signature it spent is gone (the user
     signs the next run's request).
   - **The planned confirmation** (D5's ``Confirmation``): the command
     ``queue add``, the project's identity (``core/identity``'s key, else
     the main checkout's folder name, so a worktree and the main checkout
     agree), no files, the lines shown (the ref, the model, the brief, and
     the line's words: ``<model> is at or above the minimum model
     <minimum> (signing.minimum_model)``), the question ``Add this entry on
     <model>?``, and the payload ``{ref, model, brief, mode, serves,
     increment, waits_on, retry_of, at, priority, tier, added_by}`` as the
     add would write them, a retry's inherited brief and model included.
     No clock and no entry id is in it (the id is minted under the lock),
     so a rerun of the same command finds the request by its digest.
   - **The wait** is D1's: the request found or filed and announced, the
     stderr line, ``signing.wait_minutes``, a rerun picking up a signature
     given since. ``who`` is D7's: ``--by``, else the only signer.
   - **Signed.** The record verifies and its nonce is spent
     (``domains/signing.RulingSigning``); the entry is written in the locked
     add with ``model`` and ``signed: {by, request, record}``, ``record``
     D5's full record, so the entry carries the signer and the request id
     (the acceptance) and verifies on its own. It is an ordinary entry from
     then on: queued in the user's ``mode`` (never ``propose`` unless asked),
     ranked and started as any other.
   - **Exits.** No signer registered: exit 1, nothing filed or written,
     ``refused`` naming ``guidelines signer list`` and how a passkey is
     added. Not signed in the wait: exit 1, ``refused: "not signed yet"``
     with the ``request``, nothing written. A signature that does not
     verify, or several signers and no ``--by``: exit 1, ``refused`` naming
     why. Under ``--json`` each prints ``{"written": false, "refused",
     "request", "signed": null}``; a written entry prints the add's own
     document, ``signed`` the record id.
   - **One signature, one entry** (ruling 17). The plan names one add; the
     nonce is spent once, when that add is written; a second entry files a
     request of its own.

.. dec:: Ruling 20: queue model switches a queued entry's model, signed at or above the line, plainly below it or to none
   :id: DEC_ADR_037_D24
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE, COMP_CLI_SIGNED_ENTRIES

   Ruling :ref:`20 <adr-037-ruling-20>`, the user's; the command is a
   *design reading*.

   - **The command.** ``invariant queue model Q<n> (MODEL | --clear) [--by
     <signer>] [--json]``, beside ``queue link`` and ``queue increment``.
     Only a ``queued`` entry switches: a started one runs already, and a
     done or failed one runs no more (exit 2, nothing written).
   - **At or above the line**: D23's route with the command ``queue
     model``, the question ``Run <entry> on <model>?`` and the payload
     ``{entry, ref, brief, model}``; signed, the entry's ``model`` and
     ``signed`` are replaced in one locked edit, which first checks that the
     entry is still queued with the same ref and brief.
   - **Below the line, or ``--clear``**: written with no signature, and the
     entry's ``signed`` is dropped with its old model, so no signature
     outlives the model it was for.
   - Exits and documents are D23's; a written switch prints ``{"entry"}``.

.. dec:: Ruling 23: a copy is signed on its own: a retry takes the failed entry's model and its own signature, a continuation files its own request and waits, and the chain's own entries carry no model
   :id: DEC_ADR_037_D25
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_038_D5
   :affects: COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE, COMP_CLI_SESSION_NEXT

   Ruling :ref:`23 <adr-037-ruling-23>`, the user's; what counts as a copy
   and the withheld hand-over are *design readings*.

   - **A retry added by hand** (``queue add --retry-of Q<n>``, ADR-027 D77)
     takes the failed entry's ``model`` where no ``--model`` is given, as it
     takes its brief, and is an add like any other: at or above the line it
     files its own request. A failed entry's ``signed`` is never copied.
   - **A session's continuation** (``session next``, ADR-038 D5) takes the
     model of the newest entry that started or continued the session
     (``core/queue.session_entry``: ``session`` or ``resumes`` naming it).
     At or above the line the hand-over files its own request, payload
     ``{resumes, ref, brief, model}``, command ``session next``, before it
     claims the start, and waits (D1's wait, in the hand-over's process).
     Signed, the continuation is added at the head with its ``model`` and
     ``signed``. Not signed in the wait, the hand-over is withheld: nothing
     is started, the window stays open, and the line typed into it names the
     request and says to sign it, then run ``invariant session next`` again
     (ADR-038 ruling 7's withheld outcome). A continuation already queued
     for the session is reused as before, its own signature with it.
   - **The chain's own entries.** Since ADR-038 ruling 5 the oracle queues
     no triage and no retry, and the entries the chain does mint (a backlog
     start through ``begin``, the mirror's) name no model, so they run on
     the default model. Ruling 23's oracle-added copy therefore has no
     writer today; one added later is minted with no model and a note in
     its reason saying the model it would have copied needs a signature.
   - **Not a copy.** ``requeue``, a reproduce-first entry routed back to the
     head (``after_reproduce``) and a Retry of a stalled start keep the same
     entry, so its model and its signature stay with it.

.. dec:: Every window launched for an entry runs on the entry's model, verified at the launch: the person's choice, else the entry's model, else host.window_model
   :id: DEC_ADR_037_D26
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_030_D6
   :affects: COMP_ORACLE_CHAINSTEP, COMP_CLI_SESSION_NEXT, COMP_CLI_MAIN, COMP_DOMAINS_QUEUE, COMP_CORE_QUEUE

   Ruling :ref:`19 <adr-037-ruling-19>`, the user's ("the chain runs it
   automatically on that model"); the threading and the check are *design
   readings*.

   - **The entry reaches the launch.** ``ChainHands.start(key, label,
     prompt, entry)`` and ``ChainHands.resume(key, cwd, host, label, line,
     entry)`` carry the entry's id: the chain step passes its reserved
     start's entry (a user's ``oracle chain start``, and the crash resume,
     ADR-038 D10), and the hand-over passes its candidate's (``session
     next``). The oracle carries the id and never reads or names a model.
   - **The CLI resolves the model** through ``QueueDomain.launch_model``
     and hands it to ``_start_prepare`` or ``_open_claude_window`` as the
     window's model. **ADR-030 D6, as amended**: a window's model is the
     person's choice at a start, else the entry's model, else
     ``host.window_model``, else the adapter's default. The forbidden list
     still refuses at the launch.
   - **Verified, not trusted** (the acceptance: "an agent never adds such
     an entry unsigned"). An entry's model below the line is used as it
     stands. One at or above it is used only when its ``signed`` holds
     (``core/queue.signature_problem``): the record reads; no other entry
     carries the same record id; its plan names this project, a command
     that signs an entry (``queue add``, ``queue model``, ``session
     next``) and the entry's own ref, brief and model (and its id for a
     switch, the session it resumes for a continuation); and it verifies
     with this machine's signers (``core/signing.verify_record``), so a
     revoked key verifies nothing. Otherwise the window runs on the default
     model, and the CLI notifies the user, naming the entry and why. So an
     entry written into the queue file by hand, or a signature copied onto
     another entry, never launches on a model at or above the line.
   - **No further signature** at the launch (ruling 19): the record is
     checked, nothing is filed.

.. dec:: Ruling 24: feature-architect's parent instruction dispatches it on the signed entry's model, over host.tier_map; the engine is unchanged
   :id: DEC_ADR_037_D27
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_DATA_AGENTS

   Ruling :ref:`24 <adr-037-ruling-24>`, the user's; the words are a
   *design reading*.

   - **The instruction.** ``feature-architect``'s description, in its
     ``PARENT-AGENT INSTRUCTION``, gains: when the queue entry this session
     was started for carries a signed model (``invariant queue list`` shows
     it on the started entry naming the session as ``model <m>, signed by
     <name>``), dispatch this agent with that model, over the
     ``host.tier_map`` its rendered copy names; otherwise dispatch it as
     rendered. It names configuration keys and commands, never a model.
   - **Only the design agent** (the ruling). The review, repro and curator
     agents keep their rendered model.
   - **The engine is unchanged.** The dispatch hook still refuses only a
     forbidden model (:need:`DEC_ADR_030_D7`); it does not check that a
     window's dispatch matches its entry. The source is package data, so
     each managed project carries it once it runs ``invariant agents
     install``; this repository's copy is re-rendered in the same change.

.. dec:: Owners of increment 7: ModelLine is a new core value, the queue domain owns the gate behind its EntryModels port, cli/signed_entries is its adapter
   :id: DEC_ADR_037_D28
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_MODELLINE, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CLI_SIGNED_ENTRIES, COMP_CLI_MAIN, COMP_CORE_HOME, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_CHAINSTEP, COMP_CLI_SESSION_NEXT

   *Design reading.* Each behaviour stays with the owner its kind has.

   - **``core/modelline``** (Entities, new): ``ModelLine``, D22's judgement,
     pure; it imports ``core/rules.forbidden_entry`` and nothing else.
   - **``core/queue``** (Entities): an entry's ``model`` and ``signed``;
     ``Queue.add`` takes them; ``session_entry``; ``signature_problem`` and
     ``ENTRY_COMMANDS``, the launch's check of an entry's record, over a
     ``verify`` callable it is handed; the plan page's status cell names
     a model and whether it is signed.
   - **``core/home``** (Entities): ``minimum_model`` and ``model_ladder``
     read and checked; ``minimum_model_of`` and ``model_ladder_of``.
   - **``domains/queue``** (Use Cases): the policy. ``EntryModels``, the
     port it owns (``line``, ``forbidden``, ``project``, ``sign``,
     ``verify``); ``add`` with ``model`` and ``by``; ``set_model`` (D24);
     ``add_continuation`` taking the session's model (D25);
     ``launch_model`` answering a ``LaunchModel`` (D26). With no port
     injected, an entry naming a model is refused and the launch uses the
     default: the gate fails closed.
   - **``cli/signed_entries``** (Frameworks & Drivers, new, host):
     ``CliEntryModels``, the Adapter implementing ``EntryModels`` over the
     user config, the host's defaults (``cli/main.host_model_line``), the
     forbidden list, ``domains/signing.RulingSigning`` over the signing
     home with ``cli/main``'s seams, and ``core/signing.verify_record``;
     ``NotSigned``, a ``SigningRefused`` carrying the request; the refusal
     document the queue commands print.
   - **``cli/main``** (composition root): ``_queue_of`` injects
     ``CliEntryModels``; ``queue add --model --by``, ``queue model``,
     ``queue list``'s words; ``host_model_line``; the chain hands' ``start``
     and the resumer resolve the entry's model (``_entry_model``).
   - **``hosts/claude_code``**: ``MODEL_LADDER`` and
     ``SIGNED_MINIMUM_MODEL``.
   - **``oracle/chainstep``**: ``ChainHands.start`` and ``resume`` carry the
     entry; ``_Reopen`` keeps it. **``cli/session_next``**: the launch
     passes its candidate's entry.

   **Arrows**, each inward or within a layer: ``core/modelline`` →
   ``core/rules``; ``core/queue`` → ``core/signing``; ``domains/queue`` →
   ``core/modelline``, ``core/signing``, ``core/rules`` (the forbidden
   list's match); ``cli/signed_entries`` → ``domains/signing``,
   ``core/modelline``, ``core/signing``, ``core/signingstore``,
   ``core/home``, ``core/identity``, ``core/queue``, and ``cli/main`` (the
   signed route's seams, the host's defaults), implementing
   ``domains/queue.EntryModels`` by its shape, with no import; ``cli/main``
   → ``cli/signed_entries``, ``hosts/claude_code``. No module under ``core`` or ``domains`` imports
   the oracle or a host, and the oracle imports no host.

   **SOLID.** *Single responsibility:* ``ModelLine`` only judges a model;
   ``signature_problem`` only checks an entry's record; the queue domain
   decides when an entry's write needs a signature and never how one is
   asked; ``CliEntryModels`` only joins the outer details. *Open/closed:*
   the signed route is reused unchanged (``RulingSigning``); a new command
   that signs an entry adds its name to ``ENTRY_COMMANDS`` and a payload.
   *Liskov substitution:* ``CliEntryModels`` and the suite's fakes honour
   ``EntryModels``, and the domain never asks which it holds.
   *Interface segregation:* ``EntryModels`` is the five operations the
   queue's writes and its launch question use, nothing of the signing
   home's own. *Dependency inversion:* the domain owns its port; the user
   config, the host's defaults and the signed route are injected by the
   composition root.

   **Patterns.** ``ModelLine`` is a value object
   (``patterns.rst#domain.value-object``) acting as a Specification
   (``patterns.rst#domain.specification``): whether a model satisfies
   "needs the user's signature". ``EntryModels`` is a port injected by the
   composition root (``patterns.rst#enterprise.dependency-injection``),
   which ``CliEntryModels`` implements as an Adapter
   (``patterns.rst#gof.adapter``). ``LaunchModel`` is a value object.

   **Plug-in.** None added (:need:`DEC_ADR_037_D10`): the ``queue`` group's
   code is still in ``cli/main.py`` (its move is IDEA_072), and every module
   above is host, so the change owes the ``empty`` removal run.

.. dec:: Rulings 25, 26 and 29: a ruling's request is declined in the signing home, unsigned and unspent, and answers declined to the same plan until it expires
   :id: DEC_ADR_037_D29
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D1, DEC_ADR_037_D8, DEC_ADR_037_D14, DEC_ADR_037_I4
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_CMD_SETUP

   Rulings :ref:`25 <adr-037-ruling-25>`, :ref:`26 <adr-037-ruling-26>` and
   :ref:`29 <adr-037-ruling-29>`, the user's; where the decline is kept and
   how the flow reads it are *design readings*.

   - **What may be declined.** An open request of kind ``ruling``: not
     signed, not spent, not expired and not declined already. Every command
     that files one is covered by that one kind (ruling 25): the guideline
     rulings through ``_confirmed``, ``queue add --model``, ``queue model``
     and the ``session next`` continuation through ``RulingSigning``. A
     ``verdicts`` request is refused (it has Reject… and Send back), and a
     pending registration is no request.
   - **Where it is kept.** ``signing/declines/<id>.json``, ``{at, note}``
     (``note`` ``null`` when none was written), owner-only beside the
     request, written under the signing lock (D8). ``SigningHome.decline``
     refuses, under the lock, a request that is not there, a verdict
     request, one signed, spent, expired or declined already;
     ``put_signature`` refuses a declined request. Whichever reaches the
     lock first holds: a signature and a decline never both stand.
   - **The request is not spent.** Its nonce stays out of the ledger and
     ``spent`` stays unset, so ``SigningHome.find`` still answers it for the
     same digest and signer (ruling 29). ``open_requests``, "every request
     the page may still sign", leaves a declined one out, so the page's
     card goes and ``doctor``'s ``signing requests`` row no longer counts it
     (amending :need:`DEC_ADR_037_D14`).
   - **The flow.** ``RulingSigning.confirm`` asks the desk's new read,
     ``declined(request_id)``, beside ``signature``. A found request that is
     declined and not expired answers ``Declined(request, note)`` at once:
     no request filed, nothing announced, no wait line. During a wait the
     decline is read with the signature every ``POLL_SECONDS``, so it ends
     the wait at the next read. A declined request past its expiry is
     treated as an expired unsigned one (D1): a new request is filed and
     announced.
   - **What a decline writes.** Only its own file in the signing home: no
     project file, no ``signed-rulings.jsonl`` record, no nonce spent, no
     push (ruling 26). The page's audit line is :need:`DEC_ADR_037_D30`'s.

.. dec:: Rulings 25 to 27: the page's Decline… on a ruling's card, an optional note, POST /api/signing/decline, audited as signing-declined
   :id: DEC_ADR_037_D30
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D9
   :affects: COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D8` (ADR-044 ruling 4, the
   user's; its increment 4, not built): a decline may name the route the
   user wants instead, sent as ``route`` beside the note.

   Rulings :ref:`25 <adr-037-ruling-25>` to :ref:`27 <adr-037-ruling-27>`,
   the user's; the card, the route and the words are *design readings*,
   drawn from the panel's tokens and components with no mockup round, as
   Approve… (:need:`DEC_ADR_037_D15`) and Reject… (:need:`DEC_ADR_037_D18`)
   were.

   - **The card.** A ruling's card gains a secondary "Decline…" button
     beside the primary "Sign…", shown wherever the section offers signing
     (over HTTPS) and the request is not signed, whether or not the browser
     can use passkeys (a decline takes none). It opens an inline note field
     under the card ("Why, for the agent (optional)", at most 280
     characters) with a "Decline" button; an empty note declines with none.
     While the field has focus a refresh does not redraw the overview, as
     the rejection's field. After it, "Declined. The command stops and the
     agent reads your note." as the card's note; the card goes on the next
     refresh. A failure is a problem inset (``role=alert``), "Not declined:
     {error}". A verdict card is unchanged.
   - **The route.** ``POST /api/signing/decline`` ``{request, note}``:
     behind the device token, from the page's own origin, over HTTPS, at
     most 16 KiB, as ``/api/signing/reject``. 200 ``{declined: true,
     request, note}``; 404 no such request; 409 a verdict request, or one
     signed, spent, expired or declined already (a race lost at the lock
     included); 400 a note that is not text, or longer than 280 characters
     once trimmed. ``note`` absent, ``null`` or blank is no note.
   - **The audit** (ruling 26): ``{event: "signing-declined", device,
     device_name, request, command, project, note}``, through the audit the
     CLI hands the page for an approval (:need:`DEC_ADR_037_I3`). A line
     that cannot be written does not undo the decline.
   - **No push** on a decline: the waiting command reads it within
     ``POLL_SECONDS``.
   - **New words** in ``WORDS``: ``signing_decline`` ("Decline…"),
     ``signing_decline_note`` ("Why, for the agent (optional)"),
     ``signing_decline_send`` ("Decline"), ``signing_declined`` ("Declined.
     The command stops and the agent reads your note.") and
     ``signing_decline_failed`` ("Not declined: {error}").
   - *Amended by* :need:`DEC_ADR_043_D4` (ADR-043 ruling 5, built by its
     increment 2, :need:`DEC_ADR_043_I2`): Decline… is on the request's Needs you card
     and on its screen; the note, the route and the audit are unchanged,
     but that the card offers Decline…, and the route takes it, over
     plain HTTP too.

.. dec:: Rulings 27 and 28: a declined command exits 1 with refused "declined" and the note, writing nothing
   :id: DEC_ADR_037_D31
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D1, DEC_ADR_037_D23
   :affects: COMP_CORE_SIGNING, COMP_CLI_MAIN, COMP_CLI_SIGNED_ENTRIES, COMP_CMD_GUIDELINES, COMP_CMD_QUEUE

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D8` (its increment 4, not
   built): ``declined`` becomes ``{note, route}``, and the text names the
   next step.

   Rulings :ref:`27 <adr-037-ruling-27>` and :ref:`28 <adr-037-ruling-28>`,
   the user's; the refusal's type is a *design reading*.

   - **A ruling command** (``_signed``, every command ``_confirmed``
     serves): exit 1, nothing written; under ``--json`` the payload it
     prints for every outcome with ``written: false``, ``refused:
     "declined"``, ``request``, ``declined: {note}`` and ``signed: null``;
     its text "declined on the oracle page: <note>. Nothing was written.",
     or "declined on the oracle page. Nothing was written." with no note.
   - **``queue add --model`` and ``queue model``**: the same exit, document
     and text through ``cli/signed_entries.refusal``, nothing written.
   - **The refusal.** ``core/signing.SigningDeclined``, a ``SigningRefused``
     carrying the request id and the note, so the queue's domain, which may
     not import the CLI, tells a decline from every other refusal
     (:need:`DEC_ADR_037_D32`). ``CliEntryModels.sign`` raises it for a
     ``Declined`` outcome, as it raises ``NotSigned`` for ``Waiting``.

.. dec:: Ruling 31: a declined model writes nothing on it; a declined continuation is queued on the default model, its reason saying so, and the hand-over goes ahead
   :id: DEC_ADR_037_D32
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D25
   :affects: COMP_DOMAINS_QUEUE, COMP_CLI_SESSION_NEXT, COMP_CMD_QUEUE

   Ruling :ref:`31 <adr-037-ruling-31>`, the user's; where the note goes is
   a *design reading*.

   - **``queue add --model`` and ``queue model``** are refused as
     :need:`DEC_ADR_037_D31` says and write nothing. Adding the entry, or
     keeping it, with no model is the queuing session's own next command,
     never the engine's: the engine does not guess that a declined model
     means the default.
   - **A continuation** (``QueueDomain.add_continuation``): a
     ``SigningDeclined`` from the signed route is caught, and the
     continuation is added at the head with no ``model`` and no ``signed``,
     its ``reason`` "<model> was declined on the oracle page[: <note>]; it
     runs on the default model" (shown by ``queue list``, as ruling 23's note
     is), and the same line in ``QueueDomain.told``. Every other refusal
     still queues nothing and withholds the hand-over (D25).
   - **The hand-over** (``cli/session_next``) goes ahead: the claim tells
     each of the domain's ``told`` lines through the notifier and keeps it in
     what the hand-over said. Nothing is typed into the finished window: it
     is about to close.
   - **A rerun** of ``session next`` over the same continuation's plan
     before the expiry meets the declined request again (ruling 29), so it
     runs on the default model at once, with no wait.

.. dec:: Ruling 30: feature-architect and compliance-reviewer act on a decline's note, file only a changed request, and hand back NEEDS-USER when they cannot
   :id: DEC_ADR_037_D33
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_I4
   :affects: COMP_DATA_AGENTS

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D8` (its increment 4, not
   built): a decline naming a route tells the agent which one to take.

   Ruling :ref:`30 <adr-037-ruling-30>`, the user's; the words are a
   *design reading*, host-neutral as increment 4's.

   - **Where.** The "A blocking ruling, signed on the oracle page" block of
     both agents gains a step between the wait and the signed outcome:
     ``refused: "declined"`` (exit 1) is the user's no, never a wait that
     ended, so the agent never runs the same command again.
   - **Acting on it.** With a note it can act on, the agent fixes the code
     (and the finding goes), or changes the proposal (another path,
     fingerprint, reason, or the looser rule the note asks for), which is
     another plan and so another request, and follows the block again from
     its first step.
   - **Handing back.** With no note, or one it cannot act on, it records
     ``invariant session report --outcome needs-user --note "declined:
     <command> <rule or plug-in>: <note>"`` and hands back
     ``[NEEDS-USER]`` quoting the note.
   - **Every managed project** carries the change once it runs ``invariant
     agents install``; this repository's copies are re-rendered in the same
     change. The guide's Signed rulings page says what Decline does.

.. dec:: Owners of increment 8: the decline is the signing home's, the flow's third outcome, a route on the page's Facade, a refusal the queue's domain reads
   :id: DEC_ADR_037_D34
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_QUEUE, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CLI_MAIN, COMP_CLI_SIGNED_ENTRIES, COMP_CLI_SESSION_NEXT, COMP_DATA_AGENTS

   *Design reading.* Each behaviour stays with the owner its kind has
   (:need:`DEC_ADR_037_D6`, :need:`DEC_ADR_037_D19`, :need:`DEC_ADR_037_D28`).

   - **``core/signing``** (Entities): ``Decline``, a decline as a value
     (``at``, ``note``); ``SigningDeclined``, the refusal carrying the
     request and the note.
   - **``core/signingstore``** (Entities): ``decline``, ``declined``;
     ``put_signature`` and ``open_requests`` read the decline.
   - **``domains/signing``** (Use Cases): ``SigningDesk`` gains
     ``declined``; ``RulingSigning.confirm`` answers ``Declined`` beside
     ``Signed`` and ``Waiting``.
   - **``domains/queue``** (Use Cases): ``add_continuation`` catches
     ``SigningDeclined`` (D32).
   - **``oracle/signing``**: ``SigningPage.decline``, and its audit line;
     **``oracle/web``** routes ``/api/signing/decline``;
     **``oracle/webpage``** and **``oracle/panel``** draw and word the
     button and the field.
   - **``cli/main``**: ``_signed`` answers a ``Declined``.
     **``cli/signed_entries``**: ``sign`` raises ``SigningDeclined``,
     ``refusal`` prints it. **``cli/session_next``**: the claim tells the
     domain's ``told``.
   - **``data/agents``**: ``feature-architect`` and ``compliance-reviewer``
     (D33).

   **Arrows.** None added: ``domains/queue`` → ``core/signing`` and
   ``cli/signed_entries`` → ``domains/signing`` exist (D28), and so does
   every other one above. No module under ``core`` or ``domains`` imports
   the oracle or a host, and the oracle imports no host.

   **SOLID.** *Single responsibility:* the store keeps the decline, the
   flow reads it, the page takes it, the CLI prints it; each is the owner
   that already answers for its kind. *Open/closed:* a decline is a new
   outcome of the existing flow and a new route behind the existing Facade;
   no command that confirms a ruling changes, since they all share
   ``_signed`` or ``RulingSigning``. *Liskov substitution:* ``SigningHome``
   honours the widened ``SigningDesk``, and ``SigningDeclined`` is a
   ``SigningRefused``, so every caller that handled a refusal still does.
   *Interface segregation:* ``SigningDesk`` gains only the one read the flow
   needs; ``decline`` is ``SigningHome``'s own, used only by
   ``oracle/signing``; ``VerdictDesk`` is unchanged. *Dependency
   inversion:* the domain owns its port; the store, the clock, the sleep
   and the audit are injected by the CLI.

   **Patterns.** ``Decline`` and ``Declined`` are value objects
   (``patterns.rst#domain.value-object``), as ``Returned`` is;
   ``SigningDesk`` stays a Repository port
   (``patterns.rst#enterprise.repository``); ``SigningPage.decline`` is one
   more operation of the Facade (``patterns.rst#gof.facade``).
   ``SigningDeclined`` names no pattern: it is an error type carrying two
   values, as ``NotSigned`` is.

   **Plug-in.** None added (:need:`DEC_ADR_037_D10`): every module above is
   host, so the change owes the ``empty`` removal run.

Increments
----------

Each is sized for one session, lands on its own, and edits its
architecture pages before its code (``docs.ahead_of_code``). Scoped test
runs only (:need:`DEC_ADR_010_D10`).

.. list-table::
   :header-rows: 1
   :widths: 5 40 20 35

   * - Inc
     - Builds
     - Plug-in, layer
     - Deliverable test (scoped)
   * - 1
     - ``core/signing``, ``core/signingstore``, ``domains/signing``,
       ``oracle/signing``; ``core/home``'s ``signing`` block and
       ``add_signer``; ``guidelines signer add|list``; ``_confirmed``'s
       request, push and wait for every command that uses it;
       ``signed`` on ruled entries and override grants; the log; the page's
       Signatures section and its routes; ``cryptography`` a core
       dependency. Docs first: ``overview.rst``, ``cli.rst``,
       ``oracle.rst``, ``oracle-panel.rst``, ``manifest.rst``.
     - host (``cli/main.py``, ``core``, ``domains``, ``oracle``); all four
       layers
     - New ``tests/test_adr_037_signing.py``,
       ``tests/test_adr_037_signed_rulings.py``,
       ``tests/test_adr_037_oracle_signing.py``; ``tests/test_adr_014_user_level.py``,
       ``tests/test_adr_032_user_rules.py``. A passkey made in the test
       (a P-256 key, real authenticator data and client data) registers,
       signs and verifies; a tampered plan, a replayed nonce, a wrong
       origin, RP id or flag, an expired request and a foreign key are
       refused; ``guidelines adopt`` with no terminal waits, then writes once
       signed; a timeout names the request and a rerun uses a later
       signature; no signer keeps today's refusal. **Built**
       (:need:`DEC_ADR_037_I1`).
   * - 2
     - ``guidelines.user_rules_ruled`` re-verifies signed records; the
       ``config.rulings_by_user`` hook guards the signers and the log
     - host; Entities
     - A forged, altered or missing record fails the gate; an agent's edit
       of the log or the signers is refused. **Built**
       (:need:`DEC_ADR_037_I2`).
   * - 3
     - a new key approved by an existing key's signature; ``signer
       revoke``; ``doctor`` rows
     - host; all four layers
     - A second device signs once approved; a revoked key verifies nothing.
       **Built** (:need:`DEC_ADR_037_I3`).
   * - 4
     - the agent templates wait for the signature; a guide page
     - agents (data); none
     - The rendered agents name the wait; the guide builds strict.
       **Built** (:need:`DEC_ADR_037_I4`).
   * - 5
     - the pin judged by statement, applies_to and check, shared with the
       turn hook (D16); ``guidelines verdicts propose``, the verdict request,
       per-verdict rejection and the kept set's signature (D17, D18, D19);
       ``compliance-reviewer`` files and waits (D20). Docs first:
       ``cli.rst``, ``oracle.rst``, ``oracle-panel.rst``, ``overview.rst``,
       ``state_model.rst``.
     - host; all four layers and the agents (data)
     - New ``tests/test_adr_037_signed_verdicts.py``: a verdict request
       round trip (filed, signed with ``webauthn_fake``'s passkey, recorded
       carrying ``signed``, ``guidelines.verdicts_complete`` passing), a
       partial rejection, a spent nonce, a plan changed after signing, the
       page's reject and send back, and the pin after an exception-only
       change agreeing with the turn hook. **Built**
       (:need:`DEC_ADR_037_I5`).
   * - 6
     - ``compliance-reviewer`` records its verdicts with ``verdicts
       submit`` and proposes only on a permission refusal (D21, ruling 15,
       IDEA_085); this repository's rendered copy. Docs first: this page,
       ``cli.rst``, ``oracle.rst``, ``oracle-panel.rst``, ``overview.rst``,
       ``state_model.rst``, the signed-rulings guide.
     - agents (data); none
     - New ``tests/test_idea_085_agents_record_verdicts.py``: a submission
       with a signer registered files no request and passes
       ``verdicts_complete``; the source and the rendered reviewer name
       ``verdicts submit`` as the route and ``verdicts propose`` only for
       the exception. **Built** (:need:`DEC_ADR_037_D21`).
   * - 7
     - an entry's model signed at or above the line (D22 to D28, rulings 16
       to 24, IDEA_087): ``core/modelline``; the signing block's
       ``minimum_model`` and ``model_ladder``; an entry's ``model`` and
       ``signed``; ``queue add --model``, ``queue model``; the
       continuation's own request; the entry's model at every launch,
       verified; ``feature-architect``'s parent instruction. Docs first:
       this page, ADR-030's notes, ``overview.rst``, ``cli.rst``,
       ``state_model.rst``, ``manifest.rst``, ``oracle.rst``, the
       signed-rulings guide.
     - host; all four layers and the agents (data)
     - New ``tests/test_idea_087_signed_model_entries.py``: an unsigned add
       on the line writes nothing and files a request; signed, the entry
       carries its model, signer and request; below the line no signature;
       a moved minimum moves the line; a second entry needs its own; a
       switch unsigned and signed; no signer refused with a reason; an
       unknown model fails closed; the launch passes a verified entry's
       model and refuses a forged one; a continuation files its own request.
       **Built** (:need:`DEC_ADR_037_I7`).
   * - 8
     - a Decline on a ruling's request (D29 to D34, rulings 25 to 31,
       IDEA_084): the signing home's decline, ``RulingSigning``'s
       ``Declined``, ``POST /api/signing/decline`` and the card's
       Decline…, the commands' ``declined`` answer, a declined continuation
       on the default model, the agents acting on the note. Docs first:
       this page, ``overview.rst``, ``oracle.rst``, ``oracle-panel.rst``,
       ``cli.rst``, the signed-rulings guide.
     - host; all four layers and the agents (data)
     - New ``tests/test_idea_084_decline.py``: a decline ends the wait with
       its note and writes nothing; a rerun answers declined at once with
       no new request and no push until the expiry, then files afresh; a
       verdict request, a signed or expired one cannot be declined, and a
       declined one cannot be signed; the page's route, its audit line and
       the card's button; ``queue add --model`` declined writes nothing; a
       declined continuation is queued on the default model with its note;
       the agents name the declined step. **Built** (:need:`DEC_ADR_037_I8`).

Consequences
------------

- A chained session that needs the user's ruling waits for a tap on the
  phone instead of stopping, and the ruling is still the user's: the
  signature needs the user's face, finger or passcode on their own device.
- Every signed ruling is in the log with the plan it signed, so the change's
  reviewer sees exactly what was approved.
- ``cryptography`` is installed with invariant everywhere, not only with the
  oracle.
- A project whose user registers no signer behaves exactly as before.
- A real device is needed for the acceptance: creating a passkey and signing
  on an iPhone cannot be done in the suite, which uses a key it makes.

As built
--------

.. dec:: ADR-037 increment 1 as built: the signing core, the signing home, the flow behind _confirmed, guidelines signer, the page's Signatures section
   :id: DEC_ADR_037_I1
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING, COMP_CORE_HOME, COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_SESSION, COMP_CMD_GUIDELINES, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL

   Built as D1 to D10 say; what the build settled is recorded here.

   - **The helper.** ``_confirmed(args, shown, payload, question, *, ctx,
     command, files=(), by=None, log_rel=None)`` answers ``None`` for a
     refusal or a decline and a ``_Confirmed`` carrying ``signed`` (the
     record id, or ``None`` at a terminal) otherwise; ``_signed`` is the
     second route. Each ruling command plans once without ``signed`` (what
     is shown and digested) and, when signed, plans again with it and
     writes only if the file the second plan read is the one the first
     read; otherwise it is refused (exit 2) and nothing is written, the
     record already in the log. Under ``--json`` a written ruling prints
     ``{file, entry, written, signed}``.
   - **The domain.** ``RulingSigning(desk, signers, announce, *, clock,
     sleep, wait_seconds, poll_seconds, waiting)``: ``announce`` is called
     for a newly filed request only (a failure becomes the outcome's
     ``note``), ``waiting`` before every wait, so the CLI prints the request
     on stderr each run. A found request that expired unsigned is filed
     again; one that expired with a signature is still checked, and refused
     when it was signed after the expiry.
   - **The user config.** ``core/home.signers_of``, ``wait_minutes`` and
     ``add_signer``; ``wait_minutes`` is at most 120.
   - **The page.** ``/api/signing/*`` take at most 16 KiB; the signer's name
     is 1 to 64 characters, asked in the browser's own prompt. Amended
     2026-12-01 for BUG_175 by :need:`DEC_ADR_037_B175`: an inline field,
     and the options fetched before the tap.
   - **cryptography** moved to ``dependencies``; ``oracle/push``'s "not
     available" line names reinstalling invariant instead of the extra, and
     ``uv.lock`` was relocked.
   - **The seams** the suite replaces: ``_signing_clock``,
     ``_signing_sleep`` and the notice (``_oracle_notifier``, already a
     seam). The terminal check is ``_stdin_is_terminal``, as before.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D10`); the change owes
     the ``empty`` removal run.

.. dec:: ADR-037 increment 2 as built: the landing re-verifies each signed ruling the change adds, and the hook guards the signers and the log
   :id: DEC_ADR_037_I2
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_RULES, COMP_CORE_RULINGS, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_GUIDELINES, COMP_CORE_HOME

   Built as D11's increment 2 row says. What the row left open is settled
   here, each a *design reading* the user may overrule.

   - **Which rulings.** ``guidelines.user_rules_ruled`` re-verifies every
     ruling carrying ``signed`` that the change adds or changes: one the
     base branch's ruleset holds nowhere, compared as a whole (``by``,
     ``date``, ``reason``, ``signed``), wherever it sits (a rule, an
     exception, the layer map, a retired entry, the plugins block). With no
     base ruleset every signed ruling is new. A ruling that landed before
     is not verified again, so removing a signer later (or revoking a key,
     increment 3) never fails a change that does not touch its rulings.
   - **What is checked**, each failure naming the ruling by where it sits
     and the record: the log (``signed-rulings.jsonl`` beside the
     configured ruleset, in the policy tree) holds the record exactly once;
     the record reads as one (``core/signing.read_record``); its plan
     digests to its ``digest``, so a plan altered after the signature
     fails; ``who`` is a signer in the user config with the record's
     ``key_id``, and the assertion verifies with that key against
     ``challenge(digest, nonce, who, when)`` exactly as at the write
     (``core/signing.verify_record``); and the plan is the change's own:
     ``who`` is the ruling's ``by`` and the plan's ``entry`` holds a
     ``ruled`` with exactly the ruling's ``by``, ``date`` and ``reason``
     (``core/guidelines.plan_holds_ruling``).
   - **The file hashes are not recomputed.** The CLI checked them at the
     write (:need:`DEC_ADR_037_I1`); a later edit of the ruleset in the same
     change, a second ruling or a render, moves the file's text legitimately,
     so the plan's ``after`` cannot be matched at the landing. The content
     check above binds the record to the ruling instead.
   - **Fail closed.** A signer the user config does not hold, a user config
     that does not load, or a log that cannot be read fails the gate, naming
     why: the signature cannot be verified on this machine, and an
     unverified signature is no ruling. The user config is read only when
     the change adds a signed ruling, so a project with no signed ruling, or
     a machine with no user config, is unaffected.
   - **The hook.** ``config.rulings_by_user`` refuses an Edit, Write or
     MultiEdit that changes the user config's ``signing`` block in any way
     (a signer added, changed or removed, ``wait_minutes`` too;
     ``core/rulings.changed_signing``), naming ``invariant guidelines signer
     add``; the rest of the user config keeps its own screen. Every edit of
     ``signed-rulings.jsonl`` beside the configured ruleset, in any checkout
     or the store's, is refused whatever it writes, an append included: the
     log is written only by a ruling command, after the signature verified.
     A shell command writing either is not screened, as for every edit
     rule.
   - **Not here.** An override grant's ``signed`` sits in the pipeline's
     record, not the ruleset, so this gate does not read it.
   - **New code**, every piece in ``core`` (Entities): ``read_record`` and
     ``verify_record`` in ``core/signing``; ``RulingLog.records`` in
     ``core/signingstore``; ``rulings_in`` and ``plan_holds_ruling`` in
     ``core/guidelines``; ``changed_signing`` and ``is_user_config`` in
     ``core/rulings``. No new abstraction: each is a function over values
     that exist, so no pattern applies. ``SignedRecord.from_dict`` refuses a
     record with a missing or mistyped field as ``SigningRefused`` instead
     of a ``KeyError``.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D10`); host code, so the
     change owes the ``empty`` removal run.

.. dec:: ADR-037 increment 3 as built: a further key approved on the page, guidelines signer revoke, doctor's signing rows
   :id: DEC_ADR_037_I3
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_HOME, COMP_DOMAINS_SIGNING, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CMD_GUIDELINES, COMP_CMD_SETUP, COMP_CORE_RULES

   Built as rulings 5 to 7 and :need:`DEC_ADR_037_D12` to
   :need:`DEC_ADR_037_D15` say. What the build settled:

   - **The value.** ``core/signing.Registration.from_dict`` refuses a
     registration missing a text field, with a ``created`` that is no whole
     number, or a ``nonce`` that is no non-empty string; one with no nonce
     reads, and its ``challenge()`` refuses. ``SigningHome.add_registration``
     files a 32-byte nonce; ``spend_nonce`` and ``spend`` share one ledger
     and one refusal ("... was spent already").
   - **The domain.** ``SignerApproval(pending, ledger, write).approve(
     pending_id, assertion, *, signers, revoked, now, today)`` checks, then
     verifies, spends and writes, in that order; ``ApprovalConflict`` (a
     ``SigningRefused``) is a state the terminal line still resolves (not
     approvable now, spent, or the writer refused), and the plain refusal a
     signature that does not hold. ``approval_refusal`` and ``approvers`` are
     the one judgement the page, the domain and ``doctor`` share.
     ``SignerEnrolment.add`` takes ``revoked``.
   - **The page.** ``SigningPage(desk, signers, clock, *, revoked, write,
     audit)``; with no writer it approves nothing and every registration is
     shown with its line only. An approval considers only the signers bound
     to the RP id it serves. An unreadable registration is not approvable,
     and an approval of one answers 400. The audit line is ``{event:
     "signer-approved", device, device_name, pending, name, key_id}``: the
     registration's id beside D12's fields. The signer's ``added`` is the
     Mac's local date.
   - **The CLI.** ``_oracle_signing_page(audit=None)`` composes the page
     with ``_signer_writer`` (``core/home.add_signer``) and, in ``oracle
     web``, the audit log's ``record``. ``signer revoke`` also says when the
     key is its name's last; ``signer list`` prints ``revoked  <key>  on
     <date>`` lines and ``--json`` carries ``revoked``. ``doctor``'s rows are
     ``_signing_rows``.
   - **The hook.** ``config.rulings_by_user``'s refusal of a ``signing``
     edit now names adding and revoking, and its fixes name ``signer add``,
     ``signer revoke`` and the page's Approve…; what it refuses is
     unchanged.
   - **Not checkable here.** Approving on a real second device with the
     first's Face ID; the suite signs with ``webauthn_fake``'s keys and
     drives the page's script against a fake credential API.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D10`); host code, so the
     change owes the ``empty`` removal run.

.. dec:: ADR-037 increment 4 as built: feature-architect and compliance-reviewer sign a blocking ruling and wait for it; the guide's Signed rulings page
   :id: DEC_ADR_037_I4
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_027_D22
   :affects: COMP_DATA_AGENTS

   Built as rulings :ref:`8 <adr-037-ruling-8>` and
   :ref:`9 <adr-037-ruling-9>` and D11's increment 4 row say. No code
   changes: the command's own wait (:need:`DEC_ADR_037_D1`) is what the
   agents run. What the rulings left open is settled here, each a *design
   reading* the user may overrule.

   - **Where.** ``feature-architect``'s "Propose, never waive" and
     ``compliance-reviewer``'s Phase 2 step on rules the user owns each gain
     the same block, "A blocking ruling, signed on the oracle page", and
     ``compliance-reviewer``'s Phase 3 bail list names it. The other two
     agents run no ruling command and are unchanged.
   - **When it applies.** The agent reads ``invariant guidelines signer
     list``. With ``no signer registered`` nothing changes: the line is
     proposed and the finding is ``[NEEDS-USER]``. With a signer, a ruling is
     *blocking* when it is a finding of an ``Owner: user`` rule, at a
     severity that blocks the landing, that the agent cannot fix in the
     code. Only the commands that confirm through ``_confirmed`` are run:
     ``guidelines except``, ``loosen``, ``retire``, ``plugins essential``
     and ``plugins approve``. ``guidelines baseline --record`` and a hand
     edit narrowing the plugins block are never the agent's, signed or not.
   - **``--by``** is the signer's name exactly as ``signer list`` prints it,
     since ``--by`` naming no registered signer is refused
     (:need:`DEC_ADR_037_D7`). Where ``signer list`` names more than one
     signer name (one name's several keys are one signer), which of them
     rules is not the agent's to choose: the line is proposed and the
     finding is ``[NEEDS-USER]``, as D7 refuses ``adopt`` with several
     signers. The ``--reason`` is the agent's, and the user
     reads it on the page before signing.
   - **``--json``, always.** The agent runs the command under ``--json``, so
     it takes the signed route even where its shell has a terminal, and
     never meets a ``[y/N]`` it could answer: an agent never answers a
     ruling's question.
   - **The oracle is told.** Before the first run the agent records
     ``invariant session report --outcome needs-user --note "waiting for
     the user's signature: <command> <rule or plug-in>"``. ``needs-user`` is
     the honest outcome: the session cannot go on without the user. It
     raises the stuck status on the page and notifies, and the chain waits
     on the live session with nothing paused (ADR-038 ruling 8). Once
     signed, ``--outcome working --note "signed: <record id>"`` clears it.
     ``working`` alone would hide that the user is owed a step.
   - **The one report a subagent makes** (ruling
     :ref:`10 <adr-037-ruling-10>`, the user's; amending
     :need:`DEC_ADR_027_D22`, whose "subagents never report" stands for
     every other case). D22 leaves stops to the parent because a subagent
     that stops returns to it; a subagent waiting on a signature neither
     stops nor returns, so the parent cannot speak for it, and only the
     waiting agent can say what it waits for. The parent's own reports are
     unchanged and, being later, take over.
   - **The wait and the rerun.** The shell call's timeout is set above
     ``signing.wait_minutes`` (10 by default, at most 120; the command's
     stderr line ``waiting for a signature: request <id> ... (up to N
     min)`` names it) where the host allows. A wait that ends unsigned (exit
     1, ``refused: "not signed yet"`` with the ``request``), or a call the
     host's timeout ends first, is followed by the same command, the same
     arguments and nothing it writes edited in between, until it is signed.
   - **Signed.** Exit 0 with ``signed: <record id>``: the agent renders the
     guidelines and carries the ruleset, its rendered pages and
     ``signed-rulings.jsonl`` as files of the change, named in its report.
   - **Refused.** Any other exit 1 (``refused: <why>``) or an exit 2 is
     handed back ``[NEEDS-USER]`` with the command's output, never rerun
     blindly.
   - **Declining.** The page offers no Decline: a ruling the user will not
     give is said to the session (in its window, or from the oracle page's
     session view), which ends the wait. The guide says so. *Amended by*
     :need:`DEC_ADR_037_D29` and :need:`DEC_ADR_037_D33` (rulings
     :ref:`25 <adr-037-ruling-25>` and :ref:`30 <adr-037-ruling-30>`): the
     page offers Decline… on a ruling's request, which ends the wait with
     ``refused: "declined"`` and the user's note; the agent acts on the
     note, or hands back ``[NEEDS-USER]`` quoting it.
   - **The guide.** ``docs/guide/signed-rulings.md``, in the guide's
     toctree and linked from ``oracle-web.md`` and ``agents.md``: register a
     passkey, add the signer, approve a further device, revoke, sign, what
     the agents do while waiting, and what to do on a timeout.
   - **Words.** Host-neutral: the templates name no host, no device kind
     beyond the oracle page, and no harness's tool names.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D10`); the agent sources
     are package data, host, so the change owes the ``empty`` removal run.

.. dec:: ADR-037 increment 5 as built: the pin judged by statement, applies_to and check; guidelines verdicts propose; the verdict card
   :id: DEC_ADR_037_I5
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_VERDICTS, COMP_CORE_RULES, COMP_CORE_GUIDELINES, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_PIPELINE, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CLI_SIGNED_VERDICTS, COMP_CLI_MAIN, COMP_DATA_AGENTS

   Built as rulings 11 to 14 and :need:`DEC_ADR_037_D16` to
   :need:`DEC_ADR_037_D20` say. What the build settled:

   - **The judgement.** ``core/verdicts.judged_alike`` compares
     ``statement``, ``applies_to``, ``exclude`` and ``check``;
     ``pinned_judgement`` is the one reading, ``judged_against`` and
     ``refused_on_pin`` its two askers. P1's refusal now says the change
     edits the rule's "statement, applies_to or check".
   - **The hook.** ``core/rules._turn_guidelines`` reads the pinned rules
     only when the tree's digest is not the pin, through ``_pinned_rules``
     (the merge base and its store), and fills ``TurnIndex.pin_refused`` and
     ``pin_problem``; ``core/guidelines._pin_line`` words it. A
     ``TurnIndex`` built with a ``pin`` and no ``pin_refused`` reads as
     unreadable pinned rules, the line printed before.
   - **The log.** ``VerdictPlan.tree`` and ``VerdictPlan.pin_judgements``;
     ``guidelines verdict``, ``verdicts submit`` and ``verdicts propose`` all
     log through ``PipelineDomain.record_verdicts(..., pin_judgements=)``.
   - **The request.** ``SigningRequest.kind`` (``ruling`` or ``verdicts``,
     written on every request since), ``SigningRequest.rules`` (a verdict
     request's rule ids, read from its plan), ``challenge(kept)``;
     ``core/signing.kept_digest`` and ``VerdictDecision``;
     ``SignedRecord.kept``, ``rejected`` and ``signed_digest()``, written
     only on a verdict request's record, so a ruling's record is unchanged.
   - **The signing home.** ``signing/rejections/<id>.json`` holds
     ``{rejected: {rule: note}, returned}``; ``reject``, ``rejections``,
     ``send_back`` and ``decision``; ``put_signature(kept=)`` keeps the kept
     set beside the assertion and refuses a request sent back.
   - **The flow.** ``domains/signing.VerdictSigning.confirm`` answers
     ``Decided`` (verified, unspent), ``Returned`` (its request spent as
     ``returned``) or ``Waiting``; ``commit`` raises ``PlanChanged`` (exit 2)
     before it spends. ``pick_signer`` is the module function both flows ask.
   - **The domain.** ``GuidelinesDomain.propose_verdicts`` answers a
     ``VerdictProposal`` (the plan, each verdict's ``read``, the payload and
     the shown lines); ``read`` is refused as ``shape`` (not 1 to 20 texts
     of at most 200 characters) or ``P6`` (a privacy finding);
     ``record_signed`` writes the kept records with one token and
     ``signed``; ``submit_verdicts`` and both share ``_verdict_session``.
   - **The CLI.** ``cli/signed_verdicts.propose``; ``cli/main`` gained
     ``_submission_file`` (shared with ``verdicts submit``),
     ``cmd_guidelines_verdicts_propose`` and the parser entry. The seams are
     ``cli/main``'s ``_signing_clock``, ``_signing_sleep`` and
     ``_signing_announce``.
   - **The page.** ``SigningPage.reject`` and ``send_back``; the view leaves
     out a request sent back; ``/api/signing/reject`` and
     ``/api/signing/return``. The card is ``verdictCard`` in the page's
     script; a rejected verdict uses the delete inset's colours
     (``inset deletes``), and after a rejection or a keep Sign waits for the
     next refresh's challenge (``ui.signing.stale``).
   - **The reviewer.** ``compliance-reviewer``'s Phase 2 step 4 and its
     report's ``SIGNED VERDICTS`` block; re-rendered into
     ``.claude/agents/`` with ``invariant agents install``.
   - **Not checkable here.** Rejecting and signing on a real phone with Face
     ID; the suite signs with ``webauthn_fake``'s keys and drives the page's
     script against a fake credential API.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D19`); host code, so the
     change owes the ``empty`` removal run.

.. dec:: ADR-037 increment 7 as built: an entry's model signed at or above the line, verified at every launch
   :id: DEC_ADR_037_I7
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_MODELLINE, COMP_CORE_HOME, COMP_CORE_QUEUE, COMP_DOMAINS_QUEUE, COMP_CLI_SIGNED_ENTRIES, COMP_CLI_MAIN, COMP_CMD_QUEUE, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_CHAINSTEP, COMP_CLI_SESSION_NEXT, COMP_DATA_AGENTS

   Built as rulings 16 to 24 and :need:`DEC_ADR_037_D22` to
   :need:`DEC_ADR_037_D28` say (IDEA_087). What the build settled:

   - **The line.** ``core/modelline.ModelLine(ladder, minimum)`` with
     ``rung``, ``needs_signature`` and ``why``; a minimum or a model is
     matched to the highest rung its text holds. ``core/home`` checks
     ``signing.minimum_model`` and ``signing.model_ladder`` (a rung twice
     is refused ignoring case) and answers them through
     ``minimum_model_of`` and ``model_ladder_of``, each stripped, ``None``
     unset. ``hosts/claude_code`` ships ``MODEL_LADDER`` and
     ``SIGNED_MINIMUM_MODEL``, which ``cli/main.host_model_line`` reads for
     ``host.kind: claude_code`` and answers ``((), None)`` for any other.
   - **The entry.** ``Entry.model`` and ``Entry.signed``; ``Queue.add``
     takes both; a stored model that is not one word of text is refused at
     read, naming the entry; ``signed`` is kept as written and judged only
     at the launch. ``core/queue.session_entry``, ``ENTRY_COMMANDS`` and
     ``signature_problem`` (a record carried by two entries holds for
     neither). The plan page's status cell reads ``queued, model <m>``,
     ``, signed`` when it carries one, and is unchanged for an entry naming
     no model, so no page goes stale.
   - **The gate.** ``domains/queue.EntryModels`` and ``LaunchModel``;
     ``QueueDomain(models=)``; ``add(model=, by=)`` checks before signing
     through ``_before_signing`` (one unlocked read: the held ref and a
     retry's failed entry, its brief, mode, model and waits carried over,
     the model vetted), asks ``_signature`` and writes in the locked add;
     the held-ref refusal is one helper, ``_refuse_held``, for both reads.
     ``set_model`` checks again under the lock that the entry is still
     queued with the ref and brief it signed. ``add_continuation`` asks the
     continuation's signature only when no continuation of the session is
     open, so a reused one keeps its own. ``launch_model`` answers none,
     with a note, for an entry naming a model when no port is injected or
     the line cannot be read, failing closed. A model is one word, at most
     ``MODEL_MAX`` (100) characters, not starting with ``-``.
   - **The CLI.** ``cli/signed_entries.CliEntryModels`` (its ``sign``
     reads the signers at each call, refuses with none, runs
     ``RulingSigning`` with ``signing.wait_minutes`` and a log held in hand,
     ``_Kept``, since the entry carries the record; ``NotSigned`` on a wait
     that ended unsigned) and ``refusal``; ``_queue_of`` injects it into
     every ``QueueDomain`` the CLI builds, the chain's and the hand-over's
     included. ``queue add --model --by``, ``queue model ID (MODEL |
     --clear) --by`` (``cmd_queue_model``), and ``queue list``'s ``(model
     <m>, signed by <name>)`` (``_model_words``). ``_entry_model(root,
     entry)`` asks ``launch_model`` and, for a note, tells the user through
     the oracle's notifier (``_entry_model_said``, on stderr when the
     notice fails); the chain hands' ``start`` and the resumer pass the
     answer as the window's model.
   - **The launch.** ``ChainHands.start(key, label, prompt, entry)`` and
     ``resume(key, cwd, host, label, line, entry)``; ``_Reopen.entry``;
     ``HandOverParts.start`` the same, the hand-over's launch passing its
     candidate's entry. The suite's hands take the new argument.
   - **The agents.** ``feature-architect``'s parent instruction (D27),
     re-rendered into ``.claude/agents/`` with ``invariant agents install``
     run on this tree; its model and effort lines are unchanged.
   - **Not checkable here.** Signing on a real phone; the suite signs with
     ``webauthn_fake``'s keys from the sleep seam, as increments 1 to 5 do.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D28`); host code, so the
     change owes the ``empty`` removal run.

.. dec:: ADR-037 increment 8 as built: a ruling's request declined on the page, answered declined by every waiting command
   :id: DEC_ADR_037_I8
   :status: accepted
   :part_of: DEC_ADR_037
   :affects: COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_DOMAINS_SIGNING, COMP_DOMAINS_QUEUE, COMP_ORACLE_SIGNING, COMP_ORACLE_WEB, COMP_ORACLE_WEBPAGE, COMP_ORACLE_PANEL, COMP_CLI_MAIN, COMP_CLI_SIGNED_ENTRIES, COMP_CLI_SESSION_NEXT, COMP_DATA_AGENTS

   Built as rulings 25 to 31 and :need:`DEC_ADR_037_D29` to
   :need:`DEC_ADR_037_D34` say (IDEA_084). What the build settled:

   - **The value and the refusal.** ``core/signing.Decline(at, note)``
     reads a stored note that is not non-empty text as ``None``;
     ``SigningDeclined(request, note)`` says "declined on the oracle
     page[: <note>]", and its ``note`` is ``None`` for an empty one.
   - **The signing home.** ``SigningHome.decline(request_id, note, *, at)``
     checks, under the lock and in this order, the request, its kind, its
     ``spent``, its signature, its expiry and an earlier decline;
     ``declined`` reads ``declines/<id>.json``; ``put_signature`` refuses a
     declined request after its sent-back check; ``open_requests`` leaves a
     declined one out.
   - **The flow.** ``RulingSigning.confirm`` asks ``declined`` for a found
     request that has not expired before anything else, and again after
     each signature read in the wait. ``VerdictSigning`` is unchanged.
   - **The page.** ``SigningPage.decline(sent, device=None)`` reads the note
     (``None``, blank or absent is none; not text, or over ``MAX_NOTE``
     once trimmed, is 400), asks the store (its refusal is 409) and audits
     through ``_record``, which ``_audit`` now shares, so a failed audit
     line undoes nothing for either. ``sign`` answers 409 for a declined
     request before it verifies. The card's script keeps the field's text
     in ``ui.signing.declining`` and the declined ids in
     ``ui.signing.declined``, so a declined card offers nothing more until
     the refresh drops it; a blank note posts ``note: null``.
   - **The CLI.** ``cli/main.declined_document`` is the one ``--json``
     shape, used by ``_signed`` and ``cli/signed_entries.refusal``;
     ``CliEntryModels.sign`` raises ``SigningDeclined``.
   - **The continuation.** ``QueueDomain.add_continuation`` catches
     ``SigningDeclined`` around the signature only; its reason and ``told``
     line read "<model> was declined on the oracle page[: <note>]; it runs
     on the default model". ``CliHandOverHands.claim`` passes each ``told``
     line, prefixed with the entry and the ref, to ``_notice``, which
     ``tell`` now shares.
   - **The agents.** ``feature-architect``'s and ``compliance-reviewer``'s
     blocking-ruling block gains step 7, Declined, and step 6 and step 4
     exclude it; re-rendered into ``.claude/agents/`` with ``invariant
     agents install`` run on this tree; their model and effort lines are
     unchanged. ``tests/test_agent_rendering.py`` declares the rewrites as
     ``ADR_037_I8``.
   - **Not checkable here.** Declining on a real phone; the suite declines
     from the sleep seam and drives the page's script against fakes.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D34`); host code, so the
     change owes the ``empty`` removal run.

.. dec:: BUG_175: a passkey's credential call is the tap's first deed; the name is typed in an inline field and the creation options are fetched before the tap
   :id: DEC_ADR_037_B175
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D9, DEC_ADR_037_I1
   :affects: COMP_ORACLE_WEBPAGE, COMP_ORACLE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_ORACLE_PANEL

   BUG_175. Register… asked for the name in the browser's modal prompt,
   then awaited the fetch of the creation options and its body, and only
   then called ``navigator.credentials.create``. WebKit opens the passkey
   sheet only for a credential call made inside the tap's transient user
   activation, which the prompt and the round trip spent, so on an iPhone
   no sheet appeared, and the reason landed only in the passkey row's small
   line.

   *The design pass's readings*, each the fix's:

   - **The rule.** A tap handler on the page reaches its
     ``navigator.credentials`` call with no ``await``, no ``.then`` and no
     modal prompt, confirm or alert before it; anything it needs is in hand
     before the tap. Sign… already obeyed it (the request's challenge is in
     the view) and keeps it.
   - **The name** is typed in an inline field in the Signatures section,
     beside the Register… pill, never in a modal prompt. While it has focus
     a refresh does not redraw the overview, as an "Other" answer's field.
   - **The options before the tap.** The page fetches ``GET
     /api/signing/register`` when the field takes focus or a name is typed,
     and on a refresh once the options it holds could not outlast the
     passkey sheet: they carry the challenge's life (``seconds``,
     ``CHALLENGE_SECONDS``), the sheet's timeout is 2 minutes, and options
     are held only while 30 seconds more remain. A tap takes them once and
     drops them, so every attempt has its own challenge; with no name or no
     fresh options it says so under the field and creates nothing. Two taps
     (one to fetch, one to create) were the alternative; prefetching keeps
     Register… one tap.
   - **The challenges.** A challenge is single use and stays until it is
     taken or expires; one an attempt left behind (a cancelled sheet, a
     page closed with a name typed) is never taken. ``SigningHome.
     issue_challenge`` drops every expired challenge before it keeps the
     new one, so ``signing/challenges/`` holds only the live few however
     often the page prefetches. Verification is unchanged: the challenge is
     taken at the POST, as before.
   - **A failure is prominent.** A registration's failure and a signature's
     are each shown as a problem-coloured inset with ``role=alert`` (the
     delete inset's colours), with the reason: the browser error's name and
     message, or the Mac's refusal. The passkey row's line no longer carries
     an error. New words: ``signing_name`` (the field's label, replacing
     ``signing_name_prompt``), ``signing_name_needed``,
     ``signing_preparing`` and ``signing_register_failed``.
   - **Not checkable here.** Real WebKit behaviour; the suite proves the
     rule statically and drives the script against a fake credential API
     that records whether it was called within the tap. The iPhone leg is
     the item's residue.

.. dec:: The Signatures section names the registered signers
   :id: DEC_ADR_037_S1
   :status: accepted
   :part_of: DEC_ADR_037
   :amends: DEC_ADR_037_D9
   :affects: COMP_ORACLE_WEBPAGE, COMP_ORACLE_SIGNING, COMP_ORACLE_PANEL

   User ask 2026-12-02. After ``invariant guidelines signer add`` the
   pending registration's line left the page and nothing took its place:
   the passkey row still read "Register a passkey to sign rulings from
   here.", as if no key were registered, which invites a second
   registration. ``SigningPage.view`` already counted the signers; the page
   ignored the count.

   - **The view** carries ``registered``: each signer's name and the date
     it was added, in the user config's order. Never the key, its id or
     its RP id: the page has no use for them, and a key id is an
     ``allowCredentials`` entry only inside a request.
   - **The passkey row's line**, when signing is offered, the browser can
     use passkeys and no tap is in flight, reads ``signing_registered``
     ("Signs as {names}. Register… adds another device.") with each signer
     as "name (added date)"; with none it keeps ``signing_passkey_line``.
     Register… stays, since increment 3 approves a further device's key.


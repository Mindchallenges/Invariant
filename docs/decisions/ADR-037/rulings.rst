ADR-037: Rulings
================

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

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
interrupting the session.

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
   request is filed.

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
     session view), which ends the wait. The guide says so.
   - **The guide.** ``docs/guide/signed-rulings.md``, in the guide's
     toctree and linked from ``oracle-web.md`` and ``agents.md``: register a
     passkey, add the signer, approve a further device, revoke, sign, what
     the agents do while waiting, and what to do on a timeout.
   - **Words.** Host-neutral: the templates name no host, no device kind
     beyond the oracle page, and no harness's tool names.
   - **Plug-in.** None added (:need:`DEC_ADR_037_D10`); the agent sources
     are package data, host, so the change owes the ``empty`` removal run.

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


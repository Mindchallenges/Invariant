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

Decisions
---------

- :need:`D1 <DEC_ADR_037_D1>`: Ruling 1: with no terminal and a signer registered, a ruling command files a signing request, pushes it, waits for the signature and continues
- :need:`D2 <DEC_ADR_037_D2>`: Ruling 2: the page files a pending registration; the user adds the signer once at a terminal with guidelines signer add
- :need:`D3 <DEC_ADR_037_D3>`: Ruling 3: cryptography is a core dependency, and every cryptographic step is its own
- :need:`D4 <DEC_ADR_037_D4>`: Ruling 4: the signed record is appended to signed-rulings.jsonl beside the ruleset, and the ruled entry names it as signed
- :need:`D5 <DEC_ADR_037_D5>`: The signed record: a digest over the planned confirmation, a challenge over the digest, a one-use nonce, its time and the signer
- :need:`D6 <DEC_ADR_037_D6>`: Owners: core/signing verifies, core/signingstore keeps, domains/signing runs the flow, oracle/signing serves the page, the CLI composes
- :need:`D7 <DEC_ADR_037_D7>`: Who signs: the signer the command names with --by, else the only signer
- :need:`D8 <DEC_ADR_037_D8>`: Where the signing state lives: <invariant home>/signing/, owner-only, machine-wide
- :need:`D9 <DEC_ADR_037_D9>`: The page: a Signatures section with Register and Sign, WebAuthn with user verification required, the attestation statement not checked
- :need:`D10 <DEC_ADR_037_D10>`: Plug-in: the code is host; guidelines signer sits in the guidelines group, so no map entry is added
- :need:`D11 <DEC_ADR_037_D11>`: Later increments: re-verification at the landing, more keys and revocation, the agents wait
- :need:`D12 <DEC_ADR_037_D12>`: Ruling 5: a further device's key is approved on the page by a signature from a key already registered under the same name
- :need:`D13 <DEC_ADR_037_D13>`: Ruling 7: guidelines signer revoke removes a key at a terminal and remembers it, and a revoked key verifies nothing
- :need:`D14 <DEC_ADR_037_D14>`: Doctor's signers and signing requests rows: informational, warning only while the user owes a step or the state cannot be read
- :need:`D15 <DEC_ADR_037_D15>`: The page: Approve… on a pending registration a registered key of its name can approve, one more route, the same guards
- :need:`D16 <DEC_ADR_037_D16>`: Ruling 11: a rule whose statement, applies_to and check the pin holds unchanged is judged against the pin, by one judgement the verdict check and the turn hook share
- :need:`D17 <DEC_ADR_037_D17>`: Rulings 12 to 14: guidelines verdicts propose files every verdict as one signing request, waits, and records the verdicts the owner kept, each carrying signed
- :need:`D18 <DEC_ADR_037_D18>`: The page: one card per verdict request, a Reject… with a note on each verdict, one Sign for the kept ones, Send back when none is kept; a rejection takes no passkey
- :need:`D19 <DEC_ADR_037_D19>`: Owners of increment 5: the verdict request is a second flow in domains/signing, composed by a new cli/signed_verdicts
- :need:`D20 <DEC_ADR_037_D20>`: Rulings 13 and 14: compliance-reviewer files its verdicts for signing, waits, and reworks what the owner returned
- :need:`D21 <DEC_ADR_037_D21>`: Ruling 15: a review agent records its verdicts with verdicts submit and proceeds; it files a signing request only for a command it cannot run itself
- :need:`D22 <DEC_ADR_037_D22>`: Rulings 18, 21 and 22: the model line is the signing block's minimum_model and model_ladder, null for the host adapter's, judged by ModelLine and failing closed
- :need:`D23 <DEC_ADR_037_D23>`: Rulings 16, 17 and 19: queue add --model files a signing request for an entry at or above the line, waits, and writes the entry with its model and the signed record
- :need:`D24 <DEC_ADR_037_D24>`: Ruling 20: queue model switches a queued entry's model, signed at or above the line, plainly below it or to none
- :need:`D25 <DEC_ADR_037_D25>`: Ruling 23: a copy is signed on its own: a retry takes the failed entry's model and its own signature, a continuation files its own request and waits, and the chain's own entries carry no model
- :need:`D26 <DEC_ADR_037_D26>`: Every window launched for an entry runs on the entry's model, verified at the launch: the person's choice, else the entry's model, else host.window_model
- :need:`D27 <DEC_ADR_037_D27>`: Ruling 24: feature-architect's parent instruction dispatches it on the signed entry's model, over host.tier_map; the engine is unchanged
- :need:`D28 <DEC_ADR_037_D28>`: Owners of increment 7: ModelLine is a new core value, the queue domain owns the gate behind its EntryModels port, cli/signed_entries is its adapter
- :need:`D29 <DEC_ADR_037_D29>`: Rulings 25, 26 and 29: a ruling's request is declined in the signing home, unsigned and unspent, and answers declined to the same plan until it expires
- :need:`D30 <DEC_ADR_037_D30>`: Rulings 25 to 27: the page's Decline… on a ruling's card, an optional note, POST /api/signing/decline, audited as signing-declined
- :need:`D31 <DEC_ADR_037_D31>`: Rulings 27 and 28: a declined command exits 1 with refused "declined" and the note, writing nothing
- :need:`D32 <DEC_ADR_037_D32>`: Ruling 31: a declined model writes nothing on it; a declined continuation is queued on the default model, its reason saying so, and the hand-over goes ahead
- :need:`D33 <DEC_ADR_037_D33>`: Ruling 30: feature-architect and compliance-reviewer act on a decline's note, file only a changed request, and hand back NEEDS-USER when they cannot
- :need:`D34 <DEC_ADR_037_D34>`: Owners of increment 8: the decline is the signing home's, the flow's third outcome, a route on the page's Facade, a refusal the queue's domain reads
- :need:`I1 <DEC_ADR_037_I1>`: ADR-037 increment 1 as built: the signing core, the signing home, the flow behind _confirmed, guidelines signer, the page's Signatures section
- :need:`I2 <DEC_ADR_037_I2>`: ADR-037 increment 2 as built: the landing re-verifies each signed ruling the change adds, and the hook guards the signers and the log
- :need:`I3 <DEC_ADR_037_I3>`: ADR-037 increment 3 as built: a further key approved on the page, guidelines signer revoke, doctor's signing rows
- :need:`I4 <DEC_ADR_037_I4>`: ADR-037 increment 4 as built: feature-architect and compliance-reviewer sign a blocking ruling and wait for it; the guide's Signed rulings page
- :need:`I5 <DEC_ADR_037_I5>`: ADR-037 increment 5 as built: the pin judged by statement, applies_to and check; guidelines verdicts propose; the verdict card
- :need:`I7 <DEC_ADR_037_I7>`: ADR-037 increment 7 as built: an entry's model signed at or above the line, verified at every launch
- :need:`I8 <DEC_ADR_037_I8>`: ADR-037 increment 8 as built: a ruling's request declined on the page, answered declined by every waiting command
- :need:`B175 <DEC_ADR_037_B175>`: BUG_175: a passkey's credential call is the tap's first deed; the name is typed in an inline field and the creation options are fetched before the tap
- :need:`S1 <DEC_ADR_037_S1>`: The Signatures section names the registered signers

.. toctree::
   :maxdepth: 1

   ADR-037/context
   ADR-037/rulings
   ADR-037/D1
   ADR-037/D14
   ADR-037/D23
   ADR-037/D34
   ADR-037/B175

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

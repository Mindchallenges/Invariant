ADR-037: Context and Consequences
=================================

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

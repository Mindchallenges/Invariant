Remove a passkey from the app
=============================

.. func:: Remove a passkey from the app
   :id: FUNC_REMOVE_A_PASSKEY_FROM_THE_APP
   :uses: COMP_ORACLE_SIGNERKEYS, COMP_ORACLE_SIGNEDRUNS, COMP_CLI_SIGNER_REMOVAL, COMP_ORACLE_SIGNING
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I13B

   A lost device's passkey is taken away from any other device that can sign, and signs nothing from
   then on.

From start to end
-----------------

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant K as The Mac: who can sign
       participant R as The command: guidelines signer revoke --to
       participant H as The signing home
       U->>P: Remove
       P->>K: POST /signing/signers/remove
       K->>R: begun, told its run's number
       R->>H: a request only the passkeys that stay can sign
       loop until it asks
           P->>K: GET /signing/signers/removal
       end
       U->>P: Sign and remove, with another passkey
       P->>K: POST /signing/signers/removal/sign
       K->>H: the signature, checked and kept
       R->>H: reads it, checks it again and spends it
       R->>R: the record in this Mac's log, the key among the revoked
       P->>K: GET /signing/signers/removal
       K-->>P: done

1. **Who has to sign.** A passkey of the same name that stays, else one of another name; never the one that
   goes. The request names only those that stay, so its own signature would not hold.
2. **Nobody is notified:** whoever asked is looking at it, and it has no card.
3. **What it signed before stays signed.** A signature is held to the day its key was taken away.

When it goes wrong
------------------

- **It is the last passkey** that can sign on this page. It is refused before anything begins: without one nothing
  could be signed. Technical details have the line for the Mac.
- **"Go back", or nobody signs** within three minutes: the request is declined, the command ends, nothing is written.
- **The user's file holds comments,** which writing it anew would drop. It is refused before anybody is asked.
- **Another change from this device is not over:** it says so, and the removal can be begun after it.
- **The device whose passkey went** stays paired. It can look, and it signs nothing.

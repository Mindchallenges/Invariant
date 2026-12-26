Sign-offs, and who can sign
===========================

The engine's half of the plug-in ``oracle-signing`` (:need:`DEC_ADR_045_I13`,
:need:`DEC_ADR_045_I13B`): what an agent asks the user to allow, in the app's words, and which
passkeys may answer. How the pieces play together when one is removed is
:doc:`/architecture/functions/signing/remove-a-passkey-from-the-app`.

.. comp:: ``oracle/signoffs``
   :id: COMP_ORACLE_SIGNOFFS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNOFFWORDS, COMP_ORACLE_SIGNERKEYS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS, COMP_ORACLE_READS, COMP_CORE_SIGNING

   **Owns:** the feature's entry: its routes below ``/signing``, its two screens (``signoff`` and
   ``signers``) and its cards. A request is answered whole: how it stands (open, signed, declined, or
   ended with no answer), what the passkey is asked where this page can ask it, the line for the Mac
   where it cannot, the other ways through, and what became of it. ``SignDesk`` is what it needs of the
   page's signing, an Adapter's port (``patterns.rst#gof.adapter``) that the CLI fills with
   ``oracle/signing.SigningPage``. A yes, a no and another way go through that desk, which checks each.
   After a signature it notes which device gave it.

   **Never does:** check a signature, write a ruling, or import today's page.

.. comp:: ``oracle/signoffwords``
   :id: COMP_ORACLE_SIGNOFFWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT, COMP_ORACLE_READS, COMP_CORE_SIGNING, COMP_CORE_PLAINWORDS

   **Owns:** what is asked, in plain words, from the signed plan. One table by what a ruling does and one
   by the plan's command, each entry with the card's words, the title and the rows of "What you sign". A
   command neither table knows has no rows, so the app shows the exact lines opened; so has whatever
   nobody can name. What a task works with is a model, an effort or both, and a signature for a task that others are
   joined into is for all of them, so each is named (:need:`DEC_ADR_045_I18B`). A rule made to hold again, new words that are the user's own, places that are
   taken out of a rule, and one more trusted device each have their entry (:need:`DEC_ADR_045_I19B`). A new task's row has its route and its place too (:need:`DEC_ADR_045_I26C`). The ways it offers beside the one asked for are made by ``oracle/waywords``, which it is lent.

   **Never does:** name what is asked from the ways beside the plan; read a fact out of a printed line; put
   an id into a sentence.

.. comp:: ``oracle/signerkeys``
   :id: COMP_ORACLE_SIGNERKEYS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SIGNEDRUNS, COMP_CORE_SIGNING

   **Owns:** who can sign: the passkeys with the devices known to hold each, what waits for a yes,
   whether this device can make one, making and filing one, the yes and "It is not mine", and removing
   one. ``KeyDesk`` is the part of the page's signing it asks, and ``KeyBook`` what remembers which
   device has which passkey; both are Adapters' ports (``patterns.rst#gof.adapter``). A removal is one signed run (``oracle/signedruns``) of the command that removes a passkey, asked
   of a passkey that stays; the last one is refused.

   **Never does:** write the user's file; name a key outside Technical details.

How it works
------------

.. mermaid::

   flowchart LR
       APP["plugins/signing"]:::component -- "/api/v1/signing" --> SO["oracle/signoffs"]:::component
       SO --> SW["oracle/signoffwords"]:::component
       SO --> SK["oracle/signerkeys"]:::component
       SK --> RUNS["oracle/signedruns"]:::component
       SO -- "SignDesk" --> SP["oracle/signing: SigningPage"]:::component
       SK -- "KeyDesk" --> SP
       SK -- "KeyBook" --> DEV["oracle/devices"]:::component
       CLI["cli/main, cli/signoff_wiring"]:::component -. "hands in the desk, the devices, the runs" .-> SO

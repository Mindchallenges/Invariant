Signing, wired
==============

What the command line puts together for the app's sign-offs, beside ``cli/main``, which hands both
what they need.

.. comp:: ``cli/signoff_wiring``
   :id: COMP_CLI_SIGNOFF_WIRING
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_SIGNING, COMP_ORACLE_DEEDWORDS, COMP_CORE_IDENTITY

   **Owns:** the feature ``oracle-signing`` put together: the page's ``SigningPage`` as its desk, the
   paired devices as what remembers their passkeys, the runs that remove one, and "It is not mine", which
   drops a waiting passkey and writes ``signer-refused`` into the audit. A request of one of its own runs
   has no card, and neither has one of the settings': both are asked. How a command is told a
   project it is not typed in: the name it is registered under, found by its repository's identity.

   **Never does:** import the feature's module: ``cli/main``, the composition root, hands it over.

.. comp:: ``cli/signer_removal``
   :id: COMP_CLI_SIGNER_REMOVAL
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_SIGNING, COMP_CORE_HOME, COMP_CORE_SIGNINGSTORE, COMP_CLI_SETTING_WIRING

   **Owns:** a passkey removed on the word of another one (:need:`DEC_ADR_045_I19`): refused where the
   user's file cannot be written or no passkey stays that could sign; the request, which only the
   passkeys that stay can sign; the record in this Mac's own log of signed rulings; the key moved to the
   revoked ones. It is ``guidelines signer revoke`` with ``--to``, which the app begins too.

   **Never does:** ask at a terminal: that command does, without ``--to``.

How it works
------------

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> REM
       MAIN --> WIRE["cli/signoff_wiring"]:::component
       WIRE --> RUNS["oracle/signedruns"]:::component
       RUNS -. "starts the command, waits, declines" .-> REM["cli/signer_removal"]:::component
       REM --> FLOW["domains/signing: RulingSigning"]:::component
       REM --> HOME["core/home: the user's file"]:::component

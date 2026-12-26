``oracle/devices``
==================

.. comp:: ``oracle/devices``
   :id: COMP_ORACLE_DEVICES
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_008_D3, DEC_ADR_045_I19B

   **Owns:** ``web/devices.json``: one-time pairing codes and paired devices' token
   hashes; issue, redeem, verify, list, revoke. With a device it keeps the ids of the passkeys it
   made or signed with, and when it signed last, so that who can sign goes by the devices'
   names (:need:`DEC_ADR_045_I13B`); when it was last here, written every ten minutes at most; and the id of the code it
   used, by which a code is ended early or said to be used. A device that was given no name goes by what its browser says
   it is, with a number for a second one (:need:`DEC_ADR_045_I19B`)

   **Never does:** Store a token or code in the clear; allow anything by what a browser says it is; let a device in when the
   file cannot be read

``oracle/devices``
==================

.. comp:: ``oracle/devices``
   :id: COMP_ORACLE_DEVICES
   :part_of: SUB_ORACLE

   **Owns:** ``web/devices.json``: one-time pairing codes and paired devices' token
   hashes; issue, redeem, verify, list, revoke. With a device it keeps the ids of the passkeys it
   made or signed with, and when it signed last, so that who can sign goes by the devices'
   names (:need:`DEC_ADR_045_I13B`)

   **Never does:** Store a token or code in the clear; let a device in when the
   file cannot be read

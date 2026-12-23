``oracle/devices``
==================

.. comp:: ``oracle/devices``
   :id: COMP_ORACLE_DEVICES
   :part_of: SUB_ORACLE

   **Owns:** ``web/devices.json``: one-time pairing codes and paired devices' token
   hashes; issue, redeem, verify, list, revoke

   **Never does:** Store a token or code in the clear; let a device in when the
   file cannot be read

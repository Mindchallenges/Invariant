``oracle/phonerules``
=====================

.. comp:: ``oracle/phonerules``
   :id: COMP_ORACLE_PHONERULES
   :part_of: SUB_ORACLE

   **Owns:** ``web/phone-rules.json``, every "always allow" given from a phone
   (ADR-029 ruling 12, :need:`DEC_ADR_029_D54`): add an entry for the rule an
   always's receipt found, list them, remove one through an injected
   ``remove_rule`` and drop its entry, a device's entries for ``revoke``, and
   the page's removal nonce

   **Never does:** Import ``hosts/``; edit a Claude settings file itself;
   list a rule added at the Mac; put a rule's text in the audit log

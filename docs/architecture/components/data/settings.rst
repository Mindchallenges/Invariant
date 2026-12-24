``data/settings/catalogue.yaml``
================================

.. comp:: ``data/settings``
   :id: COMP_DATA_SETTINGS
   :part_of: SUB_SHIPPED_DATA

   **Owns:** every setting, described once (:need:`DEC_ADR_045_D5`, :need:`DEC_ADR_045_D8`,
   :need:`DEC_ADR_045_I16`): its name and one sentence in plain words, its group on the
   Settings screen, the shape of its value and the words of its choices, which way is looser,
   its lock, and, where a change is dangerous, the sentence that warns. The head of the file
   says what an entry may hold; ``core/settings_catalogue`` loads and checks it, and a test
   walks every key the configuration accepts and names one without an entry.

   **Never does:** lower a lock without a ruling of the user's.

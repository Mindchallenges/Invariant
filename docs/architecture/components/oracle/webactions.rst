``oracle/webactions``
=====================

.. comp:: ``oracle/webactions``
   :id: COMP_ORACLE_WEBACTIONS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_PANEL, COMP_ORACLE_SHEETS, COMP_ORACLE_ACTIONS, COMP_ORACLE_ATTACH, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_CLOSEHOST, COMP_ORACLE_DEVICES, COMP_ORACLE_HOME, COMP_ORACLE_RECOMMEND, COMP_ORACLE_REVIEWACTIONS, COMP_ORACLE_REVIEWS, COMP_ORACLE_SCAN, COMP_ORACLE_STARTSESSION, COMP_CORE_ERRORS

   **Owns:** The page's confirm-first actions over ``actions``: the confirm view, the
   single-use nonce bound to device and row, the action re-derived from a fresh
   scan of the project its key is of (``fresh``, asked with that key: :need:`DEC_ADR_050_I5`), one at a time per row, its polled result, and the audit log
   ``web/actions.log``, which calls whoever it is handed after each line, written or not
   (``told``, :need:`DEC_ADR_050_D4`). Since ADR-027 increment 3, a chain action on the same
   path: named by its chain key, derived by ``chainview`` from a fresh read
   through the injected ``ChainReader``, one per project at a time. A start's
   nonce binds the model and the effort level its confirm showed
   (:need:`DEC_ADR_030_D6`, :need:`DEC_ADR_039_I1`). Since ADR-040 increment
   4 (:need:`DEC_ADR_040_I4`), an overturn on the same path: named by its
   key with the note the confirm carries, derived by ``reviewactions`` from
   the landing read again through the ``Reviews`` port the CLI injects, the
   note bound into the nonce with the step, one per landing at a time.
   A keyed action, a chain action's, an overturn's or, since ADR-042
   increment 5 (:need:`DEC_ADR_042_I5`), an Open in Terminal's, is found in
   one table of key parsers and their confirm and act (``_keyed``), and every
   confirmed step runs through one reserve, audit and spawn (``_launch``).
   Open in Terminal's step is derived by ``attach`` from the fresh read
   alone, and its job is keyed by its row

   An action of ``oracle/deeds`` runs through the same confirm, nonce, reserve and
   audit as the chain's: it may take the user's note, bound into the nonce with
   its step, and a job says which action it runs (:need:`DEC_ADR_045_I7`)

   What a step's sheet says is the ``Wording``'s it is asked with, a Strategy (``patterns.rst#gof.strategy``): ``TODAY``
   from ``panel``, and the app's from ``oracle/stepwords`` (:need:`DEC_ADR_045_I14B`), a finding
   sent back too (``sent_back``, :need:`DEC_ADR_045_I26B`). It is lent the scan for private text for that one's note

   **Never does:** Run an ``argv``, ``cwd`` or environment a client sent; add a
   refusal of its own; answer a prompt

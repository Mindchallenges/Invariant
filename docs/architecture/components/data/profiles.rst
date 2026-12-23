``data/profiles``
=================

.. comp:: ``data/profiles``
   :id: COMP_DATA_PROFILES
   :part_of: SUB_SHIPPED_DATA

   **Owns:** the enforcement profiles, each rule's level by name, which
   ``core/rules`` merges with a manifest's ``enforcement.rules``;
   ``agents.judge_agent_ran`` blocks in ``standard`` and ``strict`` and
   warns in ``loose`` (:need:`DEC_ADR_040_D6`), and so do ``build.passes``
   and ``lint.clean`` (:need:`DEC_ADR_041_I1`, :need:`DEC_ADR_041_I2`).

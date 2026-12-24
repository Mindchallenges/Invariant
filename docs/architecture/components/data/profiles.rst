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
   ``session.heavy_run_in_turn`` blocks in all three
   (:need:`DEC_ADR_046_D18`): the machine is every project's.
   ``session.tested_as_landed`` (:need:`DEC_ADR_046_D17`) has the levels of
   ``test.all_pass``, whose question it asks again: it warns in ``loose``.
   ``session.shared_file_asked``, ``session.patches_settled`` and ``session.parts_declared``
   (:need:`DEC_ADR_046_I7`) block in all three: they guard another task's work, and apply only while
   the user has a batch on.
   ``session.no_window_close``, ``questions.filed`` and ``questions.settled``
   block in all three: which window is given up, and what an agent asked, are
   the user's (:need:`DEC_ADR_045_I7`, :need:`DEC_ADR_045_I8`). So does
   ``config.changes_signed``: no level loosens it (:need:`DEC_ADR_045_I17`).

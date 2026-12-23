``oracle/actions``
==================

.. comp:: ``oracle/actions``
   :id: COMP_ORACLE_ACTIONS
   :part_of: SUB_ORACLE

   **Owns:** A recommendation as a confirmable ``Step``, the exact lines the confirm
   modal shows, the refusals (a waiting row, a non-``invariant`` argv, a
   missing cwd), and the dispatch of a confirmed step to an injected runner or
   terminal launcher; ``run_subprocess``, the real runner

   **Never does:** Import ``hosts/``; run a step nobody confirmed; answer a
   prompt

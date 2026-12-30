What a feature puts on the first screen
=======================================

.. comp:: ``oracle/slots``
   :id: COMP_ORACLE_SLOTS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_READS, COMP_ORACLE_ROUTES, COMP_ORACLE_CONTRACT

   **Owns:** ``Contribution``, what one feature hands the host: its routes and, where it has
   them, its cards, its counts, its actions on a stop (:need:`DEC_ADR_045_I5`), its steps on a task's screen, each
   with what it does (:need:`DEC_ADR_045_I14B`), the names of its
   own ``screens`` (:need:`DEC_ADR_045_I13`) and what it does in the background while the page is
   served (``Background``: ``start`` and ``close``, :need:`DEC_ADR_045_I4B`; ``close`` asks it to
   end and waits some seconds at most, so the work may still be ending when it comes back). One list
   is made of all of them: ``PLACES`` is a table from a card's kind to where it stands and
   whether alike ones fold past three over all projects; ``arranged`` leaves out a card that neither acts nor
   says where to, keeps one card a session, orders them with the longest wait first, and
   folds. A feature can be left out, so an action or a count that opens a screen no feature here
   has is left out too, and a card keeps its place without its button and says where to act. ``there`` answers
   whether a screen is one of theirs, ``leads`` whether what a tap opens is there, and ``conversation`` how one is opened: on its own screen, whichever
   features there are, so nothing leads to today's page (:need:`DEC_ADR_045_I26B`).
   ``while_going`` leaves out of a sentence that nothing happens before the user acts, where work the agent left goes on
   (:need:`DEC_ADR_045_I15B`).
   ``meanwhile`` is what the other tasks of a project do while one asks or is lost, in one
   place for every feature that says it: nothing starts, they go on, or, beside one that runs alone in
   a batch, those that need none of its files do not wait for it (:need:`DEC_ADR_046_I8`).

   **Never does:** tell a card apart by anything but its kind.

Which feature has which count: the landings are ``oracle-reviews``' (:need:`COMP_ORACLE_INSPECTIONS`), the leftovers ``oracle-sessions``' (:need:`COMP_ORACLE_LEFTOVERS`) and the week's figure
``oracle-queues``' (:need:`COMP_ORACLE_LINECARDS`). What waits on a task has its card from :need:`COMP_ORACLE_TASKCARDS`, and what is the Mac's own from :need:`COMP_ORACLE_HOSTCARDS`.

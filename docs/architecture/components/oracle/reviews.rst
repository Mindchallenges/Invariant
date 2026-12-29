``oracle/reviews``
==================

.. comp:: ``oracle/reviews``
   :id: COMP_ORACLE_REVIEWS
   :part_of: SUB_ORACLE

   **Owns:** the Recent reviews feed's read (ADR-040 D8,
   :need:`DEC_ADR_040_I3`): ``Reviews``, the read-only port the page reads
   landings through (``read``, ``verdicts``); ``ReviewReader``, its
   implementation over each registered project's state root through an
   ``InertStore``: the sessions whose history reached ``merged`` inside the
   project's ``oracle.reviews.days``, each with every pipeline's verdicts and
   its landed commit; and ``verdict_view``, one verdict as the landing's
   screen shows it. ``Reviews`` is a port of the Repository
   pattern (``patterns.rst#enterprise.repository``), implemented by
   ``ReviewReader`` and injected by the CLI, the composition root

   ``OnceALook``, a Proxy (``patterns.rst#gof.proxy``) that reads the landings once for each document it is
   given, since a read of the machine and the screen made with it ask for them three times (:need:`DEC_ADR_050_I1`)

   What it reads is as old as the read it is for (:need:`DEC_ADR_050_D3`): a project's settings and its queue each time, its ruleset through
   :need:`COMP_ORACLE_KEPTRULES`, and a landing's two records again where their stamps changed. A landing whose record is gone is let go of

   Since ADR-040 increment 4 (:need:`DEC_ADR_040_I4`): ``verdict_view``
   carries ``by``, ``user`` for the user's overturn (a record carrying
   ``overturned``), else ``None``

   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): each landing's
   standing verdicts (the last on each rule; an earlier one marked
   ``superseded``) and their counts; why it is worth a look (``why``: an
   overturn whose follow-up, found in the project's queue, has not landed;
   a standing fail; the user's ruling, read from the session's and its
   pipelines' records); and whether its commit was kept (``no_commit``
   against ``COMMIT_KEPT_SINCE``). By the user's ruling of 2026-12-11
   (:need:`DEC_ADR_043_D8`'s last point, brought forward): each rule's
   title, read from the project's ruleset with its state root
   (``ProjectSettings.titles``, through ``core/guidelines.load``), carried
   by ``verdicts`` as each verdict's ``title``, the id where the ruleset no
   longer holds the rule; and a landing's ``name`` (``None`` for a session
   with none) beside its last pipeline's ``task``

   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): ``verdict_view``
   carries the condition a not applicable verdict met as ``na``, apart from
   the lines it cites, so the panel can word it

   Since ADR-045's increment 26 (:need:`DEC_ADR_045_I26B`): a verdict says whether it was sent back and its
   follow-up has not landed (``followed``), a landing whether its project keeps a backlog, where a follow-up is filed, a ``fail`` which house rules were not met, and a ``ruling`` its ``passes``: each kind once, with how many places or checkpoints
   it let through (``n``) and the house rules it was given for, by title (``passes_of``). A read error names the project by its key, and by ``part`` what alone could not be read, the ``ruleset`` or the ``queue``. ``read`` says the shortest of the projects' windows beside the longest

   **Never does:** Write anything; import ``hosts/``; word what the panel
   or the app says; decide what a verdict means

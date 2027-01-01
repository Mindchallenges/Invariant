``cli/commands/queue``
======================

.. comp:: ``cli/commands/queue``
   :id: COMP_CLI_QUEUE
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_QUEUE

   **Owns:** the plug-in ``queue``: ``unwait``, ``retry`` and ``remove``, the verbs a task's
   sheet runs (:need:`DEC_ADR_045_I7`), and ``model``, a queued entry's model and effort
   (:need:`DEC_ADR_045_I18B`), and ``put-off`` and ``dismiss``, what is done with a suggestion (``suggested``, :need:`DEC_ADR_045_B287`), each an entry of ``VERBS``, with
   ``--if-unchanged <digest>``, by which an edit confirmed on a phone is refused once the
   queue is another. What the verbs share, their ``Ports`` and the guard, is in ``ports``. ``model`` takes ``--project`` too, since a run of the page begins outside of every project. ``retry`` alone adds an entry, so it alone is handed who adds it (``retry_command``), and it alone takes the shared ``--id`` (IDEA_042). The rest of ``invariant queue`` is still in ``cli/main.py`` (IDEA_072).

   **Never does:** import host code (it is handed its ``Ports``); judge an edit.

``oracle/home``
===============

.. comp:: ``oracle/home``
   :id: COMP_ORACLE_HOME
   :part_of: SUB_ORACLE

   **Owns:** Where the user-level state lives: ``$INVARIANT_HOME``, else
   ``~/.invariant``; ``private_dir``, ``append_private`` and ``write_private``,
   which create a directory or file owner-only from the start; and ``HomeStore``, a JSON
   store over that home, whose one folder of its own is the locks', for the index and
   for a feature that keeps something of the user's (:need:`DEC_ADR_045_I24B`)

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D17`): ``record_brief``,
   the session's account of its brief (``met``, or ``left`` with its
   carriers), vetted as a report note is and kept on the record as ``brief``.

   Since ADR-031 increment 7 (:need:`DEC_ADR_031_D17`,
   :need:`DEC_ADR_031_D20`): ``add(increment=...)`` and ``name_increment``,
   the reference's shape checked; ``serving_session`` and ``carriers``, the
   entry a session serves and the problems of the carriers it names, read with
   the backlog's open items.

   ADR-037 increment 5's ``propose_verdicts`` and ``record_signed``
   (:need:`DEC_ADR_037_D17`) were retired by ADR-040 increment 5
   (:need:`DEC_ADR_040_I5`): a verdict is recorded only by ``submit_verdicts``.

   **Never does:** Create the home itself; read anything in it

``oracle/home``
---------------

``oracle_home()`` returns ``$INVARIANT_HOME`` when it is set and not empty, and
``~/.invariant`` otherwise. The value is resolved on every call and never cached.
The function only names the directory: it does not create it and does not read
it. It asks ``core/home.invariant_home``, the one resolution of that directory,
which the manifest also reads for the user level of the configuration
(ADR-014 D3), so the index and ``config.yaml`` always share a home.

The test suite sets ``INVARIANT_HOME`` to a fresh temporary directory for every
test (``tests/conftest.py``). The variable is exported, so a hook shim that a
test runs as a subprocess inherits it too. No test can write the developer's
real index.

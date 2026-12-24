``oracle/talkdrift``
====================

.. comp:: ``oracle/talkdrift``
   :id: COMP_ORACLE_TALKDRIFT
   :part_of: SUB_ORACLE

   **Owns:** What the page's reads of running sessions could not read
   (ADR-029 ruling 11, :need:`DEC_ADR_029_D57`): ``NotingTalk``, the decorator
   on the ``SessionTalk`` the CLI hands the page and the ``Talker``, which
   forwards every call unchanged and notes a read that stopped at a shape it
   did not know, answered ``Unreadable`` or raised; ``TalkDrift``, the
   in-memory ledger of those notes (the host's reason and the Claude Code
   version, first and last met), bounded and aged, and its report for
   ``oracle/web.json``

   ``earlier`` and ``commands`` are handed on as well, and an older piece that
   cannot be read is noted like the newest (:need:`DEC_ADR_045_I15`)

   **Never does:** Import ``hosts/``; note a session's text or an
   exception's message; change what a read answers; write a file

``OTDRIFT`` is increment 7's view of drift (:need:`DEC_ADR_029_D57`):
``NotingTalk`` wraps the ``SessionTalk`` the CLI hands the page and the
``Talker``, forwards every call unchanged and notes in ``TalkDrift`` what a
read could not read, the host's reason and the Claude Code version, never a
session's text. ``OTDRIFT --> OTALK`` is the seam it implements and the
``Unreadable`` shape it reads. The CLI hands the ledger's report to ``OWSVC``
as a function, so no ``OWSVC --> OTDRIFT`` arrow exists, and ``doctor``'s
``oracle talk`` row reads it back from ``oracle/web.json``
(:need:`DEC_ADR_029_D59`).

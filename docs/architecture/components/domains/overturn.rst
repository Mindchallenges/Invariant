``domains/overturn``
====================

.. comp:: ``domains/overturn``
   :id: COMP_DOMAINS_OVERTURN
   :part_of: SUB_USE_CASES

   **Owns:** the user's overturn of a recorded verdict (ADR-040 D9, ruling
   6, :need:`DEC_ADR_040_I4`): ``OverturnDomain.overturn(session, rule,
   note)`` checks the note (one line, 1 to 280 characters, privacy-clean
   through the scan the CLI injects), reads the session and its pipeline
   record, and decides by the session's state. Before the merge it appends
   the user's fail (``core/verdicts.overturn_record``), with the change as it
   stands (``PipelineDomain.change_of``, :need:`DEC_ADR_040_B203`), to the
   running pipeline through ``PipelineDomain.record_verdicts``, a second
   overturn accepted only where the standing one carries no change
   (``PipelineDomain.overturn_of``); after the landing it
   files the follow-up item and queues it auto at the head through the
   ``FollowUp`` port it owns (``filed``, ``file``, ``queue``), which the
   CLI's ``BacklogFollowUp`` implements over ``domains/workitem`` and
   ``domains/queue``, a Facade (``patterns.rst#gof.facade``) injected by
   the composition root (``patterns.rst#enterprise.dependency-injection``).
   It answers ``Overturned`` (``patterns.rst#domain.value-object``): the
   route, the rule, the status overturned, and the record or the item and
   entry. Every refusal is ``OverturnRefused``, exit 1, with nothing written

   **Never does:** know git, a backlog backend or the queue file (the port
   does); ask for a passkey (an overturn only tightens); import
   ``oracle/``, ``cli/`` or ``hosts/``

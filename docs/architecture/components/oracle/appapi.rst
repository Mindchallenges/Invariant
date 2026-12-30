The app's side of the web agent
===============================

What the web agent hands the app's requests to, and what both share
(:need:`DEC_ADR_045_D1`, :need:`DEC_ADR_045_D2`, :need:`DEC_ADR_045_I4`). Where the files lie
and which policy each has is :doc:`/architecture/deployment/the-app-s-files`.

.. comp:: ``oracle/appapi``
   :id: COMP_ORACLE_APPAPI
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_APPFILES, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_EXCHANGE, COMP_ORACLE_DEVICES

   **Owns:** ``AppFront``, a Facade (``patterns.rst#gof.facade``) over the router, the
   contract and the build's files. It answers everything below ``/api/v1``, and as the last one asked
   every address nobody else has, once ``oracle/web`` has checked the ``Host`` and the device's token. For a ``POST`` it asks the
   page's own origin, the route's body cap and the declared request before the route's group
   is called. Every answer to a paired device has one envelope: ``api``, ``build``, ``boot``
   and either ``data`` or ``error``, one sentence, for 404, 405, 413 and 500 too. Beside ``data`` stands ``age``, how old
   the read is that the answer rests on (:need:`DEC_ADR_050_D3`). That the app is open somewhere, by one of its files or by ``/meta``, it tells whoever
   reads ahead (``opened``). Of what a
   route answers it compresses only what its endpoint says may be, never an answer with a nonce and never a picture. A file of the build,
   which is the same for everybody, it gives in its shorter form to whoever takes that (:need:`DEC_ADR_050_I6`).
   ``/api/v1/meta`` is its own route.

   **Never does:** import the web agent (what it needs of it is handed in); know a group by
   name but ``meta``; answer whoever is not paired.

.. comp:: ``oracle/appfiles``
   :id: COMP_ORACLE_APPFILES
   :part_of: SUB_ORACLE
   :uses: COMP_DATA_ORACLE_APP, COMP_ORACLE_ROUTES, COMP_ORACLE_EXCHANGE

   **Owns:** the built app, read once when the web agent starts: ``build.json`` and every file
   it lists, each with its type, its policy, whether a browser may keep it for good, and the same content
   compressed: made when it is first asked for, then kept, and none where that would bring less than a tenth. A
   path is looked up in that list and never opened. A listed name that leads out of the
   folder makes the whole build unreadable, and so does one made for another address than the front.
   There is no app then, and the old page stands at ``/`` (:need:`DEC_ADR_045_I27C`).

   **Never does:** build the app; serve half of one: a build made while the agent runs is
   served after its next start.

.. comp:: ``oracle/exchange``
   :id: COMP_ORACLE_EXCHANGE
   :part_of: SUB_ORACLE

   **Owns:** ``Request`` and ``Response`` as values with no socket behind them,
   ``BASE_HEADERS``, which every answer carries, ``gzipped``, how a body is made shorter, the same
   way each time, with the length from which that is worth it, and ``log_failure``, a raising request's
   traceback in the web log, without its line, path or query.

   **Never does:** decide anything, such as which answer may be compressed.

.. comp:: ``oracle/keepalive``
   :id: COMP_ORACLE_KEEPALIVE
   :part_of: SUB_ORACLE

   **Owns:** when a connection may carry another request: where a request ends must have one
   reading (``content_length``, ``headers_cut``, ``is_last``); an idle one ends after 15
   seconds; one is kept only while three in four of the 32 places are taken at most
   (``Places``); and a closing listener ends the idle ones at once (``Idle``).

   **Never does:** answer a request.

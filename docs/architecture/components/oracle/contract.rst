The interface: ``oracle/contract`` and ``oracle/routes``
========================================================

The app and the engine share one thing, the declared interface under ``/api/v1``
(:need:`DEC_ADR_045_D2`, :need:`DEC_ADR_045_I4`). Its routes, one by one, are on
:doc:`/architecture/interfaces/oracle-app/api`.

.. comp:: ``oracle/contract``
   :id: COMP_ORACLE_CONTRACT
   :part_of: SUB_ORACLE

   **Owns:** the interface, declared once. ``core`` says what a declared type is (a frozen
   dataclass; a field is always there and says ``None`` where there is nothing; choices are a
   ``Literal``) and what a ``Route`` is, and writes both as a JSON Schema; ``check`` holds a
   value to a schema and refuses one with a keyword it does not know. Each other module is
   one feature's types and routes, its ``FEATURE``: ``meta`` and ``actions`` are the host's,
   ``lines``, ``questions``, ``documents``, ``settings``, ``signing``,
   ``sessions`` and ``reviews`` a plug-in's each. A plug-in with more than one subject has a module for each, with types and
   routes and no ``FEATURE``, which one of them joins: ``taskmodel``, ``alerts``, ``rulebook`` and ``devices`` are in ``settings``, ``tasks``, ``leftovers`` and ``opening`` in ``sessions``, ``budget`` and ``adding`` in ``lines``, since the app has one
   file of types for each plug-in.
   ``shared`` holds what several say (``Opens``, ``Detail``, ``Action``, ``Card``, ``Count``, a
   change, a model or an effort to pick, a project's button, the ways through) and has no route; its file holds the types that the host's own
   parts draw (``Feature.speaks``). A project's button is the settings' and the house rules' alike, two modules
   of one feature of which the first joins the second, so neither could take it from the other without a circle. ``FEATURES`` is the one list.

   ``python -m invariant.oracle.contract`` writes ``oracle-app/contract/<feature>.schema.json``,
   from which the app's types are generated; with ``--check`` it says what is stale.

   **Never does:** answer a request; import a feature that does.

.. comp:: ``oracle/routes``
   :id: COMP_ORACLE_ROUTES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT

   **Owns:** how a feature hands its routes to the web agent: a ``RouteGroup``, an id and its
   ``Endpoint``\ s, each a declared ``Route`` with the function that answers it, the most its
   body may be (``cap``) and whether a long answer may be compressed (``packs``). A handler
   gets a ``Call``, every check on it made, and gives ``Data``, ``Sent`` (a file) or
   ``Refused`` (one sentence). ``Router`` finds the endpoint over all groups; two groups that
   claim one route stop the start. ``decoded`` refuses a part of an address that could mean
   another place than it says.

   **Never does:** know about a socket or a header, so a group is tested without a server.

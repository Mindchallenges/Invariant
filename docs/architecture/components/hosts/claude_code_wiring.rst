``hosts/claude_code_wiring``
============================

.. comp:: ``hosts/claude_code_wiring``
   :id: COMP_HOSTS_CLAUDE_CODE_WIRING
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** where Claude Code is wired in one project (ADR-014 D11, ADR-020
   D9): ``wiring_plan(root, location)`` for ``repo`` (``settings.json``,
   committed) and ``local`` (``settings.local.json``, every path in the
   clone's ``.git/info/exclude``, the store's main checkout in
   ``permissions.additionalDirectories``); the install receipt,
   ``<state root>/host/claude_code/installed.json``, that makes uninstall an
   exact inverse; and the drift ``doctor``'s ``host wiring`` row reports.

   **Never does:** write outside the project and its git directory, edit the
   shared ``.gitignore``, or install anything at user level.

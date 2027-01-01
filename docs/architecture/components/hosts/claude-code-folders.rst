``hosts/claude_code_folders``
=============================

.. comp:: ``hosts/claude_code_folders``
   :id: COMP_HOSTS_CLAUDE_CODE_FOLDERS
   :part_of: SUB_HOSTS
   :decided_by: DEC_ADR_051_D3, DEC_ADR_051_D8, DEC_ADR_051_I1
   :uses: COMP_DOMAINS_LARGETASKS, COMP_HOSTS_CLAUDE_CODE_LAUNCH, COMP_HOSTS_CLAUDE_CODE_TELEMETRY

   **Owns:** where Claude Code puts the temporary folders of its conversations, whose each is, and which
   conversations are open now.

   **Never does:** measure or delete one; guess whose one is.

.. list-table:: Whose a folder is
   :header-rows: 1
   :widths: 40 60

   * - The folder
     - What proves it
   * - ``<user's folder>/<project>/<conversation's id>``
     - the id, at that place of the path
   * - ``<user's folder>/s/<number>``
     - the entry ``environment`` in the conversation's own record, which Claude Code writes itself, where it says which folder the conversation got.
       That a message or a command names a folder proves nothing (:need:`DEC_ADR_051_D3`)

- **It stops when its time is over,** which the use case gives it, and says then that there may be more: to find the numbered ones a conversation's whole record is read, which can be long.
- **A folder is taken only where it is one:** a real folder of this user, no link, directly at its place.
- **Open** is a conversation whose program is running now, by Claude Code's own record of its programs, checked against the program's beginning so that a number
  the system gave to another one is not taken for it. Where that record cannot be read, no conversation is known to be open.
- An *Adapter* (``patterns.rst#gof.adapter``): the shapes are Claude Code's own and may change. Then it finds none, and nobody is told.

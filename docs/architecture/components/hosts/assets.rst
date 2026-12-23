``hosts/assets``
================

.. comp:: ``hosts/assets``
   :id: COMP_HOSTS_ASSETS
   :part_of: SUB_HOSTS

   **Owns:** the managed host assets (agents, commands, skills): their format
   and the one classifier of a managed file, hashed and drift-checked alike for
   install, ``doctor`` and ``uninstall``; an agent's rendered hint lines,
   ``model`` and ``effort``, which alone moving reads ``tier hint moved``
   (:need:`DEC_ADR_039_I1`).

   **Never does:** write an asset; ``hosts/claude_code`` plans and writes them.

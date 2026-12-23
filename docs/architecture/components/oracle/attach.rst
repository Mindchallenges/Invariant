``oracle/attach``
=================

.. comp:: ``oracle/attach``
   :id: COMP_ORACLE_ATTACH
   :part_of: SUB_ORACLE

   **Owns:** Open in Terminal on the oracle's side (ADR-042 D4,
   :need:`DEC_ADR_042_I5`): its key, the row's own key with ``|attach``
   after it (``action_key``, ``parse_key``, ``job_row``: the row, so one
   action per row at a time); whether a row offers it (``offer``: its
   current host alive and carrying ``attach``); the step (``derive``): from
   a fresh read, ``invariant oracle attach <host id>`` in the project's
   root, as a ``chainview.Derived``, or why not; and ``invariant oracle
   attach``'s lookup (``find``): the live window a session id or name, or a
   host id, names across the registered projects, a ``Window``
   (``patterns.rst#domain.value-object``), the refusal naming a window that
   cannot be attached, or nothing. Pure

   **Never does:** Run or write anything; import ``hosts/``; open a window
   or ask tmux; word what the panel says

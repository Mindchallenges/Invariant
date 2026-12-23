``core/modelline``
==================

.. comp:: ``core/modelline``
   :id: COMP_CORE_MODELLINE
   :part_of: SUB_ENGINE

   **Owns:** which models a queue entry needs the user's signature for
   (ADR-037 increment 7, :need:`DEC_ADR_037_D22`): ``ModelLine``, a value
   of the model ladder (lowest first) and the minimum model, both
   configured text. A model's rung is the highest rung its text holds,
   through ``core/rules.forbidden_entry`` (ADR-030 D3's one match);
   ``needs_signature`` is true for a model at or above the minimum's rung,
   on no rung, or under a minimum on no rung, and false for no model or no
   minimum; ``why`` words it

   **Never does:** name a model or a host; read the user config (the CLI
   hands it the line); ask for a signature

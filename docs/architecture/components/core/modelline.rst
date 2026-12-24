``core/modelline``
==================

.. comp:: ``core/modelline``
   :id: COMP_CORE_MODELLINE
   :part_of: SUB_ENGINE

   **Owns:** the one comparison of a model with configured text
   (:need:`DEC_ADR_030_D3`): ``forbidden_entry``, a case-insensitive substring,
   asked by the gates, the queue, the settings' orders and the launch alike; and
   which models a queue entry needs the user's signature for
   (ADR-037 increment 7, :need:`DEC_ADR_037_D22`): ``ModelLine``, a value
   of the model ladder (lowest first) and the minimum model, both
   configured text. A model's rung is the highest rung its text holds,
   through ``forbidden_entry``;
   ``needs_signature`` is true for a model at or above the minimum's rung,
   on no rung, or under a minimum on no rung, and false for no model or no
   minimum; ``why`` words it

   **Never does:** import another module of the engine; name a model or a host; read the user config (the CLI
   hands it the line); ask for a signature

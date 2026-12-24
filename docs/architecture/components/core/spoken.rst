``core/spoken``
===============

.. comp:: ``core/spoken``
   :id: COMP_CORE_SPOKEN
   :part_of: SUB_ENGINE

   **Owns:** what a spoken answer means, read from its text by fixed rules
   (:need:`DEC_ADR_045_D23`, :need:`DEC_ADR_045_I11`): ``match``, the choice a text begins
   with, by its number, its place or its title, and what it says beside it; ``is_yes``,
   whether the whole of it is one of ``YES``; ``written_out``, the answer in full as it is
   read back. German and English are read together. ``Written`` and ``NotHeard`` are here
   too, since the oracle that asks and the host that answers may not import each other.

   **Never does:** ask a model or an agent; pick a choice where two are named or one is taken
   back; add a word that was not said.

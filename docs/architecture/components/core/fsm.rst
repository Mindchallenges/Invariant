``core/fsm``
============

.. comp:: ``core/fsm``
   :id: COMP_CORE_FSM
   :part_of: SUB_ENGINE

   **Owns:** Loading a declarative state-machine definition; validating a proposed
   transition; computing legal next states and pending gates; attaching gates
   to a machine by state role or beside a named gate, and, for a project's
   own steps, as entry gates of a state named by id (``inject_entry``,
   ADR-021 D2)

   **Never does:** Persist anything; know what a session or a bug is

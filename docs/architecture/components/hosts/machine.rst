``hosts/machine``
=================

.. comp:: ``hosts/machine``
   :id: COMP_HOSTS_MACHINE
   :part_of: SUB_HOSTS
   :decided_by: DEC_ADR_046_D19, DEC_ADR_046_I5
   :uses: COMP_CORE_ROOM

   **Owns:** reading this machine into ``core/room``'s ``Reading``: ``Machine().read()``, an
   *Adapter* (``patterns.rst#gof.adapter``). What the two known systems are asked is a table by the
   system's name (``patterns.rst#gof.strategy``).

   **Never does:** judge a reading; raise: what cannot be read is unknown.

.. list-table::
   :header-rows: 1
   :widths: 18 41 41

   * - System
     - Work waiting for a core, over the last minute, per core
     - Memory
   * - macOS
     - the load average of one minute, divided by the number of logical cores
     - ``kern.memorystatus_vm_pressure_level``: 1 is normal, 2 and 4 are not
   * - Linux
     - the same
     - ``/proc/pressure/memory``: tight when tasks stood still for memory in more than 10 % of the
       last minute. Linux gives a share and no verdict, so the limit is invariant's
   * - any other
     - unknown
     - unknown

A Linux whose kernel does not keep that file is unknown in its memory.

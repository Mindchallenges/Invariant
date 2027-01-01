``hosts/disk``
==============

.. comp:: ``hosts/disk``
   :id: COMP_HOSTS_DISK
   :part_of: SUB_HOSTS
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D10, DEC_ADR_051_I1
   :uses: COMP_CORE_SPACE

   **Owns:** what the file system says: how much a program of the user can still write on the volume of
   their home folder, and what some folders measure.

   **Never does:** judge either; delete, move, write or mark a file; start a program; raise: a free space that cannot be read is unknown.

- **The free space** is one question to the system. No file is opened for it and no program started.
- **A folder is measured** by the blocks its files take up. A file with two names is counted once, a link is counted and not
  followed, and what lies on another volume is left out. The clock is asked before each entry, whatever that is: one that is counted already, that cannot be read
  or that lies elsewhere takes its time too. When the time is over it stops, and then says that it is not whole. So does one with a folder in it that cannot be read.

An *Adapter* (``patterns.rst#gof.adapter``) over the system's own calls. Marking, putting aside and deleting come with increments 2 and 3 of :need:`DEC_ADR_051`.

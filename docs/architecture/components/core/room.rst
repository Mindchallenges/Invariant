``core/room``
=============

.. comp:: ``core/room``
   :id: COMP_CORE_ROOM
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D19, DEC_ADR_046_I5

   **Owns:** what a reading of this machine is (``Reading``), its two limits, and whether another
   session of a batch may start on it (``room_for``, answering ``Room``: yes or no, and why).

   **Never does:** measure (``hosts/machine`` does); know which system it is on; start or hold
   anything. Nothing asks it yet: the batch does, with ADR-046's increment 8.

.. list-table::
   :header-rows: 1
   :widths: 40 30 30

   * - What was read
     - While others of the batch run
     - While none runs
   * - at most 1.5 waiting for a core, memory normal
     - may start
     - may start
   * - more than 1.5 waiting for a core
     - waits
     - waits
   * - memory anything but normal
     - waits
     - waits
   * - one of the two unknown, the other one fine, or both unknown
     - waits
     - one may start

``Reading`` and ``Room`` are *Value Objects* (``patterns.rst#domain.value-object``). The reason is
in words: "waits until this machine is less busy (2.3 per core)". ``Room.measured`` says whether
the answer rests on a reading, so that whoever asks can say once that it did not.

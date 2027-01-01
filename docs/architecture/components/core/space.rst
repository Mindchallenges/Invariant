``core/space``
==============

.. comp:: ``core/space``
   :id: COMP_CORE_SPACE
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D9, DEC_ADR_051_D12, DEC_ADR_051_I1

   **Owns:** what a reading of the free space is, the four limits and their usual values, how it stands
   against them, when an alert is owed, when a task is told that its temporary folder is large, how a size
   is said, and the engine's own words for all of it.

   **Never does:** measure (``hosts/disk`` does); read a file; send or hold anything (whoever asks does);
   word a screen of the app (each screen has its own words).

   **Uses:** nothing. ``core/home`` reads the limits out of the user's file and hands them over.

**A GB is a thousand million bytes,** as the Mac itself counts. A number that is said is rounded down, so a
space that is said to be 49 is always under 50.

.. list-table:: How it stands
   :header-rows: 1
   :widths: 30 35 35

   * - Free
     - Starts nobody made by hand
     - Heavy runs
   * - ``warn_below`` or more
     - go ahead
     - go ahead
   * - under ``warn_below``, 100 GB
     - go ahead
     - go ahead
   * - under ``starts_from``, 50 GB
     - are held
     - go ahead
   * - under ``runs_from``, 20 GB
     - are held
     - wait
   * - not known
     - go ahead
     - go ahead

- **When an alert is owed** (``owed``) is a pure function over the space, what was said before and the time. One alert is for one limit. It is
  owed again once the space was a tenth over its limit since, and a day after it was last sent. Under the limit for starts
  it is that alert alone, and with it the other counts as said.
- **What was said before** is kept by whoever sends (``oracle/spacestep``), as plain values.
- **When a task is told** (``steps_over``): how many times the limit its folder is over. It is told when that number is higher than the
  last one it was told, and a folder that got smaller lowers it.
- **A size** (``Size``) says whether the look at it was finished: "about 12 GB", else "at least 12 GB".
- **Values** (``patterns.rst#domain.value-object``): ``Limits``, ``Space``, ``Size``, ``Said``.

How it all goes together: :doc:`/architecture/functions/when-space-on-the-mac-runs-short`.

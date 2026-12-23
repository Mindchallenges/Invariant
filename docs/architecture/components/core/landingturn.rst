``core/landingturn``
====================

.. comp:: ``core/landingturn``
   :id: COMP_CORE_LANDINGTURN
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D16, DEC_ADR_046_I6
   :uses: COMP_CORE_STORE, COMP_CORE_ERRORS

   **Owns:** whose turn it is to land in one project: the record ``landing.json`` with the holder
   and the line, who comes next, and when a place is given up.

   **Never does:** read a session or look at a window (whoever builds it hands in what can be said of
   a session, as ``Sign``); wait; print; run git; decide whether a session may land.

   **Uses:** ``core/store`` for the record and its lock.

- **A record, not a held lock.** The turn outlives the single commands of a landing, as a docs lease
  does. The heavy turn (:doc:`heavyturn`) lives as long as a process and is a held lock.
- **The record:**

  .. code-block:: json

     {"version": 1,
      "holder": {"session": "a1b2c3d4", "since": 0.0, "seen": 0.0, "merging": 4711},
      "line": [{"session": "b2c3d4e5", "since": 0.0, "seen": 0.0}]}

  ``since`` is when the turn or the place was taken, ``seen`` when the session last ran a landing
  command. ``merging`` is the process of a ``session merge`` that is under way, and only then there.
- **One write decides.** Every change is one read and one write under the record's lock: places
  that are given up go, and a free turn goes to the first in the line in the same write. So nobody
  overtakes, and two who ask at once do not both get it.
- **When a place is given up** (``Sign`` and the clock say it): the session is over; it asked since
  ``seen``; its window is gone; or nothing was heard of it for 30 minutes. ``merging`` holds a turn
  whose session has just landed, for as long as that process runs.
- **Values** (``patterns.rst#domain.value-object``): ``Place``, ``Line`` (the holder and the ones who
  wait, at one moment) and ``Sign``. No catalogue pattern fits the line itself: it is a record under a
  lock (:need:`DEC_ADR_046_D20`).
- **An older build** neither takes a turn nor asks for one.

How it goes, step by step: :doc:`/architecture/functions/one-landing-at-a-time`.

Memory
======

Not an FSM. A store with invariants and repair operations.

+-----------------------+-----------------------+---------------------+
| Invariant             | Check                 | Repair              |
+=======================+=======================+=====================+
| Every file parses     | Valid frontmatter,    | report only         |
|                       | known ``type``        |                     |
+-----------------------+-----------------------+---------------------+
| The index matches the | Every file has an     | regenerate index    |
| directory             | index line; every     |                     |
|                       | line resolves         |                     |
+-----------------------+-----------------------+---------------------+
| No dead links         | Every ``[[link]]``    | report only         |
|                       | resolves, or is       |                     |
|                       | flagged as            |                     |
|                       | intentional-forward   |                     |
+-----------------------+-----------------------+---------------------+
| No duplicates         | No two files cover    | report candidates   |
|                       | the same fact         |                     |
+-----------------------+-----------------------+---------------------+
| No personal data      | Privacy patterns find | report with offsets |
|                       | nothing               |                     |
+-----------------------+-----------------------+---------------------+

The index is a **generated artifact** (D-memory, per interview): regenerating
it is a command, not an editing task. A hand-maintained index over hundreds of
files drifts, and the drift is silent.

The first four rows are the four ``memory.*`` rules, and all four are bound to
the ``stop`` event and to nothing else. They are not pipeline gates on purpose:
memory hygiene is a property of a knowledge store every session shares, not of
the change under review, so holding a merge hostage to a stale index in a file
the branch never touched would be a gate answering about someone else's work.
Turn end is when the drift is worth naming and cheap to fix. They short-circuit
to "not applicable" where ``memory.managed`` is false, so a project that does not
use the domain hears nothing.

Before they carried that binding they were reachable by no code path at all —
graded by all three profiles, evaluated by none of them, which is an
enforcement level reported for a control that never ran.

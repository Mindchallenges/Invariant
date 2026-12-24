The week's budget
=================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I26`. Until then the figure on the first screen is text and
opens nothing.

.. ui:: The app's screen for the week's budget
   :id: UI_APP_BUDGET
   :uses: COMP_ORACLE_USAGE
   :decided_by: DEC_ADR_045_I26, DEC_ADR_027_D25

   How much of the week is used, where the lines stop starting tasks, and when it starts anew.

Board 27 · Three cases
----------------------

**In a normal week:** "All lines", back; "This week's budget"; "No calls for you. The lines go on by themselves until 80 %
is used."; on ``panel`` "62 %" large, "of what your plan gives you in a week is used.", a bar with what is used filled and
a mark at the limit, "the lines stop here, 80 %"; "The week starts anew on Monday, in 3 days.". Then two rows: "The lines
may use", "On this Mac, for every project.", "80 %" with the lock, which opens that setting; "In the last 5 hours", "A
second limit of your plan. It starts anew in 2 hours.", "12 %". Then, in ``dim``: "It counts everything on your plan, also
what you do outside Oracle. How much one project used is not known, so it is not shown." and "Read 4 minutes ago."

**When the limit is reached:** "No calls for you. No new task starts until Monday, then the lines go on by themselves.",
"83 %" with the bar past its mark, and a block: "**The tasks under way finish.** What you start by hand still starts."

**When it cannot be read:** "The tasks of every line wait for you. Oracle cannot read how much is used, and starts nothing
until it can or until you say go ahead."; "It was last 62 %, 3 hours ago. It is read again when a conversation is used on
the Mac.", with "Go ahead without it" (main); "Go ahead counts until the next reading."; and the first row.

On a Mac it is the same column.

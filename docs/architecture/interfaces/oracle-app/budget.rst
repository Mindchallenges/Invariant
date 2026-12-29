The week's budget
=================

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`, and built by :need:`DEC_ADR_045_I26B`; the design before it is :need:`DEC_ADR_045_I26`.

.. ui:: The app's screen for the week's budget
   :id: UI_APP_BUDGET
   :uses: COMP_APP_QUEUES, COMP_ORACLE_BUDGET
   :decided_by: DEC_ADR_045_I26B, DEC_ADR_045_I26, DEC_ADR_027_D25

   How much of the week is used, where the lines stop starting tasks, and when it starts anew.

One screen, ``budget``, with no tab: the figure under the lines opens it. That says "62 % of this week's budget used", or, once the reading counts no more, "62 % of the week's budget used, 3 hours ago"; with no figure
of the week it is not there, and the card "Go ahead" is the way.

.. _oracle-app-budget:

Board 27 · The cases
--------------------

From the top, in one column: "All lines", back; "This week's budget" and the first line; on ``panel`` the figure ("62 %" large, "of what your plan gives you in a week is used."), the bar with what is used filled and a mark at the limit ("the lines
stop here, 80 %"), and when the week starts anew; a block, where the case has one; the button, where there is one; the two rows; what it counts, and when it was read.

.. list-table:: The cases, the first that holds
   :header-rows: 1
   :widths: 18 40 42

   * - Case
     - The first line
     - Below it
   * - *Your own settings cannot be read,* so nobody knows the limit
     - "Your call: your own settings on this Mac cannot be checked, so nothing starts by itself. Look at it on the Mac."
     - no figure as the limit anywhere, no bar, no button. How it was last, and how it is read again; when the week starts anew. "The lines may use" says "Not known", opens nothing and has no lock
   * - *Go ahead was said,* and nothing was read since
     - "No calls for you. You let the lines go ahead without this budget, until it is read again."; where there is no reading, "until it is read."
     - no figure, no bar. "You said so 2 hours ago. It was last 62 %, 3 hours ago." and how it is read again; when the week starts anew
   * - *It cannot be read*
     - "This is your call. How much is used cannot be read, so nothing starts by itself until it can, or until you say go ahead."
     - no figure, no bar. How it was last, and how it is read again; when the week starts anew, since whoever decides wants to know how long it still is; "Go ahead without it" (main), "It counts until the next reading."
   * - *Used up to the limit*
     - "No calls for you. No task starts by itself until less than 80 % is used. Once this cannot be read any more, Oracle asks you."
     - the figure, the bar past its mark. The block: "**The tasks under way go on.** What you start by hand still starts."
   * - *There is room*
     - "No calls for you. Nothing waits for this budget while it can be read and less than 80 % is used. Once it cannot be read, Oracle asks you."
     - the figure and the bar

.. list-table:: Why it cannot be read, and what is said of it
   :header-rows: 1
   :widths: 34 66

   * - Why
     - It says
   * - the last reading is older than half an hour
     - "It was last 62 %, 3 hours ago. It is read again when a conversation is used on the Mac."; where the week started anew since, "It was last 62 %, 3 days ago, and the week has started anew since. …"
   * - the last reading had no figure for the week
     - "The last reading, 4 minutes ago, did not say how much of the week is used. It is read again when a conversation is used on the Mac."
   * - there is no reading: none was ever made here, or its record cannot be read
     - "There is no reading of it on this Mac. Set it up there once, and it is read whenever a conversation is used:" and the line to run, with "Copy". Until then "Go ahead" holds, since no reading ends it
   * - Oracle's own notes cannot be read, so nobody can say go ahead from here
     - no button: "It cannot be let go ahead from here now. Look at it on the Mac."

.. list-table:: The rest
   :header-rows: 1
   :widths: 30 70

   * - What
     - It says
   * - when the week starts anew
     - "The week starts anew on Monday, in 3 days."; "today, in 5 hours"; "tomorrow, in 20 hours". Days are counted by the calendar, so Friday is "in 2 days" on a Wednesday at any hour. Nothing where it is not known or past
   * - "The lines may use"
     - "On this Mac, for every project.", the limit and the lock. It opens that setting. With no project on this Mac, where the settings are not in this app, or while they cannot be read, it opens nothing, has no lock and says "On this Mac, for every project. It is changed at the Mac."
   * - "In the last 5 hours"
     - "A second limit of your plan. It starts anew in 2 hours. The lines do not wait for it.", "12 %". The row is not there where that is not known, where its hours are over, and where the reading counts no more
   * - what it counts
     - "It counts everything on your plan, also what you do outside Oracle. How much one project used is not known, so it is not shown."
   * - when it was read
     - "Read 4 minutes ago. A reading counts for half an hour, and a conversation used on the Mac brings a new one."; in the first three cases only what they say themselves
   * - the Mac has not answered yet, or not any more
     - "Reading…"; else what was read stays, and the header says how old it is

- **A share is cut, never rounded up:** 79.6 is "79 %". A limit is said as it is set, "80 %" or "82.5 %", and beside one with a decimal the share shows its own, so that "82.6 %" stands beside "less than 82.5 %" and not "82 %". At a limit of 100 the mark stands at the end of the bar and the sentences are the same. More than 100 is said and fills the bar.
- **A week that has started anew** changes nothing before it is read: "Used up to the limit" stays until then, or until the reading is half an hour old.
- **Your own settings that cannot be read** come before every other case, since they hold the lines whatever is used. The words are those of Settings.
- **Another hold on every line,** a setting that was loosened, is none of this screen's: the first line speaks for the budget alone, and that one has its card.
- **"Go ahead without it"** opens the host's sheet as the card's "Go ahead" does (:doc:`screens`), needs no passkey, and is for every line of the Mac. It is not offered twice: after it the case says that you did.
- **A line that waits for it says the same:** "The budget you set for the week is used up. Nothing starts by itself until less of it is used, and once it cannot be read any more, Oracle asks you." A week that starts anew promises no start there either.
- **For a screen reader** the bar is "62 % used, the lines stop at 80 %". On a Mac it is the same column.

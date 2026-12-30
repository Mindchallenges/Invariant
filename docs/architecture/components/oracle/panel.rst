``oracle/panel``
================

.. comp:: ``oracle/panel``
   :id: COMP_ORACLE_PANEL
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SHEETS, COMP_ORACLE_ALERTS, COMP_ORACLE_ATTACH, COMP_ORACLE_CHAIN, COMP_ORACLE_CHAINVIEW, COMP_ORACLE_DEEDS, COMP_ORACLE_MOMENTS, COMP_ORACLE_RECOMMEND, COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_STARTSESSION, COMP_CORE_QUEUE

   **Owns:** the control panel's view model (IDEA_027, ADR-009): the groups by
   attention, the counts and every word the phone shows, decided from
   ``oracle/recommend``'s ``assess`` document alone, so it is pure and tested
   without a browser. The screens it draws are the ``ui`` needs of
   :doc:`/architecture/oracle-panel`. A session's "Technical details" name each step its
   project owes (ADR-021 D4, increment 1). Given the chain's read
   (``chainview``), the chain's Needs-you cards, each project's chain line and
   its Chain screen, and the chain actions' confirm words (ADR-027
   increment 3). Since ADR-029 increment 1, which live window each row's
   last message is read from (``excerpt_hosts``), and the excerpt on a card,
   a leftover window's row and the detail's "Last message", folded past 1200
   characters (:need:`DEC_ADR_029_D18`); since increment 2, a detail's "Open
   conversation" and the Conversation screen's head (``conversation_head``,
   :need:`DEC_ADR_029_D23`). Since ADR-031 increment 4, a landed window
   ending itself or still working on Now, the windows kept open on the chain
   line and the day's starts under What is going on
   (:need:`DEC_ADR_031_D13`). Since ADR-027 increment 7, a queue row's "Waits
   on …" words (:need:`DEC_ADR_027_D70`). Since ADR-040 increment 3, the
   Recent reviews words (``reviews_view``, ``review_verdicts``): one card per
   landing, the Reviews tile with its cards' ids, the Leftovers tile with
   the screen it opens, and a read that failed (:need:`DEC_ADR_040_I3`).
   Since increment 4, an overturn's confirm words (``overturn_confirm_words``)
   and its result's deed (the ``overturn`` row of the step table, which
   ``step_words`` reads as it reads every command's), a verdict's overturn key and an overturn record's
   "Overturned by the user" (:need:`DEC_ADR_040_I4`).
   Since ADR-042 increment 3 (:need:`DEC_ADR_042_D11`), the Chain screen's
   Now card carries the idle chain's Start button: a "Nothing is running"
   card of its own, or beside a landed or waiting window's line. Since
   increment 5 (:need:`DEC_ADR_042_I5`), a detail's ``attach``, "Open in
   Terminal…" with its key, where the page may act and the row's live
   window is attachable (``attach.offer``), and its confirm words
   (``attach_confirm_words``) and deed (the ``attach`` row of the step
   table); the keyed actions' confirm words share one shape
   (``_sheet_words``). Since ADR-027 ruling 25 and ADR-038 ruling 14
   (:need:`DEC_ADR_027_D81`, :need:`DEC_ADR_038_D13`): one Needs-you chain
   card per loop on a project's queue, from the existing chain card, naming
   the entries, the loop and the wait to drop and where to act, past three
   in a project folded into one counted card; "In a loop: <words>" on each
   entry's line; the chain's status "held by a loop" on the Projects row and
   the Chain screen, whose first sentence names the loop and the wait to
   drop, or " · a loop holds it" after another status.
   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): the "Nothing here
   needs you" list's Reviews and Leftovers rows (``information``), the
   Reviews screen's words (``reviews_screen``: Worth a look, All clear by
   period, the quiet card, the kept line) from the read's ``why``,
   ``counts`` and ``no_commit``, and a superseded verdict's "judged
   again", in place of the Recent reviews words, the Reviews tile and the
   Leftovers card. By the user's ruling of 2026-12-11: a landing's title
   and a session card's through one function (``session_title``: the name
   without its id, else the task, else "Unnamed session", never the id); a
   verdict's head by its rule's title, as the read carries it, with its
   status in words; each rule's id a line of the landing's Technical
   details; Overturn…'s confirm by the rule's title.
   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): each landing's screen
   head by its id (``reviews_screen``'s ``landings``: the kicker, the title,
   the chips, the line, the ruling it landed under, the commit and session
   for Technical details) and its verdicts as that screen draws them
   (``landing_verdicts``, in place of ``review_verdicts``: the standing fails
   as cards, the passes and the not applicable as rows, a superseded verdict
   as a line of its rule's, the Technical lines).
   Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`): a proposal card's
   chip "Proposed by a session" (where the project's chain setting makes
   the proposal, from the queue or the backlog), its note (with why Start
   now… is not
   offered while the chain follows a start, and the held sentence for an
   entry the project's chain setting proposes), its Add to queue…, Start
   now… and Dismiss… as the read offers them, no card for a proposal with
   none of them, past three in a project one
   fold row opening the Chain screen; the Proposed rows' same note and
   actions, saying when it can start where there is no action; the sheets of
   ``accept``, ``add_item`` and ``dismiss``. Since :need:`DEC_ADR_045_B287` a proposal that is put off has no card and is not counted on its project's line; its row says until when, and the sheet of ``dismiss`` names who waits no longer, and says where the item it serves may start on its own. Since ADR-046 increment 4
   (:need:`DEC_ADR_046_D21`): a Now card per running task (``now_cards``), and
   the project's line counting them. Since increment 8 (:need:`DEC_ADR_046_I8`, :need:`BUG_209`,
   :need:`BUG_210`): the Chain screen's first line says what one running task asks too, and that a loop
   waits for the user; ``controls``, up to two buttons, in place of one.

   The card and the screen of a session that waits on filed questions, with what is asked and a
   button for each that opens it in the app, or where to answer instead; on the screen the
   questions are said under "What is going on" and answered from "Suggested next step"
   (:need:`DEC_ADR_045_B236`). The card "Alerts reach no device", or the row "Alerts" of
   "Nothing here needs you", while no paired device has them, and the first line of Settings on a device that lost
   them (:need:`DEC_ADR_027_B237`).

   The words of ``guidelines amend``'s request; and of the commands the
   app's sheets run, taken from ``oracle/deeds`` (:need:`DEC_ADR_045_I1`,
   :need:`DEC_ADR_045_I7`, :need:`DEC_ADR_045_I8`)

   A signing request for a way past a block is titled with the words ``oracle/signing`` hands over; its
   own table has the commands that are no way (:need:`DEC_ADR_044_I4`)

   **Never does:** read a project, open a ruleset, run a step, read a transcript, or render
   HTML (``oracle/webpage`` does).

``oracle/webpage``
==================

.. comp:: ``oracle/webpage``
   :id: COMP_ORACLE_WEBPAGE
   :part_of: SUB_ORACLE

   **Owns:** The page's HTML, inline CSS and script, with its self-refreshing loop, and
   the small "not paired" and pairing pages; since ADR-027 increment 4 the
   service worker and the Notifications row's opt-in (:need:`DEC_ADR_027_D42`);
   since ADR-029 increment 1, a session's last message drawn as text and its
   "Show all" (:need:`DEC_ADR_009_D17`); since increment 2, the Conversation
   screen, its 2-second read, and the drop of every session text after 60
   seconds in the background (:need:`DEC_ADR_029_D24`); since ADR-037
   increment 1 the Signatures section, and since BUG_175 its passkey
   registration's options held before the tap, so each credential call is
   the tap's first deed (:need:`DEC_ADR_037_B175`). Since ADR-040 increment
   3 (:need:`DEC_ADR_040_I3`), the Recent reviews section and the Chain
   screen's reviews: each landing's card, opened to read its verdicts drawn
   in the verdict inset (``verdictInset``, the retired verdict card's,
   :need:`DEC_ADR_040_I5`), the Reviews tile's unseen
   count from the landings this browser opened, kept in its own storage;
   the summary strip draws every tile alike from the view (a tile's
   ``unseen`` card ids, the screen it ``opens``), testing no tile's id.
   Since increment 4 (:need:`DEC_ADR_040_I4`), an opened card's
   "Overturn…" on each offered verdict, its note field (held from a redraw
   while it has focus, as the signing fields are) and the confirm sheet it
   opens with the note. Since ADR-042 increment 5 (:need:`DEC_ADR_042_I5`),
   a detail's "Open in Terminal…", a secondary button under "Open
   conversation" that opens the confirm sheet for the key the view gives.
   Since ADR-043 increment 3 (:need:`DEC_ADR_043_I3`): the overview's
   "Nothing here needs you" list, each row opening the screen it names, the
   Reviews screen (Worth a look's cards, All clear's periods, each landing
   a disclosure read as the feed's card was) and the Chain screen's Reviews
   row, in place of the Recent reviews section, the Reviews tile, its
   unseen count and the browser's store of opened landings, which went.
   Since ADR-043 increment 4 (:need:`DEC_ADR_043_I4`): a landing's own
   screen, opened by a Worth a look card or a period's row in place of the
   disclosure and the verdict inset: Did not pass, Passed with each rule
   opening in place to its note, cited lines and Overturn…'s field, and
   Technical details; the way back to the Reviews screen as it was left; and
   the note field's hold ended by going to another screen.
   Since ADR-043 increment 5 (:need:`DEC_ADR_043_I5`): a proposal card's
   actions in the chain card's two-column grid, the fold row of a project's
   further proposals (a 64 px list row with a chevron opening its Chain
   screen), and the Chain screen's Proposed rows with one pill per offered
   action, wrapping as a queue row's controls do; an overview card's drawing
   is picked from a table by the card's kind, the full card the default

   It stands at ``/old`` since the app took the front (:need:`DEC_ADR_045_I27C`, :ref:`ruling 49 <adr-045-ruling-49>`), and at ``/``
   where no app is built. A button in its header, "New app", leads to ``/`` where a build is served,
   and it takes ``?open=<screen>&key=<key>``, which opens it at the right place: a session, its conversation, the chain, a landing, a
   sign-off, the reviews, the leftovers or its settings (:need:`DEC_ADR_045_I7`, :need:`DEC_ADR_045_D17`). It lets go of that query at the address it stands at

   It is deleted by a landing of its own, on a new word of the user. What a device that is not trusted sees is ``oracle/frontdoor``'s

   **Never does:** Load anything from another origin; turn a row's text, or a
   session's, into markup; ask, fetch or wait before a tap's credential call

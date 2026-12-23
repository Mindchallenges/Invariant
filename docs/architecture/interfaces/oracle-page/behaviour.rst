Behaviour rules
===============

- **Order.** Groups as above. Within a group: severity (high, medium, low,
  info), then the oldest condition first. Ties keep the document's order.
- **No mid-word breaks.** ``overflow-wrap: normal; word-break: normal``
  everywhere. Paths and commands are single-line scrollers, or carry a
  ``<wbr>`` after ``/``, ``-``, ``_`` and ``.`` where they wrap (ADR-009 D12).
- **The first view fits.** At 390 px wide, the strip and the Needs you cards
  need no horizontal scrolling.
- **Refresh.** Unchanged (ADR-008 D6, D18): the timer at the snapshot's
  interval, the backoff, the freshness line and the stale flag. An open
  sheet, an open disclosure and the scroll position survive a refresh.
- **Copy.** ``navigator.clipboard.writeText`` over HTTPS. Over plain HTTP the
  button selects the command's text instead (ADR-009 D5).
- **Expiry.** The sheet counts down from the confirm's ``expires_in``.
- **Waiting rows** never get a step's button (ADR-009 D8). A row waiting
  for input gets "Reply…" and one waiting on a question the page read gets
  "Answer…", which open the conversation and run no step (ADR-029 D10,
  increments 3 and 5); a permission prompt's is increment 6's.
- **Safe areas** on every screen and sheet (ADR-009 D10).

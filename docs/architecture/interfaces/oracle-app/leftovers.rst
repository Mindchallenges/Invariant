Leftovers
=========

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I26`. Until then the count of leftovers opens today's page.

.. ui:: The app's screen for leftovers
   :id: UI_APP_LEFTOVERS
   :decided_by: DEC_ADR_045_I26, DEC_ADR_009_D15

   Conversations and folders that outlived their task, and closing one.

Board 25 · What stayed behind
-----------------------------

1. "All lines", back. "Leftovers". "No calls for you here. These things outlived their task; left alone, they stay
   as they are."
2. **Conversations without a task, 5,** a row each, three and then "2 more": "A conversation in Website", "Still
   open on the Mac, idle for 2 days. Last said: “The contact form is live.”", with "Close it". One that cannot be
   closed from here says why in its place: "Cannot be closed from here: its folder could not be read. Close it on
   the Mac."
3. **Left-over folders, 2,** with no button: "A folder in Billing", "No task uses it. 1 change in it never landed.";
   "A folder in Website", "No task uses it. Everything in it has landed."
4. "Folders are removed at the Mac. Closing always asks first, and checks again that nobody is using the
   conversation." Technical details.

**Closing one:** a sheet, "A conversation in Website", "Close this conversation?", "The agent ends in it, and the
conversation goes. What it wrote stays on the Mac.", what was checked just now, a line each ("No task is using it.",
"It has done nothing for 2 days.", "It is checked once more when you tap Close."), the row "Exact command and
folder", "Close the conversation" (main), "Go back", and for how long the confirm stands.

*After it:* "Website", "Closed", "It is gone from the Mac. 4 are left.", "Done". *When it is in use again:* "Not
closed", "Someone wrote in it a moment ago, so it was left open. Nothing was changed.", "Done".

On a Mac it is the same column.

House rules
===========

Approved on 2026-12-23 (ADR-045 :ref:`ruling 36 <adr-045-ruling-36>`), in the words of :ref:`ruling
37 <adr-045-ruling-37>`; not built. What is said here is what the screen will show; the design behind
it is :need:`DEC_ADR_045_I19` and :need:`DEC_ADR_045_I26`. Until then a rule is changed
at the Mac, and signed on today's page.

.. ui:: The app's screens for the house rules
   :id: UI_APP_RULES
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I26, DEC_ADR_045_I1

   What every change is held to in a project, and changing it: a pass, looser, other words, removed, a
   new one.

Board 30 · The list, and one rule
---------------------------------

**The list:** "Settings", back; the projects' buttons; "House rules"; "No calls for you here. The rules hold until you change
one, and every change asks for your passkey.". Then **Changed by you, 3,** each with what is different about it ("1 file has a
standing pass. By you, on 10 December."; "Only warns. By you, on 3 December."; "Your own words. By you, on 1 December."), and
**All rules, by topic,** a row each with how they hold and how many: "How the parts may use each other", "Every one stops the
work.", "12"; "How code is built", "1 only warns."; "Tests"; "Documents"; "Screens". At the end "Add a rule" (main).

**One rule:** "House rules", back; "**Billing**, how code is built"; its name; "No calls for you. It holds as it is until you
change it."; **What it asks,** its own words; a table: How it holds ("It stops the work."), Who checks it ("An agent judges each
change."), Where ("All code of Billing."), Since ("You added it on 1 December."); **Allowed to break it, 1,** each with until
when and by whom; **Change it,** four rows with the lock:

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Row
     - What it opens
   * - Give a pass, "One file, or one line."
     - "The rule stops asking there, from now on, until somebody takes the pass out."; "One file" or "One line in a file"
       ("If the line changes, the rule asks again."); Which file; Why; "It stands in the rules, with your name and the
       date."; "It allows more, so it needs your passkey."; "Sign and allow"
   * - Make it looser, "Only warn, or switch it off and keep it."
     - "How should it hold?": "It stops the work", "now"; "It only warns", "It still looks and reports, but stops nothing.";
       "Switched off, but kept", "Nobody looks, and you can switch it on again."; Why; "What lands in the meantime is never
       asked about."; "Sign and save"
   * - Change its words, "What it asks, or where it holds."
     - "Every agent is held to the new words from the next task on. What was found by the old words is inspected again."; the
       words; Where it holds; Why; the words as they were, struck through; "Sign and save"
   * - Remove it, "For good, in this project."
     - the warning "**Be careful.** No work is held to this rule any more."; "It goes to the list of removed rules, with your
       name, the date and your reason. It comes back only as a new rule."; Why; "Sign and remove", "Go back"

Each of these has the row "The exact lines you sign", which opens them whole.

**A new one:** "Billing", "Add a rule", "Every change after this one is held to it."; Its name; What it asks; Where it holds; How
it holds ("It stops the work", or "It only warns", "A good start for a new rule on old code."); Why; "An agent judges each change
by it. A rule that a program checks is added at the Mac."; "Sign and add".

**The passkey,** for any of them: "In Billing", "Your signature", the rule, how it was, struck through, and how it becomes, in
large letters; "Your signature is kept with the change. Without it, nothing changes."; "Use my passkey" (main), "Go back".

On a Mac the list stands at the left and the tapped rule at the right.

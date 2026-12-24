Every way to settle it
======================

**Approved 2026-12-22, not built** (ADR-044 :ref:`ruling 7
<adr-044-ruling-7>`). ADR-044's increment 4 builds the signature screen's
part and its increment 5 the stuck session's; until then the sections above
describe what the page serves. *Since 2026-12-24* the request carries its ways and
a decline can name one ("What a request carries", below). This section copies what the build needs from
the approved mockup, and wins where the two disagree. It changes screen 11
and screen 2 and one sentence of a card. No screen and no token is new. Two
kinds of block are new and approved with it: the block that says what
follows, and the row of a way that opens in place.

*Since 2026-12-23* the screens are drawn in the new app alone, and the words are read through
the table of :need:`DEC_ADR_045_I13` (ADR-045 :ref:`ruling 37 <adr-045-ruling-37>`).

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/DMvgaeWmaDMYUtNVnP8AuM (boards: 1 the
cards under Needs you; 2 a signature, nothing opened; 3 one other way
opened; 3b after asking; 4 a permanent case; 6 a stuck session; 6b no window
to write to; and the alternative to board 2, the ways before the buttons,
which the user did not choose).

.. mermaid::

   stateDiagram-v2
       Overview --> Signature: a signing request's card
       Signature --> Signature: a way opens in place
       Signature --> Asked: Ask for this instead (declines this request, naming the way)
       Asked --> Overview: back; the agent files a new request, or fixes the cause
       Overview --> Detail: a stuck session's card, Details
       Detail --> Detail: a way opens in place
       Detail --> Conversation: Tell the session to do this (one message, with Undo)

**The words** of every way (its title, its sentence, its fields, its reason
when it is not possible) come with the data the page is handed, from
``core/routes`` (:need:`DEC_ADR_044_D1`, :need:`DEC_ADR_044_D2`). Those are
plain words only: none holds a command, an option or an id, so the page
draws them as they are (guideline 5). A way's command is a field of its own,
drawn only as a line to copy in an inset monospace block. The line that
takes a way back and the check's own fix lines are the terminal's and are
not drawn.
``panel.WORDS`` gains only the labels and buttons below. One piece of
``oracle/webpage`` draws the list for both screens.

What a request carries (built)
------------------------------

:need:`DEC_ADR_044_I4`. The ways stand beside the plan in the request's file, so the digest, the
challenge and the signed record are the same with and without them.

.. mermaid::

   sequenceDiagram
       participant A as an agent's command
       participant H as the signing home
       participant U as the user, on a screen
       A->>A: judge the house rules, take the case the command names
       A->>H: file request 1: the plan, and beside it the ways and the one asked for
       A->>A: print the ways, wait
       U->>H: decline request 1, naming another way
       H-->>A: the note, and the way: its id, its title, its line
       A->>A: exit 1, nothing written, "The user asks for ... instead. Run: ..."
       alt fix the cause
           A->>A: change the work
       else a way the user signs
           A->>H: run the line: its reason names request 1, so it is request 2
       else a way the agent may take
           A->>A: run the line
       end

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Where
     - What
   * - ``choices`` of a request
     - ``way`` (the id of the way asked for, or null), ``case``, ``follows``, ``offers``,
       ``withheld``; null where the command is about nothing that stops the work, or the request is an
       older one's
   * - ``way`` of a decline sent
     - the id of one of the ``offers`` that is neither ``at_mac`` nor the one asked for, else 400 with
       the reason
   * - ``route`` of a decline kept, and of the command's answer
     - ``id``, ``title``, ``command`` (a line for each command to run, in order; null for the fix)

A found request keeps the ways it was filed with. They say how things stood when the user was asked.

What follows
------------

One block, on both screens and in every opened way but the fix, never behind
a tap of its own. It holds the sentence of :need:`DEC_ADR_044_D3` for this
case, whole. A permanent one is an inset block in the attention colour
(``accent-needs`` text on ``tile-needs``, radius 14, padding 12 × 14, 15 px)
and begins "Permanent." One that comes back is the same block on
``surface-inset`` in ``text-tertiary`` and begins "It comes back."; the
mockup draws only permanent cases, so this pairing is a *design reading*. A
rule's own sentence stands under it as "This rule adds: …"
(:need:`DEC_ADR_044_D5`). No chip stands in for it.

11 · A signature, with the other ways (approved, not built)
-----------------------------------------------------------

The card keeps its place, chip, note and buttons; its title names the rule
by its title: "Let “Open/closed” through once". The screen, top to bottom;
what is new is marked:

1. The back link, the kicker, the question as the title ("Let “Open/closed”
   through once?"), the chip, and the first line, as today.
2. The card "What it does": the way's own sentence with how far it reaches;
   *new*, what follows; *new*, a note line saying where it is recorded. For
   an exception under a permanent answer the block ends "You can take the
   exception out later, but not this effect."
3. *New:* a closed row in a card of its own, "More about this choice",
   opening to "When it is right", "How far it reaches", "What is not
   checked", "How it is undone", "For" and "Against". For "Let it through
   once", "How it is undone" reads "Before the landing it can be taken back.
   After it, only a new change repairs the work."
4. "Who asks, and why" and "What you sign", as today.
5. "Sign with your passkey" and "Decline…", as today.
6. *New:* the group **Other ways to settle this**, after the buttons
   (ruling 7).
7. The three sentences and Technical details, as today.

**The list** is one grouped list of rows (min height 64), the fix first. A
closed row has the title and one 13 px line under it, with a chevron. The fix
carries the chip "Recommended" (working tone) and the line "The session fixes
it. You sign nothing."; every other row's line is its "Right when …". A way
that can be taken only at the Mac carries the chip "Only at the Mac" (idle
tone). The list is never folded: these are the alternatives of one choice,
not like items (guideline 4). The last row is "Not possible here" over "What
you might look for and will not find, and why."; it opens to each way that is
not offered, its title over its reason.

**An opened way**, in place:

- what it does, in one sentence;
- what follows, for that way, in the block above;
- six labels, each over its plain text: "How far it reaches", "What is not
  checked", "Where it is recorded", "How it is undone", "For", "Against";
- a note, where the way has one ("If other files of this change fall under
  the rule, it is judged again over those."; "A rule can also be switched
  off and kept. To have that instead, say so when you ask.");
- the field "Say more to the agent (optional)", at most 280 characters, as
  Decline…'s, and "Ask for this instead" (secondary, 52 px);
- under it, "This declines the request above. The agent then asks you to
  sign this one."; for the fix, "This declines the request above. The
  session then fixes it, and asks you for nothing.";
- a way only at the Mac has, in place of the field and the button, "Run
  this line at the Mac:" over the line in an inset block.

**After asking**, the opened way holds an inset note in place of its field
and button: "Asked for “Allow this file” instead. The agent will send you a
new request."; for the fix, "Asked for “Fix the cause” instead. The session
fixes it now." Sign and Decline… go, since the request is declined, and the
screen leaves with the request. A failure is the problem-coloured inset,
"Not asked: {error}". A refresh does not redraw the screen while the field
has focus, and an opened way stays open across one.

Over plain HTTP the list and its button work, as Decline… does; only signing
needs HTTPS. A request that carries no ways (one about no blocked check, or
one filed by an older invariant) is drawn as today.

2 · Session detail, of a session a check stopped (approved, not built)
----------------------------------------------------------------------

**The card** of a session that reported it is stuck gains one sentence at
the end of its note: "Stopped by “Open/closed”.", or "Stopped by
“Open/closed” and 2 more." Its chip, Reply… and Details are unchanged.

**The detail** gains, after its first line ("Claude waits for you. Nothing
more happens here until you answer."):

1. The card **What stops it**: the rule or check by its title, what was
   found in one or two plain sentences (the judge's note, or the sentence
   for what stands against it), then what follows, begun "If it lands
   without a fix: permanent. …". The check's own message, with its ids, is
   under Technical details. One card per rule; past three, "<n> more".
2. The group **Ways to settle this**: the same list, the fix first. A
   session stopped by several rules has one list under each card.
3. "Reply…" (secondary, 52 px), for an answer that is none of them.

An opened way has the field "Say more to the session (optional)" and the
button "Tell the session to do this" (secondary, 52 px); under it "A choice
that needs your signature comes back here for you to sign.", or for the fix
"The session goes on and fixes it. You sign nothing." The tap sends one
message and opens the Conversation, where the send is shown with its Undo.
The message is the user's turn there, so it names the rule and the way by
their titles and holds no rule id (guideline 5): "About “Open/closed”: I
choose “Allow this file”. Do it now. If it needs my signature, file the
request and wait. Take no other way past this rule.", then what the field
holds. The agent finds both by title in what the command printed
(:need:`DEC_ADR_044_D9`).

**With no window to write to**, there is no field, no button and no Reply…:
an opened way has "Answer it in its own window on the Mac, with this line:"
over its line in an inset block (for the fix, the sentence to type, "Fix
what stops the landing."), and after the list stands "This page cannot write to the
session's window. Answer it in its own window on the Mac."

Not drawn by the mockup (*design readings*): the detail's "More actions",
"Recent" and Technical details stay after these parts, and its "Suggested
next step" goes where it only names what is owed; a session whose request is
open says "It waits for your signature.", opening that request, and shows no
list; and when what was found cannot be read, the card says "What it found
cannot be read now." and still lists the ways.

Corrected on purpose
--------------------

Where the build does not follow the board to the letter:

- "A choice that needs your signature comes back here for you to sign.",
  where the first drawing said "A route": the page never says "route".
- The chip "Stuck" keeps the needs tone the page serves
  (:ref:`ADR-043 ruling 12 <adr-043-ruling-12>`: such a session waits on
  the user); the boards draw it in the problem tone.
- A line to copy carries every option its command needs, the name of who
  rules included. The boards shorten it.
- "Let everything through, this once" loses its chip and its line and gains
  the button once increment 6 is built (:need:`DEC_ADR_044_D10`).

Words
-----

These join ``panel.WORDS`` as increments 4 and 5 build their parts: "Other
ways to settle this", "Ways to settle this", "Recommended", "Only at the
Mac", "More about this choice", "When it is right", "Not possible here",
"What you might look for and will not find, and why.", the six labels of an
opened way, "This rule adds: {sentence}", "If it lands without a fix:
{follows}", "Say more to the agent (optional)", "Say more to the session
(optional)", "Ask for this instead", "Tell the session to do this", the
sentences under each button, "Asked for “{way}” instead." with its two
endings, "Not asked: {error}", "Run this line at the Mac:", "Answer it in
its own window on the Mac, with this line:", "This page cannot write to the
session's window. Answer it in its own window on the Mac.", "What stops
it", "Stopped by “{rule}”.", "Stopped by “{rule}” and {n} more.", "It waits
for your signature.", "What it found cannot be read now." The entries of
``_RULINGS`` for ``guidelines except``, ``loosen``, ``retire``, ``override``
and the two plug-in rulings leave it. The titles ``_RULES`` holds for a few
checks give way to each check's own ``title`` (increment 2).

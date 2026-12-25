The app's look: the line map
============================

Every colour has a dark and a light value; the device chooses
(ADR-045 :ref:`ruling 10 <adr-045-ruling-10>`).

.. list-table::
   :header-rows: 1
   :widths: 18 16 16 50

   * - Name
     - Dark
     - Light
     - Used for
   * - ``bg``
     - ``#0F2A43``
     - ``#FFFFFF``
     - the page
   * - ``panel``
     - ``#17395A``
     - ``#EDF3F8``
     - cards, groups, the header's tabs, a chosen chapter
   * - ``sheet``
     - ``#1D466D``
     - ``#FFFFFF``
     - a sheet over the page
   * - ``rule``
     - ``#3A5F84``
     - ``#C5D3DF``
     - a line between rows
   * - ``ink``
     - ``#FFFFFF``
     - ``#0F2A43``
     - text; the chosen tab's ground
   * - ``dim``
     - ``#B9CAD9``
     - ``#4A6177``
     - second lines, counts, quiet stops and suggestions
   * - ``edge``
     - ``#7FA0BC``
     - ``#6C869D``
     - the outline of a second button or a field
   * - ``warn``
     - ``#FFE14D``
     - ``#7A5B00``
     - the lock, "your call" as text; the frame around what is permanent, and its first words
   * - ``pick``
     - ``#FFE14D``
     - ``#C79A00``
     - the chosen choice, the tapped part of a diagram
   * - ``bad``
     - ``#FFB4AD``
     - ``#A8261C``
     - text of what failed or is cut off
   * - ``stop``
     - ``#FF8A80``
     - ``#D9483B``
     - the mark of what failed or is cut off
   * - ``add``
     - ``#1C5A4A``
     - ``#D8F3E6``
     - new text in a draft
   * - ``group-1`` to ``-3``
     - ``#7FA8FF``, ``#5FD0C2``, ``#C3A3FF``
     - ``#2459D6``, ``#0C7F72``, ``#7340D3``
     - the layers in a diagram: Archviz's primary, secondary and tertiary
       roles

- **The main button** is ``#FFE14D`` with ``#0F2A43`` text in both palettes:
  one per screen or sheet. Other buttons are outlined in ``edge``. Both are 48
  px high, fully rounded, 16 px bold.
- **A project's colour** is one of five, in the order the projects are
  registered, and starts again after the fifth. Dark: ``#4FC3F7``,
  ``#FFB74D``, ``#F48FB1``, ``#AED581``, ``#CE93D8``. Light: ``#0277A8``,
  ``#A85B00``, ``#B8326B``, ``#4C7A1D``, ``#7B3FA0``. It never says a state.
- **Type** is Overpass at 400, 700 and 800, shipped with the app, with the
  system's font behind it. The title "Oracle" is 27 px on a phone and 36 on a
  Mac; a line's name 21; reading text 18 over 29; rows 16 or 17; second lines
  13 to 15.
- **Space.** Side margin 18 px on a phone, 44 on a Mac. Cards and groups have
  a radius of 14, a phone's sheet 22 at its top. Every target is at least 44
  px.
- **A row that opens in place** has its name in bold, one line under it in ``dim``, a mark at its
  right where it has one ("Recommended", "Only at the Mac"), and a sign that turns when it is
  open. A line in ``rule`` stands above each, and nothing else moves.
- **A row that acts** is as high and has the same name and line, and a sign that points on instead of
  one that turns (*design reading*: board 21).
- **How far something is** stands down a rail in the project's colour, with the marks of a line's stops
  (:doc:`line`): 8 px through what is behind, 4 px through what is to come.
- **What folds at an edge of the page** (:doc:`conversation`) becomes one row on ``panel`` across the whole width, 52 px high,
  with a sign at its right that points to where it opens. Open, it stands on ``bg`` with a line in ``rule`` between it and what
  is read. *Design reading.*
- **A button with a sign in place of words,** the arrow that sends and the square that stops, is as wide as it is high
  and says its name to a screen reader (*design reading*).
- **A line that is run or allowed,** wherever one stands, breaks at its spaces and inside no word, at a hyphen or a slash
  neither. A word longer than the line breaks where the line ends. What is copied is the exact text (*design reading*).
- **What follows** from a choice stands in a frame of its own where it is permanent, 14 px round,
  in ``warn``, its first sentence bold and in ``warn`` too; where it comes back, it is plain text
  whose first sentence is bold. It is never folded.
- **Sheets.** On a phone a sheet rises from the bottom, at most 92 % of the
  height, over a dark veil. On a Mac it is a panel of 440 px at the right, with
  no veil.

The light boards
----------------

Boards 1, 5 and 11 again in the light palette. Nothing but the colours differs.

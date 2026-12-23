Its parts, colours and type
===========================

+--------------------+-------------------------------------+-------------+
| Component          | Size and shape                      | Used on     |
+====================+=====================================+=============+
| Freshness line     | 13 px, 7 px dot (6 px gap)          | 1           |
+--------------------+-------------------------------------+-------------+
| Icon button        | 44 × 44, radius 22,                 | 1 (refresh) |
|                    | ``surface-button``                  |             |
+--------------------+-------------------------------------+-------------+
| Summary tile       | grid of 4, gap 8; padding 10 × 8,   | 1           |
|                    | radius 14, min height 44; count     |             |
|                    | 24/28 bold, label 12 semibold; a    |             |
|                    | grid of 5 with the Reviews tile,    |             |
|                    | padding 10 × 6, label unwrapped     |             |
+--------------------+-------------------------------------+-------------+
| Group heading      | 13 px semibold, uppercase, tracking | 1, 2, 6     |
|                    | 0.6 px, accent colour               |             |
+--------------------+-------------------------------------+-------------+
| Card               | ``surface-card``, radius 18,        | 1, 2        |
|                    | padding 14 × 16, inner gap 8        |             |
+--------------------+-------------------------------------+-------------+
| Quiet card         | ``surface-quiet``, 1 px ``border``, | 1, 2, 6     |
|                    | radius 18                           |             |
+--------------------+-------------------------------------+-------------+
| State chip         | 13 px semibold, padding 4 × 10,     | 1, 2        |
|                    | radius 10, tinted ground and accent |             |
|                    | text                                |             |
+--------------------+-------------------------------------+-------------+
| Primary button     | ``accent-primary``, white text,     | 1, 2, 3     |
|                    | radius 12, height 44 (card), 48     |             |
|                    | (detail); 52 and radius 14 in a     |             |
|                    | sheet; 16/17 px semibold            |             |
+--------------------+-------------------------------------+-------------+
| Secondary button   | ``surface-button`` (card) or        | all         |
|                    | ``surface-pill`` (sheet), same      |             |
|                    | sizes                               |             |
+--------------------+-------------------------------------+-------------+
| Destructive button | ``accent-destructive``, white text, | 4           |
|                    | 52 px, radius 14                    |             |
+--------------------+-------------------------------------+-------------+
| Pill button        | visible 36 px tall, padding 0 × 14, | 6           |
|                    | radius 10, 15 px semibold; hit area |             |
|                    | padded to 44 (ADR-009 D12)          |             |
+--------------------+-------------------------------------+-------------+
| List row           | min height 56 (actions, a landing's | 2, 6, 12,   |
|                    | passed rules) or 64 (leftovers, a   | 13          |
|                    | period's landings),                 |             |
|                    | padding 0 or 10 × 16,               |             |
|                    | 1 px ``border`` between rows        |             |
+--------------------+-------------------------------------+-------------+
| Disclosure         | ``<details>``, summary min height   | 2, 3, 4, 5  |
|                    | 44 to 52, 14 to 15 px semibold      |             |
|                    | ``text-tertiary``                   |             |
+--------------------+-------------------------------------+-------------+
| Bottom sheet       | ``surface-sheet``, top radius 24,   | 3, 4, 5     |
|                    | padding 10 × 16 × 34 plus the       |             |
|                    | bottom safe area, gap 16; grabber   |             |
|                    | 36 × 5, radius 3, ``grabber``       |             |
+--------------------+-------------------------------------+-------------+
| Inset block        | ``surface-inset`` (or               | 3, 4, 5     |
|                    | ``tint-problem`` for "This          |             |
|                    | deletes"), radius 14, padding 12 ×  |             |
|                    | 14                                  |             |
+--------------------+-------------------------------------+-------------+
| Monospace value    | ``ui-monospace, Menlo, monospace``, | 2, 3, 4, 5  |
|                    | 13 to 15 px, single-line scroller   |             |
|                    | or separator wrap (ADR-009 D12)     |             |
+--------------------+-------------------------------------+-------------+
| Back link          | 44 px tall, 17 px, ``link``,        | 2, 6, 8     |
|                    | chevron 20 px                       |             |
+--------------------+-------------------------------------+-------------+
| Entry controls     | the icon button (44 × 44, a 20 px   | 8           |
| (inc 3)            | chevron up or down) and the pill,   |             |
|                    | gap 8, right-aligned, wrapping      |             |
|                    | under the row's text                |             |
+--------------------+-------------------------------------+-------------+
| Card button grid   | the card's buttons in two columns,  | 1           |
| (inc 3)            | gap 8, for a card with more than    |             |
|                    | one action                          |             |
+--------------------+-------------------------------------+-------------+

Icons are inline SVG, 18 to 20 px, stroke 2 (2.2 for the back chevron, 2.4
for the result's cross), round caps and joins: refresh, chevron right,
chevron left, chevron down, chevron up (inc 3), copy, cross, tick.

Tokens
------

The values are the mockup's, exactly. The page declares them once, as CSS
custom properties.

Colour
------

+------------------------+----------------------+----------------------+
| Token                  | Value                | Use                  |
+========================+======================+======================+
| ``bg``                 | ``#0B0C0E``          | page ground          |
+------------------------+----------------------+----------------------+
| ``bg-under-sheet``     | ``#050506``          | ground behind an     |
|                        |                      | open sheet           |
+------------------------+----------------------+----------------------+
| ``surface-card``       | ``#16181B``          | cards, list groups   |
+------------------------+----------------------+----------------------+
| ``surface-quiet``      | ``#121417``          | the leftovers card,  |
|                        |                      | Technical details,   |
|                        |                      | the note card        |
+------------------------+----------------------+----------------------+
| ``surface-sheet``      | ``#17191C``          | bottom sheets        |
+------------------------+----------------------+----------------------+
| ``surface-inset``      | ``#0F1113``          | command block, Why,  |
|                        |                      | full output, Checked |
|                        |                      | just now             |
+------------------------+----------------------+----------------------+
| ``surface-button``     | ``#1F2226``          | icon button,         |
|                        |                      | Details, Copy        |
|                        |                      | (detail)             |
+------------------------+----------------------+----------------------+
| ``surface-pill``       | ``#23262A``          | Cancel, Done, Copy   |
|                        |                      | (sheet), grey pills, |
|                        |                      | Paused chip ground   |
+------------------------+----------------------+----------------------+
| ``tile-idle``          | ``#1A1C1F``          | Leftovers tile       |
|                        |                      | ground               |
+------------------------+----------------------+----------------------+
| ``border``             | ``#24272B``          | row separators,      |
|                        |                      | quiet-card border    |
+------------------------+----------------------+----------------------+
| ``grabber``            | ``#3A3E44``          | sheet grabber        |
+------------------------+----------------------+----------------------+
| ``text``               | ``#F2F3F5``          | primary text         |
+------------------------+----------------------+----------------------+
| ``text-secondary``     | ``#A4AAB0``          | meta, notes, labels  |
+------------------------+----------------------+----------------------+
| ``text-tertiary``      | ``#C4C9CE``          | sheet sentences,     |
|                        |                      | grey chip text,      |
|                        |                      | disclosure summaries |
+------------------------+----------------------+----------------------+
| ``chevron``            | ``#8A9097``          | list chevrons        |
+------------------------+----------------------+----------------------+
| ``link``               | ``#8FC1FF``          | back link, Show N    |
|                        |                      | more (hover/pressed  |
|                        |                      | ``#B9D8FF``)         |
+------------------------+----------------------+----------------------+
| ``live``               | ``#4ADE80``          | the freshness dot    |
|                        |                      | when fresh, a passed |
|                        |                      | rule's "Pass"        |
+------------------------+----------------------+----------------------+
| ``accent-needs``       | ``#FFC266`` on       | Need you             |
|                        | ``tile-needs``       |                      |
|                        | ``#2B2114``, chip    |                      |
|                        | ``#3A2A12``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-problem``     | ``#FF8F85`` on       | Problems,            |
|                        | ``tile-problem``     | destructive text,    |
|                        | ``#2A1716``, chip    | This deletes ground  |
|                        | ``#3A1A18``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-working``     | ``#8FC1FF`` on       | Working              |
|                        | ``tile-working``     |                      |
|                        | ``#14202D``, chip    |                      |
|                        | ``#142436``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-idle``        | ``#C4C9CE`` on       | Idle, Leftovers      |
|                        | ``tile-idle``        |                      |
|                        | ``#1A1C1F``, chip    |                      |
|                        | ``#23262A``          |                      |
+------------------------+----------------------+----------------------+
| ``accent-primary``     | ``#2563EB``          | primary buttons      |
+------------------------+----------------------+----------------------+
| ``accent-destructive`` | ``#B91C1C``          | the destructive      |
|                        |                      | button               |
+------------------------+----------------------+----------------------+

The stale freshness line and its dot use ``accent-problem``. The success tick
uses ``live`` on a ``#13261A`` ground; the mockup draws no success sheet, so
this one pairing is derived.

Type
----

System fonts only: ``-apple-system, system-ui, "Segoe UI", sans-serif``;
monospace ``ui-monospace, Menlo, monospace``.

+------------------+------------------+-----------+------------------+
| Role             | Size / line      | Weight    | Notes            |
|                  | height           |           |                  |
+==================+==================+===========+==================+
| Overview title   | 32 / 38          | 700       | tracking −0.4 px |
+------------------+------------------+-----------+------------------+
| Detail and       | 28 / 34          | 700       | tracking −0.3 px |
| leftovers title  |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Sheet title      | 22 / 28          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Result headline  | 20 / 26          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Tile count       | 24 / 28          | 700       |                  |
+------------------+------------------+-----------+------------------+
| Card title, step | 17 / 22          | 600       |                  |
| name             |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Back link, sheet | 17               | 400 / 600 |                  |
| buttons          |                  |           |                  |
+------------------+------------------+-----------+------------------+
| List row title,  | 16               | 400 / 600 |                  |
| card buttons     |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Body sentence    | 15 / 22          | 400       |                  |
+------------------+------------------+-----------+------------------+
| Note, secondary  | 14 / 20          | 400       |                  |
| line             |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Chip, freshness, | 13               | 600 / 400 |                  |
| meta value       |                  |           |                  |
+------------------+------------------+-----------+------------------+
| Labels           | 12 to 13         | 600       | tracking 0.4 to  |
| (uppercase)      |                  |           | 0.6 px           |
+------------------+------------------+-----------+------------------+
| Full output      | 12 / 18          | 400       | monospace        |
+------------------+------------------+-----------+------------------+

Space, radius, size
-------------------

- Side margin 16. Gaps: 20 between overview blocks, 18 on detail and
  leftovers, 16 inside a sheet, 10 between cards of a group, 8 inside a
  card.
- Radii: 28 phone frame (mockup only), 24 sheet top, 18 card, 14 tile,
  inset block and sheet button, 12 card button, 10 chip and pill, 8 the
  small Copy.
- Safe areas: the page pads by ``env(safe-area-inset-*)`` (top 58 and bottom
  34 in the mockup's 390 × 844 frame, which are the inset plus the margin).
  A sheet adds the bottom inset to its own 34 px.
- Minimum hit area 44 × 44 for every control (ADR-009 D12).

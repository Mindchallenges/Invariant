Its increments and open questions
=================================

+---+-----------------------+---------------------+---------------------+
| # | Increment             | Session             | Acceptance (from    |
|   |                       |                     | IDEA_027)           |
+===+=======================+=====================+=====================+
| 1 | Plan                  | done                | The decisions are   |
|   |                       |                     | ADR-009's           |
+---+-----------------------+---------------------+---------------------+
| 2 | Mockup, approved      | done                | This page records   |
|   | 2026-10-23            |                     | it                  |
+---+-----------------------+---------------------+---------------------+
| 3 | Plain-language panel: | **shipped**         | First view fits 390 |
|   | ``oracle/panel``, the | (session 80e81a07)  | px and a count      |
|   | groups, strip,        |                     | scrolls to its      |
|   | wording, detail view, |                     | group; no           |
|   | copy, button wording, |                     | default-view string |
|   | no mid-word wrap      |                     | holds a path, argv, |
|   |                       |                     | pid, host UUID or   |
|   |                       |                     | engine state name;  |
|   |                       |                     | each is in          |
|   |                       |                     | Technical details   |
+---+-----------------------+---------------------+---------------------+
| 4 | Home-screen app:      | **shipped**         | Opens standalone    |
|   | manifest, icon,       | (session 80e81a07); | with its icon and   |
|   | standalone, safe      | both iOS checks     | respects safe       |
|   | areas; the two iOS    | verified on an      | areas; still        |
|   | checks of ADR-009 D10 | iPhone 2026-10-25   | refuses an unpaired |
|   |                       |                     | device; loads       |
|   |                       |                     | nothing from        |
|   |                       |                     | another origin      |
+---+-----------------------+---------------------+---------------------+
| 5 | Failure reasons: the  | **shipped**         | A failed action     |
|   | summariser and the    | (session 80e81a07)  | shows one plain     |
|   | result sheet          |                     | sentence; the full  |
|   |                       |                     | output only after   |
|   |                       |                     | "Show full output"  |
+---+-----------------------+---------------------+---------------------+
| — | IDEA_024 (every live  | **shipped**         | their own           |
|   | host's pid) and       | (BUG_078; IDEA_024  | acceptance          |
|   | BUG_078 (true last    | in session          |                     |
|   | activity)             | 53d33984)           |                     |
+---+-----------------------+---------------------+---------------------+
| 6 | Orphan classes and    | **shipped**         | IDEA_025's          |
|   | close host (IDEA_025  | (session d7dfd77d)  | acceptance; refuses |
|   | scope v1): the        |                     | at confirm time on  |
|   | classes, the Close…   |                     | a gone, renamed or  |
|   | pill, the destructive |                     | mismatched pid.     |
|   | sheet,                |                     | IDEA_025's one      |
|   | ``oracle close-host`` |                     | summary line per    |
|   |                       |                     | project in          |
|   |                       |                     | ``oracle list`` and |
|   |                       |                     | the TUI is not      |
|   |                       |                     | built (the web      |
|   |                       |                     | page's leftovers    |
|   |                       |                     | card and screen are |
|   |                       |                     | its summary there)  |
+---+-----------------------+---------------------+---------------------+
| 7 | Clean-up and unstick  | later               | IDEA_017's          |
|   | actions (IDEA_017's   |                     | acceptance; every   |
|   | list)                 |                     | action shows what   |
|   |                       |                     | it runs and         |
|   |                       |                     | destroys, and       |
|   |                       |                     | refuses when its    |
|   |                       |                     | precondition no     |
|   |                       |                     | longer holds        |
+---+-----------------------+---------------------+---------------------+

Every increment keeps: Tailscale only, a paired device token, every action
confirmed first, no path to answer a prompt, auto-refresh with "updated N s
ago" and the stale flag, and every asset inline under the nonce CSP.
ADR-029 (accepted; increment 1, the last message, increment 2, the
conversation, increment 3, sending a message, increment 4, Stop and slash
commands, increment 5, answering a question, and increment 6, answering a
permission prompt, built) changes two of these for its own path, not for
actions, from its increments 3 to 6: a message, an interrupt and a question
answer take one tap with Undo, a permission answer its confirm sheet, and the
page has a path that answers prompts. Its increments are in ADR-029, "Increments".

Open questions
--------------

- **Settled 2026-10-25: the two iOS checks.** On an iPhone the four-tile icon
  appeared on the home screen and the home-screen app kept Safari's pairing,
  so the icon and manifest stay behind the token (ADR-008 D4) and no
  amendment is needed. The "Enter a pairing code" link stays as the way in
  for a device whose app does not share its browser's cookie.
- **"Forget" a gone record.** Not specified by IDEA_025 or IDEA_017. Left
  out until the user asks for it.
- **"Recent".** Settled in increment 3: the events with a recorded time are
  the current host's attention record (the prompt's ``since``, a refusal's and
  a broken hook's ``since``, the turn's ``turn_since``), the session's
  ``plan_touched``, and this device's own actions on the session. A test run
  has no recorded time, so it is not listed. The section is omitted when
  there are none.

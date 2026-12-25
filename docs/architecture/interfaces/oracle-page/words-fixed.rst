Its fixed words
===============

+----------------------------------+-----------------------------------+
| Where                            | Text                              |
+==================================+===================================+
| Overview title                   | Sessions                          |
+----------------------------------+-----------------------------------+
| Freshness, fresh / stale         | Live · updated N s ago / Stale ·  |
|                                  | updated N s ago                   |
+----------------------------------+-----------------------------------+
| Leftovers card                   | N leftovers to tidy; "N Claude    |
|                                  | windows with no session, N        |
|                                  | left-over folders"                |
+----------------------------------+-----------------------------------+
| Waiting note                     | A question: its first line, or    |
|                                  | "Can't read this prompt here —    |
|                                  | use the Mac."; input: Claude is   |
|                                  | waiting for your next message.; a |
|                                  | permission prompt, or a question  |
|                                  | not read: Answer it in Claude on  |
|                                  | your Mac or phone. (ADR-029       |
|                                  | increment 5)                      |
+----------------------------------+-----------------------------------+
| Detail sections                  | What is going on · Suggested next |
|                                  | step · More actions · Recent ·    |
|                                  | Technical details                 |
+----------------------------------+-----------------------------------+
| Confirm                          | Command · Copy · Exact folder and |
|                                  | environment · Runs as you on the  |
|                                  | Mac, without the marks of any     |
|                                  | Claude window. · Cancel · This    |
|                                  | confirm expires in M:SS · This    |
|                                  | confirm expired. Look again       |
+----------------------------------+-----------------------------------+
| A masked variable (BUG_093)      | After its ``NAME=value``: "       |
|                                  | (masked; the session's recorded   |
|                                  | value is used when it runs)".     |
|                                  | Copy and the Command line: "# Not |
|                                  | runnable as shown, ``<names>``    |
|                                  | masked: " before the line         |
+----------------------------------+-----------------------------------+
| No re-run offered (BUG_093)      | no scoped run: The phone does not |
|                                  | re-run these tests: no scoped     |
|                                  | test run is on record for this    |
|                                  | session, and the panel never runs |
|                                  | a whole test suite. Run its tests |
|                                  | from the session's own window. ·  |
|                                  | a run older than the record: The  |
|                                  | phone does not re-run these tests |
|                                  | yet: the last scoped run was      |
|                                  | recorded before invariant kept    |
|                                  | the settings it found, so it      |
|                                  | cannot be repeated the same way.  |
|                                  | Run its tests once from the       |
|                                  | session's own window.             |
+----------------------------------+-----------------------------------+
| Destructive confirm              | This deletes · Checked just now · |
|                                  | No Claude window is using this    |
|                                  | session · Checked again the       |
|                                  | moment you press ``<deed>`` ·     |
|                                  | Exact command · This cannot be    |
|                                  | undone.                           |
+----------------------------------+-----------------------------------+
| Close host confirm (inc 6)       | This ends · Claude in             |
|                                  | ``<project>`` · window <first 8>  |
|                                  | · Process ``<pid>`` · idle        |
|                                  | ``<age>`` · Checked just now · No |
|                                  | invariant session is using this   |
|                                  | Claude window · Checked again the |
|                                  | moment you press Close window     |
+----------------------------------+-----------------------------------+
| Result                           | Why · What happened · Show full   |
|                                  | output · Done · stopped after N s |
|                                  | · Done in N s                     |
+----------------------------------+-----------------------------------+
| Failure fallback                 | Failed, exit N.                   |
|                                  | ``<last meaningful line>``        |
+----------------------------------+-----------------------------------+
| Leftovers                        | Things that outlived their        |
|                                  | session. None of them needs you;  |
|                                  | tidy them when you like. · Claude |
|                                  | windows with no session ·         |
|                                  | Left-over folders · Show N more · |
|                                  | Close… · Remove…                  |
+----------------------------------+-----------------------------------+
| Not closeable (BUG_099)          | ``<state>`` · window <first 8> ·  |
|                                  | cannot close from here:           |
|                                  | ``<why>``, the why as in "A       |
|                                  | window that fails a close guard"  |
+----------------------------------+-----------------------------------+
| Leftover classes (inc 6)         | leftover host: Still open on the  |
|                                  | Mac · unmanaged: Open, never had  |
|                                  | a session · recently active       |
|                                  | (leftover or unmanaged): Active,  |
|                                  | no session · gone: Already closed |
|                                  | · record only · unknown: Process  |
|                                  | id not recorded (no pid), Still   |
|                                  | open on the Mac (alive, no        |
|                                  | activity known) · process ids     |
|                                  | disagree: Its process ids         |
|                                  | disagree                          |
+----------------------------------+-----------------------------------+
| New session (IDEA_030)           | New session… · Projects · Project |
|                                  | · Name · Remote Control name:     |
|                                  | ``<name>`` · First message        |
|                                  | (optional) · Claude starts with   |
|                                  | this message. Leave it empty to   |
|                                  | start without one. · Exact        |
|                                  | command and folder · Start        |
|                                  | session · N Claude windows        |
|                                  | already open here / 1 Claude      |
|                                  | window already open here / No     |
|                                  | Claude window is open here · Main |
|                                  | folder has uncommitted changes (N |
|                                  | files) / (1 file) / Main folder   |
|                                  | has no uncommitted changes /      |
|                                  | Could not tell whether the main   |
|                                  | folder has uncommitted changes ·  |
|                                  | No open session / 1 open session  |
|                                  | / N open sessions, with " · N     |
|                                  | paused" appended when nonzero     |
+----------------------------------+-----------------------------------+
| Starting card (IDEA_030)         | Starting… · Did not start · The   |
|                                  | window did not appear on the Mac  |
|                                  | within a minute; check the Mac (a |
|                                  | trust prompt or a login may be    |
|                                  | waiting). · Claude is running in  |
|                                  | a new window on the Mac. Pick it  |
|                                  | up from Remote Control on your    |
|                                  | phone as ``<name>``.              |
+----------------------------------+-----------------------------------+
| Chain line (ADR-027 inc 3)       | Chain: running ``<entry>`` /      |
|                                  | starting ``<entry>`` / paused /   |
|                                  | held / waiting / idle / cannot be |
|                                  | read, then · N queued and · N     |
|                                  | proposed when nonzero             |
+----------------------------------+-----------------------------------+
| Chain screen (ADR-027 inc 3)     | Chain · Now · Proposed · Queue ·  |
|                                  | Running ``<entry>`` / Starting    |
|                                  | ``<entry>`` / Paused / Held /     |
|                                  | Waiting / Idle / Cannot be read · |
|                                  | Nothing is queued. · ``<entry>``  |
|                                  | · ``<ref>`` · Offered, never      |
|                                  | started on its own · Triage of    |
|                                  | ``<entry>`` · Retry of            |
|                                  | ``<entry>`` · Added by you /      |
|                                  | Added by the oracle / Added by a  |
|                                  | session / Added from the backlog  |
|                                  | (inc 5) · Serves ``<item>`` ·     |
|                                  | Reproduction saw nothing (N of 2  |
|                                  | runs) · Move ``<entry>`` up… /    |
|                                  | Move ``<entry>`` down… (the icon  |
|                                  | buttons' labels) · From the       |
|                                  | queue: it starts only when you    |
|                                  | start it. · The backlog's first   |
|                                  | ready item, offered because       |
|                                  | nothing is queued. · Running in a |
|                                  | window on the Mac · Reproducing   |
|                                  | in a window on the Mac (inc 5) ·  |
|                                  | Opening its                       |
|                                  | window on the Mac · Stalled at a  |
|                                  | usage limit / Stalled on an error |
|                                  | / Stalled, then · nudged N ago /  |
|                                  | · nudged just now / · still       |
|                                  | stalled after one nudge / ·       |
|                                  | nudged once it resets / · not     |
|                                  | nudged                            |
+----------------------------------+-----------------------------------+
| Chain screen's What is going on  | The chain started ``<entry>``,    |
|                                  | ``<ref>``, and follows it until   |
|                                  | its session ends. · The chain is  |
|                                  | opening a window on the Mac for   |
|                                  | ``<entry>``, ``<ref>``. · The     |
|                                  | chain is paused. ``<who>``        |
|                                  | Nothing starts on its own until   |
|                                  | you resume it. · The plan's       |
|                                  | weekly usage holds the chain, so  |
|                                  | queued work waits. ``<the hold>`` |
|                                  | · 1 entry is queued. It starts    |
|                                  | when nothing else runs in         |
|                                  | ``<project>``. / N entries are    |
|                                  | queued. The next one starts when  |
|                                  | nothing else runs in              |
|                                  | ``<project>``. · Nothing is       |
|                                  | queued in ``<project>``. ·        |
|                                  | invariant cannot read this        |
|                                  | project's chain now. Who paused   |
|                                  | it: It was paused by hand. / A    |
|                                  | session reported that it is       |
|                                  | blocked or needs you. / A triage  |
|                                  | failed, so nobody is left to      |
|                                  | judge the failure. / It was       |
|                                  | paused for a reason Technical     |
|                                  | details names.                    |
+----------------------------------+-----------------------------------+
| Chain cards (ADR-027 inc 3)      | Proposed · Still stalled · Not    |
|                                  | nudged · One nudge did not move   |
|                                  | it. Continue types once more;     |
|                                  | Retry and Close end its window. · |
|                                  | It could not be nudged: its       |
|                                  | Terminal tab was not found.       |
|                                  | Continue, Retry or Close. · It    |
|                                  | could not be nudged: typing into  |
|                                  | its tab failed. Continue, Retry   |
|                                  | or Close. · The chain is paused · |
|                                  | Chain paused · Every project ·    |
|                                  | The weekly usage cannot be read · |
|                                  | The weekly usage is over the cap  |
|                                  | · Held · No reading yet: the      |
|                                  | status line that records it is    |
|                                  | not installed. / The last reading |
|                                  | has no weekly figure. / The last  |
|                                  | reading is N old., then Nothing   |
|                                  | starts on its own until a fresh   |
|                                  | reading arrives; Go ahead lets    |
|                                  | the chain start queued work until |
|                                  | then. · N% of the week is used,   |
|                                  | at or over the cap of N%. Nothing |
|                                  | starts on its own until it falls; |
|                                  | a start by hand still runs.       |
+----------------------------------+-----------------------------------+
| Chain's destructive sheet        | This ends · Claude in             |
|                                  | ``<project>`` · window <first 8>  |
|                                  | · Process ``<pid>`` · idle        |
|                                  | ``<age>`` / Its window has        |
|                                  | already closed; nothing is ended  |
|                                  | · Checked just now · It is still  |
|                                  | the chain's current start, and    |
|                                  | still stalled · Checked again the |
|                                  | moment you press ``<deed>`` · On  |
|                                  | the Mac, for every project (the   |
|                                  | greenlight's place)               |
+----------------------------------+-----------------------------------+
| Chain's Technical details        | Chain start ``<id>`` · state      |
|                                  | ``<state>`` · session ``<id>`` ·  |
|                                  | window ``<name>`` · Paused by     |
|                                  | ``<by>`` since ``<when>``:        |
|                                  | ``<reason>`` · ``<entry>``        |
|                                  | ``<ref>`` · done / failed:        |
|                                  | ``<reason>`` · Queue error:       |
|                                  | ``<error>`` · Ledger error:       |
|                                  | ``<error>``; the usage card's:    |
|                                  | Weekly usage N% · five-hour N% ·  |
|                                  | cap N% · Read at ``<when>`` / No  |
|                                  | reading recorded · Go ahead given |
|                                  | ``<when>``                        |
+----------------------------------+-----------------------------------+
| Notifications (ADR-027 inc 4)    | Notifications · Alerts on this    |
|                                  | device · Turn on · Turn off ·     |
|                                  | Asking this device… · On: the     |
|                                  | Mac's alerts and the chain's      |
|                                  | notices reach this device. · On,  |
|                                  | but the last one did not arrive:  |
|                                  | ``<why>``. · Off. Turn them on to |
|                                  | get the Mac's alerts and the      |
|                                  | chain's notices here as well. ·   |
|                                  | The Mac cannot send them:         |
|                                  | invariant's oracle extra is not   |
|                                  | installed there. · They need the  |
|                                  | page over HTTPS, which the Mac is |
|                                  | not serving yet. · The Mac cannot |
|                                  | read where it keeps them. · Add   |
|                                  | this page to your Home Screen,    |
|                                  | then turn them on from there. ·   |
|                                  | This browser cannot receive them. |
|                                  | · This browser blocks them for    |
|                                  | this page; allow them in its      |
|                                  | settings. · That did not work:    |
|                                  | ``<error>``                       |
+----------------------------------+-----------------------------------+
| Back                             | Sessions                          |
+----------------------------------+-----------------------------------+
| Technical details                | Session ``<id>`` · state          |
|                                  | ``<state>`` · lane                |
|                                  | ``<methodology>``:``<phase>``;    |
|                                  | Host ``<id>`` · process id        |
|                                  | ``<pid>`` / process id not        |
|                                  | recorded / process ids disagree:  |
|                                  | ``<source>`` ``<pid>`` (<alive,   |
|                                  | gone or unknown>), …; in a store  |
|                                  | project (ADR-014 D5, increment    |
|                                  | 4b): Docs lock · holds ``<unit>`` |
|                                  | · <age> · queue ``<ids>`` ·       |
|                                  | stale: <why>; Docs lock · queued  |
|                                  | for ``<unit>`` at position N      |
|                                  | behind ``<id>``                   |
+----------------------------------+-----------------------------------+
| The oracle out of date (BUG_089) | Card: kicker Session Oracle · The |
|                                  | oracle is out of date · Not read: |
|                                  | ``<names>``. Technical details:   |
|                                  | Started from ``<digest>``,        |
|                                  | installed ``<digest>`` · Rules    |
|                                  | this build lacks: ``<ids>`` ·     |
|                                  | ``<project>``: ``<load error>`` · |
|                                  | Restart by hand: invariant oracle |
|                                  | install, and invariant oracle     |
|                                  | install --web for this page       |
+----------------------------------+-----------------------------------+
| Alerts that reach no device      | Card: kicker Session Oracle ·     |
| (BUG_237)                        | Alerts reach no device · Alerts   |
|                                  | lost · Lost on ``<names>``. Open  |
|                                  | this page there and turn them on  |
|                                  | again in Settings. · Settings.    |
|                                  | Row: Alerts · No device gets      |
|                                  | them. Turn them on in Settings. / |
|                                  | You turned them off on every      |
|                                  | device. / The last one did not    |
|                                  | arrive on ``<names>``. Where the  |
|                                  | Mac cannot offer them, its reason |
|                                  | above in place of the way to      |
|                                  | Settings; the card and its screen |
|                                  | then add: To see why, run on the  |
|                                  | Mac: invariant oracle status. (or |
|                                  | invariant doctor). Screen: The    |
|                                  | service that brings alerts to     |
|                                  | ``<names>`` ended them. · Nothing |
|                                  | on the Mac can turn them on       |
|                                  | again: that is done on the        |
|                                  | device. (not where the Mac cannot |
|                                  | offer them)                       |
+----------------------------------+-----------------------------------+
| Settings, on a device that lost  | This device stopped getting       |
| its alerts (BUG_237)             | alerts. If you do nothing, what   |
|                                  | asks for you shows here only when |
|                                  | you open this page. Turn them on  |
|                                  | again below. (Or the Mac's reason |
|                                  | above.)                           |
+----------------------------------+-----------------------------------+
| A filed question (BUG_236)       | Its own words · Answer… · Answer  |
|                                  | ``<n>``… · And ``<n>`` more,      |
|                                  | under Details. · Its window waits |
|                                  | for your answer too: <the prompt> |
|                                  | · Conversation. Step: Answer      |
|                                  | its question · Opens it whole in  |
|                                  | the new app. / Answer its         |
|                                  | questions · Each opens whole in   |
|                                  | the new app.                      |
+----------------------------------+-----------------------------------+

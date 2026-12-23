Actions from the page
=====================

A card in needs you or problems whose step is ``run`` or ``terminal`` has a
primary button named from the wording table ("Re-run tests…", "Merge…",
"Resume…"), and so does the step in its detail. An ``info`` step, a row with no
step and a step the table does not know have none. A row waiting on a prompt
has no step button: since ADR-029 increments 3, 5 and 6 it carries "Reply…"
or "Answer…" instead, which opens the session's conversation rather than a
step's confirm, and one whose prompt cannot be read opens its detail
(ADR-009 D8). The actions are
the TUI's, under the TUI's rules (ADR-007 D18, ADR-008 D8–D13):

+----------------------------------+----------------------------------+
| Step                             | What happens                     |
+==================================+==================================+
| press the button                 | ``GET /api/confirm``: the server |
|                                  | scans afresh, finds the row by   |
|                                  | its key, derives the step and    |
|                                  | answers ``refusal``'s reason, or |
|                                  | the ``info`` text, or the TUI's  |
|                                  | confirm lines and a nonce, with  |
|                                  | ``words``:                       |
|                                  | ``panel.confirm_words``, the     |
|                                  | sheet's title, sentence, deed,   |
|                                  | the command as one shell line,   |
|                                  | the place in plain words, the    |
|                                  | exact folder, each added         |
|                                  | variable and a terminal's launch |
|                                  | line (previewed once). The       |
|                                  | bottom sheet shows the question, |
|                                  | the command with Copy, the rest  |
|                                  | behind "Exact folder and         |
|                                  | environment", the deed over      |
|                                  | Cancel, which is focused, and    |
|                                  | the nonce counting down; at zero |
|                                  | the deed is disabled and "Look   |
|                                  | again" asks for a new confirm. A |
|                                  | destructive step                 |
|                                  | (``session teardown``) lists     |
|                                  | what it deletes, puts Cancel     |
|                                  | first and the command behind     |
|                                  | "Exact command". Nothing has run |
+----------------------------------+----------------------------------+
| press the deed ("Run tests",     | ``POST /api/act`` with           |
| "Merge", "Open window")          | ``{row, nonce}`` and nothing     |
|                                  | else. The nonce is spent; the    |
|                                  | server scans again, checks every |
|                                  | refusal again and that the step  |
|                                  | is the one confirmed             |
|                                  | (``command_of``, which for a     |
|                                  | masked value includes the        |
|                                  | recorded run it is read from),   |
|                                  | reserves the row, writes the     |
|                                  | audit start line, and answers    |
|                                  | 202 with a job. A thread runs    |
|                                  | ``Actions.perform``, which joins |
|                                  | a masked value's real value from |
|                                  | that run into the child's        |
|                                  | environment ("Confirm-first      |
|                                  | actions" above)                  |
+----------------------------------+----------------------------------+
| afterwards                       | the sheet polls ``/api/job``     |
|                                  | every second until the job is    |
|                                  | done, then shows its ``words``   |
|                                  | (``panel.result_words``: "Done   |
|                                  | in N s", "Failed, exit N",       |
|                                  | "Opened in a new window"), for a |
|                                  | failure a "Why" panel with       |
|                                  | ``words.why``, and the output's  |
|                                  | last 64 KiB, unchanged, behind a |
|                                  | closed "Show full output". The   |
|                                  | state loop keeps refreshing      |
|                                  | throughout, and ``/api/state``   |
|                                  | carries the device's last 20     |
|                                  | jobs, which a session's detail   |
|                                  | lists under "Recent", so a       |
|                                  | reload still shows the result    |
+----------------------------------+----------------------------------+

**A chain action** (ADR-027 increment 3) takes the same three steps. Its
button names a chain key, ``<project key>|chain:<action>[:<entry>]``, in
place of a row key; the server derives its ``invariant`` argv from a fresh
chain read (``oracle/chainview``) instead of a row's recommendation, and
keys its job by the project's chain, so one chain action runs per project at
a time. "The chain on the phone" below has the rest.

**Copy.** The detail's step and every confirm carry Copy, which puts
``panel.copy_line`` on the clipboard: ``shlex.join`` of the argv, its pinned
variables leading as ``NAME=value``. It runs nothing and spends no nonce. A
line with a masked variable is not the command that runs, so it is a shell
comment that says so, "# Not runnable as shown, NAME masked: …", and pasting
it runs nothing (BUG_093). Over
plain HTTP the clipboard is not available, so the command is shown and
selected instead (ADR-009 D5).

+----------------------------------+----------------------------------+
| Refused when                     | Answer                           |
+==================================+==================================+
| the row waits on a prompt, the   | the confirm shows the reason and |
| argv is not ``invariant``, the   | offers no deed; an action is a   |
| cwd does not exist, the kind is  | 409 with it                      |
| unknown                          |                                  |
+----------------------------------+----------------------------------+
| the nonce is unknown, spent,     | 403; it is spent either way      |
| expired, another device's or     |                                  |
| another row's                    |                                  |
+----------------------------------+----------------------------------+
| the step changed since the       | 409                              |
| confirm, the row is gone, the    |                                  |
| row's last action still runs,    |                                  |
| four already run                 |                                  |
+----------------------------------+----------------------------------+
| no ``Origin``, a foreign one     | 403, before the body is read     |
| (another host, port or scheme:   |                                  |
| an ``http://`` origin on the     |                                  |
| HTTPS page), or                  |                                  |
| ``Sec-Fetch-Site`` other than    |                                  |
| ``same-origin``                  |                                  |
+----------------------------------+----------------------------------+
| the audit start line cannot be   | 503; nothing ran                 |
| written                          |                                  |
+----------------------------------+----------------------------------+

**The audit log.** ``<oracle home>/web/actions.log``, owner-only from
creation. It gets a JSON line when an action starts and one when it ends:
when, which device, which row, the kind, the ``argv`` and ``cwd``, and at the end
the exit status, whether it succeeded and how long it took. It holds no
token, nonce, environment or output. It is a record, not derived state, so
it lives in ``web/``. The format is in :doc:`state_model.md </architecture/state_model>`,
"User-level state".

**What the server never does.** It does not run an ``argv``, ``cwd`` or
environment a client sent, and it does not trust the snapshot for an action.
It does not answer a permission prompt, and it does not run a step on a row
that waits on one. Both hold for the action routes. ADR-029's talk routes
do answer prompts, under their own fingerprint, receipt and confirm
("Shipped: answering a question" and "Shipped: answering a permission
prompt" below); the action routes keep this rule.

**The listener.** Each connection reads with a 10-second socket timeout,
carries at most 40 headers (431 past that), and at most 32 are served at
once. More are closed unanswered. A malformed ``Content-Length`` is a 400
(ADR-008 D14).

As built in increment 4
-----------------------

The home-screen app (ADR-009 D10). Where the build decided what this page
left open:

+------------------------+---------------------------------------------+
| Question               | As built                                    |
+========================+=============================================+
| The app's name         | "Session Oracle", short name and            |
|                        | home-screen title "Oracle", both in         |
|                        | ``panel.WORDS`` (``app_name``,              |
|                        | ``app_short_name``)                         |
+------------------------+---------------------------------------------+
| The manifest           | ``/manifest.webmanifest``:                  |
|                        | ``display: standalone``, ``id``,            |
|                        | ``start_url`` and ``scope`` ``/``,          |
|                        | ``background_color`` and ``theme_color``    |
|                        | the ``bg`` token (``#0B0C0E``), and the     |
|                        | 192- and 512-pixel icons. Linked from the   |
|                        | panel only, with                            |
|                        | ``crossorigin="use-credentials"``           |
+------------------------+---------------------------------------------+
| The icon               | The summary strip's four accents            |
|                        | (``accent-needs``, ``accent-problem``,      |
|                        | ``accent-working``, ``accent-idle``) as a   |
|                        | two-by-two grid of rounded tiles on the     |
|                        | ``bg`` ground, all of it inside the central |
|                        | circle of radius 0.4 a maskable icon keeps. |
|                        | Drawn by ``webpage.icon`` as an 8-bit RGB   |
|                        | PNG with ``zlib``, edges smoothed from the  |
|                        | tiles' signed distance; deterministic, no   |
|                        | file, no dependency. Sizes 180              |
|                        | (``apple-touch-icon``), 192 and 512, each   |
|                        | at its own path                             |
+------------------------+---------------------------------------------+
| The iOS tags           | ``apple-mobile-web-app-capable``, status    |
|                        | bar ``black-translucent`` (the page draws   |
|                        | under it and pads by the top inset),        |
|                        | ``apple-mobile-web-app-title``, and         |
|                        | ``theme-color`` the ``bg`` token. On the    |
|                        | panel only; the "not paired", pairing and   |
|                        | message pages carry none of the app's head  |
+------------------------+---------------------------------------------+
| Safe areas             | ``viewport-fit=cover`` on every page, so    |
|                        | ``env(safe-area-inset-*)`` is not zero; the |
|                        | body pads by all four insets plus its       |
|                        | margins, and the bottom sheet pads by the   |
|                        | bottom inset plus 34 px and by the side     |
|                        | insets plus 16 px                           |
+------------------------+---------------------------------------------+
| The token              | Unchanged (ADR-008 D4): the manifest and    |
|                        | icon routes answer a paired device and      |
|                        | nobody else, and read nothing from the      |
|                        | machine                                     |
+------------------------+---------------------------------------------+
| Pairing inside the app | The "not paired" page links "Enter a        |
|                        | pairing code" to ``/pair``, which is inside |
|                        | the app's scope, so a code from             |
|                        | ``oracle web pair`` can be typed in the     |
|                        | standalone app itself                       |
+------------------------+---------------------------------------------+

The two iOS checks of ADR-009 D10 could not be made on a device in this
increment. The user made both on an iPhone on 2026-10-25: the four-tile icon
appeared on the home screen (iOS sends the cookie for the touch icon), and
the home-screen app opened without asking to pair again (it shares Safari's
pairing). The token rule stands unchanged.

As built in increment 5
-----------------------

Failure reasons (ADR-009 D9). Where the build decided what this page left
open:

+----------------------------------+----------------------------------+
| Question                         | As built                         |
+==================================+==================================+
| Where the reason is made         | ``webactions.evidence`` reads    |
|                                  | the job's kept output (the same  |
|                                  | tail "Show full output" shows)   |
|                                  | for two facts: the last line     |
|                                  | that starts with ``invariant:``  |
|                                  | at the start of a line, which is |
|                                  | the line the CLI writes for an   |
|                                  | error it raised, and the last    |
|                                  | meaningful line.                 |
|                                  | ``panel.why_words`` words them,  |
|                                  | so the sentence's every word is  |
|                                  | in the panel's table.            |
|                                  | ``webactions.summarise`` joins   |
|                                  | the two, once, when the job      |
|                                  | ends; the job keeps it as        |
|                                  | ``words.why``                    |
+----------------------------------+----------------------------------+
| What counts as invariant's own   | Only ``invariant: <message>`` at |
| line                             | the very start of a line, after  |
|                                  | colour codes are removed; an     |
|                                  | indented one, or another prefix  |
|                                  | such as ``myinvariant:``, is the |
|                                  | target's text. The last such     |
|                                  | line wins, and only its first    |
|                                  | line is read, so a multi-line    |
|                                  | message (a discovery's shell     |
|                                  | script) never reaches the        |
|                                  | sentence                         |
+----------------------------------+----------------------------------+
| The causes the table words       | A discovery that produced        |
|                                  | nothing: "invariant could not    |
|                                  | get a value for ``<key>``: its   |
|                                  | discovery found none, or could   |
|                                  | not choose between several."     |
|                                  | (BUG_093: a discovery that       |
|                                  | refuses to guess between         |
|                                  | several, such as several booted  |
|                                  | simulators, produces nothing     |
|                                  | too, and the sentence used to    |
|                                  | hide that.) A discovery that     |
|                                  | timed out: "invariant ran out of |
|                                  | time finding a value for         |
|                                  | ``<key>``." Any other own line   |
|                                  | is quoted, not reworded:         |
|                                  | "invariant said: ``<message>``"  |
+----------------------------------+----------------------------------+
| The fallback                     | "Failed, exit N.                 |
|                                  | ``<last meaningful line>``", or  |
|                                  | "Failed. ``<line>``" when there  |
|                                  | is no exit status (a timeout, a  |
|                                  | command that could not start, a  |
|                                  | window that did not open, a      |
|                                  | runner that raised). Output with |
|                                  | nothing in it reads "… It        |
|                                  | printed nothing."; output that   |
|                                  | is all noise reads "… See the    |
|                                  | full output."                    |
+----------------------------------+----------------------------------+
| The last meaningful line         | Not blank, not a traceback's     |
|                                  | header, frame, source line or    |
|                                  | caret line, not "During handling |
|                                  | of the above exception…", not a  |
|                                  | progress bar (block characters,  |
|                                  | ``[=====>   ]``, a trailing      |
|                                  | ``[ 50%]``, \`45%                |
+----------------------------------+----------------------------------+
| Its length                       | At most 160 characters of the    |
|                                  | quoted line, ending in "…" when  |
|                                  | cut                              |
+----------------------------------+----------------------------------+
| Success, and a running job       | ``words.why`` is empty, and the  |
|                                  | sheet draws no "Why" panel       |
+----------------------------------+----------------------------------+
| The sheet                        | The "Why" panel is an inset      |
|                                  | block under the headline,        |
|                                  | labelled from ``WORDS.why``,     |
|                                  | with the sentence as text; "Show |
|                                  | full output" stays closed under  |
|                                  | it, and the output is unchanged  |
|                                  | (the existing 64 KiB tail)       |
+----------------------------------+----------------------------------+
| The headline                     | Unchanged from increment 3       |
|                                  | ("Failed, exit N", "Failed");    |
|                                  | the mockup's "The tests did not  |
|                                  | start" would name a cause the    |
|                                  | output does not state            |
+----------------------------------+----------------------------------+

As built for BUG_093: the session's own re-run
----------------------------------------------

The phone's "Re-run tests…" re-runs the session's own scoped tests, with the
values its own run found (oracle.md, "``oracle/recommend``"). Where the build
decided what this page left open:

+----------------------------------+--------------------------------------------+
| Question                         | As built                                   |
+==================================+============================================+
| What runs                        | ``invariant pipeline test --id <session>`` |
|                                  | with each selector of the session's newest |
|                                  | scoped run, in its folder, with            |
|                                  | ``INVARIANT_<KEY>`` for each value that    |
|                                  | run's discovery resolved. The session      |
|                                  | rides in the argv, never in the            |
|                                  | environment (IDEA_042), so the Copy line   |
|                                  | starts with ``invariant`` unless a         |
|                                  | discovery value leads it. Never the whole  |
|                                  | suite                                      |
+----------------------------------+--------------------------------------------+
| A value the privacy patterns     | Shown masked everywhere the panel shows    |
| flag                             | it: the confirm's "Exact folder and        |
|                                  | environment", the Command line and Copy,   |
|                                  | and the detail's Copy. The real value      |
|                                  | reaches only the command's own             |
|                                  | environment, when it runs, read from the   |
|                                  | one run that was confirmed                 |
+----------------------------------+--------------------------------------------+
| The Copy line with a masked      | A shell comment, "# Not runnable as shown, |
| value                            | ``<names>`` masked: ``<line>``": pasted,   |
|                                  | it runs nothing, since the line shown is   |
|                                  | not the command that runs                  |
+----------------------------------+--------------------------------------------+
| A value nothing flags            | Shown as before, ``NAME=value``            |
+----------------------------------+--------------------------------------------+
| Nothing to replay                | No button on the card or in the detail;    |
|                                  | the detail's "What is going on" ends with  |
|                                  | the reason, from the "No re-run offered"   |
|                                  | fixed strings                              |
+----------------------------------+--------------------------------------------+
| The step's sentence              | "Runs the tests this session last ran in   |
|                                  | ``<project>``, in its own folder and with  |
|                                  | its own settings, …": "test suite" was no  |
|                                  | longer true                                |
+----------------------------------+--------------------------------------------+
| The audit log                    | Unchanged: the argv and cwd, and no        |
|                                  | environment                                |
+----------------------------------+--------------------------------------------+

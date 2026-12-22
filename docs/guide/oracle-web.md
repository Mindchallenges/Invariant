# The oracle on your phone

The Session Oracle can show its dashboard on your phone: which session needs
you, what each one recommends, and a button for each step it can run, which
asks you to confirm first. The page is served by your Mac and reached over
your own Tailscale network, so session data never leaves your devices and
nothing on the public internet can reach it. It is served over HTTPS at your
Mac's Tailscale name, `https://<mac name>.<tailnet>.ts.net:7341/`, with a
Let's Encrypt certificate Tailscale issues, so the phone's browser shows it as
secure.

This page sets it up end to end. The decisions behind it are in ADR-008, and
the design is in [the oracle's architecture page](../architecture/oracle.rst).

## What is changing

The page is being redesigned as a mobile control panel (IDEA_027, ADR-009).
The setup on this page stays the same: Tailscale, the LaunchAgent, pairing,
and confirm-first actions.

Shipped so far, the plain-language panel ("Using the page" below):

- The first screen leads with a strip of counts (need you, problems,
  working, leftovers), and each count jumps to its group. Sessions that need
  you come first.
- Cards use plain words, such as "Waiting for your permission" or "52 tests
  failing", instead of engine state names, paths and process ids. Those
  stay one tap away, under "Technical details" in a session's own view.
- A session has a detail view, and any command can be copied.
- A confirm opens from the bottom of the screen. It says in one line what
  will happen, shows the command, and hides the exact folder and environment
  behind a toggle.
- The page can be added to the home screen as an app, with its own icon, and
  opens full screen without the browser's bars ("6. Add it to your home
  screen" below).
- A failed action says why in one sentence, with the full output behind
  "Show full output" ("Running a step" below).
- A leftover Claude window can be closed from the Leftovers screen, with
  its Terminal tab, after a confirm that names it ("Closing a leftover Claude
  window" below).
- A new Claude session can be started on the Mac, with Remote Control on, in
  any registered project ("Start a new session" below).
- Each project's chain of sessions (ADR-027) is on the phone: what needs
  you about it is a card under Needs you, and each project's row opens its
  Chain screen, where the queue can be reordered and trimmed, a proposal
  started, the chain paused or resumed, and a stalled session answered
  ("The chain" below).

Still to come:

- Cleaning up stranded sessions and left-over folders, each confirmed first.
  Each lists what it deletes and checks again that nothing is using it when
  you press the button.

The page answers Claude's questions and permission prompts from a session's
conversation. A permission answer always goes through a sheet that names the
exact choice and the session, and every "always allow" given from a phone is
listed under **Phone rules**, where you can remove it (step 5). The design is
in [the control panel's design page](../architecture/oracle-panel.rst).

## What you need

- A Mac with invariant installed (see [Installation](installation.md)).
- Tailscale on the Mac and on the phone, both signed in to the same tailnet,
  with MagicDNS on (it is by default) and HTTPS Certificates turned on (step 2).
- Optionally, the watcher agent (`invariant oracle install`). Without it the
  page still works: it scans on each refresh and says "watcher not running".
  With it, the page reads the watcher's snapshot and you also get macOS
  notifications.

## 1. Install Tailscale

Install Tailscale on the Mac from tailscale.com or the Mac App Store, and
sign in. Install the Tailscale app on the phone and sign in to the same
account. Then check that the Mac has a tailnet address:

```bash
tailscale ip -4      # or, with only the app: /Applications/Tailscale.app/Contents/MacOS/Tailscale ip -4
```

It prints an address in the `100.x.y.z` range. If it prints nothing,
Tailscale is not connected yet.

## 2. Turn on HTTPS certificates

Open the Tailscale admin console in a browser, go to the DNS page, and under
HTTPS Certificates choose Enable. This is once per tailnet. It lets each
machine get a Let's Encrypt certificate for its MagicDNS name; invariant asks
Tailscale for the Mac's when the page starts, and renews it by itself before
it expires (every 90 days). Nothing else is configured.

One thing to know before you enable it: every Let's Encrypt certificate is
recorded in public Certificate Transparency logs, so your Mac's Tailscale
name, `<mac name>.<tailnet>.ts.net`, becomes publicly visible. The name
reaches nothing off your tailnet, and no session data, address or path is
published. If you would rather not publish the name, rename the Mac in
Tailscale first, or leave HTTPS off: the page then works over plain HTTP, with
a red warning on it.

## 3. Install the page

```bash
invariant oracle install            # the watcher, if you do not have it yet
invariant oracle install --web      # the page, always on: a second LaunchAgent
invariant oracle status             # both agents, and where the page serves
```

`install --web` writes `~/Library/LaunchAgents/dev.invariant.oracle.web.plist`
and loads it. The agent starts at login and is restarted if it stops. It
serves on port 7341. Pass `--port N` to choose another, and run `install
--web` again to change it later; the new install replaces the old one.

The page binds only your Mac's Tailscale address, never every interface. If
Tailscale is not up when you log in, the agent waits and binds as soon as
Tailscale connects. If the address changes, or Tailscale goes away and comes
back, the agent follows it. When the certificate is due, the agent renews it
and the next connection gets the new one. You do not need to restart
anything.

`invariant oracle status` should end with lines like these:

```text
  web agent    installed, loaded, port 7341 (~/Library/LaunchAgents/dev.invariant.oracle.web.plist)
  web python   ok  ~/.local/share/uv/tools/invariant/bin/python
  web page     serving https://<mac name>.<tailnet>.ts.net:7341/ (pid 4242, since <time>)
  certificate  <mac name>.<tailnet>.ts.net expires <date> (in 89 days)
  devices      0 paired devices
  last action  none yet
```

`web page` says `waiting for a Tailscale address` until Tailscale connects.
`certificate` says when the certificate expires. Within its last 30 days it
adds `renewing`: the agent is asking Tailscale for the next one, and you do
nothing. If it says `NONE: serving plain http`, the page has no certificate
and the rest of the line says why; see Troubleshooting.

To serve the page by hand instead, in a terminal, run `invariant oracle web`.
It stops with Ctrl-C, and it refuses to start when Tailscale is not up. It
asks Tailscale for the certificate once when it starts.

A page served by hand is not a test of the agent. `invariant oracle web` run
in a terminal inherits that terminal's environment: your `PATH`, your
`INVARIANT_HOME`, and a `TERM`. The agent gets only what its plist sets, and
launchd sets no `TERM`. The Tailscale app's command-line tool starts its GUI
instead of answering when `TERM` is missing, so invariant gives every program
it asks for addresses or a certificate `TERM=dumb` when there is none. When
the hand-run page works and the agent does not, the difference is in that
environment: read `invariant oracle status` and the agent's log, not the
terminal's output.

## 4. Pair your phone

Every device must be paired once. Nothing else gets past the "not paired"
page.

```bash
invariant oracle web pair --name phone
```

It prints a code and the link to open:

```text
pairing code for phone: ABCDE-FGHJK
  it works once, for 5 minutes
  open on the device, while the page is served ('invariant oracle install --web', or 'invariant oracle web'):
    https://<mac name>.<tailnet>.ts.net:7341/pair?code=ABCDE-FGHJK
```

Before the Mac has a certificate, the link is plain HTTP, one per tailnet
address: `http://<tailnet address>:7341/pair?code=…`.

Open the link on the phone, with Tailscale connected there, and press "Pair
this device". The phone keeps a cookie from then on, and the page opens. The
code works once and expires after five minutes (`--ttl` changes that).
Opening the link alone pairs nothing, so a chat app's link preview cannot use
it up.

You can type the address by hand instead: open
`https://<mac name>.<tailnet>.ts.net:7341/pair` and enter the code. Use the
name, not the `100.x.y.z` address: the certificate names the Mac's name, so
the address gets a certificate warning and then only a "not this server"
page. To open the page like an app, add it to the home screen (step 6).

**A phone paired before HTTPS.** A cookie belongs to the name or address it
was set on. A phone paired at the `100.x.y.z` address has no cookie for the
Mac's name, so it shows "not paired" there once: run `pair` again and open
the new link. A page you left open over plain HTTP moves itself to the https
name on its next refresh.

## 5. List and revoke devices

```bash
invariant oracle web devices          # each device's id, name and when it paired
invariant oracle web revoke <id>      # forget one device
invariant oracle web rules            # every "always allow" given from a phone
invariant oracle web rules remove <id>   # take one out of Claude's settings
```

A revoked device's next request gets only the "not paired" page, and the
other devices keep working. To pair it again, run `pair` again. Revoke a
device you have lost before anything else. Without Tailscale it cannot reach
the page anyway, but a found phone may still be signed in to your tailnet.
Revoking also drops the messages that device left waiting, and prints the
"always allow" rules it added, each with its `rules remove` line: they stay
in Claude's settings until you remove them, since you may rely on them. A
rule you already removed at the Mac is reported as gone and dropped from the
list. Rules added at the Mac are never listed.

## 6. Add it to your home screen

The page installs as an app: its own icon (four coloured tiles, the colours
of the strip's counts, on black), full screen without the browser's bars,
dark to the edges, with nothing hidden under the notch or the home bar. It is
the same page from the same Mac, under the same pairing, so it shows and
does exactly what the browser tab does.

On an iPhone:

1. Pair the phone in Safari first (step 4), so the page opens.
2. In Safari, on the page, tap Share, then Add to Home Screen. The name
   offered is "Oracle"; change it if you like, and tap Add.
3. Open it from the home screen.

On Android, Chrome's menu offers Install app or Add to Home screen on the
same page.

**If the app opens on "not paired".** On an iPhone the app added to the home
screen kept Safari's pairing when this was checked, so it opens on the panel
straight away. If yours does open on "not paired" (another browser or
device, or a pairing that was revoked), pair it from inside the app:

1. On the Mac, run `invariant oracle web pair --name phone-app` (any name;
   it is a second device in `oracle web devices`).
2. In the app, tap "Enter a pairing code", type the code it printed, and tap
   "Pair this device". Do not tap the pairing link in a message: a link
   opens in Safari, not in the app.

The app then opens on the panel, and stays paired as Safari does. Revoking
it is the same as any device (step 5).

**What has been checked.** On an iPhone (2026-10-25) the panel added to the home
screen showed its four-tile icon and opened without asking to pair again.
The manifest, the icons, the full-screen tags, the safe-area padding and
pairing from the "not paired" page are also tested in invariant's suite. The
icon and the manifest are served only to a paired device, like the page.

## The Local Network permission prompt

The first time the page listens on the tailnet address, macOS may ask
whether Python may "find devices on your local network". The prompt names the
Python interpreter that serves the page, not invariant and not Tailscale.
macOS asks this of any program that uses the network beyond the Mac itself,
and a listening socket on the Tailscale interface counts.

Allow it, or the phone cannot connect: the page shows as serving on the Mac,
but the phone's browser times out. You can change the answer later in System
Settings > Privacy & Security > Local Network, where the entry is the Python
interpreter (it may be listed as `python3` or by its version). The agent and
`invariant oracle web` use the same interpreter, so one answer covers both.

## Using the page

**Sessions** is the first screen. Under its title, "Live · updated N s ago"
says how fresh the rows are. It turns red and reads "Stale" once they are
older than three refresh intervals, which means the watcher stopped or the
page cannot reach the Mac. The page refreshes itself every few seconds and
keeps trying after a failure, saying so under the title. When the Mac comes
back (after a restart of the agent, a reboot or a Tailscale reconnect), the
page recovers by itself. Switching back to the tab, or unlocking the phone
with it open, makes it read again at once, and so does the round Refresh
button.

A red line under the title saying the page is served over plain HTTP means
the Mac has no HTTPS certificate yet; it says why. The page still works.
Once the Mac gets a certificate, a page left open over plain HTTP moves
itself to the https name on its next refresh.

**The strip** counts what needs you, the problems, what is working and the
leftovers. Tap a count to jump to its group. A count of 0 still shows.

**The groups**, in order:

| Group | What is in it |
|---|---|
| Needs you | A Claude window waiting for your permission or your answer ("Waiting for you" when only Claude's own status says it is waiting), and finished sessions ready for review or to merge |
| Problems | Failing tests, a check that refused a step, no progress for a while, a broken hook, a Claude window that closed without saying so, a session whose folder is gone, a project that cannot be read |
| Working | Claude is working on it, and nothing above holds. A turn that has gone quiet for an hour, or that Claude itself says is over, is not working |
| Idle | Every other live session: waiting for your next message, paused, merged and ready to clean up |

A card in Needs you or Problems shows its project, how long the condition
has lasted, the session's title, its state in plain words and, when there is
one, a button for its next step ("Re-run tests…", "Merge…", "Resume…") next
to Details. A card waiting for your answer or your permission has an
"Answer…" button that opens the session's conversation at the prompt, and
its note is the prompt's first line; one the page cannot read says "Can't
read this prompt here — use the Mac." and opens its details. Working and
idle sessions are one-line cards; tap one for its details.

**Answering a permission prompt.** The conversation shows what Claude asks
to use, what it asks, and one button per choice, in the prompt's own words.
A choice opens a sheet that names it, the session and, for "don't ask again",
the exact rule it adds to the project's Claude settings; nothing is sent
until you press its button, and there is no Undo after it. Choices that last
only while the window is open (accept edits, auto mode) say so. A prompt
raised by one of Claude's helper agents, such as a web fetch, or for a tool
the page does not know, is answered on the Mac.

**What Claude last said.** While a session's Claude window is open, its card
shows the start of Claude's last message: up to three lines under "Claude"
on a full card, one line on a one-line card and on a window's row under
Leftovers. The session's details show it whole under **Last message**, with
the message of yours it answers above it under "You"; a long one shows its
start and "Show all". The text is shown exactly as written, as plain text,
only to a paired device, and the oracle keeps no copy of it anywhere. A
window with nothing from Claude yet, or whose transcript the oracle cannot
read with certainty, shows nothing there rather than something wrong.

**The conversation.** "Open conversation", at the end of a session's
details, shows its Claude window's recent conversation: your messages under
"You", Claude's replies under "Claude", and each thing Claude did as one
short line ("Ran git status", "Edited src/…/web.py"), newest at the bottom,
at most the last 40. It updates itself every couple of seconds while you
look at it; if you have scrolled up, "New messages" takes you down. A very
long message ends "Cut here: the rest is on the Mac". A conversation the
oracle cannot read with certainty says "Can't read this session here — use
the Mac." rather than showing anything wrong. After a minute with the
page in the background, every message is cleared from the page, and it
reads them again ("Reading again…") when you come back.

**Sending a message.** Under a conversation whose Claude window runs in a
Terminal tab on the Mac, type in the box at the bottom and tap Send. For
five seconds it reads "Sending… · Undo": Undo takes it back and nothing
reaches the Mac. Then the Mac types it into that tab, once the tab has been
still for a few seconds with nothing half-typed in it, and it reads
"Delivered" when Claude has received it. While Claude is still working the
box says "sent when this turn ends", and the message waits as "Queued"
(Cancel takes it back) until Claude is done. Nothing is ever sent twice:
when the Mac cannot confirm that Claude received it, it says "Not confirmed
— check the session on the Mac" and alerts you, and when the session moved
on, someone is typing on the Mac, or the window is not a Terminal tab with
Claude in it, it is not sent and says why. Messages
starting with "!", "#" or "&", and a slash command that opens a menu, are
sent from the Mac; other slash commands are sent; Stop interrupts a
running turn, and questions and permission prompts are answered in the
conversation. A card waiting for you with no
question or permission recorded has a "Reply…" button that opens the
conversation with the box ready. The Mac's audit log records each message's
device, time, length and fingerprint, never its words.

**A session's details** say what is going on in a sentence or two, what
Claude last said, the suggested next step with its button and a Copy button, "Recent" (the
session's dated events and your own actions on it, newest first), and
"Technical details", closed until you open it: the session id, its state and
lane, its folder, and each Claude window's id and process id. Back, or the
phone's back gesture, returns to where you were in the list.

**Leftovers** are the Claude windows with no session and the left-over
folders that need nothing from you. The tile or the card at the bottom of
the list opens them. The first three of each kind show, then "Show N more".
Each Claude window says what it is: "Still open on the Mac" (its session
ended and it has been idle an hour or more), "Open, never had a session",
"Active, no session" (used in the last hour, or mid-turn by Claude's own
status), "Already closed ·
record only", "Process id not recorded", or "Its process ids disagree". A
window that can safely be closed has a "Close…" button. A window gets
"Attach…" instead only when it is the one open window the project's one
session without a window could take; when several windows could all take
that session, each gets "Close…". Removing left-over folders comes later.

**Closing a leftover Claude window.** "Close…" opens a red sheet: "Close this
Claude window?", and "Ends Claude in this window, then closes the Terminal
tab." Under "This ends" it names the project, the window (the first 8
characters of its Claude session id), the process id and how long it has
been idle. "Checked just now" says no invariant session uses the window, and
that this is checked again when you press the button. The exact command is
behind "Exact command". Cancel is first; the red "Close window" acts. You can
reopen the conversation later with `claude --resume` on the Mac.

When you press it, the Mac checks everything again: the process is still
that Claude window (same process, same start, same terminal) and no session
uses it. If anything changed, nothing is done and the sheet says why. Then
it asks Claude to end and waits up to 10 seconds. It never forces Claude: if
Claude does not exit, the sheet says "Claude did not exit; nothing else was
done", and the window stays. Once Claude has ended, the Terminal tab it ran
in is closed when only its shell is left there, with the window when that
was its only tab. Under "What happened" the sheet says how it ended:
"Claude ended, and its Terminal tab closed.", "Claude ended, and no
Terminal tab is left on …" (a window the oracle or a handoff opened closes
by itself when its Claude ends), or "Claude ended; the window was left open
because …" (something else runs in the tab, or the window is not
Terminal's: Remote Control, VS Code, iTerm).
Only a window offered "Close…" can be closed: one whose process id is
unknown or disputed, one used in the last hour, and one another project's
session may be using are left alone.

**Running a step.** The button opens a sheet from the bottom. It asks the
question ("Re-run the tests?"), says in one sentence what happens and what
it does not touch, and shows the command, with Copy, and where it runs in
plain words. "Exact folder and environment" opens to show the exact folder
and each variable it adds. Nothing runs until you press the button named for
the deed ("Run tests", "Merge", "Open window"); Cancel is selected when the
sheet opens. The confirm lasts two minutes and counts down; once it expires,
"Look again" asks the Mac afresh. The result appears in the same sheet:
"Done in N s", or "Failed, exit N", with the command's output behind "Show
full output".

**Why it failed.** A failed step adds a "Why" line above the output. It names
a cause only when invariant itself wrote one, such as "invariant could not
find a value for destination_id." or "invariant said: the merge gates
refused this session — nothing has been merged". Otherwise it says "Failed,
exit N." and the output's last meaningful line, skipping blank lines,
traceback frames and progress bars: for a test run, usually its summary
("1 failed, 3 passed in 0.12s"); for a crash, the exception ("ValueError:
bad config"). A step that timed out or could not start reads "Failed." and
what the Mac said, such as "timed out after 600s". The line never guesses
a cause the output does not state, so when it only quotes a line, open
"Show full output" for the rest. A step that resumes a session opens a Terminal window on the
Mac, whether or not anyone is at it, and you can pick that session up from
Claude Code's Remote Control on the phone. Every action is logged on the Mac
in `~/.invariant/web/actions.log`, and `oracle status` shows the last one.

**Start a new session.** "New session…" at the top of the Sessions screen
opens a sheet for starting a new Claude window on the Mac, with Remote
Control on, so you can pick it up on the phone. Each project also has its own
"New session…" under **Projects** at the bottom of the list, which opens the
same sheet with that project already chosen. Only projects invariant knows
are listed: ones where you ran `invariant init`, started a session, or ran
`invariant oracle projects add`.

The sheet says what happens: "A new Terminal window on the Mac runs Claude
with Remote Control in <project>'s main folder." Under it:

- **Project**, to choose another.
- **Name**, the window's label, set to the time ("1026-0049") until you
  change it. The line under it shows the full name the window gets, the
  project and the label, such as `invariant-1026-0049`: that is the name
  Remote Control lists it by. If a window already uses that name, a `-2` is
  added.
- **First message**, optional. Claude starts with it, as if you had typed it.
- **Checked just now**: how many Claude windows are already open in that
  project, and whether its main folder has uncommitted changes. These are
  for your information; neither stops the start.
- **Exact command and folder**, closed: the `claude` line that will run, with
  Copy, and the folder it runs in.

Each time you change a field, the sheet asks the Mac again, and "Start
session" waits a moment for the answer, so what starts is always what the
sheet shows. If the Mac refuses (a name with no letter or digit, a first
message that starts with `-`, a project that is no longer registered), the
sheet says why in red and keeps what you typed. Nothing runs until you press
"Start session"; Cancel is selected when the sheet opens, and the confirm
lasts two minutes, like any other.

Claude starts in its normal permission mode. The page never offers to skip
permission prompts: each prompt of the new window waits for you, in its
conversation on the page or in Remote Control. No invariant session is created in advance;
Claude starts one when the work begins, as in any window.

After you press it, the start shows as a card at the top of **Working**: the
project, the name, and "Starting…". Once the Mac sees the new window (usually
within a few seconds), the card becomes that window's row, under its name;
tap it for its details. If the window has not appeared after a minute, the
card says "Did not start" and why. Every start is logged on the Mac in
`~/.invariant/web/actions.log`, with the line it ran.

The same start is `n` in `invariant oracle tui` on the Mac, and `invariant
oracle start-session <project>` on its command line; all three ask the same
questions and refuse the same things.

**The chain.** When the oracle starts each project's next session itself
(ADR-027), the phone shows that chain and lets you steer it. Under
**Projects** each project's row has a line such as "Chain: running Q4 · 3
queued" (or paused, held, waiting, idle, starting soon, reopening, stuck, not running). Tap the row for its **Chain**
screen:

- **What is going on**, in a sentence, with "Pause chain…" (nothing more
  starts on its own until you resume it) or "Resume chain…".
- **Now**: the session the chain started and is following. When it has
  stalled, "Continue…" types one more "continue" into its window, "Retry…"
  closes its window and starts the same work afresh, and "Close…" closes its
  window and marks the work failed. The stalled session itself stays, for
  you to land or abandon.
- **When its window is gone**: the Mac reopens the window of unfinished work
  by itself, three times at most, further apart each time ("Reopening Q4"). To
  keep a window closed, pause the chain. When three tries did not hold it says
  "Stuck on Q4", and "Resume chain…" has it tried again.
- **When nothing is running** and work is queued, the next work starts by
  itself after ten quiet minutes ("Starting soon"), unless the chain is
  paused. A Claude window you have open in the project holds it, and the
  screen names that window; hours or a cap you set hold it too, and it says
  which. When two entries in a row did not start it says
  "Not running", and "Start…" starts one by hand.
- **Proposed**: work the chain offers rather than starting on its own, each
  with "Start…".
- **Queue**: the work waiting, in order, each entry with an up and a down
  arrow and "Remove…".

What needs you about the chain is also a card under **Needs you**: a
proposal ("Start…"), a stalled session one nudge did not move or that could
not be nudged ("Continue…", "Retry…", "Close…"), a paused chain ("Resume
chain…"), and, for every project at once, the weekly usage when it cannot be
read ("Go ahead…", which lets the chain start queued work until a fresh
reading arrives) or is over the cap (no button: wait for it to fall, or
start work by hand).

Every one of these asks first, on the same sheet as any step, with the
command it runs; Retry and Close use the red sheet, since they close a
window. If the queue changed on the Mac between the sheet and your press,
nothing moves and the sheet says why: open it again. The same actions are
`invariant queue move`, `queue remove` and `invariant oracle chain
start|pause|resume|greenlight|continue|retry|close` on the Mac.

**Signatures** lets you give a ruling on a guideline with a passkey on
this device instead of at a terminal on the Mac: register the passkey, add
it once at a terminal, then sign each request a waiting command or agent
files. How, step by step, is in [Signed rulings](signed-rulings.md).

**Copy** puts the exact command on the clipboard, with any variable it needs
in front, so you can run it in a terminal of your own. Copying runs nothing.
Over plain HTTP the phone does not allow the clipboard, so the command is
shown and selected for you to copy.

## Troubleshooting

Start with `invariant oracle status` and `invariant doctor`. When the page's
agent is installed, `doctor` has rows for it: `oracle web interpreter`,
`oracle web page`, `oracle web certificate` once the agent has reported
on its certificate, and `oracle talk` while the page runs. The agent's log
is `~/.invariant/oracle/web.log`.

| What you see | Why, and what to do |
|---|---|
| `web page  waiting for a Tailscale address` | Tailscale is not connected on the Mac. Connect it, and the page binds within about 10 seconds. |
| `web page  waiting: cannot listen on … port 7341: …` | Another program holds the port, or a hand-run `invariant oracle web` does. Stop it, or reinstall on another port: `invariant oracle install --web --port 7342`. The agent retries every 10 seconds. |
| `web page  NOT running` | The process that served the page is gone. If `web agent` says `NOT loaded`, run `invariant oracle install --web` again. Otherwise read the log. |
| `certificate  NONE: serving plain http; … HTTPS Certificates look off …` | HTTPS Certificates are not enabled for your tailnet. Enable them on the DNS page of the Tailscale admin console (step 2). The agent asks again every 10 minutes, so the page moves to https by itself; `invariant oracle install --web` restarts it at once. |
| `certificate  NONE: … did not print JSON; it said: The Tailscale GUI failed to start …` | Tailscale's command-line tool started its GUI instead of answering, which it does when `TERM` is missing. invariant gives it `TERM=dumb` whenever there is none, so you should not see this. If you do, either the agent is still running an invariant from before that was added (upgrade it, then run `invariant oracle install --web` to restart the agent), or the tool does not accept `TERM=dumb` either: file a bug with the line from `invariant oracle status`. |
| `certificate  NONE: serving plain http; …` with another reason | Tailscale did not answer, or refused. The reason is Tailscale's own. Check that Tailscale is connected, then wait 10 minutes or reinstall the agent as above. Meanwhile the page works over plain HTTP, with a red warning at its top. |
| `certificate  … last renewal failed: …` | The certificate is still valid and still served; the agent keeps asking every hour. `doctor` fails once fewer than 14 days remain. Fix what the reason says. |
| The phone warns that the certificate does not match | You opened the `100.x.y.z` address. Open the `*.ts.net` name instead, or the link `pair` prints. |
| `oracle talk` warns: `could not read …` with a Claude Code version | A Claude Code update changed a shape the page reads, so the sessions it met it in show "Can't read this session here — use the Mac", with send and answer off and Stop still offered. Use those sessions on the Mac. An invariant that knows the new shape reads them again; until then, file a bug with the row's text (it names the shape and the version, never the conversation). The row only warns, and clears 24 hours after the page last met the shape. |
| `web python  MISSING` | The interpreter in the plist was moved or reinstalled, for example by `uv tool upgrade`. Run `invariant oracle install --web` to point the agent at the current one. |
| The phone times out, but the Mac says serving | Allow Local Network for Python (see above). Check that Tailscale is connected on the phone, and that the address on the phone matches the one `status` prints. |
| The phone shows "not paired" | The device was revoked, its cookie was cleared, or it is a different browser. Pair it again. |
| The home-screen app shows "not paired" | It may not share Safari's pairing. Pair it from inside the app: run `pair` on the Mac and tap "Enter a pairing code" (step 6). If it was revoked while open, swipe it away in the app switcher and open it again to reach that page. |
| The home-screen icon is a picture of the page or a letter, not four tiles | The device was not paired in that browser when you added it, so the icon request got nothing. Pair in the browser first, then remove the icon and add it again. The app works the same either way. |
| "not this server" (421) | Over HTTPS, the browser named something other than the Mac's `*.ts.net` name, such as its address; the page names the right URL. Over plain HTTP, it was not the Mac's tailnet address or its name. Use the link `pair` prints. |
| A failed step's "Why" quotes a line instead of naming a cause | The output did not state a cause in a form invariant wrote, so the page quotes the output's last meaningful line rather than guess. Open "Show full output" and read upward from the end; if the step is one you can run yourself, Copy its command from the step and run it in a terminal on the Mac. |
| "Why" says "invariant could not get a value for …: its discovery found none, or could not choose between several" | The project's manifest discovers that value with a command of its own, and the command printed nothing or failed, or refused to choose between several. Run the step in a terminal on the Mac to see the command's own message, and fix the discovery command or the condition it checks (for example, more than one simulator booted). |
| A failing session has no "Re-run tests…" | The phone re-runs only the session's own scoped tests, with the values its own run found, never a whole suite. The session's detail says which is missing. Run its tests once from the session's own window, with `invariant pipeline test --selector …`; the phone can re-run them after that. |
| A copied command starts with "# Not runnable as shown" | One of its variables holds a value your project's privacy settings flag, so the page shows it masked. The Mac uses the real value when you run the step from the page; the copied line is a comment and runs nothing. |
| A step shows "The server restarted and no longer knows this action's result" | The agent restarted while the step ran. What ran, and how it ended, if it got that far, is in `~/.invariant/web/actions.log`. |
| The pairing link names the wrong port | `pair` uses the port the page reports, else the installed one. Pass `--port` to override it. |
| Closing a window says "Claude ended; macOS has not allowed the oracle to control Terminal" | Claude has ended, but macOS did not let the page's agent control Terminal, so the tab stays open; close it by hand this once. The first close from the agent asks for the Automation permission on the Mac, and nobody may have been there to answer (the page waits 30 seconds), or it was refused (error -1743). On the Mac, open System Settings > Privacy & Security > Automation, find the app that runs the oracle (the Python the agent runs, or the terminal you started `oracle web` from), and turn on Terminal under it. If it is not listed, close a window from the page while you are at the Mac and answer the prompt. |
| Closing a window says "nothing was done: …" | Something changed between the confirm and the button: the window closed, its process is another one now, or a session started using it. Nothing was signalled. Refresh the page; the Leftovers screen shows what is there now. |
| "Claude did not exit; nothing else was done" | Claude was asked to end and was still running 10 seconds later. The page never forces it. Look at the window on the Mac: it may be busy with a turn. |
| A started session says "Did not start: The window did not appear on the Mac within a minute" | The Mac opened Terminal, but no Claude window by that name showed up. Look at the Mac: Claude may be waiting on a prompt before it starts, such as "Do you trust the files in this folder?" for a folder it has not opened before, or a login. Answer it there, and the window appears on the page by itself. If no Terminal window opened at all, see the next row. |
| A started session says "Did not start" and "invariant said: the launch did not start a successor" | Terminal did not run the line, or Claude exited at once. The full output has the exact line; run it in a terminal on the Mac to see Claude's own message. The first start from the page's agent may also need the Automation permission for Terminal (see the Automation row above). |
| "invariant said: no claude on PATH to start" | The page's agent cannot find `claude`. Its `PATH` is the one its plist sets, and `install --web` adds the folder `claude` was in when you ran it. Run `invariant oracle install --web` again from a terminal where `claude` works, so the agent gets that folder. |
| A project is not in the New session list | Only registered projects are offered. Run `invariant oracle projects add` in that project on the Mac (or `invariant init` if it has no manifest yet); `invariant oracle projects list` shows what is registered. A project whose folder lost its manifest is refused with a pointer to `invariant oracle projects prune`. |
| "the window would now be named …-2, not …" | Another Claude window took the name between the sheet and the button. Nothing was started; open the sheet again, and it shows the name the window would get now. |
| A leftover window has no "Close…" | It was used in the last hour, Claude says it is working or waiting for you, its process id is not known or two sources disagree on it, it was started outside this project, or another project's session lists it. These are left alone on purpose. A window waiting for you is in Needs you, not the Leftovers. |

## Remove it

```bash
invariant oracle uninstall --web      # the page only; the watcher stays
invariant oracle uninstall            # both agents
```

Both remove the plist and the page's status file. Paired devices and the
action log are records, so they are kept: re-installing brings the same
devices back. The certificate is kept too, in `~/.invariant/web/tls/`. To
forget all of them as well, delete `~/.invariant/web/`.

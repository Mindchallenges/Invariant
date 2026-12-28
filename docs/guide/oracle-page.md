# Using the oracle's page

What each screen and button of the page does, once your phone is paired. Setting
it up, and what to do when it does not load, is in [The oracle on your
phone](oracle-web.md). It is the page from before [the oracle's app](oracle-app.md), which
opens now: tap "Old page" at the top of the app to get here, and "New app" to go back.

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

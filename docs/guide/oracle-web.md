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

What opens at your page's address is [the oracle's app](oracle-app.md) now. The
setup on this page is the same for it: Tailscale, the LaunchAgent, pairing, the
home screen, and confirm-first actions.

The page you had before stays, behind "Old page" at the top of the app. This is
what it has ("Using the page" below):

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
  "Show full output" ("Running a step" in [Using the oracle's
  page](oracle-page.md)).
- A leftover Claude window can be closed from the Leftovers screen, with
  its Terminal tab, after a confirm that names it ("Closing a leftover Claude
  window" there).
- A new Claude session can be started on the Mac, with Remote Control on, in
  any registered project ("Start a new session" there).
- Each project's chain of sessions (ADR-027) is on the phone: what needs
  you about it is a card under Needs you, and each project's row opens its
  Chain screen, where the queue can be reordered and trimmed, a proposal
  started, the chain paused or resumed, and a stalled session answered
  ("The chain" there).

Still to come:

- Cleaning up stranded sessions, each confirmed first. It lists what it
  deletes and checks again that nothing is using it when you press the button.
- Left-over folders of finished tasks and build caches, removed by themselves
  after you said yes once to each kind. Other large files are only shown, and
  go to the Trash when you press the button; you empty the Trash yourself.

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
screen kept Safari's pairing when this was checked, so it opens Oracle
straight away. If yours does open on "not paired" (another browser or
device, or a pairing that was revoked), pair it from inside the app:

1. On the Mac, run `invariant oracle web pair --name phone-app` (any name;
   it is a second device in `oracle web devices`).
2. In the app, tap "Enter a pairing code", type the code it printed, and tap
   "Pair this device". Do not tap the pairing link in a message: a link
   opens in Safari, not in the app.

The app then opens Oracle, and stays paired as Safari does. Revoking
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

What each screen and button does is on a page of its own, [Using the oracle's
page](oracle-page.md). Giving a ruling there with a passkey is in [Signed
rulings](signed-rulings.md).

## Troubleshooting

Start with `invariant oracle status` and `invariant doctor`. When the page's
agent is installed, `doctor` has rows for it: `oracle web interpreter`,
`oracle web page`, `oracle alerts`, which says whether any paired device
gets alerts, `oracle web certificate` once the agent has reported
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
| "Alerts reach no device" on the page, or `oracle alerts` warns | No paired device gets alerts any more: the push service dropped its subscription, or they were never turned on. Open the page on the device, go to Settings and turn on "Alerts on this device". Until then an agent's question shows on the page and on the Mac alone. When one ended, and why, is in `~/.invariant/web/actions.log` (`alerts-ended`). |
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

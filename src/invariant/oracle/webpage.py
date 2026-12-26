"""The HTML the oracle's web server sends: the control panel and three small pages.

The panel (IDEA_027, ADR-009) is one page with its screens drawn in it, the
overview, a session's detail, the leftovers, a project's chain and a
session's conversation, and bottom sheets for a confirm and its result. Everything is inline, so the page needs nothing but
the Mac it came from: no CDN, no font, no image; the few icons are inline SVG.
The script and the style carry the response's nonce, which the
Content-Security-Policy ``oracle/web`` sends is the only thing it lets run.
The script builds every element with ``textContent``, never ``innerHTML``, so
a row's text is never read as markup.

**It holds no vocabulary** (ADR-009 D3). Every word it shows comes from
``oracle/panel``: the fixed strings are embedded here as ``WORDS``, and the
rest arrives with every read of ``/api/state``. The script groups, counts and
words nothing; it draws what the view says.

**It always refreshes** (ADR-008 D6). The script fetches ``/api/state`` on a
timer, not with a meta refresh. A failed fetch backs off, the interval
doubled per failure, capped at :data:`MAX_BACKOFF`, and the loop never stops.
When the page is looked at again (it becomes visible, regains focus, is
restored, or the network comes back) a backoff is cut short and it reads at
once. The freshness line says ``Live · updated N s ago`` and turns red,
``Stale``, once the rows are older than three intervals. A refresh redraws the
screen the person is on and keeps the open detail, the open disclosures and
the scroll position; an open sheet is not redrawn at all.

**It acts only on a second, explicit confirm** (ADR-008 D8–D12, ADR-009 D6).
A card's primary button fetches ``/api/confirm`` and shows the step as a
bottom sheet: the question, one sentence, the command with Copy, the exact
folder and environment behind a toggle, and the deed button over Cancel,
which holds focus. The sheet counts the nonce down and disables the deed when
it expires. Only the deed posts ``/api/act``, carrying the row key and the
nonce and nothing else; the result is polled from ``/api/job``.

**It starts a new session only on the same kind of confirm** (IDEA_030,
ADR-009 D16). "New session…" at the head of "Projects" (the top bar's until
ADR-043 increment 2), and each project's shortcut there, open a sheet with the project picker, the label, the first
message, the two facts and the exact command, all from
``/api/start/confirm``; every edit asks the Mac again, after a pause, and the
deed waits for its answer, so what is posted to ``/api/start`` (the project
and the nonce) is exactly what the sheet last showed. A start is then a card
under Working until its window appears.

**It shows each project's chain** (ADR-027 increment 3, ruling 15). A
project's row under "Projects" carries its chain line and opens its Chain
screen, a view inside the page like the detail: what the chain is doing, with
Pause or Resume; the chained start it follows, or the window waiting for work
(ADR-038 increment 2, which withdrew the stall's Continue, Retry and Close);
the proposals, each with Add to queue…, Start now… and Dismiss… as the read
offers them (ADR-043 increment 5); and the queue, each entry with
move up, move down and Remove. The chain's cards under Needs you carry their
actions; past three a project's proposals are one row that opens its Chain
screen. Every one of them opens the same confirm sheet as a row's step, by
the action's key (ruling 14).

**It lets this device opt in to web push** (ADR-027 increment 4, ruling
17). Where the Mac offers push, the Settings screen has a Notifications row:
what this device gets, and one pill, "Turn on" or "Turn off". The script
registers the service worker (:func:`service_worker`, served at
:data:`WORKER_PATH`) and, on the tap, subscribes with the key the view
carries, so the browser's own permission prompt is the confirm; the
subscription goes to the Mac and nothing else. A browser without the push
API, an iPhone outside the home-screen app and a blocked permission are
each said in words from ``WORDS``.

**It signs a ruling** (ADR-037 increment 1, ADR-043 increment 2). Each open
signing request is the first card under Needs you: the project, a plain
title, "Waiting for your signature", what cannot go on without it, and
"Sign…", which calls ``navigator.credentials.get`` with the request's
challenge, and "Decline…". The card opens the request's screen: what it
does, who asks and why, every line the signature covers, "Sign with your
passkey", "Decline…" and what follows each. Where signing cannot be offered
(plain HTTP, no passkeys) the card says why and offers Decline… alone.

**It has a Settings screen** (ADR-043 increment 2), opened from the header:
this device's passkey row with "Register…", which takes a name and calls
``navigator.credentials.create``, and each pending registration's line to
run at a terminal; the Notifications row; the Phone rules row; and how long
reviews are kept. Since ADR-037 increment 3 a registration a key of its own
name may approve carries "Approve…", which signs the approval's challenge
with ``navigator.credentials.get`` (ADR-037 D12, D15). The passkey's own
sheet is the confirm. A decline (ADR-037 increment 8, D30) is an optional
note, then "Decline", no passkey. Increment 5's verdict card was retired by ADR-040 increment 5 (D10):
every request is a ruling's.

**It shows what needs nothing** (ADR-043 increment 3, D1, D5). After
Projects, the "Nothing here needs you" list: each row a title over a line,
opening the screen it names (the Reviews screen, the Leftovers screen). The
Reviews screen names the landings worth a look, three cards then "<n> more",
and counts the rest by period, each period opening in place to its
landings; the Chain screen carries the same Reviews row. Nothing is kept in
the browser, posted, acknowledged or held.

**A landing has a screen of its own** (ADR-043 increment 4), opened from a
Worth a look card or a period's row: that nothing is asked, what did not pass
first with the ruling it landed under, then what passed by title, read from
``/api/review`` when it opens. A passed rule opens in place to its note, what
it cites and, where the read offers it (ADR-040 D9), "Overturn…" with its
note field: the confirm sheet ``/api/confirm`` answers for the key and the
note, and the action as any. Ids, the commit and the stamps sit under
Technical details. Back returns to the Reviews screen as it was left; a
landing that leaves the read says so where it was.

**It opens a window in Terminal** (ADR-042 D4, increment 5). A detail whose
view carries ``attach`` draws "Open in Terminal…" under "Open conversation";
a tap opens the confirm sheet ``/api/confirm`` answers for its key, and the
action is any action's.

**It shows a live window's last message** (ADR-029 increment 1, ADR-009
D17). A card carries Claude's last text in an inset block under "Claude",
three lines at most on a full card and one on a compact card or a leftover
window's row; the detail's "Last message" shows the prompt it answers under
"You", then the text whole, folded behind "Show all" when the view says it is
long. Every word of it is set with ``textContent``, so markup in it is shown
as its characters; a row with none draws nothing in its place.

**It shows a live window's conversation** (ADR-029 increment 2, ADR-009
D17). "Open conversation" in a session's detail opens its Conversation
screen, a view inside the page like the detail: the kicker, the title and the
chips, then the turns from ``/api/session``, oldest first, newest at the
bottom: the person's under "You" on a quiet card, Claude's under "Claude" on
a card, a tool call as one monospace line, a cut text ending "Cut here: the
rest is on the Mac", all set with ``textContent``. While it is open and the
page visible it asks again every :data:`CONVERSATION_INTERVAL` seconds with
the last cursor, backing off on a failure. It opens at the bottom and stays
there as turns arrive, unless the person scrolled up; then "New messages"
floats at the foot and scrolls down. A read that stopped at a shape the host
does not know shows "Can't read this session here — use the Mac." above the
newer turns; a gone window says so in place of them.

**It drops every session's text in the background** (ADR-009 D17). Once the
page has been hidden for :data:`BACKGROUND_DROP` seconds, the read state (the
view, with its excerpts) and the open conversation are cleared from the
screen and from memory, keeping only how fresh the last read was; coming
back shows "Reading again…" until the next read. A drop the timer missed,
because the browser suspended it, is made on return.

**It follows the page to HTTPS** (ADR-008 D23): a state fetch answered with a
redirect it did not follow reloads the page.

**It installs as a home-screen app** (ADR-009 D10). The panel links a web app
manifest (:func:`manifest`) with ``crossorigin="use-credentials"``, so the
browser fetches it with the device's cookie, and a 180-pixel touch icon; the
manifest names 192- and 512-pixel ones. The icons are drawn here
(:func:`icon`), PNGs written with ``zlib`` from the tokens, never fetched or
shipped as files. ``oracle/web`` serves both, only to a paired device. Every
page covers the whole screen (``viewport-fit=cover``) and pads by
``env(safe-area-inset-*)``, and so does the bottom sheet.

The loop, the small helpers and every screen's drawing are the ``ORACLE``
object, which touches no page: each draw function takes the view and an
element builder, so the suite drives all of it under ``node`` or ``jsc``.
"""

from __future__ import annotations

import json
import re
import struct
import zlib
from collections.abc import Mapping
from functools import cache
from html import escape

from .watcher import DEFAULT_INTERVAL, STALE_INTERVALS

#: The longest wait between two refreshes after failures, in seconds.
MAX_BACKOFF = 60.0

#: How often an open conversation asks again, in seconds (ADR-029 D11).
CONVERSATION_INTERVAL = 2.0

#: How long the page may be hidden before it drops every session's text, in
#: seconds (ADR-009 D17).
BACKGROUND_DROP = 60.0

#: The tokens of docs/architecture/oracle-panel.rst, "Tokens", declared once.
_TOKENS = """
:root {
  color-scheme: dark;
  --bg: #0B0C0E; --bg-under-sheet: #050506;
  --surface-card: #16181B; --surface-quiet: #121417; --surface-sheet: #17191C;
  --surface-inset: #0F1113; --surface-button: #1F2226; --surface-pill: #23262A;
  --tile-idle: #1A1C1F; --border: #24272B; --grabber: #3A3E44;
  --text: #F2F3F5; --text-secondary: #A4AAB0; --text-tertiary: #C4C9CE;
  --chevron: #8A9097; --link: #8FC1FF; --link-pressed: #B9D8FF; --live: #4ADE80;
  --accent-needs: #FFC266; --tile-needs: #2B2114; --chip-needs: #3A2A12;
  --accent-problem: #FF8F85; --tile-problem: #2A1716; --chip-problem: #3A1A18;
  --accent-working: #8FC1FF; --tile-working: #14202D; --chip-working: #142436;
  --accent-idle: #C4C9CE; --chip-idle: #23262A;
  --accent-primary: #2563EB; --accent-destructive: #B91C1C; --tick-ground: #13261A;
  --font: -apple-system, system-ui, "Segoe UI", sans-serif;
  --mono: ui-monospace, Menlo, monospace;
}
"""


def token(name: str) -> str:
    """A colour token's value, as :data:`_TOKENS` declares it: the one source."""
    found = re.search(rf"--{re.escape(name)}:\s*(#[0-9A-F]{{6}});", _TOKENS)
    if found is None:
        raise KeyError(name)
    return found.group(1)


_STYLE = _TOKENS + """
* { box-sizing: border-box; overflow-wrap: normal; word-break: normal; }
[hidden] { display: none !important; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15px/22px var(--font);
       padding: calc(16px + env(safe-area-inset-top)) calc(16px + env(safe-area-inset-right))
                calc(34px + env(safe-area-inset-bottom)) calc(16px + env(safe-area-inset-left)); }
button { font: inherit; color: inherit; border: 0; background: none; cursor: pointer;
         -webkit-tap-highlight-color: transparent; }
a { color: var(--link); text-decoration: none; }
a:active, .link:active { color: var(--link-pressed); }
h1, h2, p { margin: 0; }
#top { display: flex; flex-direction: column; gap: 8px; margin-bottom: 20px; }
.headrow { display: flex; justify-content: space-between; align-items: flex-end; gap: 12px;
           flex-wrap: wrap; }
.headtext { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
#title { font-size: 32px; line-height: 38px; font-weight: 700; letter-spacing: -0.4px; }
#top.sub #title, #top.sub #refresh, #top.sub #settings, #top.sub #newapp { display: none; }
.headbtns { display: flex; gap: 8px; align-items: center; flex-shrink: 0; }
.fresh { display: flex; align-items: center; gap: 6px; font-size: 13px;
         color: var(--text-secondary); }
.fresh .dot { width: 7px; height: 7px; border-radius: 4px; background: var(--live);
              flex-shrink: 0; }
.fresh.stale { color: var(--accent-problem); }
.fresh.stale .dot { background: var(--accent-problem); }
.iconbtn { width: 44px; height: 44px; border-radius: 22px; background: var(--surface-button);
           display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
#newapp { width: auto; padding: 0 16px; font-weight: 600; color: var(--text); }
.notice { border-radius: 14px; padding: 10px 14px; font-size: 14px; line-height: 20px; }
#insecure { background: var(--tile-problem); color: var(--accent-problem); font-weight: 600; }
#banner { background: var(--tile-needs); color: var(--accent-needs); }
#error { background: var(--tile-problem); color: var(--accent-problem); }
#screen { display: flex; flex-direction: column; gap: 20px; }
#screen.sub { gap: 18px; }
.strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
.tile { border-radius: 14px; padding: 10px 8px; min-height: 44px; display: flex;
        flex-direction: column; gap: 2px; }
.tile .count { font-size: 24px; line-height: 28px; font-weight: 700; }
.tile .label { font-size: 12px; font-weight: 600; }
.tile-needs { background: var(--tile-needs); color: var(--accent-needs); }
.tile-problems { background: var(--tile-problem); color: var(--accent-problem); }
.tile-working { background: var(--tile-working); color: var(--accent-working); }
.tile-leftovers { background: var(--tile-idle); color: var(--accent-idle); }
.reviews-group { display: flex; flex-direction: column; gap: 10px; }
.list.quiet-list { background: var(--surface-quiet); border: 1px solid var(--border); }
.group-worth .section-label { color: var(--accent-problem); }
.group-failed .section-label { color: var(--accent-problem); }
details.period > summary { min-height: 64px; padding: 10px 16px; font-size: inherit;
                           font-weight: inherit; color: inherit; justify-content: space-between;
                           gap: 12px; }
details.period { border-bottom: 1px solid var(--border); }
details.period:last-child { border-bottom: 0; }
.period-body { display: flex; flex-direction: column; border-top: 1px solid var(--border); }
.period-body .list-row { padding-left: 28px; }
.titled { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
details.verdict-row > summary { min-height: 56px; padding: 10px 16px; font-size: inherit;
                                font-weight: inherit; color: inherit;
                                justify-content: space-between; gap: 12px; }
.list > details.verdict-row { border-bottom: 1px solid var(--border); }
.list > details.verdict-row:last-child { border-bottom: 0; }
details.card.verdict-row > summary { min-height: 44px; padding: 0; }
.verdict-body { display: flex; flex-direction: column; gap: 8px; }
.verdict-state { display: flex; align-items: center; gap: 8px; font-size: 14px;
                 font-weight: 600; flex-shrink: 0; }
.state-live { color: var(--live); }
.state-idle { color: var(--text-secondary); }
.note.said-needs { color: var(--accent-needs); }
.inset.cited { line-height: 19px; gap: 2px; }
.overturn-label { font-size: 14px; line-height: 20px; font-weight: 600; }
.group { display: flex; flex-direction: column; gap: 10px; scroll-margin-top: 16px; }
.heading, .section-label { font-size: 13px; font-weight: 600; letter-spacing: 0.6px;
                           text-transform: uppercase; color: var(--text-secondary); }
.group-needs .heading { color: var(--accent-needs); }
.group-problems .heading { color: var(--accent-problem); }
.group-working .heading { color: var(--accent-working); }
.group-idle .heading { color: var(--accent-idle); }
.card { background: var(--surface-card); border-radius: 18px; padding: 14px 16px;
        display: flex; flex-direction: column; gap: 8px; text-align: left; width: 100%; }
.card.tap { cursor: pointer; }
.quiet-card { background: var(--surface-quiet); border: 1px solid var(--border); }
.compact { flex-direction: row; justify-content: space-between;
                            align-items: center; gap: 12px; min-height: 44px; }
.compact-text { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.meta { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.project, .kicker, .label { font-size: 12px; font-weight: 600; color: var(--text-secondary);
                            text-transform: uppercase; letter-spacing: 0.4px; }
.age { font-size: 12px; color: var(--text-secondary); flex-shrink: 0; }
.meta .project, .compact-text .project { min-width: 0; overflow: hidden;
                                         text-overflow: ellipsis; white-space: nowrap; }
.card-title { font-size: 17px; line-height: 22px; font-weight: 600; }
.note { font-size: 14px; line-height: 20px; color: var(--text-secondary); }
.body { font-size: 15px; line-height: 22px; }
.chips { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.chip { font-size: 13px; font-weight: 600; padding: 4px 10px; border-radius: 10px; }
.tone-needs { background: var(--chip-needs); color: var(--accent-needs); }
.tone-problem { background: var(--chip-problem); color: var(--accent-problem); }
.tone-working { background: var(--chip-working); color: var(--accent-working); }
.tone-idle { background: var(--chip-idle); color: var(--accent-idle); }
.buttons { display: flex; gap: 8px; margin-top: 4px; }
.btn { height: 44px; border-radius: 12px; font-size: 16px; font-weight: 600; display: flex;
       align-items: center; justify-content: center; padding: 0 12px; flex: 1; }
a.btn { text-decoration: none; }
.btn.narrow { flex: 0 0 92px; }
.btn.tall { height: 48px; font-size: 17px; }
.btn.square { flex: 0 0 48px; height: 48px; padding: 0; }
.btn.primary { background: var(--accent-primary); color: #FFFFFF; }
.btn.secondary { background: var(--surface-button); }
.btn.destructive { background: var(--accent-destructive); color: #FFFFFF; }
.btn.sheet { height: 52px; border-radius: 14px; font-size: 17px; flex: none; width: 100%; }
.btn.sheet.secondary { background: var(--surface-pill); }
.btn:disabled { opacity: 0.4; }
.chevron { color: var(--chevron); flex-shrink: 0; }
.back { display: flex; align-items: center; gap: 4px; height: 44px; font-size: 17px;
        color: var(--link); align-self: flex-start; padding: 0; }
.detail-head { display: flex; flex-direction: column; gap: 6px; }
.detail-title { font-size: 28px; line-height: 34px; font-weight: 700; letter-spacing: -0.3px; }
.step { display: flex; flex-direction: column; gap: 4px; }
.step-name { font-size: 17px; font-weight: 600; }
.list { background: var(--surface-card); border-radius: 18px; display: flex;
        flex-direction: column; }
.list-row { min-height: 64px; padding: 10px 16px; display: flex; align-items: center;
            justify-content: space-between; gap: 12px; border-bottom: 1px solid var(--border); }
.list-row:last-child { border-bottom: 0; }
.row-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.row-title { font-size: 16px; }
.row-line { font-size: 13px; color: var(--text-secondary); }
.more { min-height: 52px; padding: 0 16px; display: flex; align-items: center;
        justify-content: space-between; color: var(--link); font-size: 15px; width: 100%; }
.section-head { display: flex; justify-content: space-between; align-items: baseline;
                padding: 0 4px; }
.recent-row { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; }
.recent-row .when { color: var(--text-secondary); flex-shrink: 0; }
details.disclosure { background: var(--surface-quiet); border: 1px solid var(--border);
                     border-radius: 18px; padding: 0 16px; }
details summary { min-height: 52px; display: flex; align-items: center; font-size: 15px;
                  font-weight: 600; color: var(--text-tertiary); cursor: pointer;
                  list-style: none; }
details summary::-webkit-details-marker { display: none; }
.disclosure-body { display: flex; flex-direction: column; gap: 10px; padding-bottom: 16px;
                   font-size: 13px; color: var(--text-secondary); }
.mono { font-family: var(--mono); font-size: 13px; }
.scroll { overflow-x: auto; white-space: nowrap; }
.quiet { color: var(--text-secondary); font-size: 14px; }
#scrim { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.72); }
#sheet { position: fixed; left: 0; right: 0; bottom: 0; max-height: 92vh; overflow-y: auto;
         background: var(--surface-sheet); border-radius: 24px 24px 0 0;
         padding: 10px calc(16px + env(safe-area-inset-right))
                  calc(34px + env(safe-area-inset-bottom)) calc(16px + env(safe-area-inset-left));
         display: flex; flex-direction: column; gap: 16px; }
.grabber { width: 36px; height: 5px; border-radius: 3px; background: var(--grabber);
           align-self: center; flex-shrink: 0; }
.sheet-head { display: flex; flex-direction: column; gap: 6px; }
.sheet-title { font-size: 22px; line-height: 28px; font-weight: 700; }
.sentence { font-size: 15px; line-height: 22px; color: var(--text-tertiary); }
.inset { background: var(--surface-inset); border-radius: 14px; padding: 12px 14px;
         display: flex; flex-direction: column; gap: 10px; }
.inset.deletes, .inset.failed { background: var(--tile-problem);
                                color: var(--accent-problem); }
.inset.failed p { margin: 0; }
.signing-name .field { flex: 1; min-width: 0; }
.sign-open { display: flex; flex-direction: column; gap: 8px; text-align: left; width: 100%;
             padding: 0; }
.signed-lines { gap: 2px; }
.stacked { display: flex; flex-direction: column; gap: 10px; }
.btn.stack { height: 52px; border-radius: 14px; font-size: 17px; flex: none; width: 100%; }
.outcome-line { font-size: 14px; line-height: 20px; color: var(--text-tertiary); }
.signing-name { align-items: flex-end; }
.inset.checked, .inset.outcome { color: var(--text-tertiary); }
.inset-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.command-text { font-size: 15px; }
.pill { min-height: 44px; min-width: 44px; display: flex; align-items: center;
        justify-content: center; }
.pill span { height: 32px; padding: 0 10px; border-radius: 8px; background: var(--surface-pill);
             font-size: 13px; font-weight: 600; display: flex; align-items: center; }
.pill.row-pill { flex-shrink: 0; margin-left: auto; }
.pill.row-pill span { height: 36px; padding: 0 14px; border-radius: 10px; font-size: 15px;
                      color: var(--text); }
.sheet-toggle { border-top: 1px solid var(--border); padding-top: 4px; }
.sheet-toggle summary { min-height: 44px; font-size: 14px; font-weight: 400; }
.sheet-buttons { display: flex; flex-direction: column; gap: 10px; }
.expiry { font-size: 13px; color: var(--text-secondary); text-align: center; }
.link { color: var(--link); min-height: 44px; padding: 0 8px; display: inline-flex;
        align-items: center; }
.result-head { display: flex; align-items: center; gap: 12px; }
.mark { width: 40px; height: 40px; border-radius: 20px; display: flex; align-items: center;
        justify-content: center; flex-shrink: 0; background: var(--surface-pill); }
.mark-failed { background: var(--chip-problem); color: var(--accent-problem); }
.mark-ok { background: var(--tick-ground); color: var(--live); }
.result-title { font-size: 20px; line-height: 26px; font-weight: 700; }
pre.output { margin: 0; font: 12px/18px var(--mono); color: var(--text-secondary);
             max-height: 160px; overflow: auto; white-space: pre; }
.refused { color: var(--accent-problem); }
.field { display: flex; flex-direction: column; gap: 6px; }
.field input, .field select, .field textarea { font: 16px/22px var(--font); color: var(--text);
  background: var(--surface-inset); border: 1px solid var(--border); border-radius: 12px;
  padding: 10px 12px; min-height: 44px; width: 100%; max-width: 100%; }
.field textarea { min-height: 88px; resize: vertical; }
.start-name { font-family: var(--mono); font-size: 13px; }
button.row-text { text-align: left; align-items: flex-start; flex: 1; min-height: 44px;
                  padding: 0; }
.row-brief { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;
             overflow: hidden; }
.inset.excerpt { gap: 4px; }
.excerpt-label { font-size: 13px; font-weight: 600; color: var(--text-tertiary); }
.excerpt-text { margin: 0; font-size: 15px; line-height: 22px; color: var(--text-secondary);
                white-space: pre-wrap; overflow-wrap: break-word; }
.excerpt-text.clamp { display: -webkit-box; -webkit-line-clamp: 3;
                      -webkit-box-orient: vertical; overflow: hidden; }
.excerpt-line { font-size: 13px; line-height: 18px; color: var(--text-tertiary);
                white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.show-all { align-self: flex-start; padding: 0; }
.talk-open { flex: none; width: 100%; }
.attach-open { flex: none; width: 100%; }
.talk-title { font-size: 22px; line-height: 28px; font-weight: 700; }
.turns { display: flex; flex-direction: column; gap: 12px; }
.turn { gap: 4px; }
.turn-text { margin: 0; font-size: 15px; line-height: 22px; white-space: pre-wrap;
             overflow-wrap: break-word; }
.cut-line { font-size: 13px; line-height: 18px; color: var(--text-tertiary); }
.tool-line { color: var(--text-tertiary); line-height: 18px; }
.new-pill { position: fixed; left: 50%; transform: translateX(-50%);
            bottom: calc(24px + env(safe-area-inset-bottom)); height: 44px; border-radius: 22px;
            padding: 0 16px; background: var(--surface-button); color: var(--link);
            font-size: 15px; font-weight: 600; white-space: nowrap; }
#composer { position: fixed; left: 0; right: 0; bottom: 0; background: var(--surface-sheet);
             border-radius: 18px 18px 0 0; display: flex; flex-direction: column; gap: 6px;
             padding: 10px calc(16px + env(safe-area-inset-right))
                      calc(10px + env(safe-area-inset-bottom))
                      calc(16px + env(safe-area-inset-left)); }
main.talking { padding-bottom: 96px; }
main.talking .new-pill { bottom: calc(96px + env(safe-area-inset-bottom)); }
.composer-row { display: flex; gap: 8px; align-items: flex-end; }
.composer-input { flex: 1; font: 16px/22px var(--font); color: var(--text);
                  background: var(--surface-inset); border: 1px solid var(--border);
                  border-radius: 22px; padding: 10px 14px; min-height: 44px;
                  max-height: 132px; resize: none; overflow-y: auto; }
.send-btn { flex: 0 0 44px; width: 44px; height: 44px; border-radius: 22px;
            background: var(--accent-primary); color: #FFFFFF; display: flex;
            align-items: center; justify-content: center; padding: 0; }
.send-btn:disabled { opacity: 0.4; }
.stop-btn { flex: 0 0 44px; width: 44px; height: 44px; border-radius: 22px;
            background: var(--surface-button); color: var(--text); display: flex;
            align-items: center; justify-content: center; padding: 0; }
.stop-btn:disabled { opacity: 0.4; }
.composer-error { margin: 0; font-size: 13px; line-height: 18px; color: var(--accent-problem); }
.send { gap: 4px; }
.send-line { display: flex; flex-wrap: wrap; align-items: center; gap: 0 4px;
             font-size: 13px; line-height: 18px; }
.send-state { color: var(--text-secondary); }
.send-state.tone-working { background: none; color: var(--accent-working); }
.send-state.tone-problem { background: none; color: var(--accent-problem); }
.send-state.tone-idle { background: none; color: var(--text-secondary); }
.send-act { font-size: 13px; padding: 0 4px; }
.talk-off { margin: 0; font-size: 14px; line-height: 20px; color: var(--text-secondary); }
.asking { background: var(--tile-needs); gap: 16px; }
.asks { font-size: 13px; line-height: 18px; white-space: pre-wrap; overflow-wrap: anywhere; }
.rule-text { font-size: 15px; }
.tap-row { width: 100%; text-align: left; background: none; border: 0; color: inherit;
  font: inherit; cursor: pointer; }
.list-row.tap-row:not(:last-child) { border-bottom: 1px solid var(--border); }
.question { display: flex; flex-direction: column; gap: 8px; }
.question-text { margin: 0; font-size: 17px; line-height: 22px; font-weight: 600;
                 white-space: pre-wrap; overflow-wrap: break-word; }
.choice { height: auto; min-height: 48px; flex: none; width: 100%; flex-direction: column;
          align-items: flex-start; justify-content: center; gap: 2px; padding: 10px 14px;
          text-align: left; }
.choice.picked { background: var(--accent-primary); color: #FFFFFF; }
.choice-label { overflow-wrap: break-word; }
.choice-note { font-size: 13px; line-height: 18px; font-weight: 400;
               color: var(--text-secondary); overflow-wrap: break-word; }
.choice.picked .choice-note { color: #FFFFFF; }
.other-open, .other-send, .send-answer { flex: none; width: 100%; }
.answer-other { font: 16px/22px var(--font); color: var(--text); width: 100%;
                background: var(--surface-inset); border: 1px solid var(--border);
                border-radius: 12px; padding: 10px 12px; min-height: 44px; }
.answer-error { margin: 0; font-size: 13px; line-height: 18px; color: var(--accent-problem); }
.entry-row { flex-wrap: wrap; }
.entry-actions { display: flex; gap: 8px; align-items: center; margin-left: auto; }
.buttons.grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.buttons.grid .btn { flex: none; }
.now-actions { flex-wrap: wrap; }
.untrusted { display: flex; flex-direction: column; gap: 12px; max-width: 480px; }
form { display: grid; gap: 12px; max-width: 360px; margin-top: 16px; }
form input { font: inherit; padding: 10px; text-transform: uppercase; letter-spacing: .1em;
             min-height: 44px; }
form button { min-height: 44px; background: var(--accent-primary); color: #FFFFFF;
              border-radius: 12px; font-weight: 600; }
"""

_SCRIPT = r"""
"use strict";
const MAX_BACKOFF = __MAX_BACKOFF__;
const STALE_INTERVALS = __STALE_INTERVALS__;
const DEFAULT_INTERVAL = __INTERVAL__;
const TALK_INTERVAL = __TALK_INTERVAL__;
const DROP_AFTER = __DROP_AFTER__;
const WORDS = __WORDS__;

const ORACLE = (function () {
  function retryDelay(interval, failures) {
    if (failures <= 0) return interval;
    return Math.min(interval * Math.pow(2, failures), MAX_BACKOFF);
  }
  function ageOf(state, now) {
    if (!state.data || state.fetchedAt === null) return null;
    return state.data.freshness.age + Math.max(0, (now - state.fetchedAt) / 1000);
  }
  // The screen the page's address asks for (ADR-045 I7): what the new app cannot
  // show yet is opened here, at the right place. Any other is the overview.
  const ASKED = ["detail", "conversation", "chain", "landing", "leftovers", "signature",
                 "reviews", "settings"];
  const KEYLESS = ["leftovers", "reviews", "settings"];
  function asked(search) {
    const found = {};
    for (const part of String(search || "").replace(/^\?/, "").split("&")) {
      const at = part.indexOf("=");
      if (at < 0) continue;
      try {
        found[part.slice(0, at)] = decodeURIComponent(part.slice(at + 1).replace(/\+/g, " "));
      } catch (err) { return null; }
    }
    if (!ASKED.includes(found.open)) return null;
    if (KEYLESS.includes(found.open)) return {screen: found.open, key: null};
    return found.key ? {screen: found.open, key: found.key} : null;
  }
  function fill(template, values) {
    return String(template).replace(/\{(\w+)\}/g, (all, name) =>
      Object.prototype.hasOwnProperty.call(values, name) ? String(values[name]) : all);
  }
  function freshnessText(age, staleAfter) {
    if (age === null) return {text: WORDS.never, stale: true};
    const stale = age > staleAfter;
    return {text: fill(stale ? WORDS.stale : WORDS.live, {age: Math.round(age)}), stale: stale};
  }
  function countdown(left) {
    if (left <= 0) return {text: WORDS.expired, expired: true};
    const whole = Math.ceil(left);
    const time = Math.floor(whole / 60) + ":" + String(whole % 60).padStart(2, "0");
    return {text: fill(WORDS.expires, {time: time}), expired: false};
  }
  function makeLoop(opts) {
    const state = {failures: 0, data: null, fetchedAt: null};
    let timer = null;
    let inFlight = null;
    async function read() {
      try {
        const data = await opts.fetchState();
        state.data = data;
        state.fetchedAt = opts.now();
        state.failures = 0;
        opts.onData(data);
      } catch (err) {
        state.failures += 1;
        opts.onError(err, state.failures);
      } finally {
        const interval = state.data ? state.data.freshness.interval : opts.interval;
        timer = opts.schedule(tick, retryDelay(interval, state.failures) * 1000);
      }
    }
    function tick() {
      if (inFlight) return inFlight;
      inFlight = read().finally(() => { inFlight = null; });
      return inFlight;
    }
    // Read now, not at the end of a backoff: the page was looked at again,
    // or the network came back, and the server may be back with it.
    function wake() {
      if (inFlight) return inFlight;
      if (timer !== null && opts.cancel) opts.cancel(timer);
      timer = null;
      return tick();
    }
    return {tick: tick, wake: wake, state: state};
  }
  // A job poll's answer: show it, keep polling, or the server forgot it
  // (it restarted; the Mac's audit log still has the action).
  function jobPoll(status) {
    if (status === 200) return "show";
    if (status === 404) return "lost";
    return "retry";
  }
  function actionBody(row, nonce) {
    return JSON.stringify({row: row, nonce: nonce});
  }
  // A start names a registered project by its key and nothing else; the label
  // and the first message travel only to be confirmed, and the start itself
  // carries the project and the nonce the Mac answered with.
  function startUrl(form) {
    return "/api/start/confirm?project=" + encodeURIComponent(form.project) +
      "&label=" + encodeURIComponent(form.label) + "&prompt=" + encodeURIComponent(form.prompt) +
      (form.model ? "&model=" + encodeURIComponent(form.model) : "");
  }
  function startBody(project, nonce) {
    return JSON.stringify({project: project, nonce: nonce});
  }
  // The Mac moved the page to HTTPS: the fetch saw a redirect it did not follow.
  function moved(response) {
    return response.type === "opaqueredirect";
  }
  function clock(at, now) {
    const when = new Date(at * 1000);
    if (when.toDateString() === new Date(now).toDateString()) {
      return when.toLocaleTimeString([], {hour: "2-digit", minute: "2-digit"});
    }
    return when.toLocaleDateString([], {day: "numeric", month: "short"});
  }

  // -- drawing: h(tag, props, children) builds an element; on.* are the actions.
  const ICONS = {
    refresh: [["path", {d: "M21 12a9 9 0 1 1-2.6-6.4"}], ["path", {d: "M21 4v5h-5"}]],
    right: [["path", {d: "M9 6l6 6-6 6"}]],
    left: [["path", {d: "M15 6l-6 6 6 6"}]],
    up: [["path", {d: "M6 15l6-6 6 6"}]],
    down: [["path", {d: "M6 9l6 6 6-6"}]],
    copy: [["rect", {x: "9", y: "9", width: "11", height: "11", rx: "2"}],
           ["path", {d: "M5 15V6a2 2 0 0 1 2-2h9"}]],
    cross: [["path", {d: "M18 6L6 18"}], ["path", {d: "M6 6l12 12"}]],
    tick: [["path", {d: "M5 12l5 5 9-10"}]],
    send: [["path", {d: "M12 19V5"}], ["path", {d: "M6 11l6-6 6 6"}]],
    stop: [["rect", {x: "7", y: "7", width: "10", height: "10", rx: "2",
                     fill: "currentColor"}]],
  };
  function icon(h, name, size, stroke, cls) {
    return h("svg", {cls: cls || "icon", attrs: {
      width: size, height: size, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
      "stroke-width": stroke || "2", "stroke-linecap": "round", "stroke-linejoin": "round",
      "aria-hidden": "true"}}, ICONS[name].map((part) => h(part[0], {attrs: part[1]})));
  }
  function chips(h, list) {
    return h("div", {cls: "chips"},
             list.map((chip) => h("span", {cls: "chip tone-" + chip.tone, text: chip.text})));
  }
  function disclosure(h, ui, on, id, summary, body, cls) {
    return h("details", {cls: cls || "disclosure", open: !!ui.open[id],
                         on: {toggle: (event, node) => on.toggle(id, node.open)}},
             [h("summary", {text: summary}), h("div", {cls: "disclosure-body"}, body)]);
  }
  // A way out of a card or a detail: a link to a screen of the app (``href``,
  // BUG_236), or a button that opens one of this page's (``opens``).
  function linkButton(h, on, link, cls) {
    return link.href
      ? h("a", {cls: cls, text: link.text, attrs: {href: link.href}})
      : h("button", {cls: cls, text: link.text,
                     on: {click: (event) => on.screen(link.opens, event)}});
  }
  // A card of a row, or of the chain (ADR-027 increment 3): a chain card's
  // Details opens its project's Chain screen, and its buttons name the
  // chain action they confirm.
  function fullCard(h, ui, on, card) {
    const open = () => card.chain ? on.chain(card.chain) : on.open(card.row);
    const parts = [
      h("div", {cls: "meta"}, [h("span", {cls: "project", text: card.project}),
                               h("span", {cls: "age", text: card.age})]),
      h("div", {cls: "card-title", text: card.title}),
    ];
    if (card.chips.length) parts.push(chips(h, card.chips));
    if (card.excerpt) parts.push(excerpt(h, WORDS.claude, card.excerpt, "excerpt-text clamp"));
    if (card.note) parts.push(h("div", {cls: "note", text: card.note}));
    if (card.tap) {
      return h("div", {cls: "card tap", attrs: {role: "button", tabindex: "0"},
                       on: {click: open}}, parts);
    }
    const links = card.links || [];
    const buttons = links.map((link) => linkButton(h, on, link, "btn primary"));
    const actions = card.actions || [];
    if (card.reply) {
      buttons.push(h("button", {cls: "btn primary", text: card.reply.text,
                                on: {click: () => on.reply(card.row)}}));
    }
    if (card.answer) {
      buttons.push(h("button", {cls: "btn primary", text: card.answer.text,
                                on: {click: () => on.answer(card.row)}}));
    }
    if (card.button) {
      const target = card.button.row || card.row;
      buttons.push(h("button", {cls: "btn primary", text: card.button.text,
                                on: {click: () => on.confirm(target)}}));
    }
    actions.forEach((action, n) => buttons.push(h("button", {
      cls: "btn " + (n === 0 ? "primary" : "secondary"), text: action.text,
      on: {click: () => on.confirm(action.row)}})));
    buttons.push(h("button", {
      cls: "btn secondary" + (card.button && !actions.length ? " narrow" : ""),
      text: WORDS.details, on: {click: open}}));
    parts.push(h("div", {cls: actions.length || links.length > 1 ? "buttons grid" : "buttons"},
                 buttons));
    return h("div", {cls: card.kind === "chain" ? "card chain-card" : "card"}, parts);
  }
  // The row a project's further proposals fold into (ADR-043 increment 5): a
  // 64 px list row, its title over the project's name, opening its Chain screen.
  function foldRow(h, ui, on, card) {
    return h("div", {cls: "list"}, [h("button", {cls: "list-row tap-row fold-row",
                                                 on: {click: () => on.chain(card.chain)}}, [
      h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: card.title}),
                                    h("span", {cls: "row-line", text: card.line})]),
      icon(h, "right", 18, "2", "chevron")])]);
  }
  function compactCard(h, ui, on, card) {
    return h("button", {cls: "card compact", on: {click: () => on.open(card.row)}}, [
      h("span", {cls: "compact-text"}, [
        h("span", {cls: "project", text: card.project}),
        h("span", {cls: "card-title", text: card.title}),
        card.line ? h("span", {cls: "note", text: card.line}) : null,
        card.excerpt ? h("span", {cls: "excerpt-line", text: card.excerpt}) : null]),
      icon(h, "right", 18, "2", "chevron")]);
  }
  // A session's own text (ADR-029 increment 1): an inset block under its
  // label, set as text and never as markup (ADR-009 D17).
  function excerpt(h, label, text, cls) {
    return h("div", {cls: "inset excerpt"}, [h("span", {cls: "excerpt-label", text: label}),
                                             h("p", {cls: cls, text: text})]);
  }
  // The detail's "Last message": the prompt, then Claude's text, folded
  // behind "Show all" past the panel's length until it is opened.
  function lastMessage(h, ui, on, d) {
    const id = "last:" + d.row;
    const folded = d.last.head && !ui.more[id];
    const nodes = [h("span", {cls: "section-label", text: WORDS.last_message})];
    if (d.last.you) nodes.push(excerpt(h, WORDS.you, d.last.you, "excerpt-text"));
    const block = excerpt(h, WORDS.claude, folded ? d.last.head : d.last.claude,
                          "excerpt-text");
    if (folded) {
      block.appendChild(h("button", {cls: "link show-all", text: WORDS.show_all,
                                     attrs: {"aria-expanded": "false"},
                                     on: {click: () => on.more(id)}}));
    }
    nodes.push(block);
    return nodes;
  }
  // A start of this device: "Starting…" until its window appears, or why it did not.
  function startCard(h, ui, on, card) {
    const parts = [h("span", {cls: "project", text: card.project}),
                   h("span", {cls: "card-title", text: card.title})];
    if (card.chips.length) parts.push(chips(h, card.chips));
    if (card.line) parts.push(h("span", {cls: "note", text: card.line}));
    return h("button", {cls: "card compact start-card start-" + card.state,
                        on: {click: () => on.startJob(card)}},
             [h("span", {cls: "compact-text"}, parts), icon(h, "right", 18, "2", "chevron")]);
  }
  // A project's row: its sessions, its chain line, which opens its Chain
  // screen, and New session… when the page may start one.
  function projects(h, on, view) {
    const rows = view.projects.map((project) => {
      const lines = [h("span", {cls: "row-title", text: project.name}),
                     h("span", {cls: "row-line", text: project.line})];
      if (project.chain) lines.push(h("span", {cls: "row-line chain-line", text: project.chain}));
      const chain = view.chain && view.chain.projects[project.id];
      const text = chain
        ? h("button", {cls: "row-text chain-open", on: {click: () => on.chain(project.id)}}, lines)
        : h("span", {cls: "row-text"}, lines);
      const pill = view.start ? h("button", {cls: "pill row-pill",
        attrs: {"aria-label": WORDS.new_session + " " + project.name},
        on: {click: () => on.newSession(project.id)}}, [h("span", {text: WORDS.new_session})])
        : null;
      return h("div", {cls: "list-row"}, [text, pill]);
    });
    // "New session…" at the section's head opens the sheet with the first
    // project chosen (ADR-043 increment 2, where the header's button was).
    const start = view.start ? h("button", {cls: "pill newsession-head",
      on: {click: () => on.newSession(null)}}, [h("span", {text: WORDS.new_session})]) : null;
    return h("div", {cls: "section projects"}, [
      h("div", {cls: "section-head"},
        [h("span", {cls: "section-label", text: WORDS.projects}), start]),
      h("div", {cls: "list"}, rows)]);
  }
  // A summary tile, drawn from what it carries and never from its id: its
  // count, and the screen it opens (``opens``) in place of following its anchor.
  function tileNode(h, on, tile) {
    return h("a", {
      cls: "tile tile-" + tile.id, attrs: {href: tile.href},
      on: tile.opens ? {click: (event) => on.screen(tile.opens, event)} : null,
    }, [h("span", {cls: "count", text: tile.count}), h("span", {cls: "label", text: tile.label})]);
  }
  // A row of "Nothing here needs you" (ADR-043 increment 3): a title over a
  // line and a chevron, opening the screen it names (``opens``), never its id.
  function infoRow(h, on, row) {
    return h("button", {cls: "list-row tap-row info-row",
                        on: {click: (event) => on.screen(row.opens, event)}}, [
      h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: row.title}),
                                    h("span", {cls: "row-line", text: row.line})]),
      icon(h, "right", 18, "2", "chevron")]);
  }
  function information(h, on, info) {
    return h("section", {cls: "group information"}, [
      h("h2", {cls: "heading info-heading", text: info.heading}),
      h("div", {cls: "list quiet-list"}, info.rows.map((row) => infoRow(h, on, row)))]);
  }
  // How a card of each kind is drawn (ADR-043 increment 5): a kind named here
  // has its own drawing, any other is the full card, or the compact one in a
  // compact group. A new kind is a new entry, not a branch.
  const CARDS = {signing: signingCard, fold: foldRow, start: startCard};
  function groupCard(h, ui, on, group, card) {
    const draw = CARDS[card.kind] || (group.compact ? compactCard : fullCard);
    return draw(h, ui, on, card);
  }
  function overview(view, ui, h, on) {
    const nodes = [h("nav", {cls: "strip"}, view.tiles.map((tile) => tileNode(h, on, tile)))];
    // A group past its three folds into "<n> more", which shows the rest in
    // place (ADR-043 ruling 15); the tiles count every card.
    for (const group of view.groups) {
      const id = "group:" + group.id;
      const all = !!ui.more[id] || !group.more;
      const shown = all ? group.cards : group.cards.slice(0, group.shown);
      const parts = [h("h2", {cls: "heading", text: group.heading}),
                     ...shown.map((card) => groupCard(h, ui, on, group, card))];
      if (!all) {
        parts.push(h("button", {cls: "more", on: {click: () => on.more(id)}},
                     [h("span", {text: group.more}), icon(h, "down", 18)]));
      }
      nodes.push(h("section", {cls: "group group-" + group.id, attrs: {id: group.id}}, parts));
    }
    if (view.empty) nodes.push(h("p", {cls: "quiet", text: view.empty}));
    if ((view.start || view.chain) && view.projects && view.projects.length) {
      nodes.push(projects(h, on, view));
    }
    if (view.information) nodes.push(information(h, on, view.information));
    return nodes;
  }
  // Screen 14 · Settings (ADR-043 increment 2): this device's own settings,
  // in labelled lists; a list with nothing in it is not drawn.
  function settingsScreen(view, ui, h, on) {
    const nodes = [back(h, on), h("div", {cls: "detail-head"}, [
      h("h1", {cls: "detail-title", text: WORDS.settings}),
      h("p", {cls: "note", text: view.settings.intro})])];
    if (view.signing) nodes.push(signingSection(h, on, view.signing, ui.signing || {}));
    if (view.push) nodes.push(pushSection(h, on, view.push, ui.push || {}));
    if (view.phone_rules) nodes.push(phoneRulesSection(h, on, view.phone_rules));
    if (view.kept) {
      nodes.push(h("div", {cls: "section kept"}, [
        h("div", {cls: "section-head"},
          [h("span", {cls: "section-label", text: WORDS.settings_reviews})]),
        h("div", {cls: "list"}, [h("div", {cls: "list-row"}, [
          h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: view.kept.title}),
                                        h("span", {cls: "row-line", text: view.kept.line})])])])]));
    }
    return nodes;
  }
  // Settings' Permissions: the Phone rules row (ADR-029 increment 6), how
  // many "always allow" rules phones added, opening the screen that lists them.
  function phoneRulesSection(h, on, row) {
    return h("div", {cls: "section phone-rules"}, [
      h("div", {cls: "section-head"},
        [h("span", {cls: "section-label", text: WORDS.settings_permissions})]),
      h("div", {cls: "list"}, [
        h("button", {cls: "list-row tap-row", on: {click: () => on.phoneRules()}}, [
          h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: row.title}),
                                        h("span", {cls: "row-line", text: row.line})]),
          icon(h, "right", 18, "2", "chevron")])])]);
  }
  // Screen 10 · Phone rules: every rule a phone added, each with Remove…,
  // read from /api/rules when the screen opens.
  function rulesScreen(view, ui, h, on) {
    const data = ui.rules || {};
    const nodes = [back(h, on, WORDS.settings), h("div", {cls: "detail-head"}, [
      h("h1", {cls: "detail-title", text: WORDS.phone_rules}),
      h("p", {cls: "note", text: WORDS.phone_rules_intro})])];
    if (data.said) nodes.push(h("p", {cls: "note rules-said", text: data.said}));
    if (!data.rules) {
      nodes.push(h("p", {cls: "quiet", text: data.error
        ? fill(WORDS.phone_rules_unreadable, {error: data.error}) : WORDS.reading_again}));
      return nodes;
    }
    const rows = data.rules.map((r) => h("div", {cls: "list-row rule-row"}, [
      h("span", {cls: "row-text"}, [
        h("span", {cls: "row-title mono scroll rule-text", text: r.rule}),
        h("span", {cls: "row-line", text: fill(WORDS.phone_rule_line, {
          project: r.project, device: r.device_name, date: String(r.at || "").slice(0, 10)})})]),
      h("button", {cls: "pill row-pill", on: {click: () => on.removeRule(r.id)}},
        [h("span", {text: WORDS.remove})])]));
    // A read that failed says so and claims nothing about what is there.
    if (data.error) {
      nodes.push(h("p", {cls: "quiet", text: fill(WORDS.phone_rules_unreadable,
                                                   {error: data.error})}));
    } else if (!rows.length) {
      rows.push(h("div", {cls: "list-row"}, [h("span", {cls: "quiet",
                                                       text: WORDS.no_phone_rules})]));
    }
    if (!rows.length) return nodes;
    nodes.push(h("div", {cls: "list"}, rows));
    return nodes;
  }
  // A signing request (ADR-043 increment 2): the first card under Needs
  // you, and its own screen. ``local`` (``ui.signing``) is what only the
  // browser knows: WebAuthn, a tap in flight, the last answer per request,
  // a decline's note. A failure is a problem inset with its reason, never
  // only a line (BUG_175). Sign…'s first deed is the credential call, with
  // the challenge already in the view.
  function signingFailure(h, text) {
    return h("div", {cls: "inset failed", attrs: {role: "alert"}}, [h("p", {text: text})]);
  }
  function signingOpen(local, id) {
    return !local.busy && !(local.declined || {})[id];
  }
  function signingCard(h, ui, on, card) {
    const local = ui.signing || {};
    const said = (local.said || {})[card.request];
    let note = card.note;
    if (card.sign && !local.supported) note = WORDS.signing_unsupported;
    if (said && !said.failed) note = said.text;
    const head = h("button", {cls: "sign-open", on: {click: () => on.signature(card.request)}}, [
      h("span", {cls: "meta"}, [h("span", {cls: "project", text: card.project}),
                                h("span", {cls: "age", text: card.age})]),
      h("span", {cls: "card-title", text: card.title}),
      h("span", {cls: "chips"}, card.chips.map((chip) =>
        h("span", {cls: "chip tone-" + chip.tone, text: chip.text}))),
      h("span", {cls: "note", text: note})]);
    const parts = [head];
    if (said && said.failed) parts.push(signingFailure(h, said.text));
    const buttons = [];
    if (signingOpen(local, card.request)) {
      if (card.sign && local.supported) {
        buttons.push(h("button", {cls: "btn primary", text: WORDS.sign,
                                  on: {click: () => on.signRequest(card.request)}}));
      }
      if (card.decline) {
        buttons.push(h("button", {cls: "btn secondary", text: WORDS.signing_decline,
                                  on: {click: () => on.signatureDecline(card.request)}}));
      }
    }
    if (buttons.length) parts.push(h("div", {cls: "buttons"}, buttons));
    return h("div", {cls: "card sign-card"}, parts);
  }
  function signingRequest(view, id) {
    return ((view.signing && view.signing.requests) || []).find((r) => r.id === id) || null;
  }
  // Screen 11 · A signature: under the chip, what is asked and what follows
  // doing nothing (guideline 6); what it does, who asks and why, what the
  // signature covers, Sign and Decline, what follows each, then Technical
  // details. Decline… opens its note field under the buttons (ADR-037 D30).
  function signatureScreen(view, ui, h, on) {
    const r = signingRequest(view, ui.key);
    const s = r.screen;
    const local = ui.signing || {};
    const nodes = [back(h, on), h("div", {cls: "detail-head"}, [
      h("span", {cls: "kicker", text: s.kicker}),
      h("h1", {cls: "detail-title", text: s.title}),
      chips(h, [s.chip]),
      h("p", {cls: "note", text: s.lead})])];
    nodes.push(h("div", {cls: "card"}, [h("span", {cls: "label", text: WORDS.signature_does}),
                                        h("p", {cls: "body", text: s.does})]));
    nodes.push(h("div", {cls: "card"}, [
      h("span", {cls: "label", text: WORDS.signature_asks_heading}),
      h("p", {cls: "body", text: s.asks}),
      s.why ? h("p", {cls: "note", text: s.why}) : null]));
    nodes.push(h("span", {cls: "label", text: WORDS.signature_shown}));
    nodes.push(h("div", {cls: "inset mono scroll signed-lines"}, s.shown.map((line) =>
      h("div", {cls: "signed-line", text: line}))));
    // Once the read says signed, the line under the chip says it: a tap's own
    // "Signed" is not said twice.
    const said = (local.said || {})[r.id];
    if (said && (said.failed || !r.signed)) {
      nodes.push(said.failed ? signingFailure(h, said.text)
                             : h("p", {cls: "note", text: said.text}));
    }
    const open = !r.signed && signingOpen(local, r.id);
    const signable = view.signing.available && local.supported;
    if (open && !signable) {
      nodes.push(h("p", {cls: "note", text: view.signing.available ? WORDS.signing_unsupported
                                                                   : view.signing.line}));
    }
    const declining = (local.declining || {})[r.id];
    const stack = [];
    if (open && signable) {
      stack.push(h("button", {cls: "btn primary stack", text: WORDS.signature_sign,
                              on: {click: () => on.signRequest(r.id)}}));
    }
    if (open && declining === undefined) {
      stack.push(h("button", {cls: "btn secondary stack", text: WORDS.signing_decline,
                              on: {click: () => on.declineOpen(r.id)}}));
    }
    if (stack.length) nodes.push(h("div", {cls: "stacked"}, stack));
    if (open && declining !== undefined) {
      const field = h("input", {cls: "signing-note-input", value: declining, attrs: {
        type: "text", maxlength: "280", "aria-label": WORDS.signing_decline_note},
        on: {input: (event, node) => on.declineNote(r.id, node.value),
             focus: () => on.signingTyping(true), blur: () => on.signingTyping(false)}});
      nodes.push(h("div", {cls: "list"}, [h("div", {cls: "list-row signing-name"}, [
        h("label", {cls: "field"}, [h("span", {cls: "label", text: WORDS.signing_decline_note}),
                                    field]),
        h("button", {cls: "pill row-pill", on: {click: () => on.declineRequest(r.id)}},
          [h("span", {text: WORDS.signing_decline_send})])])]));
    }
    nodes.push(h("div", {cls: "card quiet-card"}, s.outcomes.map((line) =>
      h("p", {cls: "outcome-line", text: line}))));
    nodes.push(disclosure(h, ui, on, "technical:signing:" + r.id, WORDS.technical,
                          s.technical.map((line) => h("div", {cls: "mono scroll", text: line}))));
    return nodes;
  }
  // Settings' Signing list (ADR-037 increments 1 and 3): this device's
  // passkey row, the name field beside Register…, and each pending
  // registration's row, with Approve… where a key of its name may approve it.
  function signingSection(h, on, signing, local) {
    const nodes = [h("div", {cls: "section-head"},
                     [h("span", {cls: "section-label", text: WORDS.settings_signing})])];
    let line = signing.line;
    if (signing.available) {
      line = !local.supported ? WORDS.signing_unsupported
           : local.busy ? WORDS.signing_busy
           : (signing.registered || []).length
             ? fill(WORDS.signing_registered, {names: signing.registered.map((r) =>
                 fill(WORDS.signing_signer, r)).join(", ")})
           : WORDS.signing_passkey_line;
    }
    const rows = [h("div", {cls: "list-row"}, [
      h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: WORDS.signing_passkey}),
                                    h("span", {cls: "row-line", text: line})])])];
    if (signing.available && local.supported && !local.busy) {
      const name = h("input", {cls: "signing-name-input", value: local.name || "", attrs: {
        type: "text", maxlength: "64", autocomplete: "name", "aria-label": WORDS.signing_name},
        on: {input: (event, node) => on.signingName(node.value),
             focus: () => on.signingTyping(true), blur: () => on.signingTyping(false)}});
      rows.push(h("div", {cls: "list-row signing-name"}, [
        h("label", {cls: "field"}, [h("span", {cls: "label", text: WORDS.signing_name}), name]),
        h("button", {cls: "pill row-pill", on: {click: () => on.registerPasskey()}},
          [h("span", {text: WORDS.signing_register})])]));
    }
    // A pending registration: the terminal line, and Approve… where a key of
    // its own name may approve it here (ADR-037 D12, D15).
    for (const p of signing.pending || []) {
      const approvable = p.approvable && signing.available && local.supported && !local.busy;
      const parts = [h("span", {cls: "row-text"}, [
        h("span", {cls: "row-line", text: fill(p.approvable ? WORDS.signing_approve_line
                                                          : WORDS.signing_pending_line,
                                               {name: p.name})}),
        h("span", {cls: "row-title mono scroll", text: p.line})])];
      if (approvable) {
        parts.push(h("button", {cls: "pill row-pill", on: {click: () => on.approvePending(p.id)}},
                     [h("span", {text: WORDS.signing_approve})]));
      }
      rows.push(h("div", {cls: "list-row"}, parts));
    }
    nodes.push(h("div", {cls: "list"}, rows));
    if (signing.available && local.hint) nodes.push(h("p", {cls: "note", text: local.hint}));
    if (signing.available && local.approved) {
      nodes.push(h("p", {cls: "note", text: local.approved}));
    }
    if (signing.available && local.error) nodes.push(signingFailure(h, local.error));
    return h("div", {cls: "section signing"}, nodes);
  }
  // A landing worth a look (ADR-043 increment 3): one button, the project and
  // age, the title, the chip and note saying why it is named, opening the
  // landing's screen (increment 4).
  function reviewCard(h, on, card) {
    return h("button", {cls: "card review-card", on: {click: () => on.landing(card.id)}}, [
      h("span", {cls: "meta"}, [h("span", {cls: "project", text: card.project}),
                                h("span", {cls: "age", text: card.age})]),
      h("span", {cls: "titled"}, [h("span", {cls: "card-title review-title", text: card.title}),
                                  icon(h, "right", 18, "2", "chevron")]),
      h("span", {cls: "chips"}, [h("span", {cls: "chip tone-problem review-chip",
                                            text: card.chip})]),
      h("span", {cls: "note review-line", text: card.note})]);
  }
  // A group of like cards, past what it shows folded into its "<n> more" row
  // (guideline 4), which shows the rest in place.
  function foldedGroup(h, ui, on, id, group, draw) {
    const all = !!ui.more[id];
    const nodes = [h("div", {cls: "section-head"},
                     [h("span", {cls: "section-label", text: group.heading})]),
                   ...(all ? group.cards : group.cards.slice(0, group.shown)).map(draw)];
    if (group.more && !all) {
      nodes.push(h("button", {cls: "more", on: {click: () => on.more(id)}},
                   [h("span", {text: group.more}), icon(h, "right", 18, "2", "chevron")]));
    }
    return h("div", {cls: "section reviews-group group-" + id}, nodes);
  }
  // What a verdict says under its title: the judge's note, what it cites, then
  // its lines as the panel worded them.
  function verdictBody(h, v) {
    const nodes = [];
    if (v.note) nodes.push(h("p", {cls: "body", text: v.note}));
    if (v.evidence.length) {
      nodes.push(h("div", {cls: "inset cited mono scroll"},
                   v.evidence.map((line) => h("div", {text: line}))));
    }
    for (const line of v.lines) nodes.push(h("p", {cls: "note", text: line}));
    return nodes;
  }
  function failCard(h, landing, v) {
    return h("div", {cls: "card fail-card"}, [
      h("span", {cls: "card-title", text: v.title}),
      chips(h, [{tone: "problem", text: v.status}]),
      ...verdictBody(h, v),
      landing.ruling ? h("p", {cls: "note said-needs", text: landing.ruling}) : null,
      h("p", {cls: "note", text: WORDS.fail_stands})]);
  }
  // A rule that passed, or does not apply: a 56 px row that opens in place to
  // a card, ``id`` the key its open state is kept by.
  function verdictRow(h, ui, on, id, v) {
    const open = !!ui.open[id];
    const body = open ? [...verdictBody(h, v), ...overturnField(h, ui, on, v)] : [];
    return h("details", {cls: (open ? "card " : "") + "verdict-row", open: open,
                         on: {toggle: (event, node) => on.unfold(id, node.open)}}, [
      h("summary", {cls: "verdict-summary"}, [
        h("span", {cls: open ? "card-title" : "row-title", text: v.title}),
        h("span", {cls: "verdict-state state-" + v.tone},
          [h("span", {text: v.status}), icon(h, open ? "down" : "right", 18, "2", "chevron")])]),
      h("div", {cls: "verdict-body"}, body)]);
  }
  // Passed: the closed rows between two opened ones share a list card.
  function passedGroup(h, ui, on, landing, group) {
    const nodes = [h("div", {cls: "section-head"},
                     [h("span", {cls: "section-label", text: group.heading})])];
    let list = null;
    for (const v of group.rows) {
      const id = "verdict:" + landing + ":" + v.id;
      const row = verdictRow(h, ui, on, id, v);
      if (ui.open[id]) {
        nodes.push(row);
        list = null;
        continue;
      }
      if (!list) {
        list = h("div", {cls: "list"});
        nodes.push(list);
      }
      list.appendChild(row);
    }
    return h("div", {cls: "section reviews-group group-passed"}, nodes);
  }
  // Overturn… on a verdict the read offers it on (ADR-040 increment 4;
  // ``v.overturn``, the action's key): a note field and the button that opens
  // the confirm sheet with the note. The Mac derives and runs the step; the
  // page sends the key and the note only.
  function overturnField(h, ui, on, v) {
    if (!v.overturn) return [];
    const field = h("input", {cls: "overturn-note-input",
      value: ui.overturn.notes[v.overturn] || "", attrs: {
        type: "text", maxlength: "280", "aria-label": WORDS.review_overturn_note,
        placeholder: WORDS.review_overturn_hint},
      on: {input: (event, node) => on.overturnNote(v.overturn, node.value),
           focus: () => on.overturnTyping(true), blur: () => on.overturnTyping(false)}});
    const nodes = [
      h("label", {cls: "field"}, [
        h("span", {cls: "overturn-label", text: WORDS.review_overturn_note}), field])];
    if (ui.overturn.empty[v.overturn]) {
      nodes.push(h("p", {cls: "note overturn-empty", text: WORDS.review_overturn_empty}));
    }
    nodes.push(h("div", {cls: "buttons"}, [
      h("button", {cls: "btn secondary overturn-send", text: WORDS.review_overturn,
                   on: {click: () => on.overturnSend(v.overturn)}})]));
    return nodes;
  }
  // Screen 13 · One landing (ADR-043 increment 4): its head from the state
  // view, that nothing is asked, then its verdicts, ``ui.reviews`` holding
  // each opened landing's read: what did not pass, what passed, what an
  // overturn does where one is offered, and Technical details.
  function landingScreen(view, ui, h, on) {
    const id = ui.key;
    const s = view.reviews.landings[id];
    if (!s) return landingGone(h, on, view.reviews);
    const read = ui.reviews[id] || {busy: true};
    const head = [h("span", {cls: "kicker", text: s.kicker}),
                  h("h1", {cls: "detail-title", text: s.title})];
    if (s.chips.length) head.push(chips(h, s.chips));
    head.push(h("p", {cls: "note landing-line", text: s.line}),
              h("p", {cls: "note landing-asked", text: WORDS.landing_asked}),
              ...s.notes.map((n) => h("p", {cls: "note said-" + n.tone, text: n.text})));
    const nodes = [back(h, on, WORDS.reviews_title), h("div", {cls: "detail-head"}, head)];
    if (read.busy) nodes.push(h("p", {cls: "quiet", text: WORDS.review_reading}));
    if (read.error) {
      nodes.push(h("div", {cls: "inset failed", attrs: {role: "alert"}},
                   [h("p", {text: fill(WORDS.review_failed, {error: read.error})})]));
    }
    if (read.failed) {
      nodes.push(foldedGroup(h, ui, on, "failed", read.failed, (v) => failCard(h, s, v)));
    }
    if (read.passed) nodes.push(passedGroup(h, ui, on, id, read.passed));
    if (read.offered) {
      nodes.push(h("div", {cls: "card quiet-card"},
                   [h("p", {cls: "note landing-overturning", text: s.overturning})]));
    }
    const technical = [...s.technical, ...(read.technical || [])];
    nodes.push(disclosure(h, ui, on, "technical:review:" + id, WORDS.technical,
                          technical.map((line) => h("div", {cls: "mono scroll", text: line}))));
    return nodes;
  }
  // The open landing left the read: why the read failed where it did, and
  // that nothing waits. The screen stays, so Back still goes to Reviews and
  // the next read that has the landing draws it again.
  function landingGone(h, on, r) {
    const said = [r.error, ...r.notes, WORDS.landing_gone, r.kept];
    return [back(h, on, WORDS.reviews_title),
            ...said.filter((text) => text).map((text) => h("p", {cls: "quiet", text: text}))];
  }
  // Screen 12 · Reviews (ADR-043 increment 3): what is asked first, then
  // Worth a look, folded past what it shows into "<n> more", then All clear
  // by period, each period opening in place to its landings, then what the
  // count includes and how long landings are kept.
  function reviewsScreen(view, ui, h, on) {
    const r = view.reviews;
    const nodes = [back(h, on), h("div", {cls: "detail-head"}, [
      h("span", {cls: "kicker", text: r.kicker}),
      h("h1", {cls: "detail-title", text: r.title}),
      h("p", {cls: "note reviews-intro", text: r.intro})])];
    for (const text of [r.error, ...(r.notes || []), r.empty]) {
      if (text) nodes.push(h("p", {cls: "quiet reviews-said", text: text}));
    }
    if (r.worth) {
      nodes.push(foldedGroup(h, ui, on, "worth", r.worth, (card) => reviewCard(h, on, card)));
    }
    if (r.clear) {
      nodes.push(h("div", {cls: "section reviews-group"}, [
        h("div", {cls: "section-head"},
          [h("span", {cls: "section-label", text: r.clear.heading})]),
        h("div", {cls: "list"}, r.clear.periods.map((period) => periodRow(h, ui, on, period)))]));
    }
    if (r.quiet && r.quiet.length) {
      nodes.push(h("div", {cls: "card quiet-card"},
                   r.quiet.map((text) => h("p", {cls: "note reviews-quiet", text: text}))));
    }
    if (r.kept) nodes.push(h("p", {cls: "quiet reviews-kept", text: r.kept}));
    return nodes;
  }
  // A period of All clear: a 64 px row that opens in place to its landings.
  function periodRow(h, ui, on, period) {
    const id = "period:" + period.id;
    const open = !!ui.open[id];
    return h("details", {cls: "period", open: open,
                         on: {toggle: (event, node) => on.unfold(id, node.open)}}, [
      h("summary", {cls: "period-summary"}, [
        h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: period.title}),
                                      h("span", {cls: "row-line", text: period.line})]),
        icon(h, "right", 18, "2", "chevron")]),
      h("div", {cls: "period-body"},
        open ? period.landings.map((row) => landingRow(h, on, row)) : [])]);
  }
  function landingRow(h, on, row) {
    return h("button", {cls: "list-row tap-row landing-row",
                        on: {click: () => on.landing(row.id)}}, [
      h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: row.title}),
                                    h("span", {cls: "row-line", text: row.line})]),
      icon(h, "right", 18, "2", "chevron")]);
  }
  // This device's web push (ADR-027 increment 4): what the Mac offers, what
  // this browser can do (``local``, which only the browser knows), and the one
  // pill that changes it.
  function pushSection(h, on, push, local) {
    let line = push.line;
    let pill = null;
    if (push.available) {
      const here = push.on && local.subscribed;
      if (!local.supported) {
        line = local.homeScreen ? WORDS.push_home_screen : WORDS.push_unsupported;
      } else if (local.busy) {
        line = WORDS.push_busy;
      } else if (local.blocked) {
        line = WORDS.push_blocked;
      } else {
        line = local.error ? fill(WORDS.push_failed, {error: local.error})
                           : here ? push.line_on : push.line_off;
        pill = here ? {text: WORDS.push_turn_off, act: on.pushOff}
                    : {text: WORDS.push_turn_on, act: on.pushOn};
      }
    }
    const row = h("div", {cls: "list-row"}, [
      h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: WORDS.push_title}),
                                    h("span", {cls: "row-line", text: line})]),
      pill ? h("button", {cls: "pill row-pill", on: {click: () => pill.act()}},
               [h("span", {text: pill.text})]) : null]);
    return h("div", {cls: "section push"}, [
      h("div", {cls: "section-head"},
        [h("span", {cls: "section-label", text: WORDS.notifications})]),
      h("div", {cls: "list"}, [row])]);
  }
  // A base64url key as the bytes PushManager.subscribe wants; no atob, so it
  // runs in every engine the suite drives.
  function keyBytes(text) {
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    const out = [];
    let value = 0;
    let bits = 0;
    for (const ch of String(text)) {
      const digit = alphabet.indexOf(ch);
      if (digit < 0) continue;
      value = ((value << 6) | digit) & 0xffffff;
      bits += 6;
      if (bits >= 8) {
        bits -= 8;
        out.push((value >> bits) & 255);
      }
    }
    return new Uint8Array(out);
  }
  function back(h, on, label) {
    return h("button", {cls: "back", on: {click: () => on.back()}},
             [icon(h, "left", 20, "2.2"), h("span", {text: label || WORDS.back})]);
  }
  function detail(view, ui, h, on, now) {
    const d = view.details[ui.key];
    const nodes = [back(h, on)];
    const head = [h("span", {cls: "kicker", text: d.kicker}),
                  h("h1", {cls: "detail-title", text: d.title})];
    if (d.chips.length) head.push(chips(h, d.chips));
    // What is asked, and what doing nothing means (guideline 6).
    if (d.lead) head.push(h("p", {cls: "note lead", text: d.lead}));
    nodes.push(h("div", {cls: "detail-head"}, head));
    if (d.going_on.length) {
      nodes.push(h("div", {cls: "card"}, [h("span", {cls: "label", text: WORDS.going_on}),
                                          h("p", {cls: "body", text: d.going_on.join(" ")})]));
    }
    if (d.last) nodes.push(...lastMessage(h, ui, on, d));
    if (d.conversation) {
      nodes.push(h("button", {cls: "btn secondary tall talk-open", text: WORDS.open_conversation,
                              on: {click: () => on.conversation(d.row)}}));
    }
    // Open in Terminal (ADR-042 increment 5): the confirm sheet for the key
    // the view gives, where the row's window runs in a tmux session invariant
    // launched.
    if (d.attach) {
      nodes.push(h("button", {cls: "btn secondary tall attach-open", text: d.attach.text,
                              on: {click: () => on.confirm(d.attach.row)}}));
    }
    // The step's button runs its command, and Copy copies it. A step that runs none
    // has its ways instead, in the card button grid from two on (BUG_236).
    if (d.step) {
      const target = d.step.copy
        ? h("div", {cls: "mono scroll copy-text", text: d.step.copy, hidden: true}) : null;
      const links = d.step.links || [];
      const buttons = links.map((link) => linkButton(h, on, link, "btn primary tall"));
      if (d.step.button) {
        buttons.push(h("button", {cls: "btn primary tall", text: d.step.button.text,
                                  on: {click: () => on.confirm(d.row)}}));
      }
      if (d.step.copy) {
        buttons.push(h("button", {cls: "btn secondary square",
                                  attrs: {"aria-label": WORDS.copy_command},
                                  on: {click: (event, node) => on.copy(d.step.copy, node, target)}},
                       [icon(h, "copy", 20)]));
      }
      nodes.push(h("div", {cls: "card"}, [
        h("span", {cls: "label", text: WORDS.next_step}),
        h("div", {cls: "step"}, [h("span", {cls: "step-name", text: d.step.name}),
                                 h("span", {cls: "note", text: d.step.sentence})]),
        h("div", {cls: links.length > 1 ? "buttons grid" : "buttons"}, buttons), target]));
    }
    if (d.recent.length) {
      nodes.push(h("span", {cls: "section-label", text: WORDS.recent}));
      nodes.push(h("div", {cls: "card"}, d.recent.map((event) => h("div", {cls: "recent-row"}, [
        h("span", {text: event.text}), h("span", {cls: "when", text: clock(event.at, now)})]))));
    }
    const tech = d.technical.lines.map((line) => h("div", {text: line}));
    if (d.technical.path) tech.push(h("div", {cls: "mono scroll", text: d.technical.path}));
    nodes.push(disclosure(h, ui, on, "technical:" + d.row, WORDS.technical, tech));
    return nodes;
  }
  function leftovers(view, ui, h, on) {
    const screen = view.leftovers;
    const nodes = [back(h, on), h("div", {cls: "detail-head"}, [
      h("h1", {cls: "detail-title", text: screen.title}),
      h("p", {cls: "note", text: screen.intro})])];
    if (screen.empty) nodes.push(h("p", {cls: "quiet", text: screen.empty}));
    for (const section of screen.sections) {
      if (!section.count) continue;
      const all = ui.more[section.id];
      const rows = (all ? section.rows : section.rows.slice(0, section.shown)).map((row) =>
        h("div", {cls: "list-row"}, [h("span", {cls: "row-text"}, [
          h("span", {cls: "row-title", text: row.title}),
          h("span", {cls: "row-line", text: row.line}),
          row.excerpt ? h("span", {cls: "excerpt-line", text: row.excerpt}) : null]),
          row.button ? h("button", {cls: "pill row-pill",
                                    on: {click: () => on.confirm(row.row)}},
                         [h("span", {text: row.button.text})]) : null]));
      if (section.more && !all) {
        rows.push(h("button", {cls: "more", on: {click: () => on.more(section.id)}},
                    [h("span", {text: section.more}), icon(h, "down", 18)]));
      }
      nodes.push(h("div", {cls: "section"}, [
        h("div", {cls: "section-head"}, [h("span", {cls: "section-label", text: section.heading}),
                                         h("span", {cls: "quiet", text: section.count})]),
        h("div", {cls: "list"}, rows)]));
    }
    // The windows' ids and the folders' names, which the rows no longer say.
    if ((screen.technical || []).length) {
      nodes.push(disclosure(h, ui, on, "technical:leftovers", WORDS.technical,
                            screen.technical.map((line) => h("div", {cls: "mono scroll",
                                                                     text: line}))));
    }
    return nodes;
  }
  function listSection(h, label, rows) {
    return h("div", {cls: "section"}, [
      h("div", {cls: "section-head"}, [h("span", {cls: "section-label", text: label})]),
      h("div", {cls: "list"}, rows)]);
  }
  function confirmButton(h, on, cls, button) {
    return h("button", {cls: cls, text: button.text, on: {click: () => on.confirm(button.row)}});
  }
  function nowCard(h, on, card) {
    const parts = [h("span", {cls: "label", text: WORDS.chain_now}),
                   h("div", {cls: "step"}, [h("span", {cls: "step-name now-title",
                                                       text: card.title}),
                                            h("span", {cls: "note", text: card.line})])];
    if (card.actions.length) {
      parts.push(h("div", {cls: "buttons now-actions"}, card.actions.map((action, n) =>
        confirmButton(h, on, "btn " + (n === 0 ? "primary" : "secondary"), action))));
    }
    return h("div", {cls: "card"}, parts);
  }
  // A project's Chain screen (ADR-027 increment 3): what the chain does, the
  // starts it follows, the proposals and the queue, every button a confirm.
  function chainScreen(view, ui, h, on, now) {
    const c = view.chain.projects[ui.key];
    const nodes = [back(h, on), h("div", {cls: "detail-head"}, [
      h("span", {cls: "kicker", text: c.kicker}), h("h1", {cls: "detail-title", text: c.title}),
      chips(h, c.chips), c.lead ? h("p", {cls: "note lead", text: c.lead}) : null])];
    const going = [h("span", {cls: "label", text: WORDS.going_on}),
                   h("p", {cls: "body", text: c.going_on.join(" ")})];
    if (c.controls.length) {
      going.push(h("div", {cls: "buttons"}, c.controls.map((control) => confirmButton(
        h, on, "btn chain-control " + (control.primary ? "primary" : "secondary"), control))));
    }
    nodes.push(h("div", {cls: "card"}, going));
    // A card per running task, those that ask or are stuck first; past what it
    // shows, "Show <n> more" in place (ADR-046 increment 4, guideline 4).
    const allNow = !!ui.more["now:" + ui.key] || !c.now_cards.more;
    for (const now of allNow ? c.now_cards.cards
                             : c.now_cards.cards.slice(0, c.now_cards.shown)) {
      nodes.push(nowCard(h, on, now));
    }
    if (!allNow) {
      nodes.push(h("button", {cls: "more now-more", on: {click: () => on.more("now:" + ui.key)}},
                   [h("span", {text: c.now_cards.more}), icon(h, "down", 18)]));
    }
    // A proposal's row (ADR-043 increment 5): its note, and a pill per action
    // the read offers, wrapping under the text as a queue row's controls do.
    if (c.proposed.length) {
      nodes.push(listSection(h, WORDS.chain_proposed, c.proposed.map((p) =>
        h("div", {cls: "list-row entry-row proposal-row"}, [
          h("span", {cls: "row-text"}, [h("span", {cls: "row-title", text: p.title}),
                                        h("span", {cls: "row-line", text: p.line})]),
          p.actions.length ? h("div", {cls: "entry-actions"}, p.actions.map((action) =>
            h("button", {cls: "pill row-pill", on: {click: () => on.confirm(action.row)}},
              [h("span", {text: action.text})]))) : null]))));
    }
    // Past its first three, the queue shows only the entries in a loop until
    // "Show <n> more" (guideline 4).
    const whole = !!ui.more["queue:" + ui.key] || !c.queue_more;
    const queue = whole ? c.queue
                        : c.queue.filter((row, n) => n < c.queue_shown || row.named);
    const rows = queue.map((row) => {
      const text = [h("span", {cls: "row-title", text: row.title}),
                    h("span", {cls: "row-line", text: row.line})];
      if (row.brief) text.push(h("span", {cls: "row-line row-brief", text: row.brief}));
      const controls = [];
      for (const [name, move] of [["up", row.up], ["down", row.down]]) {
        if (!move) continue;
        controls.push(h("button", {cls: "iconbtn entry-" + name, attrs: {"aria-label": move.label},
                                   on: {click: () => on.confirm(move.row)}},
                        [icon(h, name, 20)]));
      }
      if (row.remove) {
        controls.push(h("button", {cls: "pill row-pill", on: {click: () => on.confirm(row.remove.row)}},
                        [h("span", {text: row.remove.text})]));
      }
      return h("div", {cls: "list-row entry-row"}, [h("span", {cls: "row-text"}, text),
        controls.length ? h("div", {cls: "entry-actions"}, controls) : null]);
    });
    if (!rows.length && c.empty) {
      rows.push(h("div", {cls: "list-row"}, [h("span", {cls: "quiet", text: c.empty})]));
    }
    if (!whole) {
      rows.push(h("button", {cls: "more", on: {click: () => on.more("queue:" + ui.key)}},
                  [h("span", {text: c.queue_more}), icon(h, "down", 18)]));
    }
    if (rows.length) nodes.push(listSection(h, WORDS.chain_queue, rows));
    if (view.reviews) {
      nodes.push(h("div", {cls: "list quiet-list"}, [infoRow(h, on, view.reviews.row)]));
    }
    if (c.recent.length) {
      nodes.push(h("span", {cls: "section-label", text: WORDS.recent}));
      nodes.push(h("div", {cls: "card"}, c.recent.map((event) => h("div", {cls: "recent-row"}, [
        h("span", {text: event.text}), h("span", {cls: "when", text: clock(event.at, now)})]))));
    }
    if (c.technical.lines.length) {
      nodes.push(disclosure(h, ui, on, "technical:chain:" + ui.key, WORDS.technical,
                            c.technical.lines.map((line) => h("div", {text: line}))));
    }
    return nodes;
  }
  // The Conversation screen (ADR-029 increment 2): a live window's turns,
  // oldest first, each the session's own text set as text, never markup.
  function turn(h, t) {
    if (t.role === "tool") return h("div", {cls: "mono scroll tool-line", text: t.text});
    const you = t.role === "user";
    const parts = [h("span", {cls: "excerpt-label", text: you ? WORDS.you : WORDS.claude}),
                   h("p", {cls: "turn-text", text: t.text})];
    if (t.cut) parts.push(h("span", {cls: "cut-line", text: WORDS.cut_here}));
    return h("div", {cls: you ? "card quiet-card turn" : "card turn"}, parts);
  }
  function notice(h, text) {
    return h("div", {cls: "card quiet-card"}, [h("p", {cls: "body", text: text})]);
  }
  // A send from this device (ADR-029 increment 3): its line, worded by its
  // state, and the one thing it lets the person do.
  function reasonText(reason, what) {
    const said = WORDS["talk_why_" + reason] || reason || "";
    const more = what ? WORDS["changed_" + what] : "";
    return more ? said + " " + more : said;
  }
  const NOT_CONFIRMED_WHY = ["no_rule", "rules", "other_rule"];
  function sendLine(s, restarted) {
    if (restarted) return {text: WORDS.talk_dropped_boot, tone: "problem"};
    switch (s.state) {
      case "held":
        return s.kind === "permission" ? {text: WORDS.talk_held, tone: "idle"}
                                       : {text: WORDS.talk_held, tone: "idle", action: WORDS.undo};
      case "due": return {text: WORDS.talk_due, tone: "idle"};
      case "queued": return {text: WORDS.talk_queued, tone: "working", action: WORDS.cancel};
      case "typed": return {text: WORDS.talk_typed, tone: "idle"};
      case "delivered": return {text: WORDS.talk_delivered, tone: "idle"};
      // An "always" not confirmed says why where the reason tells where to look.
      case "not_confirmed": return {text: WORDS.talk_not_confirmed + (
        NOT_CONFIRMED_WHY.includes(s.reason) ? ". " + WORDS["talk_why_" + s.reason] : ""),
        tone: "problem"};
      case "dropped":
        return {text: s.reason === "ring" ? WORDS.talk_dropped_ring
                      : s.reason === "revoked" ? fill(WORDS.talk_refused,
                                                      {reason: reasonText(s.reason)})
                      : WORDS.talk_dropped, tone: "problem"};
      default:
        return {text: fill(WORDS.talk_refused, {reason: reasonText(s.reason, s.what)}),
                tone: "problem"};
    }
  }
  function sendCard(h, on, s, text, restarted) {
    const line = sendLine(s, restarted);
    if (s.kind === "interrupt") text = WORDS.stop;
    const parts = [h("span", {cls: "send-state tone-" + line.tone, text: line.text})];
    if (line.action) {
      parts.push(h("span", {cls: "send-state", text: "·", attrs: {"aria-hidden": "true"}}));
      parts.push(h("button", {cls: "link send-act", text: line.action,
                              on: {click: () => on.undo(s.id)}}));
    }
    const row = h("div", {cls: "send-line"}, parts);
    if (!text || s.state === "delivered") return h("div", {cls: "send"}, [row]);
    return h("div", {cls: "card quiet-card turn send"}, [
      h("span", {cls: "excerpt-label", text: WORDS.you}),
      h("p", {cls: "turn-text", text: text}), row]);
  }
  function offText(data) {
    const offered = data.offered || {};
    if (!data.live || data.unreadable || offered.send || !offered.why) return null;
    return WORDS["talk_why_" + offered.why] && offered.why !== "reading_only"
      && offered.why !== "unreadable" && offered.why !== "gone"
      ? WORDS["talk_why_" + offered.why] : null;
  }
  function conversation(view, ui, h, on) {
    const talk = ui.talk;
    const data = talk.data;
    const head = data && data.head;
    const known = view.details[ui.key];
    const nodes = [back(h, on, head ? head.title : known ? known.title : null)];
    if (head) {
      const parts = [h("span", {cls: "kicker", text: head.kicker}),
                     h("h1", {cls: "talk-title", text: head.title})];
      if (head.chips.length) parts.push(chips(h, head.chips));
      if (head.lead) parts.push(h("p", {cls: "note lead", text: head.lead}));
      nodes.push(h("div", {cls: "detail-head"}, parts));
    }
    if (!data) {
      if (talk.dropped) nodes.push(h("p", {cls: "quiet", text: WORDS.reading_again}));
      return nodes;
    }
    const list = [];
    if (!data.live) {
      list.push(notice(h, WORDS.window_gone));
    } else {
      if (data.unreadable) list.push(notice(h, WORDS.cant_read_session));
      for (const t of data.turns) list.push(turn(h, t));
    }
    for (const s of talk.sends || []) {
      list.push(sendCard(h, on, s, (talk.texts || {})[s.id], s.restarted));
    }
    const pending = data.live ? data.pending : null;
    const answerable = !!(data.offered || {}).answer && !answering(talk);
    if (pending && pending.unreadable) {
      list.push(notice(h, pending.kind === "permission" ? WORDS.cant_read_prompt
                                                         : WORDS.cant_read_question));
    } else if (pending && pending.kind === "permission" && answerable) {
      list.push(permissionBlock(h, on, pending));
    } else if (pending && pending.questions && answerable) {
      list.push(answerBlock(h, on, pending, askingFor(ui, pending)));
    }
    const off = offText(data);
    if (off) list.push(h("p", {cls: "talk-off", text: off}));
    nodes.push(h("div", {cls: "turns"}, list));
    nodes.push(h("button", {cls: "new-pill", text: WORDS.new_messages, hidden: !talk.unseen,
                            attrs: {id: "newpill"}, on: {click: () => on.toBottom()}}));
    return nodes;
  }
  // What Claude waits on (ADR-029 increment 5): a question's block, the last
  // of the screen. A lone single-select question sends on one tap; otherwise
  // each choice is a toggle and one "Send answer" sends them all. "Other…"
  // opens a one-line field. Its state lives in ui.asking, so a read every
  // two seconds keeps what the person chose; a new question starts afresh.
  function askingFor(ui, pending) {
    if (!ui.asking || ui.asking.id !== pending.id) {
      ui.asking = {id: pending.id, picks: pending.questions.map(() => []),
                   other: pending.questions.map(() => ""),
                   open: pending.questions.map(() => false), inputs: [], error: "",
                   busy: false, typing: false, stale: false};
    }
    return ui.asking;
  }
  function lone(pending) {
    return pending.questions.length === 1 && !pending.questions[0].multi;
  }
  function answerComplete(pending, state) {
    return pending.questions.every((q, n) => state.picks[n].length > 0
      || (state.open[n] && !!state.other[n].trim()));
  }
  function answering(talk) {
    return (talk.sends || []).some((s) => (s.kind === "question" || s.kind === "permission")
      && !s.restarted && ["held", "due", "typed"].includes(s.state));
  }
  // A permission prompt (ADR-029 increment 6): the tool and what it asks,
  // then one button per choice in the prompt's order, its words the prompt's
  // own; each opens the confirm sheet.
  function permissionBlock(h, on, pending) {
    const parts = [h("p", {cls: "question-text",
                           text: fill(WORDS.permission_asks, {tool: pending.tool})}),
                   h("div", {cls: "inset mono scroll asks", text: pending.asks})];
    pending.choices.forEach((c, n) => parts.push(h("button", {
      cls: "btn secondary tall choice permission-choice", on: {click: () => on.permission(n)}},
      [h("span", {cls: "choice-label", text: c.label})])));
    return h("div", {cls: "card asking permission"}, parts);
  }
  function answerSummary(pending, answers) {
    return answers.map((a, n) => {
      const q = pending.questions[n];
      const parts = a.choices.map((c) => q.choices[c].label);
      if (a.other !== null) parts.push(a.other);
      return parts.join(", ");
    }).join("\n");
  }
  function answerBlock(h, on, pending, state) {
    const one = lone(pending);
    const parts = [];
    state.inputs = [];
    pending.questions.forEach((q, qi) => {
      const items = [h("p", {cls: "question-text", text: q.text})];
      q.choices.forEach((c, ci) => {
        const picked = state.picks[qi].includes(ci);
        const kids = [h("span", {cls: "choice-label", text: c.label})];
        if (c.description) kids.push(h("span", {cls: "choice-note", text: c.description}));
        items.push(h("button", {
          cls: "btn secondary tall choice" + (picked ? " picked" : ""),
          attrs: one ? {} : {"aria-pressed": picked ? "true" : "false"},
          on: {click: () => on.pick(qi, ci)}}, kids));
      });
      if (q.other && state.open[qi]) {
        const input = h("input", {cls: "answer-other", value: state.other[qi], attrs: {
          type: "text", maxlength: "8000", "aria-label": WORDS.your_answer,
          placeholder: WORDS.other_placeholder},
          on: {input: (event, node) => on.otherInput(qi, node.value),
               focus: () => on.typing(true), blur: () => on.typing(false)}});
        state.inputs[qi] = input;
        items.push(input);
        if (one) {
          items.push(h("button", {cls: "btn primary tall other-send", text: WORDS.send,
                                  on: {click: () => on.sendOther()}}));
        }
      } else if (q.other) {
        items.push(h("button", {cls: "btn secondary tall other-open", text: WORDS.other,
                                on: {click: () => on.otherOpen(qi)}}));
      }
      parts.push(h("div", {cls: "question"}, items));
    });
    if (!one) {
      const send = h("button", {cls: "btn primary tall send-answer", text: WORDS.send_answer,
                                on: {click: () => on.sendAnswer()}});
      send.disabled = state.busy || !answerComplete(pending, state);
      parts.push(send);
    }
    if (state.error) parts.push(h("p", {cls: "answer-error", text: state.error}));
    return h("div", {cls: "card asking"}, parts);
  }
  // The screen ui says, or the overview when its session or project has gone.
  function screen(view, ui, h, on, now) {
    if (ui.screen === "conversation" && ui.talk) return conversation(view, ui, h, on);
    if (ui.screen === "detail" && view.details[ui.key]) return detail(view, ui, h, on, now);
    if (ui.screen === "leftovers") return leftovers(view, ui, h, on);
    if (ui.screen === "rules") return rulesScreen(view, ui, h, on);
    if (ui.screen === "settings") return settingsScreen(view, ui, h, on);
    if (ui.screen === "reviews" && view.reviews) return reviewsScreen(view, ui, h, on);
    if (ui.screen === "landing" && view.reviews) return landingScreen(view, ui, h, on);
    if (ui.screen === "signature" && signingRequest(view, ui.key)) {
      return signatureScreen(view, ui, h, on);
    }
    if (ui.screen === "chain" && view.chain && view.chain.projects[ui.key]) {
      return chainScreen(view, ui, h, on, now);
    }
    ui.screen = "overview";
    ui.key = null;
    return overview(view, ui, h, on);
  }

  function grabber(h) {
    return h("div", {cls: "grabber", attrs: {"aria-hidden": "true"}});
  }
  function messageSheet(h, on, text, closable) {
    const nodes = [grabber(h), h("p", {cls: "sentence", text: text})];
    let close = null;
    if (closable) {
      close = h("button", {cls: "btn sheet secondary", text: WORDS.close,
                           on: {click: () => on.close()}});
      nodes.push(close);
    }
    return {nodes: nodes, focus: close};
  }
  function confirmSheet(h, on, data) {
    if (data.refused || !data.nonce || !data.words) {
      const text = data.refused ? fill(WORDS.not_run, {reason: data.refused})
                                : WORDS.nothing_to_run;
      return messageSheet(h, on, text, true);
    }
    const w = data.words;
    const command = h("div", {cls: "mono scroll command-text", text: w.command});
    const copy = h("button", {cls: "pill copy",
                              on: {click: (event, node) => on.copy(w.command, node, command)}},
                   [h("span", {text: WORDS.copy})]);
    const block = h("div", {cls: "inset"}, [
      h("div", {cls: "inset-head"}, [h("span", {cls: "label", text: WORDS.command}), copy]),
      command, h("div", {cls: "note", text: w.place})]);
    const exact = [];
    if (w.cwd) exact.push(h("div", {cls: "mono scroll", text: w.cwd}));
    for (const line of w.env) exact.push(h("div", {cls: "mono scroll", text: line}));
    // What a removal or a close names, by name, behind the toggle (guideline 5).
    for (const line of w.names || []) exact.push(h("div", {cls: "mono scroll", text: line}));
    if (w.launch) exact.push(h("div", {cls: "mono scroll", text: w.launch}));
    exact.push(h("div", {text: WORDS.runs_as}));
    const nodes = [grabber(h), h("div", {cls: "sheet-head"}, [
      h("h2", {cls: "sheet-title", text: w.title}), h("p", {cls: "sentence", text: w.sentence})])];
    if (w.destructive) {
      if (w.deletes.length) {
        nodes.push(h("div", {cls: "inset deletes"}, [
          h("span", {cls: "label", text: w.deletes_heading || WORDS.this_deletes}),
          ...w.deletes.map((line) => h("div", {text: line}))]));
      }
      if (w.checked && w.checked.length) {
        nodes.push(h("div", {cls: "inset checked"}, [
          h("span", {cls: "label", text: WORDS.checked_now}),
          ...w.checked.map((line) => h("div", {text: line}))]));
      }
      nodes.push(h("details", {cls: "sheet-toggle"}, [
        h("summary", {text: WORDS.exact_command}),
        h("div", {cls: "disclosure-body"}, [block, ...exact])]));
    } else {
      nodes.push(block, h("details", {cls: "sheet-toggle"}, [
        h("summary", {text: WORDS.exact}), h("div", {cls: "disclosure-body"}, exact)]));
    }
    const run = h("button", {cls: "btn sheet " + (w.destructive ? "destructive" : "primary"),
                             text: w.button,
                             on: {click: (event, node) => {
                               node.disabled = true;
                               on.act(data.row, data.nonce);
                             }}});
    const cancel = h("button", {cls: "btn sheet secondary", text: WORDS.cancel,
                                on: {click: () => on.close()}});
    const expiry = h("div", {cls: "expiry", text: countdown(data.expires_in).text});
    nodes.push(h("div", {cls: "sheet-buttons"}, w.destructive ? [cancel, run] : [run, cancel]),
               expiry);
    return {nodes: nodes, focus: cancel, run: run, expiry: expiry};
  }
  // The confirm sheet of a permission choice (ADR-029 D9, D50): its question,
  // the session, what Claude asks, the choice as the prompt words it, for an
  // always the rule it adds, and the deed over Cancel, which holds focus.
  function permissionSheet(h, on, data) {
    const w = data.words;
    const nodes = [grabber(h), h("div", {cls: "sheet-head"}, [
      h("h2", {cls: "sheet-title", text: w.title}), h("p", {cls: "sentence", text: w.sentence})]),
      h("div", {cls: "inset"}, [h("span", {cls: "label", text: w.asks_heading}),
                                h("div", {cls: "mono scroll asks", text: w.asks})]),
      h("div", {cls: "inset"}, [h("span", {cls: "label", text: w.choice_heading}),
                                h("p", {cls: "sentence chosen", text: w.choice})])];
    if (w.rule) {
      nodes.push(h("div", {cls: "inset rule"}, [h("span", {cls: "label", text: w.rule_heading}),
                                                h("div", {cls: "mono scroll", text: w.rule}),
                                                h("div", {cls: "note", text: w.note})]));
    } else if (w.note) {
      nodes.push(h("p", {cls: "note", text: w.note}));
    }
    const run = h("button", {cls: "btn sheet " + (w.deny ? "secondary" : "primary"),
                             text: w.button, on: {click: (event, node) => {
                               node.disabled = true;
                               on.answerPermission(data.row, data.choice, data.nonce,
                                                   data.chosen.label);
                             }}});
    const cancel = h("button", {cls: "btn sheet secondary", text: WORDS.cancel,
                                on: {click: () => on.close()}});
    const expiry = h("div", {cls: "expiry", text: countdown(data.expires_in).text});
    nodes.push(h("div", {cls: "sheet-buttons"}, [run, cancel]), expiry);
    return {nodes: nodes, focus: cancel, run: run, expiry: expiry};
  }
  // Remove… on the Phone rules screen: screen 4's destructive sheet.
  function ruleSheet(h, on, rule) {
    const cancel = h("button", {cls: "btn sheet secondary", text: WORDS.cancel,
                                on: {click: () => on.close()}});
    const run = h("button", {cls: "btn sheet destructive", text: WORDS.remove_rule,
                             on: {click: (event, node) => {
                               node.disabled = true;
                               on.removeRuleNow(rule.id);
                             }}});
    return {nodes: [grabber(h), h("div", {cls: "sheet-head"}, [
      h("h2", {cls: "sheet-title", text: WORDS.remove_rule_title}),
      h("p", {cls: "sentence", text: WORDS.remove_rule_cancel})]),
      h("div", {cls: "inset deletes"}, [h("span", {cls: "label", text: WORDS.this_deletes}),
        h("div", {text: fill(WORDS.remove_rule_deletes, {rule: rule.rule,
                                                         project: rule.project})})]),
      h("div", {cls: "sheet-buttons"}, [cancel, run])], focus: cancel, run: run};
  }
  function field(h, label, children) {
    return h("label", {cls: "field"}, [h("span", {cls: "label", text: label}), ...children]);
  }
  // The "New session" sheet. Its fields keep what the person typed; fillStart
  // puts the Mac's answer for them in place without rebuilding the sheet, so a
  // field never loses its focus or its caret to an answer.
  function startSheet(h, on, projectList, form, data) {
    const edit = (name) => (event, node) => on.startEdit(name, node.value);
    const picker = h("select", {attrs: {"aria-label": WORDS.project_field},
                                value: form.project, on: {change: edit("project")}},
                     projectList.map((p) => h("option", {attrs: {value: p.id}, text: p.name})));
    const label = h("input", {attrs: {type: "text", autocomplete: "off", autocapitalize: "none",
                                      spellcheck: "false", "aria-label": WORDS.label_field},
                              value: form.label, on: {input: edit("label")}});
    const prompt = h("textarea", {attrs: {rows: "3", "aria-label": WORDS.prompt_field},
                                  value: form.prompt, on: {input: edit("prompt")}});
    const model = h("input", {attrs: {type: "text", autocomplete: "off", autocapitalize: "none",
                                      spellcheck: "false", "aria-label": WORDS.model_field,
                                      placeholder: WORDS.model_hint},
                              value: form.model || "", on: {input: edit("model")}});
    const built = {
      picker: picker, label: label, prompt: prompt, model: model,
      modelLine: h("div", {cls: "note start-model"}),
      title: h("h2", {cls: "sheet-title"}), sentence: h("p", {cls: "sentence"}),
      name: h("div", {cls: "note start-name"}), facts: h("div", {cls: "inset checked"}),
      refused: h("p", {cls: "refused start-refused", hidden: true}),
      command: h("div", {cls: "mono scroll command-text"}), place: h("div", {cls: "note"}),
      cwd: h("div", {cls: "mono scroll"}), expiry: h("div", {cls: "expiry"}),
      project: data.project, nonce: null,
    };
    const copy = h("button", {cls: "pill copy", on: {click: (event, node) =>
      on.copy(built.command.textContent, node, built.command)}}, [h("span", {text: WORDS.copy})]);
    built.run = h("button", {cls: "btn sheet primary", text: data.words.button,
                             on: {click: (event, node) => {
                               node.disabled = true;
                               on.startAct();
                             }}});
    built.focus = h("button", {cls: "btn sheet secondary", text: WORDS.cancel,
                               on: {click: () => on.close()}});
    built.nodes = [
      grabber(h), h("div", {cls: "sheet-head"}, [built.title, built.sentence]),
      field(h, WORDS.project_field, [picker]),
      field(h, WORDS.label_field, [label, built.name]),
      field(h, WORDS.prompt_field, [prompt, h("span", {cls: "note", text: WORDS.prompt_hint})]),
      field(h, WORDS.model_field, [model, built.modelLine]),
      built.facts, built.refused,
      h("details", {cls: "sheet-toggle"}, [
        h("summary", {text: WORDS.exact_start}),
        h("div", {cls: "disclosure-body"}, [
          h("div", {cls: "inset"}, [
            h("div", {cls: "inset-head"}, [h("span", {cls: "label", text: WORDS.command}), copy]),
            built.command, built.place]),
          built.cwd])]),
      h("div", {cls: "sheet-buttons"}, [built.run, built.focus]), built.expiry];
    fillStart(h, built, data);
    return built;
  }
  function fillStart(h, built, data) {
    const w = data.words;
    built.refused.hidden = !data.refused;
    built.refused.textContent = data.refused ? fill(WORDS.not_run, {reason: data.refused}) : "";
    built.nonce = data.nonce || null;
    if (data.project) built.project = data.project;
    built.run.disabled = !built.nonce;
    if (!w) return;
    built.title.textContent = w.title;
    built.sentence.textContent = w.sentence;
    built.name.textContent = w.name_line;
    built.modelLine.textContent = w.model_line || "";
    built.facts.replaceChildren(h("span", {cls: "label", text: WORDS.checked_now}),
                                ...w.facts.map((line) => h("div", {text: line})));
    built.command.textContent = w.command;
    built.place.textContent = w.place;
    built.cwd.textContent = w.cwd || "";
  }
  function resultSheet(h, on, ui, job) {
    const w = job.words;
    const mark = h("span", {cls: "mark mark-" + w.tone},
                   w.tone === "running" ? [] : [icon(h, w.tone === "ok" ? "tick" : "cross", 20,
                                                     "2.4")]);
    const nodes = [grabber(h), h("div", {cls: "result-head"}, [mark, h("div", {cls: "step"}, [
      h("h2", {cls: "result-title", text: w.headline}),
      h("span", {cls: "note", text: w.line})])])];
    if (job.remote_control && job.state === "done" && job.ok) {
      nodes.push(h("p", {cls: "sentence",
                         text: fill(WORDS.remote_control, {name: job.remote_control})}));
    }
    if (w.why) {
      nodes.push(h("div", {cls: "inset why"}, [h("span", {cls: "label", text: WORDS.why}),
                                                h("p", {cls: "sentence", text: w.why})]));
    }
    if (w.outcome) {
      nodes.push(h("div", {cls: "inset outcome"}, [
        h("span", {cls: "label", text: WORDS.outcome}),
        h("p", {cls: "sentence", text: w.outcome})]));
    }
    if (job.output) {
      nodes.push(disclosure(h, ui, on, "output:" + job.id, WORDS.show_output,
                            [h("pre", {cls: "output", text: job.output})], "disclosure inset"));
    }
    if (job.audit_error) nodes.push(h("p", {cls: "refused", text: job.audit_error}));
    const done = h("button", {cls: "btn sheet secondary", text: WORDS.done,
                              on: {click: () => on.close()}});
    nodes.push(done);
    return {nodes: nodes, focus: done};
  }
  return {retryDelay: retryDelay, ageOf: ageOf, fill: fill, freshnessText: freshnessText,
          asked: asked, countdown: countdown, makeLoop: makeLoop, actionBody: actionBody, jobPoll: jobPoll,
          moved: moved, clock: clock, screen: screen, messageSheet: messageSheet,
          confirmSheet: confirmSheet, resultSheet: resultSheet, startUrl: startUrl,
          startBody: startBody, startSheet: startSheet, fillStart: fillStart,
          keyBytes: keyBytes, icon: icon, sendLine: sendLine, reasonText: reasonText,
          lone: lone, answerComplete: answerComplete, answerSummary: answerSummary,
          permissionSheet: permissionSheet, ruleSheet: ruleSheet};
})();

if (typeof document !== "undefined") {
  const byId = (id) => document.getElementById(id);
  const SVG = "http://www.w3.org/2000/svg";
  const SVG_TAGS = {svg: true, path: true, rect: true};
  // The open conversation (ADR-029 increment 2): its row, its last read, and
  // whether turns arrived below the person's view.
  const talk = {key: null, data: null, unseen: false, dropped: false, failures: 0,
                timer: null, reading: false, pending: null, sends: [], texts: {}};
  // This device's sends (ADR-029 increment 3): each one's text, in memory only
  // until it is delivered or gone, and the boot it was sent under.
  const sent = {};
  let serverBoot = null;
  const compose = {box: null, input: null, button: null, stop: null, error: null,
                   busy: false, focus: false};
  const ui = {screen: "overview", key: null, open: {}, more: {}, scroll: {}, unfolded: {},
              talk: talk,
              push: {supported: false, homeScreen: false, subscribed: false, busy: false,
                     error: "", blocked: false},
              signing: {supported: !!(typeof window !== "undefined" && window.isSecureContext
                                      && window.PublicKeyCredential && navigator.credentials),
                        busy: false, error: "", hint: "", said: {}, name: "", typing: false,
                        options: null, fetching: false, declining: {}, declined: {}},
              reviews: {},
              overturn: {notes: {}, empty: {}, typing: false}};
  let current = null;
  // Every session's text dropped after a while in the background (ADR-009 D17).
  let dropped = false;
  let hiddenAt = null;
  let lastError = "";
  let panelJob = null;
  let countdownTimer = null;
  // The open "New session" sheet: what it asks for, its handles, its pause.
  let startForm = null;
  let startBuilt = null;
  let startPause = null;
  let startAsked = 0;

  function h(tag, props, children) {
    const p = props || {};
    const node = SVG_TAGS[tag] ? document.createElementNS(SVG, tag) : document.createElement(tag);
    if (p.cls) node.setAttribute("class", p.cls);
    if (p.text !== undefined && p.text !== null) node.textContent = String(p.text);
    const attrs = p.attrs || {};
    for (const name of Object.keys(attrs)) node.setAttribute(name, String(attrs[name]));
    if (p.open) node.open = true;
    if (p.hidden) node.hidden = true;
    const handlers = p.on || {};
    for (const name of Object.keys(handlers)) {
      node.addEventListener(name, (event) => handlers[name](event, node));
    }
    for (const child of children || []) if (child) node.appendChild(child);
    // After the children: a select takes a value only once its options are there.
    if (p.value !== undefined && p.value !== null) node.value = String(p.value);
    return node;
  }

  // The landing opened: its verdicts read unless held or on their way; a
  // read that failed is made again.
  function openReview(id) {
    const read = ui.reviews[id];
    if (!read || read.error) readReview(id);
  }
  async function readReview(id) {
    ui.reviews[id] = {busy: true};
    draw();
    let read;
    try {
      const response = await fetch("/api/review?id=" + encodeURIComponent(id),
                                   {cache: "no-store", credentials: "same-origin"});
      let body = {};
      try { body = await response.json(); } catch (e) {}
      read = response.ok ? body
                         : {error: body.error || ("HTTP " + response.status)};
    } catch (err) {
      read = {error: String((err && err.message) || err)};
    }
    ui.reviews[id] = read;
    draw();
  }

  function draw() {
    if (ui.asking && ui.asking.typing) {
      // The person is typing an "Other" answer: a redraw would take the field
      // from under them. It is drawn when they leave it.
      ui.asking.stale = true;
      return;
    }
    // The person is typing the passkey's name on Settings, or a decline's
    // note on a signature's screen: the next refresh draws it (BUG_175).
    // Leaving the field draws nothing at once, so the tap that left it still
    // finds its pill; moving to another screen ends the hold (go).
    if (ui.signing.typing && (ui.screen === "settings" || ui.screen === "signature")) return;
    // The person is writing an overturn's note (ADR-040 increment 4) on a
    // landing's screen: the next refresh draws it, as above.
    if (ui.overturn.typing) return;
    if (dropped) {
      byId("screen").replaceChildren(h("p", {cls: "quiet", text: WORDS.reading_again}));
      return;
    }
    if (!current) return;
    const y = window.scrollY;
    const nodes = ORACLE.screen(current.view, ui, h, on, Date.now());
    byId("screen").replaceChildren(...nodes);
    const composing = showComposer();
    byId("screen").className = (ui.screen === "overview" ? "" : "sub")
      + (composing ? " talking" : "");
    byId("top").className = ui.screen === "overview" ? "" : "sub";
    window.scrollTo(0, y);
  }

  // -- the composer (ADR-029 increment 3): built once, outside the redrawn
  // screen, so a read every two seconds never takes the person's draft.
  function buildComposer() {
    if (compose.box) return;
    compose.input = h("textarea", {cls: "composer-input", value: "", attrs: {
      rows: "1", maxlength: "8000", "aria-label": WORDS.message_claude,
      placeholder: WORDS.message_claude}});
    compose.button = h("button", {cls: "send-btn", attrs: {"aria-label": WORDS.send},
                                  on: {click: () => sendMessage()}},
                       [ORACLE.icon(h, "send", 22, "2.2")]);
    // Stop (ADR-029 increment 4): a secondary round button beside Send while a
    // turn runs; it stays when send is off, as the one way to stop the turn.
    compose.stop = h("button", {cls: "stop-btn", attrs: {"aria-label": WORDS.stop},
                                on: {click: () => stopTurn()}},
                     [ORACLE.icon(h, "stop", 22, "2")]);
    compose.error = h("p", {cls: "composer-error", hidden: true});
    compose.box = byId("composer");
    compose.box.replaceChildren(compose.error, h("div", {cls: "composer-row"},
                                                 [compose.input, compose.stop, compose.button]));
  }
  function showComposer() {
    const box = byId("composer");
    const data = talk.data;
    const offered = (data && data.offered) || {};
    const shown = !dropped && ui.screen === "conversation" && !!data && !!data.live
      && (!!offered.send || !!offered.interrupt);
    box.hidden = !shown;
    if (!shown) return false;
    buildComposer();
    compose.input.hidden = !offered.send;
    compose.button.hidden = !offered.send;
    compose.stop.hidden = !offered.interrupt;
    compose.stop.disabled = compose.busy;
    compose.input.setAttribute("placeholder", data.offered.running ? WORDS.message_turn_end
                                                                   : WORDS.message_claude);
    compose.button.disabled = compose.busy;
    if (compose.focus) {
      compose.focus = false;
      compose.input.focus();
    }
    return true;
  }
  function composeError(text) {
    if (!compose.error) return;
    compose.error.textContent = text || "";
    compose.error.hidden = !text;
  }
  // The sends shown: the server's list for this row, with the text this page
  // still holds; one from an older boot of the server is dropped (D7).
  function mergeSends() {
    const listed = (talk.data && talk.data.sends) || [];
    const seen = {};
    const shown = [];
    for (const s of listed) {
      seen[s.id] = true;
      shown.push(s);
    }
    for (const id of Object.keys(sent)) {
      const mine = sent[id];
      if (seen[id] || mine.row !== talk.key || mine.boot === serverBoot) continue;
      if (!mine.live && !mine.restarted) continue;
      mine.restarted = true;
      shown.push({id: id, state: "dropped", reason: "restart", restarted: true});
    }
    talk.sends = shown;
    talk.texts = {};
    for (const s of shown) {
      const mine = sent[s.id];
      if (!mine) continue;
      mine.live = !s.restarted && ["held", "queued", "due", "typed"].includes(s.state);
      if (mine.text) talk.texts[s.id] = mine.text;
    }
  }
  function noteBoot(boot) {
    if (boot) serverBoot = boot;
  }
  async function talkPost(url, body) {
    const response = await fetch(url, {method: "POST", credentials: "same-origin",
                                       redirect: "manual",
                                       headers: {"Content-Type": "application/json"},
                                       body: JSON.stringify(body)});
    if (ORACLE.moved(response)) {
      location.reload();
      throw new Error(WORDS.moved);
    }
    let answer = {};
    try { answer = await response.json(); } catch (e) {}
    return {status: response.status, body: answer};
  }
  async function sendMessage() {
    if (!compose.input || compose.busy || talk.key === null) return;
    const text = compose.input.value;
    if (!text.trim()) return;
    compose.busy = true;
    composeError("");
    draw();
    if (talk.pending) await talk.pending;
    const key = talk.key;
    try {
      const nonce = (talk.data && talk.data.nonce) || "";
      const answer = await talkPost("/api/talk", {row: key, nonce: nonce, kind: "message",
                                                  text: text});
      if (answer.status === 202 && answer.body.send) {
        noteBoot(answer.body.boot);
        sent[answer.body.send.id] = {text: text, boot: answer.body.boot, row: key,
                                     live: true};
        compose.input.value = "";
        if (talk.data) {
          talk.data.nonce = null;
          talk.data.sends = [...(talk.data.sends || []), answer.body.send];
        }
      } else {
        const why = answer.body.reason && WORDS["talk_why_" + answer.body.reason]
          ? ORACLE.reasonText(answer.body.reason) : (answer.body.error || "HTTP " + answer.status);
        composeError(ORACLE.fill(WORDS.talk_refused, {reason: why}));
      }
    } catch (err) {
      composeError(ORACLE.fill(WORDS.talk_unreached, {error: err.message}));
    } finally {
      compose.busy = false;
      mergeSends();
      draw();
      wakeTalk();
    }
  }
  // Stop (ADR-029 increment 4): an interrupt, one tap with the same Undo; the
  // draft in the composer is the person's and stays as it is.
  async function stopTurn() {
    if (compose.busy || talk.key === null) return;
    compose.busy = true;
    composeError("");
    draw();
    if (talk.pending) await talk.pending;
    const key = talk.key;
    try {
      const nonce = (talk.data && talk.data.nonce) || "";
      const answer = await talkPost("/api/talk", {row: key, nonce: nonce, kind: "interrupt"});
      if (answer.status === 202 && answer.body.send) {
        noteBoot(answer.body.boot);
        sent[answer.body.send.id] = {text: "", boot: answer.body.boot, row: key, live: true};
        if (talk.data) {
          talk.data.nonce = null;
          talk.data.sends = [...(talk.data.sends || []), answer.body.send];
        }
      } else {
        const why = answer.body.reason && WORDS["talk_why_" + answer.body.reason]
          ? ORACLE.reasonText(answer.body.reason) : (answer.body.error || "HTTP " + answer.status);
        composeError(ORACLE.fill(WORDS.talk_refused, {reason: why}));
      }
    } catch (err) {
      composeError(ORACLE.fill(WORDS.talk_unreached, {error: err.message}));
    } finally {
      compose.busy = false;
      mergeSends();
      draw();
      wakeTalk();
    }
  }
  async function undoSend(id) {
    try {
      const answer = await talkPost("/api/talk/cancel", {id: id});
      if (answer.status === 200) {
        const mine = sent[id];
        if (mine && mine.kind !== "question" && compose.input && !compose.input.value) {
          compose.input.value = mine.text || "";
        }
        delete sent[id];
        if (talk.data) talk.data.sends = (talk.data.sends || []).filter((s) => s.id !== id);
        composeError("");
      } else {
        composeError(ORACLE.fill(WORDS.talk_refused, {reason: answer.body.error || ""}));
      }
    } catch (err) {
      composeError(ORACLE.fill(WORDS.talk_unreached, {error: err.message}));
    }
    mergeSends();
    draw();
    wakeTalk();
  }

  // A question's answer (ADR-029 increment 5): one tap with the same Undo;
  // the page keeps what was chosen until the answer is delivered or gone.
  async function postAnswer(answers) {
    const state = ui.asking;
    const pending = talk.data && talk.data.pending;
    if (!state || !pending || state.busy || talk.key === null) return;
    state.busy = true;
    state.error = "";
    draw();
    if (talk.pending) await talk.pending;
    const key = talk.key;
    try {
      const nonce = (talk.data && talk.data.nonce) || "";
      const answer = await talkPost("/api/talk", {row: key, nonce: nonce, kind: "question",
                                                  answers: answers});
      if (answer.status === 202 && answer.body.send) {
        noteBoot(answer.body.boot);
        sent[answer.body.send.id] = {text: ORACLE.answerSummary(pending, answers),
                                     boot: answer.body.boot, row: key, live: true,
                                     kind: "question"};
        if (talk.data) {
          talk.data.nonce = null;
          talk.data.sends = [...(talk.data.sends || []), answer.body.send];
        }
      } else {
        const why = answer.body.reason && WORDS["talk_why_" + answer.body.reason]
          ? ORACLE.reasonText(answer.body.reason) : (answer.body.error || "HTTP " + answer.status);
        state.error = ORACLE.fill(WORDS.talk_refused, {reason: why});
      }
    } catch (err) {
      state.error = ORACLE.fill(WORDS.talk_unreached, {error: err.message});
    } finally {
      state.busy = false;
      mergeSends();
      draw();
      wakeTalk();
    }
  }
  function pickAnswer(qi, ci) {
    const pending = talk.data && talk.data.pending;
    const state = ui.asking;
    if (!pending || !state) return;
    if (ORACLE.lone(pending)) {
      postAnswer([{choices: [ci], other: null}]);
      return;
    }
    const picks = state.picks[qi];
    if (pending.questions[qi].multi) {
      state.picks[qi] = picks.includes(ci) ? picks.filter((c) => c !== ci) : [...picks, ci];
    } else {
      state.picks[qi] = [ci];
      state.open[qi] = false;
    }
    draw();
  }
  function openOther(qi) {
    const pending = talk.data && talk.data.pending;
    const state = ui.asking;
    if (!pending || !state) return;
    state.open[qi] = true;
    if (!pending.questions[qi].multi) state.picks[qi] = [];
    draw();
    if (state.inputs[qi]) state.inputs[qi].focus();
  }
  function sendAnswers() {
    const pending = talk.data && talk.data.pending;
    const state = ui.asking;
    if (!pending || !state || !ORACLE.answerComplete(pending, state)) return;
    postAnswer(pending.questions.map((q, n) => ({
      choices: [...state.picks[n]].sort((a, b) => a - b),
      other: state.open[n] && state.other[n].trim() ? state.other[n] : null})));
  }

  // A permission answer (ADR-029 increment 6): a choice opens its confirm
  // sheet, read fresh from the Mac; its deed posts the answer, with no Undo.
  async function openPermission(choice) {
    const key = talk.key;
    if (key === null) return;
    closeSheet();
    showSheet(ORACLE.messageSheet(h, on, WORDS.loading, false));
    let response, data;
    try {
      response = await fetch("/api/talk/confirm?row=" + encodeURIComponent(key) + "&choice="
                             + choice, {cache: "no-store", credentials: "same-origin"});
      data = await response.json();
    } catch (err) {
      message(ORACLE.fill(WORDS.confirm_failed, {error: err.message}));
      return;
    }
    if (response.status !== 200 || !data.words) {
      message(ORACLE.fill(WORDS.talk_refused, {reason: refusalText(data, response.status)}));
      return;
    }
    const built = ORACLE.permissionSheet(h, on, data);
    showSheet(built);
    expireIn(built, data.expires_in, () => openPermission(choice));
  }
  function refusalText(body, status) {
    return body.reason && WORDS["talk_why_" + body.reason] ? ORACLE.reasonText(body.reason)
                                                           : (body.error || "HTTP " + status);
  }
  async function answerPermission(row, choice, nonce, label) {
    stopCountdown();
    try {
      const answer = await talkPost("/api/talk", {row: row, nonce: nonce, kind: "permission",
                                                  choice: choice});
      if (answer.status === 202 && answer.body.send) {
        noteBoot(answer.body.boot);
        sent[answer.body.send.id] = {text: label, boot: answer.body.boot, row: row, live: true,
                                     kind: "permission"};
        if (talk.data && talk.key === row) {
          talk.data.sends = [...(talk.data.sends || []), answer.body.send];
        }
        closeSheet();
      } else {
        message(ORACLE.fill(WORDS.talk_refused, {reason: refusalText(answer.body,
                                                                     answer.status)}));
      }
    } catch (err) {
      message(ORACLE.fill(WORDS.talk_unreached, {error: err.message}));
    }
    mergeSends();
    draw();
    wakeTalk();
  }

  // The Phone rules screen (ADR-029 increment 6): read when it opens, and
  // again after a removal, whose result it says.
  async function readRules() {
    const said = ui.rules && ui.rules.said;
    try {
      const response = await fetch("/api/rules", {cache: "no-store", credentials: "same-origin"});
      ui.rules = Object.assign({said: said}, await response.json());
    } catch (err) {
      ui.rules = {said: said, error: err.message};
    }
    if (ui.screen === "rules") draw();
  }
  function askRemoveRule(id) {
    const rule = ((ui.rules && ui.rules.rules) || []).find((r) => r.id === id);
    if (!rule) return;
    closeSheet();
    showSheet(ORACLE.ruleSheet(h, on, rule));
  }
  async function removeRuleNow(id) {
    let said;
    try {
      const answer = await talkPost("/api/rules/remove", {id: id,
                                                          nonce: (ui.rules || {}).nonce || ""});
      said = answer.status === 200
        ? (answer.body.outcome === "gone" ? WORDS.rule_gone : WORDS.rule_removed)
        : ORACLE.fill(WORDS.rule_not_removed, {reason: answer.body.error
                                                         || "HTTP " + answer.status});
    } catch (err) {
      said = ORACLE.fill(WORDS.rule_not_removed, {reason: err.message});
    }
    closeSheet();
    ui.rules = {said: said};
    await readRules();
    loop.wake();
  }

  // The screens a step back finds as they were left: the scroll position and
  // what "<n> more" had shown.
  const KEEPS_PLACE = ["overview", "reviews"];
  function go(screen, key, push) {
    ui.scroll[ui.screen] = window.scrollY;
    ui.unfolded[ui.screen] = ui.more;
    ui.signing.typing = false;
    ui.overturn.typing = false;
    const returned = !push && KEEPS_PLACE.includes(screen);
    ui.screen = screen;
    ui.key = key || null;
    ui.more = (returned && ui.unfolded[screen]) || {};
    if (push) history.pushState({screen: screen, key: ui.key}, "");
    if (screen !== "conversation") stopTalk();
    else if (talk.key !== ui.key) openTalk(ui.key);
    if (screen === "rules") readRules();
    if (screen === "landing") openReview(ui.key);
    draw();
    window.scrollTo(0, returned ? (ui.scroll[screen] || 0) : 0);
    if (screen === "conversation" && talk.timer === null && !talk.reading) readTalk();
  }

  // -- the conversation: read on demand, every 2 s while open and seen ------------------
  function stopTalk() {
    if (talk.timer !== null) clearTimeout(talk.timer);
    talk.timer = null;
    talk.key = null;
    talk.data = null;
    talk.sends = [];
    talk.texts = {};
    composeError("");
    talk.unseen = false;
    talk.dropped = false;
    talk.failures = 0;
  }
  function openTalk(key) {
    stopTalk();
    ui.asking = null;
    talk.key = key;
  }
  function atBottom() {
    return window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 48;
  }
  function toBottom() {
    talk.unseen = false;
    const pill = byId("newpill");
    if (pill) pill.hidden = true;
    window.scrollTo(0, document.documentElement.scrollHeight);
  }
  function showTalk(data) {
    const changed = !talk.data || data.cursor !== talk.data.cursor;
    const pinned = !talk.data || atBottom();
    talk.data = data;
    talk.dropped = false;
    mergeSends();
    if (changed && !pinned) talk.unseen = true;
    draw();
    if (changed && pinned) toBottom();
  }
  function readTalk() {
    const reading = readTalkNow();
    talk.pending = reading;
    return reading;
  }
  async function readTalkNow() {
    talk.timer = null;
    const key = talk.key;
    if (ui.screen !== "conversation" || key === null || talk.reading) return;
    if (document.visibilityState !== "visible") return;
    talk.reading = true;
    let url = "/api/session?row=" + encodeURIComponent(key);
    if (talk.data && talk.data.cursor) url += "&after=" + encodeURIComponent(talk.data.cursor);
    try {
      const response = await fetch(url, {cache: "no-store", credentials: "same-origin",
                                         redirect: "manual"});
      if (ORACLE.moved(response)) {
        location.reload();
        return;
      }
      if (response.status === 404) {
        if (key === talk.key) {
          showTalk({live: false, turns: [], unreadable: false, cursor: "gone",
                    head: talk.data ? talk.data.head : null});
        }
      } else if (!response.ok) {
        throw new Error("HTTP " + response.status);
      } else {
        const data = await response.json();
        noteBoot(data.boot);
        if (key === talk.key) {
          showTalk(data.unchanged ? Object.assign({}, talk.data, data) : data);
        }
      }
      talk.failures = 0;
    } catch (err) {
      talk.failures += 1;
    } finally {
      talk.reading = false;
      if (key === talk.key && ui.screen === "conversation") {
        talk.timer = setTimeout(readTalk,
                                ORACLE.retryDelay(TALK_INTERVAL, talk.failures) * 1000);
      }
    }
  }
  function wakeTalk() {
    if (ui.screen !== "conversation" || talk.key === null) return;
    if (talk.timer !== null) clearTimeout(talk.timer);
    talk.timer = null;
    readTalk();
  }
  // Hidden past DROP_AFTER: the state read and the conversation go, with
  // every session's text in them; only how fresh the last read was stays.
  function dropText() {
    current = null;
    const state = loop.state;
    state.data = state.data ? {freshness: state.data.freshness} : null;
    talk.data = null;
    talk.unseen = false;
    talk.dropped = true;
    talk.sends = [];
    talk.texts = {};
    for (const id of Object.keys(sent)) sent[id].text = null;
    dropped = true;
    draw();
  }

  function showSheet(built) {
    const sheet = byId("sheet");
    sheet.replaceChildren(...built.nodes);
    sheet.hidden = false;
    byId("scrim").hidden = false;
    if (built.focus) built.focus.focus();
  }

  function stopCountdown() {
    if (countdownTimer !== null) clearInterval(countdownTimer);
    countdownTimer = null;
  }

  function closeSheet() {
    panelJob = null;
    stopCountdown();
    if (startPause !== null) clearTimeout(startPause);
    startPause = null;
    startForm = null;
    startBuilt = null;
    const sheet = byId("sheet");
    sheet.hidden = true;
    sheet.replaceChildren();
    byId("scrim").hidden = true;
  }

  function message(text) {
    showSheet(ORACLE.messageSheet(h, on, text, true));
  }

  function select(target) {
    if (!target) return;
    target.hidden = false;
    const range = document.createRange();
    range.selectNodeContents(target);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  // Over HTTPS, the clipboard; over plain HTTP it is not there, so the text is
  // selected instead (ADR-009 D5). Copying runs nothing and spends no nonce.
  function copy(text, button, target) {
    const said = () => {
      const label = button.firstChild && button.firstChild.tagName === "SPAN"
        ? button.firstChild : null;
      if (label) label.textContent = WORDS.copied;
      button.setAttribute("aria-label", WORDS.copied);
    };
    if (window.isSecureContext && navigator.clipboard) {
      navigator.clipboard.writeText(text).then(said, () => select(target));
    } else {
      select(target);
    }
  }

  // ``note`` travels with an overturn's key only (ADR-040 increment 4); the
  // nonce the Mac answers binds it, and the action sends the key and nonce.
  async function openConfirm(row, note) {
    closeSheet();
    showSheet(ORACLE.messageSheet(h, on, WORDS.loading, false));
    let data;
    try {
      const response = await fetch("/api/confirm?row=" + encodeURIComponent(row)
                                   + (note ? "&note=" + encodeURIComponent(note) : ""),
                                   {cache: "no-store", credentials: "same-origin"});
      data = await response.json();
    } catch (err) {
      message(ORACLE.fill(WORDS.confirm_failed, {error: err.message}));
      return;
    }
    const built = ORACLE.confirmSheet(h, on, data);
    showSheet(built);
    if (!built.run) return;
    expireIn(built, data.expires_in, () => openConfirm(row, note));
  }

  // Count the nonce down on a sheet; at zero the deed is off and "Look again" asks anew.
  function expireIn(built, seconds, again) {
    stopCountdown();
    const opened = Date.now();
    built.expiry.textContent = ORACLE.countdown(seconds).text;
    countdownTimer = setInterval(() => {
      const said = ORACLE.countdown(seconds - (Date.now() - opened) / 1000);
      built.expiry.textContent = said.text;
      if (!said.expired) return;
      stopCountdown();
      built.run.disabled = true;
      built.expiry.appendChild(h("button", {cls: "link", text: WORDS.look_again,
                                            on: {click: again}}));
    }, 1000);
  }

  // Ask the Mac what the sheet's fields would start. {data}, {error}, or null
  // when a later question has been asked since, whose answer is the one shown.
  async function askStart() {
    const asked = ++startAsked;
    try {
      const response = await fetch(ORACLE.startUrl(startForm),
                                   {cache: "no-store", credentials: "same-origin"});
      const data = await response.json();
      return asked === startAsked ? {data: data} : null;
    } catch (err) {
      return asked === startAsked ? {error: err.message} : null;
    }
  }

  async function openStart(project) {
    const start = current && current.view.start;
    if (!start || !start.projects.length) return;
    closeSheet();
    startForm = {project: project || start.projects[0].id, label: "", prompt: "", model: ""};
    showSheet(ORACLE.messageSheet(h, on, WORDS.loading, false));
    const answer = await askStart();
    if (!answer || !startForm) return;
    if (answer.error) {
      message(ORACLE.fill(WORDS.confirm_failed, {error: answer.error}));
      return;
    }
    const data = answer.data;
    if (!data.words) {
      message(data.refused ? ORACLE.fill(WORDS.not_run, {reason: data.refused})
                           : WORDS.nothing_to_run);
      return;
    }
    startForm.label = data.label || "";
    startBuilt = ORACLE.startSheet(h, on, start.projects, startForm, data);
    showSheet(startBuilt);
    expireIn(startBuilt, data.expires_in, askAgain);
  }

  // An edit: the deed waits, and the Mac is asked once the typing pauses.
  function startEdit(name, value) {
    if (!startForm || !startBuilt) return;
    startForm[name] = value;
    startBuilt.run.disabled = true;
    if (startPause !== null) clearTimeout(startPause);
    startPause = setTimeout(askAgain, 400);
  }

  async function askAgain() {
    startPause = null;
    if (!startBuilt) return;
    const built = startBuilt;
    startForm.project = built.picker.value;
    startForm.label = built.label.value;
    startForm.prompt = built.prompt.value;
    startForm.model = built.model.value;
    built.run.disabled = true;
    const answer = await askStart();
    if (!answer || startBuilt !== built) return;
    const data = answer.error ? {refused: ORACLE.fill(WORDS.confirm_failed,
                                                      {error: answer.error})} : answer.data;
    ORACLE.fillStart(h, built, data);
    if (built.nonce) expireIn(built, data.expires_in, askAgain);
  }

  function startAct() {
    if (!startBuilt || !startBuilt.nonce) return;
    return postAction("/api/start", ORACLE.startBody(startBuilt.project, startBuilt.nonce));
  }

  function confirmAct(row, nonce) {
    return postAction("/api/act", ORACLE.actionBody(row, nonce));
  }

  async function postAction(url, body) {
    stopCountdown();
    let response, data;
    try {
      response = await fetch(url, {
        method: "POST", cache: "no-store", credentials: "same-origin",
        headers: {"Content-Type": "application/json"}, body: body,
      });
      data = await response.json();
    } catch (err) {
      message(ORACLE.fill(WORDS.unreached, {error: err.message}));
      return;
    }
    if (response.status !== 202) {
      message(ORACLE.fill(WORDS.not_run, {reason: data.error || "HTTP " + response.status}));
      return;
    }
    showSheet(ORACLE.resultSheet(h, on, ui, data.job));
    if (data.job.state !== "done") pollJob(data.job.id);
  }

  function pollJob(id) {
    panelJob = id;
    const poll = async () => {
      if (panelJob !== id) return;
      try {
        const response = await fetch("/api/job?id=" + encodeURIComponent(id),
                                     {cache: "no-store", credentials: "same-origin"});
        const verdict = ORACLE.jobPoll(response.status);
        if (verdict === "lost") {
          if (panelJob === id) message(WORDS.lost);
          return;
        }
        if (verdict === "show") {
          const job = await response.json();
          if (panelJob !== id) return;
          showSheet(ORACLE.resultSheet(h, on, ui, job));
          if (job.state === "done") return;
        }
      } catch (err) {}
      setTimeout(poll, 1000);
    };
    setTimeout(poll, 1000);
  }

  // Web push (ADR-027 increment 4). The worker is registered once the Mac
  // offers push, and this browser's own subscription is read again on every
  // refresh, since only the browser knows it.
  let pushReg = null;
  let pushAsked = false;

  function pushPrepare(data) {
    const offered = data.view.push;
    if (!offered || !offered.available) return;
    const local = ui.push;
    local.supported = !!(window.isSecureContext && navigator.serviceWorker && window.PushManager);
    local.homeScreen = !local.supported && navigator.standalone === false;
    if (!local.supported) return;
    if (pushReg) {
      pushReg.pushManager.getSubscription().then((sub) => {
        if (!!sub !== local.subscribed) { local.subscribed = !!sub; draw(); }
      }, () => {});
      return;
    }
    if (pushAsked) return;
    pushAsked = true;
    (async () => {
      try {
        pushReg = await navigator.serviceWorker.register("/sw.js");
        local.subscribed = !!(await pushReg.pushManager.getSubscription());
        if (typeof Notification !== "undefined" && Notification.permission === "denied") {
          local.blocked = true;
        }
      } catch (err) {
        local.error = err && err.message ? err.message : String(err);
      }
      draw();
    })();
  }

  async function pushPost(url, body) {
    const response = await fetch(url, {
      method: "POST", cache: "no-store", credentials: "same-origin",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
    });
    if (response.ok) return;
    let error = "HTTP " + response.status;
    try { error = (await response.json()).error || error; } catch (e) {}
    throw new Error(error);
  }

  // The tap: subscribe first, while the tap still counts as the person's, so
  // the browser asks its permission; then hand the subscription to the Mac.
  async function pushOn() {
    const offered = current && current.view.push;
    if (!pushReg || !offered || !offered.key) return;
    const local = ui.push;
    const options = {userVisibleOnly: true, applicationServerKey: ORACLE.keyBytes(offered.key)};
    local.busy = true;
    local.error = "";
    local.blocked = false;
    draw();
    try {
      let sub;
      try {
        sub = await pushReg.pushManager.subscribe(options);
      } catch (err) {
        if (!err || err.name !== "InvalidStateError") throw err;
        const old = await pushReg.pushManager.getSubscription();
        if (old) await old.unsubscribe();
        sub = await pushReg.pushManager.subscribe(options);
      }
      await pushPost("/api/push/subscribe", sub);
      local.subscribed = true;
    } catch (err) {
      if (err && err.name === "NotAllowedError") local.blocked = true;
      else local.error = err && err.message ? err.message : String(err);
    }
    local.busy = false;
    draw();
    loop.wake();
  }

  async function pushOff() {
    const local = ui.push;
    local.busy = true;
    local.error = "";
    draw();
    try {
      const sub = pushReg ? await pushReg.pushManager.getSubscription() : null;
      const endpoint = sub ? sub.endpoint : null;
      if (sub) await sub.unsubscribe();
      await pushPost("/api/push/unsubscribe", {endpoint: endpoint});
      local.subscribed = false;
    } catch (err) {
      local.error = err && err.message ? err.message : String(err);
    }
    local.busy = false;
    draw();
    loop.wake();
  }

  // Signed rulings (ADR-037 increment 1): the passkey's own sheet (Face ID)
  // is the confirm, so the tap goes straight to navigator.credentials.
  async function signingPost(url, body) {
    const response = await fetch(url, {
      method: "POST", cache: "no-store", credentials: "same-origin",
      headers: {"Content-Type": "application/json"}, body: JSON.stringify(body),
    });
    let answer = {};
    try { answer = await response.json(); } catch (e) {}
    if (!response.ok) throw new Error(answer.error || ("HTTP " + response.status));
    return answer;
  }

  // A credential call is the tap's first deed (BUG_175): WebKit opens the
  // passkey sheet only inside the tap's transient user activation, which a
  // modal prompt, an awaited round trip or a .then before it would spend.
  function credentialError(err) {
    if (!err) return "unknown error";
    const message = err.message || String(err);
    return err.name && err.name !== "Error" ? err.name + ": " + message : message;
  }

  async function signRequest(id) {
    const signing = current && current.view.signing;
    const r = signing && (signing.requests || []).find((x) => x.id === id);
    if (!r) return;
    const local = ui.signing;
    local.busy = true;
    local.error = "";
    delete local.said[id];
    draw();
    try {
      const got = await navigator.credentials.get({publicKey: {
        challenge: ORACLE.keyBytes(r.challenge), rpId: r.rp_id, userVerification: "required",
        timeout: PASSKEY_TIMEOUT,
        allowCredentials: (r.keys || []).map((k) => ({type: "public-key",
                                                      id: ORACLE.keyBytes(k)})),
      }});
      await signingPost("/api/signing/sign", {request: id, assertion: {
        key_id: b64url(got.rawId),
        authenticator_data: b64url(got.response.authenticatorData),
        client_data_json: b64url(got.response.clientDataJSON),
        signature: b64url(got.response.signature),
      }});
      local.said[id] = {failed: false, text: WORDS.signing_signed};
    } catch (err) {
      local.said[id] = {failed: true, text: ORACLE.fill(WORDS.signing_failed,
                                                        {error: credentialError(err)})};
    }
    local.busy = false;
    draw();
    loop.wake();
  }

  // A ruling declined (ADR-037 D30): the note, if any, and no passkey. The
  // card stays until the next refresh, which no longer lists the request.
  async function declineRequest(id) {
    const local = ui.signing;
    const note = (local.declining[id] || "").trim();
    local.busy = true;
    delete local.said[id];
    draw();
    try {
      await signingPost("/api/signing/decline", {request: id, note: note || null});
      delete local.declining[id];
      local.declined[id] = true;
      local.said[id] = {failed: false, text: WORDS.signing_declined};
    } catch (err) {
      local.said[id] = {failed: true, text: ORACLE.fill(WORDS.signing_decline_failed,
                                                        {error: credentialError(err)})};
    }
    local.busy = false;
    local.typing = false;
    draw();
    loop.wake();
  }

  // A further device's key, approved by a key of its name (ADR-037 D12): the
  // challenge is in the view, so the tap's first deed is the credential call.
  async function approvePending(id) {
    const signing = current && current.view.signing;
    const p = signing && (signing.pending || []).find((x) => x.id === id);
    if (!p || !p.approvable) return;
    const local = ui.signing;
    local.busy = true;
    local.error = "";
    local.approved = "";
    draw();
    try {
      const got = await navigator.credentials.get({publicKey: {
        challenge: ORACLE.keyBytes(p.challenge), rpId: p.rp_id, userVerification: "required",
        timeout: PASSKEY_TIMEOUT,
        allowCredentials: (p.keys || []).map((k) => ({type: "public-key",
                                                      id: ORACLE.keyBytes(k)})),
      }});
      await signingPost("/api/signing/approve", {pending: id, assertion: {
        key_id: b64url(got.rawId),
        authenticator_data: b64url(got.response.authenticatorData),
        client_data_json: b64url(got.response.clientDataJSON),
        signature: b64url(got.response.signature),
      }});
      local.approved = ORACLE.fill(WORDS.signing_approved, {name: p.name});
    } catch (err) {
      local.error = ORACLE.fill(WORDS.signing_approve_failed, {error: credentialError(err)});
    }
    local.busy = false;
    draw();
    loop.wake();
  }

  // The passkey sheet may stay open PASSKEY_TIMEOUT; options are held only
  // while their challenge outlives it by HELD_MARGIN, so the POST after the
  // sheet still finds the challenge live.
  const PASSKEY_TIMEOUT = 120000;
  const HELD_MARGIN = 30000;
  function heldFresh(held) {
    return !!held && Date.now() - held.at + PASSKEY_TIMEOUT + HELD_MARGIN
                     < held.body.seconds * 1000;
  }

  // The creation options, fetched before the tap: when the name field takes
  // focus or a name is typed, and on a refresh once those held go stale.
  // Each fetch is one challenge; the Mac drops the expired ones.
  async function prepareRegistration() {
    const local = ui.signing;
    if (local.fetching || local.busy || heldFresh(local.options)) return;
    local.options = null;
    local.fetching = true;
    try {
      const response = await fetch("/api/signing/register", {cache: "no-store",
                                                             credentials: "same-origin"});
      let body = {};
      try { body = await response.json(); } catch (e) {}
      if (!response.ok) throw new Error(body.error || ("HTTP " + response.status));
      local.options = {at: Date.now(), body: body};
      if (local.hint === WORDS.signing_preparing) local.hint = "";
    } catch (err) {
      local.error = ORACLE.fill(WORDS.signing_register_failed, {error: credentialError(err)});
    }
    local.fetching = false;
    draw();
  }

  function signingPrepare(data) {
    const offered = data.view.signing;
    const local = ui.signing;
    if (!offered || !offered.available || !local.supported) return;
    if (local.typing || (local.name || "").trim()) prepareRegistration();
  }

  async function registerPasskey() {
    const local = ui.signing;
    local.typing = false;
    local.error = "";
    local.hint = "";
    const name = (local.name || "").trim();
    if (!name) {
      local.hint = WORDS.signing_name_needed;
      draw();
      return;
    }
    const held = heldFresh(local.options) ? local.options.body : null;
    local.options = null;
    if (!held) {
      local.hint = WORDS.signing_preparing;
      draw();
      prepareRegistration();
      return;
    }
    local.busy = true;
    draw();
    try {
      const made = await navigator.credentials.create({publicKey: {
        challenge: ORACLE.keyBytes(held.challenge),
        rp: {id: held.rp_id, name: "invariant"},
        user: {id: ORACLE.keyBytes(held.user_id), name: name, displayName: name},
        pubKeyCredParams: [{type: "public-key", alg: -7}],
        authenticatorSelection: {residentKey: "required", userVerification: "required"},
        attestation: "none", timeout: PASSKEY_TIMEOUT,
      }});
      await signingPost("/api/signing/register", {
        challenge_id: held.challenge_id, name: name,
        attestation_object: b64url(made.response.attestationObject),
        client_data_json: b64url(made.response.clientDataJSON),
      });
      local.name = "";
    } catch (err) {
      local.error = ORACLE.fill(WORDS.signing_register_failed, {error: credentialError(err)});
    }
    local.busy = false;
    draw();
    loop.wake();
    if (local.name.trim()) prepareRegistration();
  }

  // Bytes as unpadded base64url, the way the Mac reads them; no btoa, so it
  // runs in every engine the suite drives.
  function b64url(buffer) {
    const bytes = new Uint8Array(buffer);
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
    let out = "";
    for (let i = 0; i < bytes.length; i += 3) {
      const n = (bytes[i] << 16) | ((bytes[i + 1] || 0) << 8) | (bytes[i + 2] || 0);
      const chars = [18, 12, 6, 0].map((shift) => alphabet[(n >> shift) & 63]);
      out += chars.slice(0, Math.min(4, Math.ceil((bytes.length - i) * 4 / 3))).join("");
    }
    return out;
  }

  // A screen opened from a link: the link's own navigation is stopped.
  function openScreen(screen, event) {
    if (event && event.preventDefault) event.preventDefault();
    go(screen, null, true);
  }

  const on = {
    open: (key) => go("detail", key, true),
    back: () => {
      if (history.state && history.state.screen) history.back();
      else go("overview", null, false);
    },
    screen: openScreen,
    chain: (key) => go("chain", key, true),
    conversation: (key) => go("conversation", key, true),
    reply: (key) => { compose.focus = true; go("conversation", key, true); },
    answer: (key) => go("conversation", key, true),
    permission: openPermission,
    answerPermission: answerPermission,
    phoneRules: () => { ui.rules = null; go("rules", null, true); },
    settings: () => go("settings", null, true),
    // A signing request's screen (ADR-043 increment 2); its card's Decline…
    // opens it with the note field already open.
    signature: (id) => go("signature", id, true),
    signatureDecline: (id) => {
      if (ui.signing.declining[id] === undefined) ui.signing.declining[id] = "";
      go("signature", id, true);
    },
    removeRule: askRemoveRule,
    removeRuleNow: removeRuleNow,
    pick: pickAnswer,
    otherOpen: openOther,
    otherInput: (qi, value) => { if (ui.asking) ui.asking.other[qi] = value; },
    sendOther: () => {
      const state = ui.asking;
      if (state && state.other[0].trim()) postAnswer([{choices: [], other: state.other[0]}]);
    },
    sendAnswer: sendAnswers,
    typing: (on) => {
      if (!ui.asking) return;
      ui.asking.typing = on;
      if (!on && ui.asking.stale) {
        ui.asking.stale = false;
        draw();
      }
    },
    undo: (id) => undoSend(id),
    toBottom: toBottom,
    toggle: (id, open) => { ui.open[id] = open; },
    // A period of All clear or a passed rule opened or closed: what it holds is
    // drawn only while it is open. A redraw that opens it again draws nothing.
    unfold: (id, open) => {
      if (!!ui.open[id] === open) return;
      ui.open[id] = open;
      draw();
    },
    landing: (id) => go("landing", id, true),
    more: (id) => { ui.more[id] = true; draw(); },
    confirm: (row) => openConfirm(row),
    act: (row, nonce) => confirmAct(row, nonce),
    newSession: (project) => openStart(project),
    startEdit: startEdit,
    startAct: startAct,
    // A start's card: its result, live while it runs; a window that never
    // came is shown as the failure the card says it is.
    startJob: (card) => {
      const job = ((current && current.jobs) || []).find((j) => j.id === card.start);
      if (!job) return;
      closeSheet();
      const shown = card.result ? Object.assign({}, job, {ok: false, words: card.result}) : job;
      showSheet(ORACLE.resultSheet(h, on, ui, shown));
      if (!card.result && job.state !== "done") pollJob(job.id);
    },
    copy: copy,
    close: closeSheet,
    pushOn: pushOn,
    pushOff: pushOff,
    signRequest: signRequest,
    declineOpen: (id) => {
      if (ui.signing.declining[id] === undefined) ui.signing.declining[id] = "";
      draw();
    },
    declineNote: (id, value) => { ui.signing.declining[id] = value; },
    declineRequest: declineRequest,
    registerPasskey: registerPasskey,
    approvePending: approvePending,
    signingName: (value) => {
      ui.signing.name = value;
      if (value.trim()) prepareRegistration();
    },
    signingTyping: (typing) => {
      ui.signing.typing = typing;
      if (typing) prepareRegistration();
    },
    overturnNote: (key, value) => {
      ui.overturn.notes[key] = value;
      delete ui.overturn.empty[key];
    },
    // Leaving the field draws nothing at once, so the tap that left it still
    // finds its pill (BUG_175's rule); the next refresh draws.
    overturnTyping: (typing) => { ui.overturn.typing = typing; },
    overturnSend: (key) => {
      ui.overturn.typing = false;
      const note = (ui.overturn.notes[key] || "").trim();
      if (!note) {
        ui.overturn.empty[key] = true;
        draw();
        return;
      }
      openConfirm(key, note);
    },
  };

  function render(data) {
    current = data;
    dropped = false;
    noteBoot(data.boot);
    pushPrepare(data);
    signingPrepare(data);
    draw();
    const banner = byId("banner");
    banner.textContent = data.freshness.banner || "";
    banner.hidden = !data.freshness.banner;
    document.title = data.view.doc_title;
  }

  const loop = ORACLE.makeLoop({
    interval: DEFAULT_INTERVAL,
    now: () => Date.now(),
    fetchState: async () => {
      const response = await fetch("/api/state", {cache: "no-store", credentials: "same-origin",
                                                  redirect: "manual"});
      if (ORACLE.moved(response)) {
        location.reload();
        throw new Error(WORDS.moved);
      }
      if (response.status === 401) {
        const unpaired = new Error(WORDS.not_paired_any_more);
        unpaired.unpaired = true;
        throw unpaired;
      }
      if (!response.ok) {
        let error = "HTTP " + response.status;
        try { error = (await response.json()).error || error; } catch (e) {}
        throw new Error(error);
      }
      return response.json();
    },
    schedule: (fn, ms) => setTimeout(fn, ms),
    cancel: (handle) => clearTimeout(handle),
    onData: (data) => { lastError = ""; render(data); showAge(); },
    onError: (err, failures) => {
      // An unpaired device is told what to run, not that a retry follows.
      lastError = err.unpaired ? WORDS.unpaired
        : ORACLE.fill(WORDS.refresh_failed, {count: failures, error: err.message});
      showAge();
    },
  });

  function showAge() {
    const data = loop.state.data;
    const staleAfter = data ? data.freshness.stale_after : STALE_INTERVALS * DEFAULT_INTERVAL;
    const said = ORACLE.freshnessText(ORACLE.ageOf(loop.state, Date.now()), staleAfter);
    byId("freshtext").textContent = said.text;
    byId("fresh").className = "fresh" + (said.stale || lastError ? " stale" : "");
    const error = byId("error");
    error.textContent = lastError;
    error.hidden = !lastError;
  }

  window.addEventListener("popstate", (event) => {
    const state = event.state || {screen: "overview", key: null};
    if (state.screen !== ui.screen || (state.key || null) !== ui.key) {
      go(state.screen, state.key, false);
    }
  });
  byId("refresh").addEventListener("click", () => loop.wake());
  byId("settings").addEventListener("click", () => on.settings());
  byId("scrim").addEventListener("click", closeSheet);
  setInterval(showAge, 1000);
  let dropTimer = null;
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible") {
      if (dropTimer !== null) clearTimeout(dropTimer);
      dropTimer = null;
      if (hiddenAt !== null && Date.now() - hiddenAt >= DROP_AFTER * 1000) dropText();
      hiddenAt = null;
      loop.wake();
      wakeTalk();
      return;
    }
    hiddenAt = Date.now();
    dropTimer = setTimeout(() => { dropTimer = null; dropText(); }, DROP_AFTER * 1000);
  });
  window.addEventListener("scroll", () => {
    if (ui.screen === "conversation" && talk.unseen && atBottom()) toBottom();
  });
  for (const name of ["online", "pageshow", "focus"]) {
    window.addEventListener(name, () => loop.wake());
  }
  // iOS does not blur a field when a button is tapped, so a hold that only
  // blur ends could stay on and freeze the overview (BUG_175). Any touch or
  // pointer off the name field ends it; nothing is drawn here, so the tap
  // still finds the node it landed on.
  for (const name of ["pointerdown", "touchstart"]) {
    document.addEventListener(name, (event) => {
      if (ui.signing.typing && !(event.target && event.target.classList
          && (event.target.classList.contains("signing-name-input")
              || event.target.classList.contains("signing-note-input")))) {
        ui.signing.typing = false;
      }
      if (ui.overturn.typing && !(event.target && event.target.classList
          && event.target.classList.contains("overturn-note-input"))) {
        ui.overturn.typing = false;
      }
    }, true);
  }
  // Opened from the new app: its place is a step from the overview, so Back
  // leads there, and the address is let go, so a reload does not go back to it.
  const place = ORACLE.asked(location.search);
  if (place) {
    history.replaceState(null, "", "/");
    go(place.screen, place.key, true);
  }
  loop.tick();
}
"""

#: The Settings button's icon (ADR-043 increment 2): two slider lines, a knob
#: on each, 20 px at stroke 2.
_SETTINGS_ICON = (
    '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M4 8h3M11 8h9M4 16h9M17 16h3"></path>'
    '<circle cx="9" cy="8" r="2"></circle><circle cx="15" cy="16" r="2"></circle></svg>'
)

_REFRESH_ICON = (
    '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M21 12a9 9 0 1 1-2.6-6.4"></path><path d="M21 4v5h-5"></path></svg>'
)


#: Where the service worker is served: the root, so its scope is the whole page.
WORKER_PATH = "/sw.js"

#: The service worker (ADR-027 increment 4). It reads nothing and fetches
#: nothing: a push carries the banner's own text, sealed for this browser,
#: and the worker shows it; a tap focuses the open panel, else opens it.
_WORKER = """// The oracle's service worker: shows a push, opens the panel on a tap.
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = (event.data && event.data.json()) || {};
  } catch (err) {
    data = {};
  }
  const body = [data.subtitle, data.message].filter((part) => part).join("\\n");
  // An address on this page's own origin, or the front.
  const opens = /^\\/(?![\\/\\\\])/.test(data.opens || "") ? data.opens : "/";
  event.waitUntil(self.registration.showNotification(data.title || "invariant", {
    body: body, silent: data.silent === true, icon: "/icon-192.png", data: {url: opens}}));
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = (event.notification.data || {}).url || "/";
  event.waitUntil(self.clients.matchAll({type: "window", includeUncontrolled: true})
    .then((windows) => {
      // A screen of the app: the open app is told, and goes there itself, or not while
      // something is typed or signed in it.
      if (url.startsWith("/app/")) {
        const app = windows.find((client) => "focus" in client && client.url
          && /^\\/app(\\/|$)/.test(new URL(client.url).pathname));
        if (app) {
          return Promise.resolve(app.focus()).then(() => app.postMessage({opens: url}));
        }
      }
      // The front is any open window; another screen is the window that shows it,
      // so nothing typed in one is lost under it.
      for (const client of windows) {
        if ("focus" in client && (url === "/" || (client.url || "").endsWith(url))) {
          return client.focus();
        }
      }
      return self.clients.openWindow(url);
    }));
});
"""


def service_worker() -> str:
    """The service worker's script, served at :data:`WORKER_PATH` to a paired device."""
    return _WORKER


#: Where the manifest and the icons are served, and each icon's size in pixels.
MANIFEST_PATH = "/manifest.webmanifest"
APPLE_TOUCH_ICON = "/icon-180.png"
ICONS = {APPLE_TOUCH_ICON: 180, "/icon-192.png": 192, "/icon-512.png": 512}
_MANIFEST_ICONS = ("/icon-192.png", "/icon-512.png")


def manifest(words: Mapping[str, str]) -> str:
    """The web app manifest: the panel, standalone, on its own dark ground."""
    return json.dumps({
        "name": words["app_name"],
        "short_name": words["app_short_name"],
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": token("bg"),
        "theme_color": token("bg"),
        "icons": [{"src": path, "sizes": f"{ICONS[path]}x{ICONS[path]}", "type": "image/png"}
                  for path in _MANIFEST_ICONS],
    }, ensure_ascii=False, indent=2)


#: The glyph, in fractions of the icon's side: the summary strip's four
#: accents as a two-by-two grid of rounded tiles, inside the central circle a
#: maskable icon keeps (radius 0.4), on the page's ground.
_GLYPH_MARGIN, _GLYPH_GAP, _GLYPH_RADIUS = 0.25, 0.05, 0.05
_GLYPH_ACCENTS = (("accent-needs", "accent-problem"), ("accent-working", "accent-idle"))


def _rgb(hex_colour: str) -> tuple[int, int, int]:
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


def _tile_cover(x: float, y: float, box: tuple[float, float, float, float],
                radius: float) -> float:
    """How much of the pixel centred on ``(x, y)`` a rounded box covers, 0 to 1.

    The box's signed distance, read as a coverage over one pixel's width, so
    the edges are smooth without supersampling.
    """
    left, top, right, bottom = box
    cx, cy = (left + right) / 2, (top + bottom) / 2
    qx = abs(x - cx) - ((right - left) / 2 - radius)
    qy = abs(y - cy) - ((bottom - top) / 2 - radius)
    outside = (max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2) ** 0.5
    distance = outside + min(max(qx, qy), 0.0) - radius
    return min(max(0.5 - distance, 0.0), 1.0)


@cache
def icon(size: int) -> bytes:
    """The home-screen icon as a PNG, ``size`` pixels square: one of :data:`ICONS`."""
    if size not in ICONS.values():
        raise ValueError(f"no {size}-pixel icon; the sizes are {sorted(ICONS.values())}")
    ground = _rgb(token("bg"))
    side = (1 - 2 * _GLYPH_MARGIN - _GLYPH_GAP) / 2
    tiles = []
    for row, names in enumerate(_GLYPH_ACCENTS):
        for column, name in enumerate(names):
            left = (_GLYPH_MARGIN + column * (side + _GLYPH_GAP)) * size
            top = (_GLYPH_MARGIN + row * (side + _GLYPH_GAP)) * size
            tiles.append(((left, top, left + side * size, top + side * size), _rgb(token(name))))
    radius = _GLYPH_RADIUS * size
    blank = bytes(ground) * size
    raw = bytearray()
    for y in range(size):
        line = bytearray(blank)
        for (left, top, right, bottom), colour in tiles:
            if not top - 1 <= y <= bottom:
                continue
            for x in range(max(int(left) - 1, 0), min(int(right) + 2, size)):
                cover = _tile_cover(x + 0.5, y + 0.5, (left, top, right, bottom), radius)
                if cover:
                    line[3 * x:3 * x + 3] = bytes(
                        round(g + (c - g) * cover) for g, c in zip(ground, colour))
        raw += b"\x00" + line
    return _png(size, size, bytes(raw))


def _png(width: int, height: int, raw: bytes) -> bytes:
    """An 8-bit RGB PNG of ``raw``: each row its filter byte, then its pixels."""
    def chunk(kind: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def _app_head(words: Mapping[str, str]) -> str:
    """What makes the panel a home-screen app: its manifest, icon and iOS tags."""
    return (
        f'<link rel="manifest" href="{MANIFEST_PATH}" crossorigin="use-credentials">'
        f'<link rel="apple-touch-icon" sizes="180x180" href="{APPLE_TOUCH_ICON}">'
        '<meta name="apple-mobile-web-app-capable" content="yes">'
        '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
        f'<meta name="apple-mobile-web-app-title" '
        f'content="{escape(words["app_short_name"], quote=True)}">'
        f'<meta name="theme-color" content="{token("bg")}">'
    )


def _document(nonce: str, title: str, body: str, script: str = "", head: str = "") -> str:
    tail = f'<script nonce="{nonce}">{script}</script>' if script else ""
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1, '
        'viewport-fit=cover">'
        '<meta name="color-scheme" content="dark">'
        f"{head}<title>{escape(title)}</title>"
        f'<style nonce="{nonce}">{_STYLE}</style></head>'
        f"<body>{body}{tail}</body></html>\n"
    )


def _warning(warning: str | None) -> str:
    return f'<div id="insecure" class="notice">{escape(warning)}</div>' if warning else ""


def _script_json(value: object) -> str:
    """JSON that cannot end the ``<script>`` it sits in."""
    return (json.dumps(value, ensure_ascii=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def page(nonce: str, words: Mapping[str, str], interval: float = DEFAULT_INTERVAL,
         warning: str | None = None, app: bool = False) -> str:
    """The panel: a header with its freshness line, then the screen the script draws.

    ``words`` are ``oracle/panel``'s fixed strings, embedded for the script.
    With ``app`` the header has the way to the new app (DEC_ADR_045_D17), which
    is there only when this server serves it.
    """
    new_app = (f'<a id="newapp" class="iconbtn" href="/app/">{escape(words["new_app"])}</a>'
               if app else "")
    body = (
        '<header id="top"><div class="headrow"><div class="headtext">'
        f'<h1 id="title">{escape(words["title"])}</h1>'
        f'<div id="fresh" class="fresh stale"><span class="dot" aria-hidden="true"></span>'
        f'<span id="freshtext">{escape(words["never"])}</span></div></div>'
        f'<div class="headbtns">{new_app}'
        f'<button id="settings" class="iconbtn" aria-label="{escape(words["settings"])}">'
        f"{_SETTINGS_ICON}</button>"
        f'<button id="refresh" class="iconbtn" aria-label="{escape(words["refresh"])}">'
        f"{_REFRESH_ICON}</button></div></div>"
        f"{_warning(warning)}"
        '<div id="banner" class="notice" hidden></div>'
        '<div id="error" class="notice" hidden></div></header>'
        '<main id="screen"></main>'
        '<div id="composer" hidden></div>'
        '<div id="scrim" hidden></div>'
        '<div id="sheet" role="dialog" aria-modal="true" hidden></div>'
    )
    script = (
        _SCRIPT.replace("__MAX_BACKOFF__", f"{MAX_BACKOFF:g}")
        .replace("__STALE_INTERVALS__", str(STALE_INTERVALS))
        .replace("__INTERVAL__", f"{interval:g}")
        .replace("__TALK_INTERVAL__", f"{CONVERSATION_INTERVAL:g}")
        .replace("__DROP_AFTER__", f"{BACKGROUND_DROP:g}")
        .replace("__WORDS__", _script_json(dict(words)))
    )
    return _document(nonce, words["title"], body, script, head=_app_head(words))


_NOT_TRUSTED = "This device is not trusted yet"


def message(nonce: str, title: str, text: str) -> str:
    return _document(nonce, title, f"<h1>{escape(title)}</h1><p>{escape(text)}</p>")


def not_trusted(nonce: str, code: str = "", *, warning: str | None = None,
                said: str | None = None) -> str:
    """All a device that is not trusted ever sees: no rows, no project, no name
    (ADR-045 I19B). It has the field for the code itself, so a home-screen app, which may
    not share the browser's cookie (ADR-009 D10), is trusted from inside itself.

    ``code`` is the one a link brought. Opening that spends nothing; the button does.
    ``said`` is why the last one was not taken.
    """
    refused = f'<p class="refused">{escape(said)}</p>' if said else ""
    body = (
        f'<main class="untrusted"><h1>{_NOT_TRUSTED}</h1>'
        f"{_warning(warning)}"
        "<p>Until you add it, it sees nothing. On a device that is trusted, open Settings, "
        "Trusted devices, and tap “Trust another device”.</p>"
        f"{refused}"
        '<form method="post" action="/pair">'
        '<label>The code <input name="code" required autocomplete="one-time-code" '
        f'autocapitalize="characters" value="{escape(code, quote=True)}"></label>'
        '<button type="submit">Trust this device</button></form>'
        '<p class="note">No other device at hand? The Mac can make a code too.</p>'
        '<details class="disclosure"><summary>How, at the Mac</summary>'
        '<div class="disclosure-body"><p>Run this line there:</p>'
        '<p class="mono scroll">invariant oracle web pair</p></div></details></main>'
    )
    return _document(nonce, _NOT_TRUSTED, body)

"""What a browser gets that is neither the app nor an answer of its interface (ADR-045 I27).

The page of a device that is not trusted, with the field for its code; a plain message; the
manifest of the home-screen app, its icons and the worker that shows an alert, each with its
address; the words of a page without a secure connection and of a code that was refused; and
where the two addresses are that moved (I27C): the old page's, and what an address from before
leads to.

Every page is whole in itself: its style is in it, it has no script, and :func:`policy` lets
it ask for nothing. It names no project, no task and nobody. The icons are drawn here from the
tokens, never fetched or shipped as files, and the worker reads nothing: an alert carries its
own text.

**It learns nothing of who asks.** ``oracle/web`` decides who is trusted and what is served
to whom; this module is values and functions that answer text or bytes, and imports nothing
of the oracle. No pattern is named.
"""

from __future__ import annotations

import json
import re
import struct
import zlib
from functools import cache
from html import escape
from urllib.parse import parse_qs

# -- the addresses that moved ------------------------------------------------------------------

#: Where the old page stands. The app's own name for it is ``TODAY`` in ``ui/base-path.ts``.
OLD_PAGE = "/old"

#: Where the app stood until it took the front. Home screens, tabs and kept notices hold it.
_BEFORE = "/app"


def leads_to(path: str, query: str) -> str | None:
    """Where an address from before the app took the front is now, its query kept as it came;
    ``None`` for one that did not move.

    It is built from the path alone and begins with one stroke, so it stays on this origin:
    a browser takes ``//`` and ``/\\`` for the start of another one, and overlooks a tab or a
    line break between them. Each step is shorter or ends at the old page, so none leads in
    a circle.
    """
    asked = f"?{query}" if query else ""
    if path == _BEFORE or path.startswith(f"{_BEFORE}/"):
        return "/" + path[len(_BEFORE):].lstrip("/\\\t\r\n") + asked
    if path == "/" and "open" in parse_qs(query, keep_blank_values=True):
        return OLD_PAGE + asked
    return None


# -- what is said ----------------------------------------------------------------------------

#: On a page that is served without a secure connection.
INSECURE = ("This page is not over HTTPS, so signing and alerts are off. The Mac has no "
            "certificate from Tailscale yet. To see why, run on the Mac: invariant oracle status.")
#: Why a code was not taken, on the page it was typed on (ADR-045 I19B).
CODE_REFUSED = ("This code does not work. It is wrong, it was used before, or it has ended. "
                "Make a new one on a device that is trusted, or at the Mac.")
CODE_FROM_ELSEWHERE = ("This code did not come from this page, so nothing was changed. "
                       "Type it here.")
NOT_KEPT = "The Mac could not keep this device. Nothing was changed. Look at it on the Mac."

_NOT_TRUSTED = "This device is not trusted yet"

# -- how it looks ------------------------------------------------------------------------------

#: The colours of these pages and of the icons, declared once.
TOKENS = """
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
    """A colour token's value, as :data:`TOKENS` declares it: the one source."""
    found = re.search(rf"--{re.escape(name)}:\s*(#[0-9A-F]{{6}});", TOKENS)
    if found is None:
        raise KeyError(name)
    return found.group(1)


#: The rules these pages use, and no other.
_STYLE = TOKENS + """
* { box-sizing: border-box; overflow-wrap: normal; word-break: normal; }
body { margin: 0; background: var(--bg); color: var(--text); font: 15px/22px var(--font);
       padding: calc(16px + env(safe-area-inset-top)) calc(16px + env(safe-area-inset-right))
                calc(34px + env(safe-area-inset-bottom)) calc(16px + env(safe-area-inset-left)); }
button { font: inherit; color: inherit; border: 0; background: none; cursor: pointer;
         -webkit-tap-highlight-color: transparent; }
h1, h2, p { margin: 0; }
.notice { border-radius: 14px; padding: 10px 14px; font-size: 14px; line-height: 20px; }
#insecure { background: var(--tile-problem); color: var(--accent-problem); font-weight: 600; }
.note { font-size: 14px; line-height: 20px; color: var(--text-secondary); }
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
.refused { color: var(--accent-problem); }
.untrusted { display: flex; flex-direction: column; gap: 12px; max-width: 480px; }
form { display: grid; gap: 12px; max-width: 360px; margin-top: 16px; }
form input { font: inherit; padding: 10px; text-transform: uppercase; letter-spacing: .1em;
             min-height: 44px; }
form button { min-height: 44px; background: var(--accent-primary); color: #FFFFFF;
              border-radius: 12px; font-weight: 600; }
"""

# -- the pages ---------------------------------------------------------------------------------


def policy(nonce: str) -> str:
    """What a page here may do: use its own style and send its own form."""
    return (f"default-src 'none'; style-src 'nonce-{nonce}'; form-action 'self'; "
            "base-uri 'none'; frame-ancestors 'none'")


def _document(nonce: str, title: str, body: str) -> str:
    return (
        "<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1, '
        'viewport-fit=cover">'
        '<meta name="color-scheme" content="dark">'
        f"<title>{escape(title)}</title>"
        f'<style nonce="{nonce}">{_STYLE}</style></head>'
        f"<body>{body}</body></html>\n"
    )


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
    over_http = (f'<div id="insecure" class="notice">{escape(warning)}</div>'
                 if warning else "")
    refused = f'<p class="refused">{escape(said)}</p>' if said else ""
    body = (
        f'<main class="untrusted"><h1>{_NOT_TRUSTED}</h1>'
        f"{over_http}"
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


# -- the home-screen app ------------------------------------------------------------------------

#: What the app is called, and what stands under its icon.
APP_NAME = "Session Oracle"
APP_SHORT_NAME = "Oracle"

#: Where the manifest and the icons are served, and each icon's size in pixels. The addresses
#: never change: a home screen, a browser and a kept alert hold them.
MANIFEST_PATH = "/manifest.webmanifest"
APPLE_TOUCH_ICON = "/icon-180.png"
ICONS = {APPLE_TOUCH_ICON: 180, "/icon-192.png": 192, "/icon-512.png": 512}
_MANIFEST_ICONS = ("/icon-192.png", "/icon-512.png")


def manifest() -> str:
    """The web app manifest: what stands at the front, on its own, on the dark ground."""
    return json.dumps({
        "name": APP_NAME,
        "short_name": APP_SHORT_NAME,
        "id": "/",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": token("bg"),
        "theme_color": token("bg"),
        "icons": [{"src": path, "sizes": f"{ICONS[path]}x{ICONS[path]}", "type": "image/png"}
                  for path in _MANIFEST_ICONS],
    }, ensure_ascii=False, indent=2)


#: The glyph, in fractions of the icon's side: four of the colours as a
#: two-by-two grid of rounded tiles, inside the central circle a maskable icon
#: keeps (radius 0.4), on the page's ground.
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


# -- the worker ---------------------------------------------------------------------------------

#: Where the worker is served: the front, so that every address is in its reach.
WORKER_PATH = "/sw.js"

#: Its own policy: it fetches nothing, and an alert's icon is one of the icons here.
WORKER_POLICY = "default-src 'none'; img-src 'self'"

#: The service worker (ADR-027 increment 4). It reads nothing and fetches
#: nothing: a push carries the banner's own text, sealed for this browser,
#: and the worker shows it. A tap leads to one of two pages (ADR-045 I27C), which
#: it tells apart by where their windows stand; no tap ends with nothing.
_WORKER = """// The oracle's service worker: shows a push, and leads to the app on a tap.
const OLD = "__OLD__";
const BEFORE = "__BEFORE__";
// It keeps nothing, so a new one takes over at once and nothing is lost with the one before.
self.addEventListener("install", (event) => { event.waitUntil(self.skipWaiting()); });
self.addEventListener("activate", (event) => { event.waitUntil(self.clients.claim()); });
// Whether an address of this origin is `root` or below it, not merely spelled like it.
const below = (at, root) => (at.replace(/[?#].*$/, "") + "/").startsWith(root + "/");
// Where an address leads that was kept from before the app took the front: to the same one
// without its first part, begun with one stroke so that it stays on this origin; and what the
// front was asked to open is the old page's.
const leadsTo = (at) => {
  const now = below(at, BEFORE) ? "/" + at.slice(BEFORE.length).replace(/^[\\/\\\\\\s]+/, "") : at;
  return /^\\/\\?(.*&)?open(?=[=&]|$)/.test(now) ? OLD + now.slice(1) : now;
};
// Where a window stands on this origin.
const place = (client) => (client.url || "").replace(/^[a-z]+:\\/\\/[^\\/?#]*/i, "");
// The app is wherever neither the old page nor the field for a code is.
const isApp = (client) => "focus" in client
  && !below(place(client), OLD) && !below(place(client), "/pair");
self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = (event.data && event.data.json()) || {};
  } catch (err) {
    data = {};
  }
  const body = [data.subtitle, data.message].filter((part) => part).join("\\n");
  // An address on this page's own origin, or the front.
  const opens = /^\\/(?![\\/\\\\\\s])/.test(data.opens || "") ? data.opens : "/";
  event.waitUntil(self.registration.showNotification(data.title || "invariant", {
    body: body, silent: data.silent === true, icon: "/icon-192.png", data: {url: opens}}));
});
self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const url = leadsTo((event.notification.data || {}).url || "/");
  event.waitUntil(self.clients.matchAll({type: "window", includeUncontrolled: true})
    .then((windows) => {
      // The old page is never moved, since something may be typed in it: what it is to show
      // opens in a window of its own, and so does the app where only the old page is open.
      const app = below(url, OLD) ? undefined : windows.find(isApp);
      if (!app) return self.clients.openWindow(url);
      // The open app is told, and goes there itself, or not while something is typed or
      // signed in it. One that was not loaded since it stood elsewhere knows its addresses
      // in their form from then.
      const told = below(place(app), BEFORE) ? BEFORE + url : url;
      return Promise.resolve(app.focus()).then(() => {
        if (url !== "/") app.postMessage({opens: told});
      });
    }));
});
""".replace("__OLD__", OLD_PAGE).replace("__BEFORE__", _BEFORE)


def worker() -> str:
    """The worker's script, served at :data:`WORKER_PATH` to a device that can have alerts."""
    return _WORKER

# The oracle's app

What the oracle shows in a browser, as a static export of Next.js. The design is
ADR-045. How the app looks, what stands on each screen and what it asks the Mac
is on the pages below `docs/architecture/interfaces/oracle-app/` (`look`,
`screens`, `api`, and a page for each screen that has one of its own).

The built files are kept in the Python package (`src/invariant/data/oracle_app/`)
and served from there, so nobody needs Node to install or run invariant. Node is
needed only to change this folder. After a change, build and commit both: a
Python test compares the digest in `build.json` with the sources. Built files are
never merged by hand, they are built again.

## Commands

From any folder; paths and selectors are the repository's:

    node oracle-app/scripts/run.mjs build
    node oracle-app/scripts/run.mjs test [oracle-app/src/app/app.test.tsx]
    node oracle-app/scripts/run.mjs lint
    node oracle-app/scripts/run.mjs coverage [selector]
    node oracle-app/scripts/run.mjs generate
    node oracle-app/scripts/digest.mjs --print      (--inputs lists what goes into it)

Each but the digest first installs the packages where they are missing or older
than the lock file, with no script of theirs run, and writes the generated files:
the contract's types, the tokens as a style sheet, the build's name, and a copy of
the typeface. All but that copy are kept in the repository, so commit them too; each
says in its head what it was made from, and a Python test holds it to that. One
command runs at a time: a second one says that it waits, and does. The same
commands are `npm run ...` in this folder.

## Where things go

| Folder | Layer |
| --- | --- |
| `src/entities/`, `src/plugins/*/entities/` | Entities: values |
| `src/use-cases/`, `src/plugins/*/use-cases/` | Use Cases, naming the ports they need |
| `src/adapters/`, `src/plugins/*/adapters/` | Interface Adapters: the client, the clock, the browser |
| `src/ui/`, `src/app/`, `src/plugins/*/ui/` and its `index.ts` | Frameworks & Drivers; `src/app/` puts it together |
| `src/sdk/` | what a plug-in may import: `entities`, `use-cases`, `adapters`, and the whole of it for `ui/` and the entry |
| `contract/` | the schemas, written by `python -m invariant.oracle.contract` |

ESLint holds these (`scripts/lint/layers.mjs`). A colour, a size or a font comes
from `design/oracle/tokens.json` and is written nowhere else; a test holds that.
No page may carry a style, a handler or another origin in its markup: the build
stops where one does.

## Drawings

Mermaid runs in a frame of its own, one file under `drawing/` that the build puts
together from the library, `scripts/frame/` and the typeface (`scripts/frame.mjs`).
It has no network and an origin of its own, and answers with two numbers. The page
uses it through `DrawingFrame` alone. `tests/drawings.test.ts` draws every drawing
of this repository's documents; those with a mistake in their text are listed in
`tests/drawings-with-mistakes.json`, and that list only gets shorter.

## A plug-in

A folder under `src/plugins/` whose `index.ts` is a `definePlugin`, and a line in
`src/plugins/registry.ts`, which `scripts/registry.mjs` writes:

    node oracle-app/scripts/registry.mjs oracle-queues oracle-documents oracle-settings

An id is the folder's name after `oracle-`; their order is the order of the tabs.

A screen says in `tab` which tab is lit on it: the `screen` of that tab, or null.
It may be another plug-in's; where that one is left out, none is lit. The screen of
a tab leaves it out.

### What the host lends

Look here before writing one of your own. Each has one owner in the host, and two
plug-ins that need the same get it from here.

| From | What |
| --- | --- |
| `sdk/entities` | `Answer`, `Problem`, `Route` and `addressOf` (a route's address, for a picture), `agoOf`, how fresh a poll is |
| `sdk/use-cases` | the ports (`Reader`, `KeepingReader`, `Files` for a file's bytes, `Sender`, `Clock`, `Kept`, `Here`, `Passkey`, ...), `createPoll`, `createSigning`, `createWatched`; `createChange`: a change planned, said yes to once, signed where it is locked and followed until it is over, over the routes of whoever hands it `ChangeSteps`. A feature with one thing to sign and no plan of its own takes `createSigning` |
| `sdk/adapters` | `createKept`: what somebody typed, which outlives a reload of the tab and nothing more. `createStored`: for good, and never what was typed. `lookOfPage` and `onNewLook`: the tokens as values, for a canvas |
| `sdk`, reading | `usePolled` for a read of its own, with `reader.again(route, asked)` (see below); `useRunning` for whatever has `start` and `stop`, and `wake` where it has something to look at. Both look again when somebody is back at the page. `useAfterAction`: something to do as soon as an action is over. `useHost`, `useSender`, `usePasskey`, `useActions`, `useBusy`; `useNow`, the time, for what is counted down |
| `sdk`, moving | `ScreenLink` by a screen's name and query, `useHost().navigation` for a button, `useQuery` (null until the address belongs to this screen: wait for it, and lead nowhere on it) and `useHere` within the screen, `useHasScreen` for what another feature may not have brought, `TODAY` and `todayAt` for the old page, which the code calls today's page, `ScreenFrame` for a screen that is opened from another (the way back above it; `Back` alone where the way back folds away with more), and `ScreenHead` for whose it is, its title and its first lines. No plug-in writes an address of the app or imports `next/link` |
| `sdk`, over the page | `Sheet` (`over` is the small line above its title, `foot` its buttons where they stay in view while a long text scrolls), `Step` (what takes the place of the step before it, on a sheet or a screen, takes the keyboard too), `FullScreen`, `useDialog` for neither. `useFocusKept` and `useFocusHeld` give the keyboard on where what had it is gone |
| `sdk`, to fill in | `Choices` with `Choice` (cards, or `rows`), `Box`, `Select`, `Field` (`figures` for a number, `marks` for words of it that were refused, `whole` to cut nothing that is pasted, `ref` to give it the keyboard), `Button` (`main`, `submit`, `pressed`), `LinkButton` |
| `sdk`, to do | `ProjectSheetButtons` and `OpenProjectSheet` (what others open on a project's screen: a plug-in names it in `projectSheets`, and the screen keeps in its address which one is open); `Act` (one thing that may be done, as the Mac names it: it asks first, or opens a screen, the old page or a stop), `ActRow` (the same as an item of a list), `TapRow` for a row with a tap of its own (`disabled` while it cannot be tapped). `useActions().look` shows how an earlier action ended |
| `sdk`, to read | `Part` (a piece under its heading), `Columns` and `Column` (beside each other on a Mac), `useRoomBeside` (whether a list and what was tapped in it stand beside each other; with a number, only from so many pixels on, for a third column), `Mark` (a stop's mark on its rail), `Row` (opens in place; a list of them is a `ul`), `Line` (to run at the Mac or to open elsewhere, with a button that copies it, `main` where that is what the screen is for), `Exact` (a text that is run or allowed as it stands, which breaks at its spaces alone), `Card`, `Age`, `Ago`, `Technical`, `Warning`, `DrawingFrame`, `Heard` (read out, not drawn), `DocumentBlocks` (what others put beside a document) |
| `sdk`, to choose and sign | `PasskeyStep` (board 8: both values, what can go wrong, the button that asks), `Ways` (every way through, each opening in place; the feature keeps what is typed to a way, and gives the button's words, what a tap does and how it went), `Follows` (what comes of a choice; never folded, framed where it is permanent) |
| `sdk`, words and looks | `wordsOfProblem`, `wordsOfLeft`, `wordsOfNotSigned` (of a change; a feature that signs something else hands in its own sentences), `classes`, `tintOf` (a project's colour) |

What a screen reads again and again it asks with `reader.again(route, asked)`, handed to
`createPoll` or `usePolled`. The last answer is then remembered for ten minutes, and the
screen is drawn from it at once when it is opened again, with its true age in the header.
`reader.read` remembers nothing. Use that for what must go once nobody looks, as what was
said in a conversation; for a code, a key or a turn; and for what is read once, since the
header does not count it. Whatever is sent lets go of every answer that is remembered. A
sending that changes nothing says `changes: []`, one that changes only some answers names
their routes. `happened()` says that something ended later than it was sent, where only the
feature can see that. `createOlder` says that something is drawn which is older than the
poll it stands beside, and takes it away where the Mac speaks to this page no more.
Nothing that decides may rest on a remembered answer: where the Mac could not tell that it
was an old one, send nothing until it has said it again.

A style sheet may name every token, and from `src/ui/base.css` the gaps and
`--sheet-side`. What stands on a sheet has `--sheet-inset` for its ground.

The settings' tests read answers of the real engine, in
`src/plugins/settings/tests/recorded.json`. A Python test says when the engine
says something else by now; they are then recorded again, from the repository:

    PYTHONPATH=src:tests python -m settings_recorded

So do the tests of the notes on a document, in
`src/plugins/documents/tests/recorded.json`, written by `python -m notes_page`,
of the week's budget, in `queues`, by `python -m budget_recorded`, of a new task,
there too, by `python -m adding_recorded`, of the tasks
and what is left over, in `sessions`, by `python -m tasks_recorded`, and of the
inspections, in `reviews`, by `python -m inspections_page`.

A plug-in's tests draw a screen with `showScreen` (`tests/a-screen.tsx`), over the
host of `tests/a-host.ts`. What they share stands in the plug-in's `tests/`.

## Without a plug-in

    node oracle-app/scripts/run.mjs without oracle-queues
    node oracle-app/scripts/run.mjs without --all
    node oracle-app/scripts/run.mjs without --all --tests

It copies the app into `out/without/app/`, deletes the plug-in's folder and its
line in the registry there, then type-checks and exports the copy into
`out/without/built/`; with `--tests` the tests that are left run too. It ends with
0 and one last line, `{"pages": [...], "plugins": [...]}`, naming what was built.
The app and the built files in the package are not touched. One at a time: every
run, and every build, clears that folder.

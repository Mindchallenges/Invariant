The app's shell, by its layers
==============================

``oracle-app/src`` has the engine's four layers, held by ESLint alone
(``scripts/lint/layers.mjs``): a file imports its own layer and those before it, and packages
stand in the outermost one alone (:need:`DEC_ADR_045_D14`, :need:`DEC_ADR_045_I4`). Its
features are :doc:`plug-ins <plug-ins>`; what stands here is the host's.

.. comp:: ``oracle-app/src/entities``
   :id: COMP_APP_ENTITIES
   :part_of: SUB_ORACLE_APP

   **Owns:** values with nothing behind them: an ``Answer``, which is the answer or why there
   is none and never an exception; the last one to a question, and for how long it may be drawn; the envelope of ``/api/v1``; a route's address; what
   reading again and again has come to, how old that is by the Mac's own word (:need:`DEC_ADR_050_D3`), and from when it is stale (the figures of today's
   page); what a passkey is asked, to sign and to be made; the first sentence of what follows
   (``follows.ts``); the host's own types, generated from the contract, those of a change and
   of a way through among them (:need:`DEC_ADR_045_I13`).

   **Never does:** touch the browser; import a package.

.. comp:: ``oracle-app/src/use-cases``
   :id: COMP_APP_USE_CASES
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_ENTITIES

   **Owns:** the ports a screen needs (``ports.ts``: ``Reader``, ``KeepingReader``, ``Files``, ``Sender``,
   ``Address``, ``Clock``, ``Kept``, ``Here``, ``Passkey``, ``Page``, ``Navigation``), each an
   Adapter's (``patterns.rst#gof.adapter``), and what is done through them:
   reading again and again, handed to the screens as an Observer
   (``patterns.rst#gof.observer``); an action asked about, confirmed, run and looked at until
   it is done; a passkey asked inside the tap; a change that may need one, a Command
   (``patterns.rst#gof.command``): planned, said yes to once, signed where it is locked, and
   followed until it is over (``change.ts``, :need:`DEC_ADR_045_I13`); holding off a reload while
   something is typed or signed (``busy``, ``renew``); a few frames for many drawings
   (``places``); how old the open page is, the oldest of all polls that run and of what is drawn beside them (``ageing.ts``); the last answer to each
   question that is asked again and again, so that a screen is drawn from it at once, and when it may not be (``memory.ts``, a Proxy, ``patterns.rst#gof.proxy``, :need:`DEC_ADR_050_D10`); that something
   was done, told to whoever keeps an answer (``deeds.ts``, an Observer's subject; its ``createTelling`` is a Decorator, ``patterns.rst#gof.decorator``, of the port that sends); that the Mac speaks to this page no more, told by whoever heard it to all that draws from the memory (``shut.ts``, an Observer's subject; its ``createHearing`` is a Decorator of the port that reads files); an address a tapped notice names, gone to at once or kept while something is half
   done (``calls.ts``, :need:`DEC_ADR_045_I14`).

   What a use case hands its screen (``Signing``, ``Renewal``, ``Busy``, ``Place``, ``Calls``, and the host's
   ``Runs``) names no pattern: it is the state of one thing under way with what may be done to it,
   made in one place, and it stands between no two others.

   A feature hands ``change.ts`` its routes as ``ChangeSteps``, one function a step, which names no
   pattern either: they are called in order, and nothing is adapted or chosen.

   **Never does:** name the browser: a port is filled one layer out. Remember an answer nobody asked it to, or longer than it may be drawn, or write one down. Know which routes a change
   goes over, or keep what was picked: both are the feature's.

.. comp:: ``oracle-app/src/adapters``
   :id: COMP_APP_ADAPTERS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_USE_CASES, COMP_APP_ENTITIES, COMP_ORACLE_CONTRACT

   **Owns:** the one client of ``/api/v1`` (``api.ts``, an Adapter,
   ``patterns.rst#gof.adapter``), the one place that compares ``build`` and ``boot``; the
   browser's clock, its passkey, its store, its address with the path its query belongs to, its clipboard; what the service worker says
   (``worker.ts``); the page's colours as
   values for a canvas; and a recorded client for the tests. A passkey is made only while the
   browser says that somebody has just tapped.

   **Never does:** follow a redirect: one is the move to HTTPS.

.. comp:: ``oracle-app/src/ui`` and ``src/app``
   :id: COMP_APP_UI
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_USE_CASES, COMP_APP_ADAPTERS, COMP_APP_SDK

   **Owns:** the frame around every screen (the header with its tabs and how old the page
   is), the parts screens are made of (``parts/``: ``Sheet``, whose head stays while the rest scrolls, and its foot where it has one, ``Card``, ``Choices``,
   ``Field``, ``Button``, ``Warning``, ``ActionSheet``, ``DrawingFrame`` and their like; ``Row``,
   which opens in place, ``Line``, to copy, ``Exact``, a text that is run or allowed and breaks at its spaces alone, ``PasskeyStep``, ``Step``, which takes the keyboard where it
   takes the place of the step before it, and ``Follows`` and ``Ways``, what comes of a choice and
   every way through, for a sign-off and a task alike; what is typed to a way is the feature's to
   keep; ``Act`` and ``ActRow``, one thing that may be done as a button and as a row, for the lines and a
   task alike; ``Mark``, a stop's mark on its rail; ``ScreenFrame`` and ``ScreenHead``, how a screen opened from another
   begins), the
   colours and sizes made from the tokens, and, in ``app/``, the composition root:
   ``compose.ts`` gives every port its adapter, ``pages.ts`` reads which screens, tabs and
   blocks the registry holds. A page lends its screen its own path, and ``useQuery`` answers null until the address says
   what is asked of that path, so no screen draws by the query of another (:need:`DEC_ADR_045_I27C`). A screen begins to read before the browser paints it, so what it is drawn from is in the header's age from the start. What only a script gives the keyboard shows no ring (``base.css``). There is one route of Next.js, a catch-all, so no file of the
   host names a screen. The router is told to keep the page of each address somebody came to (``Frame.tsx``), and does so until the app is loaded again
   (``next.config.ts``), so a screen that is opened again waits for no file. A link fetches nothing ahead, but for the tabs.

   **Never does:** write a style, a handler or another origin into a page's markup: the build
   stops where one stands; say what is true of a project: that comes from the engine as text.

.. comp:: ``ui/parts/DrawingFrame``
   :id: COMP_APP_DRAWING_FRAME
   :part_of: COMP_APP_UI
   :uses: COMP_APP_USE_CASES

   **Owns:** a Mermaid drawing in a frame of its own file, with no network and an origin of
   its own, a Proxy (``patterns.rst#gof.proxy``) for the library (:need:`DEC_ADR_045_I21`).
   In go the drawing's text and the page's colours; out come two numbers, or that it drew
   nothing. It is asked only near the screen, three at a time. No answer in five seconds and
   the text is shown as code, with why.

   **Never does:** trust the frame: of all it says, two numbers between two bounds are taken.

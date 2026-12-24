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
   is none and never an exception; the envelope of ``/api/v1``; a route's address; what
   reading again and again has come to, and from when it is stale (the figures of today's
   page); what a passkey is asked; the host's own types, generated from the contract.

   **Never does:** touch the browser; import a package.

.. comp:: ``oracle-app/src/use-cases``
   :id: COMP_APP_USE_CASES
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_ENTITIES

   **Owns:** the ports a screen needs (``ports.ts``: ``Reader``, ``Files``, ``Sender``,
   ``Address``, ``Clock``, ``Kept``, ``Here``, ``Passkey``, ``Page``, ``Navigation``), each an
   Adapter's (``patterns.rst#gof.adapter``), and what is done through them:
   reading again and again, handed to the screens as an Observer
   (``patterns.rst#gof.observer``); an action asked about, confirmed, run and looked at until
   it is done; a passkey asked inside the tap; holding off a reload while something is typed
   or signed (``busy``, ``renew``); a few frames for many drawings (``places``).

   What a use case hands its screen (``Signing``, ``Renewal``, ``Busy``, ``Place``, and the host's
   ``Runs``) names no pattern: it is the state of one thing under way with what may be done to it,
   made in one place, and it stands between no two others.

   **Never does:** name the browser: a port is filled one layer out.

.. comp:: ``oracle-app/src/adapters``
   :id: COMP_APP_ADAPTERS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_USE_CASES, COMP_APP_ENTITIES, COMP_ORACLE_CONTRACT

   **Owns:** the one client of ``/api/v1`` (``api.ts``, an Adapter,
   ``patterns.rst#gof.adapter``), the one place that compares ``build`` and ``boot``; the
   browser's clock, its passkey, its store, its address; the page's colours as values for a
   canvas; and a recorded client for the tests.

   **Never does:** follow a redirect: one is the move to HTTPS.

.. comp:: ``oracle-app/src/ui`` and ``src/app``
   :id: COMP_APP_UI
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_USE_CASES, COMP_APP_ADAPTERS, COMP_APP_SDK

   **Owns:** the frame around every screen (the header with its tabs and how old the page
   is), the parts screens are made of (``parts/``: ``Sheet``, ``Card``, ``Choices``,
   ``Field``, ``Button``, ``Warning``, ``ActionSheet``, ``DrawingFrame`` and their like), the
   colours and sizes made from the tokens, and, in ``app/``, the composition root:
   ``compose.ts`` gives every port its adapter, ``pages.ts`` reads which screens, tabs and
   blocks the registry holds. There is one route of Next.js, a catch-all, so no file of the
   host names a screen.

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

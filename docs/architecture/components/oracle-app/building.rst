Building the app
================

.. comp:: ``oracle-app/scripts``
   :id: COMP_APP_SCRIPTS
   :part_of: SUB_ORACLE_APP
   :uses: COMP_ORACLE_CONTRACT, COMP_DATA_ORACLE_APP

   **Owns:** every command of the app, through one way in,
   ``node oracle-app/scripts/run.mjs generate | build | test | coverage | lint | without``.
   It waits until no other command runs in this checkout, installs the packages where they
   are missing or older than the lock file, writes what is generated (the contract's types,
   the tokens' style sheet, the typeface, the build's name), and then runs the command.
   ``build`` also writes each page's policy and ``build.json`` and puts the result into the
   package; it stops where a page holds a style, a handler or another origin. ``without``
   builds a copy with a plug-in's folder gone, the proof that a feature can be taken out,
   which ``tests/test_plugin_removal.py`` asks for.
   ``frame.mjs`` puts together the one file Mermaid's drawings run in.

   **Never does:** run a package's own install script; reach the network but for ``npm ci``.

.. mermaid::

   flowchart LR
       PY["oracle/contract, in Python"] --> SC["contract/*.schema.json"]
       TOK["design/oracle/tokens.json"] --> GEN["generate"]
       SC --> GEN
       GEN --> SRC["generated files, kept in the repository"]
       SRC --> NX["next build: a static export"]
       NX --> CHK["policies, build.json, the digest"]
       CHK --> OUT["src/invariant/data/oracle_app/"]
       OUT --> WEB["oracle/appfiles, at the web agent's next start"]

**A page's policy** lets in what the page holds and nothing else: its own scripts by their hashes, its style sheets, pictures and letters from the same address, and the Mac's answers. Two parts are for what stands beside the app (:need:`DEC_ADR_045_I27B`): ``manifest-src 'self'``, for the manifest of the home-screen app, and
``worker-src 'self'``, for the worker that shows an alert.

**What keeps it honest.** ``commands.node`` runs these from the repository's root, so
``invariant pipeline test --ecosystem node`` and the sweep run the app's tests like the
engine's. A Python test, ``tests/test_oracle_app_fresh.py``, compares the digest in
``build.json`` with the sources, the schemas with their declaration and the generated files
with what they were made from, without Node. The built and the generated files are the
manifest's ``methodology.gates.non_source``.

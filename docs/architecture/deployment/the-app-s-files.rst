The app's files, and what runs beside them
==========================================

.. node:: The app on the Mac
   :id: NODE_APP_FILES
   :uses: COMP_ORACLE_APPFILES, COMP_DATA_ORACLE_APP
   :decided_by: DEC_ADR_045_D1, DEC_ADR_045_D2, DEC_ADR_045_D17, DEC_ADR_045_I4, DEC_ADR_050_I6

   The oracle's app lies in invariant's own package as built files, and the web agent that
   serves the old page serves them too: no Node runs on the Mac, and nothing is installed for
   it.

.. mermaid::

   flowchart LR
       SRC["oracle-app/, the sources"] -- "node oracle-app/scripts/run.mjs build" --> PKG["src/invariant/data/oracle_app/, in the repository"]
       PKG -- "installed with invariant" --> WEB
       subgraph MAC["The Mac"]
           WEB["the web agent: oracle/web"]
           TH["its documents thread: one build at a time"]
           WATCH["the watcher: the chain, the questions"]
           SPEECH["speech/: whisper-cli and a model, if installed"]
           HOME[("the home folder's .invariant")]
           WEB --> TH
           WEB --> HOME
           TH --> HOME
           WATCH --> HOME
           WEB -. "a spoken answer" .-> SPEECH
       end
       PHONE["a paired phone, tablet or Mac"] -- "HTTPS over the tailnet" --> WEB

How the files are served
------------------------

``oracle/appfiles`` reads ``build.json`` and every file it lists once, when the web agent
starts. A path nobody else has is looked up in that list and never opened, so nothing outside
it can be asked for. The agent starts again by itself on a new build, since the stamp it
compares covers the package's data.

A browser that takes gzip gets a file compressed, and any other program the plain bytes; both are told that there are two
(``Vary``). The first asking makes the shorter form, which is then kept until the web agent ends. A file that would become
less than a tenth shorter goes out as it is, as the typeface does, and so does one that fits into a packet. The files may be compressed since they
are the same for everybody and hold nothing of the Mac's: nothing is written into a page when it is sent.

.. list-table::
   :header-rows: 1
   :widths: 34 33 33

   * - File
     - Kept by a browser
     - Its policy
   * - a page (``/``, ``/settings/`` and so on)
     - no: asked for anew
     - its own, from ``build.json``: nothing but this origin, scripts by their hash, no style
       or handler in the markup, shown in no other site's frame
   * - a script, a style sheet, the typeface
     - for good where its name comes from its content
     - none may do anything if the file is opened by itself
   * - ``drawing/mermaid-<digest>.html``
     - for good
     - no network at all, an origin of its own; it is the one file a page of the app may frame
   * - an address that is none
     - no
     - the build's own ``404.html``, with 404

Everybody who is not paired gets today's answer, before any of this is looked at. Where there
is no build, or one that cannot be read or was made for another address, the log says so and the old page stands at ``/``
(:need:`DEC_ADR_045_I27C`). The build itself stops where a file of it would take the place of one of the server's own addresses.

What the app keeps
------------------

On the Mac, in the home folder: see :doc:`/architecture/system/kept-per-user`. In the browser:
where the reader was in a document, in this browser's own store; what somebody picked or typed
and has not sent, for as long as the tab lives; and nothing the Mac told it but in memory.

A change goes back like any other: the built files are the repository's, so an earlier commit
is an earlier app. Nobody merges them by hand: whoever lands second builds again.

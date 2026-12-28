What stands before and beside the app
=====================================

.. comp:: ``oracle/frontdoor``
   :id: COMP_ORACLE_FRONTDOOR
   :part_of: SUB_ORACLE

   **Owns:** what a browser gets from the web agent that is no answer of ``/api/v1`` and no file of the build: the page of a device that is not trusted, with the field for its code; a plain message; the policy both are served under; the manifest of the home-screen app, its icons and the worker,
   each with its address; and the words of a page without a secure connection and of a code that was refused (:need:`DEC_ADR_045_I27B`). Every page is whole in itself: its style is in it, and it asks for nothing. What it says is on :doc:`/architecture/interfaces/oracle-app/trusted-devices`, "On the new device", and what the
   worker does on :doc:`/architecture/functions/oracle-page/web-push`.
   ``oracle/web`` serves all of it: the manifest and the icons to a trusted device alone, and the worker to one that can have alerts. The addresses never change, since a home screen, a browser and a kept notice hold them.

   **Never does:** read the machine, a device or a request; decide who is trusted; draw a project, a task or a name; ask for anything from another address than its own.

How it works
------------

.. mermaid::

   flowchart LR
       B["a browser"]:::component -- "not trusted: any address" --> W["oracle/web"]:::component
       B -- "/pair, the manifest, an icon, /sw.js" --> W
       W --> D["oracle/frontdoor"]:::component
       OLD["oracle/webpage: today's page"]:::component -- "until the swap" --> D
       CLI["cli/main: a page without a secure connection"]:::component --> D
       APP["the app's pages: their head"]:::component -. "name the manifest and the icon by address" .-> W

The manifest says ``/`` for its id, its start and its scope, before the swap and after it. So the icon on a home screen opens whatever stands there, and the device stays trusted, since its cookie holds for every path.

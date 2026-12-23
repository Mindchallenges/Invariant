``oracle/webservice``
=====================

.. comp:: ``oracle/webservice``
   :id: COMP_ORACLE_WEBSERVICE
   :part_of: SUB_ORACLE

   **Owns:** The loop behind ``oracle web --wait``: wait for the tailnet, bind and follow
   it, keep the certificate due and swap a renewal in; its report
   ``oracle/web.json``, and the status and doctor wording. Since ADR-029
   increment 7, ``talk`` in the report from the ledger's report it is handed,
   and ``talk_text``, the words of ``doctor``'s ``oracle talk`` row
   (:need:`DEC_ADR_029_D58`, :need:`DEC_ADR_029_D59`)

   **Never does:** Bind outside Tailscale's ranges; exit for a missing tailnet;
   ask launchd anything

``OWSVC`` is the loop the web page's LaunchAgent runs (``oracle web --wait``,
ADR-008 D15–D18): it waits for the tailnet, binds it through ``OWEB``, follows
it, and reports in ``oracle/web.json``, with what the page could not read
since ADR-029 increment 7; ``OWSVC --> ODEV``, ``OWACT`` and ``OINDEX``
are what ``web_status`` reads for ``oracle status`` and ``doctor``. It went
undrawn here when increment 3 shipped, though ``oracle.md`` had it. ``OTLS`` is
the page's HTTPS certificate (IDEA_026, ADR-008 D19–D24): ``OTLS --> OWEB`` is
the address discovery's own lookup for Tailscale's CLI and its runner, and
``OTLS --> OHOME`` the owner-only file the key is kept in. ``OWSVC --> OTLS``
keeps the certificate due and swaps a renewal into the listener, and ``CLI --> OTLS`` is the foreground's certificate, ``oracle web pair``'s https link, and
the ``_oracle_web_certificates`` seam the suite replaces.

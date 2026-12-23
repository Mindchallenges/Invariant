The page's address and its certificate
======================================

.. invariant: allow-privacy

Only on the Mac's Tailscale addresses: those in ``100.64.0.0/10`` or
``fd7a:115c:a1e0::/48``, as ``tailscale ip`` reports them, else as ``ifconfig``
lists them on a tunnel interface (``utun*``, ``tailscale*``). Both run through
``web.run_program``, which gives the program ``TERM=dumb`` when the environment
has no ``TERM`` (see "Over HTTPS"). Never the wildcard.
With none, ``oracle web`` refuses to start (exit 1). ``--allow-loopback`` serves
on ``127.0.0.1`` instead, only when no tailnet address exists. Over HTTPS, a
request whose ``Host`` is not the certificate's name gets a 421 naming the
https URL. Over plain HTTP, one whose ``Host`` is not a bound address, a
``*.ts.net`` name or, on loopback, ``localhost``, gets a 421 (ADR-008 D1, D2,
D22).

Over HTTPS (IDEA_026)
---------------------

The page is served with the Let's Encrypt certificate Tailscale issues for the
Mac's MagicDNS name, once the person turns on HTTPS Certificates in the
Tailscale admin console (ADR-008 D19–D24).

Tailscale's CLI is asked through ``web.run_program``, the runner address
discovery uses too. The Mac App Store and standalone apps' binary starts its
GUI instead of answering when ``TERM`` is missing, and launchd sets none, so
the runner adds ``TERM=dumb`` to the environment it passes on when ``TERM`` is
missing or empty, and keeps one it was given. The plist does not carry it:
the runner is the one place every call passes, the agent's and a foreground
run's alike (BUG_084, ADR-008 D19).

.. mermaid::

   sequenceDiagram
       participant Loop as WebService (oracle web --wait)
       participant Certs as tls.Certificates
       participant TS as Tailscale CLI (via the seam)
       participant Srv as WebServer listener
       Loop->>Certs: ensure() each look while the tailnet is up
       Certs->>Certs: read web/tls/oracle.pem; due if < 30 days or none
       Note over Certs,TS: web.run_program, with TERM=dumb when the environment has none
       Certs->>TS: status --json (CertDomains, else Self.DNSName)
       Certs->>TS: cert --cert-file - --key-file - <name>
       TS-->>Certs: chain then key, on stdout
       Certs->>Certs: write candidate 0600, load it, rename over oracle.pem
       Certs-->>Loop: Certificate(name, not_after)
       alt same name, newer certificate
           Loop->>Srv: Served.renew(cert, fresh SSLContext): next connection
       else first, lost, or a new name
           Loop->>Srv: close; bind again over https, or http with a warning
       end
       Loop->>Loop: report scheme and certificate in oracle/web.json

+----------------------------------+--------------------------------------+
| Case                             | What is served                       |
+==================================+======================================+
| A valid certificate              | HTTPS on the port, at the            |
|                                  | certificate's name only. A           |
|                                  | plain-HTTP request gets ``307`` to   |
|                                  | ``https://<name>:<port>/`` and       |
|                                  | nothing else. The cookie is          |
|                                  | ``Secure``; the ``Origin`` must be   |
|                                  | ``https``                            |
+----------------------------------+--------------------------------------+
| None to be had                   | Plain HTTP, as before, with a red    |
|                                  | warning on the page and the pairing  |
|                                  | form, ``PLAIN HTTP`` on              |
|                                  | ``oracle web``'s output,             |
|                                  | ``certificate NONE`` in              |
|                                  | ``oracle status`` and a failing      |
|                                  | ``doctor`` row. Asked for again      |
|                                  | every 10 minutes                     |
+----------------------------------+--------------------------------------+
| A renewal fails                  | The kept certificate while it is     |
|                                  | valid, the failure in ``status`` and |
|                                  | the log; ``doctor`` fails 14 days    |
|                                  | before expiry                        |
+----------------------------------+--------------------------------------+
| Tailscale answers                | Treated as no certificate; the error |
| ``status --json`` with something | quotes the answer's first line       |
| that is not JSON                 | (``did not print JSON; it said: …``) |
+----------------------------------+--------------------------------------+
| ``--allow-loopback``             | Plain HTTP on loopback, no warning,  |
|                                  | nothing asked of Tailscale           |
+----------------------------------+--------------------------------------+

The page's certificate
----------------------

``<oracle home>/web/tls/oracle.pem`` is the HTTPS certificate the web page
serves (IDEA_026, ADR-008 D19): the chain Tailscale issued for the Mac's
MagicDNS name, followed by its private key, as PEM.

+----------------------------------+----------------------------------+
| Property                         | Why                              |
+==================================+==================================+
| **One file**                     | ``ssl`` loads the key from the   |
|                                  | certificate's own file, so a     |
|                                  | crash can never leave a          |
|                                  | certificate beside another one's |
|                                  | key.                             |
+----------------------------------+----------------------------------+
| **Owner-only from creation**     | ``web/`` and ``web/tls/`` are    |
|                                  | ``0700``; the file is written    |
|                                  | through a temporary file created |
|                                  | ``0600`` and exclusively, then   |
|                                  | renamed over it                  |
|                                  | (``home.write_private``). The    |
|                                  | key is never readable by anyone  |
|                                  | else, not even briefly.          |
+----------------------------------+----------------------------------+
| **Replaced only by a pair that   | A new one is written to          |
| loads**                          | ``web/tls/candidate.pem``,       |
|                                  | loaded once, and renamed over    |
|                                  | ``oracle.pem``; one whose key    |
|                                  | does not match, which names      |
|                                  | another host, or which has       |
|                                  | expired is removed and the kept  |
|                                  | one stays.                       |
+----------------------------------+----------------------------------+
| **Neither a record nor a         | It is not derived from anything  |
| report**                         | invariant holds, but deleting it |
|                                  | costs only one request to        |
|                                  | Tailscale, which keeps its own   |
|                                  | copy. ``oracle uninstall``       |
|                                  | leaves it, with the rest of      |
|                                  | ``web/``.                        |
+----------------------------------+----------------------------------+
| **No clock time stored**         | Its expiry is read from the      |
|                                  | certificate itself whenever it   |
|                                  | is needed.                       |
+----------------------------------+----------------------------------+

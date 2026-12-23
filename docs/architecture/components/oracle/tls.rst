``oracle/tls``
==============

.. comp:: ``oracle/tls``
   :id: COMP_ORACLE_TLS
   :part_of: SUB_ORACLE

   **Owns:** The page's certificate from Tailscale's CLI, through stdout; the kept
   ``web/tls/oracle.pem``, owner-only; when it is due; the certificate and
   context a listener serves, swapped together

   **Never does:** Run ``tailscale`` except through its injected runner;
   replace a good pair with one that does not load

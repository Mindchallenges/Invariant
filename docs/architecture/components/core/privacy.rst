``core/privacy``
================

.. comp:: ``core/privacy``
   :id: COMP_CORE_PRIVACY
   :part_of: SUB_ENGINE

   **Owns:** Pattern-based detection of personal data in text; the exemption marker and
   how far it reaches; the structural excuses a match is judged by, each read
   from the match itself and the text right against it and never from the whole
   line (a row number, a duration word, an XML identifier, a scaled image name
   in the domain position, the portrait ratio as the whole of a quoted literal,
   the midnight bound); on the manifest's own path alone, a match exactly equal
   to a value its scoped entries declare (BUG_110); reading ``privacy.allow``
   into plain values and path-scoped entries (``parse_allow``,
   ``ScopedAllow``), and deciding whether an entry reaches a match at the path
   it was handed; the shape of a host's attribution trailer
   (``AttributionTrailer``), what a commit message's trailer block is
   (``trailer_block``), and skipping there, in ``scan_message`` alone, a line a
   declaration handed in admits (ADR-024 D1, D2)

   **Never does:** Know which files matter: which paths are scanned is
   ``privacy.scope``, decided by the caller, and a path reaches the scanner
   only to be compared with an allow entry; know any host's trailer, which
   reaches it only as an argument

``CC --> PRIVACY`` carries a second name since BUG_127, ``AttributionTrailer``
(ADR-024 D1). Claude Code asks an agent to end each commit with a
``Claude-Session`` trailer linking the host session, and ``links`` read it as a
leak on every commit. Which trailer a host writes is the host's answer, so
``hosts/claude_code`` declares it (``ATTRIBUTION_TRAILERS``: the token and the
whole shape of its value), and ``core/privacy`` reads a commit message's
trailer block without knowing any host's token (``scan_message``). Nothing
below the CLI imports a host, so the CLI supplies the declarations as
``RuleContext.host_attribution_trailers`` on the rule context it builds, the one
the commit hook and ``invariant check`` evaluate (``CLI -. injects
ATTRIBUTION_TRAILERS into the rule context .-> CC``). ``PipelineDomain`` and the
oracle's gate cache are not handed them: a transition gives ``privacy.clean`` no
commit message. A ``host.kind`` with no adapter declares none, and then every
line of a message is read alike. Since BUG_133 (ADR-024 D5) a store commit's
message is read the same way: ``privacy.clean``'s store route hands the rule
context's declarations to ``StoreScreen.scan_message``, and the store's own
screen, which a git hook runs with no project, is handed by the CLI the
declarations of the host the store's own level names
(``store_attribution_trailers``): the ``commit-msg`` and ``pre-push`` hooks
directly, the push through ``storesync.push``.

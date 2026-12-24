``data/oracle_app``
===================

.. comp:: ``data/oracle_app``
   :id: COMP_DATA_ORACLE_APP
   :part_of: SUB_SHIPPED_DATA

   **Owns:** the built app: plain files Next.js exported from ``oracle-app/``, and
   ``build.json``, which lists each page with its policy and each file with its type, names
   the plug-ins built in, and holds the digest of all it was made from
   (:need:`DEC_ADR_045_D1`, :need:`DEC_ADR_045_I4`). It is kept in the repository, so nobody
   needs Node to install or run invariant.

   **Never does:** get merged by hand: it is built again. A Python test compares its digest
   with the sources.

``core/accepted``
=================

.. comp:: ``core/accepted``
   :id: COMP_CORE_ACCEPTED
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_SETTINGS

   **Owns:** what the user last said yes to in the Mac's own settings file, and what is
   looser than that (:need:`DEC_ADR_045_D7`, :need:`DEC_ADR_045_I17`): ``Accepted``, one
   value with how it was allowed (``signed``, ``confirmed``, ``first``), by whom and when;
   ``Ledger``; ``begun``, the first one, which takes each locked setting as it stands;
   ``unaccepted``, each looser value with its sentence; and the text of the file, ``parsed``
   and ``written``, with its name (``FILE``). A file that is not whole accepts nothing.

   **Never does:** read or write the file (``domains/macsettings`` does); prevent a change:
   whoever may write one file may write the other, so it finds one.

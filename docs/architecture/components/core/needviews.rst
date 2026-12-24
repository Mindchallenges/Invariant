``core/needviews``
==================

.. comp:: ``core/needviews``
   :id: COMP_CORE_NEEDVIEWS
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_NEEDS

   **Owns:** a view asked of the documents' needs (:need:`DEC_ADR_045_D11`,
   :need:`DEC_ADR_045_I23`). ``ask`` takes the first of ``QUESTIONS`` that is for the role
   of the need, each a Strategy (``patterns.rst#gof.strategy``) in one table: *what a
   decision changes*, the elements its points link to, each with how many do; *what shaped a
   part*, the records whose points link to an element. A ``View``
   (``patterns.rst#domain.value-object``) holds its subject, its groups by where the
   documents describe the parts, and its parts, at most 40 of them ``drawn``; a larger one
   is its groups with their counts, each to be asked for alone. A group that is larger by
   itself has every part, and says which have a box. Where nothing is linked there is no view.

   **Never does:** name a type or a link of a project's, but ``part_of``: the roles come from
   ``docs.needs.types``; place a box or choose a colour; draw what no document says.

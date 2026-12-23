``data/scaffold``
=================

.. comp:: ``data/scaffold``
   :id: COMP_DATA_SCAFFOLD
   :part_of: SUB_SHIPPED_DATA

   **Owns:** the docs starter's templates (ADR-018 D11) and the one copy of the
   default guidelines (ADR-032 D1, increment 1a): the starter ruleset
   (``guidelines/ruleset.yaml``, version 3: the four layers with empty
   ``paths``, the five ``solid.*`` rules at ``blocker``, ``owner: user``,
   ``patterns.named-or-declined``, ``docs.design-before-code``, the
   mandate's two judgement rules, and ADR-033's judgement rule
   ``plugins.features-are-plugins`` with the empty ``plugins`` block, its
   capability vocabulary D23's eight names and its kit's ``tests`` part
   filled per ecosystem, each with its ``origin``, :need:`DEC_ADR_033_I1`) and the pattern
   catalogue (``guidelines/patterns.yaml``, version 1, 32 entries written for
   it). The index template's toctree names the generated plan page
   (``plan``, ADR-032 increment 6). The ecosystem sets
   (``guidelines/sets/<set>.yaml``, :need:`DEC_ADR_041_I6`): each names the
   ecosystems it serves and holds its sections and rules, which the default
   set takes in for a project declaring one; ``dart.yaml``, for ``dart``
   and ``flutter``, holds ADR-041 D7's three marker rules at ``blocker``,
   ``owner: user``, each ``origin: {set: dart, version: 3}``.

``DOCSD --> SCAFFOLD`` is the one piece of shipped text that is not a host
asset: the docs starter's templates, ``data/scaffold/sphinx/``, which ``init``
writes through ``domains/docs`` when ``paths.docs`` does not exist (ADR-018 D11,
increment 4; the Markdown ``overview.md`` starter of before is retired). They
are read by the docs domain rather than installed by the host adapter because
a project's docs are host-agnostic — the gate that reads them is
``core/rules``' — and they are shipped as files under ``data/`` rather than
strings in code for the reason the agents and machines are: text somebody
will edit by eye belongs where it can be read by eye.

``sphinx/levels`` holds a pattern per level, ``page`` for a level a project invented and ``index`` for a
folder's index. ``sphinx/_theme/invariant`` is the theme (:need:`DEC_ADR_047_D5`): one template, one style
sheet held by a test to ``design/oracle`` and ``design/archviz``, and the Overpass font under the OFL.

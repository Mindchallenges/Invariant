The shipped data
================

.. sub:: The shipped data
   :id: SUB_SHIPPED_DATA
   :part_of: SYS_INVARIANT

   ``src/invariant/data/``: profiles, state machines, agent instructions, the
   documents' template and the questionnaire. Data, no code.

The shipped data, each arrow with what it carries:

.. mermaid::

   graph TD
       subgraph data["shipped data"]
           METH[methodologies/*.yaml]
           PROF[profiles/*.yaml]
           AGENTS["agents/*.md (host-neutral sources)"]
           SCAFFOLD["scaffold/sphinx: the docs starter's templates"]
           CONFDATA["conformance/*/"]
           QCAT["questionnaire/catalogue.yaml"]
       end
       CLI["cli: invariant CLI"]
       AGENTS -. names commands, each parsed by a test .-> CLI

Shipped data
------------

The state machines under ``data/machines`` are the elements of :doc:`/architecture/state_model`.

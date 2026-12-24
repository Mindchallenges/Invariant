The shipped data
================

.. sub:: The shipped data
   :id: SUB_SHIPPED_DATA
   :part_of: SYS_INVARIANT

   ``src/invariant/data/``: profiles, state machines, agent instructions, the
   documents' template, the questionnaire, the catalogue of settings and the built
   app. Data, and one program that another project's Python runs.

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
           SCAT["settings/catalogue.yaml: every setting, described once (ADR-045 D5)"]
           READER["docs_reader/driver.py: builds a project's documents as data (ADR-045 I20)"]
           APP["oracle_app/: the built app and build.json (ADR-045 D1)"]
       end
       CLI["cli: invariant CLI"]
       CSET["core: settings_catalogue"]
       BUILDS["oracle: documents/builds"]
       APPFILES["oracle: appfiles"]
       SRC["oracle-app/: its sources"]
       AGENTS -. names commands, each parsed by a test .-> CLI
       CSET -- "loads and checks" --> SCAT
       BUILDS -- "run by the project's own Python" --> READER
       APPFILES -- "read once, at the web agent's start" --> APP
       SRC -. "built into" .-> APP

Shipped data
------------

The state machines under ``data/machines`` are the elements of :doc:`/architecture/state_model`.

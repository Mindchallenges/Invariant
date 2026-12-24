``adapters/python``
===================

.. comp:: ``adapters/python``
   :id: COMP_ADAPTERS_PYTHON
   :part_of: SUB_ADAPTERS

   **Owns:** Python's commands, its pytest run and coverage readings, its
   subpackage source areas, and the ``mask`` and ``imports`` guideline engines
   (``tokenize`` and ``ast``), an import outside both the project and the
   standard library reported as an external reference by its first segment
   (:need:`DEC_ADR_033_I2`); ruff's findings, in its full and concise
   formats, read from a lint run's output (``lint_findings``:
   ``adapters/python_lint`` reads every line ruff prints on the standard
   output, :need:`DEC_ADR_041_I2`). Its detection is a packaging file, so it yields
   (``yields_to_held_content``) when another detected ecosystem holds every
   ``.py`` file the project has (:need:`DEC_ADR_015_B118`).

   ``setup_files``: ``pyproject.toml`` and ``uv.lock`` are its own, so a change to
   one is judged by its suite (:need:`DEC_ADR_045_I3`).

   **Never does:** run a tool found only on ``PATH`` when the manifest names
   one.

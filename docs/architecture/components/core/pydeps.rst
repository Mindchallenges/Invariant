``core/pydeps``
===============

.. comp:: ``core/pydeps``
   :id: COMP_CORE_PYDEPS
   :part_of: SUB_ENGINE

   **Owns:** Whether a Python environment holds what the installed invariant
   declares (ADR-007 D20): ``PROBE_SOURCE``, the stdlib-only probe an
   interpreter runs (its distributions, its PEP 508 marker environment, and
   the ``invariant`` distribution's requirements and ``direct_url.json``),
   ``probe_here`` and ``probe_argv`` to run it, ``read_probe`` to read its
   answer; the declared requirements, from the source ``pyproject.toml`` when
   the install is editable, else the installed metadata; a stdlib subset of
   PEP 508 requirements and markers and of PEP 440 specifiers; and
   ``check``, a ``DependencyCheck`` naming what is missing or outside its
   specifier, what it could not judge, and the repair command (the
   ``uv tool install`` line the venv's ``uv-receipt.toml`` reproduces, else
   ``pip install``)

   **Never does:** Run an interpreter or a command (the CLI runs the probe
   and hands the answer in); install or repair anything; fail a requirement
   it cannot read, which is named unjudged; judge an optional group whose
   distribution is absent

``CLI --> CPYDEPS`` is the one reader of whether a Python environment holds
what the installed invariant declares (:need:`DEC_ADR_007_D20`). The CLI runs
the probe, in process for its own interpreter and as ``<python> -I -c`` for an
agent's, through the ``_python_probe`` seam the suite replaces, and hands the
answer to ``core/pydeps.check``. ``doctor``'s interpreter rows, its ``python
dependencies`` row and ``oracle status``'s ``interpreter`` and ``web python``
lines all print that one check. ``core/pydeps`` imports nothing of the
library and runs nothing itself.

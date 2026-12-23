``hosts/homebrew``
==================

.. comp:: ``hosts/homebrew``
   :id: COMP_HOSTS_HOMEBREW
   :part_of: SUB_HOSTS

   **Owns:** Homebrew, as ``init`` installs a program a launch host needs
   with it (ADR-042 increment 7, :need:`DEC_ADR_042_D6`,
   :need:`DEC_ADR_042_I7`): ``Homebrew`` (``patterns.rst#gof.facade``),
   ``brew`` found on ``PATH`` (``path``) and ``brew install <formula>`` run
   with the terminal's own output, uncaptured and with no timeout, answering
   its exit code (``install``); ``run`` and ``which`` injected, the suite's
   seam.

   **Never does:** import the oracle, the CLI or another host module; ask
   the person; run ``brew`` for anything but an install the person said yes
   to.

``hosts/claude_code_usage``
===========================

.. comp:: ``hosts/claude_code_usage``
   :id: COMP_HOSTS_CLAUDE_CODE_USAGE
   :part_of: COMP_HOSTS_CLAUDE_CODE

   **Owns:** Claude Code's status line as the source of the plan's usage
   (:need:`ADR-027 <DEC_ADR_027>` ruling 10, :need:`DEC_ADR_027_D24`):
   ``reading_from_statusline`` (``rate_limits.seven_day`` and ``five_hour``
   into the host-neutral fact), ``statusline_text`` (``week 41% · 5h 12%``)
   and ``install_statusline``, the opt-in, which never replaces an existing
   ``statusLine``.

   **Never does:** import the oracle or write the reading; the CLI records it.

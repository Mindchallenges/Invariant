Changing and reading the settings
=================================

Five modules change a setting, say how the settings stand and watch the Mac's own file
(:need:`DEC_ADR_045_D6`, :need:`DEC_ADR_045_D7`, :need:`DEC_ADR_045_I17`). The way from a tap
to a commit is :doc:`/architecture/functions/oracle-app/a-setting-is-changed`.

.. comp:: ``domains/settings``
   :id: COMP_DOMAINS_SETTINGS
   :part_of: SUB_USE_CASES
   :uses: COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_SIGNED, COMP_CORE_INPLACE, COMP_CORE_TEXTFILE, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_RULINGS, COMP_DOMAINS_SETTINGPLACES

   **Owns:** a change planned as a value and then made. ``Settings.plan`` says what it would
   do in each place it is written (``Step``) and writes nothing; a ``Plan`` has a digest over
   all of it, and is locked where one step is. ``Settings.apply`` plans again, asks
   ``Approval`` where the plan is locked (it is judged from what stands, and in the user's own
   file also from what they allowed, so a value that stands there unasked can be allowed as it
   stands), takes every place's lock in one order, plans once
   more, and only then uses the user's word up. A busy project is left out and named, and
   the others are written. Two limits the change would put in the wrong order are refused by the other one's name and value, never
   by the file and its keys. The log of signed changes is written and committed before the
   file that rests on it; a refused commit puts both back as they were, with nothing left staged that would hold up the next change. ``parts_of`` and
   ``confirmation`` make what the passkey signs: the setting, both values, the warning and a
   fingerprint for each project, and no project's name; and how the same change is typed: the
   value as the command takes it, the level that was named, and whether the folder it was run
   in is meant (:need:`DEC_ADR_045_I13B`).

   A planned change is a Command (``patterns.rst#gof.command``), ``Approval`` a Strategy
   (``patterns.rst#gof.strategy``).

   **Never does:** ask at a terminal or show a request itself; hold a lock while a person is
   asked; ask which kind of place it holds.

.. comp:: ``domains/settingplaces``
   :id: COMP_DOMAINS_SETTINGPLACES
   :part_of: SUB_USE_CASES
   :uses: COMP_CORE_SETTINGS_WALK, COMP_CORE_ACCEPTED, COMP_CORE_RULINGS, COMP_CORE_MANIFEST, COMP_CORE_HOME, COMP_CORE_TEXTFILE, COMP_DOMAINS_CHECKOUTWRITE, COMP_DOMAINS_RECORDCOMMIT

   **Owns:** one file a setting is written in, with the way to one level of it: ``Place``,
   an Adapter's port (``patterns.rst#gof.adapter``) filled by ``ProjectPlace`` (a
   repository's file, or its block in its store) and ``MacPlace`` (the user's file, for its
   own keys or for the defaults it gives every project). What differs between the two is the
   place's own, so nobody asks which one they hold:

   - ``where`` is how a sentence says it: "in Billing", "on this Mac"; ``level`` is the one that
     was named, and ``here`` says that the folder of the command named it;
   - ``read`` and ``write`` take and give the exact text; the user's file stays theirs alone;
   - ``held`` is what a text makes of the settings (``Held``), ``busy`` why it cannot be
     written now (an unsaved change, a merge or a rebase under way, no answer from git), which
     :need:`COMP_DOMAINS_CHECKOUTWRITE` finds and the place words;
   - ``owed`` is what stands there that the user never allowed. A project owes nothing here,
     since its landing asks; the user's file asks its ``Watch``;
   - ``with_word`` writes the user's ``Word`` beside the value where the place keeps it there
     (a project's ruling or typed yes), and ``keep`` takes it once the value is written (the
     list beside the user's own file);
   - ``lock`` and ``commit``.

   **Never does:** read the escapes of the environment (``plain_env``): what is compared and
   written is what is configured.

.. comp:: ``domains/settingsigned``
   :id: COMP_DOMAINS_SETTINGSIGNED
   :part_of: SUB_USE_CASES
   :uses: COMP_DOMAINS_SETTINGS, COMP_DOMAINS_SIGNING

   **Owns:** ``BySignature``, the passkey as one of the two ways to allow a change, over the
   signed route every ruling takes. The same change finds its request again, so a command
   that was held or stopped waiting goes on when it is run again.

   **Never does:** verify a signature.

.. comp:: ``domains/settingread``
   :id: COMP_DOMAINS_SETTINGREAD
   :part_of: SUB_USE_CASES
   :uses: COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_SIGNED, COMP_CORE_SETTINGS_WALK, COMP_CORE_ACCEPTED

   **Owns:** how a project's settings stand, for the page and for ``config show``: every
   setting with its value in words, where the value comes from ("Set in this project"), and
   whose word it rests on ("Signed by", "Confirmed at the Mac by", "Changed by hand"). One
   project is resolved once for all its rows (``Standing``). A row the catalogue has no words
   for has a name in plain ones too (``Reading.title``): a step of the project's own goes by
   its summary, a command by the language it is for. Its id is never its name. ``day_words`` is how a day is said, "12 December",
   for the settings, the house rules and the trusted devices alike (:need:`DEC_ADR_045_I19B`).

   **Never does:** write anything.

.. comp:: ``domains/macsettings``
   :id: COMP_DOMAINS_MACSETTINGS
   :part_of: SUB_USE_CASES
   :uses: COMP_CORE_ACCEPTED, COMP_CORE_SETTINGS_WALK, COMP_CORE_TEXTFILE, COMP_DOMAINS_SETTINGPLACES

   **Owns:** the watch over the user's own file, which passes no landing: a Repository
   (``patterns.rst#enterprise.repository``) over ``~/.invariant/accepted.json``. ``begin``
   takes what stands as the first ledger, ``accept`` keeps a value the user allowed, and
   ``problems`` names each value that is looser than the accepted one. It is the ``Watch`` of
   ``MacPlace``: ``keep`` takes the ``Word`` of a change, ``owed`` gives the problem of one
   setting. Two halves are
   watched: the Mac's own keys, and the defaults the file gives every project.

   ``watched`` is what everybody asks: it begins the ledger where there is none and reads the
   files again only once one of them changed. The chain's step, a hand-over, ``oracle next``
   and the landing ask it (:need:`DEC_ADR_045_I17`). ``accept_as_it_stands`` keeps the yes to
   what a command of its own wrote in the file, a passkey or a linked store. Before watching
   began it keeps nothing, since the first look takes all that stands; a value that is the
   accepted one keeps the word it has.

   **Never does:** prevent a change to the file; put a value back.

Web push, and how the devices stand
===================================

.. comp:: ``oracle/push``
   :id: COMP_ORACLE_PUSH
   :part_of: SUB_ORACLE

   **Owns:** web push (:need:`ADR-027 <DEC_ADR_027>` increment 4, ruling 17,
   :need:`DEC_ADR_027_D38` to :need:`DEC_ADR_027_D43`): ``PushBook``, the
   owner-only ``<oracle home>/web/push.json`` (the VAPID key pair and each
   paired device's subscriptions); ``check_subscription``, which keeps only an
   endpoint of a known push service; ``payload``, the banner's own text;
   ``encrypt`` (RFC 8291 ``aes128gcm``) and ``vapid_authorization`` (RFC 8292
   ES256); ``PushNotifier``, one more notifier behind the seam, with its
   timeout, its rest after a failure and the pruning of a gone subscription;
   ``urllib_post``, the real POST the CLI injects.

   Each way a subscription ends goes through one place, which keeps why a device's last one
   did (``ended``) and tells whoever the book was given (:need:`DEC_ADR_027_B237`)

   What is sent carries where a tap leads when that is not the front, and the
   page's worker opens it (:need:`DEC_ADR_045_I9`)

   **Never does:** import ``hosts/``; reach the network except through the
   injected POST; send to a device that is no longer paired; send anything but
   the banner's title, subtitle and message; keep the key anywhere but its
   owner-only file.

.. comp:: ``oracle/alerts``
   :id: COMP_ORACLE_ALERTS
   :part_of: SUB_ORACLE
   :decided_by: DEC_ADR_027_B237

   **Owns:** how each paired device stands with alerts, from its subscriptions and why its last
   one ended: *on*, *failing*, *lost*, *off*, *moved* or *never* (``standings``), each a ``Standing``, a
   value object (``patterns.rst#domain.value-object``); whether an alert reaches the user
   (``reaches``); and the words for why a subscription ended, ``Ended``.

   **Never does:** read a file, name an endpoint or a key, or say it in the page's words.

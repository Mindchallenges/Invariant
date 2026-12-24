``oracle/push``
===============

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

   What is sent carries where a tap leads when that is not the front, and the
   page's worker opens it (:need:`DEC_ADR_045_I9`)

   **Never does:** import ``hosts/``; reach the network except through the
   injected POST; send to a device that is no longer paired; send anything but
   the banner's title, subtitle and message; keep the key anywhere but its
   owner-only file.

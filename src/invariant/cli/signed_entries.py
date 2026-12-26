"""The queue's gate on what an entry runs on, joined to the outside (ADR-037
increment 7, D28; ADR-045 I18B).

IDEA_087. ``domains/queue`` decides when an entry's model needs the user's
signature and owns the port it asks, ``EntryModels``. :class:`CliEntryModels`
is the Adapter the composition root injects into every ``QueueDomain`` it
builds (``cli/main._queue_of``): the model line from the user config's
``signing`` block over the host adapter's defaults, the forbidden-model list,
the project's identity, the signed route of a ruling (ADR-037 D1:
``domains/signing.RulingSigning`` over the signing home, with the clock, the
sleep and the announcement ``cli/main`` offers the signed route) and the
check of a record with this machine's signers (``core/signing.verify_record``).

:func:`own_route` is what that domain measures an entry's own route by (ADR-045 I26C).

:class:`NotSigned` is the refusal of a wait that ended unsigned, carrying the
request; a request declined on the oracle page is
``core/signing.SigningDeclined`` (ADR-037 D31), which the queue's domain reads
too. :class:`NotSpent` is the refusal of a signature that is there for an entry
which is something else by now. :func:`refusal` prints a refusal of the signed
route as the queue commands answer it.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from ..core.signing import SigningDeclined, SigningRefused
from . import main as cli


class NotSigned(SigningRefused):
    """The wait for an entry's signature ended unsigned; the request stays open."""

    def __init__(self, request: str, note: str = "") -> None:
        said = f" ({note})" if note else ""
        super().__init__(
            f"not signed yet: request {request} still waits on the oracle page{said}; sign "
            f"it there, then run the same command again")
        self.request = request


class NotSpent(SigningRefused):
    """The entry is not what was signed any more; the signature is kept unspent."""

    def __init__(self, request: str, why: str) -> None:
        super().__init__(why)
        self.request = request


class KeptInHand:
    """The signed route's log, held in hand: an entry, or a batch (ADR-046 D10), carries its
    own record."""

    def __init__(self) -> None:
        self.records: list = []

    def append(self, record) -> None:
        self.records.append(record)


class CliEntryModels:
    """``domains/queue.EntryModels`` over the user config, the host and the
    signed route: an Adapter (``patterns.rst#gof.adapter``)."""

    def __init__(self, manifest) -> None:
        self.manifest = manifest

    def line(self):
        """The model line: the signing block's keys, each else the host's (D22)."""
        from ..core.home import load_user_config, minimum_model_of, model_ladder_of
        from ..core.modelline import ModelLine

        config = load_user_config()
        ladder, minimum = cli.host_model_line(self.manifest)
        configured = model_ladder_of(config)
        chosen = minimum_model_of(config)
        return ModelLine(tuple(ladder if configured is None else configured),
                         minimum if chosen is None else chosen)

    def forbidden(self) -> tuple[str, ...]:
        return tuple(cli.host_forbidden_models(self.manifest))

    def efforts(self) -> tuple[str, ...]:
        """The host's effort levels, lowest first; none for a host with no adapter."""
        from ..hosts.claude_code_launch import EFFORT_LEVELS

        return EFFORT_LEVELS if self.manifest.get("host.kind") == "claude_code" else ()

    def project(self) -> str:
        """The project a signed plan names: the repository's identity, else its
        main checkout's folder, so a worktree and the main checkout agree."""
        from ..core.identity import repo_identity
        from ..core.queue import main_root

        root = main_root(Path(self.manifest.root))
        identity = repo_identity(root)
        return identity.key if identity is not None else root.name

    def sign(self, confirmation, by: str | None,
             ready: Callable[[], str | None] | None = None):
        """File or find the request, announce it, wait, verify and spend (D1, D23);
        :class:`NotSigned` when the wait ends unsigned, ``SigningDeclined`` when
        the user declined it (D31), :class:`NotSpent` when ``ready`` gives a reason
        once it is signed. A run of the oracle's own page puts its number on the
        request, which is then not announced: its user looks at it."""
        from ..core.home import load_user_config, signers_of, wait_minutes
        from ..core.signingstore import signing_home
        from ..domains.signing import Declined, Held, RulingSigning, Waiting
        from .setting_wiring import RUN_ENV

        config = load_user_config()
        signers = signers_of(config)
        if not signers:
            raise SigningRefused(
                "no signer is registered, so what an entry runs on cannot be signed: "
                "register a passkey on the oracle page and add it "
                "with 'invariant guidelines signer add' (see 'invariant guidelines signer "
                "list'); nothing was written")
        minutes = wait_minutes(config)

        def waiting(request) -> None:
            print("\n".join([
                *confirmation.shown,
                (f"waiting for a signature: request {request.id}, signed by {request.who} "
                 f"on the oracle page (up to {minutes:g} min)"),
            ]), file=sys.stderr, flush=True)

        flow = RulingSigning(signing_home(), signers, cli._signing_announce,
                             clock=cli._signing_clock, sleep=cli._signing_sleep,
                             wait_seconds=minutes * 60, waiting=waiting, flag="--by")
        outcome = flow.confirm(confirmation, by=by, log=KeptInHand(), ready=ready,
                               run=os.environ.get(RUN_ENV) or None)
        if isinstance(outcome, Waiting):
            raise NotSigned(outcome.request.id, outcome.note)
        if isinstance(outcome, Declined):
            raise SigningDeclined(outcome.request.id, outcome.note, outcome.route)
        if isinstance(outcome, Held):
            raise NotSpent(outcome.request.id, outcome.why)
        print(f"signed by {outcome.record.who}: record {outcome.record.id}", file=sys.stderr)
        return outcome.record

    def verify(self, record) -> None:
        """Refuse a record this machine's signers do not verify (D26)."""
        from ..core.home import load_user_config, signers_of
        from ..core.signing import verify_record

        verify_record(record, signers_of(load_user_config()))


def own_route(manifest):
    """The project's own route with what the settings compare others by (ADR-045 I26C), as its
    main checkout has it: what a worktree changed is not landed, and makes no route weaker."""
    from ..core import settings
    from ..core.manifest import Manifest
    from ..core.queue import main_root
    from ..core.settings_orders import known_unset
    from ..domains.queue import PIPELINE, OwnRoute
    from .setting_wiring import facts_of, settings_env

    there = Manifest.locate(main_root(Path(manifest.root)), env=settings_env())
    facts = facts_of(there)
    return OwnRoute(there.get(PIPELINE) or known_unset(settings.find(PIPELINE), facts), facts)


def refusal(args, exc: SigningRefused) -> int:
    """A refused signed route as a queue command prints it (D23): exit 1; a
    decline as every declined command prints it (D31)."""
    if isinstance(exc, SigningDeclined):
        cli.emit(args, cli.declined_document(exc), cli.declined_text(exc))
        return 1
    request: Any = getattr(exc, "request", None)
    why = "not signed yet" if isinstance(exc, NotSigned) else str(exc)
    cli.emit(args, {"written": False, "refused": why, "request": request, "signed": None},
             f"refused: {exc}. Nothing was written.")
    return 1

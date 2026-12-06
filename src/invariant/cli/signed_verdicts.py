"""``invariant guidelines verdicts propose``: verdicts the owner signs (ADR-037 D17).

Rulings 12 to 14. A review agent's judgement verdicts are filed as one signing
request listing every verdict. Before anything is filed the list is checked
whole, exactly as ``verdicts submit`` checks it, so the owner never signs a
verdict the engine would refuse. The command then waits, as the signed route
of a ruling waits (ADR-037 D1), for the owner's decision on the oracle page:
each verdict kept or rejected with a note, one passkey signature over the
kept ones. Once signed it checks the list again, refuses a plan that is no
longer the one signed (exit 2), spends the nonce, and records the kept
verdicts carrying ``signed: <record id>``; each rejected verdict is printed
with its note.

This module composes: the checks and the records are ``domains/guidelines``',
the request and the signature ``domains/signing.VerdictSigning``'s over the
signing home, and the clock, the sleep and the announcement are the seams
``cli/main`` offers the signed route, read from it at each run so the suite
replaces them in one place.
"""

from __future__ import annotations

import sys
from collections.abc import Mapping, Sequence
from typing import Any

from . import main as cli

#: What the owner is asked on the page.
QUESTION = "Sign the verdicts you keep?"
#: The command a verdict request's plan names.
COMMAND = "guidelines verdicts propose"


def propose(args) -> int:
    """Check, file, wait, check again, commit and record; the exit D17 names."""
    from ..core.home import load_user_config, signers_of, wait_minutes
    from ..core.signing import SigningRefused
    from ..core.signingstore import signing_home
    from ..domains.signing import PlanChanged, Returned, VerdictSigning, Waiting

    with cli._refusal_as_json(args):
        submission = cli._submission_file(args.file)
        proposal = _domain(args).propose_verdicts(submission)
    config = load_user_config()
    signers = signers_of(config)
    if not signers:
        return _refused(args, "no signer is registered, so a verdict cannot be signed; "
                              "register a passkey on the oracle page and add it with "
                              "'invariant guidelines signer add' (see 'invariant guidelines "
                              "signer list'); nothing was filed")
    ctx = cli.Context(session_id=args.id)
    minutes = wait_minutes(config)

    def waiting(request) -> None:
        print("\n".join([
            *proposal.shown(),
            (f"waiting for a signature: request {request.id} asks {request.who} to sign "
             f"it on the oracle page (up to {minutes:g} min)"),
        ]), file=sys.stderr, flush=True)

    flow = VerdictSigning(signing_home(), signers, cli._signing_announce,
                          clock=cli._signing_clock, sleep=cli._signing_sleep,
                          wait_seconds=minutes * 60, waiting=waiting)
    try:
        outcome = flow.confirm(_confirmation(ctx, proposal), by=getattr(args, "signer", None))
    except SigningRefused as exc:
        return _refused(args, f"{exc}; nothing was recorded")
    if isinstance(outcome, Waiting):
        note = f" ({outcome.note})" if outcome.note else ""
        return _refused(
            args, "not signed yet",
            f"not signed: request {outcome.request.id} still waits on the oracle page{note}. "
            f"Sign it on the oracle page, then run the same command again; nothing was "
            f"recorded.", request=outcome.request.id)
    if isinstance(outcome, Returned):
        return _emit(args, outcome.request.id, None, (), outcome.rejected, None,
                     "nothing recorded: the owner sent every verdict back")
    with cli._refusal_as_json(args):
        again = _domain(args).propose_verdicts(submission)
    try:
        record = flow.commit(outcome, _confirmation(ctx, again))
    except PlanChanged as exc:
        cli.emit(args, _document(outcome.request.id, None, (), {}, None, refused=str(exc)),
                 f"refused: {exc}. Run the same command again over the tree in hand.")
        return exc.exit_code
    except SigningRefused as exc:
        return _refused(args, f"{exc}; nothing was recorded", request=outcome.request.id)
    recorded = _domain(args).record_signed(again, kept=outcome.kept, record=record.to_dict())
    noun = "verdict" if len(recorded.records) == 1 else "verdicts"
    head = (f"recorded {len(recorded.records)} {noun} signed by {record.who} (record "
            f"{record.id}, ruleset {recorded.ruleset}, state {recorded.state}, token "
            f"{recorded.token})")
    return _emit(args, outcome.request.id, record.id, recorded.records, outcome.rejected,
                 recorded, head)


def _domain(args):
    """The guidelines domain over a context read now, so a check at the write
    sees the tree and the pipeline as they are."""
    from ..domains.guidelines import GuidelinesDomain

    ctx = cli.Context(session_id=args.id)
    return GuidelinesDomain(ctx.rule_context(), pipelines=ctx.pipelines)


def _confirmation(ctx, proposal):
    """The planned confirmation the owner signs (ADR-037 D17): no file is
    written, so its files are none; its payload is every verdict as it would
    be recorded, with what it read."""
    from ..core.signing import Confirmation

    return Confirmation(command=COMMAND, project=cli._project_identity(ctx), files=(),
                        shown=tuple(proposal.shown()), question=QUESTION,
                        payload=proposal.payload())


def _rejected(rejected: Mapping[str, str]) -> list[dict[str, str]]:
    return [{"rule": rule, "note": note} for rule, note in rejected.items()]


def _document(request: str | None, signed: str | None, records: Sequence[Mapping[str, Any]],
              rejected: Mapping[str, str], recorded, **extra) -> dict[str, Any]:
    return {
        "recorded": [dict(r) for r in records], "rejected": _rejected(rejected),
        "request": request, "signed": signed,
        "ruleset": getattr(recorded, "ruleset", None), "state": getattr(recorded, "state", None),
        "token": getattr(recorded, "token", None), **extra,
    }


def _refused(args, why: str, text: str | None = None, *, request: str | None = None) -> int:
    cli.emit(args, _document(request, None, (), {}, None, refused=why),
             text or f"refused: {why}")
    return 1


def _emit(args, request: str, signed: str | None, records, rejected: Mapping[str, str],
          recorded, head: str) -> int:
    lines = [head, *(f"  {r['rule']} {r['status']}" for r in records)]
    if rejected:
        lines.append("returned by the owner:")
        lines += [f"  {rule}: {note}" for rule, note in rejected.items()]
    cli.emit(args, _document(request, signed, records, rejected, recorded), "\n".join(lines))
    return 1 if rejected else 0

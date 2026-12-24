"""The app's sign-offs over a signing home of the test's own (ADR-045 I13).

What its tests share with what records its answers for the app's own tests
(``signoffs_recorded``). The desk is the page's own ``SigningPage`` and the phone
``webauthn_fake``'s passkey, so a signature that is taken is one that holds. A
removal is the command the app really begins, run in this process as far as it
gets.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
from types import SimpleNamespace

import pytest
import yaml
from test_adr_044_routes import SHAPES, TITLE
from test_oracle_reads import NOW, billing
from webauthn_fake import RP_ID, Authenticator, b64url

from invariant.cli import main as cli
from invariant.cli import setting_wiring, signoff_wiring
from invariant.core import home
from invariant.core.plainwords import plain
from invariant.core.routes import Returns, choices
from invariant.core.signing import Confirmation, unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import signoffs, slots
from invariant.oracle.contract import signing as contract
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.devices import DeviceStore
from invariant.oracle.routes import Data
from invariant.oracle.signing import SigningPage

AT = int(NOW)
RULE = "billing.no-leak"
#: What each ruling's plan says it is about, as its command words it.
ON_RULE = {"rule": RULE, "title": TITLE}
PASS = {"rule": RULE, "reason": "The letters go out tonight.", "by": "Ada", "about": ON_RULE}
SHOWN = (f"override {RULE}: a guideline only the user rules on", "  by: Ada")
#: A date as a person reads it, whatever year it is in.
ADDED = "2026-12-02"


def ways(way: str | None = "once", returns=Returns.ONCE, shape="the user's rule", **more) -> dict:
    """What a command files beside its plan, by the engine's own hand."""
    case = dataclasses.replace(SHAPES[shape], returns=returns, **more)
    return {"way": way, **choices(case).to_dict()}


class Held:
    """The command that removes one, run anew at each look until it ends: the program waits in one
    place, and here a wait is where the look stops."""

    def __init__(self, argv, env, clock) -> None:
        self.argv, self.env, self.clock = list(argv), dict(env), clock
        self.said, self.status, self.killed = None, None, False

    def _declined(self) -> bool:
        desk = signing_home()
        return any(desk.request(path.stem).run == self.env[setting_wiring.RUN_ENV]
                   for path in (desk.root / "declines").glob("*.json"))

    def _go(self):
        def waits(_seconds):
            raise TimeoutError

        out = io.StringIO()
        with pytest.MonkeyPatch.context() as patched, contextlib.redirect_stdout(out), (
                contextlib.redirect_stderr(io.StringIO())):
            for name, value in self.env.items():
                patched.setenv(name, value)
            patched.setattr(cli, "_signing_clock", self.clock)
            patched.setattr(cli, "_signing_sleep", waits)
            self.status = cli.main(self.argv[3:])
        self.said = out.getvalue()

    def poll(self):
        if self.said is None and self._declined():
            self.said, self.status = '{"written": false, "refused": "declined"}', 1
        if self.said is None:
            try:
                self._go()
            except TimeoutError:
                return None
        return self.status

    def output(self):
        return self.said

    def end(self):
        self.killed, self.said, self.status = True, "", -9


class Desk:
    """The feature as the web agent has it, and the devices that ask it."""

    def __init__(self, tmp_path, patched, *names: str, now: float = NOW) -> None:
        self.now = float(now)
        self.store = DeviceStore(tmp_path / "oracle", clock=lambda: self.now)
        self.keys: dict[str, Authenticator] = {}
        self.signers: list[dict] = []
        for name in names or ("Ada",):
            self.registers(name)
        self.devices = {name: self.store.redeem(self.store.issue(name).code)[0]
                        for name in ("Ada's iPhone", "Ada's iPad")}
        self.audit, self.runs = [], []
        self.kept = signing_home()
        self.page = SigningPage(self.kept, lambda: home.signers_of(home.load_user_config()),
                                lambda: self.now, revoked=lambda: home.revoked_of(
                                    home.load_user_config()),
                                write=cli._signer_writer, audit=self.audit.append)
        self.machine = billing()
        patched.setattr(setting_wiring, "_start", self._start)
        self.feature = signoff_wiring.signoff_page(
            signoffs, signing=self.page, devices=self.store, audit=self.audit.append,
            clock=lambda: self.now, reads=lambda: self.machine.read(),
            registered=tuple)
        self.contribution = self.feature.contribution()
        self.rp_id: str | None = RP_ID

    def _start(self, argv, env):
        self.runs.append(Held(argv, env, lambda: self.now))
        return self.runs[-1]

    def registers(self, name: str, called: str | None = None, rp_id: str = RP_ID) -> Authenticator:
        """A passkey that signs as ``name``, in the user's file."""
        key = self.keys[called or name] = Authenticator()
        self.signers.append({"name": name, "key_id": key.key_id, "public_key": key.public_key,
                             "rp_id": rp_id, "added": ADDED})
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump({"version": 1, "signing": {"signers": self.signers}}),
                        encoding="utf-8")
        return key

    def files(self, command="override", payload=None, *, given=None, who="Ada", shown=SHOWN,
              project="example.org/acme/Billing", rp_id=RP_ID, **more):
        plan = Confirmation(command=command, project=project, files=(), shown=tuple(shown),
                            question="Do it?", payload=PASS if payload is None else payload)
        more = more if given is None else {**more, "choices": given}
        return self.kept.file(plan, who=who, rp_id=rp_id, now=int(self.now),
                              keys=[s["key_id"] for s in self.signers if s["name"] == who], **more)

    def ask(self, route, sent=None, device="Ada's iPhone", **query):
        endpoint = next(e for e in self.contribution.routes.endpoints if e.route is route)
        answer = endpoint.answer(SimpleNamespace(
            device=self.devices[device], query=query, request=sent, clock=lambda: self.now,
            rp_id=self.rp_id))
        if isinstance(answer, Data):
            # Every answer is one the app can read.
            assert read(route.answer, json.loads(json.dumps(to_json(answer.value)))) == answer.value
            return answer.value
        assert answer.sentence.endswith(".") and plain(answer.sentence), answer.sentence
        return answer

    def look(self, asked, **more) -> contract.Signoff:
        return self.ask(contract.GET_REQUEST, id=getattr(asked, "id", asked), **more)

    def given(self, ask, key="Ada", **more) -> contract.Signature:
        """What the passkey answers to ``ask``."""
        return contract.Signature(
            request=ask.request, **self.keys[key].get(unb64url(ask.challenge), **more))

    def sign(self, asked, **more):
        return self.ask(contract.POST_SIGN, self.given(self.look(asked).ask), **more)

    def decline(self, asked, note=None, way=None):
        return self.ask(contract.POST_DECLINE, contract.Declining(asked.id, note, way))

    def cards(self):
        return slots.waiting([self.contribution], self.machine.read())


def rows(details) -> dict[str, str]:
    return {one.name: one.value for one in details}


def waiting(desk, name="Ada", device="Ada's iPad", called="new") -> contract.NewKey:
    """A passkey made on ``device``, which waits for a yes."""
    begun = desk.ask(contract.POST_BEGIN, device=device)
    key = desk.keys[called] = Authenticator()
    made, client = key.create(unb64url(begun.challenge))
    found = desk.ask(contract.POST_ADD, contract.Made(
        begun.challenge_id, name, b64url(made), b64url(client)), device=device)
    return found.waiting[-1]

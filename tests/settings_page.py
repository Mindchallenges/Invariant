"""The Settings screen's engine over made-up projects, moved by hand (ADR-045 I18).

What its tests share with what records its answers for the app's own tests
(``settings_recorded``): the commands really run, in this process, against
projects in a folder of their own.
"""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli
from invariant.cli import setting_wiring as wiring
from invariant.core.home import load_user_config, signers_of, user_config_path
from invariant.core.signing import unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import settings as screen
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.routes import Data, Refused
from invariant.oracle.signing import SigningPage


class Clock:
    now = 1_764_500_000.0

    def __call__(self):
        return self.now


class Held:
    """A command that runs as far as a test lets it: to its end at once, or
    waiting for the passkey until the page signed or declined."""

    def __init__(self, argv, env, clock):
        self.argv, self.env, self.clock, self.said, self.killed = argv, env, clock, None, False
        if "--to" not in argv:
            self._go()

    def _go(self):
        out = io.StringIO()
        with pytest.MonkeyPatch.context() as patched, contextlib.redirect_stdout(out), (
                contextlib.redirect_stderr(io.StringIO())):
            for name, value in self.env.items():
                patched.setenv(name, value)
            patched.chdir(user_config_path().parent)
            patched.setattr(cli, "_signing_clock", self.clock)
            patched.setattr(cli, "_signing_sleep", self._waits)
            self.status = cli.main(list(self.argv[3:]))
        self.said = out.getvalue()

    def _waits(self, seconds):
        raise TimeoutError

    def _declined(self):
        """The command waits in one place, so it learns of a no there; run
        again from its start, as here, it would ask anew."""
        desk, run = signing_home(), self.env["INVARIANT_SETTING_RUN"]
        ids = [path.stem for path in (desk.root / "declines").glob("*.json")]
        return any(desk.request(one).run == run for one in ids)

    def poll(self):
        if self.said is None and self._declined():
            self.said, self.status = '{"written": false, "refused": "declined"}', 1
        if self.said is None:
            with contextlib.suppress(TimeoutError):
                self._go()
        return None if self.said is None else self.status

    def output(self):
        return self.said

    def end(self):
        self.killed, self.said, self.status = True, "", -9


def a_signer() -> Authenticator:
    """The passkey of the only signer, in the user's file."""
    key = Authenticator()
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"version": 1, "signing": {"signers": [{
        "name": "Ada", "key_id": key.key_id, "public_key": key.public_key, "rp_id": key.rp_id,
        "added": "2026-01-02"}]}}), encoding="utf-8")
    return key


class Page:
    """The feature over projects of these names, asked as the app asks it."""

    device = "phone"

    def __init__(self, roots: dict[str, Path], key: Authenticator, patched: pytest.MonkeyPatch,
                 key_of=lambda name: f"key-{name.lower()}", door=None, held=Held) -> None:
        entries = [SimpleNamespace(key=key_of(name), name=name, root=str(root))
                   for name, root in roots.items()]
        self.roots, self.key = roots, key
        self.clock, self.audit, self.runs = Clock(), [], []
        self.served, self.held = SimpleNamespace(name=RP_ID), held
        patched.setattr(cli, "_project_index", lambda: SimpleNamespace(list=lambda: entries))
        patched.setattr(wiring, "_start", self._start)
        self.signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()),
                                   self.clock)
        self.settings_page = wiring.settings_page(
            screen, registered=lambda: entries, committer=cli.CheckoutCommitter, signing=self.signing,
            audit=self.audit.append, clock=self.clock, door=door)
        self.settings_page.ports.runs._sleep = lambda seconds: setattr(
            self.clock, "now", self.clock.now + seconds)

    def _start(self, argv, env):
        self.runs.append(self.held(argv, env, self.clock))
        return self.runs[-1]

    @property
    def billing(self) -> Path:
        return self.roots["Billing"]

    @property
    def website(self) -> Path:
        return self.roots["Website"]

    def ask(self, method, path, request=None, device=None, **query):
        endpoint = next(e for e in self.settings_page.routes().endpoints
                        if (e.route.method, e.route.path.removeprefix("/api/v1")) == (method, path))
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id=device or self.device), query=query, request=request,
            clock=self.clock, rp_id=self.served.name))
        if isinstance(answer, Data):
            # Every answer is one the app can read.
            read(endpoint.route.answer, json.loads(json.dumps(to_json(answer.value))))
            return answer.value
        assert isinstance(answer, Refused) and answer.sentence.endswith(".")
        return answer

    def list(self, project="key-billing"):
        return self.ask("GET", "/settings", project=project)

    def one(self, setting, project="key-billing"):
        return self.ask("GET", "/setting", project=project, key=setting)

    def plan(self, setting, value, everywhere=False, project="key-billing", **more):
        return self.ask("POST", "/settings/plan",
                        contract.Planning(project, setting, value, everywhere), **more)

    def apply(self, turn, **more):
        return self.ask("POST", "/settings/apply", contract.Applying(turn), **more)

    def finish(self, turn, **more):
        """Begin a change and look at it, as the app does."""
        begun = self.apply(turn, **more)
        return begun if isinstance(begun, Refused) else self.change(turn, **more)

    def change(self, turn, **more):
        return self.ask("GET", "/settings/change", turn=turn, **more)

    def sign(self, ask, **more):
        given = self.key.get(unb64url(ask.challenge))
        return self.ask("POST", "/settings/sign",
                        contract.SettingSignature(ask.request, **{**given, **more}))

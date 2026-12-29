"""The Settings screen's engine over made-up projects, moved by hand (ADR-045 I18).

What its tests share with what records its answers for the app's own tests
(``settings_recorded``): the commands really run, in this process, against
projects in a folder of their own.

Of a task's model and of a device's alerts the feature's own half is under test,
so what it asks outside is stood in for: :class:`OnTheLine` for the line, its
choices and the one command that changes an entry, :class:`Subscribed` for the
Mac's book of alerts (I18B), :class:`RulesThere` for the house rules of a project and
:class:`DevicesThere` for the trusted devices, each with the commands that change them
(I19B).
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli
from invariant.cli import setting_wiring as wiring
from invariant.core.errors import StateError
from invariant.core.home import load_user_config, signers_of, user_config_path
from invariant.core.signing import Confirmation, unb64url
from invariant.core.signingstore import signing_home
from invariant.oracle import settings as screen
from invariant.oracle.contract import alerts, devices, rulebook, taskmodel
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.reads import Project, Task, stop_key
from invariant.oracle.routes import Data, Refused
from invariant.oracle.signing import SigningPage


class Clock:
    now = 1_764_500_000.0

    def __call__(self):
        return self.now


class Held:
    """A command that runs as far as a test lets it: to its end at once, or
    waiting for the passkey until the page signed or declined."""

    #: What stands in a command that waits for the passkey.
    signed_with = "--to"

    def __init__(self, argv, env, clock):
        self.argv, self.env, self.clock, self.said, self.killed = argv, env, clock, None, False
        if self.signed_with not in argv:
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


class StoodInFor(Held):
    """A command that is stood in for: it asks for the passkey as the real one does,
    where it is told whom, and then ``writes``: its answer and its status."""

    def __init__(self, over, argv, env, clock):
        self.over, self.request = over, None
        super().__init__(argv, env, clock)

    def asks(self):
        return (self.argv[self.argv.index(self.signed_with) + 1]
                if self.signed_with in self.argv else None)

    def writes(self):
        raise NotImplementedError

    def _go(self):
        who = self.asks()
        if who is not None and self.request is None:
            self.request = signing_home().file(
                Confirmation(" ".join(self.argv[4:6]), "", (), (), "?"), who=who,
                keys=[one.key_id for one in signers_of(load_user_config())], rp_id=RP_ID,
                now=int(self.clock()), run=self.env[wiring.RUN_ENV]).id
        if self.request is not None and signing_home().signature(self.request) is None:
            raise TimeoutError
        said, self.status = self.writes()
        self.said = said if isinstance(said, str) else json.dumps(said)


class Switched(StoodInFor):
    """``queue model``, as the run of the page begins it, over :class:`OnTheLine`. It
    refuses as the command does: its reason on the error output, and no answer."""

    signed_with = "--by"

    @staticmethod
    def read(argv):
        parser = argparse.ArgumentParser()
        parser.add_argument("--json", action="store_true")
        parser.add_argument("verb", nargs=2)
        parser.add_argument("entry")
        parser.add_argument("model", nargs="?")
        for flag in ("--clear", "--clear-effort", "--sign"):
            parser.add_argument(flag, action="store_true")
        for name in ("--effort", "--by", "--if-unchanged", "--project"):
            parser.add_argument(name)
        return parser.parse_args(argv)

    def asks(self):
        return self.read(self.argv[3:]).by

    def writes(self):
        asked = self.read(self.argv[3:])
        entry = self.over.entries.get(asked.entry)
        if entry is None or asked.if_unchanged != entry.digest:
            return "", 2
        self.over.entries[asked.entry] = replace(entry, model=asked.model, effort=asked.effort)
        return {"written": True, "signed": self.request}, 0


class Ruled(StoodInFor):
    """``guidelines …``, as the run of the page begins it, over :class:`RulesThere`. What it
    refuses with has an id in it, as the command's own words do."""

    def writes(self):
        digest = self.argv[self.argv.index("--if-plan") + 1]
        self.over.saw.append(tuple(self.over.beside))
        if not self.over.writes(digest, self.asks()):
            return {"written": False, "refused": "docs/rules.yaml: --if-plan is another"}, 1
        return {"written": True, "signed": self.request}, 0


class Paired(StoodInFor):
    """``oracle web pair`` and ``revoke``, over :class:`DevicesThere`."""

    def writes(self):
        if "revoke" in self.argv:
            return self.over.removes(self.argv[-1])
        return self.over.issues(self.clock(), self.request)


@dataclass(frozen=True)
class Entry:
    """A waiting task. Its digest is the whole line's, which ``moved`` stands for."""

    title: str
    model: str | None = None
    effort: str | None = None
    state: str = "queued"
    moved: int = 0
    #: The entries joined into it, as the queue keeps them.
    joined: tuple[dict[str, str], ...] = ()
    #: Whether the user's signature on it is their yes to its route too.
    route_signed: bool = False

    @property
    def digest(self) -> str:
        return f"digest-{self.model}-{self.effort}-{self.moved}"


@dataclass
class OnTheLine:
    """The tasks that wait in one project, and what each may work with: the port
    ``EntryDesk`` and what the reads say of a stop's key."""

    project: Project
    root: Path
    entries: dict[str, Entry] = field(default_factory=dict)
    #: The project's own, and the models that are always signed for.
    own: tuple[str, str] = ("opus", "high")
    signed: tuple[str, ...] = ("fable",)
    torn: bool = False

    MODELS = (("sonnet", "Sonnet"), ("opus", "Opus"), ("fable", "Fable"))
    EFFORTS = (("low", "Low"), ("medium", "Medium"), ("high", "High"), ("xhigh", "Extra high"),
               ("max", "Highest"))

    def entry_of(self, key):
        entry = next((id_ for id_ in self.entries if stop_key(self.project.key, id_) == key), None)
        if entry is None:
            return None
        project = replace(self.project, tasks=tuple(
            Task(self.project.key, id_, None, "IDEA_007", one.title, one.state)
            for id_, one in self.entries.items()))
        return project, project.task(entry)

    def waiting(self, root, entry):
        self._reads(root)
        found = self.entries.get(entry)
        return found if found is not None and found.state == "queued" else None

    def models(self, root, waiting):
        self._reads(root)
        return list(self._picks(self.MODELS, self.own[0], waiting.model, lambda value: (
            waiting.route_signed or self._asks(value, waiting.effort))))

    def efforts(self, root, waiting):
        self._reads(root)
        return list(self._picks(self.EFFORTS, self.own[1], waiting.effort, lambda value: (
            waiting.route_signed or self._asks(waiting.model, value))))

    def weigh(self, root, waiting, becomes):
        self._reads(root)
        return SimpleNamespace(was=self._words(waiting.model, waiting.effort),
                               becomes=self._words(*becomes), bigger=self._bigger(*becomes),
                               always=becomes[0] in self.signed, route_signed=waiting.route_signed)

    def _reads(self, root):
        assert root == self.root
        if self.torn:
            raise StateError("queue.json is torn")

    def _picks(self, ladder, own, has, asks) -> Iterator[SimpleNamespace]:
        order = [value for value, _ in ladder]
        for value, says in [(None, dict(ladder)[own]), *ladder]:
            if value is None or value != own or value == has:
                apart = order.index(value or own) - order.index(own)
                yield SimpleNamespace(
                    value=value, says=says, now=value == has, locked=value != has and asks(value),
                    size="same" if not apart else "bigger" if apart > 0 else "smaller")

    def _bigger(self, model, effort):
        return any([value for value, _ in ladder].index(picked or own)
                   > [value for value, _ in ladder].index(own)
                   for ladder, own, picked in ((self.MODELS, self.own[0], model),
                                               (self.EFFORTS, self.own[1], effort)))

    def _asks(self, model, effort):
        return self._bigger(model, effort) or model in self.signed

    def _words(self, model, effort):
        return (f"{dict(self.MODELS)[model or self.own[0]]}, "
                f"{dict(self.EFFORTS)[effort or self.own[1]].lower()} effort")


class Subscribed:
    """The Mac's book of alerts: the port ``AlertDesk``."""

    def __init__(self):
        self.able, self.book, self.error, self.lost = True, {}, {}, set()
        #: What a test does that does not go, and nothing where it goes.
        self.torn, self.unknown, self.fails, self.sent = False, False, None, []

    def _reads(self):
        if self.torn:
            raise StateError("push.json is torn")

    def can(self):
        return self.able

    def key(self):
        self._reads()
        return "BPublicKeyOfThisMac"

    def stands(self, device):
        self._reads()
        return {"on": bool(self.book.get(device)), "count": len(self.book.get(device, [])),
                "error": self.error.get(device), "lost": device in self.lost}

    def on(self, device, sent, origin):
        if self.unknown:
            raise StateError("this browser's push service is not one the oracle sends to")
        self.book.setdefault(device, []).append((sent, origin))
        self.lost.discard(device)

    def off(self, device, endpoint):
        self._reads()
        self.book[device] = [(sent, origin) for sent, origin in self.book.get(device, [])
                             if endpoint is not None and sent["endpoint"] != endpoint]

    def test(self, device, says):
        if self.fails is None:
            self.sent.append((device, says))
        else:
            self.fails(device)
        return self.fails is None

    def dropped(self, device):
        """The service that brings the alerts knows the device no more."""
        self.book[device] = []
        self.lost.add(device)


def on(by: str, date: str) -> SimpleNamespace:
    """A ruling: whose, and when."""
    return SimpleNamespace(by=by, date=date)


@dataclass(frozen=True)
class Passed:
    """One place that may break a rule."""

    path: str
    ruled: SimpleNamespace | None = None
    fingerprint: str | None = None


@dataclass(frozen=True)
class ARule:
    """A house rule as it is written."""

    id: str
    title: str = "Sums are round"
    topic: str = "code"
    asks: str = "Every sum is rounded once, where it is shown."
    level: str = "blocker"
    places: tuple[str, ...] = ("src/**",)
    but_not: tuple[str, ...] = ()
    checked_by: str = "agent"
    came: str = "own"
    passes: tuple[Passed, ...] = ()
    ruled: SimpleNamespace | None = None
    reworded: str | None = None
    refused: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class ABook:
    """A project's rules as they were read."""

    rules: tuple[ARule, ...]
    topics: tuple[SimpleNamespace, ...] = (
        SimpleNamespace(id="parts", title="How the parts may use each other"),
        SimpleNamespace(id="code", title="How code is built"),
        SimpleNamespace(id="tests", title="Tests"))
    file: str = "docs/rules.yaml"
    keeps_rulings: bool = True
    removing: str = "No work is held to this rule any more."
    own_topic: str = "Your own rules"


class RulesThere:
    """The house rules of the made-up projects: the port ``RuleDesk``.

    ``books`` are by their folder, ``None`` for a project without any and an exception for
    rules that cannot be read. ``files`` are the files a rule looks at, each with what is
    on its lines; one with no lines is a file the rules do not look at.
    """

    def __init__(self) -> None:
        self.books: dict[Path, ABook | Exception | None] = {}
        self.files: dict[str, tuple[str, ...]] = {}
        #: Why nothing can be written, and what a command would find beside its arguments.
        self.why: str | None = None
        self.beside: list[str] = []
        self.saw: list[tuple[str, ...]] = []
        self.drafted: dict[str, tuple[Path, rulebook.RulePlanning, str]] = {}
        #: The day a ruling is given on.
        self.today = "2026-12-12"

    def expects(self, roots):
        """Nothing here takes long."""

    def book(self, root):
        found = self.books.get(root)
        if isinstance(found, Exception):
            raise found
        return found

    def rule(self, root, id_):
        return next(one for one in self.book(root).rules if one.id == id_)

    def changes(self, root, id_, **how):
        book = self.book(root)
        self.books[root] = replace(book, rules=tuple(
            replace(one, **how) if one.id == id_ else one for one in book.rules))

    def looks_at(self, root, rule, path):
        assert self.rule(root, rule)
        return None if path not in self.files else bool(self.files[path])

    def breaks(self, root, rule, path):
        """A line breaks it where a sum on it is a float."""
        held = self.rule(root, rule)
        assert held.checked_by == "program"
        passed = {one.fingerprint for one in held.passes if one.path == path}
        return [SimpleNamespace(at=at, text=text.strip(), mark=self.mark(text))
                for at, text in enumerate(self.files[path], 1)
                if "float" in text and self.mark(text) not in passed]

    @staticmethod
    def mark(text):
        return f"mark-{text.strip()}"

    def draft(self, root, wanted, by):
        verb = {"pass": "except", "words": "amend", "remove": "retire", "add": "add"}.get(
            wanted.act, "tighten" if wanted.level == "blocker" else "loosen")
        in_a_file = wanted.act in ("words", "add")
        on_ = ["/made/up/web/rule.yaml"] if in_a_file else [wanted.rule]
        typed = ["<file with the change>"] if in_a_file else [
            wanted.rule, *([wanted.path] if wanted.path else []),
            *([f"--level {wanted.level}"] if wanted.level else [])]
        book = self.book(root)
        digest = repr((book, wanted, by, self.today))
        self.drafted[digest] = (root, wanted, by)
        same = book is not None and wanted.act == "hold" and (
            self.rule(root, wanted.rule).level == wanted.level)
        refused = self.why or ("unfit" if book is None else "stands" if same else None)
        words = [one for one in (wanted.path, wanted.level, wanted.title, wanted.asks,
                                 wanted.places) if one is not None]
        return SimpleNamespace(
            refused=refused, digest=digest,
            lines=("# docs/rules.yaml", *(f"  {one}" for one in (wanted.rule or "a new rule", *words)),
                   f"  ruled: {{by: {by or '?'}, date: {self.today}, reason: {wanted.reason}}}"),
            argv=("guidelines", verb, "--project", str(root), "--commit", "--if-plan", digest,
                  f"--reason={wanted.reason}", "--", *on_, *([wanted.path] if wanted.path else [])),
            line=f"invariant guidelines {verb} {' '.join(typed)} --by <your name> --reason <why>",
            before=lambda: self.beside.append("the words"), after=self.beside.clear)

    def writes(self, digest, by) -> bool:
        """What a command that was given this digest does; ``False`` where it may not."""
        root, wanted, _ = self.drafted[digest]
        if self.draft(root, wanted, by).digest != digest or self.why is not None:
            return False
        ruled = on(by, self.today)
        if wanted.act == "remove":
            book = self.book(root)
            self.books[root] = replace(book, rules=tuple(
                one for one in book.rules if one.id != wanted.rule))
        elif wanted.act == "add":
            book = self.book(root)
            self.books[root] = replace(
                book, topics=(*book.topics, SimpleNamespace(id="own", title="Your own rules")),
                rules=(*book.rules, ARule("your-own.new", wanted.title, "own", wanted.asks,
                                          wanted.level, tuple(wanted.places.split(", ")),
                                          ruled=ruled)))
        elif wanted.act == "pass":
            self.changes(root, wanted.rule, passes=(
                *self.rule(root, wanted.rule).passes, Passed(wanted.path, ruled, wanted.mark)))
        elif wanted.act == "hold":
            self.changes(root, wanted.rule, level=wanted.level, ruled=ruled)
        else:
            self.changes(root, wanted.rule, ruled=ruled, reworded=self.today, **{
                **({"asks": wanted.asks} if wanted.asks else {}),
                **({"places": tuple(wanted.places.split(", "))} if wanted.places else {})})
        return True


@dataclass(frozen=True)
class ADevice:
    """A trusted device."""

    id: str
    name: str
    paired: str = "2026-12-02T08:00:00+00:00"
    seen: float | None = None


@dataclass(frozen=True)
class Allowed:
    """One line that was always allowed from a device."""

    id: str
    rule: str
    device: str = "phone"
    device_name: str = "Ada’s iPhone"
    project: str = "Billing"
    at: str = "2026-12-12T07:00:00+00:00"


class DevicesThere:
    """The trusted devices of a Mac that does not exist: the port ``DeviceDesk``."""

    PAIRING, CODE = "0a1b2c3d4e5f6071", "AVR7YTBRDE"

    def __init__(self, clock) -> None:
        self.clock = clock
        self.known = [ADevice("tablet", "Ada’s iPad"), ADevice("phone", "Ada’s iPhone")]
        self.given: list[Allowed] = []
        self.torn, self.unread, self.address, self.stuck = False, False, True, False
        self.used: dict[str, ADevice] = {}
        self.open: set[str] = set()
        self.nonces: dict[str, tuple[str, float]] = {}

    def devices(self):
        if self.torn:
            raise StateError("devices.json is torn")
        return list(self.known)

    def permissions(self):
        if self.unread:
            raise StateError("phone-rules.json is torn")
        return list(self.given)

    def nonce(self, device):
        nonce = f"nonce-{len(self.nonces) + 1}-{device.id}"
        self.nonces[device.id] = (nonce, self.clock())
        return nonce

    def take_back(self, device, permission, nonce):
        kept, at = self.nonces.pop(device.id, (None, 0.0))
        if kept != nonce or self.clock() - at > 120:
            return "old"
        if self.stuck:
            return "failed"
        found = [one for one in self.given if one.id == permission]
        self.given = [one for one in self.given if one.id != permission]
        return "removed" if found else "gone"

    def trusted_with(self, pairing):
        used = self.used.get(pairing)
        return used if used in self.known else None

    def is_open(self, pairing):
        return pairing in self.open

    def stop(self, pairing):
        self.open.discard(pairing)

    # -- what the commands do ------------------------------------------------------------

    def issues(self, now, request):
        if not self.address:
            return {"written": False, "refused": "this Mac has no address", "signed": None,
                    "blocked": "no-address"}, 1
        self.open.add(self.PAIRING)
        return {"written": True, "refused": None, "signed": request, "id": self.PAIRING,
                "code": self.CODE, "name": None, "expires": now + 300,
                "links": ["https://mac.example.invalid:7341/pair?code=AVR7Y-TBRDE",
                          "https://second.example.invalid/"]}, 0

    def uses_it(self, name="iPad"):
        """The new device types the code."""
        self.open.discard(self.PAIRING)
        self.used[self.PAIRING] = ADevice("new", name, datetime.fromtimestamp(
            self.clock(), UTC).isoformat())
        self.known.append(self.used[self.PAIRING])

    def removes(self, id_):
        if self.stuck or all(one.id != id_ for one in self.known):
            return "", 2
        self.known = [one for one in self.known if one.id != id_]
        return {"written": True}, 0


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
        first = next(iter(roots))
        self.line = OnTheLine(Project(key_of(first), first, 0), roots[first])
        self.book, self.rules, self.phones = Subscribed(), RulesThere(), DevicesThere(self.clock)
        self.under_way: dict[str, int | None] = {}
        #: What stands in for a command; a test may have the real one in its place.
        self.switched = partial(Switched, self.line)
        self.ruled = partial(Ruled, self.rules)
        self.paired = partial(Paired, self.phones)
        patched.setattr(cli, "_project_index", lambda: SimpleNamespace(list=lambda: entries))
        patched.setattr(wiring, "_start", self._start)
        self.signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()),
                                   self.clock)
        self.settings_page = wiring.settings_page(
            screen, registered=lambda: entries, committer=cli.CheckoutCommitter, signing=self.signing,
            audit=self.audit.append, clock=self.clock, door=door, entry_of=self.line.entry_of,
            entries=self.line, alerts=self.book, rules=self.rules, phones=self.phones,
            under_way=lambda key: self.under_way.get(key, 0))
        self.settings_page.ports.runs._sleep = lambda seconds: setattr(
            self.clock, "now", self.clock.now + seconds)

    def _start(self, argv, env):
        made = {"queue": self.switched, "guidelines": self.ruled, "oracle": self.paired}.get(
            argv[4], self.held)
        self.runs.append(made(argv, env, self.clock))
        return self.runs[-1]

    @property
    def billing(self) -> Path:
        return self.roots["Billing"]

    @property
    def website(self) -> Path:
        return self.roots["Website"]

    def ask(self, method, path, /, request=None, device=None, **query):
        endpoint = next(e for e in self.settings_page.routes().endpoints
                        if (e.route.method, e.route.path.removeprefix("/api/v1")) == (method, path))
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id=device or self.device, name="Ada’s iPhone"), query=query,
            request=request,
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

    # -- a task's model and effort, and the alerts of the device ---------------------------

    def stop(self, entry="Q7"):
        return stop_key(self.line.project.key, entry)

    def task(self, entry="Q7"):
        return self.ask("GET", "/settings/task", stop=self.stop(entry))

    def pick(self, model, effort, entry="Q7", **more):
        return self.ask("POST", "/settings/task/plan",
                        taskmodel.TaskModelPlanning(self.stop(entry), model, effort), **more)

    def alerts(self, **more):
        return self.ask("GET", "/alerts", **more)

    def alerts_on(self, endpoint="https://push.example.invalid/1", **more):
        return self.ask("POST", "/alerts", alerts.Subscription(endpoint, "p", "a"), **more)

    def alerts_off(self, endpoint=None, **more):
        return self.ask("POST", "/alerts/off", alerts.AlertsOff(endpoint), **more)

    def alerts_test(self, **more):
        return self.ask("POST", "/alerts/test", **more)

    # -- the house rules ---------------------------------------------------------------------

    def house(self, project="key-billing"):
        return self.ask("GET", "/rulebook", project=project)

    def rule(self, id_="code.sums", project="key-billing"):
        return self.ask("GET", "/rulebook/rule", project=project, id=id_)

    def lines(self, path, id_="code.sums", project="key-billing"):
        return self.ask("GET", "/rulebook/lines", project=project, id=id_, path=path)

    def ruling(self, act, id_="code.sums", project="key-billing", reason="It is old code.",
               device=None, **fields):
        whole = {"rule": id_ if act != "add" else None, "path": None, "mark": None, "level": None,
                 "title": None, "asks": None, "places": None, "reason": reason, **fields}
        return self.ask("POST", "/rulebook/plan",
                        rulebook.RulePlanning(project=project, act=act, **whole), device=device)

    def signed(self, planned, **more):
        """Begin a change, sign it, and look how it ended."""
        self.apply(planned.turn, **more)
        given = self.key.get(unb64url((ask := self.change(planned.turn, **more).ask).challenge))
        self.ask("POST", "/settings/sign", contract.SettingSignature(ask.request, **given), **more)
        return self.change(planned.turn, **more)

    # -- the trusted devices -------------------------------------------------------------------

    def trusted(self, **more):
        return self.ask("GET", "/devices", **more)

    def trust(self, **more):
        return self.ask("POST", "/devices/plan", devices.DevicePlanning("trust", None), **more)

    def remove(self, id_, **more):
        return self.ask("POST", "/devices/plan", devices.DevicePlanning("remove", id_), **more)

    def code(self, turn, **more):
        return self.ask("GET", "/devices/code", turn=turn, **more)

    def stop_code(self, turn, **more):
        return self.ask("POST", "/devices/code/stop", devices.CodeStopping(turn), **more)

    def permission(self, id_, **more):
        return self.ask("GET", "/devices/permission", id=id_, **more)

    def take_back(self, id_, nonce, **more):
        return self.ask("POST", "/devices/permission/remove",
                        devices.PermissionBack(id_, nonce), **more)

# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-044 increment 4, but for its screen: a signing request carries the ways of
its case, and a decline can name the one the user wants instead.

The ways stand beside the plan (D7): what is signed is the same with and without
them. A ruling's command is run for real in the project of ``adr_044_shop`` with
no terminal; :class:`User` answers on the page (``oracle/signing``) while the
command waits (D8). The readings are DEC_ADR_044_I4's.
"""

from __future__ import annotations

import dataclasses
import json
import shlex
from pathlib import Path

import pytest
from adr_044_shop import GATES, NOTE, RULESET
from test_adr_037_signed_rulings import _config, _log, _signer
from test_adr_044_blocked import (  # noqa: F401 - the fixtures
    broken,
    built,
    failed,
    offers,
    shop,
)
from test_adr_044_routes import SHAPES, case
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.core import blocked, routes
from invariant.core.errors import StateError
from invariant.core.routes import choices, lines
from invariant.core.signing import (
    Assertion,
    Confirmation,
    Decline,
    SigningDeclined,
    SigningRefused,
    SigningRequest,
)
from invariant.core.signingstore import signing_home
from invariant.oracle import panel
from invariant.oracle.signing import SigningPage

NOW = 1_764_500_000
RULE = "shop.no-print"
#: What the plan of a ruling on the shape's rule says it is about.
ON = {"rule": "billing.no-leak", "title": "Billing keeps to itself"}
EXCEPT = ("guidelines", "except", RULE, "app/m.py", "--to", "owner", "--reason", "r")
OVERRIDE = ("override", RULE, "--to", "owner", "--reason", "r")


def plan(command: str = "guidelines except", **payload) -> Confirmation:
    return Confirmation(command=command, project="example.org/acme/widgets", files=(),
                        shown=("a line",), question="Record it?", payload=payload)


def carried(way: str | None = "file", shape: str = "the user's rule") -> dict:
    return {"way": way, **choices(SHAPES[shape]).to_dict()}


@pytest.fixture
def desk():
    return signing_home()


def filed(desk, given=None, confirmation: Confirmation | None = None, **over) -> SigningRequest:
    return desk.file(confirmation or plan(), who="Ada", keys=["k"], rp_id=RP_ID, now=NOW,
                     **({"choices": given} if given is not None else {}), **over)


# -- the request: beside the plan, never in it (D7) --------------------------------------------------


class TestWhatIsSigned:
    def test_the_digest_and_the_record_are_the_same_with_and_without(self, desk):
        auth = Authenticator()
        bare, with_ways = filed(desk), filed(desk, carried())
        assert bare.digest == with_ways.digest == plan().digest()
        assert bare.plan == with_ways.plan
        record = with_ways.record(Assertion.from_dict(auth.get(with_ways.challenge())))
        assert "choices" not in json.dumps(record.to_dict())
        assert "offers" not in json.dumps(dict(with_ways.plan))

    def test_the_challenge_does_not_change_with_them(self, desk):
        request = filed(desk, carried())
        raw = request.to_dict()
        del raw["choices"]
        assert SigningRequest.from_dict(raw).challenge() == request.challenge()

    def test_it_is_read_back_as_it_was_filed(self, desk):
        request = filed(desk, carried())
        assert desk.request(request.id).choices == carried()
        assert desk.find(plan().digest(), "Ada").choices["way"] == "file"

    @pytest.mark.parametrize("held", [None, "no mapping", ["x"]])
    def test_a_file_without_them_loads(self, desk, held):
        raw = filed(desk).to_dict()
        assert "choices" not in raw                      # as an older version wrote it
        if held is not None:
            raw["choices"] = held
        assert SigningRequest.from_dict(raw).choices is None

    def test_spending_a_request_keeps_them(self, desk):
        request = filed(desk, carried())
        desk.spend(request, "sr-1")
        assert desk.request(request.id).choices == carried()


# -- which case a command is about ---------------------------------------------------------------------


class TestTheCaseOfACommand:
    FOUND = (choices(SHAPES["not inspected"]),)

    def test_it_is_the_one_of_the_rule_named(self):
        other = choices(case(title="Another", stopped=case().stopped.__class__(
            against=case().stopped.against, rule="billing.other")))
        got = blocked.asked_about([other, choices(case())], "billing.no-leak", "file")
        assert got["way"] == "file" and got["case"]["rule"] == "billing.no-leak"
        assert {**got, "way": None} == {"way": None, **choices(case()).to_dict()}

    def test_a_rule_that_stops_nothing_has_none(self):
        assert blocked.asked_about([choices(case())], "billing.other", "file") is None
        assert blocked.asked_about([], "billing.no-leak", "file") is None

    def test_the_layer_map_is_the_case_of_its_rule(self):
        layered = choices(SHAPES["a layer's rule"])
        assert blocked.asked_about([choices(case()), layered], "layers", "warn")["way"] == "warn"
        assert blocked.asked_about([choices(case())], "layers", "warn") is None

    def test_a_plugin_is_the_case_that_asks_about_it(self):
        found = [choices(SHAPES["a plug-in's rule"])]
        assert blocked.asked_about(found, "acme.billing", "approve")["way"] == "approve"

    def test_a_way_that_is_not_open_is_not_named(self):
        got = blocked.asked_about(self.FOUND, "billing.no-leak", "warn")
        assert got["way"] is None and got["offers"]


# -- asking for another way -----------------------------------------------------------------------------


class TestAskingInstead:
    def test_the_line_names_the_request_that_asked(self):
        route = routes.instead(carried("once"), "file", request="0a1b2c3d4e5f", who="Ada")
        assert (route["id"], route["title"]) == ("file", "Give this file a standing pass")
        typed = shlex.split(route["command"])
        assert typed[typed.index("--reason") + 1] == (
            "asked for on the oracle page, in place of request 0a1b2c3d4e5f")
        assert "<why>" not in route["command"] and typed[typed.index("--to") + 1] == "Ada"

    def test_the_one_asked_is_the_one_to_sign_where_several_could(self):
        route = routes.instead(carried("once", "several signers"), "file", request="0" * 12, who="Bea B")
        typed = shlex.split(route["command"])
        assert typed[typed.index("--to") + 1] == "Bea B"

    def test_a_way_with_two_levels_gives_the_one_its_title_says(self):
        (line,) = routes.instead(carried(), "warn", request="0" * 12, who="Ada")["command"].splitlines()
        assert "--level warn" in line

    def test_every_other_line_of_a_way_is_kept(self):
        two = dataclasses.replace(SHAPES["several places"], signers=("Ada",))
        given = {"way": "once", **choices(two).to_dict()}
        route = routes.instead(given, "file", request="0" * 12, who="Ada")
        assert len(route["command"].splitlines()) == 2

    def test_the_fix_has_no_line(self):
        assert routes.instead(carried(), "fix", request="0" * 12, who="Ada") == {
            "id": "fix", "title": "Fix the cause", "command": None}

    @pytest.mark.parametrize(("given", "way", "why"), [
        (carried(), "baseline", "only at the Mac"),
        (carried(), "force", "only at the Mac"),
        (carried(), "check", "does not offer"),
        (carried(), "nonsense", "does not offer"),
        (carried("file", "a refused pass"), "once", "does not offer"),
        (carried(), "file", "asks for that way already"),
        (None, "file", "no other ways"),
    ])
    def test_what_cannot_be_asked_for_is_refused_with_a_reason(self, desk, given, way, why):
        request = filed(desk, given)
        with pytest.raises(SigningRefused, match=why):
            request.instead(way)
        with pytest.raises(SigningRefused, match=why):
            desk.decline(request.id, "n", at=NOW, way=way)
        assert desk.declined(request.id) is None
        status, body = SigningPage(desk, list, clock=lambda: NOW).decline(
            {"request": request.id, "way": way})
        assert status == 400 and why in body["error"]
        assert desk.declined(request.id) is None

    def test_what_the_agent_reads_next(self):
        assert routes.next_step({"id": "fix", "title": "Fix the cause", "command": None}) == (
            "The user wants it fixed.")
        assert routes.next_step({"id": "once", "title": "Give it a one-time pass", "command": "a b"}) == (
            "The user asks for “Give it a one-time pass” instead. Run: a b")
        assert routes.next_step({"id": "file", "title": "T", "command": "a\nb"}) == (
            "The user asks for “T” instead. Run, one after the other:\n  a\n  b")


class TestTheDecline:
    def test_the_way_is_kept_with_it(self, desk):
        request = filed(desk, carried("once"))
        desk.decline(request.id, "every file", at=NOW + 1, way="file")
        kept = desk.declined(request.id)
        assert (kept.note, kept.route["id"]) == ("every file", "file")
        assert request.id in kept.route["command"]
        assert Decline.from_dict(kept.to_dict()) == kept

    def test_one_without_a_way_is_as_it_was(self):
        assert Decline(3, "x").to_dict() == {"at": 3, "note": "x"}
        assert Decline.from_dict({"at": 3, "route": "odd"}).route is None

    def test_the_refusal_carries_it(self):
        route = {"id": "fix", "title": "Fix the cause", "command": None}
        assert SigningDeclined("0" * 12, None, route).route == route
        assert SigningDeclined("0" * 12).route is None

    def test_the_page_answers_and_audits_it(self, desk):
        audited: list[dict] = []
        page = SigningPage(desk, list, clock=lambda: NOW, audit=audited.append)
        request = filed(desk, carried("once"))
        status, body = page.decline({"request": request.id, "way": "file"})
        assert status == 200 and body["route"] == desk.declined(request.id).route
        assert (audited[0]["event"], audited[0]["way"]) == ("signing-declined", "file")
        plain = filed(desk, carried("once"))
        assert page.decline({"request": plain.id})[1]["route"] is None
        assert audited[1]["way"] is None

    @pytest.mark.parametrize("way", [3, ["file"], ""])
    def test_a_way_that_is_no_id_is_400(self, desk, way):
        request = filed(desk, carried())
        page = SigningPage(desk, list, clock=lambda: NOW)
        assert page.decline({"request": request.id, "way": way})[0] == 400
        assert desk.declined(request.id) is None


# -- the words of what is asked --------------------------------------------------------------------------


class TestTheWords:
    def way(self, desk, given, confirmation=None):
        page = SigningPage(desk, list, clock=lambda: NOW)
        return page.way(filed(desk, given, confirmation))

    def test_they_are_the_ways_own(self, desk):
        got = self.way(desk, carried("once"), plan("override", about=ON))
        once = routes.DEEDS["once"].to_dict()
        assert once.items() <= got.items() and got["name"] == "Billing keeps to itself"
        assert (once["title"], once["does"]) == (
            routes.route("once").title, routes.route("once").does)
        assert got["follows"] == {way["id"]: way for way in carried()["offers"]}["once"]["follows"]

    @pytest.mark.parametrize(("command", "about", "deed", "like"), [
        ("override", {}, "once", "once"),
        ("guidelines except", {"path": "a", "covers": "file"}, "file", "file"),
        ("guidelines except", {"path": "a", "covers": "beneath"}, "under", "file"),
        ("guidelines except", {"path": "a"}, "under", "file"),
        ("guidelines except", {"path": "a", "covers": "file", "fingerprint": "0a1b2c3d4e5f"},
         "line", "line"),
        ("guidelines except", {"path": "a/**", "fingerprint": "0a1b2c3d4e5f"},
         "text-files", "line"),
        ("guidelines except", {"path": "a", "fingerprint": "0a1b2c3d4e5f"}, "text-under", "line"),
        ("guidelines except", {"path": "a/*.py"}, "files", "file"),
        ("guidelines except", {"path": "a/[[]id].py", "covers": "file"}, "file", "file"),
        ("guidelines loosen", {"level": "warn"}, "warn", "warn"),
        ("guidelines loosen", {"level": "off"}, "off", "warn"),
        ("guidelines retire", {}, "retire", "retire"),
    ])
    def test_they_come_from_the_plan_with_and_without_ways(
        self, desk, command, about, deed, like
    ):
        """Whatever the ways say it takes: ``carried`` says a file here."""
        for given in (None, carried(), carried("once")):
            got = self.way(desk, given, plan(command, about={**ON, **about}))
            assert (got["id"], got["like"], got["name"]) == (deed, like, ON["title"])
            assert got["title"] == routes.DEEDS[deed].title
            assert (got["follows"] is None) == (given is None)

    @pytest.mark.parametrize(("command", "about", "deed", "line"), [
        ("guidelines loosen", {"map": "layers", "level": "warn"}, "layers-warn",
         "guidelines loosen layers --level warn"),
        ("guidelines loosen", {"map": "layers", "level": "off"}, "layers-off",
         "guidelines loosen layers --level off"),
        ("guidelines plugins approve", {"plugin": "p", "title": "P"}, "approve",
         "guidelines plugins approve p"),
        ("guidelines plugins essential", {"plugin": "p", "title": "P"}, "essential",
         "guidelines plugins essential p"),
    ])
    def test_what_is_no_rule_is_named_too(self, desk, command, about, deed, line):
        got = self.way(desk, None, plan(command, about=about, reason="it is late"))
        assert (got["id"], got["name"]) == (deed, about.get("title"))
        assert got["line"] == f"invariant {line} --by Ada --reason 'it is late'"

    def test_every_ruling_has_a_deed_and_each_deed_a_way(self):
        assert {deed.like for deed in routes.DEEDS.values()} == {
            "once", "line", "file", "warn", "retire", "approve", "essential"}
        assert all(isinstance(word, str) and word for deed in routes.DEEDS.values()
                   for word in deed.to_dict().values())

    def test_what_follows_is_never_another_rules(self, desk):
        got = self.way(desk, carried("once"), plan("override", about={**ON, "rule": "other"}))
        assert got["follows"] is None

    @pytest.mark.parametrize("payload", [{}, {"about": {}}, {"entry": "severity: warn"}])
    def test_a_plan_that_does_not_say_what_it_is_about_has_none(self, desk, payload):
        assert self.way(desk, carried(), plan("guidelines loosen", **payload)) is None

    @pytest.mark.parametrize("command", ["queue add", "guidelines adopt", "guidelines add"])
    def test_a_command_that_is_no_way_has_none(self, desk, command):
        assert self.way(desk, None, plan(command)) is None

    def test_todays_page_draws_them_and_holds_none_itself(self, desk):
        page = SigningPage(desk, list, clock=lambda: NOW)
        filed(desk, carried("once"), plan("override", about=ON))
        view, ((_when, card),) = panel.signing_view(page.view(None), NOW)
        assert card["title"] == "Give it a one-time pass: “Billing keeps to itself”"
        (shown,) = view["requests"]
        assert shown["screen"]["title"] == f"{card['title']}?"
        assert shown["screen"]["does"] == routes.route("once").does
        assert "choices" not in shown
        assert not set(panel._RULINGS) & {"override", *(
            f"guidelines {verb}" for verb in ("except", "loosen", "retire", "plugins approve",
                                              "plugins essential"))}

    def test_a_read_hands_out_the_ways(self, desk):
        filed(desk, carried("once"), plan("override", about=ON))
        (read,) = SigningPage(desk, list, clock=lambda: NOW).view(None)["requests"]
        assert read["choices"] == carried("once") and read["way"]["id"] == "once"


def test_the_block_reads_the_same_from_the_data():
    found = [choices(shape) for shape in SHAPES.values()]
    assert routes.drawn(json.loads(json.dumps([one.to_dict() for one in found]))) == lines(found)


# -- a ruling's command, for real --------------------------------------------------------------------------


class User:
    """The sleep seam: while a command waits, the user answers its request on
    the page with the next of ``answers``; with none left nobody does."""

    def __init__(self, monkeypatch) -> None:
        self.now, self.answers, self.announced = float(NOW), [], []
        self.auth = Authenticator()
        _config([_signer(self.auth)], wait_minutes=0.1)
        monkeypatch.setattr(cli_main, "_stdin_is_terminal", lambda: False)
        monkeypatch.setattr(cli_main, "_signing_clock", lambda: self.now)
        monkeypatch.setattr(cli_main, "_signing_sleep", self.sleep)
        monkeypatch.setattr(cli_main, "_signing_announce", self.announced.append)

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        if self.answers:
            (request,) = signing_home().open_requests(int(self.now))
            answer = self.answers.pop(0)
            page = SigningPage(signing_home(), lambda: [_signer(self.auth)],
                               clock=lambda: self.now)
            status, body = (
                page.sign({"request": request.id,
                           "assertion": self.auth.get(request.challenge())}, RP_ID)
                if answer == "sign" else page.decline({"request": request.id, **answer}))
            assert status == 200, body

    @property
    def request(self) -> SigningRequest:
        """The newest request that was filed."""
        return self.announced[-1]


@pytest.fixture
def user(shop, monkeypatch) -> User:
    return User(monkeypatch)


def told(shop) -> dict:
    """What ``check`` answers for the one rule that stops the work."""
    return shop.json("check", *GATES)["verdicts"]


def the_choices(shop) -> dict:
    (one,) = [one for verdict in told(shop) for one in verdict.get("choices", ())]
    return one


class TestTheRequestOfACommand:
    @pytest.mark.parametrize(("argv", "way"), [
        (EXCEPT, "file"), (OVERRIDE, "once"),
        (("guidelines", "loosen", RULE, "--level", "warn", "--to", "owner", "--reason", "r"),
         "warn"),
        (("guidelines", "loosen", RULE, "--level", "off", "--to", "owner", "--reason", "r"), None),
        (("guidelines", "retire", RULE, "--to", "owner", "--reason", "r"), "retire"),
    ])
    def test_it_carries_what_check_answers_and_the_way_asked_for(self, shop, user, argv, way):
        broken(shop, "regex")
        assert shop.json(*argv)["refused"] == "not signed yet"
        held = dict(user.request.choices)
        assert held.pop("way") == way
        assert held == the_choices(shop)

    def test_one_line_is_told_from_the_file(self, shop, user):
        typed = offers(broken(shop, "regex"))["line"]["command"]
        assert shop.typed(typed)[0] == 1
        assert user.request.choices["way"] == "line"

    def test_the_layer_map_carries_its_rules_case(self, shop, user):
        broken(shop, "layer")
        shop.run("guidelines", "loosen", "layers", "--level", "warn", "--reason", "r")
        assert user.request.choices["way"] == "warn"
        assert user.request.choices["case"]["rule"] == "layers.inner-depends-inward"

    def test_about_a_rule_that_stops_nothing_it_carries_none(self, shop, user):
        code, text = shop.run(*EXCEPT)
        assert code == 1 and user.request.choices is None
        assert "[fix]" not in text and "waiting for a signature" in text

    def test_a_one_time_pass_names_its_task_in_the_plan(self, shop, user):
        shop.run(*OVERRIDE)
        plan = user.request.plan
        assert plan["payload"]["session"] and (
            f"  session: {plan['payload']['session']}" in plan["shown"])

    def test_the_plan_does_not_know_of_them(self, shop, user):
        broken(shop, "regex")
        shop.run(*EXCEPT)
        assert user.request.digest == Confirmation.from_dict(user.request.plan).digest()
        assert "offers" not in json.dumps(dict(user.request.plan))

    def test_the_terminal_shows_them_as_a_refused_step_does(self, shop, user):
        broken(shop, "regex")
        block = "\n".join(lines_of(shop))
        for _again in range(2):                         # the request filed, and the one found
            text = shop.run(*EXCEPT)[1]
            assert block in text
            assert "This request asks for: Give this file a standing pass [file]" in text
            assert text.index(block) < text.index("waiting for a signature")
        assert len(user.announced) == 1

    def test_run_again_it_judges_nothing_and_keeps_the_ones_it_had(
        self, shop, user, monkeypatch
    ):
        broken(shop, "regex")
        shop.run(*EXCEPT)
        held = signing_home().request(user.request.id).choices
        monkeypatch.setattr(cli_main, "evaluate", lambda *a, **k: pytest.fail("judged again"))
        assert shop.run(*EXCEPT)[0] == 1
        assert signing_home().request(user.request.id).choices == held

    def test_what_cannot_be_judged_holds_no_request_up(self, shop, user, monkeypatch):
        broken(shop, "regex")

        def fails(*args, **kwargs):
            raise StateError("the state cannot be read")

        monkeypatch.setattr(cli_main, "_choices_here", fails)
        code, text = shop.run(*EXCEPT)
        assert code == 1 and user.request.choices is None
        assert "the other ways cannot be shown: the state cannot be read" in text


def lines_of(shop) -> list[str]:
    return routes.drawn([the_choices(shop)])


class TestTheUserAsksForAnotherWay:
    def test_nothing_is_written_and_the_command_answers_with_it(self, shop, user):
        broken(shop, "regex")
        before = (shop.root / RULESET).read_text()
        user.answers = [{"way": "once", "note": "this one time"}]
        answer = shop.json(*EXCEPT)
        assert (answer["written"], answer["refused"], answer["signed"]) == (False, "declined", None)
        route = answer["declined"].pop("route")
        assert answer["declined"] == {"note": "this one time"}
        assert (route["id"], route["title"]) == ("once", "Give it a one-time pass")
        assert route["command"].startswith(f"invariant override {RULE} --to owner ")
        assert answer["request"] in route["command"]
        assert (shop.root / RULESET).read_text() == before and _log(shop.root) == []

    def test_its_line_is_a_new_request_and_so_is_the_way_back(self, shop, user):
        broken(shop, "regex")
        user.answers = [{"way": "once"}, {"way": "file"}, "sign"]
        first = shop.json(*EXCEPT)
        asked = shop.typed(first["declined"]["route"]["command"])
        assert asked[0] == 1
        back = json.loads(asked[1][asked[1].index("{"):asked[1].rindex("}") + 1])
        assert back["declined"]["route"]["id"] == "file"
        code, text = shop.typed(back["declined"]["route"]["command"])
        assert code == 0, text
        ids = [request.id for request in user.announced]
        assert len(set(ids)) == 3 and len({r.digest for r in user.announced}) == 3
        assert [r.choices["way"] for r in user.announced] == ["file", "once", "file"]
        assert ids[1] in (shop.root / RULESET).read_text()       # the reason names who asked
        assert RULE not in shop.stopped() and len(_log(shop.root)) == 1

    def test_the_first_plan_still_answers_declined_with_the_way(self, shop, user):
        broken(shop, "regex")
        user.answers = [{"way": "once"}]
        first = shop.json(*EXCEPT)
        again = shop.json(*EXCEPT)
        assert again["declined"] == first["declined"] and len(user.announced) == 1

    def test_the_text_ends_with_the_next_step(self, shop, user):
        broken(shop, "regex")
        user.answers = [{"way": "once"}, {"way": "fix"}]
        text = shop.run(*EXCEPT)[1]
        assert ("declined on the oracle page. Nothing was written. The user asks for “Give it a "
                f"one-time pass” instead. Run: invariant override {RULE} --to owner") in text
        text = shop.run(*OVERRIDE)[1]
        assert "Nothing was written. The user wants it fixed.\n" in text

    def test_a_plain_decline_has_no_way(self, shop, user):
        broken(shop, "regex")
        user.answers = [{"note": "no"}]
        assert shop.json(*EXCEPT)["declined"] == {"note": "no", "route": None}

    def test_an_inspections_finding_is_told_on_with_its_note(self, shop, user):
        failed(shop)
        shop.run("override", "shop.seams", "--to", "owner", "--reason", "r")
        held = user.request.choices
        assert held["case"]["found"] == NOTE and held["follows"]["permanent"] is True


@pytest.mark.parametrize("name", ["feature-architect", "compliance-reviewer"])
def test_the_agents_take_the_way_named_and_no_other(name):
    source = Path(cli_main.__file__).resolve().parents[1] / "data" / "agents" / f"{name}.md"
    text = " ".join(source.read_text(encoding="utf-8").split())
    step = text[text.index("7. **Declined.**"):]
    for said in ("`declined: {note, route}`", "take it and no other",
                 "run each line of `route.command` exactly as printed",
                 "follow this block again from step 2 and wait"):
        assert said in step

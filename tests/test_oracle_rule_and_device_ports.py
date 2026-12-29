# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""The two desks the house rules and the trusted devices ask (ADR-045 I19B), each held to the
same cases twice: over what the composition root fills it with, and over what the feature's
own tests stand in for it with (``settings_page``). So a stand-in cannot say what the real
one does not. Their shapes are the feature's own, since it may import neither the rules'
engine nor the store of the devices.
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from settings_page import ABook, Allowed, ARule, Clock, DevicesThere, RulesThere
from test_adr_032_user_rules import SRP, no_terminal  # noqa: F401
from test_device_wiring import Mac
from test_domains import git_project
from test_guidelines_commit import billing, phone  # noqa: F401
from test_guidelines_domain import RULESET_REL, write
from test_rule_wiring import NO_PRINT, desk, run, shop, wants  # noqa: F401

from invariant.core.errors import InvariantError
from invariant.core.guidelines import GuidelineException, Ruling
from invariant.oracle import phones, rulebook
from invariant.oracle.contract.rulebook import RulePlanning
from invariant.oracle.devices import Device
from invariant.oracle.phonerules import PhoneRule


def asked(shape) -> set[str]:
    """What a port reads of a value."""
    return {name for name, said in vars(shape).items() if isinstance(said, property)}


# -- the rules of a project ----------------------------------------------------------------


@dataclass
class Rules:
    """A project with one rule an agent judges, which stops the work, and one a program
    checks, which only warns. ``app/m.py`` breaks that one on three lines, two of them alike.
    ``plain`` is a project without any."""

    desk: Any
    root: Path
    plain: Path
    write: Any
    tear: Any


@pytest.fixture
def the_real_rules(shop, desk, phone, capsys, tmp_path) -> Rules:
    write(shop, "app/clean.py", "x = 1\n")
    git_project(tmp_path / "plain")
    return Rules(desk, shop, tmp_path / "plain", lambda draft: run(capsys, draft)[0] == 0,
                 lambda: (shop / RULESET_REL).write_text("version: 9\n"))


@pytest.fixture
def the_tests_rules(tmp_path) -> Rules:
    there, root = RulesThere(), tmp_path / "made-up"
    there.books[root] = ABook((
        ARule(SRP), ARule(NO_PRINT, checked_by="program", level="warn")))
    there.files = {"app/m.py": ("a = float(1)", "x = 1", "  b = float(2)", "a = float(1)"),
                   "app/clean.py": ("x = 1",), "docs/notes.txt": ()}
    return Rules(there, root, tmp_path / "plain", lambda draft: there.writes(draft.digest, "Ada"),
                 lambda: there.books.update({root: InvariantError("torn")}))


@pytest.fixture(params=["the_real_rules", "the_tests_rules"])
def rules(request) -> Rules:
    return request.getfixturevalue(request.param)


class TestARuleDesk:
    def test_a_book_and_none_where_there_is_none(self, rules):
        held = {one.id: one for one in rules.desk.book(rules.root).rules}
        assert (held[SRP].checked_by, held[SRP].level) == ("agent", "blocker")
        assert (held[NO_PRINT].checked_by, held[NO_PRINT].level) == ("program", "warn")
        assert rules.desk.book(rules.plain) is None
        assert rules.desk.draft(rules.plain, wants("remove"), "Ada").refused == "unfit"

    @pytest.mark.parametrize("path, looks", [
        ("app/m.py", True), ("docs/notes.txt", False), ("app/gone.py", None)])
    def test_whether_a_rule_looks_at_a_file(self, rules, path, looks):
        assert rules.desk.looks_at(rules.root, NO_PRINT, path) is looks

    def test_the_lines_that_break_a_rule(self, rules):
        found = rules.desk.breaks(rules.root, NO_PRINT, "app/m.py")
        assert [one.at for one in found] == [1, 3, 4]
        assert all(one.text == one.text.strip() for one in found)
        assert found[0].mark == found[2].mark != found[1].mark
        assert list(rules.desk.breaks(rules.root, NO_PRINT, "app/clean.py")) == []

    def test_a_draft_writes_nothing_and_is_known_again_by_its_digest(self, rules):
        def draft(by="Ada", **more):
            return rules.desk.draft(rules.root, wants("hold", **{"level": "warn", **more}), by)

        first = draft()
        assert first.refused is None and first.lines and first.line.startswith("invariant ")
        assert first.digest in " ".join(first.argv)
        assert draft().digest == first.digest
        assert len({first.digest, draft("Bo").digest, draft(level="off").digest}) == 3
        assert draft(level="blocker").refused == "stands"
        first.before()
        first.after()
        first.after()
        assert draft().digest == first.digest

    def test_what_is_written_is_what_was_drafted(self, rules):
        mark = rules.desk.breaks(rules.root, NO_PRINT, "app/m.py")[0].mark
        for asks in (wants("pass", NO_PRINT, path="app/m.py", mark=mark),
                     wants("hold", level="off")):
            assert rules.write(rules.desk.draft(rules.root, asks, "Ada"))
        held = {one.id: one for one in rules.desk.book(rules.root).rules}
        assert (held[SRP].level, held[SRP].ruled.by) == ("off", "Ada")
        given = held[NO_PRINT].passes[-1]
        assert (given.path, given.fingerprint, given.ruled.by) == ("app/m.py", mark, "Ada")
        # One pass is for each line with that text.
        assert [one.at for one in rules.desk.breaks(rules.root, NO_PRINT, "app/m.py")] == [3]

    def test_rules_that_cannot_be_read_raise_from_every_method(self, rules):
        rules.tear()
        for ask in (lambda: rules.desk.book(rules.root),
                    lambda: rules.desk.looks_at(rules.root, NO_PRINT, "app/m.py"),
                    lambda: rules.desk.looks_at(rules.root, NO_PRINT, "app/gone.py"),
                    lambda: rules.desk.breaks(rules.root, NO_PRINT, "app/m.py"),
                    lambda: rules.desk.draft(rules.root, wants("remove"), "Ada")):
            with pytest.raises(InvariantError):
                ask()


# -- the trusted devices of a Mac ------------------------------------------------------------


@dataclass
class Trusted:
    """A Mac with one trusted device, ``phone``."""

    desk: Any
    phone: Any
    #: Allow a line from it, let seconds pass, let nothing be taken out.
    allows: Any
    wait: Any
    sticks: Any
    #: Make a code, let a device use it, take that out again.
    issue: Any
    use: Any
    revoke: Any
    tear: Any


@pytest.fixture
def the_real_devices(tmp_path) -> Trusted:
    mac, codes = Mac(tmp_path), {}

    def issue():
        made = mac.store.issue()
        codes[made.id] = made.code
        return made.id

    def tear():
        for name in ("devices", "phone-rules"):
            (tmp_path / "web" / f"{name}.json").write_text("{", encoding="utf-8")

    return Trusted(
        mac.desk, mac.phone, mac.allows, lambda seconds: setattr(mac, "now", mac.now + seconds),
        lambda: setattr(mac, "answer", ("busy", "locked")), issue,
        lambda pairing: mac.store.redeem(codes[pairing])[0],
        lambda device: mac.store.revoke(device.id), tear)


@pytest.fixture
def the_tests_devices() -> Trusted:
    clock = Clock()
    there = DevicesThere(clock)
    there.known = there.known[1:]

    def allows(rule="Bash(make test)"):
        there.given.append(Allowed(f"p{len(there.given)}", rule))
        return there.given[-1]

    def issue():
        return there.issues(clock(), "r")[0]["id"]

    def use(_pairing):
        there.uses_it()
        return there.known[-1]

    def tear():
        there.torn = there.unread = True

    return Trusted(
        there, there.known[0], allows, lambda seconds: setattr(clock, "now", clock.now + seconds),
        lambda: setattr(there, "stuck", True), issue, use,
        lambda device: there.removes(device.id), tear)


@pytest.fixture(params=["the_real_devices", "the_tests_devices"])
def mac(request) -> Trusted:
    return request.getfixturevalue(request.param)


class TestADeviceDesk:
    def test_the_devices_and_the_permissions_in_their_order(self, mac):
        first, second = mac.allows("a"), mac.allows("b")
        assert list(mac.desk.devices()) == [mac.phone]
        assert list(mac.desk.permissions()) == [first, second]

    def test_a_permission_is_taken_back_once_by_its_number(self, mac):
        kept = mac.allows()
        nonce = mac.desk.nonce(mac.phone)
        assert mac.desk.take_back(mac.phone, kept.id, nonce) == "removed"
        assert list(mac.desk.permissions()) == []
        assert mac.desk.take_back(mac.phone, kept.id, nonce) == "old"
        assert mac.desk.take_back(mac.phone, kept.id, mac.desk.nonce(mac.phone)) == "gone"

    def test_a_number_ends_with_a_newer_one_and_after_two_minutes(self, mac):
        kept, older = mac.allows(), mac.desk.nonce(mac.phone)
        mac.desk.nonce(mac.phone)
        assert mac.desk.take_back(mac.phone, kept.id, older) == "old"
        late = mac.desk.nonce(mac.phone)
        mac.wait(121)
        assert mac.desk.take_back(mac.phone, kept.id, late) == "old"
        assert list(mac.desk.permissions()) == [kept]

    def test_one_that_cannot_be_taken_out_stays(self, mac):
        kept = mac.allows()
        mac.sticks()
        assert mac.desk.take_back(mac.phone, kept.id, mac.desk.nonce(mac.phone)) == "failed"
        assert list(mac.desk.permissions()) == [kept]

    def test_a_code_until_it_is_used_or_ended(self, mac):
        pairing = mac.issue()
        assert mac.desk.is_open(pairing) and mac.desk.trusted_with(pairing) is None
        device = mac.use(pairing)
        assert mac.desk.trusted_with(pairing) == device and not mac.desk.is_open(pairing)
        mac.revoke(device)
        assert mac.desk.trusted_with(pairing) is None

    def test_a_code_that_is_stopped_twice(self, mac):
        pairing = mac.issue()
        mac.desk.stop(pairing)
        mac.desk.stop(pairing)
        assert not mac.desk.is_open(pairing) and mac.desk.trusted_with(pairing) is None

    def test_what_cannot_be_read_raises(self, mac):
        mac.allows()
        mac.tear()
        for ask in (mac.desk.devices, mac.desk.permissions):
            with pytest.raises(InvariantError):
                ask()


# -- their shapes ----------------------------------------------------------------------------


@pytest.mark.parametrize("shape, value", [
    (rulebook.RuleWord, Ruling("Ada", "2026-12-01", "Old code.")),
    (rulebook.Pass, GuidelineException("src/old.py", "Old code.")),
    (phones.KnownDevice, Device("d1", "iPhone", "2026-12-01T08:00:00+00:00")),
    (phones.Permission, PhoneRule("r1", "d1", "iPhone", "Billing", "s-1", "h", "Bash(ls)", "f",
                                  "2026-12-01T08:00:00+00:00")),
])
def test_what_the_host_keeps_is_what_is_read(shape, value):
    assert asked(shape) and all(hasattr(value, name) for name in asked(shape))


def test_a_desk_has_what_its_one_module_asks_and_no_more():
    def methods(port):
        return {name for name, said in vars(port).items()
                if inspect.isfunction(said) and not name.startswith("_")}
    assert methods(rulebook.RuleDesk) == {"expects", "book", "looks_at", "breaks", "draft"}
    assert methods(phones.DeviceDesk) == {
        "devices", "permissions", "nonce", "take_back", "trusted_with", "is_open", "stop"}


def test_a_draft_is_made_from_what_the_app_sends():
    asks = inspect.signature(rulebook.RuleDesk.draft).parameters
    assert list(asks) == ["self", "root", "wanted", "by"]
    assert asks["wanted"].annotation in (RulePlanning, "RulePlanning")


def test_every_reason_for_no_draft_is_one_the_feature_has_words_for():
    assert {"stands", "unfit", "private", "unwritable", "unsaved", "under-way", "unanswered",
            "held", "pages", "unmade"} == set(rulebook.NO_DRAFT)

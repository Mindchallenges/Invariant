"""What the app's trusted devices ask of this Mac (ADR-045 I19B): ``cli/device_wiring``, over
a store and a list of a temporary home, and a host's settings that are a dictionary."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from invariant.cli import main as cli
from invariant.cli.device_wiring import PairedDevices
from invariant.core.errors import InvariantError
from invariant.oracle.devices import DeviceStore
from invariant.oracle.phonerules import PhoneRuleDesk, PhoneRules
from invariant.oracle.phones import DeviceDesk, TakenBack


class Mac:
    def __init__(self, home) -> None:
        self.now = 1000.0
        self.answer = ("removed", "")
        self.asked, self.audit = [], []
        self.store = DeviceStore(home, clock=lambda: self.now)
        self.book = PhoneRules(home, clock=lambda: self.now)
        self.desk: DeviceDesk = PairedDevices(self.store, self.rules())
        self.phone = self.store.redeem(self.store.issue("Ada's iPhone").code)[0]

    def rules(self) -> PhoneRuleDesk:
        def takes_out(settings, rule):
            self.asked.append((settings, rule))
            return self.answer

        return PhoneRuleDesk(self.book, takes_out, self.audit.append, timer=lambda: self.now)

    def allows(self, rule="Bash(make test)"):
        return self.book.add({"device": self.phone.id, "device_name": self.phone.name,
                              "project": "Billing", "rule": rule, "settings": "s.json"})


@pytest.fixture
def mac(tmp_path):
    return Mac(tmp_path)


def test_the_devices_and_the_permissions_as_they_are_kept(mac):
    first, second = mac.allows("a"), mac.allows("b")
    assert mac.desk.devices() == [mac.phone]
    assert mac.desk.permissions() == [first, second]


@pytest.mark.parametrize("answer, says, stays", [
    (("removed", ""), "removed", False), (("gone", ""), "gone", False),
    (("busy", "locked"), "failed", True)])
def test_a_permission_is_taken_back_once(mac, answer, says, stays):
    mac.answer, kept = answer, mac.allows()
    nonce = mac.desk.nonce(mac.phone)
    assert mac.desk.take_back(mac.phone, kept.id, nonce) == says
    assert mac.asked == [("s.json", "Bash(make test)")]
    assert bool(mac.desk.permissions()) == stays
    assert mac.desk.take_back(mac.phone, kept.id, nonce) == "old"
    assert "make test" not in str(mac.audit) and len(mac.asked) == 1


def test_one_that_is_not_there(mac):
    assert mac.desk.take_back(mac.phone, "gone", mac.desk.nonce(mac.phone)) == "gone"
    assert mac.asked == []


def test_a_number_is_good_for_two_minutes_and_a_newer_one_ends_it(mac):
    kept, older = mac.allows(), mac.desk.nonce(mac.phone)
    newer = mac.desk.nonce(mac.phone)
    assert mac.desk.take_back(mac.phone, kept.id, older) == "old"
    newer = mac.desk.nonce(mac.phone)
    mac.now += 121
    assert mac.desk.take_back(mac.phone, kept.id, newer) == "old"
    assert mac.asked == []


def test_todays_page_and_the_app_do_not_end_each_others(mac):
    kept, todays = mac.allows(), mac.rules()
    nonce = mac.desk.nonce(mac.phone)
    todays.listing(mac.phone)
    assert mac.desk.take_back(mac.phone, kept.id, nonce) == "removed"


def test_how_a_code_stands(mac):
    pairing = mac.store.issue()
    assert mac.desk.is_open(pairing.id) and mac.desk.trusted_with(pairing.id) is None
    device = mac.store.redeem(pairing.code)[0]
    assert mac.desk.trusted_with(pairing.id) == device and not mac.desk.is_open(pairing.id)
    other = mac.store.issue()
    mac.desk.stop(other.id)
    assert not mac.desk.is_open(other.id)


@pytest.mark.parametrize("name", ["devices", "phone-rules"])
def test_what_cannot_be_read_raises(mac, tmp_path, name):
    mac.allows()
    (tmp_path / "web" / f"{name}.json").write_text("{", encoding="utf-8")
    with pytest.raises(InvariantError):
        mac.desk.devices() if name == "devices" else mac.desk.permissions()


def test_every_answer_is_one_the_feature_has_words_for():
    assert set(TakenBack.__args__) == {"removed", "gone", "old", "failed"}


class TestUnderWay:
    """How many tasks are under way in a project, for ruling 44's warning."""

    @staticmethod
    def counted(project):
        reader = SimpleNamespace(read=lambda: SimpleNamespace(
            project=lambda key: project if key == "k" else None))
        return cli._tasks_under_way(reader)

    def session(self, landed=False, left=False):
        return SimpleNamespace(landed=landed, left=left)

    def test_those_that_have_landed_or_were_left_are_none(self):
        project = SimpleNamespace(unread=None, sessions=(
            self.session(), self.session(landed=True), self.session(left=True), self.session()))
        assert self.counted(project)("k") == 2

    def test_nobody_can_tell_of_one_that_is_gone_or_cannot_be_read(self):
        assert self.counted(SimpleNamespace(unread="broken", sessions=()))("k") is None
        assert self.counted(SimpleNamespace(unread=None, sessions=()))("gone") is None

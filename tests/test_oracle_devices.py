"""What a paired device is known to hold (ADR-045 I13): the ids of the passkeys it
made or signed with, kept in the store that has its token's hash; and what it goes by,
which code it used and when it was last here (I19B)."""

from __future__ import annotations

import json

import pytest

from invariant.core.errors import StateError
from invariant.oracle.devices import (
    DEVICES_FILE,
    SEEN_EVERY,
    DeviceStore,
    HeldKey,
    PairingError,
)


@pytest.fixture
def store(tmp_path):
    return DeviceStore(tmp_path, clock=lambda: 1_764_500_000.0)


def paired(store, name="iPhone") -> str:
    return store.redeem(store.issue(name).code)[0].id


def test_a_device_that_made_none_holds_none(store):
    paired(store)
    assert [d.keys for d in store.devices()] == [()]


def test_a_key_it_made_has_never_signed_and_one_it_signed_with_says_when(store):
    phone, pad = paired(store), paired(store, "iPad")
    store.keep_key(phone, "key-a", None)
    store.keep_key(phone, "key-b", 50.0)
    store.keep_key(phone, "key-b", 90.0)
    store.keep_key(pad, "key-b", 70.0)
    held = {d.id: d.keys for d in store.devices()}
    assert held == {phone: (HeldKey("key-a", None), HeldKey("key-b", 90.0)),
                    pad: (HeldKey("key-b", 70.0),)}


def test_making_one_again_does_not_forget_that_it_signed(store):
    phone = paired(store)
    store.keep_key(phone, "key-a", 50.0)
    store.keep_key(phone, "key-a", None)
    assert store.devices()[0].keys == (HeldKey("key-a", 50.0),)


def test_an_unknown_device_is_nothing_to_keep_it_with(store):
    phone = paired(store)
    store.keep_key("gone", "key-a", 50.0)
    assert [(d.id, d.keys) for d in store.devices()] == [(phone, ())]


def test_the_keys_go_with_the_device_and_its_token_stays_good(store, tmp_path):
    device, token = store.redeem(store.issue("iPhone").code)
    store.keep_key(device.id, "key-a", 50.0)
    assert store.verify(token).id == device.id
    assert "key-a" not in json.dumps(device.to_dict())
    store.revoke(device.id)
    assert "key-a" not in (tmp_path / DEVICES_FILE).read_text()


@pytest.mark.parametrize("kept", ["text", ["key-a"], {"key-a": "soon"}, {"key-a": True}])
def test_what_an_older_or_a_broken_file_says_of_them_lets_nobody_out(store, tmp_path, kept):
    paired(store)
    path = tmp_path / DEVICES_FILE
    document = json.loads(path.read_text())
    document["devices"][0]["keys"] = kept
    path.write_text(json.dumps(document))
    (device,) = store.devices()
    assert all(one.used is None for one in device.keys)


# -- what it goes by, which code it used, when it was last here (ADR-045 I19B) --------------

IPHONE = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 "
          "(KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1")
MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15"


@pytest.mark.parametrize("agent, name", [
    (IPHONE, "iPhone"),
    ("Mozilla/5.0 (iPad; CPU OS 17_0 like Mac OS X) AppleWebKit/605.1.15", "iPad"),
    (MAC, "Mac"),
    ("Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36", "Android device"),
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36", "Windows computer"),
    ("Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0", "Linux computer"),
    ("curl/8.7.1", "Device"), ("", "Device"),
])
def test_a_device_goes_by_what_its_browser_says_it_is(store, agent, name):
    pairing = store.issue()
    assert pairing.name is None
    assert store.redeem(pairing.code, agent)[0].name == name


def test_a_second_one_has_a_number_and_a_given_name_stays_as_it_is(store):
    def next_one(name=None):
        return store.redeem(store.issue(name).code, IPHONE)[0]

    first, second = next_one(), next_one()
    assert (first.name, second.name) == ("iPhone", "iPhone 2")
    assert next_one("Ada's iPhone").name == next_one("Ada's iPhone").name == "Ada's iPhone"
    store.revoke(second.id)
    assert [next_one().name, next_one().name] == ["iPhone 2", "iPhone 3"]


def test_a_code_is_known_by_an_id_that_is_not_it(store, tmp_path):
    pairing = store.issue()
    assert store.is_open(pairing.id) and store.trusted_with(pairing.id) is None
    assert pairing.code not in pairing.id and pairing.id != store.issue().id
    device = store.redeem(pairing.code, MAC)[0]
    assert device.pairing == pairing.id
    assert store.trusted_with(pairing.id) == device and not store.is_open(pairing.id)
    store.revoke(device.id)
    assert store.trusted_with(pairing.id) is None
    assert pairing.code not in (tmp_path / DEVICES_FILE).read_text()


def test_a_code_is_ended_and_no_other_with_it(store):
    one, other = store.issue(), store.issue()
    store.stop(one.id)
    store.stop(one.id)  # over already, which is no mistake
    assert (store.is_open(one.id), store.is_open(other.id)) == (False, True)
    with pytest.raises(PairingError):
        store.redeem(one.code)
    assert store.redeem(other.code)[0].pairing == other.id


def test_a_code_that_ran_out_is_not_open(tmp_path):
    now = [100.0]
    store = DeviceStore(tmp_path, clock=lambda: now[0])
    pairing = store.issue(ttl=300)
    now[0] += 301
    assert not store.is_open(pairing.id)


def test_a_code_from_before_has_no_id_and_is_nobodys(store, tmp_path):
    pairing = store.issue("phone")
    path = tmp_path / DEVICES_FILE
    document = json.loads(path.read_text())
    del document["pairings"][0]["id"]
    path.write_text(json.dumps(document))
    assert not store.is_open("") and store.trusted_with("") is None
    assert store.redeem(pairing.code)[0].pairing is None
    assert store.trusted_with("") is None


def test_asking_after_a_code_makes_no_file(store, tmp_path):
    store.stop("gone")
    assert not store.is_open("gone") and list(tmp_path.iterdir()) == []


class TestLastHere:
    @pytest.fixture
    def now(self):
        return [1000.0]

    @pytest.fixture
    def store(self, tmp_path, now):
        return DeviceStore(tmp_path, clock=lambda: now[0])

    def test_it_is_noted_every_ten_minutes_at_most(self, store, now):
        device = store.redeem(store.issue().code, IPHONE)[0]
        assert device.seen is None and store.devices()[0].seen is None
        for at, noted in ((1000.0, 1000.0), (1599.0, 1000.0), (1600.0, 1600.0)):
            now[0] = at
            store.here(store.devices()[0])
            assert store.devices()[0].seen == noted
        assert store.devices()[0].to_dict()["seen"] == 1600.0

    def test_a_device_that_was_removed_meanwhile_stays_removed(self, store):
        device = store.redeem(store.issue().code)[0]
        store.revoke(device.id)
        store.here(device)
        assert store.devices() == []

    def test_a_store_that_cannot_be_written_costs_nothing_and_is_not_asked_each_time(
            self, store, now, monkeypatch):
        device = store.redeem(store.issue().code)[0]
        asked = []

        def broken():
            asked.append(now[0])
            raise StateError("no room")

        monkeypatch.setattr(store, "_locked", broken)
        store.here(device)
        store.here(device)
        now[0] += SEEN_EVERY
        store.here(device)
        assert asked == [1000.0, 1000.0 + SEEN_EVERY]

    @pytest.mark.parametrize("kept", ["soon", True, None, [1]])
    def test_what_a_broken_file_says_of_it_lets_nobody_out(self, store, tmp_path, kept):
        token = store.redeem(store.issue().code)[1]
        path = tmp_path / DEVICES_FILE
        document = json.loads(path.read_text())
        document["devices"][0]["seen"] = kept
        path.write_text(json.dumps(document))
        assert store.verify(token).seen is None

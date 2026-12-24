"""What a paired device is known to hold (ADR-045 I13): the ids of the passkeys it
made or signed with, kept in the store that has its token's hash."""

from __future__ import annotations

import json

import pytest

from invariant.oracle.devices import DEVICES_FILE, DeviceStore, HeldKey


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

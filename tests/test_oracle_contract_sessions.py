"""The contract of a conversation (ADR-045 I15): its routes, whose they are, and
what a message may be about."""

from __future__ import annotations

import pytest

from invariant.oracle.contract import FEATURES, sessions
from invariant.oracle.contract.check import Mismatch
from invariant.oracle.contract.core import document, read


def test_its_routes_belong_to_the_feature_of_tasks_and_conversations():
    shown = document(sessions.FEATURE)
    assert sessions.FEATURE in FEATURES and shown["x-owner"] == "oracle-sessions"
    assert [(r["method"], r["path"].removeprefix("/api/v1")) for r in shown["x-routes"]] == [
        ("GET", "/task"), ("GET", "/conversation"), ("GET", "/conversation/earlier"),
        ("POST", "/conversation/send"), ("POST", "/conversation/stop"),
        ("POST", "/conversation/answer"), ("GET", "/conversation/choice"),
        ("POST", "/conversation/choice"), ("POST", "/conversation/undo"),
        ("GET", "/leftovers"), ("GET", "/conversation/new"),
        ("POST", "/conversation/new/plan"), ("POST", "/conversation/new/open"),
        ("GET", "/conversation/new/opened"), ("POST", "/conversation/new/sign"),
        ("POST", "/conversation/new/decline")]


@pytest.mark.parametrize("about", [
    {"rule": "r", "way": "w", "note": None}, {"rule": None, "way": None, "note": "n"}])
def test_a_message_is_about_a_rule_with_its_way_or_a_note(about):
    assert read(sessions.About, about) == sessions.About(**about)


@pytest.mark.parametrize("about", [
    {"rule": "r", "way": None, "note": None}, {"rule": "r", "way": "w", "note": "n"},
    {"rule": None, "way": None, "note": None}, {"rule": None, "way": "w", "note": "n"}])
def test_and_about_nothing_else(about):
    with pytest.raises((ValueError, Mismatch)):
        read(sessions.About, about)

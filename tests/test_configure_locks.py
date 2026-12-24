"""ADR-045 increment 17: `configure` asks once for all that is locked."""

from __future__ import annotations

import json

import pytest
import yaml
from settings_projects import make, text_of

from invariant.cli import main as cli
from invariant.core.home import user_config_path
from invariant.core.manifest import Manifest


@pytest.fixture
def billing(tmp_path, monkeypatch):
    # A file without comments, which the questionnaire's writers rewrite.
    root = make(tmp_path / "billing", "Billing",
                "version: 1\nproject:\n  name: Billing\nsession:\n  push: false\n")
    monkeypatch.chdir(root)
    return root


class Person:
    """Answers each question with the first of ``said`` it holds, else the default."""

    def __init__(self, **said) -> None:
        self.said, self.heard, self.asked = said, [], []

    def say(self, text):
        self.heard.append(text)

    def choose(self, question, options, default):
        self.asked.append(question)
        return next((v for k, v in self.said.items() if k in question), default)

    def ask(self, question, default=""):
        return self.choose(question, (), default)


def configure(monkeypatch, *args, person=None):
    monkeypatch.setattr(cli, "_configure_prompter", lambda args: person)
    return cli.main(["configure", *args])


def test_what_is_locked_is_asked_once_with_its_warning(billing, monkeypatch):
    ada = Person(loosen="yes", Who="Ada", Why="A try.")
    assert configure(monkeypatch, "session", "--level", "repo", "--set", "session.push=true",
                     "--set", "session.plan_stale_days=9", "--set", "enforcement.profile=loose",
                     person=ada) == 0
    assert sum("loosen" in question for question in ada.asked) == 1
    assert "!! WARNING: Work leaves this Mac before you have seen it." in ada.heard
    held = Manifest.locate(billing)
    rulings = held.data["enforcement"]["rulings"]
    assert set(rulings) == {"profile", "setting.session.push", "setting.session.plan_stale_days"}
    assert rulings["setting.session.push"]["value"] is True and not held.unruled


def test_no_writes_nothing(billing, monkeypatch, capsys):
    before = text_of(billing)
    assert configure(monkeypatch, "session", "--level", "repo", "--set", "session.push=true",
                     person=Person()) != 0
    assert text_of(billing) == before and "you said no" in capsys.readouterr().err


def test_who_and_why_must_be_said(billing, monkeypatch, capsys):
    assert configure(monkeypatch, "session", "--level", "repo", "--set", "session.push=true",
                     person=Person(loosen="yes")) != 0
    assert "who allows it" in capsys.readouterr().err


def test_nobody_to_ask_names_the_command(billing, monkeypatch, capsys):
    before = text_of(billing)
    assert configure(monkeypatch, "session", "--set", "session.push=true") != 0
    assert "invariant config set session.push <value> --to <signer>" in capsys.readouterr().err
    assert text_of(billing) == before


def test_what_is_free_or_tighter_asks_nobody(billing, monkeypatch):
    assert configure(monkeypatch, "session", "--set", "session.plan_stale_days=3") == 0
    assert Manifest.locate(billing).get("session.plan_stale_days") == 3


def test_a_default_of_the_users_own_is_accepted(billing, monkeypatch):
    ada = Person(loosen="yes", Who="Ada", Why="A try.")
    assert configure(monkeypatch, "session", "--level", "user", "--set",
                     "session.plan_stale_days=30", person=ada) == 0
    path = user_config_path()
    assert yaml.safe_load(path.read_text())["defaults"]["session"]["plan_stale_days"] == 30
    kept = json.loads((path.parent / "accepted.json").read_text())["accepted"]
    assert kept["session.plan_stale_days"]["by"] == "Ada"
    assert "rulings" not in text_of(billing)

"""What the web agent would reach on this Mac, replaced for the tests that start it
(ADR-045): the documents' builds and the speech program.

Kept beside the tests and not in ``conftest.py``, because only these need it. A test
file that runs ``oracle web`` or ``oracle speech`` imports both names, which puts
them round each of its tests.
"""

from __future__ import annotations

import pytest


@pytest.fixture(name="oracle_builds", autouse=True)
def builds_seam(monkeypatch):
    """No test runs git or Sphinx on a thread of its own (ADR-045 I20).

    ``oracle web`` builds every registered project's documents while it
    serves, through one seam, ``_oracle_builds``. What it makes is real here
    but for its thread: a start and a close are recorded, and a test that
    wants a build calls ``step`` itself, over programs of its own.
    """
    from invariant.cli import main as cli_main

    made: list = []

    def build(index, reader):
        builds = cli_main._real_oracle_builds(index, reader)
        builds.told = []
        builds.start = lambda *every: builds.told.append("start")
        builds.close = lambda: builds.told.append("close")
        made.append(builds)
        return builds

    monkeypatch.setattr("invariant.cli.main._oracle_builds", build)
    return made


class InertSpeech:
    """Speaking as a Mac without it has it: no program, no model, no network."""

    def program_path(self):
        return None

    def model_path(self):
        return None

    def status(self) -> dict:
        return {"program": None, "model": None, "path": None, "ready": False}

    def status_text(self) -> str:
        return "Speaking is not installed: the program and a model missing."

    def install(self, name, prompter) -> str:
        return f"asked for {name}, {'at a terminal' if prompter else 'by nobody'}"

    def remove(self, prompter) -> str:
        return "removed"


@pytest.fixture(name="oracle_speech", autouse=True)
def speech_seam(monkeypatch):
    """No test finds the developer's own speech program, or fetches one (ADR-045
    I11): the web agent and ``oracle speech`` reach it through one seam."""
    speech = InertSpeech()
    monkeypatch.setattr("invariant.cli.main._oracle_speech", lambda: speech)
    return speech

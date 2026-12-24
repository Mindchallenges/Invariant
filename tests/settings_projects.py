"""Made-up projects whose settings are changed for real, in their own folders."""

from __future__ import annotations

import subprocess
from pathlib import Path

from invariant.cli.main import CheckoutCommitter
from invariant.cli.setting_facts import setting_facts
from invariant.core.home import HOME_ENV, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.domains.macsettings import MacSettings
from invariant.domains.settingplaces import MacPlace, ProjectPlace
from invariant.domains.settings import Granted

TEXT = """\
# What this project says.
version: 1
project: {name: %s}

methodology:
  gates:
    coverage_min: 85   # agreed with everybody
session:
  push: false
"""


def git(root: Path, *args: str) -> str:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                          check=True)
    return done.stdout.strip()


def make(root: Path, name: str, text: str = TEXT) -> Path:
    """A project with its settings file kept in its history."""
    path = root / MANIFEST_RELPATH
    path.parent.mkdir(parents=True)
    path.write_text(text % name if "%s" in text else text, encoding="utf-8", newline="")
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "start")
    return root


def env() -> dict[str, str]:
    return {HOME_ENV: str(user_config_path().parent)}


def place(root: Path, **more) -> ProjectPlace:
    return ProjectPlace(Manifest.locate(root, env=env()), setting_facts, CheckoutCommitter, **more)


def mac(**more) -> MacPlace:
    return MacPlace(setting_facts, env(), MacSettings(setting_facts, env()), **more)


def text_of(root: Path) -> str:
    return (root / MANIFEST_RELPATH).read_bytes().decode("utf-8")


class Yes:
    """A person who says yes, and what they were asked."""

    def __init__(self, before=None) -> None:
        self.asked, self.before = [], before

    def ask(self, plan, ready):
        self.asked.append(plan)
        if self.before is not None:
            self.before()
        why = ready()
        if why is not None:
            from invariant.domains.settings import NotAllowed

            raise NotAllowed(why, "held")
        return Granted("Ada", "2026-01-02", "We talked about it.")

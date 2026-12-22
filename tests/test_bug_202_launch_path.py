"""BUG_202, the launch path: no user id and no word in it (DEC_ADR_042_D12).

Files only: no process is started, listed or signalled. Every folder is the
test's own, the old launch folder beside today's included.
"""

from __future__ import annotations

import os
import re
import stat
import time
from pathlib import Path

import pytest

from invariant.core.errors import InvariantError
from invariant.hosts import claude_code_launch as launch

#: Read at import, ahead of any fixture that points it elsewhere.
REAL_LAUNCH_DIR = launch.launch_dir

#: What people end processes by, and what the path used to say.
WORDS = ("invariant", "handoff", "claude", "launch", "node", "python", "bash", "sh", "zsh",
         "tmux", "cat", "tail", "vite", "npm", "php", "gh", "ssh", ".sh", "-", "_")


@pytest.fixture
def temp(monkeypatch, tmp_path):
    """A temporary root of the test's own, with the real ``launch_dir`` over it."""
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    monkeypatch.setattr(launch, "launch_dir", REAL_LAUNCH_DIR)
    return tmp_path


def plan(**kwargs):
    return launch.plan_launch("/opt/bin/claude", "demo", "next: x", "/work/demo", **kwargs)


def aged(path: Path, by: float = launch.LAUNCH_FILE_TTL_SECONDS + 60) -> Path:
    path.parent.mkdir(exist_ok=True)
    path.write_text("x", encoding="utf-8")
    when = time.time() - by
    os.utime(path, (when, when))
    return path


def former(temp: Path) -> Path:
    return temp / f"invariant-handoff-{os.getuid()}"


class TestTheNames:
    def test_the_real_folder_and_file_hold_no_digit_and_no_word(self, temp):
        path = Path(plan().launch_file)
        assert path.parent == REAL_LAUNCH_DIR() and path.parent.parent == temp
        for name in (path.parent.name, path.name):
            assert not re.search(r"\d", name), "a name with a digit can hold a user id"
            assert not [word for word in WORDS if word in name.lower()], name

    @pytest.mark.parametrize("uid", [0, 1, 20, 501, 502, 1000, 65534, 4294967294])
    def test_no_users_folder_can_hold_a_user_id(self, uid):
        assert re.fullmatch(r"[A-Z]{16}", launch.user_folder(uid))

    def test_each_user_has_one_folder_and_no_two_share_it(self):
        assert launch.user_folder(501) == launch.user_folder(501)
        assert len({launch.user_folder(uid) for uid in range(5000)}) == 5000

    def test_the_preview_is_as_long_as_the_staged_path_and_is_never_one(self, temp):
        preview, staged = plan(stage=False), plan()
        assert len(preview.launch_file) == len(staged.launch_file)
        assert Path(preview.launch_file).name == "XXXXXXXX"
        assert "X" not in Path(staged.launch_file).name

    def test_each_launch_has_a_file_of_its_own(self, temp):
        assert len({plan().launch_file for _ in range(20)}) == 20


class TestTheFile:
    def test_folder_and_file_are_the_users_alone(self, temp):
        path = Path(plan().launch_file)
        assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
        assert stat.S_IMODE(path.stat().st_mode) == 0o600

    def test_a_taken_name_is_drawn_again_and_never_written_through(self, temp, monkeypatch):
        folder = REAL_LAUNCH_DIR()
        folder.mkdir()
        elsewhere = temp / "elsewhere"
        (folder / "BBBBBBBB").symlink_to(elsewhere)
        drawn = iter(["BBBBBBBB", "CCCCCCCC"])
        monkeypatch.setattr(launch, "_file_name", lambda: next(drawn))
        assert Path(plan().launch_file).name == "CCCCCCCC"
        assert not elsewhere.exists()

    def test_names_that_are_all_taken_refuse_the_launch(self, temp, monkeypatch):
        folder = REAL_LAUNCH_DIR()
        folder.mkdir()
        (folder / "BBBBBBBB").write_text("mine", encoding="utf-8")
        monkeypatch.setattr(launch, "_file_name", lambda: "BBBBBBBB")
        with pytest.raises(InvariantError, match="no free name"):
            plan()
        assert (folder / "BBBBBBBB").read_text(encoding="utf-8") == "mine"


class TestTheSweep:
    def test_an_old_launch_folder_is_swept_by_the_same_age(self, temp):
        old = aged(former(temp) / "handoff-7mwb9ahv.sh")
        young = aged(former(temp) / "handoff-471gh8sp.sh", by=60)
        other = aged(former(temp) / "keep.txt")
        plan()
        assert not old.exists()
        assert young.exists() and other.exists()

    def test_a_missing_old_folder_is_not_made(self, temp):
        plan()
        assert not former(temp).exists()

    def test_a_preview_sweeps_nothing(self, temp):
        old = aged(former(temp) / "handoff-7mwb9ahv.sh")
        plan(stage=False)
        assert old.exists()

    def test_an_old_folder_that_is_a_link_is_not_followed(self, temp):
        real = aged(temp / "elsewhere" / "handoff-7mwb9ahv.sh")
        former(temp).symlink_to(real.parent)
        plan()
        assert real.exists()

    def test_an_old_folder_of_another_user_is_left_alone(self, temp, monkeypatch):
        old = aged(former(temp) / "handoff-7mwb9ahv.sh")
        real, folder = os.lstat, former(temp)

        def lstat(path, *args, **kwargs):
            info = real(path, *args, **kwargs)
            if Path(path) != folder:
                return info
            fields = list(info)
            fields[stat.ST_UID] = info.st_uid + 1
            return os.stat_result(fields)

        monkeypatch.setattr(os, "lstat", lstat)
        plan()
        assert old.exists()

    def test_todays_folder_is_swept_by_its_own_names_alone(self, temp):
        folder = REAL_LAUNCH_DIR()
        old, young = aged(folder / "BCDFGJKL"), aged(folder / "LKJGFDCB", by=60)
        others = [aged(folder / name) for name in ("BCDFGJKLM", "klmnqrtv", "XXXXXXXX", "note")]
        plan()
        assert not old.exists() and young.exists()
        assert all(other.exists() for other in others)

    def test_the_age_is_the_entrys_own_not_its_targets(self, temp):
        target = aged(temp / "target")
        folder = REAL_LAUNCH_DIR()
        folder.mkdir()
        (folder / "BCDFGJKL").symlink_to(target)
        plan()
        assert (folder / "BCDFGJKL").is_symlink() and target.exists()

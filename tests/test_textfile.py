"""A file read and written as it is, line ends and all (ADR-045 I17, BUG_148)."""

from __future__ import annotations

import os
import stat

import pytest

from invariant.core.textfile import read_exact, write_exact


@pytest.mark.parametrize("text", ["a: 1\r\nb: 2\r\n", "a: 1\nb: 2", "a\r\nb\nc", "\ufeffé 🏠\n", ""])
def test_what_is_written_is_what_is_read(tmp_path, text):
    path = tmp_path / "deep" / "file.yaml"
    write_exact(path, text)
    assert path.read_bytes() == text.encode("utf-8") and read_exact(path) == text


def test_a_file_that_is_not_there(tmp_path):
    assert read_exact(tmp_path / "none") is None
    assert read_exact(tmp_path / "none" / "deeper") is None


def test_who_may_read_it_stays_as_it_was(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("a", encoding="utf-8")
    path.chmod(0o600)
    write_exact(path, "b")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_a_new_private_one_is_the_owners_alone(tmp_path):
    write_exact(tmp_path / "accepted.json", "{}", private=True)
    assert stat.S_IMODE((tmp_path / "accepted.json").stat().st_mode) == 0o600


def test_a_link_is_followed_and_stays_a_link(tmp_path):
    (tmp_path / "real").write_text("a", encoding="utf-8")
    os.symlink(tmp_path / "real", tmp_path / "link")
    write_exact(tmp_path / "link", "b")
    assert (tmp_path / "link").is_symlink() and read_exact(tmp_path / "real") == "b"


def test_a_write_that_fails_leaves_nothing_behind(tmp_path, monkeypatch):
    path = tmp_path / "file"
    path.write_text("a", encoding="utf-8")
    monkeypatch.setattr(os, "replace", lambda *_: (_ for _ in ()).throw(OSError("full")))
    with pytest.raises(OSError):
        write_exact(path, "b")
    assert [p.name for p in tmp_path.iterdir()] == ["file"] and read_exact(path) == "a"

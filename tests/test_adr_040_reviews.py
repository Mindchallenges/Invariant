"""ADR-040 increment 3, D8: the Recent reviews feed, read-only.

The read (``oracle/reviews``): a landing is a session whose history reached
``merged`` inside its project's ``oracle.reviews.days``, read through an inert
store, with every pipeline's verdicts and the landed commit. The window
(``core/manifest``). The landed commit (``domains/pipeline.record_landed``,
written by ``session merge``). The words (``oracle/panel``). The routes and a
failed read (``oracle/web``). The page's half is in ``test_adr_040_reviews_page``.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

from invariant.cli.main import main
from invariant.core.errors import ManifestError, StateError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.store import JsonStore
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain
from invariant.oracle import panel, reviews
from invariant.oracle.dashboard import Loaded
from invariant.oracle.devices import DeviceStore
from invariant.oracle.web import COOKIE_NAME, Request, WebApp

NOW = 1_792_640_000.0
DAY = 86_400.0
TS4 = "100.101.102.103"

_VERDICTS = [
    {"rule": "solid.open-closed", "status": "pass", "note": "a new strategy",
     "citations": [{"path": "src/a.py", "lines": [3, 9]}], "tests": ["tests/test_a.py::t"],
     "na_condition": None, "agent": "guideline-judge", "model": "model-x",
     "state": "reviewing"},
    {"rule": "docs.design-before-code", "status": "fail", "note": "docs after code",
     "citations": [], "tests": [], "na_condition": None, "agent": "guideline-judge",
     "state": "reviewing", "read": ["docs/a.rst"]},
    {"rule": "solid.liskov-substitution", "status": "na", "note": "no implementation",
     "citations": [], "tests": [], "na_condition": "no_executable_change",
     "state": "reviewing"},
]


def _session(sid: str, *, merged: bool = True, heartbeat: float = NOW - 3600,
             landing: dict | None = None, name: str | None = None) -> dict:
    history = [{"from": "registered", "to": "isolated"}, {"from": "isolated", "to": "working"}]
    if merged:
        history += [{"from": "working", "to": "reviewed"}, {"from": "reviewed", "to": "merged"},
                    {"from": "merged", "to": "torn_down"}]
    return {"id": sid, "name": name or f"ship-{sid}", "state": "torn_down" if merged else "working",
            "history": history, "heartbeat": heartbeat, "landing": landing}


def _pipeline(verdicts=(), *, landed: dict | None = None, finished: float | None = NOW - 3700,
              completed: list | None = None) -> dict:
    evidence: dict = {"verdicts": list(verdicts)}
    if landed is not None:
        evidence["landed"] = landed
    return {"current": {"session_id": "x", "methodology": "tdd", "state": "committed",
                        "evidence": evidence, "finished": finished},
            "completed": list(completed or [])}


def _write(root: Path, sid: str, session: dict, pipeline: dict | None = None,
           mtime: float | None = None) -> None:
    store = JsonStore(root)
    store.write(f"sessions/{sid}.json", session)
    if pipeline is not None:
        store.write(f"pipelines/{sid}.json", pipeline)
    if mtime is not None:
        for rel in (f"sessions/{sid}.json", f"pipelines/{sid}.json"):
            if (root / rel).exists():
                os.utime(root / rel, (mtime, mtime))


def _document(*projects) -> dict:
    return {"now": NOW, "projects": [{"project": {"key": key, "name": name, "root": root},
                                      "rows": []} for key, name, root in projects]}


class Clock:
    def __init__(self, now: float = NOW) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def _reader(roots: dict[str, tuple[Path, int]], clock=None, asked=None) -> reviews.ReviewReader:
    def settings(root: str) -> reviews.ProjectSettings:
        if asked is not None:
            asked.append(root)
        found = roots[root]
        if isinstance(found, Exception):
            raise found
        return reviews.ProjectSettings(found[0], found[1])

    return reviews.ReviewReader(clock=clock or Clock(), settings=settings)


# -- the pure parts ------------------------------------------------------------------------


class TestAVerdictAsItsInsetShowsIt:
    def test_the_evidence_lines_and_the_stamp(self):
        assert reviews.verdict_view(_VERDICTS[0]) == {
            "rule": "solid.open-closed", "status": "pass", "note": "a new strategy",
            "evidence": ["src/a.py 3-9", "test tests/test_a.py::t"], "read": [],
            "agent": "guideline-judge", "model": "model-x", "by": None}

    def test_an_na_condition_and_what_was_read(self):
        assert reviews.verdict_view(_VERDICTS[2])["evidence"] == ["n/a no_executable_change"]
        assert reviews.verdict_view(_VERDICTS[1])["read"] == ["docs/a.rst"]
        assert reviews.verdict_view(_VERDICTS[2])["agent"] is None

    def test_a_malformed_record_reads_as_empty(self):
        assert reviews.verdict_view({"rule": "r", "citations": "x", "tests": None}) == {
            "rule": "r", "status": None, "note": None, "evidence": [], "read": [],
            "agent": None, "model": None, "by": None}


class TestALanding:
    def test_a_merged_session_with_its_verdicts_and_commit(self):
        landing = reviews.landing_of("K", _session("s1"), _pipeline(
            _VERDICTS, landed={"commit": "a" * 40, "at": NOW - 100}))
        assert landing["id"] == "K|s1"
        assert landing["session"] == "s1" and landing["name"] == "ship-s1"
        assert landing["commit"] == "a" * 40 and landing["at"] == NOW - 100
        assert [v["rule"] for v in landing["verdicts"]] == [v["rule"] for v in _VERDICTS]

    def test_a_session_that_never_merged_is_no_landing(self):
        assert reviews.landing_of("K", _session("s1", merged=False), _pipeline()) is None

    def test_every_pipeline_counts_the_completed_first(self):
        earlier = {"evidence": {"verdicts": [_VERDICTS[2]]}, "finished": NOW - 9000}
        landing = reviews.landing_of("K", _session("s1"), _pipeline(
            _VERDICTS[:1], completed=[earlier, "junk"]))
        assert [v["rule"] for v in landing["verdicts"]] == [
            "solid.liskov-substitution", "solid.open-closed"]

    def test_without_a_stamp_the_commit_is_a_store_landing_and_the_time_finished(self):
        landing = reviews.landing_of("K", _session("s1", landing={"repo": "b" * 40}),
                                     _pipeline(finished=NOW - 500))
        assert landing["commit"] == "b" * 40 and landing["at"] == NOW - 500

    def test_without_a_pipeline_the_heartbeat_and_no_commit(self):
        landing = reviews.landing_of("K", _session("s1", heartbeat=NOW - 50), None)
        assert landing["commit"] is None and landing["at"] == NOW - 50
        assert landing["verdicts"] == []

    def test_a_malformed_history_is_no_landing(self):
        assert reviews.landing_of("K", {"id": "s1", "history": "x"}, None) is None
        assert reviews.landing_of("K", {"history": [{"to": "merged"}]}, None) is None


# -- the reader ----------------------------------------------------------------------------


class TestTheReader:
    def test_landings_newest_first_without_their_verdicts(self, tmp_path):
        a, b = tmp_path / "a", tmp_path / "b"
        _write(a, "s1", _session("s1"), _pipeline(_VERDICTS, landed={"commit": "c1", "at": NOW - 300}))
        _write(b, "s2", _session("s2"), _pipeline([], landed={"commit": "c2", "at": NOW - 100}))
        _write(a, "s3", _session("s3", merged=False), _pipeline(_VERDICTS))
        read = _reader({"/a": (a, 14), "/b": (b, 14)}).read(
            _document(("A", "Alpha", "/a"), ("B", "Beta", "/b")))
        assert read["now"] == NOW and read["days"] == 14 and read["errors"] == []
        assert [(x["id"], x["project"], x["project_key"]) for x in read["landings"]] == [
            ("B|s2", "Beta", "B"), ("A|s1", "Alpha", "A")]
        first = read["landings"][1]
        assert "verdicts" not in first
        assert first["counts"] == {"pass": 1, "fail": 1, "na": 1, "total": 3}
        assert first["commit"] == "c1" and first["name"] == "ship-s1"

    def test_the_window_is_each_projects_own(self, tmp_path):
        a, b = tmp_path / "a", tmp_path / "b"
        old = NOW - 5 * DAY
        _write(a, "s1", _session("s1"), _pipeline(landed={"commit": "c", "at": old}), mtime=old)
        _write(b, "s2", _session("s2"), _pipeline(landed={"commit": "c", "at": old}), mtime=old)
        read = _reader({"/a": (a, 3), "/b": (b, 7)}).read(
            _document(("A", "Alpha", "/a"), ("B", "Beta", "/b")))
        assert [x["id"] for x in read["landings"]] == ["B|s2"]
        assert read["days"] == 7

    def test_a_file_older_than_the_window_is_never_opened(self, tmp_path, monkeypatch):
        a = tmp_path / "a"
        old = NOW - 30 * DAY
        _write(a, "s1", _session("s1"), _pipeline(), mtime=old)
        opened = []
        real = reviews._read_json
        monkeypatch.setattr(reviews, "_read_json", lambda p: opened.append(p) or real(p))
        assert _reader({"/a": (a, 14)}).read(_document(("A", "Alpha", "/a")))["landings"] == []
        assert opened == []

    def test_a_landing_is_parsed_once_per_change(self, tmp_path, monkeypatch):
        a = tmp_path / "a"
        _write(a, "s1", _session("s1"), _pipeline(landed={"commit": "c", "at": NOW - 10}))
        reader = _reader({"/a": (a, 14)})
        opened = []
        real = reviews._read_json
        monkeypatch.setattr(reviews, "_read_json", lambda p: opened.append(p) or real(p))
        document = _document(("A", "Alpha", "/a"))
        reader.read(document)
        reader.read(document)
        assert len(opened) == 2
        _write(a, "s1", _session("s1", name="renamed-s1"),
               _pipeline(landed={"commit": "c", "at": NOW - 10}))
        stamp = NOW - 1
        os.utime(a / "sessions" / "s1.json", (stamp, stamp))
        assert reader.read(document)["landings"][0]["name"] == "renamed-s1"

    def test_a_projects_settings_are_found_again_once_a_minute(self, tmp_path):
        a = tmp_path / "a"
        a.mkdir()
        clock, asked = Clock(), []
        reader = _reader({"/a": (a, 14)}, clock=clock, asked=asked)
        document = _document(("A", "Alpha", "/a"))
        reader.read(document)
        reader.read(document)
        clock.now += reviews.PROJECT_SECONDS + 1
        reader.read(document)
        assert asked == ["/a", "/a"]

    def test_an_unreadable_project_is_named_and_the_rest_read(self, tmp_path):
        b = tmp_path / "b"
        _write(b, "s2", _session("s2"), _pipeline())
        broken = tmp_path / "broken"
        (broken / "sessions").mkdir(parents=True)
        (broken / "sessions" / "bad.json").write_text("{", encoding="utf-8")
        read = _reader({"/a": ManifestError("no manifest"), "/b": (b, 14), "/c": (broken, 14)}).read(
            _document(("A", "Alpha", "/a"), ("B", "Beta", "/b"), ("C", "Gamma", "/c")))
        assert [x["id"] for x in read["landings"]] == ["B|s2"]
        assert [e["project"] for e in read["errors"]] == ["Alpha", "Gamma"]
        assert "no manifest" in read["errors"][0]["error"]

    def test_a_project_without_a_key_or_root_or_state_is_passed_over(self, tmp_path):
        document = {"projects": [{"project": {"key": "", "root": "/a"}},
                                 {"project": {"key": "A", "name": "Alpha", "root": "/a"}}]}
        read = _reader({"/a": (tmp_path / "none", 14)}).read(document)
        assert read["landings"] == [] and read["errors"] == []

    def test_one_landings_verdicts(self, tmp_path):
        a = tmp_path / "a"
        _write(a, "s1", _session("s1"), _pipeline(_VERDICTS, landed={"commit": "c", "at": NOW}))
        reader = _reader({"/a": (a, 14)})
        document = _document(("A", "Alpha", "/a"))
        verdicts = reader.verdicts(document, "A|s1")
        assert [v["rule"] for v in verdicts] == [v["rule"] for v in _VERDICTS]
        assert verdicts[0]["evidence"] == ["src/a.py 3-9", "test tests/test_a.py::t"]

    @pytest.mark.parametrize("landing", ["A|nope", "Z|s1", "nobar", "A|../x"])
    def test_a_landing_not_in_the_window_has_none(self, tmp_path, landing):
        a = tmp_path / "a"
        _write(a, "s1", _session("s1"), _pipeline(_VERDICTS))
        _write(a, "old", _session("old"), _pipeline(), mtime=NOW - 40 * DAY)
        reader = _reader({"/a": (a, 14)})
        assert reader.verdicts(_document(("A", "Alpha", "/a")), landing) is None
        assert reader.verdicts(_document(("A", "Alpha", "/a")), "A|old") is None

    def test_the_default_settings_come_from_the_projects_manifest(self, tmp_path):
        root = tmp_path / "p"
        root.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
        (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(
            {"version": 1, "oracle": {"reviews": {"days": 3}}}), encoding="utf-8")
        found = reviews.project_settings(str(root))
        assert found.days == 3
        assert found.state_root == Manifest.locate(root).state_root

    def test_it_writes_nothing(self, tmp_path):
        a = tmp_path / "a"
        _write(a, "s1", _session("s1"), _pipeline(_VERDICTS))
        before = sorted(p.relative_to(a) for p in a.rglob("*"))
        reader = _reader({"/a": (a, 14)})
        reader.read(_document(("A", "Alpha", "/a")))
        reader.verdicts(_document(("A", "Alpha", "/a")), "A|s1")
        assert sorted(p.relative_to(a) for p in a.rglob("*")) == before


# -- the window -------------------------------------------------------------------------------


class TestTheWindow:
    def _manifest(self, tmp_path, oracle) -> Manifest:
        return Manifest.from_raw({"version": 1, "oracle": oracle}, root=tmp_path,
                                 path=tmp_path / "m.yaml", env={})

    def test_fourteen_days_by_default(self, tmp_path):
        assert Manifest.from_raw({}, root=tmp_path, path=tmp_path / "m.yaml",
                                 env={}).get("oracle.reviews.days") == 14

    def test_a_level_sets_it(self, tmp_path):
        assert self._manifest(tmp_path, {"reviews": {"days": 30}}).get("oracle.reviews.days") == 30

    @pytest.mark.parametrize("days", [0, -1, 1.5, True, "14", None])
    def test_anything_but_a_whole_number_of_days_is_refused(self, tmp_path, days):
        with pytest.raises(ManifestError, match="oracle.reviews.days"):
            self._manifest(tmp_path, {"reviews": {"days": days}})

    def test_another_key_is_refused(self, tmp_path):
        with pytest.raises(ManifestError, match="oracle.reviews"):
            self._manifest(tmp_path, {"reviews": {"weeks": 2}})

    def test_reviews_must_be_a_mapping(self, tmp_path):
        with pytest.raises(ManifestError, match="oracle.reviews must be a mapping"):
            self._manifest(tmp_path, {"reviews": 14})


# -- the landed commit ----------------------------------------------------------------------


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout.strip()


def _project(root: Path) -> Manifest:
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    (root / MANIFEST_RELPATH).parent.mkdir(parents=True)
    (root / MANIFEST_RELPATH).write_text(yaml.safe_dump(
        {"version": 1, "project": {"name": "demo"}}), encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "init")
    return Manifest.locate(root)


class TestTheLandedCommit:
    def test_record_landed_sets_it_on_the_current_pipeline(self, tmp_path):
        m = _project(tmp_path / "p")
        session = SessionDomain(m).start("one")
        pipelines = PipelineDomain(m, clock=lambda: NOW)
        pipelines.start(session.id, task="t")
        assert pipelines.record_landed(session.id, "f" * 40) is True
        assert pipelines.current(session.id).evidence["landed"] == {"commit": "f" * 40, "at": NOW}

    def test_no_pipeline_records_nothing(self, tmp_path):
        m = _project(tmp_path / "p")
        session = SessionDomain(m).start("one")
        assert PipelineDomain(m).record_landed(session.id, "f" * 40) is False

    def test_session_merge_records_the_commit_it_landed(self, tmp_path, monkeypatch, capsys):
        m = _project(tmp_path / "p")
        monkeypatch.chdir(m.root)
        sessions = SessionDomain(m)
        session = sessions.start("landing")
        sessions.isolate(session.id, execute=True)
        session = sessions.get(session.id)
        worktree = Path(session.worktree)
        (worktree / "a.txt").write_text("a\n", encoding="utf-8")
        _git(worktree, "add", "-A")
        _git(worktree, "commit", "-qm", "work")
        head = _git(worktree, "rev-parse", "HEAD")
        PipelineDomain(m).start(session.id, task="t")
        session.state = "reviewed"
        sessions._save(session)
        code = main(["session", "merge", "--id", session.id, "--force"])
        out = capsys.readouterr()
        assert code == 0, out.out + out.err
        landed = PipelineDomain(m).current(session.id).evidence["landed"]
        assert landed["commit"] == head

    def test_a_record_that_cannot_be_written_costs_the_merge_nothing(
            self, tmp_path, monkeypatch, capsys):
        m = _project(tmp_path / "p")
        monkeypatch.chdir(m.root)
        sessions = SessionDomain(m)
        session = sessions.start("landing")
        sessions.isolate(session.id, execute=True)
        PipelineDomain(m).start(session.id, task="t")
        session = sessions.get(session.id)
        session.state = "reviewed"
        sessions._save(session)

        def refuse(self, *_args, **_kwargs):
            raise StateError("the lock is held")

        monkeypatch.setattr(PipelineDomain, "record_landed", refuse)
        code = main(["session", "merge", "--id", session.id, "--force"])
        out = capsys.readouterr()
        assert code == 0, out.out + out.err
        assert "the landed commit was not recorded" in out.out
        assert SessionDomain(Manifest.locate(m.root)).get(session.id).state == "merged"


# -- the words ------------------------------------------------------------------------------


def _read(landings=(), errors=(), days=14, error=None):
    if error is not None:
        return {"error": error}
    return {"now": NOW, "days": days, "landings": list(landings), "errors": list(errors)}


def _header(sid="s1", commit="0123456789abcdef", counts=None, at=NOW - 7200, project="Heap",
            key="K"):
    return {"id": f"{key}|{sid}", "session": sid, "name": f"ship-{sid}", "commit": commit,
            "at": at, "counts": counts or {"pass": 2, "fail": 1, "na": 0, "total": 3},
            "project": project, "project_key": key}


class TestTheWords:
    def test_a_card_per_landing(self):
        words = panel.reviews_view(_read([_header()]))
        assert words["heading"] == "Recent reviews" and words["error"] is None
        assert words["empty"] is None and words["notes"] == []
        assert words["cards"] == [{
            "id": "K|s1", "project": "Heap", "project_key": "K", "title": "ship-s1",
            "age": "2 h", "line": "Commit 0123456789ab · 3 verdicts · 1 fail"}]

    def test_no_commit_no_verdicts_and_no_fail(self):
        none = panel.reviews_view(_read([_header(commit=None, counts={"total": 0})]))
        assert none["cards"][0]["line"] == "Commit not recorded · No verdicts recorded"
        one = panel.reviews_view(_read([_header(counts={"pass": 1, "total": 1})]))
        assert one["cards"][0]["line"] == "Commit 0123456789ab · 1 verdict"

    def test_an_empty_window_and_an_unreadable_project(self):
        words = panel.reviews_view(_read(errors=[{"project": "Heap", "error": "boom"}], days=7))
        assert words["empty"] == "No landings in the last 7 days."
        assert words["notes"] == ["Heap: the reviews cannot be read: boom"]

    def test_a_failed_read(self):
        words = panel.reviews_view(_read(error="OSError: gone"))
        assert words["error"] == "The reviews cannot be read: OSError: gone"
        assert words["cards"] == [] and words["empty"] is None

    def test_no_reader_no_words(self):
        assert panel.reviews_view(None) is None

    def test_a_verdict_and_who_judged_it(self):
        listed = panel.review_verdicts([reviews.verdict_view(v) for v in _VERDICTS])
        assert [v["head"] for v in listed] == [
            "solid.open-closed · pass", "docs.design-before-code · fail",
            "solid.liskov-substitution · na"]
        assert [v["judged"] for v in listed] == [
            "Judged by guideline-judge on model-x", "Judged by guideline-judge", "Not stamped"]
        assert listed[1]["read"] == "Read: docs/a.rst" and listed[0]["read"] is None
        assert listed[0]["evidence"] == ["src/a.py 3-9", "test tests/test_a.py::t"]

    def test_the_view_gains_the_reviews_tile_only_with_a_reader(self):
        document = {"now": NOW, "projects": []}
        without = panel.view(document)
        assert [t["id"] for t in without["tiles"]] == ["needs", "problems", "working",
                                                       "leftovers"]
        assert without["reviews"] is None
        with_reviews = panel.view(document, reviews=_read([_header(), _header("s2")]))
        tile = with_reviews["tiles"][-1]
        assert tile == {"id": "reviews", "label": "Reviews", "count": 2, "href": "#reviews",
                        "unseen": ["K|s1", "K|s2"]}
        assert [c["id"] for c in with_reviews["reviews"]["cards"]] == ["K|s1", "K|s2"]

    def test_the_tiles_carry_what_the_strip_draws_so_it_tests_no_id(self):
        tiles = {t["id"]: t for t in panel.view({"now": NOW, "projects": []},
                                                reviews=_read([_header()]))["tiles"]}
        assert tiles["leftovers"]["opens"] == "leftovers"
        assert [i for i, t in tiles.items() if "opens" in t] == ["leftovers"]
        assert [i for i, t in tiles.items() if "unseen" in t] == ["reviews"]

    def test_the_page_words(self):
        for key in ("review_new", "review_reading", "review_failed"):
            assert key in panel.WORDS


# -- the routes -------------------------------------------------------------------------------


class RecordingReviews:
    def __init__(self, read=None, verdicts=None, fail=None) -> None:
        self._read = read if read is not None else _read([_header()])
        self._verdicts = verdicts
        self.fail = fail
        self.asked: list[str] = []

    def read(self, document):
        if self.fail is not None:
            raise self.fail
        return self._read

    def verdicts(self, document, landing):
        self.asked.append(landing)
        if self.fail is not None:
            raise self.fail
        return self._verdicts


def _app(tmp_path, reviews_=None):
    devices = DeviceStore(tmp_path / "home", clock=Clock())
    token = devices.redeem(devices.issue("phone", ttl=300).code)[1]
    loaded = Loaded({"now": NOW, "projects": []}, "snapshot", 5.0, banner="", age=1.0)
    app = WebApp(devices, lambda: loaded, [TS4], clock=Clock(), nonce=lambda: "n",
                 reviews=reviews_)
    return app, token


def _get(app, path, token):
    return app.handle(Request("GET", path, {"host": f"{TS4}:7341",
                                            "cookie": f"{COOKIE_NAME}={token}"}, b""))


class TestTheRoutes:
    def test_the_state_carries_the_cards(self, tmp_path):
        app, token = _app(tmp_path, RecordingReviews())
        body = json.loads(_get(app, "/api/state", token).body)
        assert [c["id"] for c in body["view"]["reviews"]["cards"]] == ["K|s1"]
        assert body["view"]["tiles"][-1]["id"] == "reviews"

    def test_a_failed_read_is_said_and_the_page_still_draws(self, tmp_path):
        app, token = _app(tmp_path, RecordingReviews(fail=OSError("the disk")))
        response = _get(app, "/api/state", token)
        assert response.status == 200
        body = json.loads(response.body)
        assert body["view"]["reviews"]["error"] == "The reviews cannot be read: OSError: the disk"
        assert body["view"]["tiles"][-1]["count"] == 0

    def test_one_landings_verdicts(self, tmp_path):
        found = [reviews.verdict_view(v) for v in _VERDICTS]
        recording = RecordingReviews(verdicts=found)
        app, token = _app(tmp_path, recording)
        response = _get(app, "/api/review?id=K%7Cs1", token)
        assert response.status == 200
        body = json.loads(response.body)
        assert recording.asked == ["K|s1"]
        assert body["id"] == "K|s1"
        assert body["verdicts"][0]["head"] == "solid.open-closed · pass"

    def test_a_landing_not_there_is_not_found(self, tmp_path):
        app, token = _app(tmp_path, RecordingReviews(verdicts=None))
        assert _get(app, "/api/review?id=K%7Cgone", token).status == 404
        assert _get(app, "/api/review", token).status == 400

    def test_a_failed_verdict_read_is_a_503_with_the_reason(self, tmp_path):
        app, token = _app(tmp_path, RecordingReviews(fail=OSError("the disk")))
        response = _get(app, "/api/review?id=K%7Cs1", token)
        assert response.status == 503
        assert json.loads(response.body)["error"] == "OSError: the disk"

    def test_without_a_reader_there_is_no_feed_and_no_route(self, tmp_path):
        app, token = _app(tmp_path, None)
        body = json.loads(_get(app, "/api/state", token).body)
        assert body["view"]["reviews"] is None
        assert len(body["view"]["tiles"]) == 4
        assert _get(app, "/api/review?id=K%7Cs1", token).status == 404


class TestTheComposition:
    def test_oracle_web_hands_the_page_a_review_reader(self):
        from invariant.cli import main as cli_main

        reader = cli_main._oracle_review_reader(object())
        assert isinstance(reader, reviews.ReviewReader)
        assert reader.settings is reviews.project_settings

"""An action and its sheet scan the one project they are about, and decide what a scan of all
projects would (DEC_ADR_050_I5): for every row and every kind of action, offered and refused, and for
each project's whole part of the document.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_adr_027_inc3 import _ledger
from test_oracle_close_without_record import (
    HOST,
    IDLE,
    OTHER,
    PID,
    STARTED,
    AttentionProbe,
    Facts,
    Rec,
)
from test_oracle_scan import (
    HOUR,
    NOW,
    FakeTranscripts,
    add_worktree,
    iso,
    make_project,
    put_attention,
    put_pipeline,
    put_session,
)
from test_oracle_web_actions import PHONE
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import main as cli
from invariant.core import git as core_git
from invariant.core import onelook
from invariant.core.kept import KeptStores
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.core.queue import (
    DONE,
    FAILED,
    QUEUED,
    Entry,
    Queue,
    queue_path,
    read_queue,
    write_queue,
)
from invariant.domains.session import SessionDomain
from invariant.oracle import attach, chainview, reviewactions, stepwords
from invariant.oracle.actions import Actions
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.recommend import CLOSE_CLAIMED, assess
from invariant.oracle.scan import (
    ROW_ERROR,
    ROW_HOST,
    ScanCache,
    row_key,
    scan_all,
    scan_of,
)
from invariant.oracle.startsession import Starter, start_facts
from invariant.oracle.webactions import AuditLog, RemoteActions

USED = "1b0a4c55-aaaa-bbbb-cccc-ddddeeeeffff"
WINDOW, SHOWN = 42101, "ttys044"
ALIVE = (PID, OTHER, WINDOW)
RULE = "solid.open-closed"


class Lasting(FakeTranscripts):
    """A project's transcripts that can look again, as the host's can."""

    looks = 0

    def look_again(self) -> None:
        self.looks += 1


class Probe(AttentionProbe):
    def __init__(self, **more) -> None:
        super().__init__(**more)
        self.given: list[int] = []
        self.sources: dict[str, Lasting] = {}

    def is_host_process(self, pid: int) -> bool:
        return pid in ALIVE

    def transcripts(self, root: Path):
        self.built.append(root)
        return self.sources.setdefault(root.name, Lasting(self.by_root.get(root.name, {})))

    def inherited_markers(self, pid: int):
        self.given.append(pid)
        return ("COLORTERM",)


@pytest.fixture
def mac(tmp_path):
    """Four projects. The first has a row and a line for every kind of action; the second's task uses
    one of the first's conversations; the third has lost its settings, and the fourth its branches."""
    base = tmp_path / "w"
    base.mkdir()
    alpha, beta, gone, broken = (make_project(base, name) for name in ("alpha", "beta", "gone", "broken"))
    root = str(alpha.root)
    # Its tasks: one that waits, one nobody runs any more, one that landed, one stranded, one in a window.
    for sid, state, more in (
            ("waits", "working", {"host_session_id": "h-waits"}),
            ("left", "working", {"host_session_id": "h-left", "heartbeat": NOW - 9 * HOUR}),
            ("free", "working", {"host_ended": True}),
            ("landed", "merged", {"host_session_id": "h-landed", "history": [{"to": "merged"}]}),
            ("window", "working", {"host_session_id": "h-window"})):
        tree = add_worktree(alpha, sid)
        put_session(alpha, **{"id": sid, "name": f"{sid}-task", "state": state, "worktree": str(tree),
                              "branch": f"session/{sid}", "origin": root, "heartbeat": NOW - 60, **more})
        put_pipeline(alpha, sid, methodology="tdd", state="green")
    put_session(alpha, id="begun", name="begun", state="registered", host_session_id="h-begun", origin=root,
                heartbeat=NOW - 60)
    put_session(alpha, id="stranded", name="stranded", state="working", worktree=str(base / "nowhere"),
                origin=root, host_ended=True)
    put_attention(alpha, "h-waits", pid=OTHER, turn="running",
                  waiting={"kind": "permission", "message": "x", "since": iso(NOW - 60)})
    put_attention(alpha, "h-left", ended=True, turn="ended")
    (alpha.state_root / "sessions" / "torn.json").write_text("{")
    add_worktree(alpha, "forgotten")
    # Its conversations without a task: one that is free, and one a task of the second project uses.
    put_session(alpha, id="over", name="over", state="torn_down", origin=root, host_session_id=HOST)
    for host in (HOST, USED):
        put_attention(alpha, host, mtime=NOW - IDLE, pid=PID, turn="ended")
    put_session(beta, id="uses", name="uses-it", state="working", worktree=str(beta.root),
                host_session_id="h-uses", hosts=[USED], heartbeat=NOW)
    put_session(beta, id="used", name="used-it", state="torn_down", hosts=[HOST])
    put_session(gone, id="claims", name="claims", state="working", hosts=[HOST])
    (gone.root / MANIFEST_RELPATH).unlink()
    lines = {str(one.root): line(one) for one in (alpha, beta, broken)}
    probe = Probe(
        facts={PID: Facts(), OTHER: Facts(), WINDOW: Facts(tty=SHOWN)},
        cwd={PID: root, OTHER: root, WINDOW: root},
        records=[Rec("h-window", WINDOW, name="alpha-window", started=STARTED)],
        transcripts={"alpha": {HOST: NOW - IDLE, USED: NOW - IDLE}})
    cache = ScanCache(probe=probe, pid_alive=lambda pid: pid in ALIVE,
                      windows=SimpleNamespace(attachable=lambda: {SHOWN: "invariant-alpha"}),
                      asked=lambda: {(str(alpha.state_root), "waits"): 2},
                      records=KeptStores(clock=lambda: time.time() + 60))
    index = ProjectIndex(oracle_home())
    return SimpleNamespace(index=index, cache=cache, probe=probe, alpha=alpha, beta=beta, gone=gone,
                           broken=broken, key=str(alpha.state_root), lines=lines,
                           all=lambda: assess(scan_all(index, clock=lambda: NOW, cache=cache), NOW),
                           one=lambda key: assess(scan_of(index, key, clock=lambda: NOW, cache=cache), NOW))


def line(manifest) -> Path:
    """A line with an entry in every state an action is offered or refused in."""
    path = queue_path(manifest)
    path.parent.mkdir(parents=True, exist_ok=True)
    waits = {"waits_on": ["Q2"]}
    write_queue(path, Queue(next=11, entries=[
        Entry("Q1", "The first of the list"), Entry("Q2", "What others wait for"),
        Entry("Q3", "Waits for it", **waits), Entry("Q4", "Waits for it too", **waits),
        Entry("Q5", "It did not work", state=FAILED), Entry("Q6", "It is over", state=DONE),
        Entry("Q7", "Perhaps", mode="propose"), Entry("Q8", "The last of the list", state=QUEUED),
        # A suggestion that is put off, and one that waits for another suggestion (BUG_287).
        Entry("Q9", "Not now", mode="propose", put_off="open"),
        Entry("Q10", "After the perhaps", mode="propose", waits_on=["Q7"])]))
    return path


#: The chain's ledger in the states that offer something of their own, and what each is for.
LEDGERS = {
    "nothing runs": {},
    "paused": {"paused": {"reason": "x", "by": "user", "since": "t"}},
    "one runs": {"current": [{"id": "C1", "entry": "Q1", "ref": "x", "state": "running",
                              "session": "left", "at_epoch": NOW - HOUR}]},
    "one has only begun": {"current": [{"id": "C1", "entry": "Q1", "ref": "x", "state": "running",
                                        "session": "begun", "at_epoch": NOW - HOUR}]},
    "a conversation holds it": {"idle": {"since_epoch": NOW, "window": {"name": "x", "session": "window"}}},
    "one is lost": {"current": [{
        "id": "C1", "entry": "Q1", "ref": "x", "state": "running", "session": "left",
        "at_epoch": NOW - HOUR, "reopens": [1, 2, 3],
        "lost": {"why": "spent", "since_epoch": NOW - HOUR, "next_epoch": None}}]},
    "something is proposed": {"proposed": {"entry:Q7": {"since": "t"}, "backlog:IDEA_9": {"since": "t"}}},
}


# -- the document ------------------------------------------------------------------------------------


def part(document, key: str) -> list[dict]:
    """What a document says of one project, but for how long that took."""
    return [{name: said for name, said in project.items() if name != "elapsed"}
            for project in document["projects"] if project["project"]["key"] == key]


def test_each_projects_part_is_what_a_scan_of_all_says_of_it(mac):
    whole = mac.all()
    for project in whole["projects"]:
        key = project["project"]["key"]
        alone = mac.one(f"{key}|whatever")
        assert len(alone["projects"]) == 1
        assert part(alone, key) == part(whole, key), key
    assert mac.all()["projects"][0]["rows"] == whole["projects"][0]["rows"]


def test_a_conversation_another_projects_task_uses_is_not_offered_to_be_closed(mac):
    rows = {row["hosts"][0]["host_session_id"]: row for row in mac.one(mac.key)["projects"][0]["rows"]
            if row["kind"] == ROW_HOST}
    assert rows[USED]["claimed_elsewhere"] == "beta" and rows[HOST]["claimed_elsewhere"] is None
    assert rows[USED]["recommendation"]["reason"] == CLOSE_CLAIMED
    # What is over uses nothing, and a project that cannot be read claims nothing, as in a scan of all.
    assert rows[HOST]["recommendation"]["argv"][:3] == ["invariant", "oracle", "close-host"]
    put_session(mac.beta, id="uses", name="uses-it", state="torn_down", hosts=[USED])
    (row,) = [row for row in mac.one(mac.key)["projects"][0]["rows"]
              if row["kind"] == ROW_HOST and row["hosts"][0]["host_session_id"] == USED]
    assert row["claimed_elsewhere"] is None and row["recommendation"]["kind"] == "run"


def test_where_only_a_projects_folders_cannot_be_read_its_tasks_count_all_the_same(mac, monkeypatch):
    """More is then left alone than after a scan of all, and never less."""
    asked = ScanCache.worktrees

    def worktrees(cache, root):
        if root == mac.beta.root:
            raise OSError("no")
        return asked(cache, root)

    monkeypatch.setattr(ScanCache, "worktrees", worktrees)

    def of(document):
        return next(row["claimed_elsewhere"] for row in document["projects"][0]["rows"]
                    if row["kind"] == ROW_HOST and row["hosts"][0]["host_session_id"] == USED)

    whole = mac.all()
    assert [row["kind"] for row in whole["projects"][1]["rows"]] == [ROW_ERROR]
    assert (of(whole), of(mac.one(mac.key))) == (None, "beta")


@pytest.mark.parametrize("key", ["oracle|chain:greenlight", "/no/such|s1", "", "|"])
def test_a_key_of_no_project_scans_none(mac, key, monkeypatch):
    monkeypatch.setattr(core_git, "_run_beside", lambda *a: pytest.fail("asked git"))
    assert mac.one(key)["projects"] == []


def test_a_key_is_of_the_project_it_begins_with_whatever_signs_are_in_it(mac):
    """A folder's name may hold the sign a key is put together with."""
    for key in (mac.key, f"{mac.key}|worktree:/a|b/c", f"{mac.key}|left|attach"):
        assert [project["project"]["name"] for project in mac.one(key)["projects"]] == ["alpha"]
    assert mac.one(f"{mac.key}-and-more|s1")["projects"] == []


# -- what it costs --------------------------------------------------------------------------------------


def test_it_reads_the_one_project_and_of_the_others_the_tasks_alone(mac, monkeypatch):
    mac.all()
    ran, run = [], core_git._run_beside
    monkeypatch.setattr(core_git, "_run_beside", lambda args, cwd: ran.append(str(cwd)) or run(args, cwd))
    opened, load = [], json.load
    monkeypatch.setattr(json, "load", lambda handle: opened.append(handle.name) or load(handle))
    mac.probe.built.clear()
    before = {name: source.looks for name, source in mac.probe.sources.items()}
    mac.one(mac.key)
    assert set(ran) == {str(mac.alpha.root)} and not mac.probe.built
    assert {name for name, source in mac.probe.sources.items() if source.looks > before[name]} == {"alpha"}
    assert [Path(one).name for one in opened if "/sessions/" in one] == ["torn.json"]    # which nobody can keep


def test_without_a_conversation_no_task_has_nothing_is_read_of_the_others(mac, monkeypatch):
    read = []
    told = SessionDomain.told
    monkeypatch.setattr(SessionDomain, "told",
                        lambda domain, sid, *a: read.append(sid) or told(domain, sid, *a))
    mac.one(str(mac.beta.state_root))
    assert set(read) == {"uses", "used"}


def test_nothing_that_is_kept_of_the_others_goes(mac, monkeypatch):
    """The next read of all comes right after an action, and would take a second longer."""
    mac.all()
    kept, sources = {root: store.held for root, (store, _) in mac.cache.records._stores.items()}, dict(mac.cache._sources)
    given = list(mac.probe.given)
    for _ in range(4):
        mac.one(str(mac.beta.state_root))
    assert {root: store.held for root, (store, _) in mac.cache.records._stores.items()} == kept
    assert mac.cache._sources == sources
    mac.all()
    assert mac.probe.given == given and WINDOW in given


def test_what_was_asked_before_it_is_asked_anew(mac):
    """It begins with the tap: nothing in it is older (DEC_ADR_050_D4)."""
    with onelook.look():
        before = mac.one(mac.key)
        add_worktree(mac.alpha, "since")
        put_session(mac.beta, id="new", name="new", state="working", hosts=[HOST])
        after = mac.one(mac.key)

    def seen(document):
        rows = document["projects"][0]["rows"]
        return (sum(row["kind"] == "worktree" for row in rows),
                [row["claimed_elsewhere"] for row in rows if row["kind"] == ROW_HOST
                 and row["hosts"][0]["host_session_id"] == HOST])

    assert seen(before) == (1, [None]) and seen(after) == (2, ["beta"])


# -- the actions -------------------------------------------------------------------------------------------


VERDICTS = [{"rule": RULE, "status": "pass", "why": "One table.", "by": None, "title": "Open/closed",
             "followed": False},
            {"rule": "solid.single-responsibility", "status": "fail", "why": "No.", "by": None,
             "title": "Single responsibility", "followed": False}]


class Landed:
    def verdicts(self, document, landing):
        return VERDICTS if any(landing.startswith(p["project"]["key"]) for p in document["projects"]) else None


class Page:
    """The page's actions over one way to scan: what each sheet says, and what its yes runs."""

    def __init__(self, mac, tmp_path, fresh) -> None:
        self.ran: list = []
        numbers = iter(range(100_000))
        self.scans: list[str] = []
        self.remote = RemoteActions(
            Actions(lambda argv, cwd, env: self.ran.append((tuple(argv), cwd)) or (0, "done"), dict,
                    lambda env: env, terminal=lambda step: self.ran.append(step.argv) or "opened",
                    preview=lambda step: "x"),
            lambda key: self.scans.append(key) or json.loads(json.dumps(fresh(key))),
            AuditLog(tmp_path / "home"), clock=lambda: NOW, timer=lambda: 0.0,
            spawn=lambda work: work(), token=lambda: f"t{next(numbers)}", reviews=Landed(),
            chains=chainview.ChainReader(oracle_home(), usage=lambda: None, clock=lambda: NOW,
                                         queues=lambda root: read_queue(mac.lines[root])),
            starter=Starter(lambda key, label, prompt, scanned, model, effort: {
                "project": {"key": key, "name": "x"}, "name": "a-name", "label": label or "now",
                "prompt": prompt, "argv": ["claude"], "cwd": "/", "facts": start_facts(scanned, 0),
                "model": model, "effort": effort}, lambda prepared: "opened"))

    def asks(self, key: str, note: str) -> tuple:
        """The sheet of ``key``, and what became of a yes to it."""
        shown = self.remote.confirm(PHONE, key, note, stepwords.WORDING)
        nonce = shown.body.pop("nonce")
        said = [shown.status, shown.body, nonce is not None]
        if nonce is not None:
            done = self.remote.act(PHONE, key, nonce, stepwords.WORDING)
            job = {name: what for name, what in done.body.get("job", done.body).items() if name != "id"} \
                if isinstance(done.body.get("job", done.body), dict) else done.body
            said += [done.status, job]
        return said

    def starts(self, key: str) -> tuple:
        shown = self.remote.confirm_start(PHONE, key, "", "")
        nonce = shown.body.pop("nonce")
        done = self.remote.start(PHONE, key, nonce) if nonce else None
        return shown.status, shown.body, done.status if done else None


def keys_of(mac, whole) -> list[tuple[str, str]]:
    """A key for each kind of action on whatever is there, offered now or not, with a note: of the first
    project, whose line has all of it, and of the second."""
    found = []
    for project in whole["projects"][:2]:
        key = project["project"]["key"]
        for row in project["rows"]:
            found += [(row_key(row), ""), (attach.action_key(row_key(row)), "")]
        for action in sorted(chainview._WITH_ARG):
            args = [f"Q{n}" for n in range(1, 10)]
            args += {"close": ["left", "window", "waits"]}.get(action, []) + (
                ["IDEA_9"] if action in (chainview.START_ITEM, chainview.ADD_ITEM) else [])
            found += [(chainview.action_key(key, action, arg), "It was done by hand.") for arg in args]
        found += [(chainview.action_key(key, action), "")
                  for action in sorted(chainview._BARE - {chainview.GREENLIGHT})]
        found += [(reviewactions.action_key(key, "landed", one["rule"]), "Look at it again.") for one in VERDICTS]
    return found + [(chainview.action_key(chainview.MACHINE, chainview.GREENLIGHT), ""),
                    ("/no/such|s1", ""), ("/no/such|chain:pause", "")]


def kind_of(key: str) -> str:
    """Which kind of action ``key`` names: the row's step is told apart by what it runs."""
    chain = chainview.parse_key(key)
    if chain is not None:
        return chain[1]
    if reviewactions.parse_key(key) is not None:
        return "overturn"
    return "attach" if attach.parse_key(key) is not None else "step"


def test_each_sheet_and_each_yes_is_what_a_scan_of_all_would_give(mac, tmp_path):
    offered: dict[str, set[bool]] = {}
    steps = set()
    for named, state in LEDGERS.items():
        _ledger(oracle_home(), {mac.key: json.loads(json.dumps(state))})
        # Nothing changes meanwhile, so each is scanned once: that a key is of its project is tested above.
        whole = mac.all()
        alone_of = {key: mac.one(key) for key in (mac.key, str(mac.beta.state_root))}
        one = Page(mac, tmp_path / "one", lambda key, said=alone_of: next(
            (of_it for project, of_it in said.items() if key.startswith(project)), mac.one("")))
        every = Page(mac, tmp_path / "all", lambda key, said=whole: said)
        for key, note in keys_of(mac, whole):
            alone, among = one.asks(key, note), every.asks(key, note)
            assert alone == among, (named, key)
            offered.setdefault(kind_of(key), set()).add(alone[2])
            if kind_of(key) == "step" and alone[2]:
                steps.add(alone[1]["words"]["title"] if alone[1]["words"] else None)
        assert one.ran == every.ran and one.ran, named
        assert one.starts(mac.key) == every.starts(mac.key)
    every_kind = (chainview._WITH_ARG | chainview._BARE | {"overturn", "attach", "step"})
    assert set(offered) == every_kind
    # Each was offered somewhere and refused somewhere, so both answers were held against each other.
    assert {kind for kind, said in offered.items() if True not in said} == set()
    assert {kind for kind, said in offered.items() if False not in said} <= {chainview.GREENLIGHT}
    assert len(steps) >= 3                                  # not one kind of row alone


def test_the_sheet_and_the_yes_each_ask_with_the_key(mac, tmp_path):
    page = Page(mac, tmp_path, mac.one)
    key = chainview.action_key(mac.key, chainview.PAUSE)
    page.asks(key, "")
    page.starts(mac.key)
    assert page.scans == [key, key, mac.key, mac.key]


def test_one_that_changed_since_the_sheet_is_refused_by_one_project_too(mac, tmp_path):
    """The yes reads anew: a task of another project took the conversation up in between."""
    page = Page(mac, tmp_path, mac.one)
    key = f"{mac.key}|host:{HOST}"
    shown = page.remote.confirm(PHONE, key, "", stepwords.WORDING)
    assert shown.body["nonce"]
    put_session(mac.beta, id="new", name="new", state="working", hosts=[HOST])
    done = page.remote.act(PHONE, key, shown.body["nonce"], stepwords.WORDING)
    assert done.status == 409 and page.ran == []


def test_the_served_page_scans_the_project_of_a_button_alone(mac, monkeypatch, oracle_web, tmp_path):
    """Put together by the command itself: a sheet asks for the key's project, a sending for all."""
    from test_oracle_web import TS4, _get, _paired

    from invariant.oracle.devices import DeviceStore

    monkeypatch.setattr(cli, "_oracle_cache", lambda: mac.cache)
    monkeypatch.chdir(mac.alpha.root)
    asked, scan = [], cli._oracle_scan_document
    monkeypatch.setattr(cli, "_oracle_scan_document",
                        lambda *a: asked.append(a[3] if len(a) > 3 else None) or scan(*a))
    oracle_web.addresses = [TS4]
    made = []
    factory = oracle_web.factory
    oracle_web.factory = lambda app, *a, **more: made.append(app) or factory(app, *a, **more)
    assert cli.main(["oracle", "web"]) == 0
    token, key = _paired(DeviceStore(oracle_home())), f"{mac.key}|chain:pause"
    asked.clear()
    answer = _get(made[0], f"/api/v1/confirm?key={key.replace('|', '%7C')}", token=token)
    body = json.loads(answer.body)
    assert answer.status == 200 and body["data"]["title"].startswith("Pause ") and asked == [key]
    assert body["age"] is None                              # it rests on no read that was made ahead
    made[0].sender.fresh()                                  # what a sending begins with
    assert asked == [key, None]


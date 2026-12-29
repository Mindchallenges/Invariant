"""From a task to its design, and from a page to the tasks behind it (ADR-045 I24B): the three
ways in their order, that both directions agree, and that nothing is offered the landed documents
do not have.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import pytest
from conftest import write_manifest
from test_docs_routes import make
from test_oracle_reads import BILLING, DAY, NOW, billing, entry, row, start

from invariant.core import git
from invariant.core.plainwords import plain
from invariant.oracle import slots, stopsheet
from invariant.oracle.appapi import AppFront, Offered
from invariant.oracle.contract import documents as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import document
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.contract.tasks import Step
from invariant.oracle.documents import sources, tasks
from invariant.oracle.documents.kept import Edition, Gone
from invariant.oracle.documents.reading import Reading
from invariant.oracle.documents.routes import Registered
from invariant.oracle.documents.tasks import TaskPages
from invariant.oracle.exchange import Request
from invariant.oracle.history import Ended
from invariant.oracle.reads import OPEN_ITEM, Item
from invariant.oracle.routes import Call, Endpoint, RouteGroup
from invariant.oracle.stopkinds import KINDS

COMMIT = "a" * 40
PAGES = {name: (title, f"<section id='x'><h1>{title}</h1><p>Text.</p></section>", None)
         for name, title in (("index", "Billing"), ("design/bill", "One bill"),
                             ("design/first", "The first step"), ("parts", "The parts"),
                             ("reminders", "Reminders"), ("backlog", "What is open"))}
NEEDS = [{"id": id_, "type": "dec", "type_name": "Decision", "title": id_, "status": "accepted",
          "docname": page} for id_, page in (
              ("DEC_BILL", "design/bill"), ("DEC_BILL_I1", "design/first"), ("COMP_1", "parts"),
              ("DEC_REMIND", "reminders"), ("DEC_ASTRAY", "not/there"), ("IDEA_8", "backlog"))]


@pytest.fixture(scope="module")
def edition(tmp_path_factory) -> Edition:
    return Edition(make(tmp_path_factory.mktemp("made"), pages=PAGES, needs=NEEDS, touched={}))


class Mac:
    """One project whose documents have landed, and what its line and its backlog say."""

    def __init__(self, tmp_path, edition, monkeypatch):
        self.root = tmp_path
        self.edition = edition
        self.machine = billing()
        self.items: dict[str, Item] = {}
        self.changed: dict[str, list[str] | None] = {}
        self.asked: list[tuple[Path, list[str]]] = []
        self.made_of = "c1"
        self.landings = True
        self.pages = TaskPages(self.reads, self.landed, self.paths)
        self.source = sources.Source(tmp_path, "docs", Path("python"), "", "c1")
        monkeypatch.setattr(sources, "landed", lambda root: self.source)
        monkeypatch.setattr(git, "toplevel", lambda path: tmp_path)

    def line(self, *entries, **more):
        self.machine = billing(list(entries), **more)

    def reads(self):
        return self.machine.reader(items=lambda root: self.items).read()

    def landed(self, key):
        if key != BILLING or not self.landings:
            return None
        return Registered(BILLING, "Billing", 0, self.root), Reading(self.edition, self.made_of)

    def paths(self, root, commits):
        self.asked.append((root, list(commits)))
        return {commit: self.changed[commit] for commit in commits if self.changed.get(commit) is not None}

    def design(self, entry_id):
        """The page and the place "Read its design" opens for an entry."""
        reads = self.reads()
        found = list(self.pages.actions(reads.projects[0].task(entry_id), reads))
        assert len(found) < 2
        for action in found:
            assert (action.id, action.words, action.confirm, action.note) == (
                "design", "Read its design", None, None)
            assert (action.opens.kind, action.opens.to, action.opens.query["project"]) == (
                "screen", "page", BILLING)
            return action.opens.query["page"], action.opens.query.get("place")
        return None

    def ask(self, page, status=200, project=BILLING):
        front = AppFront(None, [RouteGroup("oracle-documents", (
            Endpoint(contract.GET_TASKS, self.pages.behind),))],
            offered=lambda: Offered(False, False, None), own_page=lambda headers: True,
            body_cap=4096, clock=lambda: NOW)
        query = urlencode({"project": project, "page": page})
        path = f"/api/v1/documents/tasks?{query}"
        response = front.answer(Request("GET", path, {}), {}, urlsplit(path), None)
        assert response.status == status, response.body[:300]
        body = json.loads(response.body)
        if status != 200:
            assert plain(body["error"])
            return body["error"]
        written = document(contract.FEATURE)
        route = next(r for r in written["x-routes"] if r["path"] == "/api/v1/documents/tasks")
        check(body["data"], {**route["answer"], "$defs": written["$defs"]})
        return body["data"]

    def behind(self, page):
        return [(task["key"].rpartition(":")[2], task["says"]) for task in self.ask(page)["tasks"]]


@pytest.fixture
def mac(tmp_path, edition, monkeypatch):
    return Mac(tmp_path, edition, monkeypatch)


def landed(entry_id, at=NOW - DAY, how="done"):
    return Ended(BILLING, "C1", entry_id, None, None, None, at, how)


class TestTheThreeWays:
    @pytest.mark.parametrize("increment, opened", [
        ("DEC_BILL#1", ("design/first", "DEC_BILL_I1")),
        ("DEC_BILL#2", ("design/bill", "DEC_BILL")),
        ("DEC_BILL#1-2", ("design/first", "DEC_BILL_I1")),
        ("DEC_GONE#1", None), (None, None),
    ])
    def test_the_need_of_its_increment(self, mac, increment, opened):
        mac.line(entry("Q1", ref="A label", increment=increment))
        assert mac.design("Q1") == opened

    @pytest.mark.parametrize("fields", [{"ref": "IDEA_2"}, {"ref": "A label", "serves": "IDEA_2"}])
    def test_the_needs_its_item_says_decide_it(self, mac, fields):
        mac.items = {"IDEA_2": Item("Remind", OPEN_ITEM, ("DEC_GONE", "DEC_REMIND", "COMP_1"))}
        mac.line(entry("Q1", **fields))
        assert mac.design("Q1") == ("reminders", "DEC_REMIND")
        assert mac.behind("parts") == [("Q1", "On the line.")]

    def test_the_pages_its_landing_changed(self, mac):
        mac.changed = {COMMIT: ["docs/parts.rst", "docs/new.rst", "other/index.rst",
                                "docs/design/bill.rst"]}
        mac.line(entry("Q1", state="done", session="s1"), landings={f"{BILLING}|s1": COMMIT})
        assert mac.design("Q1") == ("parts", None)
        assert mac.behind("design/bill") == [("Q1", "It landed.")]
        assert mac.behind("index") == []

    def test_a_page_that_only_leads_to_others_or_holds_items_says_how_nothing_is_built(self, mac):
        """Nearly every landing changes such pages."""
        mac.items = {"IDEA_8": Item("Print", OPEN_ITEM, ())}
        mac.changed = {COMMIT: ["docs/index.rst", "docs/backlog.rst", "docs/parts.rst"],
                       "b" * 40: ["docs/index.rst", "docs/backlog.rst"]}
        mac.line(entry("Q1", ref="A label", state="done", session="s1"),
                 entry("Q2", ref="A label", state="done", session="s2"),
                 landings={f"{BILLING}|s1": COMMIT, f"{BILLING}|s2": "b" * 40})
        assert mac.design("Q1") == ("parts", None) and mac.design("Q2") is None
        assert mac.behind("index") == mac.behind("backlog") == []

    def test_one_that_leads_to_others_and_has_a_need_of_its_own_is_a_design(self, tmp_path,
                                                                           monkeypatch):
        whole = Edition(make(tmp_path / "made", pages=PAGES, touched={}, needs=[
            {**NEEDS[0], "id": "SYS", "docname": "index"}]))
        mac = Mac(tmp_path, whole, monkeypatch)
        mac.changed = {COMMIT: ["docs/index.rst"]}
        mac.line(entry("Q1", state="done", session="s1"), landings={f"{BILLING}|s1": COMMIT})
        assert mac.design("Q1") == ("index", None)

    def test_the_first_that_names_a_page_that_has_landed_is_taken_alone(self, mac):
        mac.items = {"IDEA_2": Item("Remind", OPEN_ITEM, ("DEC_REMIND",))}
        mac.changed = {COMMIT: ["docs/parts.rst"]}
        mac.line(entry("Q1", ref="IDEA_2", increment="DEC_BILL#1", state="done", session="s1"),
                 entry("Q2", ref="IDEA_2", increment="DEC_GONE#1", state="done", session="s2"),
                 landings={f"{BILLING}|s1": COMMIT, f"{BILLING}|s2": COMMIT})
        assert mac.design("Q1") == ("design/first", "DEC_BILL_I1")
        assert mac.design("Q2") == ("reminders", "DEC_REMIND")
        assert mac.behind("parts") == [] and mac.asked == []

    def test_a_need_whose_page_is_not_there_is_none(self, mac):
        mac.items = {"IDEA_2": Item("Remind", OPEN_ITEM, ("DEC_ASTRAY",))}
        mac.line(entry("Q1", ref="IDEA_2"))
        assert mac.design("Q1") is None

    def test_one_that_was_joined_and_one_that_is_suggested(self, mac):
        mac.items = {"IDEA_2": Item("Remind", OPEN_ITEM, ("DEC_REMIND",)),
                     "IDEA_3": Item("Print", OPEN_ITEM, ("DEC_REMIND",))}
        mac.line(entry("Q1", ref="IDEA_2", state="done", reason="the rest is carried by Q9"),
                 proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3", "title": "Print",
                             "brief": None, "mode": None, "since": None}])
        assert mac.design("Q1") == ("reminders", "DEC_REMIND")
        assert mac.behind("reminders") == [("IDEA_3", "A suggestion."),
                                           ("Q1", "Another task does its work too.")]


class TestWhatALandingChanged:
    def line(self, mac, *commits):
        mac.line(*(entry(f"Q{n}", state="done", session=f"s{n}") for n in range(len(commits))),
                 landings={f"{BILLING}|s{n}": commit for n, commit in enumerate(commits)})

    def test_git_is_asked_of_a_commit_once(self, mac):
        mac.changed = {COMMIT: ["docs/parts.rst"]}
        self.line(mac, COMMIT)
        for _ in range(3):
            assert mac.design("Q0") == ("parts", None) and mac.behind("parts")
        assert mac.asked == [(mac.root, [COMMIT])]

    def test_git_is_asked_once_for_all_landings_of_a_look(self, mac):
        """Those it cannot name are among them, and are asked about again with the next look."""
        commits = [letter * 40 for letter in "abcdef"]
        mac.changed = {commit: ["docs/parts.rst"] for commit in commits[:4]}
        self.line(mac, *commits, None, commits[0])
        assert len(mac.behind("parts")) == 5
        assert [set(asked) for _, asked in mac.asked] == [set(commits)]
        assert len(mac.asked[0][1]) == 6                        # each once
        mac.changed[commits[5]] = ["docs/parts.rst"]
        assert len(mac.behind("parts")) == 6
        assert [set(asked) for _, asked in mac.asked[1:]] == [set(commits[4:])]

    def test_where_the_documents_lie_is_asked_once_for_each_build(self, mac, monkeypatch):
        """What a landing changed is named from the documents' folder, which another build may have elsewhere."""
        asked, commits = [], ["a" * 40, "b" * 40]
        monkeypatch.setattr(sources, "landed", lambda root: asked.append(root) or mac.source)
        mac.changed = {commits[0]: ["docs/parts.rst"], commits[1]: ["manual/parts.rst"]}
        self.line(mac, *commits)
        for _ in range(3):
            assert mac.behind("parts") == [("Q0", "It landed.")]
        assert len(asked) == 1
        mac.source, mac.made_of = sources.Source(mac.root, "manual", Path("python"), "", "c2"), "c2"
        for _ in range(3):
            assert mac.behind("parts") == [("Q1", "It landed.")]
        assert len(asked) == 2

    def test_a_project_git_cannot_place_now_is_asked_about_again(self, mac, monkeypatch):
        mac.changed = {COMMIT: ["docs/parts.rst"]}
        self.line(mac, COMMIT)
        with monkeypatch.context() as patched:
            patched.setattr(git, "toplevel", lambda path: None)
            assert mac.design("Q0") is None and mac.asked == []
        assert mac.design("Q0") == ("parts", None)

    def test_what_git_could_not_say_is_asked_again(self, mac):
        self.line(mac, COMMIT)
        assert mac.design("Q0") is None
        mac.changed = {COMMIT: ["docs/parts.rst"]}
        assert mac.design("Q0") == ("parts", None)

    def test_a_landing_whose_commit_was_not_kept(self, mac):
        self.line(mac, None)
        assert mac.design("Q0") is None and mac.asked == []

    def test_documents_that_are_the_whole_project(self, mac):
        mac.source = sources.Source(mac.root, ".", Path("python"), "", "c1")
        mac.changed = {COMMIT: ["parts.rst"]}
        self.line(mac, COMMIT)
        assert mac.design("Q0") == ("parts", None)

    def test_documents_of_another_repository_are_changed_by_no_landing(self, mac, tmp_path):
        mac.source = sources.Source(tmp_path / "store", "docs", Path("python"), "", "c1")
        mac.changed = {COMMIT: ["docs/parts.rst"]}
        self.line(mac, COMMIT)
        assert mac.design("Q0") is None and mac.behind("parts") == [] and mac.asked == []

    def test_documents_nobody_finds_now(self, mac, monkeypatch):
        def none(root):
            raise sources.NotReadable("no-tools")

        mac.changed = {COMMIT: ["docs/parts.rst"]}
        self.line(mac, COMMIT)
        with monkeypatch.context() as patched:
            patched.setattr(sources, "landed", none)
            assert mac.design("Q0") is None
        assert mac.design("Q0") == ("parts", None)

    def test_out_of_a_real_repository(self, tmp_path, edition, monkeypatch):
        root = tmp_path / "shop"
        (root / "docs/architecture").mkdir(parents=True)
        write_manifest(root, {"version": 1, "project": {"name": "Shop"}})
        (root / "docs/conf.py").write_text("project = 'Shop'\n")
        (root / "docs/parts.rst").write_text("Parts\n=====\n")
        python = root / "docs/.venv/bin/python"
        python.parent.mkdir(parents=True)
        python.touch()
        for argv in (["init", "-q", "-b", "main"], ["add", "docs/conf.py", "docs/parts.rst"],
                     ["-c", "user.name=A", "-c", "user.email=a@example.com", "commit", "-qm", "x"]):
            subprocess.run(["git", *argv], cwd=root, check=True)
        commit = git.resolve_commit(root, "HEAD")
        machine = billing([entry("Q1", state="done", session="s1")],
                          landings={f"{BILLING}|s1": commit})
        monkeypatch.setattr(sources, "_tools", lambda srcdir: (python, ""))
        pages = TaskPages(machine.read, lambda key: (
            Registered(BILLING, "Shop", 0, root), Reading(edition, "c1")), git.paths_of_commits)
        reads = machine.read()
        (action,) = pages.actions(reads.projects[0].task("Q1"), reads)
        assert action.opens.query == {"project": BILLING, "page": "parts"}


class TestTheButtonAndTheRow:
    def test_both_directions_agree(self, mac):
        mac.items = {"IDEA_2": Item("Remind", OPEN_ITEM, ("DEC_REMIND", "COMP_1")),
                     "IDEA_3": Item("Print", OPEN_ITEM, ())}
        mac.changed = {COMMIT: ["docs/reminders.rst"]}
        mac.line(entry("Q1", ref="IDEA_2"), entry("Q2", ref="IDEA_3"),
                 entry("Q3", ref="IDEA_3", increment="DEC_BILL#1-2"),
                 entry("Q4", ref="IDEA_3", state="done", session="s4"),
                 landings={f"{BILLING}|s4": COMMIT})
        behind = {page: {key for key, _ in mac.behind(page)} for page in PAGES}
        assert behind == {"index": set(), "design/bill": {"Q3"}, "design/first": {"Q3"},
                          "parts": {"Q1"}, "reminders": {"Q1", "Q4"}, "backlog": set()}
        for number in range(1, 5):
            opened = mac.design(f"Q{number}")
            assert (opened is None) == all(f"Q{number}" not in keys for keys in behind.values())
            assert opened is None or f"Q{number}" in behind[opened[0]]

    def test_it_stands_on_every_kind_of_stop_that_names_it(self, mac):
        assert {kind.id for kind in KINDS if "design" in kind.actions} == {
            "asks", "reopening", "stuck", "running", "quiet", "waits", "offer", "ready", "failed",
            "finished"}
        action = {"design": ("design", "Read its design")}
        given = {"increment": "DEC_BILL#1"}
        mac.line(entry("Q1", state="done", session="s0", **given),
                 entry("Q2", state="failed", **given), entry("Q3", state="started", session="s1",
                                                             **given),
                 entry("Q4", **given), entry("Q5", unmet=[("Q4", "pending")], **given),
                 entry("Q6", mode="propose", **given), current=[start("Q3")], rows=[row("s1")])
        reads = mac.reads()
        kinds = set()
        for number in range(1, 7):
            shown = stopsheet.sheet(reads, f"{BILLING}|stop:Q{number}",
                                    lambda subject: mac.pages.actions(subject, reads))
            assert action["design"] in [(one.id, one.words) for one in shown.actions], number
            kinds.add(shown.kind)
        assert kinds == {"finished", "failed", "running", "ready", "waits", "offer"}

    def test_the_row_on_a_tasks_own_screen(self, mac):
        mac.line(entry("Q3", state="started", session="s1", increment="DEC_BILL#1"),
                 current=[start("Q3")], rows=[row("s1"), row("s2")])
        reads = mac.reads()
        one, other = reads.projects[0].sessions
        assert list(mac.pages.steps(one, reads)) == [Step(
            "Read its design", "The page in the Library it is built from.",
            Action("design", "Read its design", None, Opens("screen", "page", {
                "project": BILLING, "page": "design/first", "place": "DEC_BILL_I1"}), None))]
        assert list(mac.pages.actions(one, reads)) == [step.action for step in
                                                       mac.pages.steps(one, reads)]
        # A task nobody put on the line names nothing.
        assert list(mac.pages.steps(other, reads)) == []

    def test_the_task_a_conversation_works_on_now_goes_first(self, mac):
        mac.line(entry("Q1", state="started", session="s1", increment="DEC_BILL#1"),
                 entry("Q2", state="done", session="s1", increment="DEC_REMIND#1"),
                 entry("Q3", state="done", session="s2", increment="DEC_BILL#1"),
                 entry("Q4", state="done", session="s2", increment="DEC_REMIND#1"),
                 current=[start("Q1")], rows=[row("s1"), row("s2")])
        reads = mac.reads()
        assert [action.opens.query["page"] for session in reads.projects[0].sessions
                for action in mac.pages.actions(session, reads)] == ["design/first", "reminders"]

    def test_it_is_not_drawn_where_the_library_has_no_page_to_open(self, mac):
        mac.line(entry("Q1", increment="DEC_BILL#1"))
        reads = mac.reads()
        task = reads.projects[0].task("Q1")
        here = slots.Contribution("oracle-documents", actions=mac.pages.actions, screens=("page",))
        assert len(slots.actions([here], task, reads)) == 1
        mac.landings = False
        assert slots.actions([here], task, reads) == ()

    def test_a_page_that_is_replaced_while_it_is_read(self, mac, monkeypatch):
        mac.line(entry("Q1", increment="DEC_BILL#1"))
        good, gone = mac.edition, Edition(mac.root / "gone")
        given = iter([gone, good])
        monkeypatch.setattr(mac.pages, "_landed", lambda key: (
            Registered(BILLING, "Billing", 0, mac.root), Reading(next(given), "c1")))
        assert mac.design("Q1") == ("design/first", "DEC_BILL_I1")
        given = iter([gone, gone])
        assert mac.design("Q1") is None
        given = iter([gone])
        with pytest.raises(Gone):       # the Library asks once more, as for each of its routes
            mac.pages.behind(Call(None, {}, {"project": BILLING, "page": "index"}, None, b"",
                                  lambda: NOW))


class TestTheTasksBehindAPage:
    def test_each_as_it_stands_what_is_open_first_then_the_newest(self, mac):
        given = {"increment": "DEC_BILL#1"}
        mac.line(entry("Q1", state="done", session="s1", **given),
                 entry("Q2", state="failed", session="s2", **given),
                 entry("Q3", state="done", session="s3", **given),
                 entry("Q4", state="done", session="s4", **given),
                 entry("Q5", state="done", **given),
                 entry("Q6", state="started", session="s6", **given),
                 entry("Q7", mode="propose", **given), entry("Q8", **given), entry("Q9", **given),
                 ends={"Q1": landed("Q1", NOW - 40 * DAY), "Q2": landed("Q2", NOW - 3 * DAY, "failed"),
                       "Q3": landed("Q3", NOW - 2 * DAY)})
        said = mac.ask("design/first")
        assert [(one["key"].rpartition(":")[2], one["says"]) for one in said["tasks"]] == [
            ("Q6", "Being worked on."), ("Q8", "On the line."), ("Q9", "On the line."),
            ("Q7", "A suggestion."), ("Q3", "It landed 2 days ago."),
            ("Q2", "It did not finish."), ("Q1", "It landed on 6 Nov."), ("Q5", "It is finished."),
            ("Q4", "It landed.")]
        assert (said["shown"], said["more"]) == (3, "6 more")
        assert said["tasks"][0]["title"] == "Import the invoices"

    def test_one_that_landed_and_is_only_cleared_away(self, mac):
        mac.line(entry("Q1", state="done", session="s1", increment="DEC_BILL#1"),
                 entry("Q2", state="started", session="s2", increment="DEC_BILL#1"),
                 current=[start("Q2", "s2")], ends={"Q1": landed("Q1")},
                 rows=[row("s2", signals=[{"kind": "teardown_pending", "cause": "", "alert": False}])])
        assert mac.behind("design/first") == [("Q2", "It landed."), ("Q1", "It landed yesterday.")]

    def test_it_opens_its_stop_on_the_line(self, mac):
        mac.line(entry("Q1", increment="DEC_BILL#1"))
        (one,) = mac.ask("design/first")["tasks"]
        assert one["key"] == f"{BILLING}|stop:Q1"
        assert one["opens"] == {"kind": "screen", "to": "project",
                                "query": {"project": BILLING, "stop": f"{BILLING}|stop:Q1"}}

    def test_a_page_nobody_works_from_and_three_without_more(self, mac):
        mac.line(*(entry(f"Q{n}", increment="DEC_BILL#1") for n in range(3)))
        assert mac.ask("index") == {"tasks": [], "shown": 3, "more": None}
        assert mac.ask("design/first")["more"] is None

    def test_what_is_not_there_and_what_cannot_be_read(self, mac):
        mac.line(entry("Q1", increment="DEC_BILL#1"))
        assert mac.ask("nowhere", 404) == "There is no such page in these documents."
        assert mac.ask("index", 404, project="/x") == "This project is not registered on this Mac."
        mac.landings = False
        assert mac.ask("index", 404) == "There is no such page in these documents."
        mac.machine = type(mac.machine)(
            {"key": BILLING, "name": "Billing", "root": "/work/billing"}, unread={BILLING: "torn"})
        mac.landings = True
        assert mac.ask("index", 503) == "Which tasks are behind this page cannot be read now."

    def test_every_sentence_is_plain(self):
        for said in (tasks.READ_IT, tasks.BUILT_FROM, tasks.NOT_READ, *tasks.SENTENCES):
            assert plain(said), said

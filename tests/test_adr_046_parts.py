"""ADR-046 increment 3: an entry says what its work changes (D1 to D3).

A part is a file, a folder, a pattern or a thing. Two parts overlap when one could hold
the other, judged on the safe side: no pair that shares a file is ever called free, which
is checked here against a real tree and not only by hand-picked pairs. A common file does
not count, unless something else is shared too. The queue keeps ``parts``, or ``looked``,
the reason nobody can say them.
"""

from __future__ import annotations

import ast
import fnmatch
import glob
import itertools
import json
import posixpath
import subprocess
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
import yaml

from invariant.cli.main import build_parser, main, project_common_files
from invariant.core import commonfiles, parts
from invariant.core import queue as queue_record
from invariant.core.errors import GateFailure, ManifestError, UsageError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.parts import Common
from invariant.core.store import JsonStore, PreservesUnknownKeys
from invariant.domains.queue import QueueDomain

NFC = unicodedata.normalize("NFC", "docs/Café.rst")
NFD = unicodedata.normalize("NFD", "docs/Café.rst")


# -- one part -----------------------------------------------------------------


class TestAPart:
    @pytest.mark.parametrize("written, kept", [
        ("src/app/store.py", "src/app/store.py"),
        ("./src/app/store.py", "src/app/store.py"),
        ("src//app///store.py", "src/app/store.py"),
        ("src/x/../app/./store.py", "src/app/store.py"),
        ("  src/app/store.py ", "src/app/store.py"),
        ("src/app/reports/", "src/app/reports/"),
        ("src/app/reports//", "src/app/reports/"),
        ("src/app/reports/**", "src/app/reports/"),
        ("src/app/reports/**/*", "src/app/reports/"),
        ("src/app/report_*.py", "src/app/report_*.py"),
        ("./src/app/report_?.py", "src/app/report_?.py"),
        ("src/app/[ab]*.py", "src/app/[ab]*.py"),
        ("web/{{ name }}/page.py", "web/{{ name }}/page.py"),
        ("thing:simulator", "thing:simulator"),
        ("Thing: port-8080", "thing:port-8080"),
    ])
    def test_is_kept_in_one_spelling(self, written, kept):
        assert parts.check(written) == kept
        assert parts.check(kept) == kept

    @pytest.mark.parametrize("written, why", [
        ("", "empty"), ("   ", "empty"),
        ("/etc/hosts", "outside"), ("//server/x", "outside"), ("~/notes.md", "outside"),
        ("../other/x.py", "outside"), ("src/../../x.py", "outside"),
        (".", "any file"), ("./", "any file"), ("src/..", "any file"),
        ("*", "any file"), ("**", "any file"), ("*.py", "any file"), ("**/x.py", "any file"),
        ("./*.py", "any file"), ("src/../*.py", "any file"), ("?rc/x.py", "any file"),
        ("[s]rc/x.py", "any file"), ("/*", "outside"),
        ("src/*/../x.py", "wildcard"), ("src/**/../x.py", "wildcard"),
        ("src/a,b.py", "comma"), ("src/{a,b}.py", "comma"), ("src/{a", "brace"),
        ("b}.py", "brace"), ("src\\app.py", "backslash"), ("src/a\\*b", "backslash"),
        ("C:/x.py", "colon"), ("device:phone", "colon"), ("src/a:b", "colon"),
        ("thing:", "one word"), ("thing: ", "one word"), ("thing:my phone", "one word"),
        ("thing:sim*", "one word"), ("thing:a/b", "one word"), ("thing:a:b", "one word"),
        ("src/a\u200bb.py", "seen"), ("src/a\tb.py", "seen"), ("src/a\u00a0b.py", "seen"),
    ])
    def test_that_names_nothing_a_task_could_change_is_refused(self, written, why):
        with pytest.raises(UsageError, match=why):
            parts.check(written)


# -- two parts ----------------------------------------------------------------

OVERLAPPING = [
    ("src/app/store.py", "src/app/store.py"),
    ("src/app/store.py", "SRC/App/Store.PY"),
    ("src/app/store.py", "./src//app/x/../store.py"),
    ("src/app/store.py", "src/app/"),
    ("src/app/store.py", "src/app"),
    ("src/app/", "src/app"),
    ("src/", "src/app/reports/"),
    ("src/app/report_a.py", "src/app/report_*.py"),
    ("src/app/", "src/app/report_*.py"),
    ("src/app", "src/app/*"),
    ("src/app/", "src/ap*"),
    ("src/app/report_*.py", "src/app/rep*"),
    ("src/app/report_*.py", "src/app/report_*.txt"),
    ("src/app/report_[ab].py", "src/app/report_a.py"),
    ("web/[slug]/page.py", "web/[slug]/page.py"),
    ("web/[slug]/page.py", "web/"),
    ("thing:simulator", "thing:Simulator"),
    (NFC, NFD),
    (NFC, "docs/cafe*"),
    (NFD, unicodedata.normalize("NFC", "docs/CAFÉ*")),
]
FREE = [
    ("src/app/store.py", "src/app/store.pyi"),
    ("src/app/store.py", "src/app/stores/"),
    ("src/app", "src/apple.py"),
    ("src/app/", "src/apple.py"),
    ("src/app/reports/", "src/app/report_*.py"),
    ("src/app/report_*.py", "src/app/store.py"),
    ("src/app/report_*.py", "src/cli/report_*.py"),
    ("src/app/rep", "src/app/report_*.py"),
    ("thing:simulator", "thing:phone"),
    ("thing:simulator", "simulator"),
    ("thing:simulator", "t*"),
]


class TestTwoParts:
    @pytest.mark.parametrize("one, other", OVERLAPPING)
    def test_overlap_both_ways_round(self, one, other):
        assert parts.overlap([one], [other])
        assert parts.overlap([other], [one])

    @pytest.mark.parametrize("one, other", FREE)
    def test_are_free_both_ways_round(self, one, other):
        assert parts.overlap([one], [other]) == ()
        assert parts.overlap([other], [one]) == ()

    def test_what_is_shared_is_said_by_the_narrower_name_once(self):
        mine = ["src/app/", "docs/index.rst", "src/"]
        theirs = ["src/app/store.py", "docs/", "thing:phone"]
        assert parts.overlap(mine, theirs) == ("src/app/store.py", "docs/index.rst")
        assert set(parts.overlap(theirs, mine)) == {"src/app/store.py", "docs/index.rst"}

    def test_an_empty_list_shares_nothing(self):
        assert parts.overlap([], ["src/"]) == () == parts.overlap(["src/"], [])

    @pytest.mark.parametrize("odd", [
        "", "/tmp/x", "../x", "*", "src/*/../x", "~/x", ".", "comp:STORE", "\u0301*",
    ])
    def test_what_cannot_be_read_overlaps_every_file_and_no_thing(self, odd):
        if odd == "comp:STORE":
            # A spelling of a newer build, or a real file with that name: a path.
            assert parts.overlap([odd], ["comp:store"])
            return
        assert parts.overlap([odd], ["src/app/store.py"])
        assert parts.overlap(["docs/"], [odd])
        assert parts.overlap([odd], ["thing:phone"]) == ()

    def test_accents_that_change_places_do_not_free_a_pattern(self):
        assert parts.overlap(["docs/e\u0301*"], ["docs/e\u0301\u0323x.rst"])


# -- against a real tree ------------------------------------------------------

TREE = (
    "README.md", "docs/index.rst", "docs/Café.rst", "docs/rules/core.yaml",
    "docs/rules/index.rst", "src/apple.py", "src/app/store.py", "src/app/Store_old.py",
    "src/app/report_a.py", "src/app/report_b.py", "src/app/reports/one.py",
    "src/app/reports/deep/two.py", "src/cli/main.py", "src/cli/other.py",
    "web/[slug]/page.py", "web/s/page.py",
)
COMMONS = (
    Common(),
    Common(files=("src/cli/main.py",)),
    Common(files=("docs/", "src/cli/main.py"), strict=("docs/rules/core.yaml",)),
    Common(files=("src/app", "README.md"), strict=("src/app/reports/deep/two.py",)),
)


def key(name: str) -> str:
    return unicodedata.normalize("NFD", unicodedata.normalize("NFD", name).casefold())


def under(name: str, folder: str) -> bool:
    return key(name) == key(folder) or key(name).startswith(key(folder).rstrip("/") + "/")


def spellings() -> list[str]:
    """Every way a person might write the files and folders of :data:`TREE`."""
    folders = sorted({str(p) for f in TREE for p in Path(f).parents if str(p) != "."})
    found: list[str] = []
    for name in (*TREE, *folders):
        head, _, tail = name.rpartition("/")
        slash = f"{head}/" if head else ""
        found += [name, f"./{name}", name.replace("/", "//"), name.upper(),
                  unicodedata.normalize("NFD", name), f"{slash}x/../{tail}",
                  f"{name}*", f"{name[:-1]}?", f"{slash}{tail[:2]}*",
                  f"{slash}[{tail[0]}]{tail[1:]}"]
    for name in folders:
        found += [f"{name}/", f"{name}/**", f"{name}/*", f"{name}/**/*.py", f"{name}/*/*"]
    found += ["src/new.py", "src/app/new/", "thing:simulator", "thing:Simulator", "thing:phone"]
    kept = []
    for text in dict.fromkeys(found):
        try:
            kept.append(parts.check(text))
        except UsageError:
            continue
        kept.append(text)
    return list(dict.fromkeys(kept))


def named_by(text: str, root: Path) -> frozenset[str]:
    """Every file of the tree ``text`` could mean, by whoever reads it most widely: as a
    plain path, as a folder, as a shell's pattern and as one whose ``*`` crosses folders."""
    if text.lower().startswith("thing:"):
        return frozenset({text.lower()})
    plain = posixpath.normpath(text)
    found = {f for f in TREE if under(f, plain) or fnmatch.fnmatchcase(key(f), key(plain))}
    for hit in glob.glob(text, root_dir=root, recursive=True):
        found |= {f for f in TREE if under(f, posixpath.normpath(hit))}
    return frozenset(found)


class TestAgainstARealTree:
    def test_no_pair_that_shares_a_file_is_called_free(self, tmp_path):
        for name in TREE:
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / name).write_text("", encoding="utf-8")
        named = {text: named_by(text, tmp_path) for text in spellings()}
        assert len(named) > 150 and set().union(*named.values()) >= set(TREE)
        wrong, free = [], 0
        for common in COMMONS:
            passed = {f for f in TREE if any(under(f, c) for c in common.files)
                      and not any(under(f, s) for s in common.strict)}
            for (one, mine), (other, theirs) in itertools.combinations_with_replacement(
                    named.items(), 2):
                there = parts.overlap([one], [other], common)
                back = parts.overlap([other], [one], common)
                if bool(there) != bool(back) or (mine & theirs - passed and not there):
                    wrong.append((one, other, common, sorted(mine & theirs - passed)))
                free += not there
        assert wrong == []
        assert free > 1000, "a function that calls everything taken would pass as well"


# -- common files -------------------------------------------------------------


class TestACommonFile:
    COMMON = Common(files=("src/cli/main.py", "docs/pages/"), strict=("docs/pages/rules.yaml",))

    @pytest.mark.parametrize("one, other", [
        ("src/cli/main.py", "src/cli/main.py"),
        ("src/cli/main.py", "src/cli/"),
        ("src/cli/main.py", "src/cli/m*"),
        ("docs/pages/one.rst", "docs/pages/one.rst"),
        ("docs/pages/a/", "docs/"),
        ("docs/pages/a*", "docs/pages/"),
    ])
    def test_does_not_count(self, one, other):
        assert parts.overlap([one], [other])
        assert parts.overlap([one], [other], self.COMMON) == ()
        assert parts.overlap([other], [one], self.COMMON) == ()

    @pytest.mark.parametrize("one, other", [
        ("src/cli/", "src/cli/"),
        ("src/cli/", "src/cli/m*"),
        ("src/cli/m*", "src/cli/m*"),
        ("docs/", "docs/"),
        ("docs/pag*", "docs/pag*"),
        ("docs/pages/", "docs/pages/"),
        ("docs/pages/rules.yaml", "docs/pages/"),
        ("docs/pages/r*", "docs/pages/"),
    ])
    def test_frees_no_pair_that_shares_something_else(self, one, other):
        assert parts.overlap([one], [other], self.COMMON)
        assert parts.overlap([other], [one], self.COMMON)

    def test_frees_only_its_own_pair_of_a_list(self):
        both = ["src/cli/main.py", "src/app/store.py"]
        assert parts.overlap(both, both, self.COMMON) == ("src/app/store.py",)

    def test_that_is_a_pattern_or_a_thing_frees_nothing(self):
        loose = Common(files=("docs/*.rst", "thing:phone", "*"))
        for one in ("docs/index.rst", "docs/conf.py", "thing:phone"):
            assert parts.overlap([one], [one], loose)


# -- a project ----------------------------------------------------------------


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def settings(root: Path, common: Any = None, **more) -> None:
    chain = {} if common is None else {"oracle": {"chain": {"common_files": common}}}
    write(root / MANIFEST_RELPATH, yaml.safe_dump({
        "version": 1, "project": {"name": "toy", "ecosystems": ["python"]},
        "paths": {"docs": "docs/architecture"},
        "items": {"backend": "markdown", "path": "docs/backlog"},
        **chain, **more,
    }))


@pytest.fixture
def toy(tmp_path, monkeypatch):
    root = tmp_path / "toy"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    settings(root, ["src/cli/main.py"])
    for name in ("src/app/store.py", "src/app/reports/one.py", "src/cli/main.py",
                 "docs/architecture/overview.md", "web/[slug]/page.py"):
        write(root / name)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "start")
    monkeypatch.chdir(root)
    return root


def queue_file(root: Path) -> Path:
    return root / "docs/queue.json"


def entries(root: Path) -> list[dict]:
    return json.loads(queue_file(root).read_text(encoding="utf-8"))["entries"]


def ran(capsys, *argv: str) -> tuple[int, str, str]:
    code = main(["queue", *argv])
    said = capsys.readouterr()
    return code, said.out, said.err


def domain(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


# -- the record ---------------------------------------------------------------


class TestTheRecord:
    def test_the_fields_are_left_out_while_unset(self):
        queue = queue_record.Queue()
        queue.add("a", added_by="user")
        assert not {"parts", "looked"} & set(queue.to_dict()["entries"][0])

    def test_an_entry_has_its_parts_or_the_reason_or_neither(self):
        queue = queue_record.Queue()
        entry = queue.add("a", added_by="user", parts=["src/"])
        assert (entry.parts, entry.looked) == (["src/"], None)
        queue.declare("Q1", looked="it moves everything")
        assert (entry.parts, entry.looked) == (None, "it moves everything")
        queue.declare("Q1", parts=["docs/"])
        assert (entry.parts, entry.looked) == (["docs/"], None)
        queue.declare("Q1")
        assert (entry.parts, entry.looked) == (None, None)

    @pytest.mark.parametrize("held", [{"parts": "src/"}, {"parts": [1]}, {"parts": [" "]},
                                      {"looked": 3}, {"looked": " "}])
    def test_a_field_of_the_wrong_shape_is_refused(self, held):
        with pytest.raises(Exception, match=next(iter(held))):
            queue_record.parse({"version": 1, "entries": [{"id": "Q1", "ref": "a", **held}]})

    def test_an_empty_list_reads_as_nothing_said(self):
        queue = queue_record.parse(
            {"version": 1, "entries": [{"id": "Q1", "ref": "a", "parts": []}]})
        assert queue.entries[0].parts is None
        assert "parts" not in queue.to_dict()["entries"][0]

    def test_a_part_a_newer_build_wrote_is_read_and_kept(self):
        queue = queue_record.parse(
            {"version": 1, "entries": [{"id": "Q1", "ref": "a", "parts": ["comp:STORE"]}]})
        assert queue.to_dict()["entries"][0]["parts"] == ["comp:STORE"]

    def test_an_older_build_keeps_both(self, tmp_path, monkeypatch):
        """The entry as the build before this one declared it (BUG_061)."""

        @dataclass
        class OlderEntry(PreservesUnknownKeys):
            id: str
            ref: str
            added_by: str = "user"
            state: str = "queued"
            brief: str | None = None
            _extra: dict[str, Any] = field(default_factory=dict)

        path = tmp_path / "queue.json"
        queue = queue_record.Queue()
        queue.add("a", added_by="user", parts=["src/app/", "thing:phone"])
        queue.add("b", added_by="user", looked="it moves everything")
        queue_record.write_queue(path, queue)
        with monkeypatch.context() as older:
            older.setattr(queue_record, "Entry", OlderEntry)
            held = queue_record.read_queue(path)
            assert not hasattr(held.entries[0], "parts")
            held.entries[0].brief = "changed by the older build"
            held.move("Q2", 1)
            queue_record.write_queue(path, held)
        again = queue_record.read_queue(path)
        assert [e.id for e in again.entries] == ["Q2", "Q1"]
        assert again.entries[0].looked == "it moves everything"
        assert again.entries[1].parts == ["src/app/", "thing:phone"]


# -- the commands -------------------------------------------------------------


class TestQueueAdd:
    def test_parts_are_repeated_or_have_commas(self, toy, capsys):
        code, out, err = ran(capsys, "add", "a", "--parts", "src/app/store.py,./src//app/reports/",
                             "--parts", "thing:Phone", "--parts", "src/app/store.py", "--json")
        assert code == 0, err
        assert json.loads(out)["entry"]["parts"] == [
            "src/app/store.py", "src/app/reports/", "thing:Phone"]
        assert entries(toy)[0]["parts"] == ["src/app/store.py", "src/app/reports/", "thing:Phone"]

    def test_unknown_keeps_its_reason(self, toy, capsys):
        code, _out, err = ran(capsys, "add", "a", "--unknown", "--why", "it renames every module")
        assert code == 0, err
        assert entries(toy)[0]["looked"] == "it renames every module"
        assert "parts" not in entries(toy)[0]
        domain(toy).move("Q1", 1)
        domain(toy).link("Q1", None)
        assert domain(toy).list().entries[0].looked == "it renames every module"

    @pytest.mark.parametrize("more, code, said", [
        (["--parts", "/etc/hosts"], 2, "outside"),
        (["--parts", "src/app/,*.py"], 2, "any file"),
        (["--parts", ""], 2, "empty"),
        (["--parts", "src/app/,,docs/"], 2, "empty"),
        (["--parts", "src/{a,b}.py"], 2, "brace"),
        (["--parts", "src/someone@example.com/"], 1, "part"),
        (["--parts", "src/\napp"], 2, "one line"),
        (["--unknown"], 2, "--why"),
        (["--unknown", "--why", " "], 2, "empty"),
        (["--unknown", "--why", "ask someone@example.com"], 1, "reason"),
        (["--why", "no reason"], 2, "--unknown"),
        (["--parts", "src/", "--unknown", "--why", "x"], 2, "not both"),
    ])
    def test_a_refusal_writes_nothing(self, toy, capsys, more, code, said):
        got, _out, err = ran(capsys, "add", "a", *more)
        assert (got, said in err) == (code, True), err
        assert not queue_file(toy).exists()

    def test_private_content_is_not_repeated_in_the_refusal(self, toy, capsys):
        _code, out, err = ran(capsys, "add", "a", "--parts", "/x/someone@example.com")
        assert "someone@example.com" not in out + err

    def test_a_retry_has_the_parts_of_the_failed_entry(self, toy, capsys):
        queue = domain(toy)
        queue.add("a", parts=["src/app/"])
        queue.fail("Q1", "it broke")
        ran(capsys, "add", "a", "--retry-of", "Q1")
        assert entries(toy)[1]["parts"] == ["src/app/"]
        queue.fail("Q2", "it broke again")
        ran(capsys, "add", "a", "--retry-of", "Q2", "--unknown", "--why", "it grew")
        assert entries(toy)[2]["looked"] == "it grew" and "parts" not in entries(toy)[2]


class TestQueueParts:
    @pytest.fixture
    def queued(self, toy, capsys):
        domain(toy).add("a", parts=["src/app/"])
        return toy

    def test_the_whole_list_is_replaced(self, queued, capsys):
        code, out, err = ran(capsys, "parts", "Q1", "docs/architecture/", "thing:phone,src/app/store.py")
        assert code == 0, err
        assert entries(queued)[0]["parts"] == [
            "docs/architecture/", "thing:phone", "src/app/store.py"]
        assert "Q1 changes docs/architecture/, thing:phone, src/app/store.py" in out

    def test_an_entry_queued_earlier_can_say_that_nobody_knows(self, queued, capsys):
        code, out, _err = ran(capsys, "parts", "Q1", "--unknown", "--why", "it moves everything")
        assert code == 0 and "it moves everything" in out
        assert entries(queued)[0]["looked"] == "it moves everything"
        assert "parts" not in entries(queued)[0]

    def test_clear_forgets_both(self, queued, capsys):
        assert ran(capsys, "parts", "Q1", "--clear")[0] == 0
        assert not {"parts", "looked"} & set(entries(queued)[0])
        domain(queued).declare("Q1", unknown="it moves everything")
        assert ran(capsys, "parts", "Q1", "--clear", "--json")[0] == 0
        assert not {"parts", "looked"} & set(entries(queued)[0])

    @pytest.mark.parametrize("argv, code, said", [
        (["Q1"], 2, "--clear"),
        (["Q1", "docs/", "--clear"], 2, "only one of the three"),
        (["Q1", "--clear", "--unknown", "--why", "x"], 2, "only one of the three"),
        (["Q1", "docs/", "--unknown", "--why", "x"], 2, "one of"),
        (["Q1", "--clear", "--why", "x"], 2, "--unknown"),
        (["Q1", "docs/", "../x"], 2, "outside"),
        (["Q9", "docs/"], 2, "Q9"),
    ])
    def test_a_refusal_writes_nothing(self, queued, capsys, argv, code, said):
        before = queue_file(queued).read_bytes()
        got, _out, err = ran(capsys, "parts", *argv)
        assert (got, said in err) == (code, True), err
        assert queue_file(queued).read_bytes() == before

    @pytest.mark.parametrize("state", ["started", "done", "failed"])
    def test_only_a_queued_entry_takes_them(self, queued, capsys, state):
        domain(queued).mark("Q1", state)
        before = queue_file(queued).read_bytes()
        code, _out, err = ran(capsys, "parts", "Q1", "docs/")
        assert code == 2 and state in err
        assert queue_file(queued).read_bytes() == before

    def test_the_list_shows_them(self, queued, capsys):
        domain(queued).add("b", unknown="it moves everything")
        domain(queued).add("c")
        out = ran(capsys, "list")[1]
        assert "(parts src/app/)" in out
        assert "(parts not known: it moves everything)" in out
        assert "parts" not in next(line for line in out.splitlines() if " c " in line)
        held = json.loads(ran(capsys, "list", "--json")[1])["entries"]
        assert held[0]["parts"] == ["src/app/"] and held[1]["looked"] == "it moves everything"


class TestWhatIsSaid:
    def test_a_part_that_is_not_there_yet_is_said_not_refused(self, toy, capsys):
        code, out, _err = ran(
            capsys, "add", "a", "--parts",
            "src/new.py,src/app/store.py,src/n*.py,src/app/st*,web/[slug]/page.py,thing:phone",
            "--json")
        assert code == 0
        assert json.loads(out)["told"] == [
            "src/new.py is not there yet", "src/n*.py is not there yet"]

    def test_a_common_file_is_said_to_keep_nobody_waiting(self, toy):
        queue = domain(toy)
        queue.add("a", parts=["src/cli/main.py", "src/cli/", "docs/architecture/overview.md"])
        assert [t.split(" ")[0] for t in queue.told] == [
            "src/cli/main.py", "docs/architecture/overview.md"]
        assert all("common file" in t for t in queue.told)

    def test_a_path_through_a_link_is_kept_with_the_place_it_leads_to(self, toy):
        (toy / "lib").symlink_to("src/app", target_is_directory=True)
        (toy / "NOTES.md").symlink_to("docs/architecture/overview.md")
        (toy / "away").symlink_to(toy.parent)
        entry = domain(toy).add("a", parts=["lib/store.py", "lib/re*", "NOTES.md", "away/x.py"])
        assert entry.parts == ["lib/store.py", "src/app/store.py", "lib/re*", "src/app/re*",
                               "NOTES.md", "docs/architecture/overview.md", "away/x.py"]
        assert parts.overlap(entry.parts, ["src/app/reports/"])


# -- the setting --------------------------------------------------------------


class TestTheSetting:
    def test_it_is_empty_by_default_and_kept_as_a_part_is(self, toy):
        settings(toy)
        assert Manifest.locate(toy).get("oracle.chain.common_files") == []
        settings(toy, ["./src//cli/main.py", "docs/"])
        assert Manifest.locate(toy).get("oracle.chain.common_files") == [
            "./src//cli/main.py", "docs/"]

    @pytest.mark.parametrize("value, said", [
        ("src/cli/main.py", "list"), ({"a": 1}, "list"), ([3], "3"), ([None], "None"),
        (["/etc/x"], "outside"), (["*.py"], "any file"), ([""], "empty"),
        (["src/*.py"], "pattern"), (["thing:phone"], "thing"),
        ([".claude/invariant.yaml"], "never"), (["./.claude//invariant.yaml"], "never"),
        (["rules/ruleset.yaml"], "never"), (["rules/baseline.txt"], "never"),
    ])
    def test_a_value_it_cannot_act_on_is_refused_by_name(self, toy, value, said):
        settings(toy, value, guidelines={"ruleset": "rules/ruleset.yaml",
                                         "baseline": "rules/baseline.txt"})
        with pytest.raises(ManifestError, match=r"oracle\.chain\.common_files") as refused:
            Manifest.locate(toy)
        assert said in str(refused.value)

    def test_a_folder_that_holds_the_ruleset_is_taken_and_the_ruleset_stays_strict(self, toy):
        settings(toy, ["rules/"], guidelines={"ruleset": "rules/ruleset.yaml"})
        common = commonfiles.common_files(Manifest.locate(toy))
        assert parts.overlap(["rules/a.md"], ["rules/a.md"], common) == ()
        assert parts.overlap(["rules/ruleset.yaml"], ["rules/ruleset.yaml"], common)


class TestTheCommonFilesOfAProject:
    @pytest.fixture
    def documented(self, toy):
        settings(
            toy, ["src/cli/main.py"],
            docs={"format": "sphinx", "needs": {"srcdir": "docs"}},
            items={"backend": "markdown", "path": "docs/backlog", "closed_path": "docs/closed"},
            guidelines={"ruleset": "docs/guidelines/ruleset.yaml",
                        "baseline": "docs/guidelines/baseline.txt"},
            agents={"overlays": {"feature-architect": "docs/agents/architect.yaml"}},
        )
        write(toy / "docs/conf.py")
        write(toy / "docs/guidelines/ruleset.yaml", "version: 1\nrules: []\n")
        return Manifest.locate(toy)

    @pytest.mark.parametrize("name", [
        "docs/backlog/BUG_001.md", "docs/closed/BUG_000.md", "docs/architecture/overview.md",
        "docs/decisions/ADR-001.rst", "docs/plan.rst", "docs/guidelines/checklist.rst",
        "docs/guidelines/signed-rulings.jsonl", "docs/sweeps/one.json", "CLAUDE.md",
        ".claude/agents/feature-architect.md", "src/cli/main.py",
    ])
    def test_are_read_from_its_configuration(self, documented, name):
        assert parts.overlap([name], [name], project_common_files(documented)) == ()

    @pytest.mark.parametrize("name", [
        ".claude/invariant.yaml", "docs/guidelines/ruleset.yaml", "docs/guidelines/baseline.txt",
        "docs/agents/architect.yaml", "docs/conf.py", ".claude/agents/our-own.md",
        ".claude/settings.json", "src/cli/other.py", "docs/", "docs/guidelines/",
    ])
    def test_everything_else_stays_strict(self, documented, name):
        assert parts.overlap([name], [name], project_common_files(documented))

    def test_the_hosts_files_are_handed_in(self, documented):
        alone = commonfiles.common_files(documented)
        assert parts.overlap(["AGENTS.md"], ["AGENTS.md"], alone)
        told = commonfiles.common_files(
            documented, instruction_files=("AGENTS.md",), agent_files=("agents/one.md",))
        assert parts.overlap(["AGENTS.md", "agents/one.md"], ["AGENTS.md", "agents/"], told) == ()

    def test_a_folder_of_documents_that_holds_the_ruleset_keeps_it_strict(self, toy):
        settings(toy, paths={"docs": "docs"}, guidelines={"ruleset": "docs/rules/ruleset.yaml"})
        common = commonfiles.common_files(Manifest.locate(toy))
        assert parts.overlap(["docs/a.md"], ["docs/a.md"], common) == ()
        assert parts.overlap(["docs/rules/"], ["docs/rules/ruleset.yaml"], common)

    def test_what_a_store_keeps_is_no_file_of_the_repository(self, toy, tmp_path):
        manifest = Manifest.locate(toy)
        manifest.data["paths"]["docs"] = str(tmp_path / "store/docs")
        common = commonfiles.common_files(manifest)
        assert not any(str(tmp_path) in name for name in common.files)
        assert all(name for name in (*common.files, *common.strict))


# -- the plug-in --------------------------------------------------------------


class TestThePlugIn:
    HOME = Path(main.__code__.co_filename).parent / "commands/queue"

    def test_its_modules_import_nothing_of_invariant_but_themselves(self):
        assert sorted(self.HOME.glob("*.py"))
        for path in sorted(self.HOME.glob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ImportFrom):
                    assert node.level <= 1 and not (node.module or "").startswith("invariant"), path
                elif isinstance(node, ast.Import):
                    assert not any(n.name.startswith("invariant") for n in node.names), path

    def test_the_composition_root_imports_only_its_entry(self):
        source = (self.HOME.parents[1] / "main.py").read_text(encoding="utf-8")
        assert "from .commands import queue as queue_plugin" in source
        assert "commands.queue" not in source

    def test_the_command_is_registered(self):
        args = build_parser().parse_args(["queue", "parts", "Q1", "src/", "docs/"])
        assert (args.func.__name__, args.parts) == ("cmd_queue_parts", ["src/", "docs/"])


def test_a_refusal_of_private_content_is_a_gates(toy):
    with pytest.raises(GateFailure, match="queue part"):
        domain(toy).add("a", parts=["src/someone@example.com/"])

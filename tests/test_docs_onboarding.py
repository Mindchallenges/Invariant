"""ADR-016 increment 2: init's docs offers, `docs assess --plan`, `docs.onboarding`.

D4: interactive `init` offers, where `paths.docs` exists, to reuse it, to point
`paths.docs` at another repo path, or to use a store (ADR-014 `store init` or
`store link`), never touching the existing directory; then it assesses the
chosen location and, where there are gaps, offers all at once, incremental or
not now. Non-interactive `init` (`--dry-run`, `--json`, no terminal) writes
today's files, prompts for nothing and prints the assessment (ruling H).

D5 and ruling 9: all at once is a deliverable plan, one line per undocumented
area plus a missing-sections line, recorded by `docs assess --plan` on a
parked `docs`-lane session, and only once the base carries the manifest.

D9 and ruling 11: `docs.onboarding` is `off`, `incremental` or `all_at_once`,
refused by name otherwise, at every level but the pointer; an unknown `docs`
key is refused too.

The interactive path is driven through `_init_prompter`, the seam a terminal
answers in real use, so no test fakes a terminal globally.
"""

from __future__ import annotations

import hashlib
import io
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from invariant.cli import main as cli_main
from invariant.cli import prompts
from invariant.cli.main import main
from invariant.core.errors import ManifestError
from invariant.core.home import user_config_path
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.store import JsonStore
from invariant.core.storemigrate import STORE_HOME_RECORDS
from invariant.core.stores import POINTER, read_pointer, write_store_settings
from invariant.domains.docs import Area, Assessment, Gap, plan_deliverables
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

#: A new project's docs project (ADR-020 D8).
SRC = "invariant-docs"

#: What init writes today for `--ecosystem generic --name toy`, byte for byte:
#: since ADR-020 D8, a new project's `paths.docs` is written explicitly.
TODAYS_MANIFEST = (
    "version: 1\n"
    "\n"
    "project:\n"
    "  name: toy\n"
    "  ecosystems: [generic]\n"
    "\n"
    "enforcement:\n"
    "  profile: standard\n"
    "\n"
    "paths:\n"
    "  docs: invariant-docs/architecture\n"
    "\n"
    "# Everything else has a default. 'invariant config show --provenance'\n"
    "# prints the resolved configuration and where each value came from.\n"
)

#: What init writes for the same project where the docs directory is absent:
#: the docs starter, and the project enforced on it (ADR-018 D10, D11).
STARTER_MANIFEST = TODAYS_MANIFEST.replace(
    "\n# Everything else",
    "\ndocs:\n  format: sphinx\n  needs:\n    state: enforced\n    srcdir: invariant-docs\n"
    "\nitems:\n  backend: sphinx_needs\n  path: invariant-docs/backlog\n"
    "\nguidelines:\n  ruleset: invariant-docs/guidelines/ruleset.yaml\n"
    "\n# Everything else",
)

#: The settings the starter adds to a store's block for this repository: its
#: ruleset is the store's too (ADR-014 increment 4c-2, ADR-020 D10).
STARTER_STORE = {
    "records": {"backlog": "store", "guidelines": "store"},
    "docs": {"format": "sphinx", "needs": {"state": "enforced", "srcdir": "notes"}},
    "items": {"backend": "sphinx_needs", "path": "notes/backlog"},
    "guidelines": {"ruleset": "notes/guidelines/ruleset.yaml"},
}

#: Names alpha and nothing else, with all three starter sections.
HALF = (
    "# Toy\n\n## Layers\n\nThe alpha package does things.\n\n"
    "## Component responsibilities\n\nalpha owns the work.\n\n"
    "## Compliance checklist\n\n- none\n"
)


def git(root: Path, *argv: str) -> str:
    return subprocess.run(
        ["git", *argv], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def tree(root: Path) -> dict[str, str]:
    """Every file under ``root`` and the SHA-256 of its bytes."""
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def run(capsys, *argv) -> tuple[int, str]:
    capsys.readouterr()
    code = main(list(argv))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


class Scripted:
    """A prompter answering from a script, recording every question."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.asked: list[tuple[str, list[str]]] = []
        self.said: list[str] = []

    def say(self, text: str) -> None:
        self.said.append(text)

    def choose(self, question, options, default):
        keys = [key for key, _ in options]
        assert default in keys
        self.asked.append((question, keys))
        answer = self.answers.pop(0)
        assert answer in keys, (answer, keys)
        return answer

    def ask(self, question, default=""):
        self.asked.append((question, []))
        answer = self.answers.pop(0)
        return answer or default


class Refusing:
    """A prompter that fails the test if init asks it anything."""

    def say(self, text):  # pragma: no cover - reaching it is the failure
        raise AssertionError(f"non-interactive init said {text!r}")

    choose = ask = say


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """A git repo with two source areas, alpha and beta, and no docs yet."""
    root = tmp_path / "toy"
    for area in ("alpha", "beta"):
        (root / area).mkdir(parents=True)
        (root / area / "mod.py").write_text("x = 1\n", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def unrelated(toy):
    """`paths.docs` exists and holds something that is not architecture."""
    docs = toy / SRC / "architecture"
    docs.mkdir(parents=True)
    (docs / "notes.txt").write_text("shopping list\n", encoding="utf-8")
    (docs / "photo.md").write_text("# Holiday\n", encoding="utf-8")
    return toy


@pytest.fixture
def half(toy):
    """Docs that name alpha and not beta."""
    docs = toy / SRC / "architecture"
    docs.mkdir(parents=True)
    (docs / "overview.md").write_text(HALF, encoding="utf-8")
    git(toy, "add", "-A")
    git(toy, "commit", "-qm", "docs")
    return toy


@pytest.fixture
def interactive(monkeypatch):
    """Answer init's questions from a script, through the prompter seam."""

    def install(*answers: str) -> Scripted:
        scripted = Scripted(*answers)
        monkeypatch.setattr(cli_main, "_init_prompter", lambda args: scripted)
        return scripted

    return install


def init(capsys, *extra: str) -> tuple[int, str]:
    return run(
        capsys, "init", "--home", "repo", "--host-install", "--ecosystem", "generic",
        "--name", "toy", *extra,
    )


def init_store(capsys, *extra: str) -> tuple[int, str]:
    """`init` with the store home, the default (ADR-020 D1)."""
    return run(
        capsys, "init", "--host-install", "--ecosystem", "generic", "--name", "toy", *extra
    )


def store_for(repo: Path, store: Path, *, docs: str | None = None, text: str | None = None,
              project: str = "shared") -> Path:
    """A store at ``store`` that lists ``repo``, holding ``docs`` (a docs
    directory, store-relative) when given, so the location offer arises in
    the store (ADR-020 D4)."""
    from invariant.core.stores import ensure_local_id

    store.mkdir(parents=True)
    git(store, "init", "-q", "-b", "main")
    key = ensure_local_id(repo).key
    if text is None:
        text = yaml.safe_dump(
            {
                "version": 1,
                "project": {"name": project, "ecosystems": ["generic"]},
                "store": {"repos": {key: {}}},
            }
        )
    (store / "invariant.yaml").write_text(text.replace("KEY", key), encoding="utf-8")
    if docs is not None:
        (store / docs).mkdir(parents=True)
        (store / docs / "notes.txt").write_text("the store's own\n", encoding="utf-8")
    return store


def area_gaps(assessment: dict) -> list[str]:
    return [gap["subject"] for gap in assessment["checks"]["areas"]]


def parked(root: Path) -> list:
    manifest = Manifest.locate(root)
    return SessionDomain(manifest, JsonStore(manifest.state_root)).resumable(cwd=root)


# -- D9: docs.onboarding and the docs keys ---------------------------------


class TestOnboardingKey:
    def load(self, tmp_path, docs):
        return Manifest.from_raw(
            {"docs": docs}, root=tmp_path, path=tmp_path / "m.yaml", env={}
        )

    def test_the_default_is_off(self, tmp_path):
        assert self.load(tmp_path, {}).get("docs.onboarding") == "off"

    @pytest.mark.parametrize("mode", ["off", "incremental", "all_at_once"])
    def test_each_mode_loads(self, tmp_path, mode):
        assert self.load(tmp_path, {"onboarding": mode}).get("docs.onboarding") == mode

    def test_yaml_spelling_off_unquoted_reads_as_off(self, tmp_path):
        raw = yaml.safe_load("docs:\n  onboarding: off\n")
        assert raw["docs"]["onboarding"] is False
        m = Manifest.from_raw(raw, root=tmp_path, path=tmp_path / "m.yaml", env={})
        assert m.get("docs.onboarding") == "off"

    @pytest.mark.parametrize("value", ["sometimes", True, 3, "", None, ["incremental"]])
    def test_an_unknown_mode_is_refused_naming_it(self, tmp_path, value):
        with pytest.raises(ManifestError) as exc:
            self.load(tmp_path, {"onboarding": value})
        assert "docs.onboarding" in str(exc.value)
        assert "all_at_once" in str(exc.value)

    def test_an_unknown_docs_key_is_refused_naming_it(self, tmp_path):
        with pytest.raises(ManifestError) as exc:
            self.load(tmp_path, {"colour": "blue"})
        assert "docs.colour" in str(exc.value)

    def test_adopt_is_read_since_increment_4(self, tmp_path):
        docs = {"adopt": {"mode": "copy", "source": "handbook"}}
        assert self.load(tmp_path, docs).get("docs.adopt.mode") == "copy"

    def test_every_key_a_project_sets_today_still_loads(self, tmp_path):
        docs = {
            "format": "sphinx",
            "diagrams": "plantuml",
            "index": "docs/index.rst",
            "require_diagram_update": True,
            "assess": {"checks": []},
            "onboarding": "incremental",
        }
        assert self.load(tmp_path, docs).get("docs.format") == "sphinx"

    def test_docs_must_be_a_mapping(self, tmp_path):
        with pytest.raises(ManifestError) as exc:
            self.load(tmp_path, "everything")
        assert "docs" in str(exc.value)


class TestOnboardingLevels:
    """Ruling 11: user defaults, the store and an in-repo manifest; never the pointer."""

    def test_from_the_user_level_with_its_label(self, toy):
        user_config_path().parent.mkdir(parents=True, exist_ok=True)
        user_config_path().write_text(
            "version: 1\ndefaults:\n  docs:\n    onboarding: incremental\n",
            encoding="utf-8",
        )
        (toy / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (toy / MANIFEST_RELPATH).write_text("version: 1\n", encoding="utf-8")
        m = Manifest.locate(toy)
        assert m.get("docs.onboarding") == "incremental"
        assert m.source_of("docs.onboarding").startswith("user:")

    def test_an_unknown_mode_at_the_user_level_is_refused(self, toy):
        user_config_path().parent.mkdir(parents=True, exist_ok=True)
        user_config_path().write_text(
            "version: 1\ndefaults:\n  docs:\n    onboarding: later\n", encoding="utf-8"
        )
        (toy / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (toy / MANIFEST_RELPATH).write_text("version: 1\n", encoding="utf-8")
        with pytest.raises(ManifestError) as exc:
            Manifest.locate(toy)
        assert "later" in str(exc.value)

    def test_the_in_repo_manifest_wins(self, toy):
        (toy / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (toy / MANIFEST_RELPATH).write_text(
            "version: 1\ndocs:\n  onboarding: all_at_once\n", encoding="utf-8"
        )
        m = Manifest.locate(toy)
        assert m.get("docs.onboarding") == "all_at_once"
        assert m.source_of("docs.onboarding") == f"repo:{MANIFEST_RELPATH}"

    def test_from_the_store_level(self, toy, capsys):
        assert run(capsys, "store", "init")[0] == 0
        m = Manifest.locate(toy)
        write_store_settings(m.store.root, m.store.key, repo={"docs": {"onboarding": "incremental"}})
        m = Manifest.locate(toy)
        assert m.get("docs.onboarding") == "incremental"
        assert m.source_of("docs.onboarding").startswith("store:")

    def test_the_pointer_refuses_it(self, toy):
        (toy / POINTER).write_text(
            "version: 1\ndocs:\n  onboarding: incremental\n", encoding="utf-8"
        )
        with pytest.raises(ManifestError) as exc:
            read_pointer(toy)
        assert "docs" in str(exc.value)


# -- the store write init uses ---------------------------------------------


class TestWriteStoreSettings:
    def test_merges_the_top_level_and_the_repo_block(self, toy, capsys):
        assert run(capsys, "store", "init")[0] == 0
        m = Manifest.locate(toy)
        write_store_settings(
            m.store.root,
            m.store.key,
            top={"project": {"ecosystems": ["generic"]}},
            repo={"records": {"docs": "store"}, "paths": {"docs": "arch"}},
        )
        write_store_settings(m.store.root, m.store.key, repo={"paths": {"memory": "mem"}})
        body = yaml.safe_load((m.store.root / "invariant.yaml").read_text(encoding="utf-8"))
        assert body["project"] == {"name": "toy", "ecosystems": ["generic"]}
        assert body["store"]["repos"][m.store.key] == {
            "records": {"docs": "store"},
            "paths": {"docs": "arch", "memory": "mem"},
        }

    def test_an_uncommented_store_is_rewritten_and_says_so(self, toy, capsys):
        assert run(capsys, "store", "init")[0] == 0
        m = Manifest.locate(toy)
        result = write_store_settings(m.store.root, m.store.key, repo={"paths": {"docs": "a"}})
        assert result.written is True
        assert result.by_hand is None
        assert result.path == m.store.root / "invariant.yaml"

    @pytest.mark.parametrize(
        "comment",
        ["# reviewed by the team\n", "version: 1  # pinned\n"],
    )
    def test_a_store_holding_a_comment_is_not_written(self, toy, capsys, comment):
        assert run(capsys, "store", "init")[0] == 0
        m = Manifest.locate(toy)
        path = m.store.root / "invariant.yaml"
        path.write_text(comment + path.read_text(encoding="utf-8"), encoding="utf-8")
        before = path.read_bytes()
        result = write_store_settings(
            m.store.root,
            m.store.key,
            top={"project": {"ecosystems": ["generic"]}},
            repo={"records": {"docs": "store"}},
        )
        assert path.read_bytes() == before
        assert result.written is False
        assert "comment" in result.reason
        assert yaml.safe_load(result.by_hand) == {
            "project": {"ecosystems": ["generic"]},
            "store": {"repos": {m.store.key: {"records": {"docs": "store"}}}},
        }

    def test_a_repo_the_store_does_not_list_is_refused(self, toy, capsys, tmp_path):
        assert run(capsys, "store", "init")[0] == 0
        m = Manifest.locate(toy)
        before = (m.store.root / "invariant.yaml").read_text(encoding="utf-8")
        with pytest.raises(ManifestError) as exc:
            write_store_settings(m.store.root, "host.example/someone/else", repo={"x": 1})
        assert "host.example/someone/else" in str(exc.value)
        assert (m.store.root / "invariant.yaml").read_text(encoding="utf-8") == before


# -- D5: the plan ------------------------------------------------------------


def _assessment(gaps, areas=()) -> Assessment:
    return Assessment(
        location="docs/architecture", format="markdown", present=True, documents=1,
        checks=("sections", "areas", "links"), off=(), areas=tuple(areas),
        gaps=tuple(gaps), digest="0" * 12,
    )


class TestPlanDeliverables:
    def test_missing_sections_first_then_one_line_per_area(self):
        areas = [Area("alpha", "pkg/alpha"), Area("beta", "pkg/beta")]
        gaps = [
            Gap("sections", "Layers", "found in no doc"),
            Gap("sections", "Compliance checklist", "found in no doc"),
            Gap("areas", "pkg/alpha", "alpha is named in no doc"),
            Gap("areas", "pkg/beta", "beta is named in no doc"),
            Gap("links", "overview.md:3", "gone.md does not exist"),
        ]
        assert plan_deliverables(_assessment(gaps, areas)) == [
            "Write the missing sections: Layers, Compliance checklist",
            "Document pkg/alpha",
            "Document pkg/beta",
        ]

    def test_no_gaps_is_no_plan(self):
        assert plan_deliverables(_assessment([])) == []

    def test_gaps_no_document_can_close_are_not_planned(self):
        gaps = [
            Gap("sections", "not assessable", "no reader for sphinx"),
            Gap("areas", "generic", "areas cannot be derived; set ..."),
        ]
        assert plan_deliverables(_assessment(gaps)) == []


# -- a parked session ------------------------------------------------------


class TestParkedStart:
    def test_parked_binds_no_host_and_waits_to_be_resumed(self, toy, monkeypatch):
        (toy / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (toy / MANIFEST_RELPATH).write_text("version: 1\n", encoding="utf-8")
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "host-abc")
        monkeypatch.setenv("INVARIANT_SESSION_ID", "deadbeef")
        m = Manifest.locate(toy)
        sessions = SessionDomain(m, JsonStore(m.state_root))
        session = sessions.start("document-architecture", parked=True)
        assert session.id != "deadbeef"
        assert session.host_session_id is None
        assert session.host_ended is True
        assert [s.id for s in sessions.resumable(cwd=toy)] == [session.id]
        assert sessions.by_host_session("host-abc") is None


# -- D5 and ruling 9: docs assess --plan -------------------------------------


@pytest.fixture
def adopted(half, capsys):
    """An in-repo project whose manifest is committed, documenting half its areas."""
    assert init(capsys)[0] == 0
    git(half, "add", "-A")
    git(half, "commit", "-qm", "adopt invariant")
    return half


class TestAssessPlan:
    def test_records_a_parked_docs_lane_session_with_one_line_per_area(
        self, adopted, capsys
    ):
        code, text = run(capsys, "docs", "assess", "--plan")
        assert code == 0, text
        (session,) = parked(adopted)
        titles = [entry["title"] for entry in session.plan]
        assert "Document beta" in titles
        assert "Document alpha" not in titles
        assert not any(t.startswith("Write the missing sections") for t in titles)
        manifest = Manifest.locate(adopted)
        pipeline = PipelineDomain(manifest, JsonStore(manifest.state_root)).current(session.id)
        assert pipeline.methodology == "docs"
        assert pipeline.state == "drafting"
        assert f"invariant session resume {session.name}" in text
        assert "Document beta" in text
        # A host binds the caller by parsing `session <id> (` from stdout; a
        # parked plan must never be claimed by the command that records it.
        assert cli_main.re.search(r"session\s+[0-9a-z]+\s+\(", text) is None

    def test_json_carries_the_plan(self, adopted, capsys):
        code, text = run(capsys, "--json", "docs", "assess", "--plan")
        assert code == 0, text
        payload = json.loads(text)
        assert payload["plan"]["deliverables"] == ["Document beta", "Document invariant-docs"]
        assert payload["plan"]["session"].startswith("document-architecture-")
        assert payload["checks"]["areas"]

    def test_a_missing_sections_line_comes_first(self, adopted, capsys):
        overview = adopted / SRC / "architecture" / "overview.md"
        overview.write_text("# Toy\n\nalpha\n", encoding="utf-8")
        code, text = run(capsys, "docs", "assess", "--plan")
        assert code == 0, text
        (session,) = parked(adopted)
        assert [e["title"] for e in session.plan] == [
            (
                "Write the missing sections: Layers, Component responsibilities, "
                "Compliance checklist"
            ),
            "Document beta",
            "Document invariant-docs",
        ]

    def test_resumed_after_a_stop(self, adopted, capsys, monkeypatch):
        assert run(capsys, "docs", "assess", "--plan")[0] == 0
        (session,) = parked(adopted)
        monkeypatch.setenv("INVARIANT_HOST_SESSION_ID", "host-next")
        code, text = run(capsys, "session", "resume", session.name)
        assert code == 0, text
        code, text = run(capsys, "session", "plan", "show", "--id", session.id)
        assert "Document beta" in text
        assert run(capsys, "session", "plan", "done", "1", "--id", session.id)[0] == 0
        assert parked(adopted) == []

    def test_a_second_plan_is_refused_naming_the_parked_one(self, adopted, capsys):
        assert run(capsys, "docs", "assess", "--plan")[0] == 0
        (session,) = parked(adopted)
        code, text = run(capsys, "docs", "assess", "--plan")
        assert code != 0
        assert session.name in text
        assert len(parked(adopted)) == 1

    def test_no_gaps_records_nothing(self, adopted, capsys):
        overview = adopted / SRC / "architecture" / "overview.md"
        overview.write_text(HALF + "\nbeta too, and invariant-docs.\n", encoding="utf-8")
        code, text = run(capsys, "docs", "assess", "--plan")
        assert code == 0, text
        assert "nothing to plan" in text
        assert parked(adopted) == []

    def test_refused_until_the_manifest_is_committed(self, half, capsys):
        assert init(capsys)[0] == 0
        code, text = run(capsys, "docs", "assess", "--plan")
        assert code == 2
        assert "commit" in text
        assert parked(half) == []

    def test_without_plan_it_is_still_read_only(self, adopted, capsys):
        assert run(capsys, "docs", "assess")[0] == 0
        assert parked(adopted) == []


# -- ruling H: non-interactive init ------------------------------------------


class TestNonInteractiveInit:
    """`--dry-run`, `--json` and no terminal write today's files and ask nothing."""

    @pytest.fixture(autouse=True)
    def refuse_prompts(self, monkeypatch):
        monkeypatch.setattr(prompts, "TerminalPrompter", lambda *a, **k: Refusing())

    @pytest.mark.parametrize("shape", ["absent", "unrelated", "half"])
    def test_no_terminal_writes_todays_files_and_prints_the_assessment(
        self, toy, capsys, shape
    ):
        if shape != "absent":
            docs = toy / SRC / "architecture"
            docs.mkdir(parents=True)
            (docs / "overview.md").write_text(
                HALF if shape == "half" else "# Holiday\n", encoding="utf-8"
            )
        before = tree(toy / SRC) if shape != "absent" else None
        code, text = init(capsys)
        assert code == 0, text
        written = (toy / MANIFEST_RELPATH).read_text(encoding="utf-8")
        if shape == "absent":
            # ADR-018 D11: the docs starter, which documents every area.
            assert written == STARTER_MANIFEST
            assert (toy / SRC / "architecture" / "system" / "index.rst").is_file()
        else:
            assert written == TODAYS_MANIFEST
            assert tree(toy / SRC) == before
            assert "beta" in text
        assert "docs assessment:" in text
        assert parked(toy) == []

    @pytest.mark.parametrize("shape", ["absent", "unrelated"])
    def test_json_carries_the_assessment_as_a_field(self, toy, capsys, shape):
        if shape == "unrelated":
            (toy / SRC / "architecture").mkdir(parents=True)
        code, text = run(
            capsys, "--json", "init", "--home", "repo", "--host-install", "--ecosystem", "generic", "--name", "toy"
        )
        assert code == 0, text
        payload = json.loads(text)
        written = (toy / MANIFEST_RELPATH).read_text(encoding="utf-8")
        if shape == "absent":
            assert area_gaps(payload["docs_assessment"]) == []
            assert written == STARTER_MANIFEST
        else:
            assert "beta" in area_gaps(payload["docs_assessment"])
            assert written == TODAYS_MANIFEST

    @pytest.mark.parametrize("shape", ["absent", "half"])
    def test_dry_run_writes_nothing_and_assesses_what_is_there(self, toy, capsys, shape):
        if shape == "half":
            (toy / SRC / "architecture").mkdir(parents=True)
            (toy / SRC / "architecture" / "overview.md").write_text(HALF, encoding="utf-8")
        before = tree(toy)
        code, text = init(capsys, "--dry-run")
        assert code == 0, text
        assert tree(toy) == before
        assert "docs assessment:" in text
        code, text = run(
            capsys, "--json", "init", "--home", "repo", "--host-install", "--ecosystem", "generic", "--name", "toy", "--dry-run"
        )
        payload = json.loads(text)
        assert "beta" in area_gaps(payload["docs_assessment"])
        assert tree(toy) == before

    def test_an_assessment_that_cannot_run_is_reported_not_raised(
        self, toy, capsys, monkeypatch
    ):
        def broken(manifest):
            raise ManifestError("docs.assess cannot be read")

        monkeypatch.setattr("invariant.domains.docs.assess", broken)
        code, text = run(
            capsys, "--json", "init", "--home", "repo", "--host-install", "--ecosystem", "generic", "--name", "toy"
        )
        assert code == 0, text
        assert "cannot be read" in json.loads(text)["docs_assessment"]["error"]


class TestInteractiveDetection:
    def args(self, **kw):
        return SimpleNamespace(**{"dry_run": False, "json": False, **kw})

    class Tty(io.StringIO):
        def isatty(self):
            return True

    def test_a_terminal_on_both_sides_is_interactive(self):
        assert prompts.interactive(self.args(), self.Tty(), self.Tty()) is True

    @pytest.mark.parametrize("flag", ["dry_run", "json"])
    def test_dry_run_and_json_are_never_interactive(self, flag):
        assert prompts.interactive(self.args(**{flag: True}), self.Tty(), self.Tty()) is False

    def test_no_terminal_on_either_side_is_not_interactive(self):
        assert prompts.interactive(self.args(), io.StringIO(), self.Tty()) is False
        assert prompts.interactive(self.args(), self.Tty(), io.StringIO()) is False

    def test_the_seam_answers_none_without_a_terminal(self):
        assert cli_main._init_prompter(self.args()) is None

    def test_the_seam_answers_a_terminal_prompter_on_one(self, monkeypatch):
        monkeypatch.setattr(prompts, "interactive", lambda args: True)
        assert isinstance(cli_main._init_prompter(self.args()), prompts.TerminalPrompter)


# -- D4.1: reuse, another repo path, or a store ------------------------------


class TestLocationOffer:
    def test_reuse_is_todays_result(self, unrelated, capsys, interactive):
        before = tree(unrelated / SRC)
        scripted = interactive("reuse", "not_now")
        code, text = init(capsys)
        assert code == 0, text
        assert scripted.asked[0][1] == ["reuse", "path"]
        assert any("notes.txt" in said for said in scripted.said)
        assert (unrelated / MANIFEST_RELPATH).read_text(encoding="utf-8") == TODAYS_MANIFEST
        assert tree(unrelated / SRC) == before

    def test_another_repo_path_writes_paths_docs_and_a_starter_there(
        self, unrelated, capsys, interactive
    ):
        before = tree(unrelated / SRC)
        interactive("path", "../outside", "/abs", "design/arch", "not_now")
        code, text = init(capsys)
        assert code == 0, text
        m = Manifest.locate(unrelated)
        assert m.get("paths.docs") == "design/arch"
        assert m.source_of("paths.docs") == f"repo:{MANIFEST_RELPATH}"
        # The starter's source directory is the one above the chosen path.
        assert (unrelated / "design" / "arch" / "system" / "index.rst").is_file()
        assert (unrelated / "design" / "conf.py").is_file()
        assert m.get("docs.needs.srcdir") == "design"
        assert m.get("items.path") == "design/backlog"
        # The mandate's ruleset (ADR-018 D8, increment 5) follows the docs
        # project (ADR-020 D10); nothing under the existing directory moves.
        assert m.get("guidelines.ruleset") == "design/guidelines/ruleset.yaml"
        assert (unrelated / "design" / "guidelines" / "ruleset.yaml").is_file()
        assert not (unrelated / "docs").exists()
        assert tree(unrelated / SRC) == before

    def test_another_existing_repo_path_is_reused_untouched(
        self, unrelated, capsys, interactive
    ):
        (unrelated / "design").mkdir()
        (unrelated / "design" / "mine.md").write_text("# Mine\n", encoding="utf-8")
        interactive("path", "design", "not_now")
        assert init(capsys)[0] == 0
        assert Manifest.locate(unrelated).get("paths.docs") == "design"
        assert list((unrelated / "design").iterdir()) == [unrelated / "design" / "mine.md"]

    def test_the_store_home_leaves_the_repositorys_directory_unchanged(
        self, unrelated, capsys, interactive
    ):
        """The store is the home's (ADR-020 D4): the repository's own folder
        of that name is never offered or touched, and the starter goes to the
        store."""
        before = tree(unrelated / SRC)
        scripted = interactive("not_now")
        code, text = init_store(capsys)
        assert code == 0, text
        assert not [keys for _q, keys in scripted.asked if "reuse" in keys]
        assert not (unrelated / MANIFEST_RELPATH).exists()
        m = Manifest.locate(unrelated)
        assert m.store is not None
        assert m.get("records.docs") == "store"
        assert m.path_for("docs") == m.store.root / SRC / "architecture"
        assert m.get("project.ecosystems") == ["generic"]
        assert m.get("enforcement.profile") == "standard"
        # The starter goes where records.docs resolves (ADR-016 ruling G), and
        # the items store with it (ADR-018 D3).
        assert (m.store.root / SRC / "architecture" / "system" / "index.rst").is_file()
        assert (m.store.root / SRC / "conf.py").is_file()
        assert m.get("docs.needs.state") == "enforced"
        assert m.get("records.backlog") == "store"
        assert tree(unrelated / SRC) == before
        assert str(m.store.root) in text
        assert "the configuration lives there" in text

    def test_an_existing_store_is_linked_and_offers_its_own_location(
        self, unrelated, capsys, interactive, tmp_path
    ):
        store = store_for(unrelated, tmp_path / "shared", docs=f"{SRC}/architecture")
        before = tree(unrelated / SRC)
        scripted = interactive("path", "notes/arch", "not_now")
        code, text = init_store(capsys, "--store", str(store))
        assert code == 0, text
        assert scripted.asked[0][1] == ["reuse", "path"]
        assert any("relative to store" in question for question, _k in scripted.asked)
        m = Manifest.locate(unrelated)
        assert m.store.root == store.resolve()
        assert m.get("records.docs") == "store"
        assert m.path_for("docs") == store.resolve() / "notes" / "arch"
        assert m.get("project.name") == "shared"
        body = yaml.safe_load((store / "invariant.yaml").read_text(encoding="utf-8"))
        assert body["store"]["repos"][m.store.key] == {
            "records": STORE_HOME_RECORDS,
            "paths": {"docs": "notes/arch"},
            "docs": STARTER_STORE["docs"],
            "items": STARTER_STORE["items"],
            "guidelines": STARTER_STORE["guidelines"],
        }
        assert tree(unrelated / SRC) == before

    COMMENTED = (
        "# The team's store: every key here was reviewed.\n"
        "version: 1\n"
        "project:\n  name: shared\n  ecosystems: [generic]\n"
        "store:\n  repos:\n    KEY: {}  # added by hand\n"
    )

    def test_a_commented_store_is_left_alone_and_the_block_is_printed(
        self, unrelated, capsys, interactive, tmp_path
    ):
        store = store_for(
            unrelated, tmp_path / "shared", docs=f"{SRC}/architecture", text=self.COMMENTED
        )
        before = (store / "invariant.yaml").read_bytes()
        interactive("path", "notes/arch", "incremental")
        code, text = init_store(capsys, "--store", str(store))
        assert code == 0, text
        assert (store / "invariant.yaml").read_bytes() == before
        assert "comment" in text
        key = Manifest.locate(unrelated).store.key
        block = text[text.index("store:\n") :]
        assert yaml.safe_load(block.split("\n\n")[0]) == {
            "store": {
                "repos": {
                    key: {
                        "records": STORE_HOME_RECORDS,
                        "paths": {"docs": "notes/arch"},
                        "docs": {**STARTER_STORE["docs"], "onboarding": "incremental"},
                        "items": STARTER_STORE["items"],
                        "guidelines": STARTER_STORE["guidelines"],
                    }
                }
            }
        }
        assert not (unrelated / MANIFEST_RELPATH).exists()

    def test_the_block_is_a_json_field(self, unrelated, capsys, interactive, tmp_path):
        store = store_for(unrelated, tmp_path / "shared", text=self.COMMENTED)
        interactive("not_now")
        code, text = run(
            capsys, "--json", "init", "--host-install", "--ecosystem", "generic",
            "--name", "toy", "--store", str(store),
        )
        assert code == 0, text
        by_hand = json.loads(text)["store_settings_by_hand"]
        assert by_hand["path"] == str(store.resolve() / "invariant.yaml")
        assert "comment" in by_hand["reason"]
        key = Manifest.locate(unrelated).store.key
        assert yaml.safe_load(by_hand["yaml"])["store"]["repos"][key] == {
            "records": STORE_HOME_RECORDS,
            "paths": {"docs": "invariant-docs/architecture"},
            "docs": {"format": "sphinx", "needs": {"state": "enforced", "srcdir": "invariant-docs"}},
            "items": {"backend": "sphinx_needs", "path": "invariant-docs/backlog"},
            "guidelines": {"ruleset": "invariant-docs/guidelines/ruleset.yaml"},
        }

    def test_an_uncommented_store_carries_no_by_hand_field(
        self, unrelated, capsys, interactive
    ):
        interactive("not_now")
        code, text = run(
            capsys, "--json", "init", "--host-install", "--ecosystem", "generic", "--name", "toy"
        )
        assert code == 0, text
        assert json.loads(text)["store_settings_by_hand"] is None

    def test_a_store_relative_path_that_climbs_out_is_asked_again(
        self, unrelated, capsys, interactive, tmp_path
    ):
        store = store_for(unrelated, tmp_path / "shared", docs=f"{SRC}/architecture")
        scripted = interactive("path", "../up", "arch", "not_now")
        assert init_store(capsys, "--store", str(store))[0] == 0
        assert Manifest.locate(unrelated).get("paths.docs").endswith("/arch")
        assert any("../up" in said for said in scripted.said)

    def test_no_store_is_offered_outside_a_git_repository(
        self, tmp_path, capsys, interactive, monkeypatch
    ):
        root = tmp_path / "plain"
        (root / SRC / "architecture").mkdir(parents=True)
        monkeypatch.chdir(root)
        scripted = interactive("reuse", "not_now")
        code, text = init(capsys)
        assert code == 0, text
        assert scripted.asked[0][1] == ["reuse", "path"]

    def test_no_store_is_offered_to_an_in_repo_project(self, unrelated, capsys, interactive):
        (unrelated / MANIFEST_RELPATH).parent.mkdir(parents=True)
        (unrelated / MANIFEST_RELPATH).write_text(TODAYS_MANIFEST, encoding="utf-8")
        scripted = interactive("reuse", "not_now")
        assert init_store(capsys, "--force")[0] == 0
        assert scripted.asked[0][1] == ["reuse", "path"]
        # An in-repo project keeps its home (ADR-020 D2): no store is made.
        assert Manifest.locate(unrelated).store is None

    def test_absent_docs_ask_no_location(self, toy, capsys, interactive):
        scripted = interactive("not_now")
        assert init(capsys)[0] == 0
        assert [keys for _, keys in scripted.asked] == [
            ["not_now", "incremental", "all_at_once"]
        ]
        assert (toy / SRC / "architecture" / "system" / "index.rst").is_file()


# -- D4.2-3: the assessment and the onboarding offer --------------------------


class TestOnboardingOffer:
    def test_gaps_by_area_and_the_three_offers(self, half, capsys, interactive):
        scripted = interactive("reuse", "not_now")
        assert init(capsys)[0] == 0
        said = "\n".join(scripted.said)
        assert "beta" in said
        assert scripted.asked[1][1] == ["not_now", "incremental", "all_at_once"]

    def test_not_now_writes_nothing(self, half, capsys, interactive):
        interactive("reuse", "not_now")
        assert init(capsys)[0] == 0
        assert (half / MANIFEST_RELPATH).read_text(encoding="utf-8") == TODAYS_MANIFEST
        assert parked(half) == []

    def test_incremental_writes_the_key(self, half, capsys, interactive):
        interactive("reuse", "incremental")
        code, text = init(capsys)
        assert code == 0, text
        m = Manifest.locate(half)
        assert m.get("docs.onboarding") == "incremental"
        assert m.source_of("docs.onboarding") == f"repo:{MANIFEST_RELPATH}"
        assert parked(half) == []

    def test_all_at_once_on_a_fresh_repo_defers_the_plan(self, half, capsys, interactive):
        interactive("reuse", "all_at_once")
        code, text = init(capsys)
        assert code == 0, text
        assert Manifest.locate(half).get("docs.onboarding") == "all_at_once"
        assert parked(half) == []
        assert "invariant docs assess --plan" in text
        assert "commit" in text

    def test_all_at_once_on_a_rerun_records_the_plan(self, half, capsys, interactive):
        assert init(capsys)[0] == 0
        git(half, "add", "-A")
        git(half, "commit", "-qm", "adopt invariant")
        interactive("reuse", "all_at_once")
        code, text = init(capsys, "--force")
        assert code == 0, text
        (session,) = parked(half)
        assert [e["title"] for e in session.plan] == ["Document beta", "Document invariant-docs"]
        assert f"invariant session resume {session.name}" in text

    def test_all_at_once_in_a_store_project_records_the_plan(
        self, unrelated, capsys, interactive, tmp_path
    ):
        # Docs already in the store with a gap: a starter, written where the
        # docs are absent, would leave none to plan (ADR-018 D11).
        store = store_for(unrelated, tmp_path / "shared")
        (store / SRC / "architecture").mkdir(parents=True)
        (store / SRC / "architecture" / "overview.md").write_text(HALF, encoding="utf-8")
        interactive("reuse", "all_at_once")
        code, text = init_store(capsys, "--store", str(store))
        assert code == 0, text
        m = Manifest.locate(unrelated)
        assert m.get("docs.onboarding") == "all_at_once"
        assert m.source_of("docs.onboarding").startswith("store:")
        (session,) = parked(unrelated)
        assert "Document beta" in [e["title"] for e in session.plan]

    def test_a_plan_already_parked_is_reported_not_raised(
        self, half, capsys, interactive
    ):
        assert init(capsys)[0] == 0
        git(half, "add", "-A")
        git(half, "commit", "-qm", "adopt invariant")
        assert run(capsys, "docs", "assess", "--plan")[0] == 0
        (first,) = parked(half)
        interactive("reuse", "all_at_once")
        code, text = init(capsys, "--force")
        assert code == 0, text
        assert "the plan was not recorded" in text
        assert first.name in text
        assert len(parked(half)) == 1

    def test_an_assessment_that_cannot_run_is_reported_and_offers_nothing(
        self, half, capsys, interactive, monkeypatch
    ):
        def broken(manifest):
            raise ManifestError("docs.assess cannot be read")

        monkeypatch.setattr("invariant.domains.docs.assess", broken)
        scripted = interactive("reuse")
        code, text = init(capsys)
        assert code == 0, text
        assert "docs assessment not run: docs.assess cannot be read" in text
        assert len(scripted.asked) == 1

    def test_no_gaps_no_offer(self, half, capsys, interactive):
        # On a level too: a page on none is a gap of its own (ADR-047 D3).
        (half / SRC / "architecture" / "overview.md").unlink()
        index = half / SRC / "architecture" / "system" / "index.md"
        index.parent.mkdir()
        index.write_text(HALF + "\nbeta too, and invariant-docs.\n", encoding="utf-8")
        scripted = interactive("reuse")
        assert init(capsys)[0] == 0
        assert len(scripted.asked) == 1


# -- the terminal prompter ---------------------------------------------------


class TestTerminalPrompter:
    def prompter(self, *lines):
        replies = iter(lines)
        out: list[str] = []

        def read(prompt=""):
            out.append(prompt)
            try:
                return next(replies)
            except StopIteration:
                raise EOFError from None

        return prompts.TerminalPrompter(read=read, write=out.append), out

    OPTIONS = (("reuse", "reuse it"), ("path", "another path"), ("store", "a store"))

    def test_empty_is_the_default(self):
        p, _ = self.prompter("")
        assert p.choose("where?", self.OPTIONS, "reuse") == "reuse"

    def test_by_number_or_by_key(self):
        p, _ = self.prompter("3", "path")
        assert p.choose("where?", self.OPTIONS, "reuse") == "store"
        assert p.choose("where?", self.OPTIONS, "reuse") == "path"

    def test_junk_asks_again(self):
        p, out = self.prompter("9", "banana", "2")
        assert p.choose("where?", self.OPTIONS, "reuse") == "path"
        assert sum("not one of" in line for line in out) == 2

    def test_end_of_input_is_the_default(self):
        p, _ = self.prompter()
        assert p.choose("where?", self.OPTIONS, "store") == "store"
        assert p.ask("path?", "docs") == "docs"

    def test_ask_strips_and_defaults(self):
        p, out = self.prompter("  arch  ", "")
        assert p.ask("path?", "docs") == "arch"
        assert p.ask("path?", "docs") == "docs"
        p.say("hello")
        assert "hello" in out

    def test_the_options_are_listed_with_the_default_marked(self):
        p, out = self.prompter("")
        p.choose("where?", self.OPTIONS, "path")
        listing = "\n".join(out)
        assert "1) reuse" in listing and "2) path" in listing
        assert "(default)" in next(line for line in out if "2) path" in line)

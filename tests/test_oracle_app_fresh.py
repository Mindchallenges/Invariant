"""The app's built files are made from the sources beside them (ADR-045 D1, I4).

The build writes a digest of everything it was made from into ``build.json``.
This computes the same digest from the sources, without Node, so a source
changed without a build fails here on every Mac. The rule is written twice, in
the build's own script and below; the last test holds the two to each other.

When it fails: ``npm ci && npm run build`` in ``oracle-app/``, and commit what
it wrote. Built files are never merged by hand, they are built again.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

from invariant.oracle.appfiles import FOLDER, RECORD, AppFiles

ROOT = Path(__file__).resolve().parents[1]
APP = "oracle-app"
TOKENS = "design/oracle/tokens.json"
FONTS = "src/invariant/data/scaffold/sphinx/_theme/invariant/static/fonts"

#: Folders of the app, by their path in it, that are made or only tests.
FOLDERS = {"node_modules", ".next", "out", "coverage", "src/entities/contract",
           "src/ui/generated", "tests"}
#: Files that are, by name wherever they are.
NAMES = {"next-env.d.ts", "tsconfig.tsbuildinfo", ".DS_Store"}
ENDINGS = (".test.ts", ".test.tsx")


def _counts(path: Path) -> bool:
    """Whether ``path``, relative to the app's folder, is part of the build."""
    if path.name in NAMES or path.name.endswith(ENDINGS):
        return False
    if any(parent.as_posix() in FOLDERS for parent in path.parents):
        return False
    return not path.match("src/plugins/*/entities/contract.ts")


def inputs(root: Path) -> list[str]:
    """Every file the app is built from, by its path from ``root``, sorted by
    the path's bytes."""
    app = [path.relative_to(root).as_posix() for path in (root / APP).rglob("*")
           if path.is_file() and _counts(path.relative_to(root / APP))]
    fonts = [path.relative_to(root).as_posix() for path in (root / FONTS).rglob("*")
             if path.is_file() and path.name != ".DS_Store"]
    return sorted([*app, TOKENS, *fonts], key=lambda name: name.encode("utf-8"))


def digest(root: Path) -> str:
    total = hashlib.sha256()
    for name in inputs(root):
        content = hashlib.sha256((root / name).read_bytes()).hexdigest()
        total.update(f"{name}\0{content}\n".encode())
    return total.hexdigest()


#: What is generated from the tokens and the schemas is kept, and says in its
#: head what it was made from: a path from the root and its bytes' SHA-256.
GENERATED = ROOT / APP / "src/ui/generated"
MADE_FROM = re.compile(r"^ \* (\S+) ([0-9a-f]{64})$", re.MULTILINE)


def types_of_schemas() -> dict[Path, str]:
    """Each file of types the schemas owe, with the schema it is made from.

    A plug-in's stand in its own folder; a schema whose plug-in has none owes
    none.
    """
    app = ROOT / APP
    owed = {}
    for schema in sorted((app / "contract").glob("*.schema.json")):
        owner = json.loads(schema.read_text("utf-8"))["x-owner"]
        name = schema.name.removesuffix(".schema.json")
        place = app / "src/entities/contract" / f"{name}.ts"
        if owner is not None:
            plugin = app / "src/plugins" / owner.removeprefix("oracle-")
            if not plugin.is_dir():
                continue
            place = plugin / "entities/contract.ts"
        owed[place] = schema.relative_to(ROOT).as_posix()
    return owed


def stale_sources(generated: Path, source: str) -> list[str]:
    """The sources ``generated`` was made from that have other bytes today,
    with ``source`` itself where its head does not name it."""
    named = dict(MADE_FROM.findall(generated.read_text("utf-8")))
    changed = [name for name, was in named.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != was]
    return changed if source in named else [*changed, source]


@pytest.fixture
def tree(tmp_path):
    for name, text in {
        "oracle-app/package.json": "{}", "oracle-app/src/app/page.tsx": "page",
        "oracle-app/contract/meta.schema.json": "{}",
        "oracle-app/src/plugins/queues/entities/line.ts": "line",
        TOKENS: "{}", f"{FONTS}/overpass.woff2": "font", f"{FONTS}/OFL.txt": "licence",
    }.items():
        _write(tmp_path, name, text)
    return tmp_path


def _write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class TestTheRule:
    def test_it_is_the_sum_of_each_path_and_content(self, tree):
        names = ["design/oracle/tokens.json", "oracle-app/contract/meta.schema.json",
                 "oracle-app/package.json", "oracle-app/src/app/page.tsx",
                 "oracle-app/src/plugins/queues/entities/line.ts",
                 f"{FONTS}/OFL.txt", f"{FONTS}/overpass.woff2"]
        assert inputs(tree) == names
        fed = "".join(f"{name}\0{hashlib.sha256((tree / name).read_bytes()).hexdigest()}\n"
                      for name in names)
        assert digest(tree) == hashlib.sha256(fed.encode()).hexdigest()

    def test_the_builds_own_script_gives_the_same(self, tree):
        """The digest ``scripts/digest.mjs`` gives for this very tree."""
        assert digest(tree) == "4e4da017ed3abaa18cc171443c35024d1f9088e99af835c4c6e8dfc09125b24a"

    @pytest.mark.parametrize("name", [
        "oracle-app/node_modules/next/index.js", "oracle-app/.next/a.js", "oracle-app/out/a.js",
        "oracle-app/coverage/a.json", "oracle-app/src/entities/contract/meta.ts",
        "oracle-app/src/plugins/queues/entities/contract.ts", "oracle-app/src/ui/generated/a.css",
        "oracle-app/tests/a.ts", "oracle-app/src/ui/card.test.tsx", "oracle-app/src/a.test.ts",
        "oracle-app/next-env.d.ts", "oracle-app/tsconfig.tsbuildinfo",
        "oracle-app/src/.DS_Store", f"{FONTS}/.DS_Store", "design/oracle/notes.md"])
    def test_what_is_made_or_only_tests_does_not_count(self, tree, name):
        before = digest(tree)
        _write(tree, name, "changed")
        assert digest(tree) == before

    @pytest.mark.parametrize("name", [
        "oracle-app/package.json", "oracle-app/.npmrc", "oracle-app/scripts/build.mjs",
        "oracle-app/src/tests/a.ts", "oracle-app/src/out/a.ts", TOKENS, f"{FONTS}/more.woff2",
        "oracle-app/src/plugins/queues/ui/contract.ts"])
    def test_everything_else_does(self, tree, name):
        before = digest(tree)
        _write(tree, name, "changed")
        assert digest(tree) != before

    def test_a_file_moved_counts(self, tree):
        before = digest(tree)
        (tree / "oracle-app/src/app/page.tsx").rename(tree / "oracle-app/src/page.tsx")
        assert digest(tree) != before

    def test_paths_are_sorted_by_their_bytes(self, tree):
        for name in ("oracle-app/a/b.ts", "oracle-app/a-b.ts", "oracle-app/\u00e9.ts",
                     "oracle-app/Y.ts", "oracle-app/z.ts"):
            _write(tree, name, "")
        ours = [n for n in inputs(tree) if n.startswith("oracle-app/")]
        assert ours[:3] == ["oracle-app/Y.ts", "oracle-app/a-b.ts", "oracle-app/a/b.ts"]
        assert ours[-2:] == ["oracle-app/z.ts", "oracle-app/\u00e9.ts"]


class TestWhatIsShipped:
    def test_the_build_is_made_from_these_sources(self):
        assert (FOLDER / RECORD).is_file(), "the app was never built; see this file's docstring"
        built = json.loads((FOLDER / RECORD).read_text("utf-8"))["digest"]
        assert built == digest(ROOT), "the app's sources changed since it was built"

    def test_the_app_knows_itself_by_the_same_digest(self):
        """The name it compares with the Mac's, or it would load itself again."""
        assert (FOLDER / RECORD).is_file(), "the app was never built; see this file's docstring"
        built = json.loads((FOLDER / RECORD).read_text("utf-8"))["digest"]
        assert f'BUILD = "{built}"' in (GENERATED / "build.ts").read_text("utf-8")

    def test_it_lists_every_file_and_can_be_served(self):
        assert (FOLDER / RECORD).is_file(), "the app was never built; see this file's docstring"
        listed = set(json.loads((FOLDER / RECORD).read_text("utf-8"))["files"])
        there = {path.relative_to(FOLDER).as_posix() for path in FOLDER.rglob("*")
                 if path.is_file() and path.name != ".DS_Store"} - {RECORD}
        assert listed == there
        assert AppFiles.read(FOLDER).at("") is not None


class TestWhatIsGenerated:
    """The types and the style sheet are kept, so the import rules can read a
    fresh checkout; ``npm run generate`` in ``oracle-app/`` writes them again."""

    def test_every_schema_has_its_types_and_no_types_are_left_over(self):
        app = ROOT / APP / "src"
        there = {*app.glob("entities/contract/*.ts"), *app.glob("plugins/*/entities/contract.ts")}
        assert there == set(types_of_schemas())

    def test_the_types_are_made_from_the_schemas_of_today(self):
        for generated, schema in types_of_schemas().items():
            assert stale_sources(generated, schema) == []

    @pytest.mark.parametrize(("name", "source"), [
        ("tokens.css", TOKENS), ("look.ts", TOKENS), ("frame.ts", f"{APP}/package-lock.json")])
    def test_the_look_and_the_frame_are_made_from_the_sources_of_today(self, name, source):
        assert stale_sources(GENERATED / name, source) == []

    @pytest.mark.parametrize("head", [f"/*\n * {TOKENS} {'0' * 64}\n */\n", "/* by hand */"])
    def test_a_source_that_changed_or_is_not_named_is_found(self, tmp_path, head):
        (tmp_path / "look.ts").write_text(head)
        assert stale_sources(tmp_path / "look.ts", TOKENS) == [TOKENS]

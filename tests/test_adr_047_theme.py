"""ADR-047 D5 (ruling 5): every project's documents get one look.

The theme is files invariant writes into the docs project, ``_theme/invariant/``:
one template, one style sheet and the Overpass font with its licence. The style
sheet holds the tokens of ``design/oracle`` and ``design/archviz`` and is held to
them here, colour says the level the same way wherever it is written, and the
theme asks no other origin for anything. The files stay invariant's: a list of
what was written tells absent, current, older and changed apart, and a file the
project changed is kept and named until ``--force``. ``conf.py`` is never edited:
the lines it lacks are named, read without running it.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
import test_adr_018_starter as starter_tests
from test_adr_018_starter import git, run

from invariant.cli.commands.docs import theme as command
from invariant.core import git as git_reader
from invariant.core.levels import DEFAULT_LEVELS, Level
from invariant.core.manifest import DATA_DIR, Manifest
from invariant.core.needs import NeedType, default_types
from invariant.core.privacy import PrivacyScanner
from invariant.core.rules import RuleContext, all_rules, evaluate
from invariant.domains import doctheme
from invariant.domains.docs import conf_extensions

REPO = Path(__file__).resolve().parents[1]
SHEET = "static/invariant.css"
FONT = "static/fonts/overpass-latin.woff2"
LICENCE = "static/fonts/OFL.txt"

toy_python = starter_tests.toy_python

#: Each level's layer in Archviz, whose role the brand book gives it. An
#: interface is the one level that takes the accent, as its type does there.
LAYERS = {
    "system": "context", "subsystem": "application", "component": "component",
    "domain": "design", "function": "behaviour", "hardware": "hardware",
    "deployment": "infrastructure",
}


def shipped(name: str) -> str:
    return dict(doctheme.theme_files())[name].decode("utf-8")


def sheet() -> str:
    """The style sheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", shipped(SHEET), flags=re.DOTALL)


def variables(palette: str) -> dict[str, str]:
    """The variables the sheet sets for ``light`` or ``dark``."""
    blocks = re.findall(r":root \{([^}]*)\}", sheet())
    found = {}
    for block in blocks[: 1 if palette == "light" else 2]:
        found.update(re.findall(r"--([\w-]+):\s*([^;]+);", block))
    return found


def tokens(folder: str) -> dict:
    return json.loads((REPO / "design" / folder / "tokens.json").read_text(encoding="utf-8"))


def colours(folder: str, palette: str) -> dict[str, str]:
    """A token file's colours in one palette, each alias followed."""
    raw = {t["name"]: t["value"] for t in tokens(folder)["color"]["tokens"]}
    found = {}
    for name, value in raw.items():
        value = raw[value.strip("{}")] if isinstance(value, str) else value
        found[name] = value[palette]
    return found


def sized(kind: str) -> dict:
    return {t["name"]: t["value"] for t in tokens("oracle")[kind]["tokens"]}


# -- the files ------------------------------------------------------------------------


class TestWhatIsShipped:
    def test_one_template_one_sheet_and_the_font_with_its_licence(self):
        assert [name for name, _data in doctheme.theme_files()] == sorted(
            ["layout.html", LICENCE, FONT, SHEET, "theme.toml"]
        )

    def test_nothing_in_it_is_a_page_to_sphinx(self):
        assert not [n for n, _d in doctheme.theme_files() if n.endswith((".rst", ".md"))]

    def test_the_font_is_a_woff2_and_its_licence_is_the_open_font_licence(self):
        files = dict(doctheme.theme_files())
        assert files[FONT][:4] == b"wOF2" and len(files[FONT]) > 20_000
        licence = files[LICENCE].decode("utf-8")
        assert "Overpass Project Authors" in licence
        assert "SIL OPEN FONT LICENSE Version 1.1" in licence
        assert "TERMINATION" in licence and "DISCLAIMER" in licence

    def test_one_file_holds_the_three_weights(self):
        (face,) = re.findall(r"@font-face \{([^}]*)\}", sheet())
        assert "font-weight: 400 800;" in face and "url(\"fonts/overpass-latin.woff2\")" in face
        assert {400, 700, 800} == set(tokens("oracle")["type"]["weights"])

    def test_it_asks_no_other_origin(self):
        for name in (SHEET, "layout.html", "theme.toml"):
            assert not re.search(r"https?:|//[\w-]+\.|@import", shipped(name)), name
        for target in re.findall(r"url\(\"?([^)\"]+)", sheet()):
            assert f"static/{target}" in dict(doctheme.theme_files()), target

    def test_it_stores_nothing_and_has_no_switch(self):
        assert not re.search(r"localStorage|cookie|data-theme", shipped("layout.html"))

    def test_every_file_passes_the_privacy_scan(self, tmp_path):
        doctheme.write_theme(tmp_path)
        assert PrivacyScanner().scan_paths([tmp_path / "_theme"]) == []

    def test_the_sheet_and_the_template_are_whole(self):
        assert sheet().count("{") == sheet().count("}")
        template = shipped("layout.html")
        for part in ("{%- extends", "All pages", "On this page", "toctree(", 'role="main"'):
            assert part in template
        assert template.count("{%- block") == template.count("endblock")


# -- the tokens -------------------------------------------------------------------------


class TestTheTokens:
    @pytest.mark.parametrize("palette", ["light", "dark"])
    def test_every_colour_is_a_token_with_its_value(self, palette):
        page = colours("oracle", palette)
        drawn = {f"av-{name}": value for name, value in colours("archviz", palette).items()}
        known = {**page, **drawn}
        found = {
            name: value for name, value in variables(palette).items() if value.startswith("#")
        }
        assert found == {name: known[name] for name in found}
        assert {"bg", "panel", "rule", "ink", "dim", "edge"} <= set(found)
        roles = ("primary", "secondary", "tertiary", "accent", "neutral")
        assert {
            f"av-{role}{part}" for role in roles for part in ("", "-fill", "-group", "-ink")
        } <= set(found)

    def test_both_palettes_set_the_same_colours(self):
        light, dark = re.findall(r":root \{([^}]*)\}", sheet())[:2]
        names = [re.findall(r"--([\w-]+):\s*#", block) for block in (light, dark)]
        assert names[0] == names[1]

    def test_no_colour_stands_anywhere_else(self):
        rest = re.sub(r":root \{[^}]*\}", "", sheet())
        assert re.findall(r"#[0-9A-Fa-f]{3,8}\b|rgba?\(|hsla?\(", rest) == []

    def test_the_device_chooses_and_paper_is_light(self):
        assert "@media screen and (prefers-color-scheme: dark)" in sheet()

    def test_the_sizes_are_the_tokens(self):
        found = variables("light")
        sizes, space, radii = sized("size"), sized("spacing"), sized("radius")
        assert found["page-width"] == sizes["page-width"] == "720px"
        assert found["target-min"] == sizes["target-min"]
        assert found["button-height"] == sizes["button-height"]
        assert found["radius-card"] == radii["radius-card"]
        assert found["margin-side"] == space["margin-side"]["phone"]
        assert f":root {{ --margin-side: {space['margin-side']['mac']}; }}" in sheet()

    def test_the_type_is_the_tokens(self):
        styles = {s["name"]: s for s in tokens("oracle")["type"]["styles"]}
        reading = styles["reading"]
        assert f"font: 400 {reading['fontSize']}/{reading['lineHeight']} var(--sans)" in sheet()
        for size in styles["page-title"]["fontSize"].values():
            assert re.search(rf"\.body h1 \{{[^}}]*font-size: {size}", sheet())
        assert variables("light")["sans"] == tokens("oracle")["type"]["families"]["sans"]


def luminance(colour: str) -> float:
    parts = [int(colour[n:n + 2], 16) / 255 for n in (1, 3, 5)]
    red, green, blue = (
        p / 12.92 if p <= 0.03928 else ((p + 0.055) / 1.055) ** 2.4 for p in parts
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    high, low = sorted((luminance(one), luminance(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("palette", ["light", "dark"])
def test_both_palettes_can_be_read(palette):
    """Text at 4.5 to 1 on every ground it stands on, lines and marks at 3."""
    found = variables(palette)
    fills = [f"av-{role}-fill" for role in ("primary", "secondary", "tertiary", "accent",
                                           "neutral")]
    for text in ("ink", "dim"):
        for ground in ("bg", "panel", *fills):
            assert contrast(found[text], found[ground]) >= 4.5, (text, ground)
    for mark in ("edge", "av-line", "av-focus-ring", *(f[: -len("-fill")] for f in fills)):
        assert contrast(found[mark], found["bg"]) >= 3, mark


# -- colour says the level ----------------------------------------------------------------


def role_of(selector: str) -> str:
    """The role the sheet gives whatever ``selector`` names."""
    rules = re.findall(r"([^{}]+)\{\s*--tone: var\(--av-(\w+)\);", sheet())
    found = [role for selectors, role in rules if selector in selectors]
    assert len(found) == 1, (selector, found)
    return found[0]


class TestColourSaysTheLevel:
    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_page_chapter_need_and_drawing_agree(self, level):
        role = role_of(f'body[data-level="{level.folder}"]')
        assert role_of(f'"{level.folder}/index.html"') == role
        assert re.search(rf"\.needs_type_{level.type}\b", sheet())
        assert role_of(f".needs_type_{level.type},") == role
        classes = [m for m in re.findall(r":is\(\.node, \.cluster\):is\(([^)]*)\)", sheet())
                   if f".{level.id}" in m.split(", ")]
        assert len(classes) == 1 and role_of(classes[0]) == role
        look = doctheme.need_look(NeedType(level.type, "X_", "element"), DEFAULT_LEVELS)
        assert look.colour == colours("archviz", "light")[f"{role}-fill"]

    @pytest.mark.parametrize("level", DEFAULT_LEVELS, ids=lambda level: level.id)
    def test_the_role_is_the_one_the_levels_layer_names(self, level):
        raw = {t["name"]: t["value"] for t in tokens("archviz")["color"]["tokens"]}
        role = role_of(f'body[data-level="{level.folder}"]')
        if level.id == "interface":
            assert role == "accent"
        else:
            assert raw[f"layer-{LAYERS[level.id]}"] == f"{{{role}}}"

    def test_a_decision_is_accent_and_a_requirement_neutral(self):
        raw = {t["name"]: t["value"] for t in tokens("archviz")["color"]["tokens"]}
        assert raw["rel-decide"] == "{accent}" and role_of(".needs_type_dec") == "accent"
        assert raw["layer-trace"] == "{neutral}" and role_of(".needs_type_req") == "neutral"

    def test_the_template_knows_the_folders_of_the_levels(self):
        listed = re.search(r"level_folders = (\[.*?\])", shipped("layout.html"), re.DOTALL)
        assert ast.literal_eval(listed.group(1)) == [level.folder for level in DEFAULT_LEVELS]


class TestHowANeedTypeIsDrawn:
    def look(self, directive, role, levels=DEFAULT_LEVELS):
        return doctheme.need_look(NeedType(directive, "X_", role), levels)

    def test_every_default_type_has_its_own_title(self):
        titles = [doctheme.need_look(kind, DEFAULT_LEVELS).title for kind in default_types()]
        assert len(set(titles)) == len(titles)
        assert {"System", "Component", "Interface", "Decision", "Guideline rule"} <= set(titles)

    def test_a_type_of_the_projects_own_is_drawn_by_its_role(self):
        port = self.look("port", "element")
        assert (port.title, port.shape) == ("Port", "component")
        assert port.colour == self.look("comp", "element").colour

    def test_a_type_that_is_a_levels_own_is_drawn_as_that_level(self):
        levels = (Level("hardware", "devices", "Devices", type="board"),)
        assert self.look("board", "element", levels).colour == self.look("hw", "element").colour

    def test_a_type_with_no_role_is_neutral(self):
        instr = self.look("instr", None)
        assert instr.title == "Instr"
        assert instr.colour == colours("archviz", "light")["neutral-fill"]

    def test_every_shape_is_one_both_drawing_engines_know(self):
        known = {"agent", "artifact", "card", "component", "database", "file", "folder",
                 "frame", "hexagon", "node", "package", "queue", "rectangle", "stack",
                 "storage", "usecase"}
        assert {doctheme.need_look(k, DEFAULT_LEVELS).shape for k in default_types()} <= known


# -- writing it, and how it stands ------------------------------------------------------------


@pytest.fixture
def srcdir(tmp_path):
    (tmp_path / "conf.py").write_text("extensions = []\n", encoding="utf-8")
    (tmp_path / "index.rst").write_text("Toy\n===\n", encoding="utf-8")
    return tmp_path


def tree(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()
    }


def as_an_older_one_wrote(srcdir: Path, name: str, text: str) -> None:
    """``name`` as an earlier version of the theme shipped and listed it."""
    home = srcdir / doctheme.HOME
    (home / name).parent.mkdir(parents=True, exist_ok=True)
    (home / name).write_text(text, encoding="utf-8")
    path = home / doctheme.LIST
    listed = json.loads(path.read_text(encoding="utf-8"))
    listed["files"][name] = doctheme._digest(text.encode("utf-8"))
    path.write_text(json.dumps(listed), encoding="utf-8")


class TestWriting:
    def test_it_is_written_under_its_folder_and_nowhere_else(self, srcdir):
        before = tree(srcdir)
        assert doctheme.theme_state(srcdir) == doctheme.ThemeState("absent")
        done = doctheme.write_theme(srcdir)
        after = tree(srcdir)
        assert set(after) - set(before) == set(doctheme.theme_paths())
        assert {name: after[name] for name in before} == before
        assert after[f"{doctheme.HOME}/{FONT}"] == dict(doctheme.theme_files())[FONT]
        assert done.written == tuple(name for name, _data in doctheme.theme_files())
        assert (done.kept, done.removed) == ((), ())
        assert doctheme.theme_state(srcdir).current

    def test_a_second_run_changes_nothing(self, srcdir):
        doctheme.write_theme(srcdir)
        before = {p: p.stat().st_mtime_ns for p in srcdir.rglob("*") if p.is_file()}
        assert doctheme.write_theme(srcdir).written == ()
        assert {p: p.stat().st_mtime_ns for p in srcdir.rglob("*") if p.is_file()} == before

    def test_an_older_version_is_named_and_replaced(self, srcdir):
        doctheme.write_theme(srcdir)
        as_an_older_one_wrote(srcdir, SHEET, "/* last year's */\n")
        found = doctheme.theme_state(srcdir)
        assert (found.state, found.behind, found.changed) == ("older", (SHEET,), ())
        assert SHEET in found.describe() and "invariant docs theme" in found.describe()
        assert doctheme.write_theme(srcdir).written == (SHEET,)
        assert doctheme.theme_state(srcdir).current

    def test_a_file_that_is_missing_is_written_again(self, srcdir):
        doctheme.write_theme(srcdir)
        (srcdir / doctheme.HOME / FONT).unlink()
        assert doctheme.theme_state(srcdir) == doctheme.ThemeState("older", (), (FONT,))
        assert doctheme.write_theme(srcdir).written == (FONT,)

    def test_a_file_the_project_changed_is_kept_and_named(self, srcdir):
        doctheme.write_theme(srcdir)
        page = srcdir / doctheme.HOME / "layout.html"
        page.write_text("ours\n", encoding="utf-8")
        found = doctheme.theme_state(srcdir)
        assert (found.state, found.changed) == ("changed", ("layout.html",))
        assert "layout.html" in found.describe() and "--force" in found.describe()
        done = doctheme.write_theme(srcdir)
        assert (done.written, done.kept) == ((), ("layout.html",))
        assert page.read_text(encoding="utf-8") == "ours\n"
        assert doctheme.theme_state(srcdir).state == "changed"

    def test_a_changed_file_does_not_hold_the_others_back(self, srcdir):
        doctheme.write_theme(srcdir)
        as_an_older_one_wrote(srcdir, "theme.toml", "# last year's\n")
        (srcdir / doctheme.HOME / "layout.html").write_text("ours\n", encoding="utf-8")
        assert doctheme.theme_state(srcdir) == doctheme.ThemeState(
            "changed", ("layout.html",), ("theme.toml",)
        )
        assert doctheme.write_theme(srcdir).written == ("theme.toml",)

    def test_a_change_taken_back_is_no_change(self, srcdir):
        """The list keeps the digest of what was written, not of what is new."""
        doctheme.write_theme(srcdir)
        as_an_older_one_wrote(srcdir, "layout.html", "last year's\n")
        page = srcdir / doctheme.HOME / "layout.html"
        page.write_text("ours\n", encoding="utf-8")
        doctheme.write_theme(srcdir)
        page.write_text("last year's\n", encoding="utf-8")
        assert doctheme.theme_state(srcdir).state == "older"

    def test_force_writes_invariants_over_it(self, srcdir):
        doctheme.write_theme(srcdir)
        (srcdir / doctheme.HOME / "layout.html").write_text("ours\n", encoding="utf-8")
        assert doctheme.write_theme(srcdir, force=True).written == ("layout.html",)
        assert doctheme.theme_state(srcdir).current

    def test_what_is_no_longer_shipped_goes_unless_the_project_changed_it(self, srcdir):
        doctheme.write_theme(srcdir)
        as_an_older_one_wrote(srcdir, "static/old.css", "a {}\n")
        as_an_older_one_wrote(srcdir, "static/kept.css", "b {}\n")
        (srcdir / doctheme.HOME / "static/kept.css").write_text("ours\n", encoding="utf-8")
        assert doctheme.theme_state(srcdir) == doctheme.ThemeState(
            "older", (), ("static/old.css",)
        )
        done = doctheme.write_theme(srcdir)
        assert done.removed == ("static/old.css",)
        assert not (srcdir / doctheme.HOME / "static/old.css").exists()
        assert (srcdir / doctheme.HOME / "static/kept.css").read_text(encoding="utf-8") == "ours\n"
        assert doctheme.theme_state(srcdir).current

    @pytest.mark.parametrize("text", ["not json", "[]", '{"files": 3}', "{}"])
    def test_without_a_list_nothing_of_the_projects_is_replaced(self, srcdir, text):
        doctheme.write_theme(srcdir)
        home = srcdir / doctheme.HOME
        (home / doctheme.LIST).write_text(text, encoding="utf-8")
        assert doctheme.theme_state(srcdir).current, "the files are the shipped ones"
        (home / "layout.html").write_text("whose?\n", encoding="utf-8")
        assert doctheme.write_theme(srcdir).kept == ("layout.html",)
        assert (home / "layout.html").read_text(encoding="utf-8") == "whose?\n"

    def test_a_list_that_names_a_file_elsewhere_reaches_nothing(self, srcdir):
        doctheme.write_theme(srcdir)
        ours = srcdir / "index.rst"
        path = srcdir / doctheme.HOME / doctheme.LIST
        listed = json.loads(path.read_text(encoding="utf-8"))
        digest = doctheme._digest(ours.read_bytes())
        listed["files"].update({"../../index.rst": digest, str(ours): digest})
        path.write_text(json.dumps(listed), encoding="utf-8")
        assert doctheme.write_theme(srcdir).removed == ()
        assert ours.is_file()


# -- conf.py -------------------------------------------------------------------------------


LOOK = "\n".join(doctheme.conf_lines())
MERMAID = "extensions = ['sphinx_needs', 'sphinxcontrib.mermaid']\n"


class TestConfLines:
    def missing(self, tmp_path, text: str) -> list[str]:
        conf = tmp_path / "conf.py"
        conf.write_text(text, encoding="utf-8")
        missing = doctheme.missing_conf_lines(conf, conf_extensions(conf))
        return [line.split(" = ")[0] for line in missing]

    def test_each_line_is_python_and_says_one_thing(self):
        for line in doctheme.conf_lines():
            (node,) = ast.parse(line).body
            assert isinstance(node, ast.Assign)
            ast.literal_eval(node.value)
        assert doctheme.conf_lines()[:2] == (
            'html_theme = "invariant"', 'html_theme_path = ["_theme"]',
        )

    def test_a_conf_with_them_lacks_none(self, tmp_path):
        assert self.missing(tmp_path, MERMAID + LOOK) == []

    def test_a_conf_without_them_lacks_them_all(self, tmp_path):
        assert self.missing(tmp_path, MERMAID) == [
            "html_theme", "html_theme_path", "mermaid_light_theme", "mermaid_dark_theme",
            "mermaid_init_config",
        ]

    def test_a_project_without_drawings_is_asked_for_the_theme_alone(self, tmp_path):
        assert self.missing(tmp_path, "extensions = []\n") == ["html_theme", "html_theme_path"]

    def test_extensions_nobody_can_tell_may_be_drawings(self, tmp_path):
        assert len(self.missing(tmp_path, "extensions = load()\n")) == 5

    def test_a_projects_own_entries_beside_them_are_its_own(self, tmp_path):
        text = MERMAID + LOOK.replace('["_theme"]', '("_themes", "_theme")').replace(
            '"startOnLoad": False,', '"startOnLoad": False, "logLevel": 1,'
        )
        assert self.missing(tmp_path, text) == []

    def test_another_value_is_a_missing_line(self, tmp_path):
        text = MERMAID + LOOK.replace('"invariant"', '"alabaster"').replace("Overpass, ", "")
        assert self.missing(tmp_path, text) == ["html_theme", "mermaid_init_config"]

    def test_the_last_value_counts_and_one_built_at_run_time_cannot_be_read(self, tmp_path):
        text = MERMAID + LOOK + "\nhtml_theme = pick()\nhtml_theme_path = ['a']\n"
        assert self.missing(tmp_path, text) == ["html_theme", "html_theme_path"]

    @pytest.mark.parametrize("text", ["extensions = [\n", "x = 1\n\x00"])
    def test_a_conf_that_cannot_be_read_lacks_them_all(self, tmp_path, text):
        assert len(self.missing(tmp_path, text)) == 5

    def test_no_conf_lacks_them_all(self, tmp_path):
        assert len(doctheme.missing_conf_lines(tmp_path / "conf.py", None)) == 5


# -- doctor's row ----------------------------------------------------------------------------


def docs_manifest(root: Path, fmt: str = "sphinx") -> Manifest:
    body = {
        "version": 1, "project": {"name": "t", "ecosystems": ["generic"]},
        "docs": {"format": fmt},
    }
    return Manifest.from_raw(body, root=root, path=root / "m.yaml", env={})


class TestDoctorsRow:
    @pytest.fixture
    def root(self, tmp_path):
        (tmp_path / "docs" / "architecture").mkdir(parents=True)
        (tmp_path / "docs" / "conf.py").write_text(MERMAID + LOOK, encoding="utf-8")
        return tmp_path

    def test_none_where_no_docs_project_carries_it(self, tmp_path):
        assert doctheme.theme_row(docs_manifest(tmp_path, "markdown"), conf_extensions) is None
        assert doctheme.theme_row(docs_manifest(tmp_path), conf_extensions) is None

    def test_absent_and_older_do_not_pass(self, root):
        manifest = docs_manifest(root)
        assert doctheme.theme_row(manifest, conf_extensions)[:2] == ("docs theme", False)
        doctheme.write_theme(root / "docs")
        assert doctheme.theme_row(manifest, conf_extensions)[1] is True
        as_an_older_one_wrote(root / "docs", SHEET, "/* old */\n")
        label, passed, said = doctheme.theme_row(manifest, conf_extensions)
        assert (label, passed) == ("docs theme", False) and said.startswith("older")

    def test_a_projects_own_version_passes_and_is_named(self, root):
        doctheme.write_theme(root / "docs")
        (root / "docs" / doctheme.HOME / "layout.html").write_text("ours\n", encoding="utf-8")
        _label, passed, said = doctheme.theme_row(docs_manifest(root), conf_extensions)
        assert passed and said.startswith("changed: layout.html")

    def test_a_conf_that_does_not_use_it_does_not_pass(self, root):
        doctheme.write_theme(root / "docs")
        (root / "docs" / "conf.py").write_text("extensions = []\n", encoding="utf-8")
        _label, passed, said = doctheme.theme_row(docs_manifest(root), conf_extensions)
        assert not passed and said.endswith("conf.py lacks html_theme, html_theme_path")


# -- the command ------------------------------------------------------------------------------


class TestTheCommand:
    @pytest.fixture
    def ran(self, srcdir):
        """The command as the composition root calls it, and what it said."""

        def run(**flags):
            said = []

            def out(args, payload, text):
                said.append((payload, text))
                return 0

            args = SimpleNamespace(**{"check": False, "force": False, **flags})
            code = command.theme_command(
                args, srcdir=srcdir, theme=doctheme, extensions=conf_extensions, out=out
            )
            ((payload, text),) = said
            assert json.loads(json.dumps(payload)) == payload
            return code, payload, text

        return run

    def test_check_says_absent_and_writes_nothing(self, ran, srcdir):
        code, payload, text = ran(check=True)
        assert code == 1 and payload["state"] == "absent" and "the theme is absent" in text
        assert not (srcdir / doctheme.THEMES).exists()

    def test_it_writes_and_names_the_lines_conf_py_lacks(self, ran, srcdir):
        conf = (srcdir / "conf.py").read_bytes()
        code, payload, text = ran()
        assert code == 0 and payload["state"] == "current"
        assert payload["written"] == [name for name, _data in doctheme.theme_files()]
        assert f"wrote  {SHEET}" in text and 'html_theme = "invariant"' in text
        assert payload["conf_lines_missing"] == list(doctheme.conf_lines()[:2])
        assert (srcdir / "conf.py").read_bytes() == conf, "conf.py is the project's"
        assert ran(check=True)[0] == 0

    def test_a_changed_file_is_named_and_kept_until_force(self, ran, srcdir):
        ran()
        (srcdir / doctheme.HOME / "layout.html").write_text("ours\n", encoding="utf-8")
        for flags in ({"check": True}, {}):
            code, payload, text = ran(**flags)
            assert code == 1 and payload["changed"] == ["layout.html"], flags
            assert "layout.html" in text and "--force" in text
        code, payload, _text = ran(force=True)
        assert code == 0 and payload["written"] == ["layout.html"]

    def test_a_conf_with_the_lines_is_told_nothing_of_them(self, ran, srcdir):
        (srcdir / "conf.py").write_text(MERMAID + LOOK, encoding="utf-8")
        _code, payload, text = ran()
        assert payload["conf_lines_missing"] == [] and "conf.py" not in text

    def test_what_was_removed_is_named(self, ran, srcdir):
        ran()
        as_an_older_one_wrote(srcdir, "static/old.css", "a {}\n")
        _code, payload, text = ran()
        assert payload["removed"] == ["static/old.css"] and "removed  static/old.css" in text

    def test_it_imports_no_host_code(self):
        tree_ = ast.parse(Path(command.__file__).read_text(encoding="utf-8"))
        assert not [n for n in ast.walk(tree_) if isinstance(n, ast.ImportFrom) and n.level]


# -- this repository --------------------------------------------------------------------------


def test_this_repositorys_documents_have_the_look():
    docs = REPO / "docs"
    assert doctheme.theme_state(docs).current, doctheme.theme_state(docs).describe()
    assert doctheme.missing_conf_lines(docs / "conf.py", conf_extensions(docs / "conf.py")) == ()


def test_the_scaffold_carries_the_theme_where_the_starter_does():
    assert doctheme.SHIPPED == DATA_DIR / "scaffold" / "sphinx" / "_theme" / "invariant"


# -- a file that is no text ---------------------------------------------------------------------


class TestTheFontInAChange:
    """The font is the first file invariant ships and writes into a project that
    is no text. Whatever reads a change as text has to take it as it is: every
    rule, on what the change commits and on what it has not committed yet."""

    PLACE = "invariant-docs/_theme"

    @pytest.fixture
    def worktree(self, toy_python, capsys, tmp_path):
        """A session's worktree: main has the starter without its theme, the
        change commits the theme and has one more file that is no text staged."""
        code, text = run(capsys, "init", "--home", "repo", "--ecosystem", "python")
        assert code == 0, text
        # Beside the default set: a rule that reads every file there is.
        ruleset = toy_python / "invariant-docs" / "guidelines" / "ruleset.yaml"
        ruleset.write_text(ruleset.read_text(encoding="utf-8") + EVERY_FILE, encoding="utf-8")
        git(toy_python, "add", "-A", "--", ".", f":!{self.PLACE}")
        git(toy_python, "commit", "-qm", "init")
        wt = tmp_path / "wt"
        git(toy_python, "worktree", "add", "-q", str(wt), "-b", "session/one")
        doctheme.write_theme(wt / "invariant-docs")
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "the look")
        (wt / "pkg" / "alpha" / "data.bin").write_bytes(b"\x00\xff\xfe\x80")
        git(wt, "add", "-A")
        return wt

    def context(self, wt: Path, **more) -> RuleContext:
        session = {"id": "one", "worktree": str(wt), "base": "main", "branch": "session/one"}
        return RuleContext(manifest=Manifest.locate(wt), cwd=wt, session=session, **more)

    def test_every_rule_judges_it(self, worktree):
        changed = {str(path) for path in git_reader.changed_files(worktree, "main")}
        assert any(path.endswith(f"{doctheme.HOME}/{FONT}") for path in changed)
        assert any(path.endswith("data.bin") for path in changed)
        verdicts = evaluate([spec.id for spec in all_rules()], self.context(worktree))
        raised = [v.verdict.message for v in verdicts if " raised " in v.verdict.message]
        assert raised == []
        (read,) = [v.verdict for v in verdicts if v.rule_id == "guidelines.mechanical_clean"]
        assert read.ok and FONT in read.detail and "data.bin" in read.detail, read.detail

    def test_a_commit_of_it_is_screened(self, worktree):
        payload = {"tool_name": "Bash", "tool_input": {"command": "git commit -m data"}}
        (found,) = evaluate(["privacy.clean"], self.context(worktree, payload=payload))
        assert found.verdict.ok, found.verdict.message


#: A rule that reads every file of a change.
EVERY_FILE = """\
  - id: docs.no-marker
    section: docs
    title: No marker
    statement: No file holds the marker.
    severity: blocker
    phases: [review, landing]
    applies_to: ["**"]
    check: {kind: pattern, engine: regex, in: any, match: "NEVER-WRITE-THIS"}
"""


class TestTheHealthCheckShowsIt:
    """`doctor` names the look; it warns and never fails over it (ADR-047 D5)."""

    def row(self, capsys) -> dict:
        _code, out = run(capsys, "doctor", "--json")
        rows = json.loads(out[out.index("{"):])["checks"]
        return next(row for row in rows if row["check"] == "docs theme")

    def test_current_is_quiet_and_absent_is_a_warning(self, toy_python, capsys):
        code, out = run(capsys, "init", "--home", "repo", "--ecosystem", "python", "--name", "toy")
        assert code == 0, out
        row = self.row(capsys)
        assert (row["ok"], row["warn"]) == (True, False) and row["detail"].startswith("current")
        shutil.rmtree(toy_python / starter_tests.SRC / "_theme")
        row = self.row(capsys)
        assert (row["ok"], row["warn"]) == (True, True) and row["detail"].startswith("absent")

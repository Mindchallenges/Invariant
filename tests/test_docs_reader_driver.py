"""The driver, which runs under a project's own Sphinx (ADR-045 I20).

Its logic is run here against a stand-in for the few names of Sphinx it uses.
The last class builds a small real project from its commit to its pages; it
needs a real Sphinx with sphinx-needs, named the way the other tests of a real
build are: ``INVARIANT_TEST_SPHINX_BUILD``.
"""

from __future__ import annotations

import ast
import importlib.util
import itertools
import json
import os
import subprocess
import sys
import types
from pathlib import Path
from unittest.mock import ANY

import pytest
from conftest import write_manifest

from invariant.oracle.documents.builds import DRIVER, Builds, Project
from invariant.oracle.documents.running import LowPriority


@pytest.fixture
def driver():
    spec = importlib.util.spec_from_file_location("docs_reader_driver", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Title:
    def __init__(self, text):
        self.text = text

    def astext(self):
        return self.text


class Tree(dict):
    """A table of contents node: its caption and entries."""


class Contents:
    def __init__(self, *trees):
        self.trees = trees

    def findall(self, kind):
        assert kind is Tree
        return iter(self.trees)


class OldContents:
    """The same before docutils 0.18."""

    def __init__(self, *trees):
        self.trees = trees

    def traverse(self, kind):
        return list(self.trees)


def tree(*entries, caption=None):
    return Tree(caption=caption, entries=[(title, ref) for ref, title in entries])


@pytest.fixture
def env():
    return types.SimpleNamespace(
        titles={name: Title(name.title()) for name in ("index", "a", "a/b", "c", "lost")},
        found_docs={"index", "a", "a/b", "c", "lost"},
        tocs={"index": Contents(tree(("a", None), ("https://x.example", "Out"), caption="Design"),
                                tree(("c", "Sea"), ("self", None), caption="Rest")),
              "a": OldContents(tree(("a/b", None), ("index", None), caption="Inner")),
              "a/b": Contents(tree(("a", None)))})


@pytest.fixture
def sphinx(monkeypatch, env):
    """Sphinx as the driver sees it. ``app.steps`` is what a build does."""
    made = types.SimpleNamespace(steps=[], built=None, config={"needs_build_json": True},
                                 plantuml="plantuml")

    class Config(dict):
        root_doc, html_title, project = "index", "Billing docs", "Billing"

        @property
        def plantuml(self):
            return made.plantuml

    class Sphinx:
        def __init__(self, src, conf, out, doctrees, builder, confoverrides, status, warning,
                     freshenv):
            assert (src, builder, status, freshenv) == (conf, "html", None, True)
            made.built, self.warning, self.out = self, warning, Path(out)
            self.src, self.overrides, self.heard = src, confoverrides, {}
            self.config, self.env, self.writers = Config(made.config), env, {}
            env.doc2path = lambda name, base: f"{name}.rst"
            self.builder = types.SimpleNamespace(
                imagedir="_images", imgpath="../_images", outdir=str(self.out), config=self.config,
                srcdir=src, search=True, relations={"a": ["index", "index", "a/b"]},
                get_target_uri=lambda name: name + ".html")
            self.out.mkdir(parents=True)

        def connect(self, event, call, priority):
            self.heard[event] = call

        def add_node(self, node, override, html):
            assert override
            self.writers[node.__name__] = html

        def page(self, name, **context):
            self.heard["html-page-context"](self, name, "page.html", context, None)

        def build(self, force_all):
            assert force_all
            for step in made.steps:
                step(self)

    package = types.ModuleType("sphinx")
    package.__path__ = []
    package.addnodes = types.SimpleNamespace(toctree=Tree)
    application = types.ModuleType("sphinx.application")
    application.Sphinx = Sphinx
    monkeypatch.setitem(sys.modules, "sphinx", package)
    monkeypatch.setitem(sys.modules, "sphinx.application", application)
    return made


def load(out, name):
    return json.loads((out / name).read_text(encoding="utf-8"))


def test_what_a_build_leaves(driver, sphinx, tmp_path):
    def build(app):
        app.page("a", title="A <b>b</b>", body="<p>a</p>", toc="<ul></ul>")
        app.page("genindex", title="Index")
        app.page("a", title="Twice")
        app.page("index", title="Home", body="<p>h</p>")
        (app.out / "_images").mkdir()
        (app.out / "_images" / "x.png").write_bytes(b"png")
        (app.out / "needs.json").write_text("{}", encoding="utf-8")
        app.warning.write(f"\x1b[31m{app.src}/a.rst:3: WARNING: twice\x1b[39;49;00m\n  and more\n\n"
                          "WARNING: loose\n")

    sphinx.steps.append(build)
    assert driver.build(tmp_path / "src", tmp_path / "out") == 0
    out = tmp_path / "out"
    assert load(out, "pages/1.json") == {
        "format": 1, "name": "a", "address": "a.html", "title": "A <b>b</b>", "body": "<p>a</p>",
        "contents": "<ul></ul>", "before": "index", "after": "a/b", "source": "a.rst"}
    assert load(out, "pages/2.json")["before"] is None
    assert load(out, "said.json") == {"format": 1, "error": None, "count": 2, "warnings": [
        "a.rst:3: WARNING: twice\n  and more", "WARNING: loose"]}
    assert sorted(p.name for p in out.iterdir()) == ["book.json", "images", "needs.json", "pages",
                                                     "said.json"]
    assert sphinx.built.builder.search is False
    assert sphinx.built.overrides["needs_build_json"] == "1"


def test_the_book_is_the_pages_in_reading_order(driver, sphinx, env, tmp_path):
    sphinx.steps.append(lambda app: app.page("c", title="C"))
    driver.build(tmp_path / "src", tmp_path / "out")
    book = load(tmp_path / "out", "book.json")
    assert (book["title"], book["project"], book["front"], book["images"]) == (
        "Billing docs", "Billing", "index", "_images")
    assert [tuple(p.values()) for p in book["pages"]] == [
        ("index", "Index", 0, None, False, None), ("a", "A", 1, "Design", False, None),
        ("a/b", "A/B", 2, "Design", False, None), ("c", "Sea", 1, "Rest", False, 1),
        ("lost", "Lost", 0, None, True, None)]


def test_a_long_chain_of_pages_is_walked_without_recursion(driver, sphinx, env):
    names = [f"p{n}" for n in range(5000)]
    env.titles = {name: Title(name) for name in names}
    env.tocs = {a: Contents(tree((b, None))) for a, b in itertools.pairwise(names)}
    book = driver.book_of(env, "p0", {})
    assert [p["depth"] for p in book] == list(range(5000))
    assert [p["name"] for p in driver.book_of(env, "gone", {})] == sorted(names)


def test_a_project_without_needs_is_not_warned_of_our_own_question(driver, sphinx, tmp_path):
    sphinx.config = {}
    sphinx.steps.append(lambda app: app.warning.write(
        "WARNING: unknown config value 'needs_build_json' in override, ignoring\n"))
    assert driver.build(tmp_path / "src", tmp_path / "out") == 0
    assert load(tmp_path / "out", "said.json")["count"] == 0
    assert not (tmp_path / "out" / "needs.json").exists()


def test_what_ends_a_build_is_said_and_nothing_of_ours_is_left(driver, sphinx, tmp_path):
    def broken(app):
        raise RuntimeError(f"no theme in {app.src}/conf.py")

    sphinx.steps.append(broken)
    assert driver.build(tmp_path / "src", tmp_path / "out") == 2
    assert load(tmp_path / "out", "said.json")["error"] == "RuntimeError: no theme in conf.py"
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["said.json"]


def test_many_warnings_are_counted_and_the_first_kept(driver, sphinx, tmp_path):
    sphinx.steps.append(lambda app: app.warning.write("x: WARNING: y\n" * 500))
    driver.build(tmp_path / "src", tmp_path / "out")
    said = load(tmp_path / "out", "said.json")
    assert (said["count"], len(said["warnings"])) == (500, driver.WARNINGS_KEPT)


def test_it_imports_the_standard_library_and_sphinx_alone():
    found = set()
    for node in ast.walk(ast.parse(DRIVER.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {name.name.split(".")[0] for name in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0
            found.add(node.module.split(".")[0])
    assert found - set(sys.stdlib_module_names) == {"sphinx", "docutils"}


# -- drawings ------------------------------------------------------------------

#: Stands in for PlantUML: a picture that says which palette it was asked in,
#: or what its drawing tells it to do.
PLANTUML = f"""#!{sys.executable}
import os, sys, time
args, source = sys.argv[1:], sys.stdin.read()
open(os.environ["CALLS"], "a").write(source.split()[0] + "\\n")
if "SLOW" in source: time.sleep(60)
if "WRONG" in source: sys.stdout.write("\\x89PNG an error"); sys.exit(200)
if "NOJAVA" in source: sys.exit("The operation couldn't be completed. Unable to locate a Java Runtime.")
config = open(args[args.index("-config") + 1]).read()
sys.stdout.buffer.write(b"\\x89PNG\\r\\n\\x1a\\n" + repr((config[:900], os.getcwd(), args[-1], source,
    os.environ["PLANTUML_LIMIT_SIZE"])).encode())
"""


@pytest.fixture
def drawing(sphinx, tmp_path, monkeypatch):
    """The driver's own writer, taken from a build, with a page to write into."""
    program = tmp_path / "plantuml"
    program.write_text(PLANTUML, encoding="utf-8")
    program.chmod(0o755)
    monkeypatch.setenv("CALLS", str(tmp_path / "calls"))
    (tmp_path / "src" / "design").mkdir(parents=True)
    module = types.ModuleType("sphinxcontrib.plantuml")
    module.plantuml = type("plantuml", (), {})
    monkeypatch.setitem(sys.modules, "sphinxcontrib.plantuml", module)
    skip = type("SkipNode", (Exception,), {})
    docutils = types.ModuleType("docutils")
    docutils.nodes = types.SimpleNamespace(SkipNode=skip)
    monkeypatch.setitem(sys.modules, "docutils", docutils)

    class Drawing:
        command, kept = str(program), None

        def __call__(self, driver, *sources):
            bodies = []

            def build(app):
                assert app.writers["plantuml"][1] is None
                for source in sources:
                    writer = types.SimpleNamespace(
                        body=[], builder=app.builder)
                    with pytest.raises(skip):
                        app.writers["plantuml"][0](writer, {"uml": source, "incdir": "design",
                                                            "ids": ["d1"], "filename": "x.rst"})
                    bodies.append("".join(writer.body))

            sphinx.steps[:] = [build]
            sphinx.plantuml = self.command
            out = tmp_path / f"out{len(list(tmp_path.glob('out*')))}"
            assert driver.build(tmp_path / "src", out, self.kept) == 0
            return out, bodies

        def calls(self):
            file = tmp_path / "calls"
            found = file.read_text(encoding="utf-8").split() if file.exists() else []
            file.unlink(missing_ok=True)
            return found

    return Drawing()


def test_a_drawing_is_made_once_a_palette_at_the_place_it_stands(driver, drawing, tmp_path):
    out, (body,) = drawing(driver, 'a -> "b" : <c>')
    assert body.startswith('<div class="plantuml" id="d1"><img class="light" src="../_images/drawn-')
    assert body.count('alt="a -&gt; &quot;b&quot; : &lt;c&gt;"') == 2
    pictures = sorted((out / "images").iterdir())
    dark, light = (p.read_text(encoding="latin-1") for p in pictures)
    assert '#FFFFFF' in light and '#0F2A43' in dark
    assert str((tmp_path / "src" / "design").resolve()) in light and "16384" in light
    assert drawing.calls() == ["a", "a"]


def test_an_unchanged_drawing_is_not_made_again(driver, drawing):
    out, first = drawing(driver, "a -> b", "a -> b", "!include x\n")
    assert drawing.calls() == ["a", "a", "!include", "!include"]
    drawing.kept = out / "images"
    again, second = drawing(driver, "a -> b", "b -> c", "!include x\n")
    assert first[0] == second[0]
    # What it includes may be another now, and nothing here says so.
    assert drawing.calls() == ["b", "b", "!include", "!include"]
    names = {p.name for p in (again / "images").iterdir()}
    assert len([n for n in names if n.startswith("drawn-")]) == 4
    assert len([n for n in names if n.startswith("once-")]) == 2


@pytest.mark.parametrize(("source", "why"), [("WRONG", "mistake"), ("NOJAVA", "no-program"),
                                             ("SLOW", "too-long")])
def test_a_drawing_that_is_not_made_shows_its_source_and_why(driver, drawing, monkeypatch, source, why):
    monkeypatch.setattr(driver, "DRAWING_SECONDS", 1 if source == "SLOW" else 60)
    out, (body,) = drawing(driver, f"{source} <x>")
    assert body == (f'<div class="plantuml" id="d1" data-undrawn="{why}"><pre>{source} &lt;x&gt;</pre>'
                    "</div>\n")
    assert not (out / "images").exists() and len(drawing.calls()) == (1 if source != "SLOW" else ANY)


def test_without_the_program_it_is_asked_for_once(driver, drawing):
    drawing.command = ["/nowhere/plantuml", "-x"]
    _, bodies = drawing(driver, "a", "b")
    assert all('data-undrawn="no-program"' in body for body in bodies)
    drawing.command = "plantuml 'unclosed"
    assert 'data-undrawn="no-program"' in drawing(driver, "a")[1][0]


def test_only_so_many_are_drawn(driver, drawing, monkeypatch):
    monkeypatch.setattr(driver, "DRAWINGS", 1)
    _, (one, two) = drawing(driver, "a", "b")
    assert "<img" in one and 'data-undrawn="too-many"' in two


def test_the_two_looks_are_the_tokens_and_differ_in_nothing_else():
    """Both files begin with their colours, by the tokens' names."""
    tokens = json.loads((Path(__file__).parents[1] / "design/oracle/tokens.json").read_text("utf-8"))
    values = {token["name"]: token["value"] for token in tokens["color"]["tokens"]}
    bodies = []
    for look in ("light", "dark"):
        lines = (DRIVER.parent / f"plantuml-{look}.puml").read_text(encoding="utf-8").splitlines()
        colours = [line for line in lines if line.startswith("!$")]
        # The ink is chosen by what it is written on, so both files name both.
        said = {**{name: value[look] for name, value in values.items()},
                "ink": "#?{light}:{dark}".format(**values["ink"])}
        assert colours == [f'!${name} = "{said[name]}"' for name in ("bg", "panel", "ink", "edge")]
        bodies.append([line for line in lines if line not in colours])
        assert not any("#" in line for line in bodies[-1])
    assert bodies[0] == bodies[1]


def test_it_says_how_it_is_run():
    done = subprocess.run([sys.executable, str(DRIVER)], capture_output=True, text=True, check=False)
    assert done.returncode == 1 and "usage" in done.stderr


# -- a real Sphinx -------------------------------------------------------------

CONF = """\
project = "Billing"
extensions = ["sphinx_needs"]
needs_id_required = True
needs_types = [
    {"directive": "dec", "title": "Decision", "prefix": "DEC_", "color": "#FEDCD2", "style": "node"},
    {"directive": "comp", "title": "Component", "prefix": "COMP_", "color": "#DF744A",
     "style": "node"},
]
needs_links = {"affects": {"incoming": "affected by", "outgoing": "affects"}}
"""

INDEX = """\
Billing
=======

.. toctree::
   :caption: Design

   invoice

.. raw:: html

   <p onclick="steal()">Raw <a href="java&#10;script:steal()">words</a></p>
   <script>steal()</script><iframe src="javascript:steal()"></iframe>
   <svg onload="steal()"><text>steal</text></svg>

.. comp:: Bills
   :id: COMP_BILLS

   Writes them.
"""

INVOICE = """\
.. _the-invoice:

Invoice
=======

See :need:`COMP_BILLS`, :doc:`index`, `the rates <https://x.example/rates>`_ and gone_.

.. warning:: Never twice.

.. code-block:: python

   def pay():
       pass

.. image:: sum.png
   :alt: The sum

.. image:: plan.svg
   :alt: The plan

.. dec:: One bill a month
   :id: DEC_1
   :status: accepted
   :affects: COMP_BILLS

   Not **two**.
"""

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002"
    "0000050001a5f645400000000049454e44ae426082")


@pytest.mark.skipif(not os.environ.get("INVARIANT_TEST_SPHINX_BUILD"),
                    reason="set INVARIANT_TEST_SPHINX_BUILD to a pinned sphinx-build with sphinx-needs")
class TestARealSphinx:
    @pytest.fixture
    def billing(self, tmp_path):
        root = tmp_path / "billing"
        docs = root / "docs"
        docs.mkdir(parents=True)
        write_manifest(root, {"version": 1, "project": {"name": "Billing"},
                              "docs": {"format": "sphinx"}})
        (docs / "conf.py").write_text(CONF, encoding="utf-8")
        (docs / "index.rst").write_text(INDEX, encoding="utf-8")
        (docs / "invoice.rst").write_text(INVOICE, encoding="utf-8")
        (docs / "sum.png").write_bytes(PNG)
        (docs / "plan.svg").write_text("<svg onload='steal()'/>", encoding="utf-8")
        (root / ".gitignore").write_text(".venv/\n", encoding="utf-8")
        for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-qm", "work"]):
            subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "-c", "commit.gpgsign=false", *args], cwd=root, check=True)
        (docs / ".venv" / "bin").mkdir(parents=True)
        # A script and not a link, or Python would look for its packages here.
        python = docs / ".venv" / "bin" / "python"
        python.write_text(
            f'#!/bin/sh\nexec "{Path(os.environ["INVARIANT_TEST_SPHINX_BUILD"]).parent}/python" "$@"\n',
            encoding="utf-8")
        python.chmod(0o755)
        return root

    def test_a_projects_documents_are_read_and_nothing_in_them_runs(self, billing, tmp_path):
        def files():
            return {str(p): (p.read_bytes(), p.stat().st_mtime_ns)
                    for p in billing.rglob("*") if p.is_file()}

        before = files()
        project = Project("billing", billing)
        built = Builds(tmp_path / "home", lambda: [project], LowPriority())
        built.look()
        assert built.step()
        now = built.standing(project)
        record = built.shelf(project).record()
        assert now.why is None, record.failed
        assert files() == before
        assert [(p.name, p.depth, p.part) for p in now.edition.book().pages] == [
            ("index", 0, None), ("invoice", 1, "Design")]
        kept = "".join(p.read_text(encoding="utf-8") for p in now.edition.folder.rglob("*.json")
                       if p.name != "said.json")
        assert "steal" not in kept
        assert now.edition.page("index").dropped == {"address": 1, "program": 1, "frame": 1,
                                                    "drawing": 1}
        part = now.edition.part("invoice", 0)
        walked = [node for block in part.blocks for node in block.node.walk()]
        leads = [dict(n.has) for n in walked if n.kind == "link"]
        assert {"leads": "need", "need": "COMP_BILLS", "page": "index", "place": "COMP_BILLS"} in leads
        assert {"leads": "page", "page": "index"} in leads
        assert {"leads": "outside", "address": "https://x.example/rates"} in leads
        assert [n.text for n in walked if n.kind == "code"] == ["def pay():\n    pass"]
        shown = [(n.text, "image" in n.has) for n in walked if n.kind == "image"]
        assert shown == [("The sum", True), ("The plan", False)]
        need = part.needs["DEC_1"]
        assert (need.word, need.status, need.links) == ("Decision", "accepted",
                                                        {"affects": ("COMP_BILLS",)})
        assert next(n for n in walked if n.kind == "need").words() == "Not two."
        assert now.edition.page("invoice").places["the-invoice"] == 0
        said = now.edition.said()
        assert said["warnings"] == 1 and said["first"][0].startswith("invoice.rst:6: ERROR:")

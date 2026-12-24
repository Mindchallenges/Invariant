"""Builds one Sphinx project and writes its pages as data (ADR-045 I20).

Run by the project's **own** Python, in the project's own environment::

    python driver.py <source folder> <empty output folder> [<drawings kept>]

So it imports the standard library, Sphinx and its docutils, and never invariant, which is
not installed there; it is run by path and not imported. It uses the project's
``conf.py`` and the HTML builder, the one its landing already proves, and
listens to ``html-page-context`` for what each page is made of. What it writes:

- ``pages/<n>.json``: a page's name, its file, its address in the build, title,
  body and table of contents, all three still HTML, and the page before and
  after;
- ``book.json``: the project's title and its pages in reading order, each with
  how deep it lies and the caption it stands under;
- ``images/``: the pictures the builder copied, under the names the bodies use;
- ``needs.json``: sphinx-needs' own file, where the project uses it;
- ``said.json``: every warning, and the error that ended the build, if one did.
  Written last, so a folder without it is a build that was cut off.

Nothing here is safe to show yet: ``oracle/documents/tree`` makes it so.

**PlantUML is drawn here** and not by its extension (:class:`Drawings`): twice,
in the page's light and dark colours, by the program ``conf.py`` names.

The source folder is only read. Doctrees and Sphinx's own output go under the
output folder and are deleted, and no bytecode is written beside ``conf.py``.
"""

import hashlib
import html
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

#: The shape of what is written. The reader refuses another.
FORMAT = 1
#: Sphinx's own output, deleted at the end.
WORK = ".work"
#: How many warnings are kept; all are counted.
WARNINGS_KEPT = 200

#: The two looks, the files with their colours beside this one, how many
#: drawings one build makes and how long one may take, in seconds.
LOOKS = ("light", "dark")
DRAWINGS = 200
DRAWING_SECONDS = 30
#: A drawing's longest side, in pixels: twice PlantUML's own limit is not enough
#: for one drawn at twice its size.
DRAWING_SIDE = "16384"
#: What makes a drawing out of more than its own text.
_BORROWS = ("!include", "!import", "!theme", "%filename", "%load_", "%file_", "%getenv")

_COLOUR = re.compile(r"\x1b\[[0-9;]*m")


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def _toctrees(env, name):
    """The captions and entries of one page's tables of contents, in order.

    An entry that is an address, or the page itself, is no page of the book.
    """
    from sphinx import addnodes

    found = env.tocs.get(name)
    if found is None:
        return []
    # docutils before 0.18 has only ``traverse``.
    trees = getattr(found, "findall", None) or found.traverse
    return [(tree.get("caption") or None,
             [(ref, title) for title, ref in tree.get("entries", ()) if ref in env.titles])
            for tree in trees(addnodes.toctree)]


def book_of(env, root, files):
    """The pages in reading order, then those no table of contents names.

    A walk with a list of its own and no recursion; a page is put where it is
    met first, so two pages that name each other end it.
    """
    pages, seen = [], set()

    def put(name, title, depth, part, loose):
        seen.add(name)
        pages.append({
            "name": name, "title": title or env.titles[name].astext(), "depth": depth,
            "part": part, "loose": loose, "file": files.get(name),
        })

    def below(name, depth, part):
        met = []
        for caption, entries in _toctrees(env, name):
            met += [(ref, title, depth, caption if depth == 1 else part)
                    for ref, title in entries]
        return met[::-1]

    waiting = [(root, None, 0, None)] if root in env.titles else []
    while waiting:
        name, title, depth, part = waiting.pop()
        if name in seen:
            continue
        put(name, title, depth, part, False)
        waiting += below(name, depth + 1, part)
    for name in sorted(set(env.titles) - seen):
        put(name, None, 0, None, True)
    return pages


class Pages:
    """Writes each page as Sphinx hands it over, so that no more than one body
    is held at a time."""

    def __init__(self, out):
        self.out = out
        self.files = {}

    def __call__(self, app, pagename, templatename, context, doctree):
        # The search page and the indices are pages of the builder's own: they
        # have no source file.
        if pagename not in app.env.found_docs or pagename in self.files:
            return
        number = len(self.files) + 1
        self.files[pagename] = number
        related = getattr(app.builder, "relations", {}).get(pagename) or (None, None, None)
        _write(self.out / "pages" / f"{number}.json", {
            "format": FORMAT,
            "name": pagename,
            "source": Path(app.env.doc2path(pagename, False)).as_posix(),
            "address": app.builder.get_target_uri(pagename),
            "title": str(context.get("title") or ""),
            "body": str(context.get("body") or ""),
            "contents": str(context.get("toc") or ""),
            "before": related[1],
            "after": related[2],
        })


class Drawings:
    """Writes a PlantUML drawing in place of the extension's own writer.

    A drawing is a picture for each look, called by what it was made from: its
    text, the program and the colours. So one of an earlier build, in ``kept``,
    is taken as it is, unless it borrows from a file, which may be another by
    now (``once-…``). One that cannot be made leaves its text, with the reason
    in a word: no program or no Java, a mistake in it, too long, too many.
    """

    def __init__(self, src, config, kept):
        self.src, self.kept, self.made = src, kept, 0
        command = config.plantuml
        try:
            self.command = shlex.split(command) if isinstance(command, str) else list(command)
        except ValueError:
            self.command = []
        beside = Path(__file__).resolve().parent
        self.looks = {look: beside / f"plantuml-{look}.puml" for look in LOOKS}

    def __call__(self, writer, node):
        """The visitor: ``writer`` is the page's translator."""
        from docutils import nodes

        source = node["uml"]
        why, names = None, {}
        for look in LOOKS:
            why, names[look] = self.picture(writer.builder, node, look)
            if why:
                break
        ids = "".join(f' id="{html.escape(name)}"' for name in node.get("ids", ())[:1])
        told = f' data-undrawn="{why}"' if why else ""
        said = html.escape(source)
        inside = f"<pre>{said}</pre>" if why else "".join(
            f'<img class="{look}" src="{writer.builder.imgpath}/{names[look]}" alt="{said}">'
            for look in LOOKS)
        writer.body.append(f'<div class="plantuml"{ids}{told}>{inside}</div>\n')
        raise nodes.SkipNode

    def picture(self, builder, node, look):
        """Why there is no picture, and what it is called."""
        source = node["uml"]
        borrows = any(word in source for word in _BORROWS)
        made_of = "\0".join((str(FORMAT), *self.command, self.looks[look].read_text("utf-8"),
                             node.get("incdir", ""), source))
        name = hashlib.sha256(made_of.encode("utf-8", "replace")).hexdigest()[:32]
        name = f"{'once' if borrows else 'drawn'}-{name}-{look}.png"
        target = Path(builder.outdir) / builder.imagedir / name
        if target.is_file():
            return None, name
        if self.kept is not None and not borrows and (self.kept / name).is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.kept / name, target)
            return None, name
        if self.made >= DRAWINGS * len(LOOKS):
            return "too-many", None
        self.made += 1
        why, data = self.drawn(source, Path(self.src) / node.get("incdir", ""), look)
        if why is None:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        return why, name

    def drawn(self, source, folder, look):
        """Run the project's PlantUML once, from the folder the page is in."""
        if not self.command:
            return "no-program", None
        try:
            done = subprocess.run(
                [*self.command, "-pipe", "-charset", "utf-8", "-config", str(self.looks[look]),
                 "-tpng"],
                input=source.encode("utf-8", "replace"), capture_output=True, cwd=str(folder),
                timeout=DRAWING_SECONDS, check=False,
                env={**os.environ, "PLANTUML_LIMIT_SIZE": DRAWING_SIDE})
        except subprocess.TimeoutExpired:
            return "too-long", None
        except OSError:
            # Nothing is asked of a program that is not there again.
            self.command = []
            return "no-program", None
        if done.returncode == 0 and done.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
            return None, done.stdout
        if not done.stdout and (done.returncode in (126, 127) or b"Java Runtime" in done.stderr):
            self.command = []
            return "no-program", None
        return "mistake", None


def _warnings(text, src):
    """One entry per warning: a line that starts none belongs to the one above."""
    found = []
    for line in _COLOUR.sub("", text).replace(f"{src}/", "").splitlines():
        if re.search(r"\b(WARNING|ERROR|CRITICAL|SEVERE):", line) or not found:
            if line.strip():
                found.append(line.strip())
        elif line.strip():
            found[-1] += "\n" + line.rstrip()
    return found


def build(src, out, kept=None):
    """Build ``src`` into ``out``, with the drawings in ``kept``; the exit code."""
    from sphinx.application import Sphinx

    work = out / WORK
    said = io.StringIO()
    error = None
    unused = ()
    try:
        app = Sphinx(
            str(src), str(src), str(work / "html"), str(work / "doctrees"), "html",
            # needs.json is asked for as `invariant docs build` asks for it.
            confoverrides={"needs_build_json": "1", "html_copy_source": "0"},
            status=None, warning=said, freshenv=True,
        )
        if "needs_build_json" not in app.config:
            unused = ("needs_build_json",)
        # Its search index is not read: the reader has one over all projects.
        app.builder.search = False
        pages = Pages(out)
        app.connect("html-page-context", pages, priority=900)
        drawing = getattr(sys.modules.get("sphinxcontrib.plantuml"), "plantuml", None)
        if drawing is not None:
            app.add_node(drawing, override=True, html=(Drawings(src, app.config, kept), None))
        app.build(force_all=True)
        # root_doc is master_doc before Sphinx 4.
        root = getattr(app.config, "root_doc", None) or app.config.master_doc
        images = getattr(app.builder, "imagedir", "_images")
        _write(out / "book.json", {
            "format": FORMAT,
            "title": str(app.config.html_title or app.config.project or ""),
            "project": str(app.config.project or ""),
            "front": root,
            "images": images,
            "pages": book_of(app.env, root, pages.files),
        })
        if (work / "html" / images).is_dir():
            shutil.move(str(work / "html" / images), str(out / "images"))
        if (work / "html" / "needs.json").is_file():
            shutil.move(str(work / "html" / "needs.json"), str(out / "needs.json"))
    except Exception as exc:  # noqa: BLE001 - conf.py and every extension may raise anything
        error = f"{type(exc).__name__}: {exc}".replace(f"{src}/", "")
    shutil.rmtree(work, ignore_errors=True)
    warnings = [w for w in _warnings(said.getvalue(), src) if not any(u in w for u in unused)]
    _write(out / "said.json", {
        "format": FORMAT, "error": error,
        "count": len(warnings), "warnings": warnings[:WARNINGS_KEPT],
    })
    return 0 if error is None else 2


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit("usage: driver.py <source folder> <empty output folder> [<drawings kept>]")
    # An extension kept beside conf.py is imported from there.
    sys.dont_write_bytecode = True
    sys.exit(build(*(Path(folder).resolve() for folder in sys.argv[1:])))

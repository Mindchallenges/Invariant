"""The files a style sheet brings in, for the ``imports`` engine
(``adapters/node_styles``, DEC_ADR_045_I4B).

A plug-in's folder holds its style sheets, and a rule over that folder asks each
file what it references. A sheet answers with what its own format brings in; one
that cannot be read to its end, or names a file beside it that is not there, is
unanswerable and never clean.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from invariant.adapters import available, get_adapter
from invariant.adapters.base import Reference

SHEET = "app/plugins/queues/ui/Line.module.css"


def put(root: Path, rel: str, text: str = "") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def references(root: Path, text: str, rel: str = SHEET) -> list[Reference] | None:
    return get_adapter("node").references(put(root, rel, text), Path(rel), root)


def targets(root: Path, text: str) -> list[str]:
    found = references(root, text)
    assert found is not None
    return [ref.target or f"package {ref.package}" for ref in found]


def test_a_sheet_that_names_no_file_has_no_references(tmp_path):
    assert references(tmp_path, ".line { color: var(--ink); }\n@keyframes in { from { opacity: 0 } }\n"
                      '.a::before { content: "from"; }\n') == []


@pytest.mark.parametrize("written", [
    '@import "../../other/ui/Base.css";',
    "@import '../../other/ui/Base.css' screen;",
    '@import url("../../other/ui/Base.css");',
    "@IMPORT url( ../../other/ui/Base.css ) layer(base);",
    '@import /* the base */ "../../other/ui/Base.css";',
    '.a { composes: base strong from "../../other/ui/Base.css"; }',
    '@value ink, paper from "../../other/ui/Base.css";',
    ".a { background: url(../../other/ui/Base.css) }",
])
def test_each_way_to_bring_a_file_in_is_a_reference(tmp_path, written):
    put(tmp_path, "app/plugins/other/ui/Base.css")
    assert targets(tmp_path, written) == ["app/plugins/other/ui/Base.css"]


def test_a_reference_has_the_line_it_stands_on(tmp_path):
    put(tmp_path, "app/plugins/queues/ui/Base.css")
    text = "/* two\n   lines */\n.a {\n  composes: b\n    from './Base.css';\n}\n"
    assert references(tmp_path, text) == [
        Reference("app/plugins/queues/ui/Base.css", 5, "    from './Base.css';")]


def test_a_bare_name_is_looked_for_beside_the_sheet_first(tmp_path):
    put(tmp_path, "app/plugins/queues/ui/Base.css")
    assert targets(tmp_path, '@import "Base.css"; .a { background: url("Base.css") }') == [
        "app/plugins/queues/ui/Base.css"] * 2


def test_a_packages_sheet_is_the_packages(tmp_path):
    text = '@import "normalize.css"; @import "@scope/look/base.css"; .a { composes: b from "kit/a.css" }'
    assert targets(tmp_path, text) == [
        "package normalize.css", "package @scope/look", "package kit"]


@pytest.mark.parametrize("outside", [
    '@import url("https://example.org/a.css");', '@import "//example.org/a.css";',
    ".a { background: url(data:image/png;base64,AA//BB==) }", ".a { mask: url(#cut) }",
    ".a { background: url(/app/ground.png) }", ".a { background: url() }",
    ".a { composes: b from global; }", '.a { background: url("../../../../../beyond.png") }',
])
def test_what_leads_out_of_the_project_is_no_reference(tmp_path, outside):
    assert references(tmp_path, outside) == []


def test_what_is_only_told_is_no_reference(tmp_path):
    text = ('/* @import "./gone.css"; */\n.a::after { content: "url(./gone.css)"; }\n'
            ".b::after { content: 'it\\'s from \"./gone.css\"'; }\n")
    assert references(tmp_path, text) == []


@pytest.mark.parametrize("unread", [
    '@import "./gone.css";', '.a { composes: b from "../gone.css" }',
    ".a { background: url(./gone.png) }", ".a { background: url(gone.png) }",
    "/* never closed\n.a { color: red }", '.a::before { content: "never closed; }\n',
    '@import url("./a.css"', "@import url(./a.css",
])
def test_what_cannot_be_told_is_unanswerable(tmp_path, unread):
    assert references(tmp_path, unread) is None


def test_a_sheet_that_is_no_text_is_unanswerable(tmp_path):
    path = put(tmp_path, SHEET)
    path.write_bytes(b"\xff\xfe.a {}")
    assert get_adapter("node").references(path, Path(SHEET), tmp_path) is None


@pytest.mark.parametrize("rel", ["app/a.scss", "app/a.less", "app/a.svg", "app/a.html"])
def test_a_language_of_another_kind_is_not_read(tmp_path, rel):
    assert references(tmp_path, "", rel) is None


def test_no_other_adapter_answers_for_a_sheet(tmp_path):
    path = put(tmp_path, SHEET, ".a {}")
    assert [name for name in available()
            if get_adapter(name).references(path, Path(SHEET), tmp_path) is not None] == ["node"]

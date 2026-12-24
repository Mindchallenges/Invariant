"""A page of a project's documents as it stands, whole or one section of it
(``domains/docpages.page_text``, ``core/pages.section_text``)."""

from __future__ import annotations

import pytest

from invariant.core.pages import section_text
from invariant.domains.docpages import page_text

RST = """=====
Paper
=====

What it is.

Tokens
------

The colours.

Blue
~~~~

Is water.

Type
----

One face.
"""


@pytest.fixture
def documents(tmp_path):
    folder = tmp_path / "docs"
    (folder / "design").mkdir(parents=True)
    (folder / "design" / "look.rst").write_text(RST)
    (folder / "notes.md").write_text("# Notes\n\n## Tried\n\nMuch.\n\n### More\n\nx\n\n## Left ##\n\ny\n")
    (tmp_path / "secret.rst").write_text("no")
    (folder / "out.rst").symlink_to(tmp_path / "secret.rst")
    return folder


def test_a_page_or_one_section_of_it_as_it_stands(documents):
    assert page_text(documents, "design/look", None).decode() == RST
    tokens = page_text(documents, "/design/look/", "Tokens").decode()
    assert tokens.startswith("Tokens\n------") and "Is water." in tokens and "Type" not in tokens
    assert page_text(documents, "design/look", "Type").decode().endswith("One face.\n")
    assert page_text(documents, "notes", "Tried").decode() == (
        "## Tried\n\nMuch.\n\n### More\n\nx\n")
    assert "Blue" in page_text(documents, "design/look", "Paper").decode()


@pytest.mark.parametrize(("name", "section", "says"), [
    ("../secret", None, "not the name of a page"), ("design/gone", None, "no page of this name"),
    ("out", None, "no page of this name"), ("design/look", "Sound", "no section of this name")])
def test_what_is_not_there_is_said_in_words(documents, name, section, says):
    with pytest.raises(ValueError, match=says):
        page_text(documents, name, section)


def test_a_heading_shown_as_code_is_none():
    page = "Look\n====\n\nSo::\n\n   Type\n   ----\n\nType\n----\n\nOne face.\n"
    assert section_text(page, "Type") == "Type\n----\n\nOne face.\n"
    marked = "# Look\n\n```\n## Type\n```\n\n## Type\n\nOne face.\n"
    assert section_text(marked, "Type", markdown=True) == "## Type\n\nOne face.\n"


def test_markdown_headings_that_are_underlined():
    page = "Look\n====\n\nIt.\n\nTokens\n------\n\n### Blue\n\nWater.\n\nType\n----\n\nOne face.\n"
    assert section_text(page, "Tokens", markdown=True) == (
        "Tokens\n------\n\n### Blue\n\nWater.\n")
    assert section_text(page, "Look", markdown=True) == page
    assert section_text(page, "Sound", markdown=True) is None

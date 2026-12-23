# Sphinx configuration for invariant's docs project (ADR-018 D3).
#
# Architecture and design live here as sphinx-needs: every decision,
# architecture element, guideline rule and work item is a need with an id, and
# the links between them are checked at build time. The build is strict, and
# `invariant docs build` runs it in the pinned environment beside this file
# (`invariant docs venv` creates it from requirements.txt):
#
#   .venv/bin/sphinx-build -E -W --keep-going -n -b html . <output>
#
# The architecture pages (paths.docs, docs/architecture), the decision records
# (decisions/), the backlog (backlog.rst) and the generated rules page are
# reStructuredText. The user guide and the audits stay Markdown, read through
# MyST: they are not design (ADR-018 D8). The keys below are those of the
# sphinx-needs version requirements.txt pins, `needs_fields` and
# `needs_links`; the keys they replaced are deprecated there, and a
# deprecation warning fails the strict build.

import re
from pathlib import Path

project = "invariant"
author = "invariant maintainers"
copyright = "2026, invariant maintainers"

extensions = [
    "myst_parser",
    "sphinx_needs",
    "sphinxcontrib.mermaid",
]

source_suffix = {
    ".rst": "restructuredtext",
    ".md": "markdown",
}

# ```mermaid fences in the Markdown pages become mermaid directives.
myst_fence_as_directive = ["mermaid"]
myst_enable_extensions = ["colon_fence"]
# Headings down to ### get slug anchors, so the user guide can link into a
# section of a page rather than only to its top.
myst_heading_anchors = 3

exclude_patterns = [".venv", "_build", "_theme"]

html_title = "invariant"

# -- the look -----------------------------------------------------------------

# The theme every project shares (ADR-047 D5): light and dark by the device, and
# colour says the level of the documentation. `invariant docs theme` keeps its
# files in _theme/ and says when one of the lines below is missing. The theme's
# style sheet colours the drawings too. What only Mermaid's own configuration can
# give is here: a palette for what the sheet does not name, the font it measures
# its labels in, and each drawing at its own size.
html_theme = "invariant"
html_theme_path = ["_theme"]
mermaid_light_theme = "neutral"
mermaid_dark_theme = "dark"
mermaid_init_config = {
    "startOnLoad": False,
    "fontFamily": "Overpass, system-ui, sans-serif",
    "flowchart": {"useMaxWidth": False},
    "sequence": {"useMaxWidth": False},
    "state": {"useMaxWidth": False},
    "class": {"useMaxWidth": False},
    "er": {"useMaxWidth": False},
}

# -- sphinx-needs -------------------------------------------------------------

needs_id_required = True
needs_id_regex = r"^[A-Z][A-Z0-9_]*_[A-Z0-9_]+$"
needs_build_json = True

# The need types, each mapped to a role by the manifest's docs.needs.types
# (left unset: the engine's defaults, which these are), and drawn as its level
# of the documentation is. The docs.needs_traceable gate names a directive it
# cannot map.
needs_types = [
    {"directive": "req", "title": "Requirement", "prefix": "REQ_", "color": "#EFF0F2", "style": "rectangle"},
    {"directive": "dec", "title": "Decision", "prefix": "DEC_", "color": "#FDF1E6", "style": "file"},
    {"directive": "comp", "title": "Component", "prefix": "COMP_", "color": "#E7F5F4", "style": "component"},
    {"directive": "ui", "title": "UI", "prefix": "UI_", "color": "#FDF1E6", "style": "frame"},
    {"directive": "rule", "title": "Guideline rule", "prefix": "RULE_", "color": "#EFF0F2", "style": "rectangle"},
    {"directive": "idea", "title": "Idea", "prefix": "IDEA_", "color": "#EFF0F2", "style": "card"},
    {"directive": "bug", "title": "Bug", "prefix": "BUG_", "color": "#EFF0F2", "style": "card"},
    {"directive": "sys", "title": "System", "prefix": "SYS_", "color": "#E9EFFD", "style": "rectangle"},
    {"directive": "sub", "title": "Subsystem", "prefix": "SUB_", "color": "#E9EFFD", "style": "frame"},
    {"directive": "dom", "title": "Domain", "prefix": "DOM_", "color": "#F2EDFB", "style": "card"},
    {"directive": "func", "title": "Function", "prefix": "FUNC_", "color": "#E9EFFD", "style": "usecase"},
    {"directive": "iface", "title": "Interface", "prefix": "IF_", "color": "#FDF1E6", "style": "hexagon"},
    {"directive": "hw", "title": "Hardware", "prefix": "HW_", "color": "#F2EDFB", "style": "node"},
    {"directive": "node", "title": "Node", "prefix": "NODE_", "color": "#E7F5F4", "style": "node"},
]

_TEXT = {"schema": {"type": "string"}, "nullable": True}

needs_fields = {
    "design_link": {**_TEXT, "description": "The design-tool canvas a ui need records"},
}

needs_links = {
    "satisfies": {"incoming": "satisfied by", "outgoing": "satisfies"},
    "implements": {"incoming": "implemented by", "outgoing": "implements"},
    "uses": {"incoming": "used by", "outgoing": "uses"},
    "decided_by": {"incoming": "decides", "outgoing": "decided by"},
    "affects": {"incoming": "affected by", "outgoing": "affects"},
    "part_of": {"incoming": "has part", "outgoing": "part of"},
    "amends": {"incoming": "amended by", "outgoing": "amends"},
    "supersedes": {"incoming": "superseded by", "outgoing": "supersedes"},
}

# Where `invariant item` writes work items (items.path), relative to this file: a
# page, or a folder of pages (ADR-047 D7).
_ITEM_FILES = ["backlog.rst", "backlog"]

# The head of a work item: its directive and the options under it.
_ITEM = re.compile(r"^[ \t]*\.\. (?:idea|bug)::.*\n((?:[ \t]+\S.*\n?)*)", re.MULTILINE)

# The options a need directive owns, which are never declared as fields.
_DIRECTIVE_OPTIONS = {
    "id", "status", "tags", "collapse", "delete", "hide", "jinja_content", "layout",
    "style", "template", "pre_template", "post_template", "constraints", "title_from_content",
}


def _item_fields() -> dict:
    """Declare every option the work items carry.

    `invariant item` owns the items' fields, so they are read from the item
    pages rather than listed here, and a field it writes never breaks the
    build.
    """
    names = set()
    for name in _ITEM_FILES:
        place = Path(__file__).parent / name
        for page in sorted(place.glob("*.rst")) if place.is_dir() else [place]:
            text = page.read_text(encoding="utf-8") if page.is_file() else ""
            for head in _ITEM.findall(text):
                names |= set(re.findall(r"^[ \t]+:([\w-]+):", head, re.MULTILINE))
    known = set(needs_fields) | set(needs_links) | _DIRECTIVE_OPTIONS | {"links"}
    return {name: dict(_TEXT) for name in sorted(names - known)}


needs_fields.update(_item_fields())

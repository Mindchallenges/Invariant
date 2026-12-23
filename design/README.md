# Design work

| Folder | What | Status |
| --- | --- | --- |
| [`archviz/`](archviz/) | Archviz — visual language for architecture documentation built on sphinx-needs: tokens (light + dark), diagram primitives, brand book, standalone gallery | in use: its roles colour the documents' theme (ADR-047) |
| [`oracle/`](oracle/) | The line map's tokens as data: every colour dark and light, type, spacing, radii and sizes, copied from the oracle page's design of record | in use by the documents' theme; the oracle's app reads the same file when it is built (ADR-045) |

Start with [`archviz/GETTING-STARTED.md`](archviz/GETTING-STARTED.md), then [`archviz/README.md`](archviz/README.md).
Open `archviz/gallery.html` in a browser to see every component.

## The documents' theme

Every project's documents share one look (ADR-047, decision D5). It is made from both token files:

- the page itself, its grounds, text, type and spacing, from `oracle/tokens.json`;
- the role that says which level of the documentation a thing belongs to, from `archviz/tokens.json`: on a need's box, in
  the chapters and on the boxes of a Mermaid drawing.

The theme is in `src/invariant/data/scaffold/sphinx/_theme/invariant/`, and `invariant docs theme` writes it into a project.
Its style sheet holds the values under the names they have here (Archviz's with `av-` before them), and a test holds it to
these files: change a token here, then the sheet.

Not built yet: the views drawn from the needs with Cytoscape.js, which are the oracle's (ADR-045), and the PDF.
The words behind the oracle's colours are on its design page, "The line map: the design of record (ADR-045)".

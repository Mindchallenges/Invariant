"""ADR-045 increment 8: what a text says that is not plain words.

``core/plainwords`` finds the commands, options, paths, links, ids, file names
and commits in a sentence a user is to read. A question's parts are held to it
(DEC_ADR_045_D19), and so is a task's label (DEC_ADR_045_I5).
"""

from __future__ import annotations

import pytest

from invariant.core.plainwords import plain, technical


def _found(text: str) -> list[tuple[str, str]]:
    return [(found.kind, found.text) for found in technical(text)]


@pytest.mark.parametrize(("text", "kind", "words"), [
    ("Run `make all` first.", "command", "`make all`"),
    ("Run ``invariant ask`` first.", "command", "``invariant ask``"),
    ("Then git rebase onto it.", "command", "git rebase"),
    ("After invariant queue add it waits.", "command", "invariant queue"),
    ("npm run build takes long.", "command", "npm run"),
    ("Shall it take --force?", "option", "--force"),
    ("Tests with -n go faster.", "option", "-n"),
    ("It is in /etc/hosts today.", "path", "/etc/hosts"),
    ("Look at (~/notes).", "path", "~/notes"),
    ("See ./build for it.", "path", "./build"),
    ("The code is in src/plugins/questions today.", "path", "src/plugins/questions"),
    ("It is in docs/architecture.", "path", "docs/architecture"),
    ("It is drawn in shots/small.png.", "path", "shots/small.png"),
    ("It is drawn in work/shots/small.png.", "path", "work/shots/small.png"),
    ("It is in website/src/pages today.", "path", "website/src/pages"),
    ("It is in ../notes today.", "path", "../notes"),
    ("It is in .github/workflows today.", "path", ".github/workflows"),
    ("It is on C:\\work\\notes today.", "path", "C:\\work\\notes"),
    ("It is on D:/work today.", "path", "D:/work"),
    ("The mockup is https://example.org/a?b=c.", "link", "https://example.org/a?b=c"),
    ("See www.example.org for it.", "link", "www.example.org"),
    ("As IDEA_057 says.", "id", "IDEA_057"),
    ("As DEC_ADR_045_D19 says.", "id", "DEC_ADR_045_D19"),
    ("As ADR-045 says.", "id", "ADR-045"),
    ("The rule oracle.plain-words holds.", "id", "oracle.plain-words"),
    ("The key oracle.questions.where moves it.", "id", "oracle.questions.where"),
    ("The field keep_days moves it.", "id", "keep_days"),
    ("It is run 2f1c7a52-0b7e-4a35-9c11-aa21bb32cc43.", "id",
     "2f1c7a52-0b7e-4a35-9c11-aa21bb32cc43"),
    ("As small.png shows.", "file", "small.png"),
    ("It is said in README.md already.", "file", "README.md"),
    ("The build of web.py broke.", "file", "web.py"),
    ("It came with 9cc56a8d yesterday.", "commit", "9cc56a8d"),
])
def test_each_kind_is_found_as_it_is_written(text, kind, words):
    assert _found(text) == [(kind, words)]
    assert not plain(text)


@pytest.mark.parametrize("text", [
    "",
    "How should the finished tasks be drawn?",
    "Yes/no, and/or, 24/7, 3/4 of them, 60 km/h, 5 €/month.",
    "Yes/no/later, red/green/blue, and he/she/they.",
    "Ja/Nein/Später, design/build/test, build/test/deploy, app/website.",
    "Shown on phone/tablet/Mac: small/large.",
    "It ends on 12/24/2026, or on 2026-12-24.",
    "The app is made with Next.js and Node.js.",
    "It costs 1.5 million, e.g. in Germany, i.e. here.",
    "Colours – and sizes - are the same; a well-known, up-to-date way.",
    "The invariant holds, and git is not asked.",
    "Paper size A4, UTF-8 text, SHA-256, COVID-19.",
    "They made it, then left.The next one stays.",
    "The door was defaced 1234567 times.",
    "Write to example.org or to Booking.com, or to news.example.org.",
    "Wie sollen fertige Aufgaben gezeichnet werden? Größer / kleiner.",
])
def test_ordinary_prose_is_plain(text):
    assert _found(text) == []
    assert plain(text)


def test_all_of_them_are_named_in_the_order_they_stand_and_once_a_place():
    text = "Run `git push --force`, see docs/a.md and https://example.org/docs/b.md, then --yes."
    assert _found(text) == [
        ("command", "`git push --force`"), ("path", "docs/a.md"),
        ("link", "https://example.org/docs/b.md"), ("option", "--yes")]


def test_a_reference_is_what_can_be_attached():
    kinds = {f.kind: f.refers for f in technical(
        "`x` --y /etc/z https://example.org/q IDEA_1 a.png 9cc56a8d")}
    assert kinds == {"command": False, "option": False, "path": True, "link": True,
                     "id": True, "file": True, "commit": False}

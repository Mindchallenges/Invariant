"""Repro for BUG_287: see the work-item entry (``invariant item show BUG_287``).

It failed while the defect was live, and passes with its fix, the assertion unchanged.

The symptom: a suggestion can neither be read nor dismissed where the first screen
of the app shows it, and each one stands there by itself. The contract is the user's
ruling of 2026-12-30: one row a project with the count, which opens the list, where
each suggestion opens with its full text and can be dismissed.

It runs over a real queue and what the web agent sends a paired device, so it holds
no wording, no id and no layout of the design that is still to be drawn. What is
followed from the row is whatever its answer names: what it holds, a stop's sheet,
or a screen with the query it is opened with. Not asserted: the suspected cause (the
one action ``_offer_card`` picks), nor what "put off" does.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from urllib.parse import urlencode

from test_oracle_composition import Page
from test_oracle_scan import make_project

from invariant.cli.main import main
from invariant.oracle.contract import FEATURES

#: Each is longer than a title may be, so its title alone does not say it whole.
TEXTS = {f"Q{n}": f"Sort the {what} by the day they came in, then put each day into a folder "
                  f"of its own and write the number of {what} on the front of it"
         for n, what in enumerate(("letters", "invoices", "receipts", "orders", "reminders"), 1)}


def _strings(value) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict | list):
        for part in value.values() if isinstance(value, dict) else value:
            yield from _strings(part)


def _screens(value) -> Iterator[dict]:
    """The query of each screen that ``value`` says a tap opens."""
    if isinstance(value, dict) and value.get("kind") == "screen" and "query" in value:
        yield value["query"]
    elif isinstance(value, dict | list):
        for part in value.values() if isinstance(value, dict) else value:
            yield from _screens(part)


def _behind(page: Page, key: str, row: dict) -> set[str]:
    """Every text the app is sent for ``row`` and for what taps on it lead to."""
    said: set[str] = set()
    asked: set[str] = set()
    found = [row]
    while found:
        one = found.pop()
        said.update(_strings(one))
        paths = {f"/stop?{urlencode({'key': text})}" for text in _strings(one)
                 if text.startswith(f"{key}|")}
        paths |= {f"{route.path}?{urlencode(query)}" for query in _screens(one) if query
                  for feature in FEATURES for route in feature.routes
                  if route.method == "GET" and "<" not in route.path}
        for path in sorted(paths - asked):
            answer = page.get(f"/api/v1{path}")
            if answer.status == 200:
                found.append(json.loads(answer.body)["data"])
        asked |= paths
    return said


def test_BUG_287_suggestions_are_one_counted_row_that_leads_to_reading_and_dismissing_each(
        tmp_path, monkeypatch, oracle_web):
    project = make_project(tmp_path, "Billing")
    monkeypatch.chdir(project.root)
    for n, text in enumerate(TEXTS.values(), 1):
        assert main(["queue", "add", f"ADR-900 inc {n}", "--brief", text, "--propose"]) == 0
    key, page = str(project.state_root), Page(oracle_web)

    # Every row of the first screen that is about this project, beside its line.
    rows = [row for part, listed in page.read("/lines").items()
            if part != "lines" and isinstance(listed, list)
            for row in listed if key in json.dumps(row)]
    said = set().union(*(_behind(page, key, row) for row in rows))

    assert {
        "rows": len(rows),
        "rows that say how many": sum(bool(re.search(r"\b5\b", row["says"])) for row in rows),
        "cannot be read from there": [q for q, text in TEXTS.items()
                                      if not any(text in one for one in said)],
        "cannot be dismissed from there": [q for q in TEXTS if f"{key}|chain:dismiss:{q}" not in said],
    } == {"rows": 1, "rows that say how many": 1,
          "cannot be read from there": [], "cannot be dismissed from there": []}

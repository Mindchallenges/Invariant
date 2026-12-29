"""``oracle/keptrules``: a ruleset is read into rules again where anything it was made from is
another, and nowhere else (DEC_ADR_050_D7)."""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from enum import Enum
from types import MappingProxyType

import pytest

from invariant.core import guidelines
from invariant.oracle.keptrules import KeptRules

RULES = """version: 1
sections:
  - {id: quality, title: Quality}
rules:
  - id: quality.duplication-registry
    section: quality
    title: One
    statement: A touched file in an open entry is resolved in the same change.
    severity: blocker
    phases: [landing]
    applies_to: ["app/**"]
    check:
      kind: cochange
      form: registry
      registry: docs/registry.yaml
      outcomes: {contained: blocker, advisory: warn}
      fixes: {contained: stop and scope a refactor session}
"""
REGISTRY = """version: 1
entries:
  - {id: DUP-01, paths: [app/a.py, app/b.py], status: open, class: contained}
"""


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "ruleset.yaml").write_text(RULES)
    (tmp_path / "docs" / "registry.yaml").write_text(REGISTRY)
    return tmp_path


@pytest.fixture
def rules():
    loads = []

    def load(path, **more):
        loads.append(path)
        return guidelines.load(path, **more)

    return KeptRules(load), loads


def ask(kept, tree, **more):
    return kept.load(tree / "docs" / "ruleset.yaml",
                     **{"registered": ["x.y"], "root": tree, **more})


def test_an_unchanged_ruleset_is_loaded_once(tree, rules):
    kept, loads = rules
    first = ask(kept, tree)
    assert first == guidelines.load(tree / "docs" / "ruleset.yaml", registered=["x.y"], root=tree)
    assert ask(kept, tree) is first and len(loads) == 1


@pytest.mark.parametrize("change", [
    lambda tree: (tree / "docs" / "ruleset.yaml").write_text(RULES.replace("One", "Two")),
    lambda tree: (tree / "docs" / "registry.yaml").write_text(REGISTRY.replace("app/b.py", "app/c.py")),
])
def test_another_text_of_any_file_it_was_made_from_is_seen(tree, rules, change):
    kept, loads = rules
    first = ask(kept, tree)
    change(tree)
    assert ask(kept, tree) != first and len(loads) == 2


def test_what_else_a_load_is_given_counts_too(tree, rules):
    kept, loads = rules
    ask(kept, tree)
    ask(kept, tree, registered=["x.y", "x.z"])
    ask(kept, tree, registered=["x.y", "x.z"], engines=["mask"])
    ask(kept, tree, registered=["x.y", "x.z"], engines=["mask"], sources=["src/**"])
    assert len(loads) == 4


def test_the_projects_files_count_where_the_load_asked_for_them(tree):
    seen, files = [], ["src/a.py"]

    def load(path, *, files=None, **more):
        seen.append(tuple(files()))
        return guidelines.load(path, **more)

    kept = KeptRules(load)
    for _ in range(2):
        ask(kept, tree, files=lambda: iter(files))
    files.append("src/b.py")
    ask(kept, tree, files=lambda: iter(files))
    assert seen == [("src/a.py",), ("src/a.py", "src/b.py")]


def test_one_that_is_refused_says_so_each_time_and_is_let_go_of(tree, rules):
    kept, loads = rules
    first = ask(kept, tree)
    (tree / "docs" / "registry.yaml").unlink()
    for _ in range(2):
        with pytest.raises(guidelines.RulesetError, match=r"registry docs/registry.yaml does not exist"):
            ask(kept, tree)
    (tree / "docs" / "registry.yaml").write_text(REGISTRY)
    assert ask(kept, tree) == first and len(loads) == 4
    (tree / "docs" / "ruleset.yaml").unlink()
    with pytest.raises(guidelines.RulesetError, match="could not be read"):
        ask(kept, tree)


def test_it_does_not_grow_without_end(tree, rules):
    kept, _ = rules
    for n in range(40):
        path = tree / "docs" / f"r{n}.yaml"
        path.write_text(RULES)
        kept.load(path, registered=["x.y"], root=tree)
    assert len(kept) == 32


def test_the_rules_are_values_nobody_can_change(tree, rules):
    """Everybody gets the same ones, so nothing in them may be open to a change."""
    def open_to_change(value, where="ruleset"):
        if value is None or isinstance(value, (str, int, float, bytes, Enum, guidelines.date)):
            return []
        if isinstance(value, (tuple, frozenset)):
            return [one for item in value for one in open_to_change(item, where)]
        if isinstance(value, MappingProxyType):
            return [one for item in value.values() for one in open_to_change(item, where)]
        if dataclasses.is_dataclass(value) and value.__dataclass_params__.frozen:
            return [one for field in dataclasses.fields(value)
                    for one in open_to_change(getattr(value, field.name), f"{where}.{field.name}")]
        return [f"{where}: {type(value).__name__}"]

    from pathlib import Path

    from invariant.core.rules import all_rules

    kept, _ = rules
    root = Path(__file__).parents[1]
    whole = kept.load(root / "docs" / "guidelines" / "ruleset.yaml", root=root,
                      registered=[spec.id for spec in all_rules()])
    assert isinstance(whole.rules, tuple) and not isinstance(whole, Mapping)
    assert open_to_change(whole) == []

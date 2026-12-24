"""ADR-045 increment 3 — `Adapter.owns_path`: whose a file is.

A source file by its suffix, a test file, and the files that set an ecosystem's
tools up. The generic adapter owns nothing, so a file nobody owns is left for
the caller to give to the primary.
"""

from pathlib import Path

import pytest

from invariant.adapters import get_adapter
from invariant.adapters.base import Adapter
from invariant.core import suites


@pytest.mark.parametrize(("ecosystem", "path", "owned"), [
    ("python", "src/pkg/mod.py", True),
    ("python", "tests/test_mod.py", True),
    ("python", "pyproject.toml", True),
    ("python", "tools/pyproject.toml", True),
    ("python", "uv.lock", True),
    ("node", "package.json", True),
    ("node", "web/package-lock.json", True),
    ("node", "tsconfig.base.json", True),
    ("node", "web/vitest.config.mts", True),
    ("node", "data.json", False),
    ("python", "web/app.ts", False),
    ("python", "package.json", False),
    ("python", "other.toml", False),
    ("python", "docs/index.rst", False),
    ("node", "web/app.tsx", True),
    ("node", "web/app.test.ts", True),
    ("node", "src/pkg/mod.py", False),
    ("node", "scripts/build.mjs", True),
    ("node", "scripts/build.cjs", True),
    ("node", "scripts/build.test.mts", True),
    ("node", "scripts/types.cts", True),
    ("python", "scripts/build.mjs", False),
    ("node", "pyproject.toml", False),
    ("dart", "lib/main.dart", True),
    ("dart", "lib/main.py", False),
    ("swift_xcode", "App/View.swift", True),
    ("generic", "src/pkg/mod.py", False),
    ("generic", "tests/test_mod.py", False),
    ("unheard-of", "src/pkg/mod.py", False),
])
def test_an_ecosystem_owns_its_source_its_tests_and_its_setup(ecosystem, path, owned):
    assert get_adapter(ecosystem).owns_path(Path(path)) is owned


def test_the_base_asks_an_adapters_own_test_convention():
    class Odd(Adapter):
        def is_test_file(self, path):
            return True if path.name == "suite.odd" else None

    assert Odd().owns_path(Path("a/suite.odd"))
    assert not Odd().owns_path(Path("a/other.odd"))


def test_a_file_nobody_owns_is_the_primarys():
    declared = ["python", "node"]

    def owner(path):
        return suites.owner_of(path, declared, lambda eco, p: get_adapter(eco).owns_path(p))

    assert owner("web/app.ts") == "node"
    assert owner("uv.lock") == "python"
    assert owner("Makefile") == "python"

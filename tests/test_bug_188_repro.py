"""Repro for BUG_188 -- see the work-item entry (invariant item show BUG_188).

Fixed by DEC_ADR_012_B188: a file of a kind that cannot import has no
references. The assertion is the one that failed while the defect was live.

Observed then: in a Flutter project whose plugins map takes its evidence from
imports, a change that adds a plug-in package fails
``guidelines.mechanical_clean`` with one blocker finding per file that is not
Dart, "unanswerable (no configured adapter can answer this file's
references)": its ``pubspec.yaml``, its ``l10n.yaml``, its ARB word files, its
JSON and image assets.

The test drives the gate itself over a real git project: a pub workspace, and
a branch that adds one whole package and registers it. The package's Dart
imports are all declared, so the files that cannot import are the only ones
the gate can object to.

Contract (the entry): "A file that positively cannot carry imports (a data,
word, config or binary file) has no references to check, so a boundary rule
should pass it ... Only a file of a language that can import, and that no
adapter reads, is unanswerable."

Asserted (the symptom): which of the new package's files the gate reports as
unanswerable, and that the gate passes the package. Not asserted: the
suspected cause (what an adapter's ``references`` answers, or how ``_boundary``
reads ``None``), nor which layer a fix puts the fact in.
"""

from __future__ import annotations

from pathlib import Path

from test_adr_032_user_rules import git
from test_adr_033_plugin_imports import put, ruleset_text
from test_domains import git_project
from test_guidelines_domain import RULESET_REL, write

from invariant.core.rules import RuleContext
from invariant.core.rules import evaluate as evaluate_rules

PACKAGE = "packages/plugins/beta"

WORKSPACE = "name: app\nworkspace:\n  - packages/sdk\n"

PLUGINS = {
    "owner": "user",
    "severity": "blocker",
    "evidence": "imports",
    "host": {
        "composition_root": ["lib/main.dart"],
        "sdk": {"surface": ["packages/sdk/lib/**"]},
    },
    "removal_test": {"selector": "test/removal_{mode}_{plugin}_test.dart"},
    "map": [{
        "id": "beta", "title": "Beta", "root": PACKAGE, "paths": [f"{PACKAGE}/**"],
        "entry": [f"{PACKAGE}/lib/beta.dart"],
    }],
}

#: The new package's files that cannot import, the reported two first.
CANNOT_IMPORT = {
    f"{PACKAGE}/pubspec.yaml": (
        "name: beta\nresolution: workspace\ndependencies:\n  sdk: any\n"
    ),
    f"{PACKAGE}/l10n.yaml": "arb-dir: lib/l10n\ntemplate-arb-file: beta_en.arb\n",
    f"{PACKAGE}/lib/l10n/beta_en.arb": '{"@@locale": "en", "title": "Beta"}\n',
    f"{PACKAGE}/assets/levels.json": '{"levels": [1, 2, 3]}\n',
}
IMAGE = f"{PACKAGE}/assets/icon.png"


def _workspace_with_a_new_package(root: Path) -> RuleContext:
    """A pub workspace on ``master``, and a branch that adds the package."""
    write(root, RULESET_REL, ruleset_text(PLUGINS))
    put(root, "pubspec.yaml", WORKSPACE)
    put(root, "lib/main.dart", "void main() {}\n")
    put(root, "packages/sdk/pubspec.yaml", "name: sdk\nresolution: workspace\n")
    put(root, "packages/sdk/lib/sdk.dart", "class Plugin {}\n")
    manifest = git_project(root, {
        "version": 1,
        "project": {"name": "demo", "ecosystems": ["flutter"]},
        "guidelines": {"ruleset": RULESET_REL},
        "enforcement": {"rules": {"guidelines.mechanical_clean": "block"}},
    })
    git(root, "switch", "-qc", "work")
    put(root, "pubspec.yaml", WORKSPACE + f"  - {PACKAGE}\n")
    for rel, text in CANNOT_IMPORT.items():
        put(root, rel, text)
    put(root, IMAGE)
    (root / IMAGE).write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\xff\xfe")
    put(root, f"{PACKAGE}/lib/beta.dart", (
        "import 'package:sdk/sdk.dart';\nimport 'src/view.dart';\n"
        "class Beta extends Plugin {}\n"
    ))
    put(root, f"{PACKAGE}/lib/src/view.dart", "class View {}\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "add the beta package")
    return RuleContext(
        manifest=manifest, cwd=root, session={"id": "s", "base": "master", "files": []}
    )


def test_BUG_188_a_new_packages_files_that_cannot_import_are_not_unanswerable(tmp_path):
    ctx = _workspace_with_a_new_package(tmp_path / "proj")

    (result,) = evaluate_rules(["guidelines.mechanical_clean"], ctx)

    unanswerable = [
        cited["path"]
        for finding in result.verdict.findings if finding["finding"] == "unanswerable"
        for cited in finding["citations"]
    ]
    assert (unanswerable, result.blocks) == ([], False), result.verdict.message

"""``python -m invariant.oracle.contract [--check] [folder]``: the schema files.

It writes each feature's schema into ``oracle-app/contract/`` of the checkout
this package is in, or into ``folder``. With ``--check`` it writes nothing and
answers 1 when a file is missing, out of date, or declared by no feature.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import FEATURES
from .core import Feature, written

SUFFIX = ".schema.json"

#: The checkout's folder. An installed package has no such place beside it.
CHECKOUT = Path(__file__).resolve().parents[4]
DEFAULT = CHECKOUT / "oracle-app" / "contract"


def stale(folder: Path, features: Sequence[Feature] = FEATURES) -> list[str]:
    """What is wrong with ``folder``'s schemas, a line each; empty when current."""
    said = []
    wanted = {feature.id + SUFFIX: written(feature) for feature in features}
    for name, text in wanted.items():
        try:
            kept = (folder / name).read_bytes()
        except FileNotFoundError:
            said.append(f"{name} is missing")
            continue
        if kept != text.encode("utf-8"):
            said.append(f"{name} is out of date")
    said.extend(f"{path.name} is declared by no feature; delete it"
                for path in sorted(folder.glob("*" + SUFFIX)) if path.name not in wanted)
    return said


def write(folder: Path, features: Sequence[Feature] = FEATURES) -> list[Path]:
    """Every feature's schema, written into ``folder``."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for feature in features:
        path = folder / (feature.id + SUFFIX)
        path.write_bytes(written(feature).encode("utf-8"))
        paths.append(path)
    return paths


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m invariant.oracle.contract",
                                     description="Write the app's schemas from the declaration.")
    parser.add_argument("--check", action="store_true",
                        help="write nothing; say which schema is not current")
    parser.add_argument("folder", nargs="?", type=Path, help="where the schemas are kept")
    args = parser.parse_args(argv)
    folder = args.folder
    if folder is None:
        if not (CHECKOUT / "pyproject.toml").is_file():
            parser.error("this package is not in a checkout; name the folder")
        folder = DEFAULT
    if args.check:
        said = stale(folder)
        for line in said:
            print(line, file=sys.stderr)
        return 1 if said else 0
    for path in write(folder):
        print(f"wrote {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

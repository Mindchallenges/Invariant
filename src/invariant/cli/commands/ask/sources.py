"""Where the files a question attaches are read from (ADR-045 I8).

A path stands as it is written in the question's own file, so it is read from
that file's folder and not from where the command runs. What a file is, and
whether a question may show it, is judged by its content, elsewhere.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path


class FolderSources:
    """The use case's ``Sources`` over a folder and the documents' pages (an
    Adapter, ``patterns.rst#gof.adapter``). ``page`` is handed in: which pages
    there are is the project's to say."""

    def __init__(self, folder: Path, page: Callable[[str, str | None], bytes]) -> None:
        self.folder = Path(folder)
        self._page = page

    def file(self, name: str, most: int) -> bytes:
        """At most ``most`` bytes of the file. Only a file is opened: a pipe
        would never end."""
        path = self.folder / Path(name).expanduser()
        if path.exists() and not path.is_file():
            raise ValueError("it is not a file")
        with path.open("rb") as handle:
            return handle.read(most)

    def page(self, name: str, section: str | None) -> bytes:
        return self._page(name, section)

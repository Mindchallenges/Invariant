"""The machine's reader over a document a test holds, read anew each time it is asked.

When a read is made and who gets which is ``oracle/ahead``'s, and is tested there.
"""

from __future__ import annotations

from invariant.oracle.reads import Reader


class FreshReader:
    def __init__(self, document, chains, *, clock, **more) -> None:
        self._document, self._clock = document, clock
        self.reader = Reader(chains, **more)

    def read(self):
        return self.reader.read(self._document(), self._clock())

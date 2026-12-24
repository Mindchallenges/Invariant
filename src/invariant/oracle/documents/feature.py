"""What the command line puts the Library together with, and all it takes of this
package: the plug-in ``oracle-documents``' entry in the engine (DEC_ADR_045_I4B).

Names alone. It is not the package's ``__init__``, since :mod:`.making` and
:mod:`.index` also run as programs of their own, which would load it first.
"""

from __future__ import annotations

from .builds import Builds, LiveTask
from .index import possible
from .routes import Library, Registered
from .running import LowPriority

__all__ = ["Builds", "Library", "LiveTask", "LowPriority", "Registered", "possible"]

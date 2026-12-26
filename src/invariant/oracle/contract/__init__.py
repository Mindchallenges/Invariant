"""The versioned interface between the engine and the app (ADR-045 D2, I4).

It is declared once, here, and written as one JSON Schema a feature into
``oracle-app/contract/``. The app's types are generated from those files, so
that folder is all the two languages share. ``core`` says what may be declared
and writes it; ``check`` holds a value to it; every other module is one
feature's types and routes, and exposes them as its ``FEATURE``. A plug-in has one
of these, since the app keeps one file of types for each: ``taskmodel``, ``alerts``,
``rulebook`` and ``devices`` have types and routes alone, which ``settings`` joins, as
``sessions`` joins ``tasks``, ``leftovers`` and ``opening`` and ``lines`` joins ``budget`` and ``adding``. ``shared``
holds what several features say and has no route: its file holds those of its
types that the host's own parts draw.

Each route stands in its file's ``x-routes`` with its ``request`` and its
``answer``: a ``$ref`` to a declared type, ``null`` for no body, or
``{"bytes": true}`` where what travels is a file and no JSON.

:data:`FEATURES` is the one list of them. A new feature is a new module and a
line here, and touches no other feature's. ``python -m
invariant.oracle.contract`` writes the files (``__main__``).
"""

from __future__ import annotations

from . import (
    actions,
    documents,
    lines,
    meta,
    questions,
    reviews,
    sessions,
    settings,
    shared,
    signing,
)
from .core import API, BASE, Feature

FEATURES: tuple[Feature, ...] = (
    meta.FEATURE,
    shared.FEATURE,
    actions.FEATURE,
    lines.FEATURE,
    questions.FEATURE,
    documents.FEATURE,
    settings.FEATURE,
    signing.FEATURE,
    sessions.FEATURE,
    reviews.FEATURE,
)

__all__ = ["API", "BASE", "FEATURES"]

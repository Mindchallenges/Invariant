"""The words the app left behind (ADR-045 ruling 37), for the tests that hold its own.

A person reads "line", "conversation" and "under way". The code, its keys and
its ids keep the engine's names, so only sentences are asked: what the tests
hand over, or every text in a module's source that has the form of one.
"""

from __future__ import annotations

import ast
import inspect
import re
from collections.abc import Iterable
from types import ModuleType

OLD = re.compile(
    r"\b(?:sessions?|queue[sd]?|claude|windows?|running|working|held up|can never start"
    r"|(?:waits?|waiting) for you\b|ready, next|side by side|offers?|proposals?|signature requests?"
    r"|kinds? of work|checks before|coding rules?|exceptions?|reviews?|verdicts?|judge?ments?"
    r"|overturn\w*|new since|allowances?|hours it may|paired|phones?)\b", re.IGNORECASE)


def old_words(texts: Iterable[str]) -> list[str]:
    """Those of ``texts`` that hold an old word."""
    return [text for text in texts if OLD.search(text)]


def in_the_source_of(module: ModuleType) -> list[str]:
    """Every text in ``module`` a person may read: not a docstring, a pattern of a
    key, or one bare word in small letters, which is an id."""
    tree = ast.parse(inspect.getsource(module))
    docs = {id(node.body[0].value) for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body
            and isinstance(node.body[0], ast.Expr)}
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in docs and (" " in node.value or node.value[:1].isupper())]

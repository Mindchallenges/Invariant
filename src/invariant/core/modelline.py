"""A model compared with configured text (ADR-030 D3), and which models a
queue entry needs the user's signature for (ADR-037 D22).

IDEA_087, rulings 18, 21 and 22. The user draws a line in their user config's
``signing`` block: a minimum model on a ladder of models, lowest first, each
else the host adapter's (Claude Code: ``fable`` on ``haiku``, ``sonnet``,
``opus``, ``fable``). An entry whose model stands at or above the minimum is
written only once the user signs it.

:class:`ModelLine` is that line as a value. It holds configured text and no
model name of its own (ADR-030 ruling 5): a model is placed on a rung by
ADR-030 D3's one comparison, :func:`forbidden_entry`, a
case-insensitive substring, and a model on no rung needs a signature. Here an
unknown model fails closed (ruling 22), where the gates read it as no fact.
Reading the user config and the host's defaults is the CLI's; asking for the
signature is ``domains/queue``'s. The settings, the gates and the hosts compare
a model here too, so this module imports none of the engine's others.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

#: The key the user moves the line with, named in every judgement's words.
MINIMUM_KEY = "signing.minimum_model"


def forbidden_entry(value: Any, entries: Iterable[Any]) -> str | None:
    """The first of ``entries`` found in ``value``, ignoring case; else ``None``.

    The one comparison behind every forbidden-model check (DEC_ADR_030_D3):
    plain text against configured text, so ``core`` knows no model family and
    holds no model name. A value or an entry that is not non-empty text
    matches nothing.
    """
    if not isinstance(value, str) or not value:
        return None
    folded = value.casefold()
    for entry in entries:
        if isinstance(entry, str) and entry and entry.casefold() in folded:
            return entry
    return None


@dataclass(frozen=True)
class ModelLine:
    """The model ladder, lowest first, and the minimum model that needs a signature.

    A value, and a Specification: :meth:`needs_signature` says whether a
    model satisfies "needs the user's signature". ``minimum`` ``None`` draws
    no line.
    """

    ladder: Sequence[str] = ()
    minimum: str | None = None

    def rung(self, model: str | None) -> int | None:
        """The highest rung whose text ``model`` holds, ignoring case; ``None`` for none."""
        found = None
        for index, rung in enumerate(self.ladder):
            if forbidden_entry(model, (rung,)) is not None:
                found = index
        return found

    def needs_signature(self, model: str | None) -> bool:
        """Whether an entry on ``model`` needs the user's signature.

        No model, and any model under no minimum, needs none. Otherwise a
        model needs one at or above the minimum's rung, on no rung, or under
        a minimum that stands on no rung: the line fails closed.
        """
        if not isinstance(model, str) or not model.strip() or not self.minimum:
            return False
        floor = self.rung(self.minimum)
        at = self.rung(model)
        return floor is None or at is None or at >= floor

    def why(self, model: str) -> str:
        """The judgement for ``model`` in words, for the signing request."""
        order = " < ".join(self.ladder) or "no ladder"
        if self.rung(self.minimum) is None:
            return (f"the minimum model {self.minimum} ({MINIMUM_KEY}) stands on no rung of "
                    f"the ladder ({order}), so every named model needs your signature")
        if self.rung(model) is None:
            return (f"{model} stands on no rung of the ladder ({order}), so it counts as at "
                    f"or above the minimum model {self.minimum} ({MINIMUM_KEY})")
        return (f"{model} is at or above the minimum model {self.minimum} ({MINIMUM_KEY}; "
                f"{order})")

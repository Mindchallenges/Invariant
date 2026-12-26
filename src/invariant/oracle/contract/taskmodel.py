"""A waiting task's own model and effort (ADR-045 I18B).

``/settings/task?stop=`` says what the task works with once its turn comes and
what it may work with instead. A :class:`TaskModelPlanning` gets a ``Planned``
like a setting's, and what follows its ``turn`` is the settings' own routes.

This feature's second subject, so it has routes and no ``FEATURE``:
``settings`` joins them into its one file.
"""

from __future__ import annotations

from dataclasses import dataclass

from .core import Route
from .shared import Detail, Planned, WorkChoice


@dataclass(frozen=True)
class TaskModel:
    """What one waiting task works with, and what it may work with instead.

    ``stop`` is the key its stop has on the line. ``joined`` are the titles of
    the tasks that were joined into it, every one, since a change and its
    signature are for them too, and ``more`` says how many, or null for none.
    ``says`` is the sentence that says what the lists are for. Each list begins with the choice whose ``value`` is null,
    "As the project has it: Opus", and goes on from the smallest. The project's
    own value is not in it a second time, and a model that is never used is not
    in it at all. ``fixed`` stands in the place of ``says`` where nothing can be
    changed any more, and says why: one of the two is null, and with ``fixed``
    both lists are empty.
    """

    stop: str
    project: str
    name: str
    tint: int
    title: str
    more: str | None
    joined: tuple[str, ...]
    says: str | None
    models: tuple[WorkChoice, ...]
    efforts: tuple[WorkChoice, ...]
    fixed: str | None
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class TaskModelPlanning:
    """What a waiting task is to work with. Both are always sent, and null is as
    the project has it."""

    stop: str
    model: str | None
    effort: str | None


GET_TASK_MODEL = Route("GET", "/settings/task", answer=TaskModel)
POST_TASK_MODEL_PLAN = Route("POST", "/settings/task/plan", answer=Planned,
                             request=TaskModelPlanning)
ROUTES = (GET_TASK_MODEL, POST_TASK_MODEL_PLAN)

"""Every setting, read, planned, saved and signed for (ADR-045 I17, I18), and with
them the feature's other subjects: a waiting task's model and effort
(``taskmodel``), the alerts of one device (``alerts``), a project's house rules
(``rulebook``) and the trusted devices (``devices``).

A project's key is a folder's path and a setting's key has dots, so both are
always in the query: ``/settings?project=`` (without it: the first project),
``/setting?project=&key=``, ``/settings/change?turn=``.

A setting changes in four steps. The app sends a :class:`Planning` with each
pick and each pause in typing, and gets a :class:`Planned`: nothing is written.
Its ``turn`` goes back in an :class:`Applying`, which begins the change, and
``/settings/change?turn=`` says how it stands until it is over. Where it asks
for the passkey, what the passkey gave is sent to ``/settings/sign``;
``/settings/decline`` is the "Go back" there. A task's model, a house rule and a
device go the same way from their own plans on: these four serve every turn.

**The turn is what makes a second tap harmless.** It is a seal over the
device, the plan's digest and how many changes this device has begun, so the
same plan made twice has the same turn. The same turn applied twice begins one
change and answers with how that one stands. A turn whose plan is not true any
more is refused with 409, one this start of the web agent never gave with 404,
and nothing is written by either.

A value that cannot be taken is no refusal of the request: it is the everyday
answer to a word half typed, a :class:`Planned` with ``refused``. A
:class:`Planning` may be 16 kB long, since it can hold a command or a mapping;
the other bodies keep to the usual.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from . import alerts, devices, rulebook, taskmodel
from .core import Feature, Route
from .shared import Change, Detail, Opens, Planned, SettingsProject

Lock = Literal["free", "looser", "always", "none"]


# -- the list ----------------------------------------------------------------------


@dataclass(frozen=True)
class SettingRow:
    """One row of a group.

    ``key`` is the setting's key, a family's with its part, or ``door.<name>``
    for a row that stands on no setting. ``value`` is how it stands, in words,
    or null where there is nothing to say. ``others`` is "The other projects:
    85 %" where all of them share another value ("The other project:" where
    there is one), else null, and always null for a setting of the Mac's own,
    which ``mac`` marks. ``first`` is false for a row behind "<n> more".
    ``opens`` is where a tap leads, or null for the setting's own sheet.
    """

    key: str
    name: str
    value: str | None
    others: str | None
    lock: Lock
    mac: bool
    first: bool
    opens: Opens | None


@dataclass(frozen=True)
class SettingsGroup:
    """A group with its rows, in the catalogue's order. ``more`` is the button
    for the rows that are not first, "56 more", or null where all are. A group
    without rows is not sent."""

    id: str
    title: str
    more: str | None
    rows: tuple[SettingRow, ...]


@dataclass(frozen=True)
class Settings:
    """One project's settings and the buttons of all projects.

    ``asked`` is the first sentence of the screen and ``lock`` the one that
    explains the lock. ``project`` is the key of the one shown, null where
    there is no project. ``unread`` says why it cannot be read, and then there
    are no groups.
    """

    asked: str
    projects: tuple[SettingsProject, ...]
    project: str | None
    lock: str
    unread: str | None
    groups: tuple[SettingsGroup, ...]


# -- one setting ---------------------------------------------------------------------


@dataclass(frozen=True)
class SettingChoice:
    """One value that can be picked.

    ``value`` is what a :class:`Planning` sends for it, and null for nothing
    set ("No limit", "The usual model"). ``now`` says that it holds today and
    ``locked`` that picking it would ask for the passkey. In a list, where
    several hold at once, ``locked`` is about adding this one or taking it
    away, whichever a tap would do.
    """

    value: str | None
    says: str
    now: bool
    locked: bool


@dataclass(frozen=True)
class Setting:
    """One setting, whole, as its sheet shows it.

    ``name`` is the project's, or "On this Mac" for one of the Mac's own.
    ``value`` is how it stands in words, ``typed`` the same as its field takes
    it, or null for nothing set.

    ``by`` is what it is changed with. ``choices``: one of ``choices``.
    ``several``: any of ``choices``, sent with commas between them, and as an
    empty text for none; only where every entry it has is one of them. ``number``,
    ``hours`` ("8-20"), ``entries`` (with commas), ``mapping`` (as YAML) and
    ``text``: a field, beside which ``choices`` holds at most the one that
    stands for nothing set. ``nothing``: it is only shown, and ``fixed`` says
    why. ``unit`` is what stands behind a number, "days", or null.

    ``source`` says where the value comes from, "Set in this project." and
    ``allowed`` whose word it rests on, "Signed by Ada on 12 December.", or
    null. ``everywhere`` is the box that changes it in all projects, or null
    where there is one project, or the setting is the Mac's own.

    A row that stands on no setting has a key that begins with ``door.``: its
    ``value`` is empty where there is no count, its ``source`` is empty, and
    ``technical`` holds the lines to run at the Mac.
    """

    project: str
    name: str
    key: str
    title: str
    says: str
    value: str
    typed: str | None
    by: Literal["choices", "several", "number", "hours", "entries", "mapping", "text", "nothing"]
    choices: tuple[SettingChoice, ...]
    unit: str | None
    source: str
    allowed: str | None
    fixed: str | None
    everywhere: str | None
    lock: Lock
    technical: tuple[Detail, ...]


# -- a change --------------------------------------------------------------------------


@dataclass(frozen=True)
class Planning:
    """What a change would be. ``value`` is a choice's, or what is typed, read
    as the command reads it; null is nothing set. ``everywhere`` means every
    project, each at its own level."""

    project: str
    key: str
    value: str | None
    everywhere: bool


@dataclass(frozen=True)
class Applying:
    """The yes to a plan."""

    turn: str


@dataclass(frozen=True)
class SettingSignature:
    """What the passkey gave, and the request it is for."""

    request: str
    key_id: str
    authenticator_data: str
    client_data_json: str
    signature: str


@dataclass(frozen=True)
class Declining:
    """"Go back" from the passkey. The change ends before this is answered, so
    the next one can begin at once."""

    turn: str


GET_SETTINGS = Route("GET", "/settings", answer=Settings)
GET_SETTING = Route("GET", "/setting", answer=Setting)
POST_PLAN = Route("POST", "/settings/plan", answer=Planned, request=Planning)
POST_APPLY = Route("POST", "/settings/apply", answer=Change, request=Applying)
GET_CHANGE = Route("GET", "/settings/change", answer=Change)
POST_SIGN = Route("POST", "/settings/sign", answer=Change, request=SettingSignature)
POST_DECLINE = Route("POST", "/settings/decline", answer=Change, request=Declining)

FEATURE = Feature("settings", "oracle-settings", (
    GET_SETTINGS, GET_SETTING, POST_PLAN, POST_APPLY, GET_CHANGE, POST_SIGN, POST_DECLINE,
    *taskmodel.ROUTES, *alerts.ROUTES, *rulebook.ROUTES, *devices.ROUTES))

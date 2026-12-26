"""What the subjects of the feature ``oracle-settings`` share of a change (ADR-045 I18B, I19B).

Whatever a plan of it is about, a setting, a task's model, a house rule or a device, its turn
goes by the same four routes: :data:`FOLLOWED`. What a turn is and how it is followed is
``oracle/signedruns``', for every feature alike (I26C).

Every subject of the feature is above this module, so what more than one of them says is
here, once: :data:`ASKED` and :data:`NO_PROJECT`.
"""

from __future__ import annotations

from .contract import settings as contract
from .signedruns import Followed

FOLLOWED = Followed(contract.POST_APPLY, contract.GET_CHANGE, contract.POST_SIGN,
                    contract.POST_DECLINE)

#: The first sentence of a screen on which nothing waits for the user.
ASKED = "No calls for you here, and nothing changes by itself."
NO_PROJECT = "This project is not here any more."

"""The tests the plug-in ``ask`` brings itself (ADR-033, the kit's ``tests``),
collected from here: a bare ``pytest`` looks in ``tests/`` alone."""

from __future__ import annotations

import pytest

pytest.register_assert_rewrite("invariant.cli.commands.ask.tests.test_ask")

from invariant.cli.commands.ask.tests.test_ask import *

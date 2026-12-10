"""Shared pytest fixtures."""

from datetime import date

import pytest


@pytest.fixture
def today():
    """
    A fixed 'today' (Monday 11 January 2027).
    Using a fixed date stops tests from changing result depending on when they run.
    """
    return date(2027, 1, 11)

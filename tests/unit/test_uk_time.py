"""
Unit tests for the clinic's clock.

The clinic is in the UK, so "today" must be the UK date. date.today() reads the
computer's own clock, so these tests check that the computer (or the Docker
container) uses UK time: GMT in winter and BST (one hour ahead) in summer.
"""

from datetime import date, datetime, timezone

import pytest


@pytest.mark.regression
def test_just_after_midnight_in_summer_is_the_new_uk_day():
    # 23:30 UTC on 30 June is 00:30 on 1 July in the UK (BST = UTC + 1 hour).
    # A clock left on UTC would still say 30 June and check bookings against the wrong day.
    moment = datetime(2027, 6, 30, 23, 30, tzinfo=timezone.utc).timestamp()

    assert date.fromtimestamp(moment) == date(2027, 7, 1)


def test_late_evening_in_winter_is_still_the_same_uk_day():
    # In winter UK time (GMT) is the same as UTC, so 23:30 UTC is still 11 January.
    moment = datetime(2027, 1, 11, 23, 30, tzinfo=timezone.utc).timestamp()

    assert date.fromtimestamp(moment) == date(2027, 1, 11)

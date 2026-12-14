"""
Property-based tests for src/booking_rules.py, using Hypothesis.

Example tests check a few chosen values. These tests describe a rule that must
always be true, and Hypothesis generates hundreds of inputs to try to break it,
including month ends, year ends and leap days that are easy to forget.
If a rule is broken, Hypothesis shrinks the input to the smallest failing example.

Each expected result is worked out in a different, simpler way from the code,
so the test does not just repeat the implementation.
"""

import re
from datetime import date, timedelta

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src.booking_rules import (
    PRIORITY,
    ROUTINE,
    URGENT,
    get_priority,
    validate_age,
    validate_appointment_date,
    validate_hour,
    validate_patient_id,
)

# Hundreds of examples per test, with no time limit so a slow machine never fails
RUN_MANY_EXAMPLES = settings(max_examples=300, deadline=None)

# Any "today" across several years, so month ends, year ends and leap years are covered
any_today = st.dates(min_value=date(2026, 1, 1), max_value=date(2032, 12, 31))


@RUN_MANY_EXAMPLES
@given(today=any_today, days_ahead=st.integers(min_value=-60, max_value=60))
def test_every_date_gets_the_decision_the_rules_require(today, days_ahead):
    appointment_date = today + timedelta(days=days_ahead)
    is_weekday = appointment_date.weekday() < 5
    should_be_accepted = 0 <= days_ahead <= 28 and is_weekday

    if should_be_accepted:
        assert validate_appointment_date(appointment_date, today) is True
    else:
        with pytest.raises(ValueError):
            validate_appointment_date(appointment_date, today)


@RUN_MANY_EXAMPLES
@given(age=st.integers(min_value=-1000, max_value=1000))
def test_only_ages_from_0_to_120_are_accepted(age):
    if 0 <= age <= 120:
        assert validate_age(age) is True
    else:
        with pytest.raises(ValueError):
            validate_age(age)


@RUN_MANY_EXAMPLES
@given(hour=st.integers(min_value=-100, max_value=100))
def test_only_hours_from_9_to_16_are_accepted(hour):
    if 9 <= hour <= 16:
        assert validate_hour(hour) is True
    else:
        with pytest.raises(ValueError):
            validate_hour(hour)


@RUN_MANY_EXAMPLES
@given(patient_id=st.one_of(st.text(max_size=8), st.from_regex(r"P[0-9]{4}", fullmatch=True)))
def test_only_p_followed_by_4_plain_digits_is_accepted(patient_id):
    # Random text (any language, spaces, symbols) plus real-looking IDs
    if re.fullmatch(r"P[0-9]{4}", patient_id, flags=re.ASCII):
        assert validate_patient_id(patient_id) is True
    else:
        with pytest.raises(ValueError):
            validate_patient_id(patient_id)


@RUN_MANY_EXAMPLES
@given(age=st.integers(min_value=0, max_value=120), is_urgent=st.booleans())
def test_priority_always_follows_the_clinic_order(age, is_urgent):
    if is_urgent:
        expected = URGENT
    elif age < 5 or age >= 65:
        expected = PRIORITY
    else:
        expected = ROUTINE

    assert get_priority(age, is_urgent) == expected

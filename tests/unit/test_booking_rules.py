"""
Unit tests for src/booking_rules.py.

Expected results come from the clinic requirements, not from the current code.
Each rule is tested with normal values, boundary values and invalid input.
"""

from datetime import date, datetime, timedelta

import pytest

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


# ---------- Patient ID: "P" followed by exactly 4 digits ----------

@pytest.mark.parametrize("patient_id", ["P0001", "P1234", "P9999"])
def test_valid_patient_ids_are_accepted(patient_id):
    assert validate_patient_id(patient_id) is True


@pytest.mark.parametrize("patient_id", [
    "P123",     # too short
    "P12345",   # too long
    "p1234",    # lower case p
    "X1234",    # wrong letter
    "P12a4",    # letter among the digits
    "P 123",    # space among the digits
    "",         # empty text
])
def test_badly_formatted_patient_ids_are_rejected(patient_id):
    with pytest.raises(ValueError, match="P followed by 4 digits"):
        validate_patient_id(patient_id)


@pytest.mark.parametrize("patient_id", [None, 1234])
def test_patient_id_that_is_not_text_is_rejected(patient_id):
    with pytest.raises(ValueError, match="must be text"):
        validate_patient_id(patient_id)


# ---------- Age: whole number from 0 to 120 ----------

@pytest.mark.parametrize("age", [0, 1, 40, 119, 120])
def test_ages_inside_the_range_are_accepted(age):
    assert validate_age(age) is True


@pytest.mark.parametrize("age", [-1, 121])
def test_ages_just_outside_the_range_are_rejected(age):
    with pytest.raises(ValueError, match="between 0 and 120"):
        validate_age(age)


@pytest.mark.parametrize("age", [30.5, "30", None, True])
def test_age_that_is_not_a_whole_number_is_rejected(age):
    # True is included because Python treats bool as a kind of int
    with pytest.raises(ValueError, match="whole number"):
        validate_age(age)


# ---------- Hour: appointments start from 9 to 16 inclusive ----------

@pytest.mark.parametrize("hour, expected", [
    (8, False),    # just before opening
    (9, True),     # first slot
    (10, True),    # just after the first slot
    (15, True),    # just before the last slot
    (16, True),    # last slot
    (17, False),   # clinic closed
])
def test_hour_boundaries(hour, expected):
    if expected:
        assert validate_hour(hour) is True
    else:
        with pytest.raises(ValueError, match="between 9 and 16"):
            validate_hour(hour)


@pytest.mark.parametrize("hour", [9.5, "9", None, False])
def test_hour_that_is_not_a_whole_number_is_rejected(hour):
    with pytest.raises(ValueError, match="whole number"):
        validate_hour(hour)


# ---------- Appointment date: from today up to 28 days ahead ----------

def test_appointment_today_is_accepted(today):
    assert validate_appointment_date(today, today) is True


def test_appointment_on_the_last_allowed_day_is_accepted(today):
    last_day = today + timedelta(days=28)
    assert validate_appointment_date(last_day, today) is True


def test_appointment_in_the_past_is_rejected(today):
    yesterday = today - timedelta(days=1)
    with pytest.raises(ValueError, match="cannot be in the past"):
        validate_appointment_date(yesterday, today)


def test_appointment_too_far_ahead_is_rejected(today):
    too_late = today + timedelta(days=29)
    with pytest.raises(ValueError, match="within 28 days"):
        validate_appointment_date(too_late, today)


@pytest.mark.parametrize("appointment_date", ["2027-01-12", None])
def test_appointment_date_that_is_not_a_date_is_rejected(appointment_date, today):
    with pytest.raises(ValueError, match="must be a date"):
        validate_appointment_date(appointment_date, today)


# ---------- Priority: urgent first, then under 5s and 65+, then routine ----------

@pytest.mark.parametrize("age, expected", [
    (0, PRIORITY),    # newborn
    (4, PRIORITY),    # last age in the child group
    (5, ROUTINE),     # first age outside the child group
    (40, ROUTINE),    # typical adult
    (64, ROUTINE),    # last age before the senior group
    (65, PRIORITY),   # first age in the senior group
    (120, PRIORITY),  # oldest accepted age
])
def test_priority_for_non_urgent_patients(age, expected):
    assert get_priority(age, is_urgent=False) == expected


@pytest.mark.parametrize("age", [4, 40, 65])
def test_urgent_cases_are_always_urgent(age):
    assert get_priority(age, is_urgent=True) == URGENT


def test_priority_rejects_an_invalid_age():
    with pytest.raises(ValueError, match="between 0 and 120"):
        get_priority(150, is_urgent=False)


@pytest.mark.parametrize("is_urgent", ["yes", 1, None])
def test_priority_rejects_an_urgent_flag_that_is_not_true_or_false(is_urgent):
    with pytest.raises(ValueError, match="True or False"):
        get_priority(40, is_urgent)


# ---------- Weekend closure: the clinic is closed on Saturday and Sunday ----------
# Added test-first for change request CR-01. Kept as regression tests.

@pytest.mark.regression
@pytest.mark.parametrize("days_ahead, day_name", [(4, "Friday"), (7, "Monday")])
def test_weekday_next_to_a_weekend_is_accepted(today, days_ahead, day_name):
    weekday = today + timedelta(days=days_ahead)
    assert validate_appointment_date(weekday, today) is True


@pytest.mark.regression
@pytest.mark.parametrize("days_ahead, day_name", [(5, "Saturday"), (6, "Sunday")])
def test_weekend_appointment_is_rejected(today, days_ahead, day_name):
    weekend_day = today + timedelta(days=days_ahead)
    with pytest.raises(ValueError, match="closed at weekends"):
        validate_appointment_date(weekend_day, today)


# ---------- Dates across month end, year end and a leap day ----------

@pytest.mark.parametrize("today, appointment_date", [
    (date(2027, 1, 29), date(2027, 2, 1)),    # Friday to Monday across a month end
    (date(2026, 12, 31), date(2027, 1, 4)),   # across a year end
    (date(2026, 12, 31), date(2027, 1, 28)),  # last allowed day (28 days) in the new year
    (date(2028, 2, 28), date(2028, 2, 29)),   # leap day (a Tuesday)
])
def test_dates_across_month_year_and_leap_day_are_accepted(today, appointment_date):
    assert validate_appointment_date(appointment_date, today) is True


def test_day_after_the_window_across_a_year_end_is_rejected():
    # 31 Dec 2026 + 29 days = Friday 29 Jan 2027, one day too far
    with pytest.raises(ValueError, match="within 28 days"):
        validate_appointment_date(date(2027, 1, 29), date(2026, 12, 31))


# ---------- Patient IDs with hidden or look-alike characters ----------

@pytest.mark.parametrize("patient_id", [
    " P1234",     # leading space
    "P1234 ",     # trailing space
    "P123\n",     # newline
    "P12 4",      # space in the middle
    "P\u0661\u0662\u0663\u0664",  # Arabic-Indic digits that look like numbers
    "\uff301234",  # full-width letter P
])
def test_patient_ids_with_hidden_or_look_alike_characters_are_rejected(patient_id):
    with pytest.raises(ValueError, match="P followed by 4 digits"):
        validate_patient_id(patient_id)


# ---------- Date with a time (defect found by robustness testing) ----------

@pytest.mark.regression
def test_date_with_a_time_is_rejected_with_a_clear_reason(today):
    # Web forms and databases often send a date and time. In Python a datetime is
    # also a date, so it passed the type check and then crashed with a TypeError.
    appointment = datetime(2027, 1, 12, 10, 0)

    with pytest.raises(ValueError, match="date without a time"):
        validate_appointment_date(appointment, today)

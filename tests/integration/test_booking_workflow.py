"""
Integration tests for AppointmentSchedule.

These tests check that the booking rules and the schedule work together
across several steps (book, reject, cancel, rebook), including the state
that is left behind and the log messages that are written.
"""

import logging
from datetime import date, datetime, timedelta

import pytest

from src.appointment_schedule import AppointmentSchedule
from src.booking_rules import PRIORITY, ROUTINE, URGENT


@pytest.fixture
def schedule(today):
    """A new, empty schedule for each test so tests never share state."""
    return AppointmentSchedule(today=today)


@pytest.fixture
def tuesday(today):
    """A normal weekday inside the booking window."""
    return today + timedelta(days=1)


def test_schedule_uses_the_real_date_when_no_date_is_given():
    assert AppointmentSchedule().today == date.today()


def test_valid_booking_is_stored_with_reference_and_priority(schedule, tuesday):
    booking = schedule.book("P0001", age=40, appointment_date=tuesday, hour=10)

    assert booking["reference"] == "APT-0001"
    assert booking["priority"] == ROUTINE
    assert schedule.get_bookings_for_day(tuesday) == [booking]


def test_references_increase_for_each_booking(schedule, tuesday):
    first = schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)
    second = schedule.book("P0002", age=70, appointment_date=tuesday, hour=10)

    assert first["reference"] == "APT-0001"
    assert second["reference"] == "APT-0002"
    assert second["priority"] == PRIORITY


def test_double_booking_is_rejected_and_first_booking_is_kept(schedule, tuesday):
    first = schedule.book("P0001", age=40, appointment_date=tuesday, hour=11)

    with pytest.raises(ValueError, match="already booked"):
        schedule.book("P0002", age=30, appointment_date=tuesday, hour=11)

    # The failed request must not change the existing booking
    assert schedule.get_bookings_for_day(tuesday) == [first]


def test_patient_cannot_book_twice_on_the_same_day(schedule, tuesday):
    schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)

    with pytest.raises(ValueError, match="already has an appointment"):
        schedule.book("P0001", age=40, appointment_date=tuesday, hour=14)


def test_patient_can_book_on_different_days(schedule, tuesday):
    wednesday = tuesday + timedelta(days=1)

    schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)
    schedule.book("P0001", age=40, appointment_date=wednesday, hour=9)

    assert len(schedule.get_bookings_for_day(tuesday)) == 1
    assert len(schedule.get_bookings_for_day(wednesday)) == 1


def test_cancelled_slot_can_be_booked_again(schedule, tuesday):
    booking = schedule.book("P0001", age=40, appointment_date=tuesday, hour=13)

    schedule.cancel(booking["reference"])
    new_booking = schedule.book("P0002", age=3, appointment_date=tuesday, hour=13)

    assert new_booking["patient_id"] == "P0002"
    assert schedule.get_bookings_for_day(tuesday) == [new_booking]


def test_cancelling_an_unknown_reference_is_rejected(schedule):
    with pytest.raises(ValueError, match="not found"):
        schedule.cancel("APT-9999")


def test_invalid_request_is_not_stored(schedule, tuesday):
    with pytest.raises(ValueError):
        schedule.book("P0001", age=40, appointment_date=tuesday, hour=18)

    assert schedule.get_bookings_for_day(tuesday) == []


def test_day_list_is_sorted_by_hour(schedule, tuesday):
    schedule.book("P0001", age=40, appointment_date=tuesday, hour=15)
    schedule.book("P0002", age=2, appointment_date=tuesday, hour=9, is_urgent=True)

    hours = [booking["hour"] for booking in schedule.get_bookings_for_day(tuesday)]
    priorities = [booking["priority"] for booking in schedule.get_bookings_for_day(tuesday)]

    assert hours == [9, 15]
    assert priorities == [URGENT, ROUTINE]


def test_decisions_are_logged_without_raw_input(schedule, tuesday, caplog):
    caplog.set_level(logging.INFO)

    schedule.book("P0001", age=40, appointment_date=tuesday, hour=10)
    with pytest.raises(ValueError):
        schedule.book("Jane Smith", age=40, appointment_date=tuesday, hour=11)

    assert "Booking APT-0001 confirmed" in caplog.text
    assert "Booking rejected: Patient ID must be P followed by 4 digits" in caplog.text
    # The rejected input looked like a real name; it must not appear in the log
    assert "Jane Smith" not in caplog.text


def test_patient_can_rebook_the_same_day_after_cancelling(schedule, tuesday):
    first = schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)
    schedule.cancel(first["reference"])

    second = schedule.book("P0001", age=40, appointment_date=tuesday, hour=11)

    assert schedule.get_bookings_for_day(tuesday) == [second]


def test_cancelling_the_same_booking_twice_is_rejected(schedule, tuesday):
    booking = schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)
    schedule.cancel(booking["reference"])

    with pytest.raises(ValueError, match="not found"):
        schedule.cancel(booking["reference"])


@pytest.mark.regression
def test_date_with_a_time_is_rejected_logged_and_counted(schedule, caplog):
    # Before the fix this crashed with a TypeError, so the request was never
    # logged or counted and the rejection rate missed it.
    caplog.set_level(logging.WARNING)

    with pytest.raises(ValueError, match="date without a time"):
        schedule.book("P0001", age=40, appointment_date=datetime(2027, 1, 12, 10, 0), hour=10)

    assert "Booking rejected: Appointment date must be a date without a time" in caplog.text
    assert schedule.get_summary()["rejected"] == 1


# ---------- Monitoring summary ----------

def test_summary_is_empty_before_any_requests(schedule):
    summary = schedule.get_summary()

    assert summary["total_requests"] == 0
    assert summary["rejection_rate"] == 0.0


def test_summary_counts_accepted_and_rejected_requests(schedule, tuesday):
    schedule.book("P0001", age=40, appointment_date=tuesday, hour=9)
    schedule.book("P0002", age=40, appointment_date=tuesday, hour=10)
    schedule.book("P0003", age=40, appointment_date=tuesday, hour=11)
    with pytest.raises(ValueError):
        schedule.book("P0004", age=40, appointment_date=tuesday, hour=9)

    summary = schedule.get_summary()

    assert summary["total_requests"] == 4
    assert summary["accepted"] == 3
    assert summary["rejected"] == 1
    assert summary["rejection_rate"] == 25.0
    assert summary["rejection_reasons"] == {"This time slot is already booked": 1}

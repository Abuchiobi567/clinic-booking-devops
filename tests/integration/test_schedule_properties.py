"""
Property-based tests for AppointmentSchedule, using Hypothesis.

Hypothesis generates long, random sequences of booking requests and cancellations,
like a very busy and messy day at reception. After every sequence, the rules that
must always hold are checked: no double bookings, and the metrics always add up.

The last test is a robustness test: it sends random, wrong-type input to book()
and checks the schedule always answers with a clear rejection, never a crash.
"""

from datetime import date, datetime, timedelta

from hypothesis import given, settings
from hypothesis import strategies as st

from src.appointment_schedule import AppointmentSchedule

TODAY = date(2027, 1, 11)  # a Monday, the same fixed date as the other tests
PATIENTS = ["P0001", "P0002", "P0003", "P0004", "P0005"]

RUN_MANY_EXAMPLES = settings(max_examples=200, deadline=None)

# One request: who, which day, which hour (some outside opening hours), cancel afterwards?
one_request = st.tuples(
    st.sampled_from(PATIENTS),
    st.integers(min_value=-2, max_value=35),   # some days in the past or too far ahead
    st.integers(min_value=7, max_value=18),    # some hours outside 9 to 16
    st.booleans(),
)


@RUN_MANY_EXAMPLES
@given(requests=st.lists(one_request, max_size=40))
def test_no_double_bookings_and_metrics_always_add_up(requests):
    schedule = AppointmentSchedule(today=TODAY)
    cancelled = 0

    for patient_id, days_ahead, hour, cancel_afterwards in requests:
        appointment_date = TODAY + timedelta(days=days_ahead)
        try:
            booking = schedule.book(patient_id, age=40, appointment_date=appointment_date, hour=hour)
        except ValueError:
            continue
        if cancel_afterwards:
            schedule.cancel(booking["reference"])
            cancelled += 1

    bookings = list(schedule.bookings.values())
    slots = [(booking["date"], booking["hour"]) for booking in bookings]
    patient_days = [(booking["patient_id"], booking["date"]) for booking in bookings]

    # A slot is never booked twice, and a patient never has two bookings on one day
    assert len(slots) == len(set(slots))
    assert len(patient_days) == len(set(patient_days))

    # Every request is counted exactly once, and the numbers agree with what is stored
    summary = schedule.get_summary()
    assert summary["total_requests"] == len(requests)
    assert summary["accepted"] + summary["rejected"] == len(requests)
    assert summary["accepted"] == len(bookings) + cancelled
    assert sum(summary["rejection_reasons"].values()) == summary["rejected"]


# Wrong or unusual input of many kinds, as might arrive from a web form or another system
any_patient_id = st.one_of(st.sampled_from(PATIENTS), st.text(max_size=8), st.none(), st.integers())
any_age = st.one_of(st.integers(min_value=-5, max_value=130), st.floats(), st.text(max_size=3), st.none())
any_date = st.one_of(
    st.dates(min_value=TODAY - timedelta(days=5), max_value=TODAY + timedelta(days=35)),
    st.datetimes(min_value=datetime(2027, 1, 11), max_value=datetime(2027, 2, 15)),  # a date with a time
    st.text(max_size=10),
    st.none(),
)
any_hour = st.one_of(st.integers(min_value=0, max_value=23), st.floats(), st.text(max_size=3), st.none())
any_urgent_flag = st.one_of(st.booleans(), st.integers(), st.none(), st.text(max_size=3))


@RUN_MANY_EXAMPLES
@given(patient_id=any_patient_id, age=any_age, appointment_date=any_date, hour=any_hour, is_urgent=any_urgent_flag)
def test_any_input_is_either_booked_or_clearly_rejected_never_a_crash(patient_id, age, appointment_date, hour, is_urgent):
    schedule = AppointmentSchedule(today=TODAY)

    try:
        schedule.book(patient_id, age=age, appointment_date=appointment_date, hour=hour, is_urgent=is_urgent)
    except ValueError:
        # A clear rejection: it must have been counted for monitoring
        assert schedule.get_summary()["rejected"] == 1
    else:
        assert schedule.get_summary()["accepted"] == 1

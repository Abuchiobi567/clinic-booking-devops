"""
Tests for the booking demo, which runs a full batch of requests through the
component like a short working session at the clinic.
"""

import logging
from datetime import date

from src.booking_demo import next_saturday, next_weekday, print_summary, run_demo


def test_next_weekday_skips_the_weekend():
    friday = date(2027, 1, 15)
    assert next_weekday(friday) == date(2027, 1, 18)  # Monday


def test_next_saturday_from_a_saturday_is_one_week_later():
    saturday = date(2027, 1, 16)
    assert next_saturday(saturday) == date(2027, 1, 23)


def test_demo_produces_the_expected_summary(today):
    summary = run_demo(today=today)

    assert summary["total_requests"] == 12
    assert summary["accepted"] == 5
    assert summary["rejected"] == 7
    assert summary["rejection_rate"] == 58.3
    assert summary["rejection_reasons"]["This time slot is already booked"] == 2


def test_demo_raises_an_alert_when_rejection_rate_is_high(today, caplog):
    caplog.set_level(logging.WARNING)

    run_demo(today=today)

    assert "ALERT: rejection rate 58.3% is above the 30.0% threshold" in caplog.text


def test_summary_is_printed_in_a_readable_format(today, capsys):
    print_summary(run_demo(today=today))

    output = capsys.readouterr().out
    assert "Total requests : 12" in output
    assert "Rejection rate : 58.3%" in output

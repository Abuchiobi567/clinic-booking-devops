"""
Tests for the booking demo, which runs a full batch of requests through the
component like a short working session at the clinic.
"""

import logging
import runpy
from contextlib import contextmanager
from datetime import date

from src import booking_demo
from src.booking_demo import next_saturday, next_weekday, print_summary, run_demo, setup_logging


@contextmanager
def fresh_logging():
    """
    Set pytest's own log handlers aside for a moment, so setup_logging() works as it does
    in a real run from the command line. Everything is put back afterwards.
    """
    root = logging.getLogger()
    old_handlers = root.handlers[:]
    old_level = root.level
    for handler in old_handlers:
        root.removeHandler(handler)
    try:
        yield
    finally:
        # Close the demo's log file, then restore pytest's handlers
        for handler in root.handlers[:]:
            handler.close()
            root.removeHandler(handler)
        for handler in old_handlers:
            root.addHandler(handler)
        root.setLevel(old_level)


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



def test_demo_uses_the_real_date_when_no_date_is_given():
    # The sample requests are built from today's date, so the result is the same on any day
    summary = run_demo()

    assert summary["accepted"] == 5
    assert summary["rejected"] == 7


def test_setup_logging_writes_decisions_to_the_log_file(tmp_path, monkeypatch, today):
    # Run in a temporary folder so the real logs folder is never touched
    monkeypatch.chdir(tmp_path)

    with fresh_logging():
        setup_logging()
        run_demo(today=today)

    log_text = (tmp_path / "logs" / "booking.log").read_text(encoding="utf-8")
    assert "Booking APT-0001 confirmed" in log_text
    assert "WARNING Booking rejected: The clinic is closed at weekends" in log_text
    assert "ALERT: rejection rate 58.3%" in log_text


def test_demo_runs_as_a_program(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    # The same as typing: python -m src.booking_demo
    with fresh_logging():
        runpy.run_path(booking_demo.__file__, run_name="__main__")

    output = capsys.readouterr().out
    assert "Booking summary" in output
    assert "Rejection rate : 58.3%" in output
    assert (tmp_path / "logs" / "booking.log").exists()

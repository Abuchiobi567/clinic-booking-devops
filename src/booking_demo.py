"""
Demo run of the booking component.

Sends a batch of sample booking requests through the schedule, writes every
decision to logs/booking.log and prints a monitoring summary.
All patient IDs are made up. No real personal data is used.

Run from the project root:  python -m src.booking_demo
"""

import logging
from datetime import date, timedelta
from pathlib import Path

from src.appointment_schedule import AppointmentSchedule

LOG_FILE = Path("logs") / "booking.log"

# Raise an alert in the log if more than this percentage of requests are rejected
ALERT_REJECTION_RATE = 30.0

logger = logging.getLogger(__name__)


def next_weekday(start_date):
    """Return the first Monday-to-Friday date after start_date."""
    next_day = start_date + timedelta(days=1)
    while next_day.weekday() >= 5:
        next_day += timedelta(days=1)
    return next_day


def next_saturday(start_date):
    """Return the first Saturday after start_date."""
    days_until_saturday = (5 - start_date.weekday()) % 7 or 7
    return start_date + timedelta(days=days_until_saturday)


def build_sample_requests(today):
    """A mix of valid and invalid requests, like a busy morning at reception."""
    first_day = next_weekday(today)
    second_day = next_weekday(first_day)
    saturday = next_saturday(today)
    yesterday = today - timedelta(days=1)

    return [
        {"patient_id": "P0001", "age": 34, "appointment_date": first_day, "hour": 9},
        {"patient_id": "P0002", "age": 72, "appointment_date": first_day, "hour": 10},
        {"patient_id": "P0003", "age": 3, "appointment_date": first_day, "hour": 11, "is_urgent": True},
        {"patient_id": "P0004", "age": 45, "appointment_date": first_day, "hour": 9},
        {"patient_id": "P0001", "age": 34, "appointment_date": first_day, "hour": 15},
        {"patient_id": "P0005", "age": 29, "appointment_date": saturday, "hour": 10},
        {"patient_id": "P0006", "age": 51, "appointment_date": second_day, "hour": 18},
        {"patient_id": "John Smith", "age": 40, "appointment_date": second_day, "hour": 10},
        {"patient_id": "P0007", "age": 38, "appointment_date": yesterday, "hour": 10},
        {"patient_id": "P0008", "age": 60, "appointment_date": second_day, "hour": 12},
        {"patient_id": "P0009", "age": 67, "appointment_date": second_day, "hour": 16},
        {"patient_id": "P0010", "age": 22, "appointment_date": second_day, "hour": 12},
    ]


def run_demo(today=None):
    """Process the sample requests and return the monitoring summary."""
    if today is None:
        today = date.today()

    schedule = AppointmentSchedule(today=today)

    for request in build_sample_requests(today):
        try:
            schedule.book(**request)
        except ValueError:
            # The schedule has already logged and counted this rejection
            pass

    summary = schedule.get_summary()

    if summary["rejection_rate"] > ALERT_REJECTION_RATE:
        logger.warning(
            "ALERT: rejection rate %.1f%% is above the %.1f%% threshold",
            summary["rejection_rate"], ALERT_REJECTION_RATE,
        )

    return summary


def print_summary(summary):
    """Print the summary in a simple, readable format."""
    print()
    print("Booking summary")
    print("---------------")
    print(f"Total requests : {summary['total_requests']}")
    print(f"Accepted       : {summary['accepted']}")
    print(f"Rejected       : {summary['rejected']}")
    print(f"Rejection rate : {summary['rejection_rate']}%")
    print("Rejection reasons:")
    for reason, count in summary["rejection_reasons"].items():
        print(f"  {count} x {reason}")


def setup_logging():
    """Send log messages to the console and to logs/booking.log."""
    LOG_FILE.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()],
    )


if __name__ == "__main__":
    setup_logging()
    print_summary(run_demo())

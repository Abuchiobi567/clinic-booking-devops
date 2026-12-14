"""
Booking rules for the Community Clinic Appointment Booking System.

Each function checks one business rule. A valid value returns normally;
an invalid value raises ValueError with a short, fixed message.
Fixed messages make rejections easy to count and never echo user input.
"""

from datetime import date, datetime, timedelta

# Clinic opening times: appointments start on the hour from 09:00 to 16:00
FIRST_HOUR = 9
LAST_HOUR = 16

# Patients can book from today up to four weeks ahead
MAX_DAYS_AHEAD = 28

# Accepted patient ages
MIN_AGE = 0
MAX_AGE = 120

# Age groups that get priority care
CHILD_AGE_LIMIT = 5   # under 5 years old
SENIOR_AGE = 65       # 65 years old and over

# Priority levels
URGENT = "URGENT"
PRIORITY = "PRIORITY"
ROUTINE = "ROUTINE"


def is_whole_number(value):
    """Return True for int values. bool is excluded because True/False are ints in Python."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_patient_id(patient_id):
    """
    Check a pseudonymous patient ID, e.g. "P0042".
    Format: capital P followed by exactly 4 digits. No names are stored.
    """
    if not isinstance(patient_id, str):
        raise ValueError("Patient ID must be text")

    if len(patient_id) != 5 or not patient_id.startswith("P"):
        raise ValueError("Patient ID must be P followed by 4 digits")

    digits = patient_id[1:]
    for character in digits:
        if character not in "0123456789":
            raise ValueError("Patient ID must be P followed by 4 digits")

    return True


def validate_age(age):
    """Check that age is a whole number from 0 to 120."""
    if not is_whole_number(age):
        raise ValueError("Age must be a whole number")

    if age < MIN_AGE or age > MAX_AGE:
        raise ValueError("Age must be between 0 and 120")

    return True


def validate_hour(hour):
    """Check that the appointment starts on the hour, from 9 to 16 inclusive."""
    if not is_whole_number(hour):
        raise ValueError("Hour must be a whole number")

    if hour < FIRST_HOUR or hour > LAST_HOUR:
        raise ValueError("Hour must be between 9 and 16")

    return True


def validate_appointment_date(appointment_date, today):
    """
    Check the appointment date against today's date.
    'today' is passed in so tests can use a fixed date instead of the real clock.
    """
    # In Python a datetime is also a date, so check for a time first.
    # Without this, comparing it with today crashes instead of giving a clear reason.
    if isinstance(appointment_date, datetime):
        raise ValueError("Appointment date must be a date without a time")

    if not isinstance(appointment_date, date):
        raise ValueError("Appointment date must be a date")

    if appointment_date < today:
        raise ValueError("Appointment date cannot be in the past")

    latest_date = today + timedelta(days=MAX_DAYS_AHEAD)
    if appointment_date > latest_date:
        raise ValueError("Appointment date must be within 28 days")

    # Monday is 0 and Sunday is 6, so 5 and 6 are the weekend
    if appointment_date.weekday() >= 5:
        raise ValueError("The clinic is closed at weekends")

    return True


def get_priority(age, is_urgent):
    """
    Decide the priority of an appointment.
    Urgent cases come first, then young children and seniors, then everyone else.
    """
    validate_age(age)

    if not isinstance(is_urgent, bool):
        raise ValueError("Urgent flag must be True or False")

    if is_urgent:
        return URGENT

    if age < CHILD_AGE_LIMIT or age >= SENIOR_AGE:
        return PRIORITY

    return ROUTINE

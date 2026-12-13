"""
Appointment schedule for the Community Clinic Appointment Booking System.

The schedule uses the rules in booking_rules.py to accept or reject requests.
It also stops double booking and writes a log line for every decision.
Bookings are kept in memory; a real system would use a database.
"""

import logging
from datetime import date

from src.booking_rules import (
    get_priority,
    validate_appointment_date,
    validate_hour,
    validate_patient_id,
)

logger = logging.getLogger(__name__)


class AppointmentSchedule:
    """Holds the clinic's bookings and applies the booking rules."""

    def __init__(self, today=None):
        # Use the real date unless a fixed date is given (useful for tests)
        if today is None:
            today = date.today()
        self.today = today

        # Bookings stored by reference, e.g. "APT-0001"
        self.bookings = {}
        self.next_number = 1

        # Simple metrics for monitoring how the booking service is behaving
        self.accepted_count = 0
        self.rejected_count = 0
        self.rejection_reasons = {}

    def book(self, patient_id, age, appointment_date, hour, is_urgent=False):
        """
        Try to book an appointment.
        Returns the booking as a dictionary, or raises ValueError with the reason.
        """
        try:
            validate_patient_id(patient_id)
            validate_appointment_date(appointment_date, self.today)
            validate_hour(hour)
            priority = get_priority(age, is_urgent)

            if self.is_slot_taken(appointment_date, hour):
                raise ValueError("This time slot is already booked")

            if self.has_booking_on_day(patient_id, appointment_date):
                raise ValueError("Patient already has an appointment on this day")

        except ValueError as error:
            # Log only the reason, never the raw input, to keep the log safe
            logger.warning("Booking rejected: %s", error)
            self.record_rejection(str(error))
            raise

        reference = f"APT-{self.next_number:04d}"
        self.next_number += 1

        booking = {
            "reference": reference,
            "patient_id": patient_id,
            "date": appointment_date,
            "hour": hour,
            "priority": priority,
        }
        self.bookings[reference] = booking
        self.accepted_count += 1

        logger.info(
            "Booking %s confirmed: patient %s on %s at %02d:00 (%s)",
            reference, patient_id, appointment_date, hour, priority,
        )
        return booking

    def cancel(self, reference):
        """Cancel a booking so its time slot can be used again."""
        if reference not in self.bookings:
            logger.warning("Cancel failed: booking reference not found")
            raise ValueError("Booking reference not found")

        del self.bookings[reference]
        logger.info("Booking %s cancelled", reference)

    def is_slot_taken(self, appointment_date, hour):
        """Return True if any booking already uses this date and hour."""
        for booking in self.bookings.values():
            if booking["date"] == appointment_date and booking["hour"] == hour:
                return True
        return False

    def has_booking_on_day(self, patient_id, appointment_date):
        """Return True if the patient already has a booking on this date."""
        for booking in self.bookings.values():
            if booking["patient_id"] == patient_id and booking["date"] == appointment_date:
                return True
        return False

    def record_rejection(self, reason):
        """Count a rejected request and its reason."""
        self.rejected_count += 1
        self.rejection_reasons[reason] = self.rejection_reasons.get(reason, 0) + 1

    def get_summary(self):
        """
        Return monitoring figures for all booking requests so far.
        The rejection rate is a percentage rounded to one decimal place.
        """
        total_requests = self.accepted_count + self.rejected_count
        if total_requests == 0:
            rejection_rate = 0.0
        else:
            rejection_rate = round(self.rejected_count / total_requests * 100, 1)

        return {
            "total_requests": total_requests,
            "accepted": self.accepted_count,
            "rejected": self.rejected_count,
            "rejection_rate": rejection_rate,
            "rejection_reasons": dict(self.rejection_reasons),
        }

    def get_bookings_for_day(self, appointment_date):
        """Return the bookings for one day, earliest first."""
        day_bookings = []
        for booking in self.bookings.values():
            if booking["date"] == appointment_date:
                day_bookings.append(booking)
        return sorted(day_bookings, key=lambda booking: booking["hour"])

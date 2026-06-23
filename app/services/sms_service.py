"""
SMS Confirmation Service
-------------------------
Sends a confirmation text to the patient after a booking is confirmed.

Stub mode (default):  logs the message instead of sending a real SMS.
Live mode:            set SMS_STUB_MODE=false in .env and provide Twilio credentials.

In production you would swap the stub for:
  pip install twilio
  and set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER in .env
"""

import logging
from app.models import BookingPayload
from app.config import settings

logger = logging.getLogger(__name__)


def _format_message(payload: BookingPayload) -> str:
    """Build the SMS body from booking details."""
    booking = payload.booking
    caller = payload.caller

    # Format: "Fri Jun 13 at 3:30 PM"
    appt_time = booking.start_time.strftime("%a %b %-d at %-I:%M %p")

    return (
        f"Hi {caller.name}, your appointment is confirmed!\n"
        f"Service: {booking.service}\n"
        f"With: {booking.provider}\n"
        f"When: {appt_time} ({booking.timezone})\n"
        f"Where: {booking.location.name}, {booking.location.address}\n"
        f"Ref: {booking.appointment_id}\n"
        f"Reply STOP to opt out."
    )


def send_confirmation_sms(payload: BookingPayload) -> dict:
    """
    Send (or stub) a confirmation SMS to the patient.
    Returns a dict with status and the message body.
    """
    message_body = _format_message(payload)
    to_number = payload.caller.phone

    if settings.sms_stub_mode:
        # --- STUB MODE ---
        logger.info("SMS STUB — would send to %s:\n%s", to_number, message_body)
        return {
            "status": "stubbed",
            "to": to_number,
            "body": message_body,
        }

    # --- LIVE MODE (Twilio) ---
    try:
        from twilio.rest import Client  # imported lazily — only needed in live mode

        client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
        message = client.messages.create(
            body=message_body,
            from_=settings.twilio_from_number,
            to=to_number,
        )
        logger.info("SMS sent. SID: %s", message.sid)
        return {
            "status": "sent",
            "sid": message.sid,
            "to": to_number,
            "body": message_body,
        }
    except Exception as e:
        logger.error("Twilio error: %s", e)
        raise

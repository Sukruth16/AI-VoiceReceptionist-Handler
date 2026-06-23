"""
Google Calendar Service
-----------------------
Creates a calendar event for a confirmed booking.

Setup required (one-time):
  1. Go to Google Cloud Console → Enable Google Calendar API
  2. Create OAuth 2.0 credentials → Download as credentials.json
  3. Place credentials.json in the project root
  4. On first run, a browser window opens to authorise — token.json is saved for future runs
"""

import logging
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from pathlib import Path

from app.models import BookingPayload
from app.config import settings

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/calendar"]
TOKEN_FILE = "token.json"


def _get_calendar_service():
    """Authenticate and return a Google Calendar service client."""
    creds = None

    if Path(TOKEN_FILE).exists():
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                settings.google_credentials_file, SCOPES
            )
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


def create_calendar_event(payload: BookingPayload) -> str:
    """
    Create a Google Calendar event from a confirmed booking.
    Returns the created event's HTML link.
    """
    booking = payload.booking
    caller = payload.caller

    event_body = {
        "summary": f"{booking.service} — {caller.name}",
        "location": booking.location.address,
        "description": (
            f"Patient: {caller.name}\n"
            f"Phone: {caller.phone}\n"
            f"Provider: {booking.provider}\n"
            f"Service Code: {booking.service_code}\n"
            f"New Patient: {'Yes' if caller.is_new_patient else 'No'}\n"
            f"Appointment ID: {booking.appointment_id}\n"
            f"Estimated Value: ${booking.estimated_value_usd:.2f}\n\n"
            f"Notes: {booking.notes or 'None'}\n\n"
            f"Transcript Summary: {payload.transcript_summary or 'N/A'}"
        ),
        "start": {
            "dateTime": booking.start_time.isoformat(),
            "timeZone": booking.timezone,
        },
        "end": {
            "dateTime": booking.end_time.isoformat(),
            "timeZone": booking.timezone,
        },
        # No attendee email — patient is phone-only

        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "email", "minutes": 24 * 60},
                {"method": "popup", "minutes": 30},
            ],
        },
    }

    try:
        service = _get_calendar_service()
        event = (
            service.events()
            .insert(calendarId=settings.google_calendar_id, body=event_body)
            .execute()
        )
        link = event.get("htmlLink", "")
        logger.info(f"Calendar event created: {link}")
        return link
    except HttpError as e:
        logger.error(f"Google Calendar API error: {e}")
        raise
